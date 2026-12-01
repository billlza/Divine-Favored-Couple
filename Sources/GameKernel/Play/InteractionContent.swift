import Foundation

/// A content file that cannot be used, and where in it the problem is.
public struct InteractionContentError: Error, Equatable, Sendable {
    /// What is wrong. Values and readers throw it on their own; callers always receive it with the file.
    public enum Problem: Error, Equatable, Sendable {
        /// The file is not among the game's resources.
        case missing
        /// The file exists but could not be read; the system's explanation.
        case unreadable(String)
        /// The data is not a JSON object. Foundation also reports a number it cannot represent this way
        /// (JSON has no infinity or NaN), without saying which key held it.
        case notJSON
        case unsupportedFormat(String)
        case unsupportedVersion(Int)
        /// A key the format does not define, as a dotted path.
        case unknownKey(String)
        /// A value that is missing, null, of the wrong type or not allowed, as a dotted path.
        case invalidValue(String)
        /// A number outside its range, as a dotted path.
        case outOfRange(String)
        /// An id already used earlier in the same file, as the dotted path of the second one.
        case duplicateID(String)
        /// An interactable's dialogue is not in the dialogue file, as the dotted path of the reference.
        case unknownDialogue(String)
        /// An id that does not start with the name of the place the file belongs to and a dot, as a dotted path.
        case outsideNamespace(String)
    }

    public let file: String
    public let problem: Problem

    public init(file: String, problem: Problem) {
        self.file = file
        self.problem = problem
    }
}

/// The interactables of one place and the conversations they start, validated together.
public struct InteractionContent: Equatable, Sendable {
    public let interactables: [Interactable]

    /// The content shipped for a walking route: `interactables_<route>.json` and `dialogue_<route>.json`.
    /// Positions are in that route's world frame, and every name starts with `<route>.`.
    public static func load(_ route: CangyunWalkRoute.ID) throws(InteractionContentError) -> InteractionContent {
        try load(route, from: KernelResources.bundle)
    }

    /// `load(_:)`, with the two files looked up in `bundle`.
    static func load(_ route: CangyunWalkRoute.ID, from bundle: Bundle) throws(InteractionContentError) -> InteractionContent {
        let interactables = "interactables_\(route.rawValue)", dialogue = "dialogue_\(route.rawValue)"
        return try InteractionContent(
            namespace: route.rawValue,
            interactablesFile: interactables + ".json", interactables: try read(interactables, in: bundle),
            dialogueFile: dialogue + ".json", dialogue: try read(dialogue, in: bundle))
    }

    /// Reads both files; nothing is taken from content that is wrong in any part. The dialogue is read first,
    /// because interactables refer to it. The file names only say which file a problem is in.
    ///
    /// One save records the names of every place, so with a `namespace` each interactable, script and line
    /// name has to start with it and a dot; `load(_:)` always gives one.
    init(
        namespace: String?, interactablesFile: String, interactables: Data, dialogueFile: String, dialogue: Data
    ) throws(InteractionContentError) {
        let scripts: [ContentID: DialogueScript]
        do {
            scripts = try DialogueFile.read(dialogue, namespace: namespace)
        } catch {
            throw InteractionContentError(file: dialogueFile, problem: error)
        }
        do {
            self.interactables = try InteractablesFile.read(interactables, scripts: scripts, namespace: namespace)
        } catch {
            throw InteractionContentError(file: interactablesFile, problem: error)
        }
    }

    private static func read(_ name: String, in bundle: Bundle) throws(InteractionContentError) -> Data {
        let file = name + ".json"
        guard let url = bundle.url(forResource: name, withExtension: "json") else {
            throw InteractionContentError(file: file, problem: .missing)
        }
        do {
            return try Data(contentsOf: url)
        } catch {
            throw InteractionContentError(file: file, problem: .unreadable(error.localizedDescription))
        }
    }
}

private typealias Problem = InteractionContentError.Problem

// MARK: - Dialogue file

