import Foundation

/// What the player has done with the world's interactions, by content name: the once-only interactions
/// already used and the dialogue lines and scenes already seen.
///
/// `InteractionResolver` and `DialogueRunner` write it as things happen. Names that no longer exist in the
/// content stay recorded, so an old save keeps its meaning if a name comes back.
public struct InteractionRecord: Codable, Equatable, Sendable {
    /// Once-only interactions that have been used and are no longer offered.
    public private(set) var usedInteractions: Set<ContentID>
    /// Lines that have been on screen.
    public private(set) var seenLines: Set<ContentID>
    /// Scripts that have ended, whether played through or skipped.
    public private(set) var seenScenes: Set<ContentID>

    public init() {
        usedInteractions = []
        seenLines = []
        seenScenes = []
    }

    mutating func recordUse(of interactable: ContentID) {
        usedInteractions.insert(interactable)
    }

    mutating func recordSeen(line: ContentID) {
        seenLines.insert(line)
    }

    mutating func recordSeen(scene: ContentID) {
        seenScenes.insert(scene)
    }

    private enum CodingKeys: String, CodingKey, CaseIterable { case usedInteractions, seenLines, seenScenes }

    /// All three lists, and nothing else: a list under any other name, such as a misspelt one, would be
    /// dropped on the next save, so the record is damaged instead.
    public init(from decoder: any Decoder) throws {
        let container = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        usedInteractions = try Self.names(in: container, at: .usedInteractions)
        seenLines = try Self.names(in: container, at: .seenLines)
        seenScenes = try Self.names(in: container, at: .seenScenes)
    }

    /// Sorted lists, so the same record always produces the same bytes.
    public func encode(to encoder: any Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(usedInteractions.sorted(), forKey: .usedInteractions)
        try container.encode(seenLines.sorted(), forKey: .seenLines)
        try container.encode(seenScenes.sorted(), forKey: .seenScenes)
    }

    /// A name listed twice can only come from a damaged file, which must not load as if it were whole.
    private static func names(
        in container: KeyedDecodingContainer<CodingKeys>, at key: CodingKeys
    ) throws -> Set<ContentID> {
        let list = try container.decode([ContentID].self, forKey: key)
        let names = Set(list)
        guard names.count == list.count else {
            throw DecodingError.dataCorruptedError(forKey: key, in: container, debugDescription: "A name is listed twice.")
        }
        return names
    }
}
