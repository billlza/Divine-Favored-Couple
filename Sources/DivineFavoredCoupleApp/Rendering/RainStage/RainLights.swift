import AppKit
import SceneKit

enum RainLights {
    private static let hutFill = SIMD3<Float>(-0.76, 1.963, 1.254)
    private static let hutKey = SIMD3<Float>(1.12, 2.15, 1.20)
    private static let bankFill = SIMD3<Float>(-1.35, 2.65, 1.6)
    // She lowers her gaze to play. The high key then disappears behind
    // the upper lid and the sunlit bank supplies the low, cool return.
    private static let bankReturn = SIMD3<Float>(-1.82, 0.33, 1.38)

    /// Give the near fill a finite reflected area on the curved cornea. The
    /// reflection travels across the eye as the camera turns or the head bows.
    static func cornea(_ material: SCNMaterial, in set: RainStageSet) {
        material.clearCoat.contents = 0.90
        material.clearCoatRoughness.contents = 0.165
        material.shaderModifiers = [
            .fragment: """
                #pragma arguments
                float3 fillPosition;
                float4 reflectedBank;
                #pragma body
                float3 ray = reflect(-normalize(_surface.view), normalize(_surface.normal));
                // Diffuse return from the sclera, independent of the two moving glints.
                _output.color.rgb += _surface.diffuse.rgb * float3(.237, .196, .182);
                float3 reflected = (scn_frame.inverseViewTransform * float4(ray, 0)).xyz;
                float3 point = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
                float alignment = saturate(dot(reflected, normalize(fillPosition - point)));
                float source = smoothstep(.972, .998, alignment);
                _output.color.rgb += (.51 * source * source + .064 * pow(alignment, 13.0)) * float3(.93, .955, 1.);
                float bank = saturate(dot(reflected, normalize(reflectedBank.xyz - point)));
                float glint = smoothstep(.988, .999, bank);
                _output.color.rgb += reflectedBank.w * (.328 * glint * glint + .044 * pow(bank, 15.0)) * float3(.83, .93, 1.);
                """
        ]
        bindReflections(to: material, in: set)
    }

    /// Hair and eyes share the fill and the image of the far bank. The light
    /// nodes inherit the chapter transform. Shader arguments do not.
    static func bindReflections(to material: SCNMaterial, in set: RainStageSet) {
        let fill = set == .flute ? bankFill : hutFill
        material.setValue(NSValue(scnVector3: SCNVector3(fill * set.metresPerUnit)), forKey: "fillPosition")
        let bounce = SIMD4<Float>(bankReturn * set.metresPerUnit, set == .flute ? 1 : 0)
        material.setValue(NSValue(scnVector4: SCNVector4(bounce)), forKey: "reflectedBank")
    }

    /// Cool window light returned by the table, confined to the renovated room.
    static func tableReturn(on parent: SCNNode) {
        let node = SCNNode()
        node.name = "TableReturn"
        let light = SCNLight()
        light.type = .omni
        light.color = NSColor(srgbRed: 0.805, green: 0.887, blue: 1, alpha: 1)
        light.intensity = 0.31
        light.attenuationStartDistance = 0.30
        light.attenuationEndDistance = 1.72
        node.light = light
        parent.addChildNode(node)
        node.simdWorldPosition = [-0.425, 1.06, 0.54]
    }

    /// Scene shadow maps cannot resolve the millimetres between the lips and
    /// incisors. The baked enamel darkens towards the cheek. Attenuate direct
    /// highlights there too, and reduce the admitted light as the lips close.
    static func enamel(_ material: SCNMaterial) {
        material.shaderModifiers = [
            .fragment: """
                #pragma arguments
                float opening;
                #pragma body
                float exposure = smoothstep(.035, .30, _surface.diffuse.r);
                float direct = exposure * smoothstep(0., .54, opening);
                float3 transmission = mix(float3(.387, .278, .246), float3(.983, 1.062, 1.12), direct);
                _output.color.rgb *= transmission;
                """
        ]
        material.setValue(NSNumber(value: Float.zero), forKey: "opening")
    }

    // Use the 10 mm sculpt bake on the face only. Screen-space
    // occlusion also includes each transparent card above the skin.
    private static func bindSkinMap(to material: SCNMaterial) throws {
        guard let image = AppResources.bundle.url(forResource: "SkinResponse", withExtension: "png") else {
            throw StageAssetError.missing("清然皮肤受光贴图")
        }
        let map = SCNMaterialProperty(contents: image)
        map.mipFilter = .linear
        map.mappingChannel = material.diffuse.mappingChannel
        material.setValue(map, forKey: "skinResponse")
    }

