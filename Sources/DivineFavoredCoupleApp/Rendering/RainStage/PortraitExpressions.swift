import SceneKit

/// USD supplies the blink curve. Dialogue and story state own the other facial channels.
/// Keep the brows on the ridge and the lashes on the lids when returning to a paused chapter.
final class PortraitExpressions {
    private struct Channel {
        let node: SCNNode
        let morpher: SCNMorpher
        let index: Int

        init(_ target: String, on node: SCNNode) throws {
            guard let morpher = node.morpher,
                  let index = morpher.targets.firstIndex(where: { $0.name == target })
            else { throw StageAssetError.missing(target) }
            self.node = node
            self.morpher = morpher
            self.index = index
        }

        var path: String { "morpher.weights[\(index)]" }

        var keys: [String] {
            node.animationKeys.filter { node.animationPlayer(forKey: $0)?.animation.keyPath == path }
        }

        func takeControl() {
            for key in keys { node.removeAnimation(forKey: key) }
        }

        func set(_ weight: CGFloat) {
            morpher.setWeight(weight, forTargetAt: index)
        }
    }

    private enum Gaze: Equatable {
        case animated, open, closed, saluting, asking(TimeInterval)
    }

    private struct Lid {
        let closure: Channel
        let arc: Channel

        init(_ node: SCNNode) throws {
            closure = try Channel("Blink", on: node)
            arc = try Channel("LidArc", on: node)
        }
    }

    /// SceneKit can import the lashes without their curves. Read both tracks on
    /// the face once, then share each with the matching slot on both lash rows.
    private struct Track {
        let animation: SCNAnimation
        let initial: CGFloat

        init(_ source: Channel) throws {
            let keys = source.keys
            guard keys.count == 1, let key = keys.first,
                  let curve = source.node.animationPlayer(forKey: key)?.animation,
                  curve.duration.isFinite, curve.duration > 0 else {
                throw StageAssetError.missing("清然眨眼动画 " + source.path)
            }
            animation = curve
            initial = source.morpher.weight(forTargetAt: source.index)
        }
    }

    private static let blinkKey = "portrait-blink"
    private static let arcKey = "portrait-lid-arc"
    private static let waitKey = "await-permission"
    private let lids: [Lid]
    private let speech: [Channel]
    private let enamel: SCNMaterial
    private let frown: [Channel]
    private let composed: Channel
    private let blink, arc: Track
    private var gaze: Gaze?

    init(actor: SCNNode) throws {
        let parts = actor.childNodes { node, _ in node.morpher != nil }
        func mesh(_ name: String) throws -> SCNNode {
            let found = parts.filter { $0.geometry?.name == name }
            guard found.count == 1, let node = found.first else { throw StageAssetError.missing(name) }
            return node
        }
        let head = try mesh("Qingran_complexion")
        let lid = try Lid(head)
        let lashes = try ["Live_lashes_upper", "Live_lashes_lower"].map { try Lid(mesh($0)) }
        blink = try Track(lid.closure)
        arc = try Track(lid.arc)
        guard abs(arc.animation.duration - blink.animation.duration) < 0.0001,
              lashes.allSatisfy({ $0.closure.path == lid.closure.path && $0.arc.path == lid.arc.path })
        else { throw StageAssetError.missing("清然眼睑与睫毛动画不同步") }
        lids = [lid] + lashes
        let brows = try ["Brush_brow_R", "Brush_brow_L", "Sable_eyebrows"].map(mesh)
        frown = try ([head] + brows).map { try Channel("Pain", on: $0) }
        composed = try Channel("Composed", on: head)
        let teeth = try mesh("Teeth")
        let tongue = try mesh("GumsTongue")
        speech = try [head, teeth, tongue].map { try Channel("Speak", on: $0) }
        // The closed mouth still exposes a sliver of teeth beside the flute.
        // Both sets must carry the same baked occlusion and opening response.
        guard let tooth = teeth.geometry?.firstMaterial, tooth.name == "Enamel",
              let tissue = tongue.geometry?.firstMaterial, tissue.name == "Gums_and_tongue"
        else { throw StageAssetError.missing("清然说话口型材质") }
        for material in [tooth, tissue] {
            guard let color = material.diffuse.contents as? URL,
                  let roughness = material.roughness.contents as? URL, color != roughness,
                  material.diffuse.mappingChannel == 0, material.roughness.mappingChannel == 0,
                  material.roughness.textureComponents == .red
            else { throw StageAssetError.missing("清然口型的颜色和粗糙度贴图") }
            material.diffuse.mipFilter = .linear
            material.roughness.mipFilter = .linear
        }
        RainLights.enamel(tooth)
        enamel = tooth
        for lid in lids {
            lid.closure.takeControl()
            lid.arc.takeControl()
        }
        for channel in speech + frown + [composed] { channel.takeControl() }
        look(.animated)
    }

