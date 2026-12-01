import SceneKit

/// Stage props follow the same hierarchy as the skinned actor and the camera.
final class HutPerformance {
    private let broken: SCNNode
    private let repaired: SCNNode
    private let sticks: SCNNode
    private let hand: SCNNode
    private let rest: simd_float4x4
    private let drops = SCNParticleSystem()
    private var lifting = false

    init(_ set: RainSet) throws {
        broken = try set.required("Leaking")
        repaired = try set.required("Mended")
        sticks = try set.required("MealChopsticks")
        hand = try set.required("index_1_R")
        rest = sticks.simdWorldTransform
        let outlet = SCNNode()
        outlet.simdPosition = [-0.85,2.39,-0.64]
        drops.birthRate = 0
        drops.particleLifeSpan = 0.67
        drops.birthDirection = .constant
        drops.emittingDirection = SCNVector3(0,-1,0)
        drops.particleVelocity = 1.15
        drops.particleVelocityVariation = 0.16
        drops.acceleration = SCNVector3(0,-6.4,0)
        drops.particleSize = 0.009
        drops.stretchFactor = 0.22
        drops.particleColor = NSColor(srgbRed: 0.65, green: 0.80, blue: 0.89, alpha: 0.67)
        outlet.addParticleSystem(drops)
        set.scene.rootNode.addChildNode(outlet)
        for i in 0..<5 {
            let wolf = try set.required("Wolf" + String(i))
            let step = SCNAction.moveBy(x: -0.02, y: 0.006, z: 0.08, duration: 1.3 + Double(i)*0.17)
            step.timingMode = .easeInEaseOut
            wolf.runAction(.repeatForever(.sequence([step, step.reversed()])))
        }
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        broken.isHidden = moment != .leak
        repaired.isHidden = moment == .leak
        drops.birthRate = moment == .leak && !reducedMotion ? 6.2 : 0
        let next = moment == .reply(.gesture)
        if lifting && !next { sticks.simdWorldTransform = rest }
        lifting = next
        tick()
    }

    func tick() {
        if lifting { sticks.simdWorldPosition = hand.presentation.simdWorldPosition + SIMD3(0,-0.004,0) }
    }
}
