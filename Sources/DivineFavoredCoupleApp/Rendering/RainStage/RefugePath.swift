import simd

/// From the first look through the lattice to the seated dialogue. The
/// floor, footsteps and hips are in the hut's metre frame. Sampling is
/// independent of frame order, including the two camera sizes on a phone.
struct RefugePath {
    typealias Path = RetreatPath
    typealias Point = Path.Point
    typealias Pose = Path.Pose
    typealias Shot = ShelterDefence.Shot

    static let turn: Float = 18.19
    static let lower: Float = 18.65
    static let lift: Float = 25.15
    static let walk: Float = 26.84
    static let arrive: Float = 30.98
    static let sit: Float = 31.18
    static let seated: Float = 32.78

    // The bed and the dragged table leave a narrow passage on the
    // centreline. Shorten the last steps before turning her back to the bar.
    private static let steps = [
        Path.Step(-0.809, -0.013, 1.61, floor: 0.019),
        Path.Step(-0.536, -0.032, 1.58, floor: 0.019),
        Path.Step(-0.206, -0.046, 1.61, floor: 0.019),
        Path.Step(0.141, -0.038, 1.55, floor: 0.019),
        Path.Step(0.499, -0.012, 1.49, floor: 0.019),
        Path.Step(0.838, -0.006, 1.55, floor: 0.019),
        Path.Step(1.177, 0.026, 1.39, floor: 0.019),
        Path.Step(1.483, 0.101, 1.05, floor: 0.019),
        Path.Step(1.533, 0.205, 0.39, floor: 0.019),
        Path.Step(1.546, 0.272, -0.41, floor: 0.019),
        Path.Step(1.580, 0.307, -1.103, floor: 0.019)
    ]

    static let stepDuration = (arrive - walk) / Float(steps.count)

    let time: Float
    let stride: Path.Stride
    /// Centre of the waistband before leaning, and the direction of the shins.
    let support: Point
    let heading: simd_quatf
    let prayer: WindowSalute?
    let kneeling, sitting, swing, breath: Float

    var body: Pose { stride.body }

    init?(_ t: Float, refuge: Pose) {
        guard t >= WindowSalute.watch else { return nil }
        time = t
        prayer = WindowSalute(t)
        let turn = Path.ease(t, Self.turn, 19.46)
        let down = Path.ease(t, Self.lower, WindowSalute.kneel)
        // Rock forward to plant the right foot before asking it to
        // lift the torso. Decelerate again as her back meets the door.
        let push = Path.ease(t, Self.lift, 25.90)
        let up = 0.128 * push + 0.872 * Path.ease(t, 25.65, Self.walk)
        let seat = Path.ease(t, Self.sit, Self.seated)
        let settle = 0.91 * seat + 0.09 * Path.ease(t, 32.34, Path.rest)
        kneeling = down - up
        sitting = settle
        let begin = Path.stride(at: Path.window)
        let start = begin.body.point(Path.hip)
        let end = refuge.point(Path.hip)
        let step = Self.crossing(t)
        let pace = Path.ease(t, Self.walk, Self.walk + 0.57) * (1 - Path.ease(t, 29.44, Self.arrive))
        swing = pace * sin(.pi * step.phase)
        let folding = sin(.pi * down)
        let lifting = sin(.pi * Path.ease(t, Self.lift, Self.walk))
        // The shoulders lead both changes of support. Release the lean
        // gradually as the foot takes weight, then as her back finds the bar.
        let press = sin(.pi * Path.ease(t, Self.lift, 26.42))
        let reach = sin(.pi * Path.ease(t, 31.10, 32.59))
        let effort = folding + lifting
        let shift = sin(.pi * seat)
        breath = effort + 0.62 * shift
        let turnInPlace = Path.yaw(1.16 + (WindowSalute.direction - 1.16) * turn)
        heading = simd_slerp(turnInPlace, step.rotation, up)
        let towardsDoor = step.position + step.rotation.act(Point(0.019 * swing, 0, 0))
        let lowered = Self.mix(start, WindowSalute.anchor, down)
        let pelvis = Self.mix(Self.mix(lowered, towardsDoor, up), end, settle)
        // Move over the supporting leg as the other one tucks under.
        // Finish with a small lean towards the hand that met the bar.
        let balance = -0.033 * sin(2 * .pi * down) - 0.036 * sin(2 * .pi * up)
        let transfer = 0.049 * lifting * push + 0.027 * shift
        support = pelvis + heading.act(Point(balance + transfer, 0, 0.042 * effort + 0.027 * press + 0.088 * shift))
        let bend = 0.066 - 0.047 * down + 0.08 * Path.ease(t, WindowSalute.rise, WindowSalute.upright)
        let lean = bend - 0.029 * WindowSalute.recoil(t) + 0.29 * folding + 0.285 * lifting + 0.152 * press
            + 0.026 * pace + 0.32 * shift + 0.17 * reach
        let facing = heading * Path.pitch(lean) * Path.roll(0.033 * swing - 0.87 * transfer)
        let rotation = simd_slerp(facing, refuge.rotation, settle)
        let torso = prayer?.body ?? Pose(position: support - rotation.act(Path.hip), rotation: rotation)
        let left = Self.foot(t, sign: 1, from: begin.left, phase: step.phase, seat: end)
        let right = Self.foot(t, sign: -1, from: begin.right, phase: step.phase, seat: end)
        stride = Path.Stride(body: torso, left: left, right: right, phase: step.phase)
    }

