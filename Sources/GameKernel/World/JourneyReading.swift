import Foundation

extension CangyunJourney {
    /// One published page. A printed number can name several pages,
    /// and two different scenes can draw from the same page.
    public struct Reading: Identifiable, Equatable, Sendable {
        public let number: Int
        public let id: UInt64
        public let part: Int?
        public let url: URL

        init(_ number: Int, _ reader: UInt64, part: Int? = nil) {
            self.number = number
            id = reader
            self.part = part
            // The fixed origin and decimal path component always form a URL.
            url = URL(string: "https://fanqienovel.com/reader/\(reader)")!
        }

        public var title: String {
            let chapter = "第 \(number) 章"
            guard let part else { return chapter }
            return "\(chapter) · 第 \(part) 篇"
        }
    }

    /// Resolve against explicit citations, never the endpoints of a displayed
    /// range. Adjacent scenes may both match and keep their order in the atlas.
    public static func search(_ text: String) -> [Stop] {
        let query = text.folding(options: [.widthInsensitive, .caseInsensitive], locale: nil)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        if query.isEmpty { return stops }
        if query.hasPrefix("https://") {
            return stops.filter { stop in stop.readings.contains { $0.url.absoluteString == query } }
        }
        let compact = query.filter { !$0.isWhitespace }
        var digits = compact[...]
        if digits.first == "第" { digits.removeFirst() }
        if digits.last == "章" { digits.removeLast() }
        if !digits.isEmpty, digits.allSatisfy(\.isNumber) {
            if digits.count == 19, digits.count == compact.count, let id = UInt64(digits) {
                return stops.filter { stop in stop.readings.contains { $0.id == id } }
            }
            guard let number = Int(digits) else { return [] }
            return stops.filter { stop in stop.readings.contains { $0.number == number } }
        }
        let terms = query.split(whereSeparator: \.isWhitespace)
        return stops.filter { stop in
            let words = [stop.name, stop.chapter, stop.summary, stop.departure]
            return terms.allSatisfy { term in
                words.contains { $0.localizedCaseInsensitiveContains(String(term)) }
            }
        }
    }
}
