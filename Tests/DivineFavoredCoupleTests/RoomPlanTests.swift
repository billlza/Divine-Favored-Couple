import Foundation
import GameKernel
import simd
import XCTest

final class RoomPlanTests: XCTestCase {
    private typealias Doc = PlanDocument

    /// A fault as its case name and the reason it carries, so that a test can name the case and where it points
    /// without repeating the wording of the reason.
    private func parts(of fault: RoomPlanFault) -> (kind: String, reason: String) {
        switch fault {
        case .notJSON: ("notJSON", "")
        case .unsupportedFormat(let format): ("unsupportedFormat", format)
        case .unsupportedVersion(let version): ("unsupportedVersion", "\(version)")
        case .unknownKey(let path): ("unknownKey", path)
        case .invalidValue(let reason): ("invalidValue", reason)
        case .nonFiniteNumber(let path): ("nonFiniteNumber", path)
        case .outOfRange(let reason): ("outOfRange", reason)
        case .duplicateName(let reason): ("duplicateName", reason)
        case .unknownName(let reason): ("unknownName", reason)
        case .bodyRadiusOutOfRange(let reason): ("bodyRadiusOutOfRange", reason)
        case .notSimplePolygon(let reason): ("notSimplePolygon", reason)
        case .clockwiseBoundary(let reason): ("clockwiseBoundary", reason)
        case .boundaryTooSmall(let reason): ("boundaryTooSmall", reason)
        case .boundaryTooLarge(let reason): ("boundaryTooLarge", reason)
        case .outsideBoundary(let reason): ("outsideBoundary", reason)
        case .noClearance(let reason): ("noClearance", reason)
        case .unreachable(let reason): ("unreachable", reason)
        }
    }

    /// The fault reading `data` throws, or nil, with a failure, when it reads.
    private func fault(reading data: Data, _ message: String, line: UInt = #line) -> RoomPlanFault? {
        do {
            _ = try RoomPlan(json: data)
            XCTFail("\(message): the plan was read", line: line)
            return nil
        } catch {
            return error
        }
    }

    /// Asserts that reading `document` fails with the fault `kind` names, at the place its reason begins with.
    private func assertRejected(
        _ document: [String: Any], _ kind: String, at place: String, _ message: String, line: UInt = #line
    ) throws {
        guard let fault = fault(reading: try Doc.data(document), message, line: line) else { return }
        let (foundKind, reason) = parts(of: fault)
        XCTAssertEqual(foundKind, kind, "\(message): \(fault)", line: line)
        XCTAssertTrue(reason.hasPrefix(place), "\(message): \(reason) does not begin with \(place)", line: line)
    }

    /// The reason reading `document` gives, with a failure when it reads.
    private func reason(rejecting document: [String: Any], _ message: String, line: UInt = #line) throws -> String {
        guard let fault = fault(reading: try Doc.data(document), message, line: line) else { return "" }
        return parts(of: fault).reason
    }

    /// The corners of a regular polygon, counter-clockwise seen from above.
    private func polygon(corners: Int, around centre: SIMD2<Double>, radius: Double) -> [[String: Any]] {
        (0..<corners).map { corner in
            let angle = 2 * Double.pi * Double(corner) / Double(corners)
            return Doc.point(centre.x + radius * cos(angle), centre.y + radius * sin(angle))
        }
    }

    // MARK: - Reading

    func testTheRentedRoomReadsInWorldGroundCoordinates() throws {
        let plan = try Doc.plan(Doc.rental)
        XCTAssertEqual(plan.bodyRadius, 0.25)
        // Blender's +y, towards the window, is the world's -z, and its x stays the world's x.
        XCTAssertEqual(plan.boundary, [SIMD2(-2.08, 2.10), SIMD2(2.07, 2.10), SIMD2(2.07, -1.37), SIMD2(-2.08, -1.37)])
        XCTAssertEqual(plan.obstacles.map(\.name.rawValue), ["desk", "north-east-corner", "bed", "kitchenette", "chair"])
        XCTAssertEqual(plan.obstacles[4].outline, [SIMD2(-0.04, 0.85), SIMD2(0.42, 0.85), SIMD2(0.42, 0.39), SIMD2(-0.04, 0.39)])
        XCTAssertEqual(plan.obstacles[1].outline.first, SIMD2(1.50, -0.62))

        let seat = try XCTUnwrap(plan.seats.first)
        XCTAssertEqual(seat.name.rawValue, "desk-chair")
        XCTAssertEqual(seat.position, SIMD2(0.19, 0.62))
        XCTAssertEqual(seat.facing, 0)
        XCTAssertEqual(seat.rise, SIMD2(0.19, 1.20))

        XCTAssertEqual(plan.spawns.map(\.name.rawValue), ["standing", "door", "bedside"])
        XCTAssertEqual(plan.spawns.map(\.position), [SIMD2(0.19, 1.20), SIMD2(-1.40, 1.55), SIMD2(0.80, 1.10)])
        XCTAssertEqual(plan.spawns[0].facing, 0, "facing the window is facing -z")
        XCTAssertEqual(abs(plan.spawns[1].facing), .pi, accuracy: 1e-6, "facing the back wall is facing +z")
        XCTAssertEqual(plan.spawns[2].facing, .pi / 2, accuracy: 1e-6, "facing east is facing +x")
        XCTAssertEqual(plan.standingSpawn.rawValue, "standing")

        XCTAssertEqual(plan.anchors.map(\.name.rawValue), ["phone", "television", "window", "entrance", "kettle", "bed"])
        XCTAssertEqual(plan.anchors.map(\.reach), [0.9, 1.0, 1.8, 0.8, 0.7, 0.9])
        XCTAssertEqual(plan.anchors[2].position, SIMD2(-0.12, -1.37), "the window lies towards -z")
        XCTAssertEqual(plan.anchors[3].position, SIMD2(-1.40, 2.10), "the entrance is in the back wall, towards +z")

        for spawn in plan.spawns {
            XCTAssertTrue(plan.isWalkable(spawn.position), "\(spawn.name)")
            XCTAssertEqual(plan.groundHeight(at: spawn.position), 0, "\(spawn.name)")
        }
        // On the chair, on the desk, in the bed, beyond the east wall and nowhere at all.
        for point in [seat.position, SIMD2(0, -0.5), SIMD2(1.6, 1.0), SIMD2(2.5, 0), SIMD2(.nan, 1)] {
            XCTAssertFalse(plan.isWalkable(point), "\(point)")
            XCTAssertNil(plan.groundHeight(at: point), "\(point)")
        }
        XCTAssertEqual(try Doc.plan(Doc.rental), plan, "reading is deterministic")
    }

    /// The rented room's director puts the body at a named spawn point; where a scene resumes comes from the story's
    /// save point, not from a position kept in the save, so the plan is ground to walk on and has no saved form.
    func testASpawnPointIsFoundByItsNameAndTheRoomKeepsNoSavedPlace() throws {
        let plan = try Doc.plan(Doc.rental)
        for spawn in plan.spawns {
            XCTAssertEqual(try plan.spawn(named: spawn.name), spawn)
            XCTAssertEqual(spawn.placement,
                           SurfacePlacement(position: SIMD3(spawn.position.x, 0, spawn.position.y), facing: spawn.facing))
        }
        XCTAssertEqual(try plan.spawn(named: try contentName("door")).placement.position, SIMD3(-1.40, 0, 1.55))
        let sofa = try contentName("sofa")
        do {
            _ = try plan.spawn(named: sofa)
            XCTFail("a spawn point the plan does not have was found")
        } catch {
            XCTAssertEqual(error, .unknown(sofa), "the fault names the spawn point asked for")
        }

        XCTAssertTrue(conformsToWalkableSurface(RoomPlan.self))
        XCTAssertFalse(conformsToRestorableSurface(RoomPlan.self), "the room has no saved form")
        XCTAssertTrue(conformsToRestorableSurface(CangyunWalkRoute.self), "the road keeps its saved form")
    }

