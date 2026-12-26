import AppKit
import SceneKit

struct RiverWater {
    let reflection: SCNNode
    private let moving: [SCNMaterial]

    init(in bank: RainSet) throws {
        let channels = bank.scene.rootNode.childNodes { node, _ in
            node.geometry?.materials.contains { $0.name == "Silt_green_water" } == true
        }
        let datum = try bank.required("WaterReflectionDatum")
        guard channels.count == 1, let channel = channels.first, let surface = channel.geometry,
              surface.sources(for: .texcoord).count == 1, surface.materials.count == 1,
              let water = surface.firstMaterial?.copy() as? SCNMaterial else {
            throw StageAssetError.missing("溪畔水面")
        }
        // The foam and shallow return are registered to the channel. Keep all three UV fields
        // fixed. Evaluate the same wavefront in world metres here and in the reflection pass.
        for field in [water.diffuse, water.roughness, water.normal] {
            guard field.contents is URL, field.mappingChannel == 0 else {
                throw StageAssetError.missing("溪畔浅滩贴图")
            }
            field.mipFilter = .linear
            field.maxAnisotropy = 6
        }
        water.lightingModel = .physicallyBased
        water.normal.intensity = 0.71
        water.writesToDepthBuffer = false
        water.shaderModifiers = [
            .geometry: """
                #pragma arguments
                float riverMotion;
                #pragma body
                float3 world = (scn_frame.inverseViewTransform * scn_node.modelViewTransform * _geometry.position).xyz;
                float2 p = world.xz * float2(1., -1.);
                float t = scn_frame.time * riverMotion;
                \(Self.waves)
                _geometry.position.z += lift / length(scn_node.modelViewTransform[2].xyz);
                _geometry.normal = normalize(_geometry.normal - float3(slope, 0.0));
                """,
            .fragment: """
                #pragma arguments
                float riverMotion;
                #pragma transparent
                #pragma body
                // The broad ripples and shoals are modelled. Fine ripples stay in scene metres
                // as the camera moves, fading before their period becomes subpixel.
                float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1.0)).xyz;
                float2 river = float2(dot(p.xz, float2(.905, .425)), dot(p.xz, float2(.425, -.905)));
                float2 flow = river - float2(scn_frame.time * riverMotion * .14, 0.0);
                float crest = sin(7.0 * flow.x + 11.4 * flow.y) + .56 * cos(15.4 * flow.x - 4.7 * flow.y);
                float band = flow.y * 62.0 + 2.2 * crest + .64 * sin(flow.x * 23.7 - flow.y * 17.4);
                float streak = sin(1.73 * band + 8.1 * flow.x) * cos(24.2 * flow.x + 10.4 * flow.y);
                float glint = smoothstep(.78, 1.0, sin(band + .41 * streak)) * smoothstep(.2, 1.5, crest + .54 * streak);
                float ripples = .5 + .5 * cos(.43 * band + 2.9 * sin(2.17 * flow.x));
                float visible = 1.0 - smoothstep(.8, 3.2, fwidth(band));
                float facing = saturate(abs(dot(normalize(_surface.normal), normalize(_surface.view))));
                float edge = pow(1.0 - facing, 4.0);
                float3 bed = _surface.diffuse.rgb;
                float foam = smoothstep(.16, .55, bed.r);
                float3 body = bed * (1.19 + .16 * crest);
                body = mix(body, float3(.54, .701, .72), edge * .79);
                _output.color.rgb = mix(_output.color.rgb, body, .49);
                float shimmer = .026 * ripples + .263 * glint + .14 * foam * smoothstep(-.7, .9, streak);
                _output.color.rgb += visible * shimmer * float3(.975, 1.0, .89);
                float broken = smoothstep(-.62, .76, sin(.94 * band + .48 * crest) + .46 * streak);
                _output.color.a = saturate(.44 + .24 * facing + .42 * foam
                                          + visible * (.071 * ripples + .185 * glint + .148 * broken));
                """
        ]
        surface.materials = [water]
        channel.renderingOrder = 3

        // A finite planar reflection observes the actual rocks and banks from the
        // current view. The displaced channel above it supplies the moving surface.
        let mirror = Self.reflector(width: 54, length: 13, falloff: 16,
                                    tint: NSColor(srgbRed: 0.12, green: 0.30, blue: 0.275, alpha: 1))
        let node = SCNNode(geometry: mirror)
        node.name = "Reflected bank"
        // The datum's local X axis follows the river. A SceneKit floor's normal is +Y.
        node.simdPosition = datum.simdWorldPosition
        let crossBank = datum.simdWorldRight
        node.simdEulerAngles.y = -atan2(crossBank.z, crossBank.x)
        bank.scene.rootNode.addChildNode(node)
        let shelves = (1...3).map { "Undercut_alluvial_shelf_" + String($0) }
        let bed = ["Scoured_banks_and_river_bed", "Graded_shingle_and_emergent_boulders", "Rounded_ledge_stones"]
        let clipped = try ReflectionBed(in: bank, below: node, names: bed + shelves, reflectionWarp: Self.reflectionWarp())
        try RiverHabitat.install(in: bank, datum: datum)
        let habitat = try ReflectionBed(in: bank, below: node, names: [RiverHabitat.meshName],
                                        reflectionWarp: Self.reflectionWarp(motion: RiverHabitat.bend))
        reflection = node
        moving = try [water] + clipped.surfaces + habitat.surfaces + Self.willows(in: bank.scene.rootNode)
        stage(reducedMotion: false)
    }

