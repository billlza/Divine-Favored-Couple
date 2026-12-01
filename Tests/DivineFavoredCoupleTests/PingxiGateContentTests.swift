import AVFoundation
import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

/// The gate conversation as data must say exactly what `StreetConversationView` plays today.
final class PingxiGateContentTests: XCTestCase {
    private let today: [DialogueLine] = [.streetQuestion, .streetSleeves, .streetAnswer]

    private func gate() throws -> Interactable {
        let content = try InteractionContent.load(.pingxi)
        XCTAssertEqual(content.interactables.count, 1, "the gate is the only interactable on the Pingxi road")
        return try XCTUnwrap(content.interactables.first)
    }

    func testTheGateConversationIsTodaysThreeLines() throws {
        let script = try gate().dialogue
        XCTAssertEqual(script.id.rawValue, "pingxi.gate")
        XCTAssertEqual(script.lines.map(\.speaker), today.map(\.voice.rawValue))
        XCTAssertEqual(script.lines.map(\.text), today.map(\.words))
        XCTAssertEqual(script.lines.map { $0.voice?.id }, today.map(\.recording))
        XCTAssertEqual(script.lines.map(\.id.rawValue), ["pingxi.gate.question", "pingxi.gate.sleeves", "pingxi.gate.answer"])
    }

    func testEachVoiceLastsAsLongAsItsRecording() throws {
        for line in try gate().dialogue.lines {
            let voice = try XCTUnwrap(line.voice)
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: voice.id, withExtension: "wav"), voice.id)
            let file = try AVAudioFile(forReading: url)
            let seconds = Double(file.length) / file.processingFormat.sampleRate
            XCTAssertEqual(voice.duration, seconds, accuracy: 1e-6, voice.id)
        }
    }

    func testTheTalkIsTodaysPromptAtTheRealTownEntrance() throws {
        let gate = try gate()
        XCTAssertEqual(gate.id.rawValue, "pingxi.gate.talk")
        XCTAssertEqual(gate.verb, "与陈怀安交谈", "the words of StreetTalkPrompt")
        XCTAssertEqual(gate.confirmation, .press, "F, pressed once")
        XCTAssertFalse(gate.onceOnly, "today the conversation is offered again every time it ends")
        XCTAssertEqual(gate.context, .world)
        XCTAssertEqual(gate.viewHalfAngle, .pi, accuracy: 1e-6, "today the way the traveller faces does not matter")
        XCTAssertEqual(gate.radius, 3)

        let route = try CangyunWalkRoute.load(.pingxi)
        let entrance = CangyunWalkPoint(x: gate.position.x, distance: -gate.position.z)
        XCTAssertEqual(entrance.distance, route.townEntrance, "on the line where the town begins")
        XCTAssertTrue(route.contains(entrance))
        XCTAssertEqual(gate.position.y, try XCTUnwrap(route.height(at: entrance)), accuracy: 1e-4, "on the ground")
        let leftmost = route.move(from: entrance, by: SIMD2(-10, 0)).x
        let rightmost = route.move(from: entrance, by: SIMD2(10, 0)).x
        XCTAssertEqual(gate.position.x, (leftmost + rightmost) / 2, accuracy: 1e-3, "in the middle of the road")
    }

    /// Today the talk is offered anywhere past the entrance. As content it reaches 3 m around the gate, on both sides
    /// of the entrance line, which is the one change in where it is offered.
    func testTheTalkReachesThreeMetresEitherSideOfTheEntrance() throws {
        let content = try InteractionContent.load(.pingxi)
        let route = try CangyunWalkRoute.load(.pingxi)
        let gate = try XCTUnwrap(content.interactables.first)
        let entrance = CangyunWalkPoint(x: gate.position.x, distance: route.townEntrance)
        for (metres, offered) in [(Float(-2.5), true), (2.5, true), (-3.5, false), (3.5, false)] {
            let point = route.move(from: entrance, by: SIMD2(0, metres))
            XCTAssertEqual(point.distance, route.townEntrance + metres, accuracy: 1e-4, "the road goes on there")
            var rig = InteractionRig(content: content)
            rig.stand(at: SIMD3(point.x, try XCTUnwrap(route.height(at: point)), -point.distance))
            try rig.step()
            XCTAssertEqual(rig.focusID, offered ? "pingxi.gate.talk" : nil, "\(metres) m past the entrance")
        }
    }

    func testTheTalkIsOfferedInsideTheGateAndAgainAfterEveryConversation() throws {
        let content = try InteractionContent.load(.pingxi)
        let route = try CangyunWalkRoute.load(.pingxi)
        func place(_ point: CangyunWalkPoint) throws -> SIMD3<Float> {
            SIMD3(point.x, try XCTUnwrap(route.height(at: point)), -point.distance)
        }
        var rig = InteractionRig(content: content)
        rig.stand(at: try place(route.spawn))
        try rig.step()
        XCTAssertNil(rig.focusID, "the road outside the town")

        // Half a metre inside, where PlaySessionTests.testTheGateConversationIsOfferedAgainEveryTimeItEnds finds the
        // conversation today.
        let inside = route.move(from: CangyunWalkPoint(x: -0.18, distance: route.townEntrance), by: SIMD2(0, 0.5))
        rig.stand(at: try place(inside))
        try rig.step()
        XCTAssertEqual(rig.focusID, "pingxi.gate.talk")
        rig.stand(at: try place(inside), facingYaw: .pi, lookYaw: .pi)
        try rig.step()
        XCTAssertEqual(rig.focusID, "pingxi.gate.talk", "looking back down the road")

        for round in 1...3 {
            let talk = try XCTUnwrap(try rig.step(pressed: true), "round \(round)")
            rig.context = .dialogue
            try rig.step()
            XCTAssertNil(rig.focusID, "no prompt while they talk")

            var conversation = DialogueRig(talk.dialogue, autoAdvance: false)
            conversation.record = rig.record
            var effects: [DialogueEffect] = []
            var steps = 0
            while conversation.runner.ending == nil {
                steps += 1
                effects += try conversation.step(advance: steps % 30 == 0)
                if steps > 1_000 { return XCTFail("the conversation does not end") }
            }
            rig.record = conversation.record
            let shown = effects.compactMap { effect -> String? in
                if case .showLine(let line) = effect { return line.text }
                return nil
            }
            XCTAssertEqual(shown, today.map(\.words))
            let started = effects.compactMap { effect -> String? in
                if case .startVoice(let voice, _) = effect { return voice.id }
                return nil
            }
            XCTAssertEqual(started, today.map(\.recording))
            XCTAssertEqual(effects.last, .finish(.completed))

            rig.context = .world
            try rig.step()
            XCTAssertEqual(rig.focusID, "pingxi.gate.talk", "offered again after conversation \(round)")
        }
        XCTAssertTrue(rig.record.usedInteractions.isEmpty)
        XCTAssertEqual(rig.record.seenScenes.map(\.rawValue), ["pingxi.gate"])
        XCTAssertEqual(rig.record.seenLines.count, 3)
    }
}
