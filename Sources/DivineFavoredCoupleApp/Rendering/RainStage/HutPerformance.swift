import AVFoundation
import AppKit
import SceneKit

/// The same scene is reused in the room, the phone display and chapter replay.
/// Each transition establishes the complete appearance, including a load straight from a save.
final class HutPerformance {
    private let broken, mended, clothes, tableSticks: SCNNode
    private let mat, bed, underBed, table, meal: SCNNode
    private let washing: WashPlace
    private let wardrobe: Wardrobe
    private let expressions: PortraitExpressions
    private let retreat: RetreatShot
    private var playingWarning = false
    private let gesture: HutGesture
    private let consent: MealConsent
    private let steam: RiceSteam
    private let glaze: GlazeDrops
    private let questionDuration: TimeInterval
    private let wolves: [SCNNode]
    private let rainFilm: SCNMaterialProperty
    private let leak: RoofLeak
    private let clearing: ClearingRain
    private let rain = SCNParticleSystem()
    private let rearRain: SCNParticleSystem

    init(_ set: RainSet, expressions: PortraitExpressions, clearing: ClearingRain) throws {
        self.clearing = clearing
        self.expressions = expressions
        let cue = DialogueLine.meal.recording
        guard let url = AppResources.bundle.url(forResource: cue, withExtension: "wav") else { throw StageAssetError.missing(cue) }
        let take = try AVAudioFile(forReading: url)
        guard take.length > 0, take.processingFormat.sampleRate > 0 else { throw StageAssetError.missing(cue) }
        questionDuration = Double(take.length) / take.processingFormat.sampleRate
        broken = try set.required("Leaking")
        mended = try set.required("Mended")
        clothes = try set.required("FoldedClothes")
        tableSticks = try set.required("MealChopsticks")
        meal = try set.required("HotMeal")
        washing = try WashPlace(in: set)
        mat = try set.required("MatMark")
        bed = try set.required("BedMark")
        underBed = try set.required("UnderBedContact")
        table = try set.required("ActorMark")
        wardrobe = try Wardrobe(set)
        let skin = try set.material("Complexion", below: wardrobe.actor)
        let nape = try set.material("Complexion_body", below: wardrobe.actor)
        try RainLights.complexion(face: skin, body: nape)
        rainFilm = try Self.weathering(on: skin)
        leak = try RoofLeak(set)
        gesture = try HutGesture(actor: wardrobe.actor)
        retreat = try RetreatShot(set, actor: wardrobe.actor)
        consent = try MealConsent(set)
        steam = try RiceSteam(set)
        glaze = try GlazeDrops(set)
        wolves = try (0..<5).map { try set.required("Wolf" + String($0)) }
        // Parent these local lights to the renovated room. No firelight can leak into the opening shot.
        for (position, intensity) in [(SIMD3<Float>(-0.50, 1.53, -1.03), 1.16), (SIMD3<Float>(1.61, 1.52, -0.61), 1.12),
                                      (SIMD3<Float>(-1.06, 0.72, -0.93), 1.07),
                                      (SIMD3<Float>(0.48, 0.14, -0.39), 0.24)] {
            let node = SCNNode()
            let glow = SCNLight()
            glow.type = .omni
            glow.color = NSColor(srgbRed: 1, green: 0.655, blue: 0.352, alpha: 1)
            glow.intensity = intensity
            glow.attenuationStartDistance = 0.13
            glow.attenuationEndDistance = 2.3
            node.light = glow
            mended.addChildNode(node)
            node.simdWorldPosition = position
        }
        RainLights.tableReturn(on: meal)
        let canopy = SCNNode()
        canopy.name = "ForestRain"
        // Leave the space between the eaves and the warning camera clear.
        // The roof has a separate, much slower curtain of runoff.
        canopy.simdPosition = [5.62, 4.1, -2.99]
        rain.emitterShape = SCNBox(width: 4.12, height: 0.01, length: 6.18, chamferRadius: 0)
        rain.birthLocation = .volume
        rain.birthDirection = .constant
        rain.emittingDirection = SCNVector3(-0.12, -1, 0.02)
        rain.particleVelocity = 6
        rain.particleVelocityVariation = 0.61
        rain.particleImage = RoofLeak.droplet()
        rain.stretchFactor = 0.012
        rain.particleSize = 0.0035
        rain.particleSizeVariation = 0.0006
        rain.particleLifeSpan = 0.72
        rain.particleColor = NSColor(srgbRed: 0.63, green: 0.74, blue: 0.83, alpha: 0.32)
        canopy.addParticleSystem(rain)
        set.scene.rootNode.addChildNode(canopy)
        // A separate curtain behind the north wall leaves the cot dry.
        guard let shower = rain.copy() as? SCNParticleSystem else {
            throw StageAssetError.missing("窗外雨幕")
        }
        rearRain = shower
        let north = SCNNode()
        north.name = "WindowRain"
        north.simdPosition = [-0.52, 3.77, -3.56]
        rearRain.emitterShape = SCNBox(width: 5.86, height: 0.01, length: 3.07, chamferRadius: 0)
        north.addParticleSystem(rearRain)
        set.scene.rootNode.addChildNode(north)

        for (index, wolf) in wolves.enumerated() {
            let coats = wolf.childNodes { node, _ in node.morpher != nil }
            guard coats.count == 1, let coat = coats.first, let chest = coat.morpher,
                  let inhale = chest.targets.firstIndex(where: { $0.name == "Inhale" }) else {
                throw StageAssetError.missing("Wolf" + String(index) + " · Inhale")
            }
            // Local deformation keeps the pupils aligned and all four feet planted on the uneven ground.
            let period = 2.57 + Double(index) * 0.14
            let cycle = SCNAction.customAction(duration: period) { node, elapsed in
                let phase = elapsed / CGFloat(period) + CGFloat(index) * 0.37
                node.morpher?.setWeight(0.5 - 0.5 * cos(phase * 2 * .pi), forTargetAt: inhale)
            }
            coat.runAction(.repeatForever(cycle), forKey: "breathing")
        }
        stage(.meal, reducedMotion: true)
    }