    private static let skinFolds = """
        constexpr sampler skinSampler(filter::linear, mip_filter::linear, address::clamp_to_edge);
        float4 tissue = skinResponse.sample(skinSampler, _surface.diffuseTexcoord);
        float meniscus = 1. - tissue.a;
        float openness = smoothstep(.104, .61, tissue.b);
        _output.color.rgb *= mix(float3(.423, .346, .341), float3(1.), openness);
        // Use the same thickness and curvature channels as the native portrait.
        // The fill direction is in view space, so the glow follows the turn
        // of the head and the position of the source, not the camera.
        float3 fillView = (scn_frame.viewTransform * float4(fillPosition, 1.)).xyz;
        float3 fill = normalize(fillView - _surface.position);
        float incident = dot(fill, normalize(_surface.geometryNormal));
        float transmission = 1. - smoothstep(.06, .92, tissue.r);
        float convexity = smoothstep(.042, .29, tissue.g);
        float scatter = transmission * (.45 + .55 * convexity) + .12 * convexity;
        float facing = dot(normalize(_surface.geometryNormal), normalize(_surface.view));
        float path = 1. - .84 * smoothstep(.08, .78, facing);
        float returnLight = path * (1. - smoothstep(-.86, .49, incident)) * scatter * openness;
        _output.color.rgb += pigment * float3(.16, .079, .055) * returnLight;
        // Use the moving chapter fill, with the same two angular widths
        // as the travel portrait. Alpha here is a material channel.
        if (meniscus > 0.) {
            float3 filmNormal = normalize(mix(normalize(_surface.geometryNormal), normalize(_surface.normal), .32));
            float3 halfway = fill + normalize(_surface.view);
            halfway *= rsqrt(max(.00001, dot(halfway, halfway)));
            float alignment = saturate(dot(filmNormal, halfway));
            float reflection = .092 * pow(alignment, 13.) + .482 * pow(alignment, 124.);
            _output.color.rgb += float3(.92, .951, 1.) * (meniscus * reflection * saturate(incident));
        }
        """

    /// Broad daylight reflected from the water fills the underside of the brow and chin.
    static func bankSkin(_ material: SCNMaterial) throws {
        let base = """
            #pragma body
            float3 pigment = _surface.diffuse.rgb;
            float3 light = _output.color.rgb;
            float3 over = max(light - pigment * .83, 0.);
            _output.color.rgb = .89 * light + pigment * float3(.224, .226, .263) - .42 * over;
            """
        if material.name == "Complexion" {
            material.shaderModifiers = [.fragment: """
                #pragma arguments
                float3 fillPosition;
                texture2d<float> skinResponse;
                \(base)
                \(skinFolds)
                """]
            try bindSkinMap(to: material)
            let fill = bankFill * RainStageSet.flute.metresPerUnit
            material.setValue(NSValue(scnVector3: SCNVector3(fill)), forKey: "fillPosition")
        } else {
            material.shaderModifiers = [.fragment: base]
        }
    }

    /// Both UV islands meet on the neck. Apply the same diffuse return and
    /// highlight roll-off there. Only the face atlas has a water film.
    static func complexion(face: SCNMaterial, body: SCNMaterial) throws {
        let base = """
            #pragma body
            float3 pigment = _surface.diffuse.rgb;
            float3 peak = max(_output.color.rgb - pigment, 0.);
            _output.color.rgb += pigment * float3(.073, .096, .126) - .385 * peak;
            """
        body.shaderModifiers = [.fragment: base]
        face.shaderModifiers = [
            .fragment: """
                #pragma arguments
                float3 fillPosition;
                float3 keyPosition;
                texture2d<float> skinResponse;
                \(base)
                \(skinFolds)
                // Finite light sources have a visible width in a drop.
                float weight = saturate(_surface.clearCoat);
                if (weight > 0.) {
                    float3 v = normalize(_surface.view);
                    float3 n = normalize(_surface.clearCoatNormal);
                    float3 r = (scn_frame.inverseViewTransform * float4(reflect(-v, n), 0)).xyz;
                    float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1)).xyz;
                    float fill = saturate(dot(r, normalize(fillPosition - p)));
                    float key = saturate(dot(r, normalize(keyPosition - p)));
                    float edge = 1. - saturate(dot(n, v));
                    float3 lamps = float3(.73, .86, 1.) * (.26 * pow(fill, 23.) + .71 * pow(fill, 119.))
                                 + float3(1., .92, .79) * (.22 * pow(key, 21.) + .78 * pow(key, 128.));
                    _output.color.rgb += weight * (lamps + float3(.21, .27, .36) * edge * edge);
                }
                """
        ]
        try bindSkinMap(to: face)
        face.setValue(NSValue(scnVector3: SCNVector3(hutFill * RainStageSet.hut.metresPerUnit)), forKey: "fillPosition")
        face.setValue(NSValue(scnVector3: SCNVector3(hutKey * RainStageSet.hut.metresPerUnit)), forKey: "keyPosition")
    }

