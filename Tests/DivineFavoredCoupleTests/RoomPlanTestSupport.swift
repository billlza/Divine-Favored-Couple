import Foundation
import GameKernel
import simd
import XCTest

/// A change a test asked of a plan document that the document cannot take, such as a path that names nothing in it.
/// Making one fails the test that asked for the change, at the line that asked, and the helper then throws it so that
/// the test stops there; the other tests run on.
struct PlanDocumentMisuse: Error, CustomStringConvertible {
    let description: String

    init(_ description: String, file: StaticString, line: UInt) {
        XCTFail(description, file: file, line: line)
        self.description = description
    }
}

/// Room plan files as dictionaries, so that a test can change exactly one thing in an otherwise valid plan.
/// Points are in Blender's plan coordinates, as an exported file writes them: x to the east, y towards the window.
enum PlanDocument {
    static func point(_ x: Double, _ y: Double) -> [String: Any] { ["x": x, "y": y] }

    /// The corners of an upright rectangle, counter-clockwise seen from above.
    static func rectangle(west: Double, south: Double, east: Double, north: Double) -> [[String: Any]] {
        [point(west, south), point(east, south), point(east, north), point(west, north)]
    }

    static func obstacle(_ name: String, _ outline: [[String: Any]]) -> [String: Any] {
        ["name": name, "outline": outline]
    }

    static func spawn(_ name: String, _ x: Double, _ y: Double, facingDegrees: Double = 0) -> [String: Any] {
        ["name": name, "position": point(x, y), "facingDegrees": facingDegrees]
    }

    static func seat(_ name: String, at position: [String: Any], facingDegrees: Double = 0, rise: [String: Any])
        -> [String: Any] {
        ["name": name, "position": position, "facingDegrees": facingDegrees, "rise": rise]
    }

    static func anchor(_ name: String, _ x: Double, _ y: Double, reach: Double) -> [String: Any] {
        ["name": name, "position": point(x, y), "reach": reach]
    }

    /// A plan with nothing but what a file has to have.
    static func room(
        boundary: [[String: Any]], obstacles: [[String: Any]] = [], spawns: [[String: Any]], bodyRadius: Double = 0.25
    ) -> [String: Any] {
        [
            "format": "dfc.room-plan", "version": 1, "bodyRadius": bodyRadius, "boundary": boundary,
            "obstacles": obstacles, "seats": [[String: Any]](), "spawns": spawns,
            "standingSpawn": spawns.first?["name"] ?? "", "anchors": [[String: Any]](),
        ]
    }

    /// The rented room of the opening chapter: side walls at x = -2.08 and 2.07, the window wall at y = 1.37 and the
    /// new back wall at y = -2.10; the desk under the window with the chair before it; the bed along the east wall;
    /// the wardrobe and boxes in the north-east corner; the kitchenette along the back wall, and the entrance at the
    /// back wall's west end, which is acted on from its anchor.
    static var rental: [String: Any] {
        [
            "format": "dfc.room-plan", "version": 1, "bodyRadius": 0.25,
            "boundary": rectangle(west: -2.08, south: -2.10, east: 2.07, north: 1.37),
            "obstacles": [
                obstacle("desk", rectangle(west: -1.47, south: -0.07, east: 1.47, north: 0.93)),
                obstacle("north-east-corner", [point(1.50, 0.62), point(1.80, 0.30), point(2.07, 0.30), point(2.07, 1.37),
                                               point(1.50, 1.37)]),
                obstacle("bed", rectangle(west: 1.15, south: -2.08, east: 2.05, north: -0.08)),
                obstacle("kitchenette", rectangle(west: -0.80, south: -2.10, east: 1.05, north: -1.50)),
                obstacle("chair", rectangle(west: -0.04, south: -0.85, east: 0.42, north: -0.39)),
            ],
            "seats": [seat("desk-chair", at: point(0.19, -0.62), rise: point(0.19, -1.20))],
            "spawns": [spawn("standing", 0.19, -1.20), spawn("door", -1.40, -1.55, facingDegrees: 180),
                       spawn("bedside", 0.80, -1.10, facingDegrees: -90)],
            "standingSpawn": "standing",
            "anchors": [
                anchor("phone", 0.24, 0.27, reach: 0.9), anchor("television", -0.91, 0.59, reach: 1.0),
                anchor("window", -0.12, 1.37, reach: 1.8), anchor("entrance", -1.40, -2.10, reach: 0.8),
                anchor("kettle", 0.10, -1.80, reach: 0.7), anchor("bed", 1.60, -1.10, reach: 0.9),
            ],
        ]
    }

