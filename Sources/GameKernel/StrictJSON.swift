import Foundation

/// Reads JSON files whose every key is part of a format: an unknown key, an explicit null or a value of
/// the wrong type is a failure that names the field by its dotted path.
///
/// A document opts in by building its containers with `strictContainer(of:keyedBy:)` and reading optional
/// keys with `present(_:_:)`. Foundation keeps one of two equal keys in an object without saying so; that is
/// the one fault in a file these readers cannot see.
enum StrictJSON {
    enum Failure: Error, Equatable {
        /// The data is not a JSON document Foundation can read. Foundation also reports a number
        /// it cannot represent this way, without saying which key held it.
        case notJSON
        case unsupportedFormat(String)
        case unsupportedVersion(Int)
        /// A key the format does not define, as a dotted path.
        case unknownKey(String)
        /// A value that is missing, null or of the wrong type, as a dotted path.
        case invalidValue(String)
    }

    /// Reads a document whose top level names its `format` and `version`. Those two are judged first, so that a
    /// file from a newer version is reported as such instead of as a list of unknown keys.
    static func decode<Document: Decodable>(
        _ type: Document.Type, from data: Data, format: String, version: Int
    ) throws(Failure) -> Document {
        let header = try decode(Header.self, from: data)
        guard header.format == format else { throw .unsupportedFormat(header.format) }
        guard header.version == version else { throw .unsupportedVersion(header.version) }
        return try decode(type, from: data)
    }

    private struct Header: Decodable {
        let format: String
        let version: Int
    }

    private static func decode<Value: Decodable>(_ type: Value.Type, from data: Data) throws(Failure) -> Value {
        do {
            return try JSONDecoder().decode(type, from: data)
        } catch let failure as Failure {
            throw failure
        } catch let error as DecodingError {
            let path: [any CodingKey]
            switch error {
            case .keyNotFound(let key, let context): path = context.codingPath + [key]
            case .typeMismatch(_, let context), .valueNotFound(_, let context), .dataCorrupted(let context):
                path = context.codingPath
            @unknown default: path = []
            }
            // An error at the root means the text is not a JSON object at all.
            throw path.isEmpty ? .notJSON : .invalidValue(dotted(path))
        } catch {
            // Foundation reports every fault in the text as a DecodingError and `strictContainer` adds only
            // Failure, so anything else comes from a mistake in a reader's code, not from the file.
            preconditionFailure("A strict JSON reader threw \(error), which is neither a DecodingError nor a Failure")
        }
    }

    /// A coding path as the failures name it: keys and array positions joined by dots.
    static func dotted(_ path: [any CodingKey]) -> String {
        path.map { $0.intValue.map(String.init) ?? $0.stringValue }.joined(separator: ".")
    }
}

/// Readable where a failure is shown as it is, such as under a damaged save.
extension StrictJSON.Failure: LocalizedError {
    var errorDescription: String? {
        switch self {
        case .notJSON: "不是可读取的 JSON 文档"
        case .unsupportedFormat(let format): "不支持的格式：\(format)"
        case .unsupportedVersion(let version): "不支持的版本：\(version)"
        case .unknownKey(let path): "格式中没有这个字段：\(path)"
        case .invalidValue(let path): "字段的值无效：\(path)"
        }
    }
}

/// A key that accepts any name, used to see what an object really contains.
private struct AnyKey: CodingKey {
    let stringValue: String
    var intValue: Int? { nil }

    init?(stringValue: String) { self.stringValue = stringValue }
    init?(intValue: Int) { nil }
}

/// The object's container, after making sure it holds no key outside `Keys`.
func strictContainer<Keys: CodingKey & CaseIterable>(
    of decoder: any Decoder, keyedBy keys: Keys.Type
) throws -> KeyedDecodingContainer<Keys> {
    let known = Set(keys.allCases.map(\.stringValue))
    let present = try decoder.container(keyedBy: AnyKey.self)
    for key in present.allKeys.sorted(by: { $0.stringValue < $1.stringValue }) where !known.contains(key.stringValue) {
        throw StrictJSON.Failure.unknownKey(StrictJSON.dotted(present.codingPath + [key]))
    }
    return try decoder.container(keyedBy: keys)
}

extension KeyedDecodingContainer {
    /// Like `decodeIfPresent`, except that an explicit null is an error instead of an absent value.
    func present<Value: Decodable>(_ type: Value.Type, _ key: Key) throws -> Value? {
        contains(key) ? try decode(type, forKey: key) : nil
    }
}
