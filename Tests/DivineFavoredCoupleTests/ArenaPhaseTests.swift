@testable import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

/// What the arena does while it is played, while it waits behind a page, and while the road is shown instead.
final class ArenaPhaseTests: XCTestCase {
    /// The beast close by with the encounter running and its claws held back.
    @MainActor private func engagedState() -> RenderState {
        let state = RenderState()
        state.combatEnemy.position = SIMD3(2.5, 0, 0)
        state.combatEnemy.lastAttackTime = .greatestFiniteMagnitude
        state.update(dt: 0.01)
        return state
    }

    /// The scene's quick actions act only while the arena is played: not behind a page or a lost window, and not
    /// while the road is shown.
    @MainActor
    func testQuickActionsActOnlyWhileTheArenaIsPlayed() async {
        let game = await makePlayableGame(for: self)
        let state = RenderState()
        let told = game.lastPurchaseResult
        var opened: [PanelType] = []
        for phase in [RenderState.ArenaPhase.held, .hidden] {
            state.enterArenaPhase(phase)
            WorldQuickAction.gacha.perform(game: game, state: state, open: { opened.append($0) })
            XCTAssertEqual(game.lastPurchaseResult, told, "\(phase)")
            XCTAssertEqual(opened, [], "\(phase)")
        }
        state.enterArenaPhase(.live)
        WorldQuickAction.gacha.perform(game: game, state: state, open: { opened.append($0) })
        if let reason = WorldQuickAction.gacha.disabledReason(game) {
            XCTAssertEqual(game.lastPurchaseResult, reason)
            XCTAssertEqual(opened, [])
        } else {
            XCTAssertEqual(opened, [.gacha])
        }
    }

    @MainActor
    func testAHeldArenaRefusesCombatAndFreezesTheEncounterWhileTheWeatherGoesOn() {
        let state = engagedState()
        XCTAssertEqual(state.arenaPhase, .live)
        XCTAssertTrue(state.isCombatEngaged)
        state.setMoveInput(SIMD2(1, 0))
        let beast = state.combatEnemy, position = state.character3DPosition

        state.enterArenaPhase(.held)
        XCTAssertEqual(state.arenaPhase, .held)
        XCTAssertEqual(state.moveInput, .zero, "leaving play stops the traveller")
        XCTAssertFalse(state.performAttack())
        XCTAssertFalse(state.performUltimate())
        XCTAssertFalse(state.performDodge())
        XCTAssertFalse(state.performJump())
        state.performSkillKey("U")
        XCTAssertNil(state.skillCastHUD)

        // The single 0.01 s update that started the encounter turned the wind from 0 to here.
        let wind = state.windPhase, fog = state.fogNoiseOffset
        XCTAssertGreaterThan(wind, 0)
        for _ in 0..<37 { state.update(dt: 0.01) }
        XCTAssertEqual(state.combatEnemy, beast)
        XCTAssertEqual(state.character3DPosition, position)
        XCTAssertEqual(state.playerCombatHP, 1000)
        XCTAssertTrue(state.activeVFX.isEmpty)
        // The wind keeps turning at its own pace and the fog's noise follows it.
        XCTAssertEqual(state.windPhase, 38 * wind, accuracy: 1e-4)
        XCTAssertEqual(state.fogNoiseOffset, Vec2(x: Int32(sin(state.windPhase) * 100),
                                                  y: Int32(cos(state.windPhase * 0.7) * 50)))
        XCTAssertNotEqual(state.fogNoiseOffset, fog)

        state.enterArenaPhase(.live)
        state.update(dt: 0.01)
        XCTAssertLessThan(state.combatEnemy.position.x, beast.position.x, "the beast comes on again")
    }

    /// Time stands still for the encounter while the arena is held: a cooldown that was running still runs when
    /// play resumes, and a technique being cast has not moved on.
    @MainActor
    func testTheEncountersClockStandsStillWhileTheArenaIsHeld() throws {
        let state = engagedState()
        XCTAssertTrue(state.performAttack())
        XCTAssertFalse(state.performAttack(), "on cooldown")
        state.performSkillKey("U")
        let casting = try XCTUnwrap(state.skillCastHUD)

        state.enterArenaPhase(.held)
        for _ in 0..<100 { state.update(dt: 0.01) }
        XCTAssertEqual(state.skillCastHUD, casting)
        state.enterArenaPhase(.live)
        XCTAssertFalse(state.performAttack(), "the cooldown waited with the arena")
        state.update(dt: 0.01)
        XCTAssertNotEqual(state.skillCastHUD, casting, "the cast moves on with play")
        for _ in 0..<35 { state.update(dt: 0.01) }
        XCTAssertTrue(state.performAttack())
    }