/// `{"format": "dfc.dialogue", "version": 1, "scripts": [{"id", "lines": [{"id", "speaker", "text", "voice"?}]}]}`
/// with `"voice": {"id", "seconds"}`.
private enum DialogueFile {
    static func read(_ data: Data, namespace: String?) throws(Problem) -> [ContentID: DialogueScript] {
        let document = try parse(Document.self, from: data, format: "dfc.dialogue", version: 1)
        guard !document.scripts.isEmpty else { throw .invalidValue("scripts") }
        var scripts: [ContentID: DialogueScript] = [:]
        // Lines are recorded as seen by id alone, so an id belongs to one line in the whole file.
        var lineIDs = Set<ContentID>()
        for (scriptIndex, entry) in document.scripts.enumerated() {
            let path = "scripts.\(scriptIndex)"
            guard scripts[entry.id] == nil else { throw .duplicateID("\(path).id") }
            try requireNamespace(namespace, of: entry.id, "\(path).id")
            var lines: [DialogueScript.Line] = []
            for (lineIndex, line) in entry.lines.enumerated() {
                let linePath = "\(path).lines.\(lineIndex)"
                guard lineIDs.insert(line.id).inserted else { throw .duplicateID("\(linePath).id") }
                try requireNamespace(namespace, of: line.id, "\(linePath).id")
                let voice: DialogueScript.Voice?
                if let recording = line.voice {
                    voice = try made(at: "\(linePath).voice") { () throws(Problem) in
                        try DialogueScript.Voice(id: recording.id, seconds: recording.seconds)
                    }
                } else {
                    voice = nil
                }
                lines.append(try made(at: linePath) { () throws(Problem) in
                    try DialogueScript.Line(id: line.id, speaker: line.speaker, text: line.text, voice: voice)
                })
            }
            scripts[entry.id] = try made(at: path) { () throws(Problem) in
                try DialogueScript(id: entry.id, lines: lines)
            }
        }
        return scripts
    }

    struct Document: Decodable {
        let scripts: [Script]

        enum CodingKeys: String, CodingKey, CaseIterable { case format, version, scripts }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            scripts = try values.decode([Script].self, forKey: .scripts)
        }
    }

    struct Script: Decodable {
        let id: ContentID
        let lines: [Line]

        enum CodingKeys: String, CodingKey, CaseIterable { case id, lines }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            id = try values.decode(ContentID.self, forKey: .id)
            lines = try values.decode([Line].self, forKey: .lines)
        }
    }

    struct Line: Decodable {
        let id: ContentID
        let speaker: String
        let text: String
        let voice: Voice?

        enum CodingKeys: String, CodingKey, CaseIterable { case id, speaker, text, voice }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            id = try values.decode(ContentID.self, forKey: .id)
            speaker = try values.decode(String.self, forKey: .speaker)
            text = try values.decode(String.self, forKey: .text)
            voice = try values.present(Voice.self, .voice)
        }
    }

    struct Voice: Decodable {
        let id: String
        let seconds: Double

        enum CodingKeys: String, CodingKey, CaseIterable { case id, seconds }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            id = try values.decode(String.self, forKey: .id)
            seconds = try values.decode(Double.self, forKey: .seconds)
        }
    }
}

// MARK: - Interactables file

/// `{"format": "dfc.interactables", "version": 1, "interactables": [...]}`; see `Entry` for one interactable.
private enum InteractablesFile {
    static func read(
        _ data: Data, scripts: [ContentID: DialogueScript], namespace: String?
    ) throws(Problem) -> [Interactable] {
        let document = try parse(Document.self, from: data, format: "dfc.interactables", version: 1)
        guard !document.interactables.isEmpty else { throw .invalidValue("interactables") }
        var ids = Set<ContentID>()
        var interactables: [Interactable] = []
        for (index, entry) in document.interactables.enumerated() {
            let path = "interactables.\(index)"
            guard ids.insert(entry.id).inserted else { throw .duplicateID("\(path).id") }
            try requireNamespace(namespace, of: entry.id, "\(path).id")
            guard let context = InputContext(rawValue: entry.context) else { throw .invalidValue("\(path).context") }
            guard let dialogue = scripts[entry.dialogue] else { throw .unknownDialogue("\(path).dialogue") }
            interactables.append(try made(at: path) { () throws(Problem) in
                // A number beyond a Float becomes infinite and one too small for it becomes 0; both then fail
                // their range, under their own names.
                try Interactable(
                    id: entry.id,
                    position: SIMD3(Float(entry.position.x), Float(entry.position.y), Float(entry.position.z)),
                    radius: Float(entry.radius), viewHalfAngleDegrees: Float(entry.viewHalfAngleDegrees),
                    priority: Float(entry.priority), verb: entry.verb, holdSeconds: entry.holdSeconds,
                    onceOnly: entry.onceOnly, context: context, dialogue: dialogue)
            })
        }
        return interactables
    }

