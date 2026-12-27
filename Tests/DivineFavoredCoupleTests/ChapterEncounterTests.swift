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
        XCTAssertEqual(next.walkingRoute, .zhongzhou)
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
        XCTAssertEqual(session.walkCheckpoint?.route, .zhongzhou)
        XCTAssertEqual(session.walkCheckpoint?.point, prepared.route.spawn)
        XCTAssertEqual(session.hud.chapter, next.chapter)
        XCTAssertTrue(session.scene?.vertices === prepared.scene.vertices)
        XCTAssertTrue(session.scene?.indices === prepared.scene.indices)
    }
}
