import Foundation
import simd

public enum CameraFault: Error, Equatable, Sendable {
    /// Clip planes that do not satisfy 0 < near < far.
    case invalidClipPlanes
    /// A field of view outside `CameraProjection.fieldOfViewRange`, or an aspect ratio that is not positive and finite.
    case invalidLens
    /// The eye and the target coincide, or the view runs straight up or down.
    case degenerateView
    /// A clearance query answered with a distance that is negative or not a number.
    case invalidClearance
    /// The subject's position or facing is not finite.
    case nonFiniteSubject
    /// No unobstructed view of the traveller exists at the requested distance.
    case obstructedView
    /// A shot with a value that is not finite, a negative distance or a lens outside `CameraProjection.fieldOfViewRange`.
    case invalidShot
}

/// Where a camera stands, what it looks at and how wide it sees.
public struct CameraPose: Equatable, Sendable {
    public var eye: SIMD3<Float>
    public var target: SIMD3<Float>
    /// Vertical field of view in degrees.
    public var fieldOfView: Float
    /// The lens occupies the traveller's head. Neither the body nor its shadow is drawn here.
    public internal(set) var atEyeLevel = false

    public init(eye: SIMD3<Float>, target: SIMD3<Float>, fieldOfView: Float) {
        self.eye = eye
        self.target = target
        self.fieldOfView = fieldOfView
    }

    /// The world-to-view transform: right-handed, looking down -z with +y up.
    public func viewMatrix() throws(CameraFault) -> simd_float4x4 {
        let toTarget = target - eye
        let distance = simd_length(toTarget)
        guard distance.isFinite, distance > 0 else { throw .degenerateView }
        let forward = toTarget / distance
        let side = simd_cross(forward, SIMD3(0, 1, 0))
        let sideLength = simd_length(side)
        guard sideLength > Self.leastSideLength else { throw .degenerateView }
        let right = side / sideLength
        let up = simd_cross(right, forward)
        return simd_float4x4(columns: (
            SIMD4(right.x, up.x, -forward.x, 0),
            SIMD4(right.y, up.y, -forward.y, 0),
            SIMD4(right.z, up.z, -forward.z, 0),
            SIMD4(-simd_dot(right, eye), -simd_dot(up, eye), simd_dot(forward, eye), 1)))
    }

    /// A view closer to the vertical than this has no usable horizon.
    private static let leastSideLength: Float = 1e-4
}

/// The lens: maps view space to clip space, with depth 0 at the near plane and 1 at the far plane.
public struct CameraProjection: Equatable, Sendable {
    /// Vertical fields of view in degrees that make a usable picture.
    public static let fieldOfViewRange: ClosedRange<Float> = 10...120
    /// The planes the open-air scenes are drawn with.
    public static let outdoor = CameraProjection(shipped: (), near: 0.1, far: 900)

    public let near: Float
    public let far: Float

    public init(near: Float, far: Float) throws(CameraFault) {
        guard near > 0, far > near, far.isFinite else { throw .invalidClipPlanes }
        self.near = near
        self.far = far
    }

    private init(shipped: Void, near: Float, far: Float) {
        self.near = near
        self.far = far
    }

    /// - Parameters:
    ///   - fieldOfView: Vertical, in degrees.
    ///   - aspect: Width over height of the picture.
    public func matrix(fieldOfView: Float, aspect: Float) throws(CameraFault) -> simd_float4x4 {
        guard Self.fieldOfViewRange.contains(fieldOfView), aspect.isFinite, aspect > 0 else { throw .invalidLens }
        let y = 1 / tan(fieldOfView * .pi / 360)
        let depth = far / (near - far)
        return simd_float4x4(columns: (
            SIMD4(y / aspect, 0, 0, 0),
            SIMD4(0, y, 0, 0),
            SIMD4(0, 0, depth, -1),
            SIMD4(0, 0, depth * near, 0)))
    }
}

/// A question to the scene: how far can a camera travel from `origin` along `direction` before something is in its way?
public struct CameraProbe: Equatable, Sendable {
    public let origin: SIMD3<Float>
    /// Unit length.
    public let direction: SIMD3<Float>
    /// The furthest distance that matters. An answer of this much or more means the way is clear.
    public let reach: Float

