import AppKit
import SceneKit

/// The single character over the meal belongs to the table in 3D. The two
/// reply cameras catch it at different heights on its way up.
final class MealConsent {
    private struct Shot: Equatable {
        let raised: Bool
        let still: Bool

        init?(_ moment: RentalMoment, reducedMotion: Bool) {
            guard case let .reply(choice) = moment else { return nil }
            raised = choice == .voice
            still = reducedMotion
        }
    }

    private static let key = "meal-consent"
    // The brush surface is in local metres, so the gold has the same scale
    // in a close-up and in the handset. Fade the finest strands before aliasing.
    private static let gilding = """
        #pragma body
        float3 local = (scn_node.inverseModelViewTransform * float4(_surface.position, 1.0)).xyz;
        float2 p = local.xz * 1000.0;
        float warp = 0.77 * sin(p.y * .137 + p.x * .12) + 0.46 * sin(.07 * p.y - .149 * p.x);
        float grain = .34 * p.x + .19 * p.y + 2.3 * warp;
        float silk = 1.72 * p.x - .31 * p.y + 2.76 * warp;
        float vein = .5 + .5 * cos(grain + 1.06 * sin(1.7 * grain));
        float glimmer = (.5 + .5 * sin(silk)) * (1.0 - smoothstep(.9, 3.2, fwidth(silk)));
        float rim = 1.0 - saturate(abs(dot(normalize(_surface.normal), normalize(_surface.view))));
        float gradient = smoothstep(-68.0, 59.0, p.y + warp * 14.0);
        float illumination = saturate(gradient * .65 + vein * .26 + .18 * glimmer + rim * .67);
        float3 pigment = mix(float3(.45, .103, .017), float3(1.37, .802, .227), illumination);
        _output.color.rgb = .072 * _output.color.rgb + pigment + rim * float3(.59, .481, .242);
        """
    private let reflection = SCNLight()
    private let root: SCNNode
    private let origin, right, up: SIMD3<Float>
    private let strokes: [SCNNode]
    private let motes: SCNNode
    private var current: Shot?

    init(_ set: RainSet) throws {
        let group = try set.required("MealConsent")
        func element(_ name: String) throws -> SCNNode {
            guard let node = group.childNode(withName: name, recursively: true) else { throw StageAssetError.missing(name) }
            node.castsShadow = false
            return node
        }
        root = group
        // Record the rise in table space before the chapter is placed in metres.
        guard let table = group.parent else { throw StageAssetError.missing("MealConsent") }
        origin = group.simdPosition
        right = table.simdConvertVector([1, 0, 0], from: nil)
        up = table.simdConvertVector([0, 1, 0], from: nil)
        strokes = try (0..<5).map { try element("KeStroke" + String($0)) }
        motes = try element("KeMotes")
        for stroke in strokes {
            let ink = try set.material("Gilded_ink", below: stroke)
            ink.shaderModifiers = [.fragment: Self.gilding]
        }
        reflection.type = .omni
        reflection.color = NSColor(srgbRed: 1, green: 0.68, blue: 0.27, alpha: 1)
        reflection.intensity = 0
        reflection.attenuationStartDistance = 0.055
        reflection.attenuationEndDistance = 0.32
        group.light = reflection
        group.isHidden = true
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        let shot = Shot(moment, reducedMotion: reducedMotion)
        guard shot != current else { return }
        current = shot
        for part in strokes + [root, motes] {
            part.removeAction(forKey: Self.key)
            part.opacity = 1
        }
        reflection.intensity = 0
        root.isHidden = shot == nil
        guard let shot else { return }
        let centre = shot.raised ? origin - 0.046 * right + 0.298 * up : origin
        root.simdPosition = centre
        let radiance: CGFloat = 0.028
        guard !shot.still else {
            reflection.intensity = radiance
            return
        }

        for (i, stroke) in strokes.enumerated() {
            stroke.opacity = 0
            let delay = 0.05 + Double(i) * 0.078
            stroke.runAction(.sequence([.wait(duration: delay), .fadeIn(duration: 0.125)]), forKey: Self.key)
        }
        motes.opacity = 0
        motes.runAction(.fadeIn(duration: 0.47), forKey: Self.key)
        let length = 2.2
        let rise = SCNAction.customAction(duration: length) { [right, up] node, elapsed in
            let t = Float(elapsed) / Float(length)
            node.simdPosition = centre + (0.009 * sin(.pi * t)) * right + (0.068 * t - 0.024) * up
            let fade = min(1, max(0, (1 - t) / 0.36))
            node.opacity = CGFloat(fade * fade * (3 - 2 * fade))
            node.light?.intensity = radiance * node.opacity * min(1, elapsed * 1.9)
        }
        root.runAction(.sequence([rise, .hide()]), forKey: Self.key)
    }
}
