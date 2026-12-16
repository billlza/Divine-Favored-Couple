import SceneKit

/// The fingers, eyelids and flute make one continuous take. Keep SceneKit's
/// native animation clock for both the main renderer and the handheld camera.
final class RiverPerformance {
    private let tracks: [SCNAnimationPlayer]

    init(in room: RainSet) throws {
        guard let actor = room.actor else { throw StageAssetError.missing("演奏骨架") }
        let rig = try room.required("LiQingran_anatomical_rig")
        let tube = try room.required("FlutePerformance")
        guard rig.animationKeys.count == 1, let action = rig.animationKeys.first,
              let bones = rig.animationPlayer(forKey: action)?.animation,
              let motion = tube.animationPlayer(forKey: "transform")?.animation else {
            throw StageAssetError.missing("演奏动作")
        }
        try Self.align(motion, on: tube, with: bones)

        // Capture the authored channels once, after the lash curves are installed.
        var channels: [(SCNNode, String)] = []
        actor.enumerateHierarchy { node, _ in
            for key in node.animationKeys { channels.append((node, key)) }
        }
        tracks = try channels.map { node, key in
            guard let track = node.animationPlayer(forKey: key) else { throw StageAssetError.missing("演奏动画轨") }
            return track
        }
    }

    /// Blender frames 1...577 span 576 intervals. The USD importer starts
    /// the skeleton at its first sample but can include time code zero for a
    /// node transform. Correct both the leading hold and the repeat period.
    private static func align(_ motion: SCNAnimation, on tube: SCNNode, with bones: SCNAnimation) throws {
        let frame = 1.0 / 24
        let precision = 0.00001
        let lead = motion.duration - bones.duration
        guard bones.duration.isFinite, bones.duration > 0, lead.isFinite,
              motion.startDelay == 0, motion.timeOffset == 0,
              bones.startDelay == 0, bones.timeOffset == 0 else { throw StageAssetError.missing("横笛动作时间") }
        if abs(lead) <= precision { return }
        // The wrapped position track already spans the correct interval.
        // An offset on the group would lose the last interpolated subframe.
        guard abs(lead - frame) <= precision,
              let group = CAAnimation(scnAnimation: motion) as? CAAnimationGroup,
              let parts = group.animations, parts.count == 1, let curve = parts.first as? CAKeyframeAnimation,
              curve.keyPath == "position", abs(curve.duration - bones.duration) <= precision,
              let times = curve.keyTimes, times.count == curve.values?.count,
              times.first == 0, times.last == 1, abs(Double(times.count - 1) * frame - bones.duration) <= precision
        else { throw StageAssetError.missing("横笛与手部动作不同步") }

        let aligned = SCNAnimation(caAnimation: curve)
        aligned.startDelay = 0
        aligned.repeatCount = motion.repeatCount
        aligned.isRemovedOnCompletion = motion.isRemovedOnCompletion
        tube.removeAnimation(forKey: "transform")
        tube.addAnimation(aligned, forKey: "transform")
    }

    func restart() {
        for track in tracks {
            track.stop()
            track.play()
        }
    }
}
