import Foundation
@testable import GameKernel
import XCTest

/// Steps and directions as the interaction and dialogue tests use them.
enum StoryTest {
    /// One fixed step of the game, as the interaction and dialogue rules are specified for it.
    static let step = 1.0 / 120

    static func radians(_ degrees: Float) -> Float { degrees * .pi / 180 }

    /// The ground direction turned `yaw` radians from -z toward +x, as the game turns a character's yaw into its
    /// forward vector.
    static func heading(_ yaw: Float) -> SIMD3<Float> { SIMD3(sin(yaw), 0, -cos(yaw)) }

    /// A line of sight turned `yaw` from -z toward +x and raised `pitch` above the ground.
    static func sight(yaw: Float, pitch: Float = 0) -> SIMD3<Float> {
        SIMD3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch))
    }

    static func thirdPerson(at character: SIMD3<Float> = .zero, facingYaw: Float = 0, lookYaw: Float = 0) -> InteractionViewpoint {
        .thirdPerson(character: character, facing: heading(facingYaw), look: heading(lookYaw))
    }

    static func firstPerson(at eye: SIMD3<Float> = .zero, yaw: Float = 0, pitch: Float = 0) -> InteractionViewpoint {
        .firstPerson(eye: eye, look: sight(yaw: yaw, pitch: pitch))
    }
}

/// Content documents as dictionaries, so a test can break exactly one field of an otherwise valid file.
enum ContentDocument {
    static func voice(_ id: String = "voice_test", seconds: Double = 1) -> [String: Any] {
        ["id": id, "seconds": seconds]
    }

    static func line(_ id: String, speaker: String = "陈怀安", text: String = "……", voice: [String: Any]? = nil) -> [String: Any] {
        var line: [String: Any] = ["id": id, "speaker": speaker, "text": text]
        if let voice { line["voice"] = voice }
        return line
    }

    static func script(_ id: String, lines: [[String: Any]]) -> [String: Any] {
        ["id": id, "lines": lines]
    }

    static func dialogue(_ scripts: [[String: Any]]) -> [String: Any] {
        ["format": "dfc.dialogue", "version": 1, "scripts": scripts]
    }

    /// An interactable that can be focused from the origin while looking along -z.
    static func interactable(
        _ id: String, at position: SIMD3<Float> = SIMD3(0, 0, -2), radius: Double = 4, viewHalfAngleDegrees: Double = 90,
        priority: Double = 0, verb: String = "交谈", holdSeconds: Double? = nil, onceOnly: Bool = false,
        context: String = "world", dialogue: String = "scene"
    ) -> [String: Any] {
        var item: [String: Any] = [
            "id": id,
            "position": ["x": Double(position.x), "y": Double(position.y), "z": Double(position.z)],
            "radius": radius, "viewHalfAngleDegrees": viewHalfAngleDegrees, "priority": priority, "verb": verb,
            "onceOnly": onceOnly, "context": context, "dialogue": dialogue,
        ]
        if let holdSeconds { item["holdSeconds"] = holdSeconds }
        return item
    }

    static func interactables(_ items: [[String: Any]]) -> [String: Any] {
        ["format": "dfc.interactables", "version": 1, "interactables": items]
    }

    static func data(_ document: [String: Any]) throws -> Data {
        try JSONSerialization.data(withJSONObject: document, options: [.sortedKeys])
    }

    /// A one-line scene named "scene", which every interactable built here starts unless told otherwise.
    static var scene: [String: Any] { dialogue([script("scene", lines: [line("scene.line")])]) }

    /// Content whose names need no namespace unless one is given.
    static func content(
        _ items: [[String: Any]], dialogue: [String: Any] = scene, namespace: String? = nil
    ) throws -> InteractionContent {
        try InteractionContent(
            namespace: namespace, interactablesFile: "interactables_test.json", interactables: data(interactables(items)),
            dialogueFile: "dialogue_test.json", dialogue: data(dialogue))
    }

    static func script(_ lines: [[String: Any]], id: String = "scene") throws -> DialogueScript {
        let content = try content([interactable("talk", dialogue: id)], dialogue: dialogue([script(id, lines: lines)]))
        return try XCTUnwrap(content.interactables.first).dialogue
    }
}

/// An interactable chooser driven one fixed step at a time through the same buffer the game uses.
struct InteractionRig {
    var resolver: InteractionResolver
    var presses: InputBuffer
    let dt: Double
    var record = InteractionRecord()
    var context = InputContext.world
    var viewpoint = StoryTest.thirdPerson()

    init(_ items: [[String: Any]], record: InteractionRecord = InteractionRecord(), ticksPerSecond: Int = 120) throws {
        resolver = InteractionResolver(content: try ContentDocument.content(items))
        presses = InputBuffer(ticksPerSecond: ticksPerSecond)
        dt = 1 / Double(ticksPerSecond)
        self.record = record
    }

    init(content: InteractionContent) {
        resolver = InteractionResolver(content: content)
        presses = InputBuffer(ticksPerSecond: 120)
        dt = StoryTest.step
    }

    var focusID: String? { resolver.focus?.id.rawValue }

    /// One step with interact pressed this step and/or held at its end.
    @discardableResult
    mutating func step(pressed: Bool = false, held: Bool = false) throws -> Interactable? {
        var frame = InputFrame(context: context)
        if pressed { frame.pressed = [.interact] }
        if held { frame.down = [.interact] }
        presses.ingest(frame)
        let input = presses.nextTick()
        return try resolver.step(dt: dt, context: context, viewpoint: viewpoint, input: input,
                                 presses: &presses, record: &record)
    }

    /// Steps `count` times and returns how many of them confirmed something.
    mutating func steps(_ count: Int, held: Bool = false) throws -> Int {
        var confirmed = 0
        for _ in 0..<count {
            if try step(held: held) != nil { confirmed += 1 }
        }
        return confirmed
    }

    mutating func stand(at character: SIMD3<Float>, facingYaw: Float = 0, lookYaw: Float = 0) {
        viewpoint = StoryTest.thirdPerson(at: character, facingYaw: facingYaw, lookYaw: lookYaw)
    }
}

/// A conversation driven one fixed step at a time.
struct DialogueRig {
    var runner: DialogueRunner
    let dt: Double
    var record = InteractionRecord()
    var backlog = DialogueBacklog()

    init(_ script: DialogueScript, autoAdvance: Bool = false, dt: Double = StoryTest.step) {
        runner = DialogueRunner(script: script, autoAdvance: autoAdvance)
        self.dt = dt
    }

    mutating func step(advance: Bool = false, skip: Bool = false) throws -> [DialogueEffect] {
        let input = TickInput(down: skip ? [.dialogueSkip] : [], pressed: advance ? [.dialogueAdvance] : [])
        return try runner.step(dt: dt, input: input, record: &record, backlog: &backlog)
    }

    /// Steps `count` times and returns everything they asked for, in order.
    mutating func steps(_ count: Int, skip: Bool = false) throws -> [DialogueEffect] {
        var effects: [DialogueEffect] = []
        for _ in 0..<count { effects += try step(skip: skip) }
        return effects
    }
}