    struct Document: Decodable {
        let interactables: [Entry]

        enum CodingKeys: String, CodingKey, CaseIterable { case format, version, interactables }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            interactables = try values.decode([Entry].self, forKey: .interactables)
        }
    }

    /// One interactable. `holdSeconds` is the only optional key: without it, one press confirms.
    struct Entry: Decodable {
        let id: ContentID
        let position: Position
        let radius: Double
        let viewHalfAngleDegrees: Double
        let priority: Double
        let verb: String
        let holdSeconds: Double?
        let onceOnly: Bool
        let context: String
        let dialogue: ContentID

        enum CodingKeys: String, CodingKey, CaseIterable {
            case id, position, radius, viewHalfAngleDegrees, priority, verb, holdSeconds, onceOnly, context, dialogue
        }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            id = try values.decode(ContentID.self, forKey: .id)
            position = try values.decode(Position.self, forKey: .position)
            radius = try values.decode(Double.self, forKey: .radius)
            viewHalfAngleDegrees = try values.decode(Double.self, forKey: .viewHalfAngleDegrees)
            priority = try values.decode(Double.self, forKey: .priority)
            verb = try values.decode(String.self, forKey: .verb)
            holdSeconds = try values.present(Double.self, .holdSeconds)
            onceOnly = try values.decode(Bool.self, forKey: .onceOnly)
            context = try values.decode(String.self, forKey: .context)
            dialogue = try values.decode(ContentID.self, forKey: .dialogue)
        }
    }

    struct Position: Decodable {
        let x: Double
        let y: Double
        let z: Double

        enum CodingKeys: String, CodingKey, CaseIterable { case x, y, z }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            x = try values.decode(Double.self, forKey: .x)
            y = try values.decode(Double.self, forKey: .y)
            z = try values.decode(Double.self, forKey: .z)
        }
    }
}

// MARK: - Shared rules

private func parse<Document: Decodable>(
    _ type: Document.Type, from data: Data, format: String, version: Int
) throws(Problem) -> Document {
    do {
        return try StrictJSON.decode(type, from: data, format: format, version: version)
    } catch {
        switch error {
        case .notJSON: throw .notJSON
        case .unsupportedFormat(let found): throw .unsupportedFormat(found)
        case .unsupportedVersion(let found): throw .unsupportedVersion(found)
        case .unknownKey(let path): throw .unknownKey(path)
        case .invalidValue(let path): throw .invalidValue(path)
        }
    }
}

private func requireNamespace(_ namespace: String?, of id: ContentID, _ path: String) throws(Problem) {
    if let namespace, !id.isWithin(namespace) { throw .outsideNamespace(path) }
}

/// Makes a value, and puts `path`, where the value sits in the file, in front of the field a problem names.
private func made<Value>(at path: String, _ make: () throws(Problem) -> Value) throws(Problem) -> Value {
    do {
        return try make()
    } catch {
        switch error {
        case .unknownKey(let field): throw .unknownKey("\(path).\(field)")
        case .invalidValue(let field): throw .invalidValue("\(path).\(field)")
        case .outOfRange(let field): throw .outOfRange("\(path).\(field)")
        case .duplicateID(let field): throw .duplicateID("\(path).\(field)")
        case .unknownDialogue(let field): throw .unknownDialogue("\(path).\(field)")
        case .outsideNamespace(let field): throw .outsideNamespace("\(path).\(field)")
        // These concern a whole file and have no field to place.
        case .missing, .unreadable, .notJSON, .unsupportedFormat, .unsupportedVersion: throw error
        }
    }
}
