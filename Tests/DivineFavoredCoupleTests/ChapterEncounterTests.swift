import AVFoundation
import GameKernel
import MetalKit
import SwiftUI
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class ChapterEncounterTests: XCTestCase {
    private func read(_ route: CangyunWalkRoute.ID) throws -> JourneyGuide {
        try JourneyGuide(route: CangyunWalkRoute.load(route))
    }

    func testRiddleSequenceNeedsThreeCorrectAnswersAndCannotSkip() throws {
        var fair = LanternFair()
        XCTAssertEqual(LanternFair.slips.count, 3)
        for (index, solution) in ["倒影", "新月", "花灯"].enumerated() {
            XCTAssertEqual(fair.index, index)
            XCTAssertEqual(fair.status, .asking)
            fair.move(by: -1)
            XCTAssertEqual(fair.selection, 2)
            fair.answer(3)
            XCTAssertEqual(fair.status, .asking)
            let options = fair.current.options
            XCTAssertEqual(Set(options).count, 3)
            for i in options.indices where options[i] != solution {
                fair.answer(i)
                XCTAssertEqual(fair.status, .hint)
                XCTAssertFalse(fair.current.hint.isEmpty)
                XCTAssertEqual(fair.index, index)
            }
            let answer = try XCTUnwrap(options.firstIndex(of: solution))
            fair.move(by: answer - fair.selection)
            fair.advance()
            XCTAssertEqual(fair.status, .correct)
            fair.answer((answer + 1) % options.count)
            XCTAssertEqual(fair.status, .correct)
            XCTAssertFalse(fair.current.explanation.isEmpty)
            fair.advance()
        }
        XCTAssertEqual(fair.status, .completed)
        let ended = fair
        fair.advance()
        XCTAssertEqual(fair, ended)
        let youdu = try read(.youdu)
        XCTAssertEqual(youdu.notes.filter(\.isRiddle).map(\.id.rawValue), ["youdu.riddles"])
    }

    func testMarkerAndWalkPositionUseTheSameVersionSevenWrite() async throws {
        let game = await makePlayableGame(for: self)
        let before = game.saveState.narrative
        let route = try CangyunWalkRoute.load(.youdu)
        let note = try XCTUnwrap(read(.youdu).notes.first(where: \.isRiddle))
        let point = CangyunWalkPoint(x: 1.24, distance: 30.21)
        let marker = CangyunWalkCheckpoint(route: route.id, point: point, facing: 0.187)
        let stage = try WorldStage(route: route, checkpoint: marker, clips: LegacyLocomotion.walkOnly(), settings: .init())
        XCTAssertEqual(stage.guide.prompt, .note(note))

        do {
            try await game.rememberJourneyNote(note, at: .init(route: .wetland, point: point, facing: 0))
            XCTFail("A vanished prompt cannot write a different visit")
        } catch let problem as CangyunWalkRoute.RouteError {
            guard case .invalidCheckpoint(.wetland) = problem else { throw problem }
        }
        XCTAssertFalse(note.isRead(in: game.saveState.interactions))
        XCTAssertNil(game.saveState.walkCheckpoint)

        try await game.rememberJourneyNote(note, at: marker)
        let restored = GameStateManager(saveURL: game.saveURL, automaticallyLoad: false)
        await restored.loadGame()
        XCTAssertTrue(restored.canPlay)
        let stored = restored.saveState
        XCTAssertEqual(stored.schemaVersion, 7)
        XCTAssertEqual(stored.walkCheckpoint, marker)
        XCTAssertEqual(stored.narrative, before)
        XCTAssertTrue(note.isRead(in: stored.interactions))
        XCTAssertEqual(stored.interactions.seenLines, Set(note.item.dialogue.lines.map(\.id)))
        XCTAssertTrue(stored.interactions.usedInteractions.isEmpty)
        let revisited = try WorldStage(route: route, checkpoint: stored.walkCheckpoint,
                                       clips: LegacyLocomotion.walkOnly(), settings: .init())
        XCTAssertEqual(revisited.guide.prompt, .note(note))
    }

    func testMenuInputsOnlyReachTheOpenSlipAndCancelTakesPrecedence() async throws {
        let game = await makePlayableGame(for: self)
        let router = LegacyActionRouter()
        var reading = false
        var actions: [InputAction] = []
        var dismissals = 0
        router.targets = .init(state: RenderState(), game: game, back: { dismissals += 1 },
                               readingChapter: { reading }, chapterKey: { actions.append($0) })
        var frame = InputFrame(context: .menu, device: .gamepad)
        frame.pressed = [.menuConfirm]
        router.route(frame)
        XCTAssertFalse(router.takesInMenus(.menuConfirm))
        XCTAssertTrue(actions.isEmpty)
        reading = true
        XCTAssertTrue(router.takesInMenus(.menuConfirm))
        router.route(frame)
        frame.pressed = [.menuDown]
        router.route(frame)
        frame.pressed = [.menuConfirm, .menuCancel]
        router.route(frame)
        XCTAssertEqual(dismissals, 1)
        XCTAssertEqual(actions, [.menuConfirm, .menuDown])
        XCTAssertEqual(PlayHUD.interactionKey(.key(.keyE)), "E")
        XCTAssertEqual(PlayHUD.interactionKey(.pad(.south)), "下键")
    }

    func testNoteCamerasRejectForeignNamesDuplicatesAndBrokenLenses() throws {
        let route = try CangyunWalkRoute.load(.hunterHouse)
        let record = JourneyInspection(note: "hunter_house.basket", eye: [-1.2, 2.46, -1.1],
                                       target: [-2.1, 1.9, -2.4], fieldOfView: 43)
        XCTAssertTrue(try JourneyInspection.checked(nil, route: route).isEmpty)
        XCTAssertThrowsError(try JourneyInspection.checked([], route: route))
        XCTAssertEqual(try JourneyInspection.checked([record], route: route).count, 1)
        XCTAssertThrowsError(try JourneyInspection.checked([record, record], route: route))
        XCTAssertThrowsError(try JourneyInspection.checked([record], route: CangyunWalkRoute.load(.wetland)))
        XCTAssertThrowsError(try JourneyInspection.checked([record], route: nil))
        for (target, fov) in [(record.eye, Float(40)), (record.eye + SIMD3(0, 1, 0), 43),
                              (record.target, 185), (record.target, .nan),
                              (SIMD3<Float>(0, 0, .infinity), 40), (SIMD3<Float>(207, 1, -18), 48)] {
            let invalid = JourneyInspection(note: record.note, eye: record.eye, target: target, fieldOfView: fov)
            XCTAssertThrowsError(try JourneyInspection.checked([invalid], route: route))
        }
    }

    private func assertStrike(_ effect: AudioService.SFX, recording name: String, minimumFrames: AVAudioFramePosition = 96_000) throws {
        XCTAssertNil(AudioService.systemFallback(for: effect))
        let recordings = AudioService.recordings(of: effect)
        XCTAssertEqual(recordings.map(\.name), [name])
        let recording = try XCTUnwrap(recordings.first)
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: recording.name, withExtension: recording.ext))
        let file = try AVAudioFile(forReading: url)
        XCTAssertEqual(file.processingFormat.sampleRate, 48_000)
        XCTAssertEqual(file.processingFormat.channelCount, 2)
        XCTAssertGreaterThan(file.length, minimumFrames)
        let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: 2400))
        try file.read(into: buffer)
        let waveform = try XCTUnwrap(buffer.floatChannelData)
        XCTAssertGreaterThan((0..<Int(buffer.frameLength)).map { abs(waveform[0][$0]) }.max() ?? 0, 0.10)
    }

    func testDeckImpactsFollowBothShoesAndStaySilentOnRestore() throws {
        try assertStrike(.deckLeft, recording: "deck_left", minimumFrames: 20_015)
        try assertStrike(.deckRight, recording: "deck_right", minimumFrames: 20_015)
        let schedule = [323, 334, 345, 356, 367, 378, 389, 400, 411]
        let sound: [ChapterPerformance.Sound] = [
            .deckLeft, .deckRight, .deckLeft, .deckRight, .deckLeft, .deckRight, .deckLeft, .deckRight, .deckLeft
        ]
        for rate in [24, 60, 120] {
            var clock = ChapterPerformance(route: .greyOmen)
            clock.advance(distance: -7, seconds: 1 / Double(rate))
            var heard = [ChapterPerformance.Sound]()
            var ticks = [Int]()
            for tick in 1...(21 * rate) {
                let previous = clock
                clock.advance(distance: -7, seconds: 1 / Double(rate))
                for effect in clock.sounds(since: previous) {
                    ticks.append(tick)
                    heard.append(effect)
                }
            }
            XCTAssertEqual(heard, sound)
            XCTAssertEqual(ticks, schedule.map { ($0 * rate + 23) / 24 })
            XCTAssertEqual(clock.age, 18)
            let paused = clock
            clock.advance(distance: -7, seconds: 7)
            XCTAssertTrue(clock.sounds(since: paused).isEmpty)
            XCTAssertEqual(clock.age, 18)
            clock.advance(distance: -33, seconds: 0.1)
            XCTAssertNil(clock.age)
            let outside = clock
            clock.advance(distance: 4, seconds: 0.1)
            XCTAssertEqual(clock.age, 18)
            XCTAssertTrue(clock.sounds(since: outside).isEmpty)
        }
    }

    func testFingersSoundOnceWhenTheGripCloses() throws {
        try assertStrike(.knuckles, recording: "knuckles", minimumFrames: 35_519)
        for hz in [24, 60, 120] {
            var clock = ChapterPerformance(route: .closedWeek)
            clock.advance(distance: 8, seconds: 1)
            var contact = [Int]()
            for i in 1...(hz * 18) {
                let previous = clock
                clock.advance(distance: 8, seconds: 1 / Double(hz))
                for sound in clock.sounds(since: previous) {
                    XCTAssertEqual(sound, .knuckles)
                    contact.append(i)
                }
            }
            XCTAssertEqual(contact, [hz * 45 / 4])
            let end = clock
            clock.advance(distance: -25, seconds: 1)
            XCTAssertTrue(clock.sounds(since: end).isEmpty)
            let outside = clock
            clock.advance(distance: 8, seconds: 1)
            XCTAssertTrue(clock.sounds(since: outside).isEmpty)
            let first = clock
            clock.advance(distance: 8, seconds: 13.17)
            XCTAssertEqual(clock.sounds(since: first), [.knuckles])
        }
    }

    func testTalonTracksTheBladeAcrossPausesAndRestoredVisits() async throws {
        try assertStrike(.talonStrike, recording: "talon_strike")
        let sound = RecordingFootsteps()
        let session = makeSession(footsteps: sound)
        session.renderState.initialize3DCharacter(with: try XCTUnwrap(MTLCreateSystemDefaultDevice()))
        let visit = try await WalkRequest(route: .linchuan, checkpoint: nil).load(current: nil)
        func enter(_ metres: Float) throws {
            try session.enterWorld(visit.route, scene: visit.scene,
                checkpoint: .init(route: .linchuan, point: .init(x: 0, distance: metres), facing: 0))
        }
        func advance(_ ticks: Int) throws {
            for _ in 0..<ticks { _ = try XCTUnwrap(session.runFrame(interval: 1.0 / 30, focus: .playing)) }
        }
        try enter(0.18)
        try advance(143)
        XCTAssertTrue(sound.effects.isEmpty)
        XCTAssertNil(session.hud.prompt)
        let held = try XCTUnwrap(session.visit?.stage.performance.age)
        XCTAssertLessThan(held, 4.875)
        session.facts.page = .menu
        XCTAssertEqual(session.mode.overlay, .opaque)
        for _ in 0..<18 {
            XCTAssertNil(session.runFrame(interval: 1.0 / 30, focus: .playing))
        }
        XCTAssertEqual(session.visit?.stage.performance.age, held)
        XCTAssertTrue(sound.effects.isEmpty)
        session.facts.page = nil
        try advance(7)
        let impact = try XCTUnwrap(session.visit?.stage.performance)
        XCTAssertEqual(sound.effects, [.talonStrike])
        guard case .note(let note) = session.hud.prompt else { return XCTFail("Missing clash") }
        XCTAssertEqual(note.id.rawValue, "linchuan.claw")
        XCTAssertGreaterThan(try XCTUnwrap(impact.phase(reduceMotion: false)).impactLight.w, 0)
        XCTAssertEqual(impact.phase(reduceMotion: true)?.impactLight, .zero)
        try advance(21)
        XCTAssertEqual(session.visit?.stage.performance.phase(reduceMotion: false)?.impactLight, .zero)
        try enter(12.4)
        try advance(159)
        XCTAssertEqual(sound.effects, [.talonStrike])
    }

    func testSummonsKeepsBothClapsOnTheContactFrames() throws {
        try assertStrike(.summons, recording: "yaochi_clap", minimumFrames: 28_799)
        for hz in [24, 30, 60, 120] {
            var scene = ChapterPerformance(route: .yaochiCell)
            scene.advance(distance: 15, seconds: 0.01)
            var heard = [Int]()
            for step in 1...(hz * 14) {
                let before = scene
                scene.advance(distance: 15, seconds: 1 / Double(hz))
                for effect in scene.sounds(since: before) {
                    XCTAssertEqual(effect, .summons)
                    heard.append(step)
                }
            }
            XCTAssertEqual(heard, [233, 249].map { ($0 * hz + 23) / 24 }, "Contact ticks at \(hz) Hz")
        }
        var scene = ChapterPerformance(route: .yaochiCell)
        scene.advance(distance: 14, seconds: 0.01)
        scene.advance(distance: 14, seconds: 9.61)
        let start = scene
        scene.advance(distance: 14, seconds: 0.81)
        XCTAssertEqual(scene.sounds(since: start), [.summons, .summons])
        let end = scene
        scene.advance(distance: 14, seconds: 0.1)
        XCTAssertTrue(scene.sounds(since: end).isEmpty)
        XCTAssertTrue(start.sounds(since: end).isEmpty)
        scene.advance(distance: -1, seconds: 0.1)
        XCTAssertTrue(scene.sounds(since: start).isEmpty)
    }

    func testTalonOnlySoundsOnceWhenADroppedFrameSpansTheWholeFlash() throws {
        var scene = ChapterPerformance(route: .linchuan)
        scene.advance(distance: 1, seconds: 0.01)
        scene.advance(distance: 1, seconds: 4.82)
        let before = scene
        scene.advance(distance: 1, seconds: 0.46)
        XCTAssertEqual(scene.sounds(since: before), [.talonStrike])
        XCTAssertEqual(scene.phase(reduceMotion: false)?.impactLight, .zero)
        let after = scene
        scene.advance(distance: 1, seconds: 0.03)
        XCTAssertEqual(scene.sounds(since: after), [])
        var elsewhere = ChapterPerformance(route: .ascensionDesk)
        elsewhere.advance(distance: -3.31, seconds: 0.1)
        XCTAssertEqual(scene.sounds(since: elsewhere), [])
    }

    func testBellStrikeAndPortraitFollowTheVisitRatherThanReloadOrPause() async throws {
        XCTAssertEqual(AudioService.systemFallback(for: .uiTap), "Tink")
        try assertStrike(.deskBell, recording: "ascension_bell")
        let sound = RecordingFootsteps()
        let session = makeSession(footsteps: sound)
        session.renderState.initialize3DCharacter(with: try XCTUnwrap(MTLCreateSystemDefaultDevice()))
        let report = try await WalkRequest(route: .ascensionDesk, checkpoint: nil).load(current: nil)
        func enter(_ metres: Float) throws {
            try session.enterWorld(report.route, scene: report.scene,
                checkpoint: .init(route: .ascensionDesk, point: .init(x: 0, distance: metres), facing: 0))
        }
        func advance(_ ticks: Int) {
            for _ in 0..<ticks { _ = session.runFrame(interval: 1.0/30, focus: .playing) }
        }
        try enter(-3.31)
        advance(10)
        XCTAssertTrue(sound.effects.isEmpty)
        XCTAssertNil(session.hud.prompt)
        let held = session.visit?.stage.performance.age
        session.facts.page = .menu
        advance(54)
        XCTAssertEqual(session.visit?.stage.performance.age, held)
        XCTAssertTrue(sound.effects.isEmpty)
        session.facts.page = nil
        advance(7)
        XCTAssertEqual(sound.effects, [.deskBell])
        guard case .note(let alert) = session.hud.prompt else { return XCTFail("Alarm is missing") }
        XCTAssertEqual(alert.id.rawValue, "ascension_desk.bell")
        session.hub.keyDown(Key.s)
        advance(29)
        session.hub.keyUp(Key.s)
        session.hub.keyDown(Key.w)
        advance(37)
        session.hub.keyUp(Key.w)
        XCTAssertEqual(sound.effects, [.deskBell])
        try enter(14.7)
        advance(72)
        XCTAssertNil(session.hud.prompt)
        advance(46)
        guard case .note(let note) = session.hud.prompt else { return XCTFail("Missing portrait") }
        XCTAssertEqual(note.id.rawValue, "ascension_desk.portrait")
        XCTAssertEqual(sound.effects, [.deskBell])
    }

    func testExaminingTheBasketLeavesTheWalkCameraAndSavePointIntact() async throws {
        let game = await makePlayableGame(for: self)
        let session = makeSession()
        let arrival = try await WalkRequest(route: .hunterHouse, checkpoint: nil).load(current: nil)
        let start = CangyunWalkCheckpoint(route: .hunterHouse, point: .init(x: -0.44, distance: 1.12), facing: -0.978)
        session.renderState.initialize3DCharacter(with: try XCTUnwrap(MTLCreateSystemDefaultDevice()))
        try session.enterWorld(arrival.route, scene: arrival.scene, checkpoint: start)
        session.router.targets = .init(state: session.renderState, game: game, back: { [weak session] in
            session?.facts.page = nil
        }, interact: { [weak session] in
            guard let session, let prompt = session.hud.prompt else { return }
            session.facts.page = .encounter(prompt)
        })
        func tick() throws -> WorldFrame {
            try XCTUnwrap(session.runFrame(interval: 1.0 / 60, focus: .playing))
        }
        let initial = try tick()
        guard case .note(let note) = session.hud.prompt else { return XCTFail("Basket not in range") }
        XCTAssertEqual(note.id.rawValue, "hunter_house.basket")
        let lens = try XCTUnwrap(arrival.scene.inspections[note.id.rawValue]?.reference)
        let other = try XCTUnwrap(read(.hunterHouse).notes.first { $0.id.rawValue == "hunter_house.meal" })
        let guide = try XCTUnwrap(session.visit?.stage.guide)
        XCTAssertNil(arrival.scene.inspection(page: .encounter(.note(other)), guide: guide))
        XCTAssertNil(arrival.scene.inspection(page: .menu, guide: guide))
        session.hub.keyDown(Key.f)
        _ = try tick()
        session.hub.keyUp(Key.f)
        XCTAssertEqual(session.facts.page, .encounter(.note(note)))
        for _ in 0..<4 {
            let frame = try tick()
            XCTAssertEqual(frame.camera, lens)
            XCTAssertEqual(frame.figure.position, initial.figure.position)
            XCTAssertEqual(session.walkCheckpoint, start)
        }
        session.hub.keyDown(Key.escape)
        _ = try tick()
        session.hub.keyUp(Key.escape)
        let closed = try tick()
        XCTAssertNil(session.facts.page)
        XCTAssertEqual(closed.camera, initial.camera)
        XCTAssertEqual(session.walkCheckpoint, start)
    }

    func testBroadcastReplayLeavesTheChapterPausedAtItsOriginalAgeAndPosition() async throws {
        let sounds = RecordingFootsteps()
        let session = makeSession(footsteps: sounds)
        let arrival = try await WalkRequest(route: .bloodKiln, checkpoint: nil).load(current: nil)
        let marker = CangyunWalkCheckpoint(route: .bloodKiln, point: .init(x: 0.13, distance: -3.31), facing: 0.19)
        try session.enterWorld(arrival.route, scene: arrival.scene, checkpoint: marker)
        func tick() throws -> WorldFrame {
            try XCTUnwrap(session.runFrame(interval: 1.0 / 24, focus: .playing))
        }
        for _ in 0..<91 { _ = try tick() }
        XCTAssertFalse(session.startReplay())
        guard case .note(let note) = session.hud.prompt else { return XCTFail("Missing phone prompt") }
        XCTAssertTrue(note.isBroadcast)
        let unrelated = try XCTUnwrap(read(.bloodKiln).notes.first { !$0.isBroadcast })
        session.facts.page = .encounter(.note(unrelated))
        XCTAssertFalse(session.startReplay())
        session.facts.page = .encounter(.note(note))
        let original = try tick()
        let age = try XCTUnwrap(original.performance?.age)
        XCTAssertGreaterThan(age, 3)
        XCTAssertEqual(try tick().camera, original.camera)
        XCTAssertTrue(session.startReplay())
        session.hub.keyDown(Key.w)
        let first = try tick()
        XCTAssertEqual(first.performance?.age, 0)
        var previous = first
        for i in 1...308 {
            let live = try tick()
            XCTAssertEqual(session.walkCheckpoint, marker)
            XCTAssertEqual(session.visit?.stage.performance.age, age)
            XCTAssertEqual(live.figure.position, first.figure.position)
            XCTAssertLessThan(simd_distance(live.camera.eye, previous.camera.eye), 0.06)
            if i == 163 { XCTAssertNotEqual(live.camera, first.camera) }
            previous = live
        }
        session.hub.keyUp(Key.w)
        XCTAssertEqual(try XCTUnwrap(previous.performance?.age), 12.75, accuracy: 0.0001)
        XCTAssertTrue(sounds.effects.isEmpty)
        XCTAssertTrue(session.startReplay())
        XCTAssertEqual(try tick().camera, first.camera)
        session.closeReplay()
        XCTAssertEqual(try tick().camera, original.camera)
        XCTAssertTrue(session.startReplay())
        session.systemReducesMotion = true
        XCTAssertFalse(session.watchingReplay)
        XCTAssertFalse(session.startReplay())
        let still = try tick()
        XCTAssertEqual(try tick().camera, still.camera)
        session.systemReducesMotion = false
        XCTAssertTrue(session.startReplay())
        session.facts.page = nil
        XCTAssertFalse(session.watchingReplay)
        XCTAssertEqual(session.walkCheckpoint, marker)
        XCTAssertGreaterThan(try XCTUnwrap(tick().performance?.age), age)
        XCTAssertNil(session.visit?.fault)
    }

    func testTheValleyEarthAndSwordPavilionLoadAndWalkThroughToZhongzhou() async throws {
        let session = makeSession()
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        session.renderState.initialize3DCharacter(with: device)
        XCTAssertTrue(session.renderState.character3DRuntimeAssetStatus.isReady)
        let pairs: [(CangyunWalkRoute.ID, CangyunWalkRoute.ID)] = [
            (.lingxi, .longteng), (.longteng, .deadSite), (.deadSite, .linchuan),
            (.linchuan, .bloodKiln), (.bloodKiln, .sectSendoff), (.sectSendoff, .zhongzhou)
        ]
        var step = try await WalkRequest(route: .lingxi, checkpoint: nil).load(current: nil)
        try session.enterWorld(step.route, scene: step.scene, checkpoint: nil)
        for (from, destination) in pairs {
            XCTAssertEqual(session.walkCheckpoint?.route, from)
            _ = try XCTUnwrap(session.runFrame(interval: 1.0 / 30, focus: .playing))
            let stop = step.route.extent.upperBound
            session.hub.keyDown(Key.w)
            let limit = Int((stop - step.route.spawn.distance) * 21) + 64
            var notes = Set<String>()
            for _ in 0..<limit {
                _ = try XCTUnwrap(session.runFrame(interval: 1.0 / 20, focus: .playing))
                if case .note(let note) = session.hud.prompt { notes.insert(note.id.rawValue) }
                if case .onward = session.hud.prompt { break }
            }
            session.hub.keyUp(Key.w)
            _ = session.runFrame(interval: 1.0 / 20, focus: .playing)
            let visited = try XCTUnwrap(session.visit)
            XCTAssertNil(visited.fault)
            XCTAssertEqual(notes, Set(visited.stage.guide.notes.map { $0.id.rawValue }))
            guard case .onward(let next) = session.hud.prompt else { return XCTFail("Walk ended before \(destination)") }
            XCTAssertEqual(next.walkingRoute, destination)
            let before = try XCTUnwrap(session.walkCheckpoint)
            step = try await WalkRequest(route: next.walkingRoute, checkpoint: nil).load(current: session.scene)
            XCTAssertEqual(session.walkCheckpoint, before)
            try session.enterWorld(step.route, scene: step.scene, checkpoint: nil)
            XCTAssertEqual(session.walkCheckpoint?.point, step.route.spawn)
            XCTAssertEqual(session.walkCheckpoint?.route, destination)
            XCTAssertTrue(session.scene?.vertices === step.scene.vertices)
        }
    }

    func testLiveSessionPressHoldCancelAndCrossingUseRealUploadedGeometry() async throws {
        let game = await makePlayableGame(for: self)
        let session = makeSession()
        let arrival = try await WalkRequest(route: .wetland, checkpoint: nil).load(current: nil)
        let point = CangyunWalkPoint(x: 1.49, distance: 11.51)
        let marker = CangyunWalkCheckpoint(route: .wetland, point: point, facing: 0)
        try session.enterWorld(arrival.route, scene: arrival.scene, checkpoint: marker)
        var presses = 0
        session.router.targets = .init(state: session.renderState, game: game, back: { [weak session] in
            session?.facts.page = nil
        }, interact: { [weak session] in
            guard let session, let prompt = session.hud.prompt else { return }
            presses += 1
            session.facts.page = .encounter(prompt)
        })
        func tick() { _ = session.runFrame(interval: 1.0 / 60, focus: .playing) }
        tick()
        guard case .note(let note) = session.hud.prompt else { return XCTFail("Phone was not offered") }
        XCTAssertEqual(note.id.rawValue, "wetland.phone")
        XCTAssertEqual(session.hud.chapter, "第 96 章")
        XCTAssertFalse(session.hud.canTalkAtGate)
        session.hub.keyDown(Key.f)
        tick()
        XCTAssertEqual(session.facts.page, .encounter(.note(note)))
        session.hub.keyDown(Key.w)
        for _ in 0..<30 { tick() }
        XCTAssertEqual(presses, 1)
        XCTAssertEqual(session.walkCheckpoint, marker)
        XCTAssertNil(session.hud.prompt)
        session.hub.keyUp(Key.f)
        session.hub.keyUp(Key.w)
        session.hub.keyDown(Key.escape)
        tick()
        session.hub.keyUp(Key.escape)
        tick()
        XCTAssertNil(session.facts.page)
        XCTAssertEqual(session.hud.prompt, .note(note))
        session.hub.keyDown(Key.w)
        for _ in 0..<360 { tick() }
        session.hub.keyUp(Key.w)
        tick()
        guard case .onward(let next) = session.hud.prompt else { return XCTFail("Missing chapter crossing") }
        XCTAssertEqual(next.walkingRoute, .lingxi)
        let last = session.walkCheckpoint
        let request = WalkRequest(route: next.walkingRoute, checkpoint: nil)
        let cancelled = Task { @MainActor in
            _ = try await request.load(current: nil)
        }
        cancelled.cancel()
        do {
            try await cancelled.value
            XCTFail("Cancelled visit changed the world")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
        XCTAssertEqual(session.walkCheckpoint, last)
        XCTAssertTrue(session.scene?.vertices === arrival.scene.vertices)
        XCTAssertTrue(session.scene?.indices === arrival.scene.indices)

        let prepared = try await request.load(current: arrival.scene)
        XCTAssertTrue(session.scene?.vertices === arrival.scene.vertices)
        XCTAssertTrue(session.scene?.indices === arrival.scene.indices)
        XCTAssertThrowsError(try session.enterWorld(prepared.route, scene: prepared.scene, checkpoint: marker))
        XCTAssertTrue(session.scene?.vertices === arrival.scene.vertices)
        XCTAssertTrue(session.scene?.indices === arrival.scene.indices)
        XCTAssertEqual(session.walkCheckpoint, last)
        try session.enterWorld(prepared.route, scene: prepared.scene, checkpoint: nil)
        tick()
        XCTAssertEqual(session.walkCheckpoint?.route, .lingxi)
        XCTAssertEqual(session.walkCheckpoint?.point, prepared.route.spawn)
        XCTAssertEqual(session.hud.chapter, next.chapter)
        XCTAssertTrue(session.scene?.vertices === prepared.scene.vertices)
        XCTAssertTrue(session.scene?.indices === prepared.scene.indices)
    }
}
