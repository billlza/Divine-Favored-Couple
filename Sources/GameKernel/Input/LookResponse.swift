import Foundation
import simd

/// Turns pointer travel and stick deflection into look angles and movement.
/// Conventions: +x is right, +y is up or forward; angles are radians, positive yaw turns right and positive pitch looks up.
struct LookResponse: Sendable {
    private static let mouseYawPerPoint: Float = 0.0035
    private static let mousePitchPerPoint: Float = 0.0028
    /// A longer pointer travel in one frame is a warp or a stall, not a hand movement.
    private static let pointerLimit: Float = 400
    fileprivate static let lookRim: Float = 0.95
    private static let lookExponent: Float = 1.7
    private static let stickYawRate: Float = 150 * .pi / 180
    private static let stickPitchRate: Float = 92 * .pi / 180
    private static let boostDelay: Float = 0.25
    private static let boostFactor: Float = 1.5
    fileprivate static let moveRim: Float = 0.97

    private let settings: LookSettings
    private var secondsAtRim: Float = 0

    init(settings: LookSettings) {
        self.settings = settings
    }

    /// The angle for one frame of pointer travel. It is applied as it is: smoothing a mouse only adds lag.
    func mouse(_ travel: SIMD2<Float>) -> SIMD2<Float> {
        var travel = finiteComponents(travel)
        let length = simd_length(travel)
        if length > Self.pointerLimit { travel *= Self.pointerLimit / length }
        let pitch = settings.invertMouseY ? -travel.y : travel.y
        return SIMD2(travel.x * Self.mouseYawPerPoint, pitch * Self.mousePitchPerPoint) * settings.mouseSensitivity
    }

    /// The angular velocity for the look stick. `dt` is the time since the previous call;
    /// a stick that has rested on the rim for a while turns faster.
    mutating func stick(_ deflection: SIMD2<Float>, dt: Float) -> SIMD2<Float> {
        let (direction, amount) = Self.radial(deflection, inner: settings.stickDeadZone, rim: Self.lookRim)
        var gain = settings.stickSensitivity * powf(amount, Self.lookExponent)
        if amount >= 1 {
            // Counted from the first frame that saw the stick on the rim.
            if secondsAtRim >= Self.boostDelay { gain *= Self.boostFactor }
            secondsAtRim += dt
        } else {
            secondsAtRim = 0
        }
        let yaw = settings.invertStickX ? -direction.x : direction.x
        let pitch = settings.invertStickY ? -direction.y : direction.y
        return SIMD2(yaw * Self.stickYawRate, pitch * Self.stickPitchRate) * gain
    }

    /// Forgets how long the look stick has been on the rim.
    mutating func rest() {
        secondsAtRim = 0
    }

    /// Movement inside the unit disc.
    func move(_ deflection: SIMD2<Float>) -> SIMD2<Float> {
        let (direction, amount) = Self.radial(deflection, inner: settings.moveDeadZone, rim: Self.moveRim)
        return direction * amount
    }

    /// A deflection as a unit direction and its position between the dead zone and the rim, 0...1; a component
    /// that is not a number counts as zero. `LookSettings` keeps `inner` well below either rim.
    fileprivate static func radial(
        _ deflection: SIMD2<Float>, inner: Float, rim: Float
    ) -> (direction: SIMD2<Float>, amount: Float) {
        let value = finiteComponents(deflection)
        let length = simd_length(value)
        guard length > inner else { return (.zero, 0) }
        return (value / length, min(1, (length - inner) / (rim - inner)))
    }
}

extension LookSettings {
    /// Whether the left stick is out of its dead zone, measured exactly as `InputInterpreter` measures it before
    /// it moves the player. Drift inside the dead zone is not a hand on the stick.
    public func leftStickOutsideDeadZone(_ deflection: SIMD2<Float>) -> Bool {
        LookResponse.radial(deflection, inner: moveDeadZone, rim: LookResponse.moveRim).amount > 0
    }

    /// Whether the right stick is out of its dead zone, measured exactly as `InputInterpreter` measures it before
    /// it turns the view.
    public func rightStickOutsideDeadZone(_ deflection: SIMD2<Float>) -> Bool {
        LookResponse.radial(deflection, inner: stickDeadZone, rim: LookResponse.lookRim).amount > 0
    }
}

/// Devices occasionally report NaN or infinity; such a component carries no information.
func finiteComponents(_ value: SIMD2<Float>) -> SIMD2<Float> {
    SIMD2(value.x.isFinite ? value.x : 0, value.y.isFinite ? value.y : 0)
}
