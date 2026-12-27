import Foundation
import simd

/// The camera that follows the traveller from behind: it circles a point above her right shoulder
/// on a boom that shortens when something is in its way, and steps aside for authored shots.
///
/// Angles: `azimuth` says where the camera stands, 0 at the subject's +z side and growing towards +x,
/// so the camera is behind a subject whose facing is the negative of it. `elevation` lifts the camera
/// above the pivot, which makes it look down.
public struct OrbitCameraRig: Equatable, Sendable {
    /// What the camera follows.
    public struct Subject: Equatable, Sendable {
        /// A point may be approached all the way to its pivot. The traveller
        /// has a head and shoulders between the lens and that pivot.
        public enum Shape: Sendable {
            case point, traveller
            /// Follow from behind when there is room, with a checked eye point under low ceilings.
            case sheltered
            /// Two travellers share the same forward axis. Keep the steering
            /// azimuth intact while placing the lens off their common line.
            case tandem
            /// Witness a chapter through the traveller's eyes.
            case witness
        }

        public var shape: Shape
        /// World position of the soles.
        public var position: SIMD3<Float>
        /// Yaw in radians: 0 faces -z and a positive angle turns towards +x.
        public var facing: Float
        public var isMoving: Bool
        public var isSprinting: Bool

        public init(position: SIMD3<Float>, facing: Float, isMoving: Bool = false, isSprinting: Bool = false,
                    shape: Shape = .point) {
            self.shape = shape
            self.position = position
            self.facing = facing
            self.isMoving = isMoving
            self.isSprinting = isSprinting
        }
    }

    /// What the player holds and has chosen.
    public struct Conditions: Equatable, Sendable {
        public var device: InputDeviceClass
        /// Whether the camera may drift back behind the traveller by itself. Only a gamepad makes use of it.
        public var autoRecentre: Bool
        public var reduceMotion: Bool

        public init(device: InputDeviceClass = .keyboardMouse, autoRecentre: Bool = true, reduceMotion: Bool = false) {
            self.device = device
            self.autoRecentre = autoRecentre
            self.reduceMotion = reduceMotion
        }
    }

    /// Metres from the soles up to the point the boom turns about.
    public static let pivotHeight: Float = 1.38
    /// Metres the pivot stands to the right of the traveller, as the camera sees her.
    public static let shoulderOffset: Float = 0.28
    public static let defaultArm: Float = 3.4
    public static let armRange: ClosedRange<Float> = 2.0...5.5
    public static let defaultElevation: Float = 8 * .pi / 180
    public static let elevationRange: ClosedRange<Float> = (-35 * .pi / 180)...(60 * .pi / 180)
    /// Vertical field of view in degrees, and how much wider it gets while the traveller sprints.
    public static let fieldOfView: Float = 50
    public static let sprintFieldOfView: Float = 4
    /// Angular frequencies in radians per second of the springs that carry the pivot after the traveller.
    public static let levelFollowRate: Float = 18
    public static let verticalFollowRate: Float = 10
    /// The pivot never trails the traveller by more than this many metres.
    public static let maximumLag: Float = 0.6
    /// Metres per second at which a shortened boom lets itself out again. It shortens at once.
    public static let releaseSpeed: Float = 3
    /// Metres the lens keeps between itself and whatever is in its way.
    public static let cameraRadius: Float = 0.2
    /// Seconds a recentre asked for by the player takes.
    public static let recentreSeconds: Float = 0.35
    /// Seconds of travel without look input after which the camera starts to drift back, and how fast it drifts.
    public static let autoRecentreDelay: Float = 1.2
    public static let autoRecentreRate: Float = 25 * .pi / 180
    /// The share by which one notch of zoom shortens or lengthens the boom, as an exponent.
    public static let zoomPerNotch: Float = 0.12
    /// How quickly a change of shot and the sprint lens settle, per second.
    public static let shotBlendRate: Float = 10
    public static let fieldOfViewRate: Float = 6

    /// A shot that has taken the place of the follow camera, wholly or in part.
    private struct Framing: Equatable, Sendable {
        enum Motion: Sendable { case blend, orbit, cut }

        var shot: OrbitShot
        var progress: Float
        /// Whether the follow camera is taking the picture back.
        var leaving: Bool
        var motion: Motion = .blend