    private static func mix(_ a: Point, _ b: Point, _ u: Float) -> Point { a + (b - a) * u }

    private static func crossing(_ t: Float) -> (position: Point, rotation: simd_quatf, phase: Float) {
        let last = steps.count - 1
        // One extra beat lets the trailing foot close beside the lead.
        let phase = simd_clamp((t - walk) / stepDuration, 0, Float(steps.count))
        let k = min(Int(phase), last - 1)
        let u = min(phase - Float(k), 1)
        let a = steps[k], b = steps[k + 1]
        let tangentA = k == 0 ? Point.zero : 0.5 * (b.centre - steps[k - 1].centre)
        let tangentB = k + 1 == last ? Point.zero : 0.5 * (steps[k + 2].centre - a.centre)
        let centre = mix(a.centre, b.centre, Path.ease(u, 0, 1))
            + (tangentA * (1 - u) - tangentB * u) * (u * (1 - u))
        let height = 0.871 - 0.017 * pow(sin(.pi * phase), 2)
        let yaw = a.yaw + (b.yaw - a.yaw) * Path.ease(u, 0, 1)
        return (centre + Point(0, height, 0), Path.yaw(yaw), phase)
    }

    private static func foot(_ t: Float, sign: Float, from: Pose, phase: Float, seat: Point) -> Pose {
        let left = sign > 0
        func footprint(_ step: Path.Step) -> Pose {
            let facing = Path.yaw(step.yaw)
            return Pose(position: step.centre + facing.act(Point(0.094 * sign, 0.089, -0.005)), rotation: facing)
        }
        func move(_ a: Pose, _ b: Pose, _ u: Float, lift: Float) -> Pose {
            let weight = u
            let arc = lift * pow(sin(.pi * weight), 2)
            return Pose(position: mix(a.position, b.position, weight) + Point(0, arc, 0),
                        rotation: simd_slerp(a.rotation, b.rotation, weight))
        }
        let heading = WindowSalute.heading
        let tucked = Pose(position: WindowSalute.anchor + heading.act(Point(0.099 * sign, -0.348, -0.202)),
                          rotation: heading)
        if t < walk {
            // One foot supports her while the other draws back. Reverse
            // the order as she plants the lead foot to push herself up.
            let fold = Path.ease(t, left ? 18.26 : 18.95, left ? 18.92 : 19.68)
            let stand = Path.ease(t, left ? 25.86 : 25.16, left ? 26.68 : 25.80)
            let knee = move(from, tucked, fold, lift: 0.056)
            return move(knee, footprint(steps[0]), stand, lift: 0.076)
        }
        let last = steps.count - 1
        let parity = left ? 0 : 1
        let next = Int(floor((phase - Float(parity)) / 2) + 1) * 2 + parity
        let start = footprint(steps[min(last, max(0, next - 2))])
        let end = footprint(steps[min(next, last)])
        // Each foot owns one beat. There is no flight phase on the
        // walk back, even while turning in front of the door.
        let u = Path.ease(phase, Float(next - 1), Float(next))
        let stride = move(start, end, u, lift: next <= last ? 0.061 : 0.032)
        let facing = Path.yaw(steps[last].yaw)
        let rest = seat + facing.act(Point(sign * 0.097, 0, 0.321 + 0.04 * sign))
        let heel = Pose(position: Point(rest.x, 0.108, rest.z), rotation: facing)
        let settle = Path.ease(t, left ? 31.11 : 31.67, left ? 31.65 : 32.26)
        return move(stride, heel, settle, lift: 0.043)
    }

    /// A last look at the bar, then a brief rest on the dry top of it.
    var brace: Float {
        Path.ease(time, 29.83, 30.82) - Path.ease(time, 31.42, 32.34)
    }

    // Turn the palm back towards the skirt as soon as the fingers
    // clear the oak. Once the elbow folds the grip is already released.
    var palmSupport: Float {
        Path.ease(time, 30.25, 30.82) - Path.ease(time, 31.44, 31.73)
    }

