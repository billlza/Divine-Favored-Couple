import Foundation
import simd

/// The camera in the eyes of someone in a room: standing free, or anchored to a seat or a doorstep.
public struct FirstPersonRig: Equatable, Sendable {
    public enum Stance: String, CaseIterable, Sendable {
        case standing
        case seated
        /// Crouched at a threshold.
        case threshold
    }

    /// The field of view the look sensitivity is tuned at. A wider lens turns proportionally faster,
    /// so the picture sweeps past at the same pace.
    public static let referenceFieldOfView: Float = 50
    public static let standingPitchRange: ClosedRange<Float> = (-70 * .pi / 180)...(70 * .pi / 180)
    /// Anchored stances look less far up and down, and only this far to either side of where they face.
    public static let anchoredPitchRange: ClosedRange<Float> = (-55 * .pi / 180)...(50 * .pi / 180)
    public static let anchoredYawReach: Float = 120 * .pi / 180
    /// Metres the eye rises and falls, and sways from side to side, with each step.
    public static let verticalBob: Float = 0.006
    public static let lateralBob: Float = 0.003
    /// How quickly the eye reaches the height of a new stance, per second.
    public static let stanceRate: Float = 8

    /// Metres from the floor to the eye.
    public static func eyeHeight(of stance: Stance) -> Float {
        switch stance {
        case .standing: 1.60
        case .seated: 1.377
        case .threshold: 0.46
        }
    }

    /// The view's yaw in radians: 0 looks along -z and a positive angle turns towards +x.
    public private(set) var yaw: Float
    /// Positive looks up.
    public private(set) var pitch: Float = 0
    public private(set) var stance: Stance
    /// Vertical field of view in degrees, as the player set it.
    public let fieldOfView: Float
    public let headBob: Bool
    /// The picture as of the latest update.
    public private(set) var pose: CameraPose
    /// The direction an anchored stance faces.
    private var anchorYaw: Float
    /// Metres from the floor to the eye right now, on its way to the stance's height.
    private var eyeHeight: Float

    public init(position: SIMD3<Float>, facing: Float, stance: Stance = .standing, look: LookSettings) throws(CameraFault) {
        guard Self.isFinite(position), facing.isFinite else { throw .nonFiniteSubject }
        yaw = wrappedAngle(facing)
        anchorYaw = yaw
        self.stance = stance
        fieldOfView = look.firstPersonFOV
        headBob = look.headBob
        eyeHeight = Self.eyeHeight(of: stance)
        pose = Self.pose(at: position + SIMD3(0, eyeHeight, 0), yaw: yaw, pitch: 0, fieldOfView: fieldOfView)
    }

    /// Turns the view: `radians.x` to the right, `radians.y` upwards, scaled to the lens.
    /// Values that are not finite change nothing.
    public mutating func look(_ radians: SIMD2<Float>) {
        guard radians.x.isFinite, radians.y.isFinite, radians != .zero else { return }
        let turn = radians * (fieldOfView / Self.referenceFieldOfView)
        confine(yaw: yaw + turn.x, pitch: pitch + turn.y)
    }

    /// Changes the stance. An anchored stance faces `facing`; the view is brought inside what it allows.
    public mutating func take(_ stance: Stance, facing: Float) {
        guard facing.isFinite else { return }
        self.stance = stance
        anchorYaw = wrappedAngle(facing)
        confine(yaw: yaw, pitch: pitch)
    }

    /// Advances the camera by `seconds` and returns the picture. A duration that is negative or not
    /// finite changes nothing; when it throws, nothing has changed either.
    ///
    /// - Parameters:
    ///   - position: The floor point the viewer stands or sits over.
    ///   - gaitPhase: Position in the walking cycle, 0..<1, with the left foot landing at 0.
    ///   - travelWeight: How much of a walk the viewer is in, 0 standing to 1 walking.
    @discardableResult
    public mutating func update(
        position: SIMD3<Float>, gaitPhase: Float, travelWeight: Float, seconds: Float, reduceMotion: Bool
    ) throws(CameraFault) -> CameraPose {
        guard seconds.isFinite, seconds >= 0 else { return pose }
        guard Self.isFinite(position), gaitPhase.isFinite, travelWeight.isFinite else { throw .nonFiniteSubject }
        let height = Self.eyeHeight(of: stance)
        // With reduced motion the eye does not travel between stances and does not bob.
        eyeHeight = reduceMotion ? height : eyeHeight + (height - eyeHeight) * (1 - exp(-Self.stanceRate * seconds))
        let bob = headBob && !reduceMotion ? min(1, max(0, travelWeight)) : 0
        // The head is lowest as a foot lands and sways towards the foot that carries the weight.
        let lift = -Self.verticalBob * cos(4 * .pi * gaitPhase) * bob
        let sway = -Self.lateralBob * sin(2 * .pi * gaitPhase) * bob
        let right = SIMD3(cos(yaw), 0, sin(yaw))
        pose = Self.pose(at: position + SIMD3(0, eyeHeight + lift, 0) + right * sway, yaw: yaw, pitch: pitch,
                         fieldOfView: fieldOfView)
        return pose
    }

    private mutating func confine(yaw wantedYaw: Float, pitch wantedPitch: Float) {
        switch stance {
        case .standing:
            yaw = wrappedAngle(wantedYaw)
            pitch = min(Self.standingPitchRange.upperBound, max(Self.standingPitchRange.lowerBound, wantedPitch))
        case .seated, .threshold:
            // Measured from the anchor, so that the limit is the same on both sides of it.
            let aside = wrappedAngle(yaw - anchorYaw) + (wantedYaw - yaw)
            yaw = wrappedAngle(anchorYaw + min(Self.anchoredYawReach, max(-Self.anchoredYawReach, aside)))
            pitch = min(Self.anchoredPitchRange.upperBound, max(Self.anchoredPitchRange.lowerBound, wantedPitch))
        }
    }

    private static func isFinite(_ point: SIMD3<Float>) -> Bool {
        point.x.isFinite && point.y.isFinite && point.z.isFinite
    }

    private static func pose(at eye: SIMD3<Float>, yaw: Float, pitch: Float, fieldOfView: Float) -> CameraPose {
        let forward = SIMD3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))
        return CameraPose(eye: eye, target: eye + forward, fieldOfView: fieldOfView)
    }
}