        /// Ease both ends of the street portrait. A half-turn at the
        /// initial speed of the ordinary blend would jerk the whole street sideways.
        var share: Float { motion == .orbit ? OrbitCameraRig.eased(progress) : progress }

        mutating func advance(seconds: Float, reduceMotion: Bool) {
            let goal: Float = leaving ? 0 : 1
            switch reduceMotion ? .cut : motion {
            case .cut:
                progress = goal
            case .orbit:
                let duration: Float = 0.72
                progress = leaving ? max(0, progress - seconds / duration) : min(1, progress + seconds / duration)
            case .blend:
                progress += (goal - progress) * (1 - exp(-OrbitCameraRig.shotBlendRate * seconds))
                if abs(goal - progress) < OrbitCameraRig.settledShare { progress = goal }
            }
        }
    }

    /// Closer to its goal than this, a blend is finished.
    private static let settledShare: Float = 1e-4

    public private(set) var azimuth: Float
    public private(set) var elevation: Float
    /// The length of boom the player has asked for.
    public private(set) var arm: Float
    /// The picture as of the latest update.
    public private(set) var pose: CameraPose
    /// The soles of the traveller as the springs have them.
    private var centre: SIMD3<Float>
    private var centreVelocity = SIMD3<Float>.zero
    private var framing: Framing?
    /// Metres the boom is shortened by because something is in its way.
    private var pull: Float = 0
    /// Degrees the lens is currently widened by for sprinting.
    private var sprintLens: Float = 0
    /// Seconds into a recentre the player asked for.
    private var recentreElapsed: Float?
    /// Seconds the traveller has been moving without the player touching the view.
    private var quietSeconds: Float = 0

    /// A camera at rest behind the subject.
    public init(subject: Subject) throws(CameraFault) {
        guard Self.isFinite(subject) else { throw .nonFiniteSubject }
        azimuth = wrappedAngle(-subject.facing)
        elevation = Self.defaultElevation
        arm = Self.defaultArm
        centre = subject.position
        pose = Self.followShot(azimuth: azimuth, elevation: elevation, arm: arm, lens: 0, facing: subject.facing,
                               tandem: subject.shape == .tandem)
            .pose(around: subject.position, facing: subject.facing)
    }

    /// Turns the view: `radians.x` to the right, `radians.y` upwards. An authored shot ignores it,
    /// and values that are not finite change nothing.
    public mutating func look(_ radians: SIMD2<Float>) {
        guard radians.x.isFinite, radians.y.isFinite, radians != .zero, followsFreely else { return }
        azimuth = wrappedAngle(azimuth - radians.x)
        elevation = min(Self.elevationRange.upperBound, max(Self.elevationRange.lowerBound, elevation - radians.y))
        recentreElapsed = nil
        quietSeconds = 0
    }

    /// Moves the camera closer for positive notches and further away for negative ones.
    public mutating func zoom(_ notches: Float) {
        guard notches.isFinite, followsFreely else { return }
        arm = min(Self.armRange.upperBound, max(Self.armRange.lowerBound, arm * exp(-notches * Self.zoomPerNotch)))
    }

    /// Starts bringing the camera round behind the traveller and back to its resting elevation.
    public mutating func recentre() {
        guard followsFreely else { return }
        recentreElapsed = 0
    }

    /// Hands the picture to `shot`, or back to the follow camera with nil. Where the player left
    /// the follow camera is kept untouched in the meantime.
    public mutating func frame(_ shot: OrbitShot?) {
        if let shot {
            framing = Framing(shot: shot, progress: framing?.share ?? 0, leaving: false)
            recentreElapsed = nil
        } else {
            framing?.leaving = true
        }
    }

    /// Pick a side once, when the traveller stops to talk. Using her stationary
    /// position keeps a lagging follow pivot from changing the shot mid-line.
    mutating func beginDialogue(
        at position: SIMD3<Float>, facing: Float, reduceMotion: Bool, clearance: (CameraProbe) -> Float
    ) throws(CameraFault) {
        guard followsFreely else { return }
        let follow = Self.followShot(azimuth: azimuth, elevation: elevation, arm: arm, lens: sprintLens, facing: facing)
        let plan = try TravellerFraming.dialogue(from: follow, at: position, facing: facing,
                                                 reduceMotion: reduceMotion, clearance: clearance)
        framing = Framing(shot: plan.shot, progress: framing?.progress ?? 0,
                          leaving: false, motion: plan.cut ? .cut : .orbit)
        recentreElapsed = nil
    }

