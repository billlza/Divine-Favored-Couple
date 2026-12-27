import Foundation
import simd

/// How fast the traveller means to go.
public enum Gait: Int, CaseIterable, Comparable, Sendable {
    case walk, jog, sprint

    public static func < (lhs: Gait, rhs: Gait) -> Bool { lhs.rawValue < rhs.rawValue }
}

public enum MotorFault: Error, Equatable, Sendable {
    /// The body does not stand on the surface it was asked to move on.
    case outsideSurface
    /// A placement or a command holds a value that is not a finite number.
    case nonFiniteInput
}

/// Moves a body across a surface the way a person moves: it gathers speed, brakes,
/// and turns no faster than its pace allows. One call is one simulation step.
public struct CharacterMotor: Equatable, Sendable {
    /// What the player asks of the body for one step.
    public struct Command: Equatable, Sendable {
        /// The direction to travel in world ground coordinates (x, z). Its length is how far the stick
        /// is pushed; 1 or more is a full push.
        public var move: SIMD2<Float>
        /// Whether `move` comes from a stick, whose deflection chooses between walking and jogging.
        public var moveIsAnalog: Bool
        public var sprint: Bool
        /// Keys cannot be pushed halfway: this asks for a walk instead of the jog they stand for.
        public var walk: Bool

        public init(move: SIMD2<Float> = .zero, moveIsAnalog: Bool = false, sprint: Bool = false, walk: Bool = false) {
            self.move = move
            self.moveIsAnalog = moveIsAnalog
            self.sprint = sprint
            self.walk = walk
        }
    }

    /// What one step did.
    public struct Step: Equatable, Sendable {
        /// Metres covered over the ground.
        public let distance: Float
        /// Ground speed over the step in metres per second; lower than the body's pace where a wall or a climb held it back.
        public let speed: Float
        /// Radians per second; positive turns towards +x from -z.
        public let turnRate: Float

        public init(distance: Float, speed: Float, turnRate: Float) {
            self.distance = distance
            self.speed = speed
            self.turnRate = turnRate
        }
    }

    public static let stepSeconds = Float(FixedStepClock.stepSeconds)
    /// Metres per second gained each second, up to jogging pace.
    public static let acceleration: Float = 11
    /// Metres per second gained each second above jogging pace.
    public static let sprintAcceleration: Float = 6
    /// Metres per second lost each second when slowing down.
    public static let braking: Float = 14
    /// Radians per second the body can turn while standing, at jogging pace and at sprinting pace.
    public static let standingTurnRate: Float = 720 * .pi / 180
    public static let jogTurnRate: Float = 540 * .pi / 180
    public static let sprintTurnRate: Float = 300 * .pi / 180
    /// A turn sharper than this at more than walking pace is a reversal:
    /// the body brakes to `reversalSpeed` and only then turns round.
    public static let reversalAngle: Float = 135 * .pi / 180
    public static let reversalSpeed: Float = 0.6
    /// A stick pushed this far breaks into a jog, and has to come back below `walkDeflection` to walk again.
    public static let jogDeflection: Float = 0.60
    public static let walkDeflection: Float = 0.52
    /// Rise over run up to which a climb costs no speed.
    public static let freeGrade: Float = 0.10
    /// How strongly a steeper climb shortens the step: the divisor grows by this for each unit of grade beyond `freeGrade`.
    public static let climbCost: Float = 2.5

    public static func speed(of gait: Gait) -> Float {
        switch gait {
        case .walk: 1.40
        case .jog: 3.30
        case .sprint: 5.20
        }
    }

    /// Radians per second the body can turn at `speed`.
    public static func turnRate(at speed: Float) -> Float {
        let jog = Self.speed(of: .jog), sprint = Self.speed(of: .sprint)
        if speed <= jog {
            return standingTurnRate + (jogTurnRate - standingTurnRate) * max(0, speed) / jog
        }
        return jogTurnRate + (sprintTurnRate - jogTurnRate) * min(1, (speed - jog) / (sprint - jog))
    }

    /// World position of the soles.
    public private(set) var position: SIMD3<Float>
    /// Yaw in radians within -π...π: 0 faces -z and a positive angle turns towards +x.
    public private(set) var facing: Float
    /// The pace the body holds along its facing, in metres per second.
    public private(set) var speed: Float = 0
    /// The gait last asked for, after the limit.
    public private(set) var gait = Gait.walk
    /// The fastest gait the body may use, for as long as faster ones cannot be shown.
    public var gaitLimit: Gait
    /// Whether the stick has been pushed into the jogging range and has not yet come back out of it.
    private var pushedToJog = false
    /// Whether the body is in the middle of a reversal.
    private var reversing = false

    public init(placement: SurfacePlacement, gaitLimit: Gait = .sprint) throws(MotorFault) {
        let position = placement.position
        guard position.x.isFinite, position.y.isFinite, position.z.isFinite, placement.facing.isFinite else {
            throw .nonFiniteInput
        }
        self.position = position
        facing = wrappedAngle(placement.facing)
        self.gaitLimit = gaitLimit
    }

    /// Where the body stands and which way it faces.
    public var placement: SurfacePlacement {
        SurfacePlacement(position: position, facing: facing)
    }