    /// Pigment and beads share the skinned face UVs. Only the water dries by the fire.
    private static func weathering(on skin: SCNMaterial) throws -> SCNMaterialProperty {
        let layers = [(skin.multiply, "RainDust"), (skin.clearCoat, "RainFilm"), (skin.clearCoatNormal, "RainFilmNormal")]
        for (surface, name) in layers {
            guard let url = AppResources.bundle.url(forResource: name, withExtension: "png", subdirectory: "RainStage"),
                  let image = NSImage(contentsOf: url), let rep = image.representations.first,
                  rep.pixelsWide == 2048, rep.pixelsHigh == 2048 else { throw StageAssetError.missing(name) }
            surface.contents = image
            surface.mappingChannel = skin.diffuse.mappingChannel
            surface.mipFilter = .linear
        }
        skin.clearCoatRoughness.contents = 0.128
        return skin.clearCoat
    }

    /// Called by both the direct camera and the live texture on the handset.
    /// Keep the initial close-up free for the head-turn constraint.
    func playWarning(at seconds: TimeInterval, aspect: Double) {
        guard playingWarning, seconds >= Double(RetreatPath.widen) else { return }
        let t = Float(min(seconds, RetreatPath.duration))
        gesture.warning(at: t)
        expressions.brace(at: t)
        wardrobe.run(at: t)
        retreat.frame(t, aspect: aspect)
    }

    func stage(_ moment: RentalMoment, reducedMotion: Bool) {
        playingWarning = moment == .warning && !reducedMotion
        retreat.reset(afterAttack: moment == .safe)
        let pose = HutPose(moment)
        let leaking = pose == .sheltering
        let outside = pose == .washing
        let cleared = outside || moment == .safe
        rainFilm.intensity = switch pose {
        case .sheltering: 1
        case .washing: 0.91
        case .refuge: 0.78
        case .hiding: 0.72
        case .waiting, .holding: 0.23
        }
        meal.isHidden = cleared
        washing.stage(outside: outside, barred: pose == .refuge, reducedMotion: reducedMotion)
        broken.isHidden = !leaking
        mended.isHidden = leaking
        clothes.isHidden = leaking
        underBed.isHidden = pose != .hiding
        tableSticks.isHidden = pose == .holding
        // The moving pair is skinned to the same bone as the hand. The resting pair belongs to the table.
        let mark: SCNNode = switch pose {
        case .sheltering: mat
        case .washing: washing.outside
        case .refuge: washing.inside
        case .hiding: bed
        case .waiting, .holding: table
        }
        wardrobe.show(pose, at: mark, relativeTo: table)
        if pose == .refuge && !reducedMotion {
            wardrobe.run(at: RetreatPath.rest)
            retreat.holdAtDoor()
        }
        gesture.stage(moment, reducedMotion: reducedMotion)
        consent.stage(moment, reducedMotion: reducedMotion)
        steam.stage(moment, reducedMotion: reducedMotion)
        glaze.stage(visible: !leaking && !cleared, reducedMotion: reducedMotion)
        expressions.stage(fearful: leaking || pose == .hiding, wary: cleared, asking: moment == .meal,
                          take: questionDuration, reducedMotion: reducedMotion)
        for wolf in wolves {
            wolf.isHidden = !outside
            wolf.isPaused = reducedMotion || !outside
        }
        clearing.stage(outside: outside, reducedMotion: reducedMotion)
        leak.stage(active: leaking && !reducedMotion)
        rain.birthRate = reducedMotion ? 0 : 1_500
        rearRain.birthRate = playingWarning ? 775 : 0
        if !playingWarning { rearRain.reset() }
        if reducedMotion { rain.reset() }
    }
}

