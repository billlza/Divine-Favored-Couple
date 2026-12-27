import Foundation
import simd

/// Keep the player in view on a narrow road. A portrait can change shoulders.
/// While steering, the screen's horizontal direction must still match the stick.
struct TravellerFraming {
    let shot: OrbitShot
    let cut: Bool

    /// Prefer the original three-quarter view and a clear path into it.
    /// A wall can remove half the orbit, and the road end another quarter.
    static func dialogue(
        from walking: OrbitShot, at position: SIMD3<Float>, facing: Float,
        reduceMotion: Bool, clearance: (CameraProbe) -> Float
    ) throws(CameraFault) -> Self {
        let shot = OrbitShot.dialogue

        func fits(_ candidate: OrbitShot) throws(CameraFault) -> Bool {
            let pivot = position + SIMD3(0, candidate.targetHeight, 0)
            let offset = candidate.pose(around: position, facing: facing).eye - pivot
            let reach = simd_length(offset) + OrbitCameraRig.cameraRadius
            let probe = CameraProbe(origin: pivot, direction: simd_normalize(offset), reach: reach)
            return try probe.freeDistance(using: clearance) >= reach
        }

        // Check the connecting arc once. This chooses a camera move or a cut.
        // The per-frame collision check still owns the actual eye position.
        func canSwing(to portrait: OrbitShot) throws(CameraFault) -> Bool {
            let steps = 16
            for step in 0..<steps {
                let view = walking.blended(with: portrait, share: Float(step) / Float(steps))
                if try !fits(view) { return false }
            }
            return true
        }

        func portrait(_ offset: Float) -> OrbitShot {
            let side: Float = offset < 0 ? -1 : 1
            return OrbitShot(measured: (), yawOffset: .pi + offset, distance: shot.distance, eyeHeight: shot.eyeHeight,
                             targetHeight: shot.targetHeight, eyeShift: shot.eyeShift * side,
                             targetShift: shot.targetShift * side, fieldOfView: shot.fieldOfView)
        }

        var direct: OrbitShot?
        for option in [shot, portrait(.pi - shot.yawOffset)] where try fits(option) {
            if reduceMotion { return Self(shot: option, cut: true) }
            if try canSwing(to: option) { return Self(shot: option, cut: false) }
            if direct == nil { direct = option }
        }
        if let direct { return Self(shot: direct, cut: true) }
        // At a corner, choose the nearest available profile to the front.
        let divisions = 18
        for step in 0...divisions {
            let angle = Float(step) * .pi / Float(divisions)
            for side in step == 0 || step == divisions ? [angle] : [angle, -angle] {
                let candidate = portrait(side)
                if try fits(candidate) { return Self(shot: candidate, cut: true) }
            }
        }
        throw .obstructedView
    }

    /// Test the entire vertical path between the body's pivot and the eye point.
    /// The eye is centred over the ground that the motor has already accepted.
    static func eyes(above pivot: SIMD3<Float>, azimuth: Float, elevation: Float,
                     clearance: (CameraProbe) -> Float) throws(CameraFault) -> CameraPose {
        let lift = 1.58 - OrbitCameraRig.pivotHeight
        let rise = CameraProbe(origin: pivot, direction: SIMD3(0, 1, 0), reach: lift)
        guard try rise.freeDistance(using: clearance) >= rise.reach else { throw .obstructedView }
        let eye = pivot + SIMD3(0, lift, 0)
        let tilt = elevation - OrbitCameraRig.defaultElevation + 0.023
        let forward = SIMD3(-sin(azimuth) * cos(tilt), -sin(tilt), -cos(azimuth) * cos(tilt))
        var view = CameraPose(eye: eye, target: eye + forward, fieldOfView: 63)
        view.atEyeLevel = true
        return view
    }

    /// A wall behind the traveller can shorten the boom to zero. Raise
    /// the eye over the same patch of ground, checking the vertical path.
    static func keepingClear(
        _ pose: CameraPose, of feet: SIMD3<Float>, clearance: (CameraProbe) -> Float
    ) throws(CameraFault) -> CameraPose {
        let pivot = feet + SIMD3(0, OrbitCameraRig.pivotHeight, 0)
        let distance = simd_distance(pose.eye, pivot)
        let radius = OrbitShot.dialogue.distance
        guard distance < radius else { return pose }
        let share = min(1, (radius - distance) / (radius - OrbitCameraRig.shoulderOffset))
        let mix = OrbitCameraRig.eased(share)
        let forward = pose.target - pose.eye
        let level = SIMD3(forward.x, 0, forward.z)
        let length = simd_length(level)
        guard length > 0 else { throw .degenerateView }
        let axis = level / length
        // Retain the actual heading. Even directly over the character we
        // look slightly ahead, so that a forward key still moves upscreen.
        let reach = max(OrbitCameraRig.shoulderOffset, simd_dot(pivot - pose.eye, axis))
        let lift = (pivot.y + radius * 1.5 - pose.eye.y) * mix
        let up = CameraProbe(origin: pose.eye, direction: SIMD3(0, 1, 0), reach: lift + OrbitCameraRig.cameraRadius)
        guard try up.freeDistance(using: clearance) >= up.reach else { throw .obstructedView }
        let eye = pose.eye + SIMD3(0, lift, 0)
        var target = pose.eye + forward * (reach / length)
        target.y += (feet.y + OrbitShot.dialogue.targetHeight - target.y) * mix
        return CameraPose(eye: eye, target: target, fieldOfView: pose.fieldOfView)
    }
}
