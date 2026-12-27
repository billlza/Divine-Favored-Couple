import Foundation

/// The person in the story may be elsewhere. A landmark records the player's
/// observation and never awards a narrative choice on that character's behalf.
public struct JourneyGuide: Sendable {
    public struct Note: Identifiable, Equatable, Sendable {
        public let route: CangyunWalkRoute.ID
        public let item: Interactable
        public var id: ContentID { item.dialogue.id }
        public var isGoProblem: Bool { id.rawValue == "peach_isle.game" }
        public var isBroadcast: Bool { id.rawValue == "blood_kiln.camera" }
        public var isRiddle: Bool { id.rawValue == "youdu.riddles" }

        fileprivate init(route: CangyunWalkRoute.ID, item: Interactable) {
            self.route = route
            self.item = item
        }

        public func isRead(in record: InteractionRecord) -> Bool { record.seenScenes.contains(id) }

        /// Called after the whole written excerpt is on screen. These scenes
        /// are re-readable. They never enter the once-only consumption set.
        public func remember(in record: inout InteractionRecord) {
            for line in item.dialogue.lines { record.recordSeen(line: line.id) }
            record.recordSeen(scene: id)
        }
    }

    public enum Prompt: Equatable, Sendable {
        case note(Note)
        case onward(CangyunJourney.Stop)

        public var verb: String {
            switch self {
            case .note(let note): note.item.verb
            case .onward(let stop): "续行 · " + stop.name
            }
        }
    }

    public enum GuideError: LocalizedError {
        case missingChapter(CangyunWalkRoute.ID)
        case invalidLandmark(ContentID)
        case invalidContent(InteractionContentError)

        public var errorDescription: String? {
            switch self {
            case .missingChapter(let id): "未收录的行旅地点（\(id.rawValue)）"
            case .invalidLandmark(let id): "行旅线索与场景不符（\(id)）"
            case .invalidContent(let error): "无法读取行旅线索（\(error.file) · \(error.problem)）"
            }
        }
    }

    public let stop: CangyunJourney.Stop
    public let successor: CangyunJourney.Stop?
    private let end: Float
    private var resolver: InteractionResolver?
    public private(set) var prompt: Prompt?

    public init(route: CangyunWalkRoute) throws(GuideError) {
        let stops = CangyunJourney.stops
        guard let index = stops.firstIndex(where: { $0.walkingRoute == route.id }) else {
            throw .missingChapter(route.id)
        }
        stop = stops[index]
        successor = stops.indices.contains(index + 1) ? stops[index + 1] : nil
        end = route.extent.upperBound
        // Pingxi has a fully voiced conversation with its own performance.
        guard route.id != .pingxi else { return }
        let content: InteractionContent
        do { content = try InteractionContent.load(route.id) }
        catch { throw .invalidContent(error) }
        var scripts = Set<ContentID>()
        for item in content.interactables {
            guard item.confirmation == .press, !item.onceOnly, item.context == .world,
                  item.dialogue.lines.allSatisfy({ $0.voice == nil }),
                  scripts.insert(item.dialogue.id).inserted, route.extent.contains(-item.position.z)
            else { throw .invalidLandmark(item.id) }
        }
        resolver = InteractionResolver(content: content)
    }

    public var notes: [Note] {
        resolver?.interactables.map { Note(route: stop.walkingRoute, item: $0) } ?? []
    }

    /// Only the last few steps offer the next chapter. Backing away or
    /// choosing to stay preserves the camera, location and performance.
    public mutating func observe(_ frame: PlayFrame,
                                 allows: (Note) -> Bool = { _ in true }) throws(InteractionStepError) {
        try resolver?.highlight(frame)
        if let successor, end + frame.traveller.position.z <= 1.35 {
            prompt = .onward(successor)
        } else {
            prompt = resolver?.focus.flatMap { item in
                let note = Note(route: stop.walkingRoute, item: item)
                return allows(note) ? .note(note) : nil
            }
        }
    }
}