    func stage(reducedMotion: Bool) {
        let rate = NSNumber(value: Float(reducedMotion ? 0 : 1))
        for material in moving { material.setValue(rate, forKey: "riverMotion") }
    }

    // One wave field for the visible crest, its normal and the projected shoreline.
    // Coordinates in the authored mesh are X and Y in metres, with Z pointing up.
    private static let waves = """
        float2 dir = float2(0.905, -0.425);
        float2 crossflow = float2(-dir.y, dir.x);
        float a = 12.0 * dot(p, dir) + 2.5 * dot(p, crossflow) - 1.21 * t;
        float b = 7.5 * dot(p, dir) - 6.0 * dot(p, crossflow) - 0.87 * t;
        float lift = 0.0024 * sin(a) + 0.0015 * sin(b);
        float2 slope = 0.0024 * cos(a) * (12.0 * dir + 2.5 * crossflow)
                     + 0.0015 * cos(b) * (7.5 * dir - 6.0 * crossflow);
        """

    // The reflected camera sees the bank through the surface. Evaluate the slope at
    // that ray's crossing and pin the waterline. The actual bank and shadows stay put.
    private static func reflectionWarp(motion: String = "") -> String {
        """
        #pragma arguments
        float3 axisLevel;
        float riverMotion;
        #pragma body
        \(motion)
        float3 eye = scn_frame.inverseViewTransform[3].xyz;
        if (eye.y < axisLevel.z) {
            float3 world = (scn_frame.inverseViewTransform * scn_node.modelViewTransform * _geometry.position).xyz;
            float height = world.y - axisLevel.z;
            if (height > 0.) {
                float crossing = (axisLevel.z - eye.y) / (world.y - eye.y);
                float2 p = mix(eye.xz, world.xz, crossing) * float2(1., -1.);
                float t = scn_frame.time * riverMotion;
                \(waves)
                float ripple = 28.7 * dot(p, crossflow) + 3.09 * dot(p, dir) - .49 * t + 2.17 * sin(a);
                slope += .015 * cos(ripple) * crossflow;
                float2 side = -2. * min(height, .49) * slope;
                float bounce = 2. * lift - .062 * min(height, .3) * sin(ripple);
                float3 offset = float3(side.x, bounce, -side.y) * smoothstep(0., .061, height);
                _geometry.position.xyz += (scn_node.inverseModelViewTransform * scn_frame.viewTransform * float4(offset, 0.)).xyz;
            }
        }
        """
    }

    private static func willows(in root: SCNNode) throws -> [SCNMaterial] {
        let trees = root.childNodes { node, _ in
            node.geometry?.materials.contains { $0.name == "Willow_fronds" } == true
        }
        guard trees.count == 5 else { throw StageAssetError.missing("溪畔垂柳") }
        var seen = Set<ObjectIdentifier>()
        var surfaces: [SCNMaterial] = []
        for tree in trees {
            guard let mesh = tree.geometry else { throw StageAssetError.missing("柳枝") }
            guard seen.insert(ObjectIdentifier(mesh)).inserted else { continue }
            guard mesh.materials.compactMap(\.name) == ["Willow_bark", "Willow_fronds"] else {
                throw StageAssetError.missing("柳叶与枝干")
            }
            // The fallen log and exposed roots share the original bark. Only live trees bend.
            mesh.materials = try mesh.materials.map { source in
                guard let material = source.copy() as? SCNMaterial, material.shaderModifiers == nil else {
                    throw StageAssetError.missing("柳树材质")
                }
                material.diffuse.mipFilter = .linear
                material.normal.mipFilter = .linear
                material.roughness.mipFilter = .linear
                material.isDoubleSided = source.name == "Willow_fronds"
                material.shaderModifiers = [.geometry: wind]
                return material
            }
            surfaces += mesh.materials
        }
        return surfaces
    }

    // One continuous displacement on both sides of every joint, independent of the UV cuts.
    // Branch reach is measured from the planted root. Wind direction and wavefronts are world-space.
    private static let wind = """
        #pragma arguments
        float riverMotion;
        #pragma body
        float3 p = _geometry.position.xyz;
        float reach = smoothstep(.54, 4.83, length(p.xy)) * smoothstep(.08, .83, p.z);
        float4 world = scn_frame.inverseViewTransform * scn_node.modelViewTransform * float4(p, 1.);
        float4 downwind = float4(-.916, 0., -.401, 0.);
        float x = dot(world.xyz, downwind.xyz);
        float t = scn_frame.time * riverMotion;
        float lag = .57 * x - .49 * world.y;
        float bend = .037 * sin(1.0472 * t - lag) + .013 * sin(1.8326 * t - 1.7 * lag + 1.13);
        float3 local = (scn_node.inverseModelViewTransform * scn_frame.viewTransform * downwind).xyz;
        _geometry.position.xyz += local * (reach * bend * riverMotion);
        """

    static func reflector(width: CGFloat, length: CGFloat, falloff: CGFloat, tint: NSColor) -> SCNFloor {
        let floor = SCNFloor()
        floor.width = width
        floor.length = length
        floor.reflectivity = 0.67
        floor.reflectionFalloffStart = 1
        floor.reflectionFalloffEnd = falloff
        floor.reflectionResolutionScaleFactor = 0.57
        let bed = SCNMaterial()
        bed.lightingModel = .physicallyBased
        bed.diffuse.contents = tint
        bed.roughness.contents = 0.30
        floor.materials = [bed]
        return floor
    }

}