    /// Leaving play stops the traveller where she is: when play resumes she does not drift on at the speed she had.
    @MainActor
    func testLeavingPlayStopsTheTravellerSoThatSheDoesNotDriftWhenPlayResumes() {
        let state = RenderState()
        let start = state.character3DPosition
        state.setMoveInput(SIMD2(1, 0))
        for _ in 0..<20 { state.update(dt: 0.01) }
        let underWay = state.character3DPosition
        XCTAssertGreaterThan(simd_distance(underWay, start), 0.05, "she was under way")
        state.enterArenaPhase(.held)
        state.enterArenaPhase(.live)
        state.update(dt: 0.01)
        XCTAssertEqual(state.character3DPosition.x, underWay.x)
        XCTAssertEqual(state.character3DPosition.z, underWay.z)
    }

    /// A technique from the scene's buttons starts only while the arena is played, and a refusal leaves nothing
    /// waiting and nothing to tell: once the arena is played again the same technique starts at once.
    @MainActor
    func testATechniqueFromTheScenesButtonsStartsOnlyWhileTheArenaIsPlayed() async throws {
        let game = await makePlayableGame(for: self)
        game.equip(skill: .swordControl, to: .slot1)
        let state = RenderState()
        let told = game.lastPurchaseResult
        for phase in [RenderState.ArenaPhase.held, .hidden] {
            state.enterArenaPhase(phase)
            XCTAssertFalse(game.tryActivateSkill(slotIndex: SkillSlot.slot1.index, renderState: state), "\(phase)")
            XCTAssertNil(state.skillCastHUD, "\(phase)")
            XCTAssertFalse(state.isCombatEngaged, "\(phase)")
            XCTAssertEqual(game.lastPurchaseResult, told, "\(phase)")
        }
        state.enterArenaPhase(.live)
        XCTAssertTrue(game.tryActivateSkill(slotIndex: SkillSlot.slot1.index, renderState: state), game.lastPurchaseResult)
        XCTAssertEqual(try XCTUnwrap(state.skillCastHUD).displayName, EquippedSkill.swordControl.name)
        XCTAssertTrue(state.isCombatEngaged)
    }

    @MainActor
    func testWhileTheRoadIsShownALatePackLeavesTheArenaAloneAndLoadsWhenTheArenaReturns() async throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        // The renderer owns the textures; the state only refers to them.
        let textures = TextureManager(device: device)
        defer { withExtendedLifetime(textures) {} }
        let load = try XCTUnwrap(state.loadScenePackIfAvailable(textureManager: textures))
        XCTAssertNil(state.enterArenaPhase(.hidden))
        let light = state.godRayState
        await load.value
        XCTAssertNil(state.lastPackReloadTime)
        XCTAssertEqual(state.godRayState, light)
        XCTAssertNil(state.enterArenaPhase(.hidden), "staying hidden asks for nothing")