    /// Asked of a type the compiler does not see, so that the answer is the conformance the program has.
    private func conformsToWalkableSurface(_ type: Any.Type) -> Bool { type is any WalkableSurface.Type }
    private func conformsToRestorableSurface(_ type: Any.Type) -> Bool { type is any RestorableSurface.Type }

    /// A facing is written the way Blender turns an object about z, and read as the yaw that looks the same way.
    func testAFacingTurnsTheWayBlenderTurnsAnObject() throws {
        for degrees in [0.0, 30, 90, 135, 180, -45, -90, -180, 270, -300, 360, -360] {
            let plan = try Doc.plan(Doc.rental { try $0.editEntry(of: "spawns", at: 0) { $0["facingDegrees"] = degrees } })
            let yaw = plan.spawns[0].facing
            XCTAssertLessThanOrEqual(abs(yaw), .pi * (1 + 1e-6), "\(degrees)° gives a yaw within a half turn")
            // Where the +y axis of an empty turned by `degrees` points, in Blender's plan and then on the world's ground.
            let radians = degrees * .pi / 180
            let blender = SIMD2(-sin(radians), cos(radians))
            let expected = SIMD2(Float(blender.x), Float(-blender.y))
            // A yaw of 0 looks along -z and a positive one turns towards +x.
            let looking = SIMD2(sin(yaw), -cos(yaw))
            XCTAssertLessThan(simd_distance(looking, expected), 1e-5, "\(degrees)° read as \(yaw)")
        }
        let west = try Doc.plan(Doc.rental { try $0.editEntry(of: "spawns", at: 0) { $0["facingDegrees"] = 90 } })
        XCTAssertEqual(west.spawns[0].facing, -.pi / 2, accuracy: 1e-6, "a quarter turn counter-clockwise faces west")
    }

