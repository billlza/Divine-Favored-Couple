import Foundation

/// A conversation as data: who says what, in order, and the recording of each line if there is one.
///
/// Every value is checked when it is made, so a script always has at least one line. A problem names its field
/// as a content file spells it; `InteractionContent` adds where in the file the value is.
public struct DialogueScript: Equatable, Sendable, Identifiable {
    /// A recorded reading of a line.
    public struct Voice: Equatable, Sendable {
        /// The longest recording a line may have, in seconds.
        static let longest = 600.0
        static let longestName = 64

        /// The recording's resource name, without its extension.
        public let id: String
        /// The recording's length in seconds.
        public let duration: Double

        /// `id` is looked up in a bundle as it is, so it holds no extension, path or space: ASCII letters,
        /// digits, `_` and `-`, at most 64 bytes. `seconds` is above 0 and at most 600.
        init(id: String, seconds: Double) throws(InteractionContentError.Problem) {
            guard Self.isResourceName(id) else { throw .invalidValue("id") }
            guard seconds > 0, seconds <= Self.longest else { throw .outOfRange("seconds") }
            self.id = id
            duration = seconds
        }

        private static func isResourceName(_ name: String) -> Bool {
            let allowed = name.utf8.allSatisfy { byte in
                switch byte {
                case UInt8(ascii: "a")...UInt8(ascii: "z"), UInt8(ascii: "A")...UInt8(ascii: "Z"),
                     UInt8(ascii: "0")...UInt8(ascii: "9"), UInt8(ascii: "_"), UInt8(ascii: "-"):
                    true
                default:
                    false
                }
            }
            return allowed && (1...longestName).contains(name.utf8.count)
        }
    }

    public struct Line: Equatable, Sendable, Identifiable {
        static let longestSpeaker = 32
        static let longestText = 500

        public let id: ContentID
        /// The name shown above the line, such as "陈怀安".
        public let speaker: String
        public let text: String
        public let voice: Voice?

        init(id: ContentID, speaker: String, text: String, voice: Voice?) throws(InteractionContentError.Problem) {
            try ScreenText.check(speaker, longest: Self.longestSpeaker, field: "speaker")
            try ScreenText.check(text, longest: Self.longestText, field: "text")
            self.id = id
            self.speaker = speaker
            self.text = text
            self.voice = voice
        }
    }

    public let id: ContentID
    public let lines: [Line]

    /// A script has at least one line, and no two of its lines share a name.
    init(id: ContentID, lines: [Line]) throws(InteractionContentError.Problem) {
        guard !lines.isEmpty else { throw .invalidValue("lines") }
        var names = Set<ContentID>()
        for (index, line) in lines.enumerated() where !names.insert(line.id).inserted {
            throw .duplicateID("lines.\(index).id")
        }
        self.id = id
        self.lines = lines
    }
}

/// Words shown on screen: they have to show something and fit where they are shown.
enum ScreenText {
    /// At least one code point has to be visible: not a space, a control or a format character. `longest` counts
    /// code points, so marks piled on one character count as what they cost to lay out.
    static func check(_ text: String, longest: Int, field: String) throws(InteractionContentError.Problem) {
        let scalars = text.unicodeScalars
        guard scalars.contains(where: isVisible), scalars.count <= longest else { throw .invalidValue(field) }
    }

    private static func isVisible(_ scalar: Unicode.Scalar) -> Bool {
        !scalar.properties.isWhitespace && ![.control, .format].contains(scalar.properties.generalCategory)
    }
}