    /// Advances the camera by `seconds` and returns the picture. A duration that is negative or not
    /// finite changes nothing; when it throws, nothing has changed either.
    ///
    /// - Parameter clearance: The free distance along a probe; see `CameraProbe`.
    @discardableResult
    public mutating func update(
        following subject: Subject, seconds: Float, conditions: Conditions, clearance: (CameraProbe) -> Float
    ) throws(CameraFault) -> CameraPose {
        guard seconds.isFinite, seconds >= 0 else { return pose }
        guard Self.isFinite(subject) else { throw .nonFiniteSubject }
        var next = self
        next.follow(subject.position, seconds: seconds)
        next.settle(behind: subject, seconds: seconds, conditions: conditions)
        next.widen(for: subject, seconds: seconds, reduceMotion: conditions.reduceMotion)
        next.blendShot(seconds: seconds, reduceMotion: conditions.reduceMotion)
        let follow = Self.followShot(azimuth: next.azimuth, elevation: next.elevation, arm: next.arm,
                                     lens: next.sprintLens, facing: subject.facing, tandem: subject.shape == .tandem)
        let shot = next.framing.map { follow.blended(with: $0.shot, share: $0.share) } ?? follow
        next.pose = try next.cleared(shot.pose(around: next.centre, facing: subject.facing), seconds: seconds,
                                     clearance: clearance)
        if subject.shape != .point {
            let pivot = subject.position + SIMD3(0, Self.pivotHeight, 0)
            let distance = simd_distance(next.pose.eye, pivot)
            // Hysteresis avoids oscillating at the entrance to a covered passage.
            let headroom = OrbitShot.dialogue.distance + (pose.atEyeLevel ? 0.24 : 0)
            let inside = subject.shape == .sheltered && distance < headroom && next.framing == nil
            if inside || subject.shape == .witness {
                next.pose = try TravellerFraming.eyes(above: pivot, azimuth: next.azimuth,
                                                       elevation: next.elevation, clearance: clearance)
            } else {
                next.pose = try TravellerFraming.keepingClear(next.pose, of: subject.position, clearance: clearance)
            }
        }
        self = next
        return pose
    }

    /// Whether the player's hand is on the camera rather than an authored shot's.
    private var followsFreely: Bool {
        framing.map(\.leaving) ?? true
    }

    private static func isFinite(_ subject: Subject) -> Bool {
        subject.position.x.isFinite && subject.position.y.isFinite && subject.position.z.isFinite && subject.facing.isFinite
    }

    private static func followShot(azimuth: Float, elevation: Float, arm: Float, lens: Float,
                                   facing: Float, tandem: Bool = false) -> OrbitShot {
        if tandem {
            // Keep both feet and the tip visible at the default pitch. The
            // same boom and swept clearance still constrain every orbit.
            return OrbitShot(
                measured: (), yawOffset: azimuth + facing, distance: arm * cos(elevation),
                eyeHeight: pivotHeight + arm * sin(elevation) + 0.649, targetHeight: pivotHeight - 0.43,
                eyeShift: -0.72 * arm, targetShift: -0.241, fieldOfView: 46 + lens)
        }
        return OrbitShot(
            measured: (), yawOffset: azimuth + facing, distance: arm * cos(elevation),
            eyeHeight: pivotHeight + arm * sin(elevation), targetHeight: pivotHeight,
            eyeShift: shoulderOffset, targetShift: shoulderOffset, fieldOfView: fieldOfView + lens)
    }

    /// Carries the pivot after the traveller on critically damped springs, stiffer on the level than in height.
    private mutating func follow(_ goal: SIMD3<Float>, seconds: Float) {
        let rates = SIMD3(Self.levelFollowRate, Self.verticalFollowRate, Self.levelFollowRate)
        let decay = SIMD3(exp(-rates.x * seconds), exp(-rates.y * seconds), exp(-rates.z * seconds))
        // The time is multiplied by the decay first, so that a very long interval ends at rest instead of overflowing.
        let reach = decay * seconds
        let offset = centre - goal
        let carry = centreVelocity + offset * rates
        centre = goal + offset * decay + carry * reach
        centreVelocity = centreVelocity * decay - carry * rates * reach
        let lag = centre - goal
        let distance = simd_length(lag)
        if distance > Self.maximumLag { centre = goal + lag * (Self.maximumLag / distance) }
    }