    func testMalformedFilesNameTheField() throws {
        let invalid = "missing, null, of the wrong type or not allowed"
        let cases: [(String, Data, RoomPlanFault)] = try [
            ("not JSON", Data("{oops".utf8), .notJSON),
            ("a list", Data("[]".utf8), .notJSON),
            ("format", Doc.data(Doc.rental { $0["format"] = "dfc.interactables" }), .unsupportedFormat("dfc.interactables")),
            ("version", Doc.data(Doc.rental { $0["version"] = 2 }), .unsupportedVersion(2)),
            // A newer version is reported as such, not as a list of keys it added.
            ("version with new keys", Doc.data(Doc.rental { $0["version"] = 2; $0["ceiling"] = 2.6 }), .unsupportedVersion(2)),
            ("top-level key", Doc.data(Doc.rental { $0["ceiling"] = 2.6 }), .unknownKey("ceiling")),
            // The eye heights belong to the first-person rig, and the entrance is an anchor and a scripted shot.
            ("eye heights", Doc.data(Doc.rental { $0["eyeHeight"] = ["standing": 1.60, "seated": 1.377] }),
             .unknownKey("eyeHeight")),
            ("doors", Doc.data(Doc.rental { $0["doors"] = [[String: Any]]() }), .unknownKey("doors")),
            ("point key", Doc.data(Doc.rental { try $0.editEntry(of: "spawns", at: 1) { $0["position"] = ["x": 0, "y": 0, "z": 1] } }),
             .unknownKey("spawns.1.position.z")),
            ("seat key", Doc.data(Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0["height"] = 0.45 } }),
             .unknownKey("seats.0.height")),
            ("missing", Doc.data(Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0.removeValue(forKey: "rise") } }),
             .invalidValue("seats.0.rise: \(invalid)")),
            ("missing list", Doc.data(Doc.rental { $0.removeValue(forKey: "anchors") }), .invalidValue("anchors: \(invalid)")),
            ("null", Doc.data(Doc.rental { $0["bodyRadius"] = NSNull() }), .invalidValue("bodyRadius: \(invalid)")),
            ("type", Doc.data(Doc.rental { try $0.editEntry(of: "anchors", at: 0) { $0["reach"] = "0.9" } }),
             .invalidValue("anchors.0.reach: \(invalid)")),
            ("name", Doc.data(Doc.rental { try $0.editEntry(of: "spawns", at: 1) { $0["name"] = "Door" } }),
             .invalidValue("spawns.1.name: \(invalid)")),
            ("standing spawn name", Doc.data(Doc.rental { $0["standingSpawn"] = "" }), .invalidValue("standingSpawn: \(invalid)")),
        ]
        for (name, data, expected) in cases {
            XCTAssertEqual(fault(reading: data, name), expected, name)
        }
    }

    /// Two faults in a file Foundation does not let a reader see, and what becomes of them.
    func testAKeyGivenTwiceKeepsItsFirstValueAndANumberBeyondADoubleIsNotJSON() throws {
        let text = String(decoding: try Doc.data(Doc.rental), as: UTF8.self)
        let radius = #""bodyRadius":0.25"#
        XCTAssertTrue(text.contains(radius))
        func replacingRadius(with replacement: String) -> Data {
            Data(text.replacingOccurrences(of: radius, with: replacement).utf8)
        }
        // Of a key given twice, the first value is read and the second is never seen.
        XCTAssertEqual(try RoomPlan(json: replacingRadius(with: radius + #","bodyRadius":0.4"#)).bodyRadius, 0.25)
        // A number a Double cannot hold, too large or too small, is refused with the text, without its key.
        for number in ["1e400", "-1e400", "1e-400"] {
            XCTAssertEqual(fault(reading: replacingRadius(with: #""bodyRadius":\#(number)"#), number), .notJSON, number)
        }
        // A Double too small for a Float to tell from zero is read as zero.
        let tiny = try Doc.plan(Doc.replacing("spawns.0.facingDegrees", with: 1e-50, in: Doc.rental))
        XCTAssertEqual(tiny.spawns[0].facing, 0)
    }

    func testAFileOverOneMebibyteIsRefusedBeforeItIsRead() throws {
        let limit = 1 << 20
        // A plan padded with the spaces JSON allows up to exactly the limit still reads.
        let text = try Doc.data(Doc.rental)
        let padded = text + Data(repeating: UInt8(ascii: " "), count: limit - text.count)
        XCTAssertEqual(padded.count, limit)
        XCTAssertEqual(try RoomPlan(json: padded), try Doc.plan(Doc.rental))
        // A byte more is refused for its size alone: the plan in it is not read, and neither is text that would not be.
        for oversized in [padded + Data(" ".utf8), Data(repeating: UInt8(ascii: "["), count: limit + 1)] {
            XCTAssertEqual(fault(reading: oversized, "\(oversized.count) bytes"),
                           .outOfRange("the file is 1048577 bytes, more than the 1048576 a plan may have"))
        }
    }

    // MARK: - The rules a plan keeps

    /// Each rule broken by one change to the rented room, and the fault that names it.
    func testEveryBrokenRuleHasItsOwnFault() throws {
        let screen = Doc.obstacle("screen", Doc.rectangle(west: -2.08, south: -1.25, east: -0.80, north: -1.20))
        /// The boundary with a notch from the window wall whose tip is at (0, `tip`).
        func notched(tip: Double) -> [[String: Any]] {
            [Doc.point(-2.08, -2.10), Doc.point(2.07, -2.10), Doc.point(2.07, 1.37), Doc.point(0.10, 1.37),
             Doc.point(0, tip), Doc.point(-0.10, 1.37), Doc.point(-2.08, 1.37)]
        }
        let cases: [(String, [String: Any], String, String)] = try [
            ("unknown version", Doc.rental { $0["version"] = 0 }, "unsupportedVersion", "0"),
            ("257 corners to the room", Doc.rental {
                $0["boundary"] = self.polygon(corners: 257, around: SIMD2(0, -0.4), radius: 1.6)
            }, "outOfRange", "boundary: 257 entries"),
            ("257 corners to the chair", Doc.rental { try $0.editEntry(of: "obstacles", at: 4) {
                $0["outline"] = self.polygon(corners: 257, around: SIMD2(0.19, -0.62), radius: 0.2)
            } }, "outOfRange", "obstacles.4.outline: 257 entries"),
            ("257 anchors", Doc.rental { $0["anchors"] = (0..<257).map { Doc.anchor("mark-\($0)", 0.19, -1.20, reach: 1) } },
             "outOfRange", "anchors: 257 entries"),
            // The walls and the other four pieces of furniture have 21 corners.
            ("257 corners in all", Doc.rental { try $0.editEntry(of: "obstacles", at: 0) {
                $0["outline"] = self.polygon(corners: 236, around: SIMD2(0, 0.43), radius: 0.4)
            } }, "outOfRange", "boundary and obstacles: 257 corners in all, more than the 256"),
            ("corner beyond a Float", Doc.rental { $0["boundary"] = [Doc.point(-2.08, -2.10), Doc.point(1e39, -2.10),
                                                                     Doc.point(2.07, 1.37), Doc.point(-2.08, 1.37)] },
             "nonFiniteNumber", "boundary.1.x"),
            ("facing beyond a Float", Doc.rental { try $0.editEntry(of: "spawns", at: 2) { $0["facingDegrees"] = -1e39 } },
             "nonFiniteNumber", "spawns.2.facingDegrees"),
            ("reach beyond a Float", Doc.rental { try $0.editEntry(of: "anchors", at: 5) { $0["reach"] = 1e39 } },
             "nonFiniteNumber", "anchors.5.reach"),
            ("radius beyond a Float", Doc.rental { $0["bodyRadius"] = 3.5e38 }, "nonFiniteNumber", "bodyRadius"),
            ("corner 150 m east", Doc.rental { $0["boundary"] = [Doc.point(-2.08, -2.10), Doc.point(150, -2.10),
                                                                 Doc.point(2.07, 1.37), Doc.point(-2.08, 1.37)] },
             "outOfRange", "boundary.1.x: 150.0 m"),
            ("kettle 100.5 m south", Doc.rental { try $0.editEntry(of: "anchors", at: 4) { $0["position"] = Doc.point(0.10, -100.5) } },
             "outOfRange", "anchors.4.position.y: -100.5 m"),
            ("two beds", Doc.rental { try $0.editEntry(of: "obstacles", at: 4) { $0["name"] = "bed" } },
             "duplicateName", "obstacles.4.name"),
            ("two desk chairs", Doc.rental {
                try $0.addEntry(to: "seats", Doc.seat("desk-chair", at: Doc.point(0.19, -0.62), rise: Doc.point(0.19, -1.20)))
            }, "duplicateName", "seats.1.name"),
            ("two spawn points by one name", Doc.rental { try $0.editEntry(of: "spawns", at: 2) { $0["name"] = "door" } },
             "duplicateName", "spawns.2.name"),
            ("two phones", Doc.rental { try $0.editEntry(of: "anchors", at: 5) { $0["name"] = "phone" } },
             "duplicateName", "anchors.5.name"),
            ("no such standing spawn", Doc.rental { $0["standingSpawn"] = "sofa" }, "unknownName", "standingSpawn"),
            ("too thin a body", Doc.rental { $0["bodyRadius"] = 0.149 }, "bodyRadiusOutOfRange", "bodyRadius"),
            ("too wide a body", Doc.rental { $0["bodyRadius"] = 0.451 }, "bodyRadiusOutOfRange", "bodyRadius"),
            ("boundary of two corners", Doc.rental { $0["boundary"] = [Doc.point(0, 0), Doc.point(4, 0)] },
             "notSimplePolygon", "boundary: it has 2 corners"),
            ("boundary crossing itself", Doc.rental { $0["boundary"] = [Doc.point(-2.08, -2.10), Doc.point(2.07, 1.37),
                                                                        Doc.point(2.07, -2.10), Doc.point(-2.08, 1.37)] },
             "notSimplePolygon", "boundary: sides 0 and 2 touch or cross"),
            ("boundary repeating a corner", Doc.rental { $0["boundary"] = [Doc.point(-2.08, -2.10), Doc.point(2.07, -2.10),
                                                                           Doc.point(2.07, -2.10), Doc.point(2.07, 1.37),
                                                                           Doc.point(-2.08, 1.37)] },
             "notSimplePolygon", "boundary: corner 1 is given twice in a row"),
            ("boundary with a side half a millimetre long", Doc.rental {
                $0["boundary"] = Doc.rectangle(west: -2.08, south: -2.10, east: 2.07, north: 1.37) + [Doc.point(-2.08, -2.0995)]
            }, "notSimplePolygon", "boundary: side 4 is no longer than"),
            ("boundary doubling back", Doc.rental { $0["boundary"] = [Doc.point(-2.08, -2.10), Doc.point(2.07, -2.10),
                                                                      Doc.point(2.07, 1.37), Doc.point(2.07, 0),
                                                                      Doc.point(-2.08, 1.37)] },
             "notSimplePolygon", "boundary: sides 1 and 2 fold back"),
            ("boundary pinched shut", Doc.rental { $0["boundary"] = notched(tip: -2.10) },
             "notSimplePolygon", "boundary: sides 0 and 3 touch or cross"),
            ("boundary pinched to half a millimetre", Doc.rental { $0["boundary"] = notched(tip: -2.0995) },
             "notSimplePolygon", "boundary: sides 0 and 3 touch or cross"),
            ("clockwise boundary", Doc.rental { $0["boundary"] = Array(Doc.rectangle(west: -2.08, south: -2.10, east: 2.07,
                                                                                     north: 1.37).reversed()) },
             "clockwiseBoundary", "boundary"),
            ("boundary of 3.8 m²", Doc.rental { $0["boundary"] = Doc.rectangle(west: 0, south: 0, east: 2, north: 1.9) },
             "boundaryTooSmall", "boundary"),
            ("boundary of exactly 4 m²", Doc.rental { $0["boundary"] = Doc.rectangle(west: 0, south: 0, east: 2, north: 2) },
             "boundaryTooSmall", "boundary"),
            ("boundary 12.01 m long", Doc.rental {
                $0["boundary"] = Doc.rectangle(west: -6.005, south: -2.10, east: 6.005, north: 1.37)
            }, "boundaryTooLarge", "boundary"),
            ("boundary 12.01 m deep", Doc.rental {
                $0["boundary"] = Doc.rectangle(west: -2.08, south: -6.005, east: 2.07, north: 6.005)
            }, "boundaryTooLarge", "boundary"),
            // Its 3 m² would also be too little; the size is what the message names.
            ("boundary 50 m long and 6 cm deep", Doc.rental {
                $0["boundary"] = Doc.rectangle(west: -25, south: 0, east: 25, north: 0.06)
            }, "boundaryTooLarge", "boundary"),
            ("obstacle crossing itself", Doc.rental { try $0.editEntry(of: "obstacles", at: 4) {
                $0["outline"] = [Doc.point(-0.04, -0.85), Doc.point(0.42, -0.39), Doc.point(0.42, -0.85), Doc.point(-0.04, -0.39)]
            } }, "notSimplePolygon", "obstacles.4 (chair)"),
            ("bed through the east wall", Doc.rental { try $0.editEntry(of: "obstacles", at: 2) {
                $0["outline"] = Doc.rectangle(west: 1.15, south: -2.08, east: 2.20, north: -0.08)
            } }, "outsideBoundary", "obstacles.2 (bed): corner 1"),
            ("seat in the corridor outside", Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0["position"] = Doc.point(0.19, -2.4) } },
             "outsideBoundary", "seats.0 (desk-chair)"),
            ("seat facing beyond a turn", Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0["facingDegrees"] = 361 } },
             "outOfRange", "seats.0 (desk-chair).facingDegrees"),
            ("spawn facing beyond a turn", Doc.rental { try $0.editEntry(of: "spawns", at: 1) { $0["facingDegrees"] = -360.5 } },
             "outOfRange", "spawns.1 (door).facingDegrees"),
            ("anchor out of everyone's reach", Doc.rental { try $0.editEntry(of: "anchors", at: 0) { $0["reach"] = 0 } },
             "outOfRange", "anchors.0 (phone).reach"),
            ("anchor acted on from more than 3 m", Doc.rental { try $0.editEntry(of: "anchors", at: 2) { $0["reach"] = 3.0001 } },
             "outOfRange", "anchors.2 (window).reach"),
            ("spawn against the back wall", Doc.rental { try $0.editEntry(of: "spawns", at: 1) { $0["position"] = Doc.point(-1.40, -1.95) } },
             "noClearance", "spawns.1 (door)"),
            ("spawn in the bed", Doc.rental { try $0.editEntry(of: "spawns", at: 2) { $0["position"] = Doc.point(1.60, -1.10) } },
             "noClearance", "spawns.2 (bedside)"),
            ("spawn outside the room", Doc.rental { try $0.editEntry(of: "spawns", at: 2) { $0["position"] = Doc.point(3, -1.10) } },
             "noClearance", "spawns.2 (bedside)"),
            ("getting up into the chair", Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0["rise"] = Doc.point(0.19, -0.95) } },
             "noClearance", "seats.0 (desk-chair)"),
            ("door sealed off by a screen", Doc.rental { try $0.addEntry(to: "obstacles", screen) }, "unreachable", "spawns.1 (door)"),
            // The walk starts from the spawn point the plan names, wherever it is in the list.
            ("the room sealed off from the door", Doc.rental {
                try $0.addEntry(to: "obstacles", screen)
                $0["standingSpawn"] = "door"
            }, "unreachable", "spawns.0 (standing)"),
            ("getting up behind the screen", Doc.rental {
                try $0.addEntry(to: "obstacles", screen)
                $0["spawns"] = [Doc.spawn("standing", 0.19, -1.20)]
                try $0.editEntry(of: "seats", at: 0) { $0["rise"] = Doc.point(-1.40, -1.55) }
            }, "unreachable", "seats.0 (desk-chair)"),
            ("window out of reach", Doc.rental { try $0.editEntry(of: "anchors", at: 2) { $0["reach"] = 1.0 } },
             "unreachable", "anchors.2 (window)"),
        ]
        for (name, document, kind, place) in cases {
            try assertRejected(document, kind, at: place, name)
        }
    }

    /// Every number the format has is checked, under the name of the key that holds it.
    func testEveryNumberIsCheckedWhereItIsWritten() throws {
        let paths = Doc.numberPaths(in: Doc.rental)
        XCTAssertEqual(paths.count, 83, "the rented room's numbers, its version aside")
        for path in paths {
            let document = try Doc.replacing(path, with: 1e39, in: Doc.rental)
            XCTAssertEqual(fault(reading: try Doc.data(document), path), .nonFiniteNumber(path), path)
        }
        let coordinates = paths.filter { $0.hasSuffix(".x") || $0.hasSuffix(".y") }
        XCTAssertEqual(coordinates.count, 72, "the rented room's 36 points")
        for path in coordinates {
            for value in [150.0, -100.001] {
                try assertRejected(try Doc.replacing(path, with: value, in: Doc.rental), "outOfRange", at: "\(path): ", path)
            }
        }
    }

    func testEveryObjectInThePlanRefusesAnUnknownKey() throws {
        XCTAssertEqual(fault(reading: try Doc.data(Doc.rental { $0["zz"] = 1 }), "the file"), .unknownKey("zz"))
        let objects = ["boundary.3", "obstacles.0", "obstacles.1.outline.2", "seats.0", "seats.0.position", "seats.0.rise",
                       "spawns.2", "spawns.2.position", "anchors.3", "anchors.3.position"]
        for path in objects {
            let document = try Doc.adding("zz", toObjectAt: path, in: Doc.rental)
            XCTAssertEqual(fault(reading: try Doc.data(document), path), .unknownKey("\(path).zz"), path)
        }
    }

    func testEveryListHoldsAtMostItsLimit() throws {
        let box = Doc.rectangle(west: -2.0, south: 1.0, east: -1.9, north: 1.1)
        let lists: [(String, [String: Any])] = try [
            ("boundary", Doc.rental { $0["boundary"] = self.polygon(corners: 257, around: SIMD2(0, -0.4), radius: 1.6) }),
            ("obstacles", Doc.rental { $0["obstacles"] = (0..<257).map { Doc.obstacle("box-\($0)", box) } }),
            ("obstacles.4.outline", Doc.rental { try $0.editEntry(of: "obstacles", at: 4) {
                $0["outline"] = self.polygon(corners: 257, around: SIMD2(0.19, -0.62), radius: 0.2)
            } }),
            ("seats", Doc.rental {
                $0["seats"] = (0..<257).map { Doc.seat("seat-\($0)", at: Doc.point(0.19, -0.62), rise: Doc.point(0.19, -1.20)) }
            }),
            ("spawns", Doc.rental {
                $0["spawns"] = (0..<257).map { Doc.spawn("spot-\($0)", 0.19, -1.20) }
                $0["standingSpawn"] = "spot-0"
            }),
            ("anchors", Doc.rental { $0["anchors"] = (0..<257).map { Doc.anchor("mark-\($0)", 0.19, -1.20, reach: 1) } }),
        ]
        for (list, document) in lists {
            XCTAssertEqual(try reason(rejecting: document, list), "\(list): 257 entries, more than the 256 a list may hold")
        }
    }

    func testTheEdgesOfEachRangeAreAllowed() throws {
        func room(bodyRadius: Double) -> [String: Any] {
            Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 4, north: 4), spawns: [Doc.spawn("middle", 2, 2)],
                     bodyRadius: bodyRadius)
        }
        XCTAssertEqual(try Doc.plan(room(bodyRadius: 0.15)).bodyRadius, 0.15)
        XCTAssertEqual(try Doc.plan(room(bodyRadius: 0.45)).bodyRadius, 0.45)
        let turned = try Doc.plan(Doc.rental {
            try $0.editEntry(of: "spawns", at: 1) { $0["facingDegrees"] = -360 }
            try $0.editEntry(of: "seats", at: 0) { $0["facingDegrees"] = 360 }
        })
        XCTAssertEqual(turned.spawns[1].facing, 0, accuracy: 1e-6)
        XCTAssertEqual(turned.seats[0].facing, 0, accuracy: 1e-6)
        let farReaching = try Doc.plan(Doc.rental { try $0.editEntry(of: "anchors", at: 2) { $0["reach"] = 3.0 } })
        XCTAssertEqual(farReaching.anchors[2].reach, 3)
        // Just over the smallest room, with nothing in it but where to stand.
        let small = try Doc.plan(Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 2, north: 2.01),
                                          spawns: [Doc.spawn("middle", 1, 1)]))
        XCTAssertEqual(small.boundary.count, 4)
        XCTAssertTrue(small.obstacles.isEmpty)
        // The largest room, as far from the origin as a plan may reach.
        let largest = try Doc.plan(Doc.room(boundary: Doc.rectangle(west: 88, south: -100, east: 100, north: -88),
                                            spawns: [Doc.spawn("middle", 94, -94)]))
        XCTAssertEqual(largest.boundary[1], SIMD2(100, 100))
        // As many corners as a list may hold, and as many as a plan may have in all.
        let round = try Doc.plan(Doc.room(boundary: polygon(corners: 256, around: SIMD2(0, 0), radius: 2),
                                          spawns: [Doc.spawn("middle", 0, 0)]))
        XCTAssertEqual(round.boundary.count, RoomPlan.maximumListLength)
        let ringed = try Doc.plan(Doc.room(boundary: polygon(corners: 128, around: SIMD2(0, 0), radius: 3),
                                           obstacles: [Doc.obstacle("pillar", polygon(corners: 128, around: SIMD2(0, 0), radius: 1))],
                                           spawns: [Doc.spawn("between", 2, 0)]))
        XCTAssertEqual(ringed.boundary.count + ringed.obstacles[0].outline.count, RoomPlan.maximumCorners)
        // A notch from one wall that stops 2 mm short of the other leaves a simple boundary.
        let notched = try Doc.plan(Doc.room(
            boundary: [Doc.point(0, 0), Doc.point(4, 0), Doc.point(4, 4), Doc.point(2.1, 4), Doc.point(2, 0.002),
                       Doc.point(1.9, 4), Doc.point(0, 4)],
            spawns: [Doc.spawn("middle", 1, 2)]))
        XCTAssertEqual(notched.boundary.count, 7)
        // A cupboard flush with one wall of an inner corner, its own corner on the inner corner, and one filling the
        // square inside the inner corner.
        for cupboard in [Doc.rectangle(west: 2, south: 3, east: 3, north: 4), Doc.rectangle(west: 2, south: 2, east: 3, north: 3)] {
            XCTAssertEqual(try Doc.plan(lShapedRoom(with: cupboard)).obstacles.count, 1)
        }
    }

    /// The far corner of a room 2 m by 2.0002 m near the edge of what a plan may reach: its area is summed about its
    /// own first corner, where Floats still tell its 4.0004 m² from 4 m².
    func testTheAreaOfARoomFarFromTheOriginIsMeasuredWhereItIs() throws {
        let plan = try Doc.plan(Doc.room(boundary: Doc.rectangle(west: 97, south: 96.9999, east: 99, north: 99.0001),
                                         spawns: [Doc.spawn("middle", 98, 98)]))
        XCTAssertEqual(plan.boundary.count, 4)
        // The same room a little smaller is refused.
        try assertRejected(Doc.room(boundary: Doc.rectangle(west: 97, south: 97.0001, east: 99, north: 98.9999),
                                    spawns: [Doc.spawn("middle", 98, 98)]), "boundaryTooSmall", at: "boundary", "3.9996 m²")
    }

    /// A room shaped like an L, 6 m along each arm and 3 m wide, whose inner corner is at (3, 3), holding `outline`.
    private func lShapedRoom(with outline: [[String: Any]]) -> [String: Any] {
        Doc.room(boundary: [Doc.point(0, 0), Doc.point(6, 0), Doc.point(6, 3), Doc.point(3, 3), Doc.point(3, 6), Doc.point(0, 6)],
                 obstacles: [Doc.obstacle("cupboard", outline)], spawns: [Doc.spawn("corner", 1, 1)])
    }

    /// An obstacle whose corners all lie inside a room shaped like an L can still cut across its inner corner.
    func testAnObstacleMayNotCutAcrossAnInnerCorner() throws {
        // A side that passes 2 cm outside the inner corner, though its middle is inside.
        try assertRejected(lShapedRoom(with: [Doc.point(1.0, 3.5), Doc.point(3.5, 2.9), Doc.point(1.0, 2.0)]),
                           "outsideBoundary", at: "obstacles.0 (cupboard): side 0 crosses a wall", "a cut corner")
        // A side whose middle is outside.
        try assertRejected(lShapedRoom(with: [Doc.point(2.0, 2.0), Doc.point(2.5, 3.6), Doc.point(3.6, 2.5)]),
                           "outsideBoundary", at: "obstacles.0 (cupboard): side 1 leaves the boundary", "a corner cut deep")
    }

    /// An obstacle whose corners lie inside a room and whose sides cross no wall can still reach outside it, over a
    /// stretch of wall that dips into the room: it then covers a corner of the room or a stretch of one of its walls.
    func testAnObstacleMayNotReachOverAWallThatDipsIntoTheRoom() throws {
        // The north wall dips between corners at (3, 2) and (5, 2) down to a corner at (4, 1).
        let dipped = [Doc.point(0, 0), Doc.point(8, 0), Doc.point(8, 4), Doc.point(6, 4), Doc.point(5, 2), Doc.point(4, 1),
                      Doc.point(3, 2), Doc.point(2, 4), Doc.point(0, 4)]
        func room(holding block: [[String: Any]]) -> [String: Any] {
            Doc.room(boundary: dipped, obstacles: [Doc.obstacle("block", block)], spawns: [Doc.spawn("west", 1, 3)])
        }
        // A block whose top runs along y = 2 through both upper corners of the dip, and outside the room between them.
        try assertRejected(room(holding: Doc.rectangle(west: 2.9, south: 0.5, east: 7.9, north: 2)), "outsideBoundary",
                           at: "obstacles.0 (block): it covers corner 5 of the boundary at (4.0, 1.0)", "a block over the dip")
        // So does one whose bottom passes 2 mm below the dip's lowest corner, which then lies more than
        // `boundaryTolerance` inside it.
        try assertRejected(room(holding: Doc.rectangle(west: 2.9, south: 0.998, east: 7.9, north: 2)), "outsideBoundary",
                           at: "obstacles.0 (block): it covers corner 5 of the boundary at (4.0, 1.0)",
                           "a block 2 mm below the dip")
        // A block over the dip whose bottom runs through its lowest corner, or less than `boundaryTolerance` below it,
        // covers no corner of the room but still lies outside it between the walls of the dip.
        for south in [1.0, 0.9995] {
            try assertRejected(room(holding: Doc.rectangle(west: 2.9, south: south, east: 7.9, north: 2)), "outsideBoundary",
                               at: "obstacles.0 (block): it covers side 4 of the boundary between (5.0, 2.0) and (4.0, 1.0)",
                               "a block over the dip down to y = \(south)")
        }
        // A block that runs from the dip's lowest corner along both its lower walls, past the middle of the right one,
        // and whose long side passes through the dip's corner at (5, 2), covers the triangle of the dip between them
        // with no corner of the room and the middle of no wall inside it. Only the stretch of the right wall between
        // the block's corner on it and the dip's corner lies inside.
        try assertRejected(room(holding: [Doc.point(3.75, 1.25), Doc.point(6.5625, 2.9375), Doc.point(4.75, 1.75), Doc.point(4, 1)]),
                           "outsideBoundary", at: "obstacles.0 (block): it covers side 4 of the boundary between (5.0, 2.0) and (4.75, 1.75)",
                           "a block along the dip's lower walls")
        // Below the dip, and up against its lowest corner, a block is inside the room.
        for north in [0.8, 1.0] {
            XCTAssertNoThrow(try Doc.plan(room(holding: Doc.rectangle(west: 2.9, south: 0.2, east: 7.9, north: north))),
                             "a block up to y = \(north)")
        }
    }

    /// Sides that cross are not a simple outline however shallow the crossing: these cross by less than
    /// `boundaryTolerance`, and every end of each is farther than that from the other side.
    func testSidesThatCrossByLessThanTheToleranceAreNotSimple() throws {
        // Found by measuring random outlines in Doubles, in world ground coordinates.
        let outlines: [[SIMD2<Float>]] = [
            [SIMD2(3.6179876, -0.023189574), SIMD2(0.49242333, 1.3136178), SIMD2(-2.4861007, 3.0513952),
             SIMD2(-2.0737474, 0.15110284), SIMD2(-0.97380924, -0.9781382), SIMD2(-0.59160715, 1.9472377)],
            [SIMD2(28.923176, 76.430214), SIMD2(30.60793, 78.49952), SIMD2(27.43553, 80.39675), SIMD2(27.080252, 76.77479),
             SIMD2(26.169905, 75.09849), SIMD2(29.51636, 77.15721), SIMD2(28.493416, 75.91365)],
        ]
        for (index, outline) in outlines.enumerated() {
            // As the file writes them: Blender's y is the ground's -z.
            let boundary = outline.map { Doc.point(Double($0.x), Double(-$0.y)) }
            try assertRejected(Doc.room(boundary: boundary, spawns: [Doc.spawn("anywhere", 0, 0)]), "notSimplePolygon",
                               at: "boundary: sides ", "outline \(index)")
        }
    }

    func testAPassageIsFoundWhenTheBodyFitsThroughItAndNotOtherwise() throws {
        // Along x, a gap 2 * 0.25 + 0.05 m wide is found wherever the grid falls; a gap the body cannot fit is not.
        for offset in [0.0, 0.005, 0.01, 0.0125, 0.02, 0.025, 0.03, 0.0375, 0.04, 0.049] {
            XCTAssertNoThrow(try Doc.plan(Doc.splitRoom(gap: 1.5...2.05, west: SIMD2(1, 2 + offset))), "\(offset)")
        }
        try assertRejected(Doc.splitRoom(gap: 1.5...1.98), "unreachable", at: "spawns.1 (east)", "a narrow gap")
        // In any other direction, a gap 2 * 0.25 + 1.5 * 0.05 m wide is found wherever the grid falls.
        for degrees in [30.0, 45, 60, 120] {
            for offset in [SIMD2(0.0, 0.0), SIMD2(0.013, 0.031), SIMD2(0.027, 0.004), SIMD2(0.041, 0.022), SIMD2(0.049, 0.049)] {
                XCTAssertNoThrow(try Doc.plan(Doc.splitRoom(gap: 1.5...2.075, west: SIMD2(1, 2) + offset, turnedBy: degrees)),
                                 "\(degrees)°, \(offset)")
            }
            try assertRejected(Doc.splitRoom(gap: 1.5...1.98, turnedBy: degrees), "unreachable", at: "spawns.1 (east)",
                               "a narrow gap turned by \(degrees)°")
        }
        // A doorway the walk check goes through has to let a walking body through: pushed against one side of it, the
        // body has to fit against the other. Centred on the grid, a doorway 0.4 mm narrower than the body is wide
        // would leave it 0.1 mm short of that, and is refused; one 0.2 mm narrower lets it through.
        try assertRejected(Doc.splitRoom(gap: 1.7502...2.2498), "unreachable", at: "spawns.1 (east)", "a doorway that traps")
        XCTAssertNoThrow(try Doc.plan(Doc.splitRoom(gap: 1.7501...2.2499)))
        // A corner that pokes into the passage between two grid positions, each with room enough, pinches it to
        // 0.4991 m, and no body gets past it: not on to the far side, nor the last few centimetres to a spawn point
        // just past the pinch.
        func pinched(beyond spawn: [String: Any]) -> [String: Any] {
            Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 6, north: 4),
                     obstacles: [Doc.obstacle("block", Doc.rectangle(west: 2.5, south: 0, east: 3.5, north: 1.7501)),
                                 Doc.obstacle("wedge", [Doc.point(3.025, 2.2492), Doc.point(3.55, 4), Doc.point(2.5, 4)])],
                     spawns: [Doc.spawn("west", 1, 2), spawn])
        }
        try assertRejected(pinched(beyond: Doc.spawn("east", 5, 2)), "unreachable", at: "spawns.1 (east)",
                           "a pinch between grid positions")
        try assertRejected(pinched(beyond: Doc.spawn("past-the-pinch", 3.06, 2)), "unreachable", at: "spawns.1 (past-the-pinch)",
                           "a spawn point just past a pinch")
        // A wall 2 cm thick, far thinner than a step of the walk check, still keeps it out, wound either way round.
        let partition = Doc.rectangle(west: 2.99, south: 0, east: 3.01, north: 4)
        for outline in [partition, Array(partition.reversed())] {
            try assertRejected(Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 6, north: 4),
                                        obstacles: [Doc.obstacle("partition", outline)],
                                        spawns: [Doc.spawn("west", 1, 2), Doc.spawn("east", 5, 2)], bodyRadius: 0.15),
                               "unreachable", at: "spawns.1 (east)", "a thin partition")
        }
    }

    /// A place tucked into a corner sharper than a right angle, where a body walking in settles against both walls, is
    /// reached: the last step to it may start from any position the walk came to within the body's standing room of it.
    func testAPlaceTuckedIntoASharpCornerIsReached() throws {
        // A corner of 45° at the origin, and a spawn point within a tenth of a millimetre of its deepest place, a body
        // radius from both walls, wherever the walk's grid falls.
        for start in [SIMD2(10.0, 1.5), SIMD2(10.0, 1.52), SIMD2(10.02, 1.5), SIMD2(10.03, 1.53)] {
            let plan = try Doc.plan(Doc.room(
                boundary: [Doc.point(0, 0), Doc.point(12, 0), Doc.point(12, 3), Doc.point(3, 3)],
                spawns: [Doc.spawn("inside", start.x, start.y), Doc.spawn("deep", 0.6036, 0.25)]))
            XCTAssertEqual(plan.spawns.map(\.name.rawValue), ["inside", "deep"], "\(start)")
        }
    }

    /// A place in a right-angled corner is reached when the only grid position with room beside it lies diagonally
    /// beyond it.
    func testAPlaceWithRoomOnlyAtADiagonalGridPositionIsReached() throws {
        // The grid runs through (2.045, 2.045), so its positions nearest the corner lie 0.245 m and 0.295 m from each
        // wall, and the spawn point, 0.2505 m from both, is 6.3 cm from the nearest that has room.
        let corner = try Doc.plan(Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 4, north: 4),
                                           spawns: [Doc.spawn("middle", 2.045, 2.045), Doc.spawn("corner", 0.2505, 0.2505)]))
        XCTAssertEqual(corner.spawns.map(\.name.rawValue), ["middle", "corner"])
    }

    /// A room 4 m square, Blender x and y 0...4, with the standing spawn in its middle and `anchors`. The walk's grid
    /// runs through the spawn point, so the floor a body walks on ends at grid positions 0.25 m from each wall.
    private func squareRoom(anchors: [[String: Any]]) -> [String: Any] {
        var document = Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 4, north: 4),
                                spawns: [Doc.spawn("middle", 2, 2)])
        document["anchors"] = anchors
        return document
    }

    /// An anchor's reach is measured straight from it, also diagonally: the walk check looks among the grid positions
    /// round the anchor, and of those only the ones within its reach count.
    func testAnAnchorsReachIsMeasuredStraightFromIt() throws {
        // The floor's corner nearest (4.5, 4.5) is 0.75 m from it along each axis and 1.0607 m from it in a straight line.
        XCTAssertEqual(try Doc.plan(squareRoom(anchors: [Doc.anchor("lamp", 4.5, 4.5, reach: 1.07)])).anchors.map(\.reach),
                       [1.07])
        try assertRejected(squareRoom(anchors: [Doc.anchor("lamp", 4.5, 4.5, reach: 1.05)]), "unreachable",
                           at: "anchors.0 (lamp)", "within reach only along the axes")
    }

    /// A reach that ends exactly on a grid position of the floor reaches it, along either axis and from either side.
    func testAnAnchorExactlyItsReachFromTheFloorIsReached() throws {
        // Each anchor lies 1 m beyond the floor's last grid position, which is 0.25 m from a wall, along one axis.
        let anchors = [Doc.anchor("east", 4.75, 2, reach: 1), Doc.anchor("west", -0.75, 2, reach: 1),
                       Doc.anchor("north", 2, 4.75, reach: 1), Doc.anchor("south", 2, -0.75, reach: 1)]
        XCTAssertEqual(try Doc.plan(squareRoom(anchors: anchors)).anchors.map(\.reach), [1, 1, 1, 1])
        // A tenth of a millimetre less, and each is out of reach.
        for index in anchors.indices {
            var shorter = anchors
            shorter[index]["reach"] = 0.9999
            try assertRejected(squareRoom(anchors: shorter), "unreachable", at: "anchors.\(index) ", "anchor \(index) short")
        }
    }

    /// An anchor beyond the reach of every position the walk came to is reported, also by a corner of the walk's grid,
    /// where the lookup goes through every position of the square round the anchor, the grid's own corner included.
    func testAnAnchorOutOfReachByACornerOfTheGridIsReported() throws {
        // Each corner of the room is a corner of the grid. The floor ends 0.354 m from it, beyond a reach of 0.1 m.
        for (name, x, y) in [("south-west", 0.0, 0.0), ("south-east", 4.0, 0.0), ("north-east", 4.0, 4.0), ("north-west", 0.0, 4.0)] {
            try assertRejected(squareRoom(anchors: [Doc.anchor(name, x, y, reach: 0.1)]), "unreachable",
                               at: "anchors.0 (\(name))", "an anchor in the \(name) corner")
        }
    }

    /// An anchor whose reach lies wholly off the walk's grid, on any side of the room, is out of reach.
    func testAnAnchorFarOutsideTheRoomIsOutOfReach() throws {
        for (name, x, y) in [("far-east", 20.0, 2.0), ("far-west", -16.0, 2.0), ("far-north", 2.0, 20.0), ("far-south", 2.0, -16.0)] {
            try assertRejected(squareRoom(anchors: [Doc.anchor(name, x, y, reach: 1)]), "unreachable",
                               at: "anchors.0 (\(name))", "an anchor \(name) of the room")
        }
    }

    /// The standing spawn point is where the walk starts, so it is reached even where no grid position a step away
    /// has room for the body.
    func testAStandingSpawnWithNoRoomAStepAwayIsReached() throws {
        // A pocket 0.51 m square walled in by four blocks: the body fits at its middle and nowhere a grid step away.
        let walls = [Doc.obstacle("west", Doc.rectangle(west: 0.5, south: 0.5, east: 1.0, north: 2.01)),
                     Doc.obstacle("east", Doc.rectangle(west: 1.51, south: 0.5, east: 2.01, north: 2.01)),
                     Doc.obstacle("south", Doc.rectangle(west: 1.0, south: 0.5, east: 1.51, north: 1.0)),
                     Doc.obstacle("north", Doc.rectangle(west: 1.0, south: 1.51, east: 1.51, north: 2.01))]
        let plan = try Doc.plan(Doc.room(boundary: Doc.rectangle(west: 0, south: 0, east: 3, north: 3), obstacles: walls,
                                         spawns: [Doc.spawn("pocket", 1.255, 1.255)]))
        XCTAssertEqual(plan.spawns.map(\.name.rawValue), ["pocket"])
        XCTAssertTrue(plan.isWalkable(SIMD2(1.255, -1.255)), "the pocket's middle")
        for step in [SIMD2<Float>(0.05, 0), SIMD2(-0.05, 0), SIMD2(0, 0.05), SIMD2(0, -0.05)] {
            XCTAssertFalse(plan.isWalkable(SIMD2(1.255, -1.255) + step), "a grid step \(step) from the pocket's middle")
        }
    }

    // MARK: - Messages

    /// A value in a message is shown with every digit it needs, so that a value just outside a range is never shown
    /// as the bound it misses; and a place is shown as the plan file writes it, in Blender's coordinates.
    func testAMessageNeverContradictsItsOwnRange() throws {
        let exact: [(String, [String: Any], String)] = try [
            ("a body a hundredth of a millimetre too thin", Doc.rental { $0["bodyRadius"] = 0.14999 },
             "bodyRadius: 0.14999 m is outside 0.15...0.45 m"),
            ("a body a hundredth of a millimetre too wide", Doc.rental { $0["bodyRadius"] = 0.45001 },
             "bodyRadius: 0.45001 m is outside 0.15...0.45 m"),
            ("a spawn point 0.4 mm beyond the coordinates a plan may use",
             Doc.rental { try $0.editEntry(of: "spawns", at: 0) { $0["position"] = Doc.point(100.0004, -1.20) } },
             "spawns.0.position.x: 100.0004 m lies more than 100.0 m from the origin"),
            ("a facing beyond a whole turn by a ten-thousandth of a degree",
             Doc.rental { try $0.editEntry(of: "seats", at: 0) { $0["facingDegrees"] = 360.0001 } },
             "seats.0 (desk-chair).facingDegrees: 360.0001° is not within -360.0...360.0°"),
            ("an anchor reached from a tenth of a millimetre too far",
             Doc.rental { try $0.editEntry(of: "anchors", at: 2) { $0["reach"] = 3.0001 } },
             "anchors.2 (window).reach: 3.0001 m is more than the 3.0 m an anchor may be acted on from"),
        ]
        for (name, document, expected) in exact {
            XCTAssertEqual(try reason(rejecting: document, name), expected, name)
        }

        /// The numbers that stand alone between spaces in `reason`.
        func numbers(in reason: String) -> [Float] { reason.split(separator: " ").compactMap { Float(String($0)) } }
        // Measured sizes and clearances are shown to as many digits as tell them from their bound.
        let wide = try reason(rejecting: Doc.rental {
            $0["boundary"] = Doc.rectangle(west: -6.0002, south: -2.10, east: 6.0002, north: 1.37)
        }, "a room 0.4 mm too wide")
        XCTAssertTrue(wide.hasPrefix("boundary: it spans 12.0004 by "), wide)
        XCTAssertGreaterThan(try XCTUnwrap(numbers(in: wide).first), RoomPlan.maximumExtent, wide)
        let close = try reason(rejecting: Doc.rental {
            try $0.editEntry(of: "spawns", at: 1) { $0["position"] = Doc.point(-1.40, -2.10 + 0.24987) }
        }, "a spawn point a hundredth of a millimetre too near the back wall")
        let shown = numbers(in: close)
        XCTAssertEqual(shown.count, 2, close)
        XCTAssertLessThan(try XCTUnwrap(shown.first), try XCTUnwrap(shown.last), "the room shown is less than the room needed: \(close)")

        // Places in the plan's own coordinates: the door spawn point is 1.95 m south of the window's y = 0, as written.
        let door = try reason(rejecting: Doc.rental {
            try $0.editEntry(of: "spawns", at: 1) { $0["position"] = Doc.point(-1.40, -1.95) }
        }, "a spawn point against the back wall")
        XCTAssertTrue(door.hasPrefix("spawns.1 (door) at (-1.4, -1.95): a wall or obstacle is "), door)
    }

    // MARK: - Limits

    /// The constants the format and the walking rules are written against.
    func testThePlanKeepsItsPublishedLimits() {
        XCTAssertEqual(RoomPlan.format, "dfc.room-plan")
        XCTAssertEqual(RoomPlan.version, 1)
        XCTAssertEqual(RoomPlan.maximumFileSize, 1 << 20)
        XCTAssertEqual(RoomPlan.bodyRadiusRange, 0.15...0.45)
        XCTAssertEqual(RoomPlan.minimumArea, 4)
        XCTAssertEqual(RoomPlan.maximumExtent, 12)
        XCTAssertEqual(RoomPlan.maximumCoordinate, 100)
        XCTAssertEqual(RoomPlan.maximumListLength, 256)
        XCTAssertEqual(RoomPlan.maximumCorners, 256)
        XCTAssertEqual(RoomPlan.maximumReach, 3)
        XCTAssertEqual(RoomPlan.gridStep, 0.05)
        XCTAssertEqual(RoomPlan.pushRounds, 4)
        XCTAssertEqual(RoomPlan.contactTolerance, 0.0005)
        XCTAssertEqual(RoomPlan.boundaryTolerance, 0.001)
        XCTAssertEqual(RoomPlan.longestMove, 400)
        XCTAssertEqual(RoomPlan.floorHeight, 0)
        // The walk check's last step is as long as the standing room of the thinnest body, and every place lies within
        // a grid cell's diagonal of the grid positions round it: the step has to reach that far.
        XCTAssertGreaterThan(RoomPlan.bodyRadiusRange.lowerBound - RoomPlan.contactTolerance / 4,
                             RoomPlan.gridStep * Float(2).squareRoot())
    }

    /// A plan at every limit at once reads: a room as wide and as deep as a plan may span, against the edge of the
    /// coordinates a plan may use, with as many corners as a plan may have; as many spawn points, seats and anchors
    /// as a list may hold, every anchor acted on from as far as a plan allows and every facing turned as far as it
    /// may be; and the thinnest body, which leaves the walk check the most ground to cover.
    func testAPlanAtEveryLimitAtOnceReads() throws {
        // Plan coordinates from `low` to `high` along both axes.
        let low = 100 - 12.0, high = 100.0
        // Walls with 48 corners to a side, a quarter of a metre apart: 192 corners.
        let side = (0..<48).map { 0.25 * Double($0) }
        let boundary = side.map { Doc.point(low + $0, low) } + side.map { Doc.point(high, low + $0) }
            + side.map { Doc.point(high - $0, high) } + side.map { Doc.point(low, high - $0) }
        // Sixteen places to a row, 0.75 m apart, and between every fourth two of them a pillar 0.2 m square: 64 corners.
        let lattice = (0..<16).map { low + 0.4 + 0.75 * Double($0) }
        let between = [1, 5, 9, 13].map { (lattice[$0] + lattice[$0 + 1]) / 2 }
        let pillars = between.flatMap { x in
            between.map { y in
                Doc.obstacle("pillar-\(Int(x * 100))-\(Int(y * 100))",
                             Doc.rectangle(west: x - 0.1, south: y - 0.1, east: x + 0.1, north: y + 0.1))
            }
        }
        let places = lattice.flatMap { y in lattice.map { x in Doc.point(x, y) } }
        let turned = places.indices.map { $0 % 2 == 0 ? 360.0 : -360.0 }
        var document = Doc.room(boundary: boundary, obstacles: pillars,
                                spawns: places.indices.map { index in
                                    ["name": "spawn-\(index)", "position": places[index], "facingDegrees": turned[index]]
                                },
                                bodyRadius: 0.15)
        document["seats"] = places.indices.map { index in
            Doc.seat("seat-\(index)", at: Doc.point(between[index % 4], between[index / 4 % 4]),
                     facingDegrees: -turned[index], rise: places[index])
        }
        document["anchors"] = places.indices.map { index in
            ["name": "anchor-\(index)", "position": Doc.point(low + 0.05 * Double(index % 240), high), "reach": 3.0]
        }

        let plan = try Doc.plan(document)
        XCTAssertEqual(plan.boundary.count + plan.obstacles.reduce(0) { $0 + $1.outline.count }, RoomPlan.maximumCorners)
        XCTAssertEqual([plan.spawns.count, plan.seats.count, plan.anchors.count],
                       Array(repeating: RoomPlan.maximumListLength, count: 3))
        let xs = plan.boundary.map(\.x), zs = plan.boundary.map(\.y)
        XCTAssertEqual(try XCTUnwrap(xs.max()) - XCTUnwrap(xs.min()), RoomPlan.maximumExtent)
        XCTAssertEqual(try XCTUnwrap(zs.max()) - XCTUnwrap(zs.min()), RoomPlan.maximumExtent)
        XCTAssertEqual(xs.max(), RoomPlan.maximumCoordinate)
        XCTAssertEqual(Set(plan.anchors.map(\.reach)), [RoomPlan.maximumReach])
        XCTAssertEqual(plan.bodyRadius, RoomPlan.bodyRadiusRange.lowerBound)
    }
}
