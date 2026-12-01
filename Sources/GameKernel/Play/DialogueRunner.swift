import Foundation

/// What the runner asks the game to do; the runner itself plays nothing and draws nothing.
public enum DialogueEffect: Equatable, Sendable {
    /// Put the line on screen in place of the previous one.
    case showLine(DialogueScript.Line)
    /// Start a playback of the recording for the line named `line`.
    case startVoice(DialogueScript.Voice, line: ContentID)
    /// Bring the playback started for the line named `line` down to silence over `seconds`, then stop it.
    /// Two lines may share a recording, so it is the line, not the recording, that says which playback is meant.
    /// Line names are unique within one conversation only: a conversation started again, even one step after
    /// this, starts new playbacks, so the audio layer keeps each runner's playbacks apart.
    case fadeVoice(DialogueScript.Voice, line: ContentID, seconds: Double)
    /// The conversation is over; the runner accepts no further steps.
    case finish(DialogueEnding)
}

public enum DialogueEnding: Equatable, Sendable {
    /// The last line was advanced past.
    case completed
    /// Skip was held until the whole scene was skipped.
    case skipped
}

public enum DialogueStepError: Error, Equatable, Sendable {
    /// The step's duration is not finite, not positive or longer than a tenth of a second.
    case invalidStep(Double)
    /// The conversation has already finished.
    case finished
}

/// The most recent lines shown in any conversation, oldest first.
public struct DialogueBacklog: Equatable, Sendable {
    public static let capacity = 200

    public private(set) var lines: [DialogueScript.Line] = []

    public init() {}

    mutating func append(_ line: DialogueScript.Line) {
        lines.append(line)
        if lines.count > Self.capacity { lines.removeFirst(lines.count - Self.capacity) }
    }
}

/// Plays one script on fixed steps and says what should happen, as effects.
///
/// The first step shows the first line and starts its voice. A line ignores advance for its first 0.25 s.
/// Advancing while its voice plays fades the voice over 0.10 s and shows the next line 0.06 s after the advance;
/// once the voice has ended, advancing shows the next line at once. With `autoAdvance`, a voiced line moves
/// on 0.8 s after its voice ends. Holding skip for 0.8 s, counted from the first step, ends the whole scene.
/// Every line shown goes into the backlog and the record; the scene goes into the record when it ends either way.
public struct DialogueRunner: Sendable {
    private static let advanceGuard = 0.25
    private static let voiceFade = 0.10
    private static let nextLineDelay = 0.06
    private static let autoAdvanceDelay = 0.8
    private static let skipHold = 0.8

    public let script: DialogueScript
    public let autoAdvance: Bool

    private var phase = Phase.waiting
    private var skipTime = 0.0

    private enum Phase: Sendable {
        case waiting
        /// A line that has been on screen for `elapsed` seconds.
        case showing(line: Int, elapsed: Double)
        /// The line stays up while its voice fades; the next line follows `nextLineDelay` after the advance.
        case givingWay(line: Int, elapsed: Double)
        case finished(DialogueEnding)
    }

    public init(script: DialogueScript, autoAdvance: Bool) {
        self.script = script
        self.autoAdvance = autoAdvance
    }

    /// The line on screen: nil before the first step and after the end.
    public var currentLine: DialogueScript.Line? {
        switch phase {
        case .waiting, .finished: nil
        case .showing(let line, _), .givingWay(let line, _): script.lines[line]
        }
    }

    /// How the conversation ended, once it has.
    public var ending: DialogueEnding? {
        guard case .finished(let ending) = phase else { return nil }
        return ending
    }

    /// How far a held skip has come, 0...1.
    public var skipProgress: Double { min(1, skipTime / Self.skipHold) }

    /// Moves the conversation on by one step of `dt` seconds. A rejected step changes nothing.
    public mutating func step(
        dt: Double, input: TickInput, record: inout InteractionRecord, backlog: inout DialogueBacklog
    ) throws(DialogueStepError) -> [DialogueEffect] {
        guard StepSeconds.accepts(dt) else { throw .invalidStep(dt) }
        var effects: [DialogueEffect] = []
        switch phase {
        case .finished:
            throw .finished
        case .waiting:
            // A step is at most 0.1 s, so a skip held from the start is counted here but cannot finish yet.
            countSkip(input, dt: dt)
            show(0, effects: &effects, record: &record, backlog: &backlog)
        case .givingWay(let line, let elapsed):
            countSkip(input, dt: dt)
            if skipIsHeldLongEnough {
                // The voice is already fading.
                finish(.skipped, effects: &effects, record: &record)
            } else if StepSeconds.reached(elapsed + dt, Self.nextLineDelay) {
                proceed(after: line, effects: &effects, record: &record, backlog: &backlog)
            } else {
                phase = .givingWay(line: line, elapsed: elapsed + dt)
            }
        case .showing(let index, let elapsed):
            let now = elapsed + dt
            let line = script.lines[index]
            let speaking = line.voice.flatMap { StepSeconds.reached(now, $0.duration) ? nil : $0 }
            countSkip(input, dt: dt)
            if skipIsHeldLongEnough {
                if let speaking { effects.append(.fadeVoice(speaking, line: line.id, seconds: Self.voiceFade)) }
                finish(.skipped, effects: &effects, record: &record)
            } else if input.pressed.contains(.dialogueAdvance), StepSeconds.reached(now, Self.advanceGuard) {
                if let speaking {
                    effects.append(.fadeVoice(speaking, line: line.id, seconds: Self.voiceFade))
                    phase = .givingWay(line: index, elapsed: 0)
                } else {
                    proceed(after: index, effects: &effects, record: &record, backlog: &backlog)
                }
            } else if autoAdvance, let voice = line.voice, StepSeconds.reached(now, voice.duration + Self.autoAdvanceDelay) {
                proceed(after: index, effects: &effects, record: &record, backlog: &backlog)
            } else {
                phase = .showing(line: index, elapsed: now)
            }
        }
        return effects
    }

    /// Counts a held skip, and lets go of the count when skip is released.
    private mutating func countSkip(_ input: TickInput, dt: Double) {
        skipTime = input.down.contains(.dialogueSkip) ? skipTime + dt : 0
    }

    private var skipIsHeldLongEnough: Bool { StepSeconds.reached(skipTime, Self.skipHold) }

    private mutating func proceed(
        after line: Int, effects: inout [DialogueEffect], record: inout InteractionRecord, backlog: inout DialogueBacklog
    ) {
        if script.lines.indices.contains(line + 1) {
            show(line + 1, effects: &effects, record: &record, backlog: &backlog)
        } else {
            finish(.completed, effects: &effects, record: &record)
        }
    }

    private mutating func show(
        _ index: Int, effects: inout [DialogueEffect], record: inout InteractionRecord, backlog: inout DialogueBacklog
    ) {
        let line = script.lines[index]
        phase = .showing(line: index, elapsed: 0)
        effects.append(.showLine(line))
        if let voice = line.voice { effects.append(.startVoice(voice, line: line.id)) }
        record.recordSeen(line: line.id)
        backlog.append(line)
    }

    private mutating func finish(_ ending: DialogueEnding, effects: inout [DialogueEffect], record: inout InteractionRecord) {
        phase = .finished(ending)
        effects.append(.finish(ending))
        record.recordSeen(scene: script.id)
    }
}
