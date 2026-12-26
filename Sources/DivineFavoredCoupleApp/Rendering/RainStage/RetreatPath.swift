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
    // She has just enough time for two attempts at dragging the table.
    static let grip: Float = 6.89
    static let drag: Float = 7.16
    static let recoil: Float = 8.53
    static let retreat: Float = 8.75
    static let window: Float = 11.05
    static let doorStrike: Float = 11.42
    static let windowStrike: Float = 13.23
    static let pursuit: Float = 14.42
    static let lastStrike: Float = 15.42
    static let rest: Float = 33.03
    static let duration: TimeInterval = 33.5

    // Pass the tub on its forest side, plant short of the raised sill, clear it
    // in one step and brake before the table. The last contacts turn back to the door.
    static let steps: [Step] = [
        Step(3.70, -0.66, 0), Step(3.69, -0.24, -0.14),
        Step(3.49, 0.30, -0.62), Step(3.04, 0.60, -1.30),
        Step(2.47, 0.55, -1.68), Step(1.78, 0.46, -1.64, floor: 0.019),
        Step(1.31, 0.62, -0.81, floor: 0.019), Step(1.28, 0.93, 0.34, floor: 0.019),
        Step(1.29, 1.20, 1.53, floor: 0.019), Step(1.38, 1.26, 2.47, floor: 0.019),
        Step(1.55, 1.13, 2.62, floor: 0.019), Step(1.59, 0.77, 3.14, floor: 0.019),
        Step(1.49, 0.51, 3.94, floor: 0.019), Step(1.37, 0.49, 4.47, floor: 0.019),
        Step(1.32, 0.44, 4.71, floor: 0.019), Step(1.40, 0.58, 4.60, floor: 0.019),
        Step(1.49, 0.76, 4.56, floor: 0.019), Step(1.60, 0.93, 4.68, floor: 0.019),
        Step(1.64, 0.51, 3.33, floor: 0.019), Step(1.55, 0.12, 3.45, floor: 0.019),
        Step(1.30, -0.042, 4.42, floor: 0.019), Step(0.90, -0.063, 4.63, floor: 0.019),
        Step(0.46, -0.046, 4.65, floor: 0.019), Step(0.01, -0.060, 4.57, floor: 0.019),
        Step(-0.34, -0.104, 4.05, floor: 0.019), Step(-0.607, -0.151, 3.05, floor: 0.019),
        Step(-0.741, -0.175, 1.93, floor: 0.019), Step(-0.784, -0.214, 1.16, floor: 0.019)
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
        // Both feet have to be down at the two holds and at the window.
        let afterHold = index == 15 || index == 18
        let last = index == steps.count
        let begin = next - (afterHold ? 1 : 1.64)
        let finish = last ? next - 1 : next - 0.36
        let u = min(1, max(0, (phase - begin) / (finish - begin)))
        let progress = ease(u, 0, 1)
        let reach = Point(sign * 0.094, 0.089, -0.005)
        let a = from.centre + yaw(from.yaw).act(reach)
        let b = to.centre + yaw(to.yaw).act(reach)
        let stepHeight: Float = index == 5 || index == 6 ? 0.228 : (index >= 13 ? 0.074 : 0.146)
        let amplitude = min(1, simd_distance(a, b) * 3.3)
        let lift = pow(sin(.pi * u), 2) * amplitude
        let position = a + progress * (b - a) + Point(0, lift * stepHeight, 0)
        let rotation = yaw(from.yaw + progress * (to.yaw - from.yaw)) * pitch(0.42 * sin(2 * .pi * u) * lift)
        return Pose(position: position, rotation: rotation)
    }

    static let hip = Point(0, 0.95, -0.006)

    static func dragging(_ t: Float) -> Float {
        // The legs stick on the wet floor between the first tug and the second.
        0.37 * ease(t, drag, 7.59) + 0.63 * ease(t, 7.82, 8.47)
    }

    static func weightOnTable(_ t: Float) -> Float {
        ease(t, 6.15, grip) * (1 - ease(t, recoil, 8.93))
    }

    static func flinch(_ t: Float) -> Float {
        func jolt(_ beginning: Float) -> Float {
            ease(t, beginning, beginning + 0.11) * (1 - ease(t, beginning + 0.11, beginning + 0.71))
        }
        return 0.55 * jolt(recoil) + jolt(doorStrike) + 0.88 * jolt(windowStrike) + 0.42 * jolt(lastStrike)
    }

    private static func phase(at t: Float) -> Float {
        if t < drag { return min(14, max(0, (t - start) / beat)) }
        if t < retreat { return 14 + 3 * dragging(t) }
        return 17 + 10 * min(1, (t - retreat) / (window - retreat))
    }

    static func stride(at t: Float) -> Stride {
        let end = steps.count - 1
        let phase = phase(at: t)
        let k = min(Int(phase), end - 1)
        let u = phase - Float(k)
        let a = steps[k], b = steps[k + 1]
        // Cubic Hermite path. One tangent at each contact avoids a hard change
        // of velocity at the footfalls, especially at the turn around the tub.
        let entering = (b.centre - steps[max(0, k - 1)].centre) * 0.5
        let leaving = (steps[min(end, k + 2)].centre - a.centre) * 0.5
        let displacement: Point = ease(u, 0, 1) * (b.centre - a.centre)
        let remaining: Float = 1 - u
        let tangent: Point = entering * remaining - leaving * u
        let centre: Point = a.centre + displacement + tangent * (u * remaining)
        let heading = a.yaw + (b.yaw - a.yaw) * u
        let turn = yaw(heading)
        let stand = ease(t, rise, start)
        let dash = ease(t, retreat, 9.31) * (1 - ease(t, 10.17, window))
        let speed = stand * (1 - ease(phase, 5.6, 8.9)) + 0.56 * dash
        let approaching = phase - 0.65 * (1 - stand)
        let left = foot(approaching, left: true)
        let right = foot(approaching, left: false)
        var hips = centre + turn.act(Point(0.023 * cos(phase * .pi) * speed, 0, 0))
        let pull = weightOnTable(t)
        let brace = ease(t, close, close + 0.54) * (1 - ease(t, 6.1, grip))
        let effort = sin(.pi * ease(t, drag, 7.68)) + sin(.pi * ease(t, 7.78, 8.49))
        let startle = flinch(t)
        let lean = 0.28 * speed + 0.47 * (1 - stand) + 0.09 * brace
            + pull * (0.64 - 0.17 * effort) + 0.18 * startle + 0.066 * ease(t, 10.62, window)
        let rotation = turn * pitch(lean) * roll(0.061 * sin(phase * .pi) * speed)
        let dip = (0.131 + 0.071 * effort) * pull + 0.085 * startle + 0.06 * ease(t, 10.68, window)
        hips.y += 0.405 + 0.485 * stand - dip - 0.036 * cos(phase * 2 * .pi) * speed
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
