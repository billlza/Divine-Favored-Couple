import Foundation
import simd

/// How far the chest, the neck and the head each turn to look at something.
public struct GazePose: Equatable, Sendable {
    /// Looking straight ahead: nothing turns.
    public static let ahead = GazePose(turning: .zero)

    /// Each joint's turn as (yaw, pitch) in radians: a positive yaw turns to the right, a positive pitch looks up.
    public let chest: SIMD2<Float>
    public let neck: SIMD2<Float>
    public let head: SIMD2<Float>

    /// `turn` shared between the chest, the neck and the head.
    init(turning turn: SIMD2<Float>) {
        chest = turn * GazeSolver.chestShare
        neck = turn * GazeSolver.neckShare
        head = turn * GazeSolver.headShare
    }

    /// How far the eyes end up turned away from straight ahead.
    public var total: SIMD2<Float> { chest + neck + head }
}

/// Turns the upper body towards a point of interest, no further than a neck goes.
public enum GazeSolver {
    public static let yawLimit: Float = 60 * .pi / 180
    public static let pitchLimit: Float = 20 * .pi / 180
    /// The share of the turn each joint takes; together they make the whole.
    public static let chestShare: Float = 0.15
    public static let neckShare: Float = 0.30
    public static let headShare: Float = 0.55
    /// How quickly a gaze turns towards a new direction, per second.
    public static let response: Float = 6

    /// The pose that looks from `eye` towards `target` for a body facing `facing`.
    /// Nil when there is no direction to look in: a value is not finite, or the target is at the eye.
    public static func solve(eye: SIMD3<Float>, facing: Float, target: SIMD3<Float>) -> GazePose? {
        let toTarget = target - eye
        guard facing.isFinite, toTarget.x.isFinite, toTarget.y.isFinite, toTarget.z.isFinite,
              simd_length_squared(toTarget) > 0 else { return nil }
        let level = simd_length(SIMD2(toTarget.x, toTarget.z))
        // Straight above or below, neither side is nearer than the other.
        let yaw = level > 0 ? wrappedAngle(atan2(toTarget.x, -toTarget.z) - facing) : 0
        let pitch = atan2(toTarget.y, level)
        return GazePose(turning: limited(SIMD2(yaw, pitch)))
    }

    /// `turn`, as (yaw, pitch) in radians made of finite numbers, held inside the limits a neck turns within. The yaw is
    /// a direction, which a whole turn more or less leaves the same: it is taken the short way round first.
    static func limited(_ turn: SIMD2<Float>) -> SIMD2<Float> {
        let yaw = wrappedAngle(turn.x)
        return SIMD2(min(yawLimit, max(-yawLimit, yaw)), min(pitchLimit, max(-pitchLimit, turn.y)))
    }
}
