import Foundation
import simd

/// Poses in the chapter's own metre frame (Y up, +Z towards the wash bench).
/// The common scale of the hut, the actor and the marks is applied by RainSet.
struct RetreatPath {
    typealias Point = SIMD3<Float>

    struct Pose {
        let position: Point
        let rotation: simd_quatf

        func point(_ local: Point) -> Point { position + rotation.act(local) }
        func local(_ point: Point) -> Point { rotation.inverse.act(point - position) }
    }

    struct Step {
        let centre: Point
        let yaw: Float

        init(_ x: Float, _ z: Float, _ yaw: Float, floor: Float = -0.004) {
            centre = Point(x, floor, z)
            self.yaw = yaw
        }
    }

    struct Stride {
        let body: Pose
        let left, right: Pose
        let phase: Float
    }

    static let widen: Float = 1.14
    static let lift: Float = 1.6
    static let rise: Float = 2.46
    static let release: Float = 2.88
    static let start: Float = 3.02
    static let beat: Float = 0.255
    static let reverse: Float = 3.94
    static let close: Float = 4.87
    static let shut: Float = 5.43
    static let barred: Float = 5.81
    static let fold: Float = 6.48
    static let rest: Float = 6.99
    static let duration: TimeInterval = 7.15

    // Pass the tub on its forest side, plant short of the raised sill, clear it
    // in one step and brake before the table. The last contacts turn back to the door.
    static let steps: [Step] = [
        Step(3.70, -0.66, 0), Step(3.69, -0.24, -0.14),
        Step(3.49, 0.30, -0.62), Step(3.04, 0.60, -1.30),
        Step(2.47, 0.55, -1.68), Step(1.78, 0.46, -1.64, floor: 0.019),
        Step(1.31, 0.62, -0.81, floor: 0.019), Step(1.28, 0.93, 0.34, floor: 0.019),
        Step(1.29, 1.20, 1.53, floor: 0.019), Step(1.38, 1.26, 2.47, floor: 0.019),
        Step(1.55, 1.13, 2.62, floor: 0.019), Step(1.59, 0.77, 3.14, floor: 0.019),
        Step(1.49, 0.51, 3.94, floor: 0.019), Step(1.53, 0.39, 4.76, floor: 0.019),
        Step(1.58, 0.34, 5.16, floor: 0.019)
    ]

    static func ease(_ t: Float, _ a: Float, _ b: Float) -> Float {
        let u = min(1, max(0, (t - a) / (b - a)))
        return u * u * (3 - 2 * u)
    }

    static func yaw(_ angle: Float) -> simd_quatf { simd_quatf(angle: angle, axis: Point(0, 1, 0)) }
    static func pitch(_ angle: Float) -> simd_quatf { simd_quatf(angle: angle, axis: Point(1, 0, 0)) }
    static func roll(_ angle: Float) -> simd_quatf { simd_quatf(angle: angle, axis: Point(0, 0, 1)) }

    /// Sample contacts in world space. Each planted shoe stays fixed while the
    /// hips pass above it. The trailing shoe also has to clear the raised sill.
    private static func foot(_ phase: Float, left: Bool) -> Pose {
        let sign: Float = left ? 1 : -1
        let parity: Float = left ? 0 : 1
        let next = (floor((phase - parity) * 0.5) + 1) * 2 + parity
        let index = Int(next)
        let from = steps[max(index - 2, 0)]
        let to = steps[min(index, steps.count - 1)]
        let u = min(1, max(0, (phase - next + 1.64) / 1.28))
        let progress = ease(u, 0, 1)
        let reach = Point(sign * 0.094, 0.089, -0.005)
        let a = from.centre + yaw(from.yaw).act(reach)
        let b = to.centre + yaw(to.yaw).act(reach)
        let stepHeight: Float = index == 5 || index == 6 ? 0.228 : 0.146
        let amplitude = min(1, simd_distance(a, b) * 3.3)
        let lift = pow(sin(.pi * u), 2) * amplitude
        let position = a + progress * (b - a) + Point(0, lift * stepHeight, 0)
        let rotation = yaw(from.yaw + progress * (to.yaw - from.yaw)) * pitch(0.42 * sin(2 * .pi * u) * lift)
        return Pose(position: position, rotation: rotation)
    }

    static let hip = Point(0, 0.95, -0.006)

    static func stride(at t: Float) -> Stride {
        let end = steps.count - 1
        let phase = min(Float(end), max(0, (t - start) / beat))
        let k = min(Int(phase), end - 1)
        let u = phase - Float(k)
        let a = steps[k], b = steps[k + 1]
        // Cubic Hermite path. One tangent at each contact avoids a hard change
        // of velocity at the footfalls, especially at the turn around the tub.
        let entering = (b.centre - steps[max(0, k - 1)].centre) * 0.5
        let leaving = (steps[min(end, k + 2)].centre - a.centre) * 0.5
        let centre = a.centre + ease(u, 0, 1) * (b.centre - a.centre)
            + (entering * (1 - u) - leaving * u) * (u * (1 - u))
        let heading = a.yaw + (b.yaw - a.yaw) * u
        let turn = yaw(heading)
        let stand = ease(t, rise, start)
        let speed = stand * (1 - ease(phase, 5.6, 8.9))
        let approaching = phase - 0.65 * (1 - stand)
        let left = foot(approaching, left: true)
        let right = foot(approaching, left: false)
        var hips = centre + turn.act(Point(0.023 * cos(phase * .pi) * speed, 0, 0))
        let lean = 0.28 * speed + 0.47 * (1 - stand) + 0.09 * ease(t, close, close + 0.54)
        let rotation = turn * pitch(lean) * roll(0.061 * sin(phase * .pi) * speed)
        let dip = ease(t, 5.99, 6.54)
        hips.y += 0.405 + 0.485 * stand - 0.63 * dip - 0.036 * cos(phase * 2 * .pi) * speed
        // Limit hip height by both leg spans, including the brief flight phase.
        // Keep a small bend at full extension to avoid flipping the IK pole.
        for (foot, sign) in [(left, Float(1)), (right, Float(-1))] {
            let offset = rotation.act(Point(0.085 * sign, 0, 0))
            let delta = foot.position - (hips + offset)
            let rise = sqrt(max(0, 0.850 * 0.850 - delta.x * delta.x - delta.z * delta.z))
            hips.y = min(hips.y, foot.position.y - offset.y + rise)
        }
        let body = Pose(position: hips - rotation.act(hip), rotation: rotation)
        return Stride(body: body, left: left, right: right, phase: phase)
    }
}

/// A value snapshot lets SwiftUI pause the cue without making every rendered
/// frame an observable state change. All samples are in monotonic media time.
struct WarningClock: Equatable {
    private var start: TimeInterval?
    private var saved: TimeInterval = 0
    var isPlaying: Bool { start != nil }

    mutating func setPlaying(_ playing: Bool, at now: TimeInterval) {
        guard playing != isPlaying else { return }
        saved = elapsed(at: now)
        start = playing ? now : nil
    }

    func elapsed(at now: TimeInterval) -> TimeInterval {
        saved + (start.map { max(0, now - $0) } ?? 0)
    }
}
