import Foundation

/// The stable name of a piece of authored content: an interactable, a dialogue script or one of its lines.
///
/// A name is lower-case ASCII letters and digits, in words joined by single `.`, `_` or `-`, at most
/// `maximumLength` bytes long. Saves keep these names (`InteractionRecord`), so this rule is part of the
/// save format: making it stricter would turn saves that are valid today into damaged ones.
public struct ContentID: Hashable, Comparable, Codable, Sendable, CustomStringConvertible {
    public static let maximumLength = 64

    public let rawValue: String

    public init?(_ rawValue: String) {
        guard Self.isWellFormed(rawValue) else { return nil }
        self.rawValue = rawValue
    }

    public init(from decoder: any Decoder) throws {
        let container = try decoder.singleValueContainer()
        let raw = try container.decode(String.self)
        guard let id = ContentID(raw) else {
            throw DecodingError.dataCorruptedError(in: container, debugDescription: "Not a content name: \(raw)")
        }
        self = id
    }

    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }

    public static func < (lhs: ContentID, rhs: ContentID) -> Bool { lhs.rawValue < rhs.rawValue }

    public var description: String { rawValue }

    /// Whether the name sits under `namespace`: it starts with the namespace and a dot.
    func isWithin(_ namespace: String) -> Bool {
        rawValue.hasPrefix(namespace + ".")
    }

    private static func isWellFormed(_ raw: String) -> Bool {
        let bytes = Array(raw.utf8)
        guard (1...maximumLength).contains(bytes.count) else { return false }
        // Neither the first nor the last byte may be a separator, and separators never touch.
        var afterSeparator = true
        for byte in bytes {
            switch byte {
            case UInt8(ascii: "a")...UInt8(ascii: "z"), UInt8(ascii: "0")...UInt8(ascii: "9"):
                afterSeparator = false
            case UInt8(ascii: "."), UInt8(ascii: "_"), UInt8(ascii: "-"):
                guard !afterSeparator else { return false }
                afterSeparator = true
            default:
                return false
            }
        }
        return !afterSeparator
    }
}
