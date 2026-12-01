import Foundation
import GameKernel
import XCTest

final class DialogueRunnerTests: XCTestCase {
    private typealias Doc = ContentDocument

    /// One second of voice, then two seconds, then a silent line.
    private func threeLines() throws -> DialogueScript {
        try Doc.script([
            Doc.line("s.one", speaker: "陈怀安", text: "一", voice: Doc.voice("voice_one", seconds: 1)),
            Doc.line("s.two", speaker: "李清然", text: "二", voice: Doc.voice("voice_two", seconds: 2)),
            Doc.line("s.three", speaker: "陈怀安", text: "三"),
        ])
    }

    private func parts(_ script: DialogueScript) throws -> (lines: [DialogueScript.Line], voices: [DialogueScript.Voice]) {
        (script.lines, script.lines.compactMap(\.voice))
    }

    func testTheFirstStepShowsTheFirstLineAndStartsItsVoice() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script)
        XCTAssertNil(rig.runner.currentLine)
        XCTAssertEqual(try rig.step(advance: true), [.showLine(lines[0]), .startVoice(voices[0], line: lines[0].id)])
        XCTAssertEqual(rig.runner.currentLine, lines[0])
        XCTAssertEqual(rig.record.seenLines, [lines[0].id])
        XCTAssertEqual(rig.backlog.lines, [lines[0]])
        XCTAssertNil(rig.runner.ending)
    }

    func testEveryLineIgnoresAdvanceForItsFirstQuarterSecond() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script)
        _ = try rig.step()
        for step in 1...29 {
            XCTAssertEqual(try rig.step(advance: true), [], "step \(step) is \(Double(step) / 120) s into the line")
        }
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)], "the 30th step is 0.25 s")
        _ = try rig.steps(8)
        XCTAssertEqual(rig.runner.currentLine, lines[1])
        // The second line has a guard of its own.
        for _ in 1...29 { XCTAssertEqual(try rig.step(advance: true), []) }
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voices[1], line: lines[1].id, seconds: 0.10)])
    }

    func testAdvancingOverAVoiceFadesItAndShowsTheNextLine006SecondsLater() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script)
        _ = try rig.step()
        _ = try rig.steps(29)
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)])
        for step in 1...7 {
            XCTAssertEqual(try rig.step(advance: true), [], "\(Double(step) / 120) s after the advance; presses are ignored")
            XCTAssertEqual(rig.runner.currentLine, lines[0], "the old line stays up until the new one replaces it")
        }
        XCTAssertEqual(try rig.step(), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)], "the 8th step is past 0.06 s")
        XCTAssertEqual(rig.backlog.lines, [lines[0], lines[1]])
    }

    func testASilentLineAlsoIgnoresAdvanceForAQuarterSecond() throws {
        let script = try Doc.script([Doc.line("quiet.a"), Doc.line("quiet.b")])
        var rig = DialogueRig(script)
        XCTAssertEqual(try rig.step(), [.showLine(script.lines[0])])
        for step in 1...29 {
            XCTAssertEqual(try rig.step(advance: true), [], "step \(step)")
        }
        XCTAssertEqual(try rig.step(advance: true), [.showLine(script.lines[1])], "nothing to fade, so at once")
    }

    func testLinesThatShareARecordingAreToldApartByTheLine() throws {
        let shared = Doc.voice("voice_sigh", seconds: 2)
        let script = try Doc.script([Doc.line("sigh.a", voice: shared), Doc.line("sigh.b", voice: shared)])
        let voice = try XCTUnwrap(script.lines[0].voice)
        var rig = DialogueRig(script)
        XCTAssertEqual(try rig.step(), [.showLine(script.lines[0]), .startVoice(voice, line: script.lines[0].id)])
        _ = try rig.steps(29)
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voice, line: script.lines[0].id, seconds: 0.10)])
        // The second playback starts while the first is still fading out.
        XCTAssertEqual(try rig.steps(8), [.showLine(script.lines[1]), .startVoice(voice, line: script.lines[1].id)])
    }

    func testAdvancingAfterTheVoiceHasEndedShowsTheNextLineAtOnce() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var playing = DialogueRig(script)
        _ = try playing.step()
        _ = try playing.steps(118)
        XCTAssertEqual(try playing.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)], "0.9917 s of a 1 s voice")

        var ended = DialogueRig(script)
        _ = try ended.step()
        _ = try ended.steps(119)
        XCTAssertEqual(try ended.step(advance: true), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)], "the voice ends at 1 s")

        // A line without a voice never fades anything.
        _ = try ended.steps(29)
        _ = try ended.step(advance: true)
        _ = try ended.steps(8)
        XCTAssertEqual(ended.runner.currentLine, lines[2])
        _ = try ended.steps(29)
        XCTAssertEqual(try ended.step(advance: true), [.finish(.completed)])
    }

    func testAutoAdvanceFollows08SecondsAfterAVoiceEnds() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script, autoAdvance: true)
        _ = try rig.step()
        XCTAssertEqual(try rig.steps(215), [], "1.7917 s")
        XCTAssertEqual(try rig.step(), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)], "1 s of voice and 0.8 s after it")
        XCTAssertEqual(try rig.steps(335), [])
        XCTAssertEqual(try rig.step(), [.showLine(lines[2])])
        XCTAssertEqual(try rig.steps(2_400), [], "a silent line waits for the player")
        XCTAssertEqual(try rig.step(advance: true), [.finish(.completed)])

        var manual = DialogueRig(script, autoAdvance: false)
        _ = try manual.step()
        XCTAssertEqual(try manual.steps(1_200), [])
        XCTAssertEqual(manual.runner.currentLine, lines[0])

        // A voiced last line ends the scene the same way.
        let closing = try Doc.script([Doc.line("closing.only", voice: Doc.voice("voice_close", seconds: 0.5))], id: "closing")
        var ending = DialogueRig(closing, autoAdvance: true)
        _ = try ending.step()
        XCTAssertEqual(try ending.steps(155), [])
        XCTAssertEqual(try ending.step(), [.finish(.completed)], "0.5 s of voice and 0.8 s after it")
        XCTAssertEqual(ending.record.seenScenes, [closing.id])
    }

    func testTheTimesHoldAtAFinerStep() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script, dt: 0.001)
        _ = try rig.step()
        XCTAssertEqual(try (1...249).flatMap { _ in try rig.step(advance: true) }, [], "0.249 s")
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)], "0.250 s")
        XCTAssertEqual(try rig.steps(59), [])
        XCTAssertEqual(try rig.step(), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)], "0.060 s after the advance")

        var automatic = DialogueRig(script, autoAdvance: true, dt: 0.001)
        _ = try automatic.step()
        XCTAssertEqual(try automatic.steps(1_799), [])
        XCTAssertEqual(try automatic.step(), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)], "1.800 s")

        var skipping = DialogueRig(script, dt: 0.001)
        _ = try skipping.step(skip: true)
        XCTAssertEqual(try skipping.steps(798, skip: true), [])
        XCTAssertEqual(try skipping.step(skip: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10), .finish(.skipped)],
                       "0.800 s")
    }

    func testTheLastLineFinishesTheSceneAndRecordsIt() throws {
        let script = try Doc.script([Doc.line("only", voice: Doc.voice("voice_only", seconds: 3))], id: "short")
        let voice = try XCTUnwrap(script.lines[0].voice)
        var rig = DialogueRig(script)
        _ = try rig.step()
        XCTAssertTrue(rig.record.seenScenes.isEmpty, "a scene counts as seen when it ends")
        _ = try rig.steps(29)
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voice, line: script.lines[0].id, seconds: 0.10)])
        XCTAssertEqual(try rig.steps(7), [])
        XCTAssertNil(rig.runner.ending)
        XCTAssertTrue(rig.record.seenScenes.isEmpty)
        XCTAssertEqual(try rig.step(), [.finish(.completed)])
        XCTAssertEqual(rig.runner.ending, .completed)
        XCTAssertEqual(rig.record.seenScenes, [script.id])
        XCTAssertEqual(rig.record.seenLines, [script.lines[0].id])
        XCTAssertThrowsError(try rig.step()) { error in
            XCTAssertEqual(error as? DialogueStepError, .finished)
        }
    }

    func testHoldingSkipFor08SecondsSkipsTheWholeScene() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script)
        _ = try rig.step()
        XCTAssertEqual(try rig.steps(95, skip: true), [])
        XCTAssertEqual(rig.runner.skipProgress, 95.0 / 96, accuracy: 1e-9)
        XCTAssertEqual(try rig.step(skip: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10), .finish(.skipped)])
        XCTAssertEqual(rig.runner.ending, .skipped)
        XCTAssertEqual(rig.record.seenScenes, [script.id])
        XCTAssertEqual(rig.record.seenLines, [lines[0].id], "the skipped lines were never on screen")
        XCTAssertThrowsError(try rig.step(skip: true)) { error in
            XCTAssertEqual(error as? DialogueStepError, .finished)
        }

        // Skip held from the very first step counts that step too.
        var impatient = DialogueRig(script)
        XCTAssertEqual(try impatient.step(skip: true), [.showLine(lines[0]), .startVoice(voices[0], line: lines[0].id)])
        XCTAssertEqual(try impatient.steps(94, skip: true), [])
        XCTAssertEqual(try impatient.step(skip: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10), .finish(.skipped)],
                       "the 96th step with skip held")

        // A voice that has already ended is not faded.
        var late = DialogueRig(script)
        _ = try late.step()
        _ = try late.steps(120)
        XCTAssertEqual(try late.steps(95, skip: true), [])
        XCTAssertEqual(try late.step(skip: true), [.finish(.skipped)])

        // A new line does not start the count over.
        var steady = DialogueRig(script)
        _ = try steady.step()
        _ = try steady.steps(29)
        XCTAssertEqual(try steady.step(advance: true, skip: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)])
        XCTAssertEqual(try steady.steps(7, skip: true), [])
        XCTAssertEqual(try steady.step(skip: true), [.showLine(lines[1]), .startVoice(voices[1], line: lines[1].id)])
        XCTAssertEqual(try steady.steps(86, skip: true), [])
        XCTAssertEqual(try steady.step(skip: true), [.fadeVoice(voices[1], line: lines[1].id, seconds: 0.10), .finish(.skipped)],
                       "96 steps with skip held, across two lines")

        // Letting go starts the count over.
        var hesitant = DialogueRig(try Doc.script([Doc.line("a"), Doc.line("b")]))
        _ = try hesitant.step()
        _ = try hesitant.steps(90, skip: true)
        _ = try hesitant.step()
        XCTAssertEqual(hesitant.runner.skipProgress, 0)
        XCTAssertEqual(try hesitant.steps(95, skip: true), [])
        XCTAssertEqual(try hesitant.step(skip: true), [.finish(.skipped)], "nothing is playing, so nothing fades")

        // A skip that lands while a faded voice gives way does not fade it twice.
        var switching = DialogueRig(script)
        _ = try switching.step()
        _ = try switching.steps(89, skip: true)
        XCTAssertEqual(try switching.step(advance: true, skip: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)])
        XCTAssertEqual(try switching.steps(5, skip: true), [])
        XCTAssertEqual(try switching.step(skip: true), [.finish(.skipped)])
    }

    func testTheBacklogKeepsTheLatest200LinesAcrossScenes() throws {
        let long = try Doc.script((1...205).map { Doc.line("long.\($0)", text: "第\($0)句") }, id: "long")
        var rig = DialogueRig(long)
        _ = try rig.step()
        for _ in 1..<205 {
            _ = try rig.steps(29)
            XCTAssertEqual(try rig.step(advance: true).count, 1)
        }
        XCTAssertEqual(rig.runner.currentLine, long.lines[204])
        XCTAssertEqual(rig.backlog.lines.count, DialogueBacklog.capacity)
        XCTAssertEqual(rig.backlog.lines, Array(long.lines[5...]))
        XCTAssertEqual(rig.record.seenLines.count, 205, "the record keeps every line, the backlog only the latest")

        let next = try Doc.script([Doc.line("next.1")], id: "next")
        var following = DialogueRig(next)
        following.backlog = rig.backlog
        _ = try following.step()
        XCTAssertEqual(following.backlog.lines.count, 200)
        XCTAssertEqual(following.backlog.lines.first, long.lines[6])
        XCTAssertEqual(following.backlog.lines.last, next.lines[0])
    }

    func testInvalidStepsAreRejectedWithoutMovingTheConversation() throws {
        let script = try threeLines()
        let (lines, voices) = try parts(script)
        var rig = DialogueRig(script)
        let advance = TickInput(pressed: [.dialogueAdvance])
        for dt in [Double.nan, .infinity, 0, -StoryTest.step, 0.2, 0.1.nextUp] {
            XCTAssertThrowsError(try rig.runner.step(dt: dt, input: advance, record: &rig.record, backlog: &rig.backlog)) { error in
                guard case .invalidStep(let rejected) = error as? DialogueStepError else { return XCTFail("\(error)") }
                XCTAssertTrue(rejected == dt || (rejected.isNaN && dt.isNaN))
            }
        }
        XCTAssertNil(rig.runner.currentLine, "a rejected first step shows nothing")
        XCTAssertTrue(rig.backlog.lines.isEmpty)

        _ = try rig.step()
        _ = try rig.steps(28, skip: true)
        for dt in [Double.nan, 1] {
            XCTAssertThrowsError(try rig.runner.step(dt: dt, input: TickInput(down: [.dialogueSkip], pressed: [.dialogueAdvance]),
                                                     record: &rig.record, backlog: &rig.backlog))
        }
        XCTAssertEqual(rig.runner.skipProgress, 28.0 / 96, accuracy: 1e-9)
        XCTAssertEqual(try rig.step(advance: true), [], "still inside the guard: 29 steps")
        XCTAssertEqual(try rig.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)])

        // A tenth of a second is the longest step taken.
        var slow = DialogueRig(script, dt: 0.1)
        XCTAssertEqual(try slow.step(), [.showLine(lines[0]), .startVoice(voices[0], line: lines[0].id)])
        XCTAssertEqual(try slow.step(advance: true), [], "0.1 s into the line")
        XCTAssertEqual(try slow.step(advance: true), [], "0.2 s")
        XCTAssertEqual(try slow.step(advance: true), [.fadeVoice(voices[0], line: lines[0].id, seconds: 0.10)], "0.3 s")
    }
}