        let reload = try XCTUnwrap(state.enterArenaPhase(.held))
        await reload.value
        XCTAssertNotNil(state.lastPackReloadTime)
        // Once the pack is in, coming back from the road again has nothing to load.
        XCTAssertNil(state.enterArenaPhase(.hidden))
        XCTAssertNil(state.enterArenaPhase(.live))
    }

    /// A frame that took no time still shows her as she is to be shown, and moves nothing that moves by steps of time;
    /// a frame that took time moves her on.
    @MainActor
    func testAFrameWithoutTimeLeavesTheCharactersRigAlone() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        XCTAssertTrue(state.use3DCharacter)
        let renderer = try XCTUnwrap(state.character3DRenderer)
        let player = try XCTUnwrap(renderer.authoredRigPlayer)
        func palette() -> Data { Data(bytes: player.buffer.contents(), count: player.buffer.length) }
        let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        func traveller(travelWeight: Float) -> TravellerPose {
            TravellerPose(position: .zero, facing: 0, gaitPhase: 0.3, cycle: gait.cycle, playbackRate: gait.playbackRate,
                          travelWeight: travelWeight, lean: 0)
        }
        let standing = palette()
        player.show(time: 0, traveller: traveller(travelWeight: 1), gaze: .ahead)
        let walking = palette()
        XCTAssertNotEqual(walking, standing)
        player.show(time: 0, traveller: traveller(travelWeight: 0), gaze: .ahead)
        // Her aura moves by steps of time: at this energy it gathers a particle every tenth of a second.
        renderer.setSpiritualEnergy(0.5)
        XCTAssertEqual(renderer.spiritualParticleCount, 0)
        for seconds in [Float(0), -0.01, .nan, .infinity, -.infinity] {
            // Her pose follows from what is to be shown, however long the frame took.
            state.update3DCharacter(time: 0, seconds: seconds, traveller: traveller(travelWeight: 1), gaze: .ahead)
            XCTAssertEqual(palette(), walking, "\(seconds)")
            state.update3DCharacter(time: 0, seconds: seconds, traveller: traveller(travelWeight: 0), gaze: .ahead)
            XCTAssertEqual(palette(), standing, "\(seconds)")
            XCTAssertEqual(renderer.spiritualParticleCount, 0, "\(seconds)")
        }
        // A tenth of a second brings exactly the first particle, and a twentieth more brings none: so none of the
        // frames before took time from the aura or gave it any.
        state.update3DCharacter(time: 0.1, seconds: 0.1, traveller: traveller(travelWeight: 0), gaze: .ahead)
        XCTAssertEqual(renderer.spiritualParticleCount, 1)
        XCTAssertNotEqual(palette(), standing, "standing moves on with time")
        state.update3DCharacter(time: 0.15, seconds: 0.05, traveller: traveller(travelWeight: 0), gaze: .ahead)
        XCTAssertEqual(renderer.spiritualParticleCount, 1)
    }

    /// Slow frames leave her quality as it was set, and her level of detail with it: how finely a frame is drawn
    /// follows the GPU's times instead, for the whole picture.
    @MainActor
    func testSlowFramesLeaveTheCharactersQualityAsItWasSet() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        let renderer = try XCTUnwrap(state.character3DRenderer)
        let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        let walking = TravellerPose(position: .zero, facing: 0, gaitPhase: 0.3, cycle: gait.cycle,
                                    playbackRate: gait.playbackRate, travelWeight: 1, lean: 0)
        var time = 0.0
        for preset in QualityPreset.allCases {
            renderer.qualityPreset = preset
            let detail = renderer.currentLOD
            // Ten frames a second, for three seconds.
            for _ in 0..<30 {
                time += 0.1
                state.update3DCharacter(time: time, seconds: 0.1, traveller: walking, gaze: .ahead)
            }
            XCTAssertEqual(renderer.qualityPreset, preset)
            XCTAssertEqual(renderer.currentLOD, detail, "\(preset)")
        }
    }

    /// The arena plays her walking clip at the pace it moves her, and stands her once it stops being played.
    @MainActor
    func testTheArenaWalksHerAtThePaceItMovesHer() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        XCTAssertNil(state.arenaGait, "the gait comes with the character")
        state.initialize3DCharacter(with: device)
        let player = try XCTUnwrap(state.character3DRenderer?.authoredRigPlayer)
        func palette() -> Data { Data(bytes: player.buffer.contents(), count: player.buffer.length) }
        XCTAssertEqual(state.arenaGait?.weight, 0)
        state.updateArena3DCharacter(time: 1, seconds: 1.0 / 60)
        let standing = palette()
        // Standing is the rig's standing pose at the ambience's time, as a player of its own shows it.
        let reference = try CharacterRigPlayer(rig: player.rig, device: device)
        let stillGait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        reference.show(time: 1, traveller: TravellerPose(position: .zero, facing: 0, gaitPhase: 0, cycle: stillGait.cycle,
                                                          playbackRate: stillGait.playbackRate, travelWeight: 0, lean: 0),
                       gaze: .ahead)
        XCTAssertEqual(standing, Data(bytes: reference.buffer.contents(), count: reference.buffer.length))

        state.setMoveInput(SIMD2(0, -1))
        var phases: [Float] = []
        for _ in 0..<60 {
            state.update(dt: 1.0 / 60)
            phases.append(try XCTUnwrap(state.arenaGait).phase)
        }
        let gait = try XCTUnwrap(state.arenaGait)
        XCTAssertEqual(gait.weight, 1, "she walks")
        XCTAssertEqual(gait.cycle.slower, .walk)
        XCTAssertGreaterThan(Set(phases).count, 50, "her gait moves on with every frame she moves")
        state.updateArena3DCharacter(time: 1, seconds: 1.0 / 60)
        XCTAssertNotEqual(palette(), standing)

        // Held, she stands: her clip shows her standing at the ambience's time, as before she moved.
        state.enterArenaPhase(.held)
        XCTAssertEqual(state.arenaGait?.weight, 0)
        state.updateArena3DCharacter(time: 1, seconds: 1.0 / 60)
        XCTAssertEqual(palette(), standing)
    }

    /// The arena keeps her gait by the simulation's steps, as the road does: at sixty frames a second, and at a hundred
    /// and forty-four, where some frames fall between two steps, she sets off and walks on as she does at a hundred and
    /// twenty.
    @MainActor
    func testTheArenaKeepsHerGaitByStepsWhateverItsFrameRate() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        func walked(frames: Int, seconds: Float) throws -> [LocomotionAnimator] {
            let state = RenderState()
            state.initialize3DCharacter(with: device)
            state.setMoveInput(SIMD2(0, -1))
            return try (0..<frames).map { _ in
                state.update(dt: seconds)
                return try XCTUnwrap(state.arenaGait)
            }
        }
        let sixty = try walked(frames: 30, seconds: 1.0 / 60)
        let oneTwenty = try walked(frames: 60, seconds: 1.0 / 120)
        for (frame, gait) in sixty.enumerated() {
            let alike = oneTwenty[2 * frame + 1]
            XCTAssertEqual(gait.weight, alike.weight, accuracy: 0.02, "\(frame + 1) frames at 60 Hz")
            XCTAssertEqual(gait.phase, alike.phase, accuracy: 0.01, "\(frame + 1) frames at 60 Hz")
        }
        XCTAssertLessThan(sixty[5].weight, 1, "a tenth of a second in, she is still setting off")
        XCTAssertEqual(sixty.last?.weight, 1)
        // Every twenty-fourth of a second is a whole number of frames at both rates.
        let oneFortyFour = try walked(frames: 72, seconds: 1.0 / 144)
        for instant in 1...12 {
            let gait = oneFortyFour[6 * instant - 1], alike = oneTwenty[5 * instant - 1]
            XCTAssertEqual(gait.weight, alike.weight, accuracy: 0.02, "\(instant)/24 s at 144 Hz")
            XCTAssertEqual(gait.phase, alike.phase, accuracy: 0.01, "\(instant)/24 s at 144 Hz")
        }
    }

    /// In the arena her gait moves on by exactly the ground she covers: each frame's ground is shared between the
    /// simulation steps that frame's time fills, at the pace of that frame, and ground covered while no step falls
    /// due waits for the next one.
    @MainActor
    func testTheArenaGaitMovesOnByTheGroundCovered() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        var expected = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        var clock = FixedStepClock()
        var waiting: Float = 0
        state.setMoveInput(SIMD2(0, -1))
        for frame in 0..<90 {
            // Mostly sixty frames a second, and every third frame a short one that falls between two steps.
            let seconds: Float = frame.isMultiple(of: 3) ? 1.0 / 144 : 1.0 / 60
            let start = state.character3DPosition
            state.update(dt: seconds)
            let end = state.character3DPosition
            let covered = hypot(end.x - start.x, end.z - start.z)
            waiting += covered
            let due = clock.advance(by: Double(seconds))
            if due.steps > 0 {
                for _ in 0..<due.steps {
                    _ = expected.advance(distance: waiting / Float(due.steps), speed: covered / seconds, turnRate: 0,
                                         reduceMotion: false)
                }
                waiting = 0
            }
            XCTAssertEqual(state.arenaGait, expected, "frame \(frame)")
        }
        XCTAssertEqual(expected.weight, 1, "she walked")
    }

    /// Loading the character again starts the arena's gait afresh: standing at the start of a cycle, with neither part
    /// of a step's time nor ground carried over from the gait before.
    @MainActor
    func testLoadingTheCharacterAgainStartsTheArenaGaitAfresh() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        state.setMoveInput(SIMD2(0, -1))
        // Sixty-one frames at 144 Hz leave five sixths of a step's time over, and the last frame's ground waiting.
        for _ in 0..<61 { state.update(dt: 1.0 / 144) }
        XCTAssertEqual(state.arenaGait?.weight, 1)
        state.initialize3DCharacter(with: device)
        let fresh = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        XCTAssertEqual(state.arenaGait, fresh)
        // On a clock begun anew, a frame shorter than a step takes none...
        let start = state.character3DPosition
        state.update(dt: 1.0 / 144)
        XCTAssertEqual(state.arenaGait, fresh)
        // ...and the step the next frame completes covers the ground of those two frames alone.
        let middle = state.character3DPosition
        state.update(dt: 1.0 / 144)
        let end = state.character3DPosition
        let first = hypot(middle.x - start.x, middle.z - start.z), second = hypot(end.x - middle.x, end.z - middle.z)
        var expected = fresh
        _ = expected.advance(distance: first + second, speed: second / Float(1.0 / 144), turnRate: 0, reduceMotion: false)
        XCTAssertGreaterThan(expected.phase, 0)
        XCTAssertEqual(state.arenaGait, expected)
    }
}