    /// Advances the body by one simulation step. When it throws, nothing has changed.
    @discardableResult
    public mutating func step<Surface: WalkableSurface>(
        _ command: Command, on surface: Surface
    ) throws(MotorFault) -> Step {
        guard command.move.x.isFinite, command.move.y.isFinite else { throw .nonFiniteInput }
        let start = SIMD2(position.x, position.z)
        let ground = try Self.ground(of: surface, under: start)

        var next = self
        let turn = next.steer(command)
        let stride = SIMD2(sin(next.facing), -cos(next.facing)) * (next.speed * Self.stepSeconds)
        var (end, floor) = try Self.land(on: surface, from: start, stride: stride)
        let run = simd_distance(start, end)
        if run > 0, (floor - ground) / run > Self.freeGrade {
            let grade = (floor - ground) / run
            let uphill = stride / (1 + Self.climbCost * (grade - Self.freeGrade))
            (end, floor) = try Self.land(on: surface, from: start, stride: uphill)
        }
        next.position = SIMD3(end.x, floor, end.y)
        self = next
        let distance = simd_distance(start, end)
        return Step(distance: distance, speed: distance / Self.stepSeconds, turnRate: turn / Self.stepSeconds)
    }

    /// Brings the body to a standstill at once, as when control is taken away from the player.
    public mutating func halt() {
        speed = 0
        pushedToJog = false
        reversing = false
    }

    /// A narrowing corridor can move the feet sideways as well as forward.
    /// Limit the combined travel to one stride. Query the swept surface for
    /// each candidate: clipping the exit in a straight line would cut corners.
    private static func land<Surface: WalkableSurface>(
        on surface: Surface, from start: SIMD2<Float>, stride: SIMD2<Float>
    ) throws(MotorFault) -> (SIMD2<Float>, Float) {
        let end = surface.resolveMove(from: start, by: stride)
        let floor = try ground(of: surface, under: end)
        let budget = simd_length(stride) + max(start.x.ulp, start.y.ulp, end.x.ulp, end.y.ulp)
        let length = simd_distance(start, end)
        guard length > budget else { return (end, floor) }

        var near: Float = 0, far: Float = 1
        var fraction = budget / length
        var accepted = (start, try ground(of: surface, under: start))
        // First try is exact for a straight bank. At a bend, twelve
        // subdivisions leave less than 0.02 mm even at sprint speed.
        for _ in 0..<13 {
            let point = surface.resolveMove(from: start, by: fraction * stride)
            let y = try ground(of: surface, under: point)
            let travelled = simd_distance(point, start)
            if travelled <= budget {
                accepted = (point, y)
                if budget - travelled < 0.00001 { break }
                near = fraction
            } else {
                far = fraction
            }
            fraction = (near + far) * 0.5
        }
        return accepted
    }

    /// The height of the ground under `point`. A surface that has none there, or answers with
    /// something that is not a height, does not carry the body.
    private static func ground<Surface: WalkableSurface>(
        of surface: Surface, under point: SIMD2<Float>
    ) throws(MotorFault) -> Float {
        guard point.x.isFinite, point.y.isFinite, let height = surface.groundHeight(at: point), height.isFinite else {
            throw .outsideSurface
        }
        return height
    }

    /// Chooses the gait, turns the body and sets its pace. Returns the angle turned.
    private mutating func steer(_ command: Command) -> Float {
        let deflection = simd_length(command.move)
        guard deflection > 0 else {
            pushedToJog = false
            reversing = false
            speed = max(0, speed - Self.braking * Self.stepSeconds)
            return 0
        }
        gait = min(requestedGait(command, deflection: deflection), gaitLimit)

        let offset = wrappedAngle(atan2(command.move.x, -command.move.y) - facing)
        let sharp = abs(offset) > Self.reversalAngle
        reversing = sharp && (reversing || speed > Self.speed(of: .walk))
        if reversing, speed > Self.reversalSpeed {
            speed = max(Self.reversalSpeed, speed - Self.braking * Self.stepSeconds)
            return 0
        }
        let reach = Self.turnRate(at: speed) * Self.stepSeconds
        let turn = min(reach, max(-reach, offset))
        facing = wrappedAngle(facing + turn)
        // A body that is still turning round does not gather speed in the old direction.
        if !reversing { pace(toward: Self.speed(of: gait)) }
        return turn
    }

    private mutating func requestedGait(_ command: Command, deflection: Float) -> Gait {
        if command.moveIsAnalog {
            pushedToJog = deflection >= (pushedToJog ? Self.walkDeflection : Self.jogDeflection)
        }
        if command.sprint { return .sprint }
        if command.moveIsAnalog { return pushedToJog ? .jog : .walk }
        return command.walk ? .walk : .jog
    }

    private mutating func pace(toward target: Float) {
        if speed < target {
            let gain = speed < Self.speed(of: .jog) ? Self.acceleration : Self.sprintAcceleration
            speed = min(target, speed + gain * Self.stepSeconds)
        } else {
            speed = max(target, speed - Self.braking * Self.stepSeconds)
        }
    }
}

/// An angle brought into -π...π.
func wrappedAngle(_ radians: Float) -> Float {
    radians.remainder(dividingBy: 2 * .pi)
}