    /// A room 6 m by 4 m split by a wall 0.2 m thick at x = 3, open where y is within `gap`, with a spawn point on
    /// either side of the wall, all turned counter-clockwise by `degrees` about the middle of the room.
    static func splitRoom(
        gap: ClosedRange<Double>, west: SIMD2<Double> = SIMD2(1, 2), east: SIMD2<Double> = SIMD2(5, 2),
        turnedBy degrees: Double = 0
    ) -> [String: Any] {
        let angle = degrees * .pi / 180
        func place(_ x: Double, _ y: Double) -> [String: Any] {
            let along = x - 3, across = y - 2
            return point(3 + along * cos(angle) - across * sin(angle), 2 + along * sin(angle) + across * cos(angle))
        }
        func block(west: Double, south: Double, east: Double, north: Double) -> [[String: Any]] {
            [place(west, south), place(east, south), place(east, north), place(west, north)]
        }
        func spawn(_ name: String, _ position: SIMD2<Double>) -> [String: Any] {
            ["name": name, "position": place(position.x, position.y), "facingDegrees": 0]
        }
        return room(boundary: block(west: 0, south: 0, east: 6, north: 4),
                    obstacles: [obstacle("lower-wall", block(west: 2.9, south: 0, east: 3.1, north: gap.lowerBound)),
                                obstacle("upper-wall", block(west: 2.9, south: gap.upperBound, east: 3.1, north: 4))],
                    spawns: [spawn("west", west), spawn("east", east)])
    }

    /// The rented room with one change.
    static func rental(_ change: (inout [String: Any]) throws -> Void) rethrows -> [String: Any] {
        var document = rental
        try change(&document)
        return document
    }

    /// The dotted path of every number in `document` but its version, in no particular order.
    static func numberPaths(in document: [String: Any]) -> [String] {
        func paths(in value: Any, at path: String) -> [String] {
            switch value {
            case let object as [String: Any]:
                object.flatMap { paths(in: $0.value, at: path.isEmpty ? $0.key : "\(path).\($0.key)") }
            case let list as [Any]:
                list.enumerated().flatMap { paths(in: $0.element, at: "\(path).\($0.offset)") }
            case is Double, is Int:
                [path]
            default:
                []
            }
        }
        return paths(in: document, at: "").filter { $0 != "version" }
    }

    /// The value at the dotted `path` in `document`.
    static func value(at path: String, in document: [String: Any], file: StaticString = #filePath,
                      line: UInt = #line) throws -> Any {
        var current: Any = document
        for key in path.split(separator: ".") {
            if let object = current as? [String: Any], let child = object[String(key)] {
                current = child
            } else if let list = current as? [Any], let index = Int(key), list.indices.contains(index) {
                current = list[index]
            } else {
                throw PlanDocumentMisuse("\(path) does not name a value in the document", file: file, line: line)
            }
        }
        return current
    }

    /// `document` with the value at the dotted `path` replaced by `value`.
    static func replacing(_ path: String, with value: Any, in document: [String: Any], file: StaticString = #filePath,
                          line: UInt = #line) throws -> [String: Any] {
        func replaced(_ container: Any, _ keys: ArraySlice<Substring>) throws -> Any {
            guard let key = keys.first else { return value }
            if var object = container as? [String: Any], let child = object[String(key)] {
                object[String(key)] = try replaced(child, keys.dropFirst())
                return object
            }
            if var list = container as? [Any], let index = Int(key), list.indices.contains(index) {
                list[index] = try replaced(list[index], keys.dropFirst())
                return list
            }
            throw PlanDocumentMisuse("\(path) does not name a value in the document", file: file, line: line)
        }
        // Replacing values never turns the document itself into anything but an object.
        guard let changed = try replaced(document, path.split(separator: ".")[...]) as? [String: Any] else {
            throw PlanDocumentMisuse("\(path) names the document itself", file: file, line: line)
        }
        return changed
    }

    /// `document` with `key` added, holding 1, to the object at the dotted `path`.
    static func adding(_ key: String, toObjectAt path: String, in document: [String: Any],
                       file: StaticString = #filePath, line: UInt = #line) throws -> [String: Any] {
        guard var object = try value(at: path, in: document, file: file, line: line) as? [String: Any] else {
            throw PlanDocumentMisuse("\(path) does not name an object in the document", file: file, line: line)
        }
        object[key] = 1
        return try replacing(path, with: object, in: document, file: file, line: line)
    }

    static func data(_ document: [String: Any]) throws -> Data {
        try JSONSerialization.data(withJSONObject: document, options: [.sortedKeys])
    }

    static func plan(_ document: [String: Any]) throws -> RoomPlan {
        try RoomPlan(json: try data(document))
    }
}

extension Dictionary where Key == String, Value == Any {
    /// Changes entry `index` of the list of objects under `key`.
    mutating func editEntry(
        of key: String, at index: Int, file: StaticString = #filePath, line: UInt = #line,
        _ edit: (inout [String: Any]) throws -> Void
    ) throws {
        guard var list = self[key] as? [[String: Any]] else {
            throw PlanDocumentMisuse("\(key) is not a list of objects", file: file, line: line)
        }
        guard list.indices.contains(index) else {
            throw PlanDocumentMisuse("\(key) has no entry \(index)", file: file, line: line)
        }
        try edit(&list[index])
        self[key] = list
    }

    /// Adds an object at the end of the list of objects under `key`.
    mutating func addEntry(
        to key: String, _ entry: [String: Any], file: StaticString = #filePath, line: UInt = #line
    ) throws {
        guard let list = self[key] as? [[String: Any]] else {
            throw PlanDocumentMisuse("\(key) is not a list of objects", file: file, line: line)
        }
        self[key] = list + [entry]
    }
}

/// A content name a test spells out.
func contentName(_ raw: String, file: StaticString = #filePath, line: UInt = #line) throws -> ContentID {
    try XCTUnwrap(ContentID(raw), raw, file: file, line: line)
}