private enum HutPose {
    case sheltering, hiding, waiting, holding, washing, refuge

    init(_ moment: RentalMoment) {
        switch moment {
        case .leak: self = .sheltering
        case .wolves, .warning: self = .washing
        case .safe: self = .refuge
        case .repaired: self = .hiding
        case .reply(.gesture): self = .holding
        default: self = .waiting
        }
    }
}

private struct Wardrobe {
    let actor: SCNNode
    let drawnUp, foldedArms, washing, hiding, upright, eating, salute, held, flight, kneeling: [SCNNode]

    init(_ set: RainSet) throws {
        guard let actor = set.actor else { throw StageAssetError.missing("李清然") }
        self.actor = actor
        let parts = actor.childNodes { node, _ in node.geometry != nil }
        func select(_ prefix: String, including required: Set<String>) throws -> [SCNNode] {
            let matching = parts.filter { $0.geometry?.name?.hasPrefix(prefix) == true }
            let names = Set(matching.compactMap { $0.geometry?.name })
            guard names.isSuperset(of: required) else {
                throw StageAssetError.missing(required.subtracting(names).sorted().joined(separator: "、"))
            }
            return matching
        }
        let folded = try select("Storm_", including: ["Storm_gathered_skirt", "Storm_patched_hem", "Storm_knee",
                                                     "Storm_hand_R", "Storm_hand_L", "Storm_Rain_locks"])
        let shared = Set(["Storm_gathered_skirt", "Storm_patched_hem", "Storm_knee", "Storm_Rain_locks"])
        drawnUp = folded.filter { shared.contains($0.geometry?.name ?? "") }
        foldedArms = folded.filter { !shared.contains($0.geometry?.name ?? "") }
        washing = try select("Rinse_", including: ["Rinse_hand_L", "Rinse_hand_R",
                                                  "Rinse_hanging_sleeve_L", "Rinse_hanging_sleeve_R"])
        flight = try select("Flight_", including: ["Flight_overskirt", "Flight_shoe_L", "Flight_shoe_R",
                                                   "Flight_stocking_L", "Flight_stocking_R"])
        kneeling = try select("Kneeling_", including: ["Kneeling_folds"])
        hiding = try select("Bed_", including: ["Bed_gathered_skirt", "Bed_hand_R", "Bed_hand_L", "Bed_Damp_wisps"])
        upright = try select("Upright_", including: ["Upright_Damp_wisps"])
        eating = try select("Supper_", including: ["Supper_lap", "Supper_Tailored_band"])
        salute = try select("Await_", including: ["Await_hand_R", "Await_hand_L",
                                                  "Await_hanging_sleeve_R", "Await_hanging_sleeve_L"])
        held = try select("HeldChopstick", including: ["HeldChopstick0", "HeldChopstick1"])
            + select("Taking_", including: ["Taking_bite", "Taking_hand_R", "Taking_hand_L",
                                            "Taking_hanging_sleeve_R", "Taking_hanging_sleeve_L"])
    }

    func run(at t: Float) {
        let unfolded = t >= RetreatPath.rise
        // One skin from the return to the window through the door dialogue.
        // Both shoes remain bound even when the gathering hides them.
        let gathered = t >= WindowSalute.watch
        for node in drawnUp { node.isHidden = unfolded && node.geometry?.name != "Storm_Rain_locks" }
        for node in flight {
            let covered = node.geometry?.name?.hasPrefix("Flight_shoe_") != true
            node.isHidden = !unfolded || (gathered && covered)
        }
        for node in kneeling { node.isHidden = !gathered }
        for node in washing { node.isHidden = false }
        for node in foldedArms { node.isHidden = true }
    }

    func show(_ pose: HutPose, at mark: SCNNode, relativeTo origin: SCNNode) {
        for node in flight { node.isHidden = true }
        for node in kneeling { node.isHidden = true }
        actor.simdWorldPosition = mark.simdWorldPosition
        actor.simdWorldOrientation = mark.simdWorldOrientation * origin.simdWorldOrientation.inverse
        let folded = pose == .sheltering || pose == .refuge
        for node in drawnUp { node.isHidden = !folded && pose != .washing }
        for node in foldedArms { node.isHidden = !folded }
        for node in washing { node.isHidden = pose != .washing }
        for node in hiding { node.isHidden = pose != .hiding }
        for node in upright { node.isHidden = pose == .hiding }
        for node in eating { node.isHidden = pose != .waiting && pose != .holding }
        for node in salute { node.isHidden = pose != .waiting }
        for node in held { node.isHidden = pose != .holding }
    }
}