    public init(origin: SIMD3<Float>, direction: SIMD3<Float>, reach: Float) {
        self.origin = origin
        self.direction = direction
        self.reach = reach
    }

    func freeDistance(using clearance: (CameraProbe) -> Float) throws(CameraFault) -> Float {
        let distance = clearance(self)
        // Positive infinity means an unobstructed ray. NaN fails the comparison.
        guard distance >= 0 else { throw .invalidClearance }
        return distance
    }
}

/// A camera standing on a circle around a subject.
public struct OrbitShot: Equatable, Sendable {
    /// The lens a conversation is seen through: just past the front of the subject, at face height.
    public static let dialogue = OrbitShot(
        measured: (), yawOffset: .pi + 0.46, distance: 1.26, eyeHeight: 1.58, targetHeight: 1.52,
        eyeShift: 0, targetShift: -0.14, fieldOfView: 45)

    /// Where on the circle the camera stands, in radians from directly behind the subject
    /// and growing towards the subject's right hand.
    public let yawOffset: Float
    /// Metres from the subject's vertical axis to the camera, measured level.
    public let distance: Float
    /// Metres above the subject's soles.
    public let eyeHeight: Float
    public let targetHeight: Float
    /// Metres the camera and what it looks at are moved to the camera's own right.
    public let eyeShift: Float
    public let targetShift: Float
    /// Vertical field of view in degrees.
    public let fieldOfView: Float

    public init(
        yawOffset: Float, distance: Float, eyeHeight: Float, targetHeight: Float,
        eyeShift: Float, targetShift: Float, fieldOfView: Float
    ) throws(CameraFault) {
        guard [yawOffset, distance, eyeHeight, targetHeight, eyeShift, targetShift].allSatisfy(\.isFinite), distance >= 0,
              CameraProjection.fieldOfViewRange.contains(fieldOfView) else { throw .invalidShot }
        self.init(measured: (), yawOffset: yawOffset, distance: distance, eyeHeight: eyeHeight, targetHeight: targetHeight,
                  eyeShift: eyeShift, targetShift: targetShift, fieldOfView: fieldOfView)
    }

    /// For numbers that are known to make a shot: the authored ones, and those a rig works out.
    init(
        measured: Void, yawOffset: Float, distance: Float, eyeHeight: Float, targetHeight: Float,
        eyeShift: Float, targetShift: Float, fieldOfView: Float
    ) {
        self.yawOffset = yawOffset
        self.distance = distance
        self.eyeHeight = eyeHeight
        self.targetHeight = targetHeight
        self.eyeShift = eyeShift
        self.targetShift = targetShift
        self.fieldOfView = fieldOfView
    }

    /// The camera for a subject whose soles are at `position` and who faces `facing`.
    public func pose(around position: SIMD3<Float>, facing: Float) -> CameraPose {
        let azimuth = yawOffset - facing
        let outward = SIMD3(sin(azimuth), 0, cos(azimuth))
        let right = SIMD3(cos(azimuth), 0, -sin(azimuth))
        return CameraPose(
            eye: position + outward * distance + SIMD3(0, eyeHeight, 0) + right * eyeShift,
            target: position + SIMD3(0, targetHeight, 0) + right * targetShift,
            fieldOfView: fieldOfView)
    }

    /// The shot `share` of the way from this one to `other`, going the shorter way round the subject.
    func blended(with other: OrbitShot, share: Float) -> OrbitShot {
        func mix(_ from: Float, _ to: Float) -> Float { from + (to - from) * share }
        return OrbitShot(
            measured: (), yawOffset: yawOffset + wrappedAngle(other.yawOffset - yawOffset) * share,
            distance: mix(distance, other.distance), eyeHeight: mix(eyeHeight, other.eyeHeight),
            targetHeight: mix(targetHeight, other.targetHeight), eyeShift: mix(eyeShift, other.eyeShift),
            targetShift: mix(targetShift, other.targetShift), fieldOfView: mix(fieldOfView, other.fieldOfView))
    }
}