    /// Brings the camera round behind the traveller: quickly when the player asked, slowly by itself.
    private mutating func settle(behind subject: Subject, seconds: Float, conditions: Conditions) {
        let behind = wrappedAngle(-subject.facing)
        if let elapsed = recentreElapsed {
            quietSeconds = 0
            recentre(towards: behind, elapsed: elapsed, seconds: seconds, cut: conditions.reduceMotion)
        } else if conditions.device == .gamepad, conditions.autoRecentre, !conditions.reduceMotion,
                  subject.isMoving, framing == nil {
            drift(towards: behind, seconds: seconds)
        } else {
            quietSeconds = 0
        }
    }

    /// The recentre the player asked for: an eased move that ends exactly behind the traveller.
    private mutating func recentre(towards behind: Float, elapsed: Float, seconds: Float, cut: Bool) {
        let end = cut ? Self.recentreSeconds : min(Self.recentreSeconds, elapsed + seconds)
        guard end < Self.recentreSeconds else {
            azimuth = behind
            elevation = Self.defaultElevation
            recentreElapsed = nil
            return
        }
        // The share of what is still left to turn, so the move also ends on a traveller who keeps turning.
        let from = Self.eased(elapsed / Self.recentreSeconds), to = Self.eased(end / Self.recentreSeconds)
        let share = (to - from) / (1 - from)
        azimuth = wrappedAngle(azimuth + wrappedAngle(behind - azimuth) * share)
        elevation += (Self.defaultElevation - elevation) * share
        recentreElapsed = end
    }

    /// The recentre nobody asked for: once the view has been left alone long enough, a steady drift.
    private mutating func drift(towards behind: Float, seconds: Float) {
        let quiet = quietSeconds + seconds
        quietSeconds = min(quiet, Self.autoRecentreDelay)
        let drifting = min(seconds, quiet - Self.autoRecentreDelay)
        guard drifting > 0 else { return }
        let reach = Self.autoRecentreRate * drifting
        azimuth = wrappedAngle(azimuth + min(reach, max(-reach, wrappedAngle(behind - azimuth))))
    }

    /// Smooth start and smooth stop over 0...1.
    static func eased(_ progress: Float) -> Float {
        progress * progress * (3 - 2 * progress)
    }

    private mutating func widen(for subject: Subject, seconds: Float, reduceMotion: Bool) {
        guard !reduceMotion else {
            sprintLens = 0
            return
        }
        let wanted = subject.isSprinting ? Self.sprintFieldOfView : 0
        sprintLens += (wanted - sprintLens) * (1 - exp(-Self.fieldOfViewRate * seconds))
    }

    private mutating func blendShot(seconds: Float, reduceMotion: Bool) {
        guard var blend = framing else { return }
        // A cut to a checked portrait starts a new boom. The old wall cannot
        // pull the new camera through the subject. We still probe the new path.
        if blend.motion == .cut || (blend.motion == .orbit && reduceMotion) { pull = 0 }
        blend.advance(seconds: seconds, reduceMotion: reduceMotion)
        framing = blend.leaving && blend.progress == 0 ? nil : blend
    }

    /// Shortens the boom to keep the lens clear of whatever the scene reports in its way.
    /// The boom runs from the traveller's own axis, which is always in the open, to the lens.
    private mutating func cleared(
        _ wanted: CameraPose, seconds: Float, clearance: (CameraProbe) -> Float
    ) throws(CameraFault) -> CameraPose {
        let origin = SIMD3(centre.x, wanted.target.y, centre.z)
        let boom = wanted.eye - origin
        let length = simd_length(boom)
        guard length > 0 else {
            pull = 0
            return wanted
        }
        let direction = boom / length
        let probe = CameraProbe(origin: origin, direction: direction, reach: length + Self.cameraRadius)
        let free = try probe.freeDistance(using: clearance)
        let needed = min(length, max(0, length - (free - Self.cameraRadius)))
        // A boom that has just become shorter cannot stay shortened by more than its length.
        let carried = min(pull, length)
        pull = needed >= carried ? needed : max(needed, carried - Self.releaseSpeed * seconds)
        // The lens slides along the boom without turning, so the picture keeps its direction.
        let eye = origin + direction * (length - pull)
        return CameraPose(eye: eye, target: wanted.target + (eye - wanted.eye), fieldOfView: wanted.fieldOfView)
    }
}