    func articulate(_ amount: Double) {
        let opening = min(1, max(0, amount * 1.5))
        for channel in speech { channel.set(opening) }
        enamel.setValue(NSNumber(value: Float(opening)), forKey: "opening")
    }

    func brace(at t: Float) {
        let recoil = WindowSalute.recoil(t)
        let strain = 0.14 * recoil + 0.26 * RetreatPath.weightOnTable(t) + 0.32 * RetreatPath.flinch(t)
        let relief = RetreatPath.ease(t, WindowSalute.watch, WindowSalute.kneel)
            - RetreatPath.ease(t, RefugePath.lift, RetreatPath.rest)
        for channel in frown { channel.set(CGFloat(0.52 + strain - 0.39 * relief)) }
        let recovering = (RefugePath.sit..<RetreatPath.rest).contains(t)
        guard recovering || (WindowSalute.watch..<RefugePath.lift).contains(t) else {
            if gaze == .saluting { look(.animated) }
            return
        }
        look(.saluting)
        let blink = RetreatPath.ease(t, 17.29, 17.38) - RetreatPath.ease(t, 17.38, 17.55)
        let prayer = RetreatPath.ease(t, 21.25, 21.73) - RetreatPath.ease(t, 24.19, WindowSalute.upright)
        let exhale = RetreatPath.ease(t, 31.82, 32.11) - RetreatPath.ease(t, 32.39, 32.93)
        let squint = 0.18 * recoil
        let closure = CGFloat(squint + (1 - squint) * blink + prayer + exhale)
        for lid in lids {
            lid.closure.set(closure)
            lid.arc.set(4 * closure * (1 - closure))
        }
    }

    func stage(fearful: Bool, wary: Bool, asking: Bool, take: TimeInterval, reducedMotion: Bool) {
        let tension: CGFloat = fearful ? 0.84 : (wary ? 0.52 : 0)
        for channel in frown { channel.set(tension) }
        composed.set(fearful || wary ? 1 : 0.16)
        if reducedMotion {
            look(asking ? .closed : .open)
        } else {
            look(asking ? .asking(take) : .animated)
        }
    }

    private func look(_ next: Gaze) {
        guard next != gaze else { return }
        gaze = next
        for lid in lids {
            let node = lid.closure.node
            node.removeAction(forKey: Self.waitKey)
            node.removeAnimation(forKey: Self.blinkKey)
            node.removeAnimation(forKey: Self.arcKey)
            lid.closure.set(next == .closed ? 1 : (next == .animated ? blink.initial : 0))
            lid.arc.set(next == .animated ? arc.initial : 0)
            switch next {
            case .animated:
                node.addAnimation(blink.animation, forKey: Self.blinkKey)
                node.addAnimation(arc.animation, forKey: Self.arcKey)
            case .open, .closed, .saluting:
                break
            case .asking(let duration):
                let index = lid.closure.index
                let arcIndex = lid.arc.index
                let close = SCNAction.customAction(duration: 0.32) { part, elapsed in
                    let t = min(1, elapsed / 0.32)
                    let closure = t * t * (3 - 2 * t)
                    part.morpher?.setWeight(closure, forTargetAt: index)
                    part.morpher?.setWeight(4 * closure * (1 - closure), forTargetAt: arcIndex)
                }
                node.runAction(.sequence([.wait(duration: duration), close]), forKey: Self.waitKey)
            }
        }
    }
}
