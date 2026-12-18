import AppKit
import SceneKit

/// The same props serve the wide forest shot, the warning and the view
/// from inside the door. All positions come from the authored room.
final class WashPlace {
    let outside, inside: SCNNode
    private let basin, latch, light, woodStore: SCNNode
    private let runoff = SCNParticleSystem()
    private let water: SCNMaterial

    init(in set: RainSet) throws {
        outside = try set.required("WashMark")
        inside = try set.required("RefugeMark")
        latch = try set.required("DoorLatch")
        woodStore = try set.required("WoodStore")
        basin = try set.required("WashBasin")
        let lantern = try set.required("EaveLantern")
        let lip = try set.required("RainLip")
        let level = try set.required("Waterline")
        let shared = try set.material("Rainwater", below: level)
        // The adjacent pail shares Rainwater in Blender. Only the rinse
        // surface uses the basin's coordinates and concentric ripples.
        let surfaces = level.childNodes { node, _ in node.geometry?.firstMaterial === shared }
        guard surfaces.count == 1, let surface = surfaces.first?.geometry,
              let film = shared.copy() as? SCNMaterial else { throw StageAssetError.missing("木盆水面") }
        surface.firstMaterial = film
        water = film
        water.shaderModifiers = [.fragment: Self.ripples]
        water.setValue(NSNumber(value: Float.zero), forKey: "washTimeScale")

        light = SCNNode()
        light.name = "PorchLight"
        set.scene.rootNode.addChildNode(light)
        // The lantern and the cool return below the drip line separate
        // the wet hands from the dark staves without lighting the whole path.
        let warm = Self.spill(at: lantern.simdWorldPosition, intensity: 1.98,
                              tint: NSColor(srgbRed: 1, green: 0.603, blue: 0.29, alpha: 1))
        let cool = Self.spill(at: lip.simdWorldPosition + [1.32, 0.08, 1.35], intensity: 2.2,
                              tint: NSColor(srgbRed: 0.679, green: 0.842, blue: 1, alpha: 1))
        light.addChildNode(warm)
        light.addChildNode(cool)
        let returnLight = Self.spill(at: .zero, intensity: 0.86,
                                    tint: NSColor(srgbRed: 1, green: 0.723, blue: 0.46, alpha: 1))
        latch.addChildNode(returnLight)
        returnLight.simdWorldPosition = latch.simdWorldPosition + [-1.02, 0.68, 0.77]
        runoff.emitterShape = SCNBox(width: 0.006, height: 2.83, length: 0.003, chamferRadius: 0)
        runoff.birthLocation = .volume
        runoff.birthDirection = .constant
        runoff.emittingDirection = SCNVector3(lip.simdConvertVector([0.33, -1, 0], from: nil))
        runoff.particleVelocity = 0.5
        runoff.particleVelocityVariation = 0.15
        runoff.acceleration = SCNVector3(0, -9.81, 0)
        runoff.particleLifeSpan = 0.655
        runoff.particleImage = RoofLeak.droplet()
        runoff.particleSize = 0.0036
        runoff.particleSizeVariation = 0.0014
        runoff.stretchFactor = 0.006
        runoff.particleColor = NSColor(srgbRed: 0.74, green: 0.848, blue: 0.968, alpha: 0.43)
        runoff.birthRate = 0
        lip.addParticleSystem(runoff)
    }

    private static func spill(at point: SIMD3<Float>, intensity: CGFloat, tint: NSColor) -> SCNNode {
        let node = SCNNode()
        let lamp = SCNLight()
        lamp.type = .omni
        lamp.intensity = intensity
        lamp.color = tint
        lamp.attenuationStartDistance = 0.16
        lamp.attenuationEndDistance = 1.84
        node.light = lamp
        node.simdPosition = point
        return node
    }

    func stage(outside: Bool, barred: Bool, reducedMotion: Bool) {
        woodStore.isHidden = !outside
        basin.isHidden = !outside && !barred
        latch.isHidden = !barred
        light.isHidden = !outside
        let moving = outside && !reducedMotion
        if !moving && runoff.birthRate > 0 { runoff.reset() }
        runoff.birthRate = moving ? 118 : 0
        water.setValue(NSNumber(value: Float(moving ? 1 : 0)), forKey: "washTimeScale")
    }

    // Millimetre-scale crests catch the lantern as they cross the bowl.
    // Sample in the basin's local plane so the ripples stay put during an orbit.
    private static let ripples = """
        #pragma arguments
        float washTimeScale;
        #pragma body
        float3 p = (scn_node.inverseModelViewTransform * float4(_surface.position, 1.)).xyz;
        float t = scn_frame.time * washTimeScale;
        float d = length(p.xy - float2(-.094, -.064));
        float u = d * 180.0 - 7.9 * t;
        float ring = pow(.5 + .5 * cos(u), 4.) * exp(-d * 13.);
        float fade = 1. - smoothstep(.94, 3.14, fwidth(u));
        _output.color.rgb += float3(.206, .154, .093) * ring * fade;
        """
}
