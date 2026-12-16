import AppKit
import SceneKit

/// Steam rises from the authored top of the rice. Particles don't add a
/// hit-testable surface between the player's pointer and the chopsticks.
final class RiceSteam {
    private let system = SCNParticleSystem()
    private var visible = false

    init(_ set: RainSet) throws {
        let source = try set.required("RiceSteam")
        // The USD parent converts from Z-up. Keep the small plume vertical in
        // world space even if the table or the bowl is reoriented.
        source.simdWorldOrientation = simd_quatf(angle: 0, axis: [0, 1, 0])
        let size = NSSize(width: 64, height: 64)
        let fog = NSColor(srgbRed: 1, green: 0.976, blue: 0.92, alpha: 1)
        guard let ramp = NSGradient(starting: fog, ending: fog.withAlphaComponent(0)) else {
            throw StageAssetError.missing("饭碗水汽")
        }
        system.particleImage = NSImage(size: size, flipped: false) { rect in
            let middle = NSPoint(x: rect.midX, y: rect.midY)
            ramp.draw(fromCenter: middle, radius: 0, toCenter: middle, radius: rect.width * 0.46, options: [])
            return true
        }
        system.emitterShape = SCNCylinder(radius: 0.024, height: 0.001)
        system.birthLocation = .volume
        system.birthDirection = .constant
        system.emittingDirection = SCNVector3(0, 1, 0)
        system.spreadingAngle = 16
        system.acceleration = SCNVector3(-0.012, 0.024, 0.002)
        system.particleVelocity = 0.066
        system.particleVelocityVariation = 0.013
        system.particleSize = 0.031
        system.particleSizeVariation = 0.010
        system.particleLifeSpan = 1.67
        system.particleLifeSpanVariation = 0.22
        system.blendMode = .alpha
        system.birthRate = 0
        let density = CAKeyframeAnimation()
        density.keyTimes = [0, 0.18, 0.41, 1]
        density.values = [0, 0.026, 0.018, 0]
        system.propertyControllers = [.opacity: SCNParticlePropertyController(animation: density)]
        source.addParticleSystem(system)
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        let active = !reducedMotion && (moment == .meal || moment == .reply(.gesture))
        guard visible != active else { return }
        visible = active
        system.birthRate = active ? 31 : 0
        if !active { system.reset() }
    }
}