    func wrist(_ sign: Float) -> Point {
        if let prayer { return prayer.wrist(sign) }
        let hang = Point(0.248 * sign, 0.869 + 0.071 * breath, 0.119 + 0.131 * swing * sign)
        let lap = WindowSalute.lap(sign)
        let rest = sign < 0 ? Point(-0.12, 1.257, 0.407) : Point(0.155, 1.191, 0.423)
        let local = Self.mix(Self.mix(hang, lap, kneeling), rest, sitting)
        // Keep the palm ahead of the leading knee until it bears weight.
        // The other hand opens sideways to balance the first step.
        let rise = Path.ease(time, Self.lift, 25.77) - Path.ease(time, 25.94, Self.walk)
        let push = sign < 0 ? Point(-0.054, 0.019, 0.10) : Point(0.035, 0.020, 0.081)
        // Lift the injured hand clear of the folds, then draw it
        // inwards before the fingertips pass the near table edge.
        let tuck = Path.ease(time, 31.68, 32.18)
        let cradle = Self.mix(Point(0.040, 0.214, 0.030), Point(0.064, 0.165, 0.003), tuck)
        let clearLap = sign < 0 ? cradle : Point(0.04, 0.028, 0.083)
        let withdraw = Path.ease(time, 31.14, 32.12) - Path.ease(time, 32.28, Path.rest)
        let gather = sin(.pi * kneeling)
        let open = Point(0.037 * sign, 0.019, 0.072) * gather
        let wrist = support + heading.act(local - Path.hip + rise * push + withdraw * clearLap + open)
        // Bring the fingertips above the bar before reaching forward.
        // Withdraw them in the same order before sitting down.
        guard sign > 0 else { return body.local(wrist) }
        let rail = Point(1.808, 1.1178, 0.482)
        var reach = Self.mix(wrist, rail, brace)
        let clear = Path.ease(time, 29.44, 30.04) - Path.ease(time, 32.12, 32.46)
        let release = Path.ease(time, 31.17, 31.42)
        let arc = sin(.pi * brace)
        let turnOut = Path.ease(time, 29.15, 29.71) - Path.ease(time, 29.79, 30.55)
        reach.x += 0.111 * turnOut - (0.068 * (1 - brace) + (0.055 + 0.038 * release) * arc) * clear
        reach.y += (0.114 + 0.097 * release) * arc - 0.285 * release * arc * arc
        reach.z += (-0.073 + 0.265 * release) * arc
        return body.local(reach)
    }
}

extension RefugePath {
    /// Pull back before the knees flex, track beside the table and land on
    /// the actual Shelter camera. All interpolation is in the hut's frame.
    func camera(end: Shot) -> Shot {
        func blend(_ a: Shot, _ b: Shot, _ t: Float) -> Shot {
            (Self.mix(a.eye, b.eye, t), Self.mix(a.aim, b.aim, t), a.lens + (b.lens - a.lens) * t)
        }
        let pull = Path.ease(time, 17.16, 19.61)
        let lower = prayer?.depth ?? 0
        let drift = Path.ease(time, WindowSalute.kneel, WindowSalute.upright)
        let window: Shot = (Point(0.63, 1.42, 0.394), Point(-0.697, 1.381, -0.242), 52)
        let bow: Shot = (Point(0.78, 1.169, 0.352) + drift * Point(0.31, -0.215, -0.152),
                         Point(-0.717 + 0.175 * lower, 0.631 - 0.35 * lower, -0.052), 22.6 + 8.2 * lower)
        // Arc over the near corner of the table once she is on her feet.
        // The optical axis moves more slowly than the walking hips.
        let arc = Path.ease(time, 26.49, 29.33)
        let passage = Path.ease(time, Self.walk - 0.34, 30.52)
        let angle = 1.39 - 1.86 * arc
        let centre = Point(-0.788 + 2.335 * passage, 0.869 + 0.12 * arc, 0.018 + 0.211 * passage)
        let dolly = Point(1.94 * sin(angle), 0.295 + 0.277 * arc, 1.81 * cos(angle))
        let walk: Shot = (centre + dolly, centre, 19.3 + 0.68 * arc)
        let lift = Path.ease(time, 24.52, Self.walk)
        var kneel = blend(window, bow, pull)
        // Open the field before tilting down. Otherwise the crown leaves
        // the frame while she is still standing under the lintel.
        kneel.aim.y = window.aim.y + Path.ease(time, 18.14, WindowSalute.kneel) * (bow.aim.y - window.aim.y)
        kneel.lens -= 10 * pow(sin(.pi * pull), 2)
        let tracking = blend(kneel, walk, lift)
        return blend(tracking, end, Path.ease(time, 30.46, Path.rest))
    }
}