    private struct Practical {
        let eye, target: SIMD3<Float>
        let color: NSColor
        let intensity: CGFloat
        let shadow: Bool
    }

    static func install(in room: RainSet) throws {
        let scene = room.scene
        let set = room.stage
        let warm = NSColor(srgbRed: 1, green: 0.76, blue: 0.55, alpha: 1)
        let blue = NSColor(srgbRed: 0.65, green: 0.78, blue: 1, alpha: 1)
        let ivory = NSColor(srgbRed: 1, green: 0.92, blue: 0.79, alpha: 1)
        let fills: [Practical]
        switch set {
        case .rental:
            let bulb = try room.required("LampPool").simdWorldPosition
            let centre = try room.required("LampAim").simdWorldPosition
            fills = [.init(eye: bulb, target: centre, color: warm, intensity: 174, shadow: true),
                     .init(eye: [-0.60,2.0,-1.30], target: [0,0.85,0], color: blue, intensity: 309, shadow: true),
                     .init(eye: [-0.16,1.95,1.15], target: [0,0.96,-0.39], color: ivory, intensity: 172, shadow: false)]
        case .flute:
            fills = [.init(eye: bankFill, target: [0,1.36,0], color: .white, intensity: 212, shadow: false),
                     .init(eye: [1.45,2.05,0.72], target: [0,1.20,0], color: ivory, intensity: 179, shadow: false),
                     .init(eye: [1.1,2.4,-1.40], target: [0,1.40,0], color: ivory, intensity: 129, shadow: false)]
        case .hut:
            fills = [
                // The cold light behind the head must be occluded even under the open eave.
                // Otherwise it reaches the inside of the nose and lower lip at grazing angles.
                .init(eye: [-0.45, 1.87, -1.36], target: [0.17, 1.0, 0], color: blue, intensity: 216, shadow: true),
                .init(eye: hutKey, target: [0.2, 1.17, -0.6], color: ivory, intensity: 334, shadow: true),
                .init(eye: hutFill, target: [0.24, 1.08, -0.58], color: ivory, intensity: 161, shadow: false),
                .init(eye: [3.14, 3.63, 0.43], target: [3.74, 0.5, -1.58], color: blue, intensity: 740, shadow: true),
                .init(eye: [4.93, 2.8, -3.87], target: [3.65, 0.4, -1.54], color: blue, intensity: 886, shadow: false)
            ]
        case .landing:
            let doorstep = SIMD3<Float>(0.04, 0.025, -0.204)
            fills = [
                .init(eye: [0.022, 0.841, -0.993], target: doorstep, color: blue, intensity: 181, shadow: true),
                .init(eye: [0.36, 0.57, 0.407], target: doorstep, color: warm, intensity: 46, shadow: true),
                .init(eye: [0.38, 0.35, 0.07], target: doorstep, color: ivory, intensity: 6, shadow: false),
                // A low bounce off the left jamb reaches the curved nail as the index finger turns down.
                .init(eye: [-0.232, 0.137, -0.193], target: doorstep, color: ivory, intensity: 4, shadow: false)
            ]
        }
        for source in fills {
            let node = SCNNode()
            let lamp = SCNLight()
            lamp.type = .spot
            lamp.spotInnerAngle = 62
            lamp.spotOuterAngle = 118
            lamp.color = source.color
            lamp.intensity = source.intensity * (set == .landing ? 0.040 : 0.025)
            lamp.attenuationStartDistance = 0.20
            lamp.attenuationEndDistance = 9
            lamp.castsShadow = source.shadow
            lamp.shadowMapSize = .init(width: 1024, height: 1024)
            lamp.shadowRadius = 3
            lamp.shadowBias = 0.001
            lamp.shadowSampleCount = 8
            if (set == .rental || set == .landing) && source.shadow {
                lamp.zNear = 0.038
                lamp.zFar = 4.5
                lamp.shadowMapSize = CGSize(width: 2048, height: 2048)
                lamp.shadowSampleCount = 16
                lamp.shadowRadius = set == .landing ? 7 : 6
                if set == .landing {
                    lamp.shadowColor = NSColor(white: 0, alpha: 0.836)
                    lamp.spotOuterAngle = 98
                    lamp.shadowBias = 0.00021
                }
            }
            node.light = lamp
            node.simdPosition = source.eye
            scene.rootNode.addChildNode(node)
            node.simdLook(at: source.target)
        }
        let dome = SCNNode()
        dome.light = SCNLight()
        dome.light?.type = .ambient
        dome.light?.color = NSColor(srgbRed: 0.76, green: 0.82, blue: 0.88, alpha: 1)
        switch set {
        case .flute: dome.light?.intensity = 85
        case .landing: dome.light?.intensity = 22
        case .hut: dome.light?.intensity = 8
        case .rental: dome.light?.intensity = 6
        }
        scene.rootNode.addChildNode(dome)
        scene.background.contents = NSColor(srgbRed: 0.14, green: 0.20, blue: 0.24, alpha: 1)
        scene.lightingEnvironment.contents = NSColor(srgbRed: 0.51, green: 0.55, blue: 0.60, alpha: 1)
        scene.lightingEnvironment.intensity = 0.34
        if set == .rental {
            scene.fogColor = NSColor(srgbRed: 0.387, green: 0.472, blue: 0.558, alpha: 1)
            scene.fogStartDistance = 4
            scene.fogEndDistance = 87
            scene.fogDensityExponent = 1.12
        }
        if set == .hut {
            let mist = NSColor(srgbRed: 0.36, green: 0.465, blue: 0.525, alpha: 1)
            scene.background.contents = mist
            scene.fogColor = mist
            scene.fogStartDistance = 3.87
            scene.fogEndDistance = 9.8
            scene.fogDensityExponent = 1.45
            scene.lightingEnvironment.intensity = 0.53
        }
        if set == .flute {
            // Soft daylight from the open bank shapes the cheeks and the curved corneas.
            let sky = SCNNode()
            let sun = SCNLight()
            sun.type = .directional
            sun.color = NSColor(srgbRed: 1, green: 0.947, blue: 0.826, alpha: 1)
            sun.intensity = 277
            sun.castsShadow = true
            sun.orthographicScale = 12
            sun.shadowMapSize = CGSize(width: 3072, height: 3072)
            sun.shadowRadius = 6
            sun.shadowSampleCount = 16
            sun.shadowBias = 0.0017
            sun.shadowColor = NSColor(srgbRed: 0.147, green: 0.206, blue: 0.268, alpha: 0.67)
            sky.light = sun
            sky.simdPosition = [-2.5, 5.8, -0.77]
            sky.simdLook(at: [0, 1.2, -3.51])
            scene.rootNode.addChildNode(sky)
            sleeveBounce(in: scene)
            scene.background.contents = NSColor(srgbRed: 0.96, green: 0.976, blue: 0.971, alpha: 1)
            scene.fogColor = NSColor(srgbRed: 0.79, green: 0.91, blue: 0.934, alpha: 1)
            scene.fogStartDistance = 4.11
            scene.fogEndDistance = 41.98
            scene.fogDensityExponent = 1.19
        }
    }

    /// Local return off the white silk. Limit the cone to the hands and the bamboo.
    private static func sleeveBounce(in scene: SCNScene) {
        let lamp = SCNLight()
        lamp.type = .spot
        lamp.color = NSColor(srgbRed: 1, green: 0.806, blue: 0.649, alpha: 1)
        lamp.intensity = 0.081
        lamp.spotInnerAngle = 33
        lamp.spotOuterAngle = 68
        lamp.attenuationStartDistance = 0.08
        lamp.attenuationEndDistance = 0.46
        let bounce = SCNNode()
        bounce.light = lamp
        bounce.simdPosition = [0.151, 1.34, 0.162]
        scene.rootNode.addChildNode(bounce)
        bounce.simdLook(at: [0.233, 1.406, -0.071])
    }
}
