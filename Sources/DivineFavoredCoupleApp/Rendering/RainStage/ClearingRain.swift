import AppKit
import SceneKit

/// The hollows cut in the relief expose one shallow sheet of water. Their
/// silhouettes and the reflection are tied to the actual clay surface.
final class ClearingRain {
    let reflection: SCNNode
    private let field = SCNNode()
    private let runoff: SCNNode
    private let film, bracken: SCNMaterial
    private let bed: ReflectionBed

    init(in hut: RainSet) throws {
        let ferns = try hut.required("Rain_ferns")
        let bank = ferns.childNodes { node, _ in node.geometry?.name == "Rain_ferns" }
        guard bank.count == 1, let fronds = bank.first?.geometry, fronds.materials.count == 1,
              let leaves = fronds.firstMaterial, leaves.name == "Wet_alder",
              let finish = leaves.copy() as? SCNMaterial else { throw StageAssetError.missing("林下蕨叶") }
        bracken = finish
        bracken.isDoubleSided = true
        bracken.shaderModifiers = [.geometry: Self.gust]
        bracken.setValue(NSNumber(value: Float.zero), forKey: "rainTimeScale")
        fronds.firstMaterial = finish
        runoff = try hut.required("TrailRunoff")
        let layers = runoff.childNodes { node, _ in node.geometry?.firstMaterial?.name == "Standing_water" }
        guard layers.count == 1, let pool = layers.first, let mesh = pool.geometry, mesh.materials.count == 1 else {
            throw StageAssetError.missing("林间雨水")
        }
        let bounds = mesh.boundingBox
        let corner = pool.convertPosition(bounds.min, to: nil)
        let opposite = pool.convertPosition(bounds.max, to: nil)
        let width = abs(opposite.x - corner.x), length = abs(opposite.z - corner.z)
        guard width > 4, length > 5, abs(corner.y - opposite.y) < 0.0001 else {
            throw StageAssetError.missing("林间雨水高度")
        }
        let mirror = RiverWater.reflector(width: width, length: length, falloff: 3.7,
                                         tint: NSColor(srgbRed: 0.173, green: 0.188, blue: 0.195, alpha: 1))
        mirror.reflectionResolutionScaleFactor = 0.54
        mirror.reflectivity = 0.70
        reflection = SCNNode(geometry: mirror)
        reflection.name = "Reflected pines"
        reflection.castsShadow = false
        reflection.simdPosition = runoff.simdWorldPosition - SIMD3(0, 0.0007, 0)
        field.addChildNode(reflection)
        hut.scene.rootNode.addChildNode(field)
        bed = try ReflectionBed(in: hut, below: reflection, names: ["Saturated_trail"])
        film = SCNMaterial()
        film.name = "Standing_water"
        film.lightingModel = .constant
        film.diffuse.contents = NSColor(srgbRed: 0.22, green: 0.287, blue: 0.34, alpha: 1)
        film.writesToDepthBuffer = false
        film.shaderModifiers = [.fragment: Self.rings]
        film.setValue(NSNumber(value: Float.zero), forKey: "rainTimeScale")
        mesh.materials = [film]
        pool.castsShadow = false
        pool.renderingOrder = 2

        // A little bounced light under the eaves keeps the dark muzzles readable.
        let spill = SCNNode()
        let lamp = SCNLight()
        lamp.type = .spot
        lamp.spotInnerAngle = 48
        lamp.spotOuterAngle = 99
        lamp.attenuationStartDistance = 0.42
        lamp.attenuationEndDistance = 6.3
        lamp.intensity = 4.6
        lamp.color = NSColor(srgbRed: 0.895, green: 0.911, blue: 1.0, alpha: 1)
        spill.light = lamp
        field.addChildNode(spill)
        spill.simdPosition = [2.91, 1.24, 0.49]
        spill.simdLook(at: [4.16, 0.82, -2.54])
    }

    func stage(outside: Bool, reducedMotion: Bool) {
        bed.expose(outside)
        field.isHidden = !outside
        runoff.isHidden = !outside
        let flow = NSNumber(value: Float(reducedMotion || !outside ? 0 : 1))
        film.setValue(flow, forKey: "rainTimeScale")
        bracken.setValue(flow, forKey: "rainTimeScale")
    }

    // The fern mesh uses the same Z-up metre axes as the trail. Root
    // vertices below the soil and the first few centimetres stay fixed.
    private static let gust = """
        #pragma arguments
        float rainTimeScale;
        #pragma body
        float3 p = _geometry.position.xyz;
        float flex = smoothstep(.035, .504, p.z);
        float phase = dot(p.xy, float2(3.1, -.76)) - 3.91 * p.z;
        float t = scn_frame.time * rainTimeScale;
        float gust = sin(1.98*t - phase) + .32 * sin(4.62*t - .71*phase);
        _geometry.position.xyz += float3(-.029, .006, -.009) * (flex * gust * rainTimeScale);
        """

    private static let rings = """
        #pragma arguments
        float rainTimeScale;
        #pragma transparent
        #pragma body
        float3 p = (scn_frame.inverseViewTransform * float4(_surface.position, 1.0)).xyz;
        float t = scn_frame.time * rainTimeScale;
        float rings = 0.0;
        for (int layer = 0; layer < 2; layer++) {
            float2 u = layer == 0 ? p.xz : float2(0.8 * p.x + 0.6 * p.z, -0.6 * p.x + 0.8 * p.z);
            u *= layer == 0 ? 3.65 : 4.70;
            float2 tile = floor(u);
            float3 seed = fract(float3(tile.x, tile.y, tile.x) * float3(.1031, .11369, .13787));
            seed += dot(seed, seed.yzx + 19.19);
            seed = fract((seed.xxy + seed.yzz) * seed.zyx);
            float age = fract(seed.z + t * (1.21 + seed.y));
            float2 r = fract(u) - 0.5 - (seed.xy - 0.5) * .32;
            float radius = length(r);
            float front = 0.302 * age;
            float width = .010 + .56 * fwidth(radius);
            float a = (radius - front) / width;
            float b = (radius - front + .048) / width;
            float energy = smoothstep(0., .08, age) * (1. - smoothstep(.08,1.,age));
            rings += (exp(-a*a) + .35 * exp(-b*b)) * energy * (.013 / width);
        }
        // With a constant lighting model the fragment need not receive a view vector.
        float facing = saturate(abs(normalize(scn_frame.inverseViewTransform[3].xyz - p).y));
        float fresnel = .021 + .979 * pow(1. - facing, 5.);
        float slope = .5 + .5 * sin(dot(p.xz, float2(15.1, 7.89)) + sin(p.z*41. + t*.89));
        _output.color.rgb = mix(float3(.036,.059,.077), float3(.18,.257,.32), .16 * slope + .68 * fresnel);
        _output.color.rgb += float3(.11,.162,.215) * rings;
        _output.color.a = .31 + .18 * facing + .30 * saturate(rings);
        """
}
