import Foundation
import simd

/// Why a room plan cannot be used. Past the reading of the file, every case says where the problem is and what is
/// wrong there, so that the plan can be put right in Blender from the message alone.
public enum RoomPlanFault: Error, Equatable, Sendable {
    /// The data is not a JSON object Foundation can read. Foundation also reports this way, without saying which key
    /// held it, a number a Double cannot hold: too large, such as 1e400, or too small, such as 1e-400.
    case notJSON
    case unsupportedFormat(String)
    /// A version of the format this build does not know.
    case unsupportedVersion(Int)
    /// A key the format does not define, as a dotted path.
    case unknownKey(String)
    /// A value that is missing, null or of the wrong type, or a name that is not a `ContentID`.
    case invalidValue(String)
    /// A number that is no longer finite at the precision the game works in, as a dotted path.
    case nonFiniteNumber(String)
    /// The size of the file, a number, the length of a list or the count of all corners, outside the range its rule
    /// allows.
    case outOfRange(String)
    /// A name already given to something else in the same list.
    case duplicateName(String)
    /// A name that refers to nothing in the plan.
    case unknownName(String)
    /// A body radius outside `RoomPlan.bodyRadiusRange`.
    case bodyRadiusOutOfRange(String)
    /// An outline with fewer than three corners, a corner given twice in a row, a side no longer than
    /// `RoomPlan.boundaryTolerance`, sides that fold back onto each other, or sides that touch or cross.
    case notSimplePolygon(String)
    /// A boundary that runs clockwise seen from above.
    case clockwiseBoundary(String)
    /// A boundary that encloses no more than `RoomPlan.minimumArea`.
    case boundaryTooSmall(String)
    /// A boundary wider or deeper than `RoomPlan.maximumExtent`.
    case boundaryTooLarge(String)
    /// An obstacle or a seat that is not inside the boundary.
    case outsideBoundary(String)
    /// A spawn point, or the place a seat is left from, where the body does not fit.
    case noClearance(String)
    /// A spawn point, a seat or an anchor's reach that a body walking from the standing spawn never comes to.
    case unreachable(String)
}

/// A spawn point asked for by a name the plan gives none.
public enum SpawnPointFault: Error, Equatable, Sendable {
    /// No spawn point of the plan has this name.
    case unknown(ContentID)
}

/// The floor of a room walked in first person: its walls, the furniture in the way, and the named places where a
/// scene puts the body or lets it act.
///
/// A plan is ground to walk on and nothing more. It has no saved form: where a scene in the room resumes comes from
/// the story's save point, which names the spawn point it starts from (`spawn(named:)`), not from a position kept in
/// the save. How high the eye is, standing or seated, is the first-person rig's to say (`FirstPersonRig.eyeHeight(of:)`).
///
/// ## Coordinates
///
/// A plan is drawn in Blender's plan view: x to the east, y towards the window, z up, in metres. The rooms reach the
/// game as USD with y up: `rental.py` in `Docs/Art/Interface/RentalRoom/Blender` saves the room through `save_set` in
/// `workshop.py`, whose `export_usdz` in `actor.py` exports with forward -Z and up Y. That sets a quarter turn about x
/// on the `/Stage` root prim, and `RainSet` in `Sources/DivineFavoredCoupleApp/Rendering/RainStage/RainStageSet.swift`
/// reads the room's camera and anchor nodes through that prim with `simdWorldPosition`. A Blender point (x, y, z) is
/// therefore the world point (x, z, -y): the seated eye `HeldEye`, authored at (0.193, -0.619, 1.377), loads at
/// (0.193, 1.377, 0.619).
///
/// The file keeps Blender's values, so that an exporter writes them as they are. Everything this type returns is in
/// the world ground coordinates of `WalkableSurface`: (world x, world z) = (x, -y). A facing is the yaw of
/// `SurfacePlacement`: 0 looks along -z, which is Blender's +y, towards the window, and a positive yaw turns towards
/// +x, the east. The file gives it as `facingDegrees`, the way Blender turns an object about z: counter-clockwise seen
/// from above, starting from +y, within -360...360. An exporter writes `degrees(rotation_euler.z)` of an empty whose
/// +Y axis points where the body faces, and the yaw is its negative: -90 faces east.
///
/// ## The file
///
/// `{"format": "dfc.room-plan", "version": 1, ...}`, of no more than `maximumFileSize` bytes, where every key is
/// required and a point is `{"x", "y"}`:
///
/// - `bodyRadius`: metres from the centre of the body to its side.
/// - `boundary`: the inner faces of the walls, corner by corner, counter-clockwise seen from above.
/// - `obstacles`: `[{"name", "outline": [point]}]`, the furniture a body walks round.
/// - `seats`: `[{"name", "position": point, "facingDegrees", "rise": point}]`: where the seated body is, the way
///   it faces, and where it stands to sit down and after getting up.
/// - `spawns`: `[{"name", "position": point, "facingDegrees"}]`: places a scene puts a standing body.
/// - `standingSpawn`: the name of the spawn point where the player first stands up in the room.
/// - `anchors`: `[{"name", "position": point, "reach"}]`: points acted on from within `reach` metres.
///
/// Names follow `ContentID` and are unique within their list. Doors are not part of version 1: an entrance is an
/// anchor the player acts on, and going through it is a scripted shot, so no door leaf stands in the way.
///
/// Foundation reads the JSON before a plan sees it, which leaves two faults that a plan cannot name: of a key given
/// twice in one object, the first value is read and the second is never seen; and a number a Double cannot hold, too
/// large or too small, is refused as `notJSON` without its key. A number a Double holds but a Float cannot is refused
/// under its own key when it is too large, and read as the nearest Float, which may be zero, when it is too small.
///
/// ## Checks
///
/// A plan that loads has been checked whole: the file is no larger than `maximumFileSize`; no list is longer than
/// `maximumListLength` and the boundary and the obstacles have no more than `maximumCorners` corners in all; every
/// number is finite as a Float and every coordinate within `maximumCoordinate` of zero; the boundary is a simple
/// counter-clockwise polygon no wider or deeper than `maximumExtent` and of more than `minimumArea`; every obstacle is
/// a simple polygon inside it that covers none of its corners and no stretch of its walls; the body radius is within
/// `bodyRadiusRange`; every seat is inside the boundary and every anchor's reach is more than nothing and no more than
/// `maximumReach`; the body has standing room at every spawn point and at every seat's `rise`; and a body walking from
/// the standing spawn comes to every spawn point, to every seat's `rise` and into every anchor's reach.
///
/// The walk check walks a body in straight steps of `gridStep` along x and z, keeping its standing room all along
/// every step, and from any position it came to within the body's standing room of a spawn point or a rise in one
/// straight step to that place. For every radius `bodyRadiusRange` allows, that is farther than a grid cell's
/// diagonal, so the last step reaches every place from the grid positions round it, and also places tucked into
/// corners sharper than a right angle, where the grid positions nearest have no room.
/// Standing room here is the body radius less a quarter of `contactTolerance`, so that wherever the check walks, a
/// body moving there with `resolveMove` fits with room to spare. It finds every passage between parallel walls that
/// is at least `2 * bodyRadius + gridStep` wide and runs along x or z, and every one at least
/// `2 * bodyRadius + 1.5 * gridStep` wide in any direction. A narrower passage that a body could still squeeze
/// through may be reported unreachable, depending on where the grid falls.
public struct RoomPlan: Equatable, Sendable {
    /// Furniture or anything else standing on the floor that a body walks round.
    public struct Obstacle: Equatable, Sendable {
        public let name: ContentID
        /// The corners in order.
        public let outline: [SIMD2<Float>]
    }

    /// A place to sit.
    public struct Seat: Equatable, Sendable {
        public let name: ContentID
        /// The floor point under the seated eye. It lies inside the boundary, usually within the outline of the
        /// furniture sat on, where a standing body does not fit.
        public let position: SIMD2<Float>
        /// The yaw the seated view faces.
        public let facing: Float
        /// Where the body stands to sit down and after getting up: a place it fits and can walk to.
        public let rise: SIMD2<Float>
    }

    /// A named place where a scene puts a standing body.
    public struct Spawn: Equatable, Sendable {
        public let name: ContentID
        public let position: SIMD2<Float>
        public let facing: Float

        /// The body standing here: its soles on the floor at `position`, facing `facing`.
        public var placement: SurfacePlacement {
            SurfacePlacement(position: SIMD3(position.x, RoomPlan.floorHeight, position.y), facing: facing)
        }
    }

    /// A point the player acts on from within `reach` of it.
    public struct Anchor: Equatable, Sendable {
        public let name: ContentID
        public let position: SIMD2<Float>
        /// Metres from `position` within which the body can act on it.
        public let reach: Float
    }

    public static let format = "dfc.room-plan"
    public static let version = 1
    /// Bytes a plan file may have: several times what a plan at every other limit takes written out plainly. A file
    /// beyond it is refused before it is read.
    public static let maximumFileSize = 1 << 20
    public static let bodyRadiusRange: ClosedRange<Float> = 0.15...0.45
    /// Square metres the boundary encloses, which it has to exceed.
    public static let minimumArea: Float = 4
    /// Metres the boundary may span along either axis. The rented room spans 4.15 by 3.47 m; the limit keeps the walk
    /// check's grid within 242 positions a side.
    public static let maximumExtent: Float = 12
    /// Metres a point may lie from the origin of its Blender scene along either axis. Within it a Float still tells
    /// apart positions a hundredth of a millimetre apart.
    public static let maximumCoordinate: Float = 100
    /// Entries a list in the file may hold, the corners of one outline included.
    public static let maximumListLength = 256
    /// Corners the boundary and the obstacles may have in all. Every move and every position the walk check tries
    /// measures the body's room against each side, so this bounds the work of both.
    public static let maximumCorners = 256
    /// Metres from an anchor the farthest it may be acted on from. The rented room's farthest is the window's 1.8 m;
    /// the limit refuses a reach written in centimetres instead of letting it reach the whole room.
    public static let maximumReach: Float = 3
    /// Metres between neighbouring positions of the walk check.
    public static let gridStep: Float = 0.05
    /// How many times, after each piece of a move, the body is pushed out of every edge it overlaps.
    public static let pushRounds = 4
    /// Metres a body that has finished a move may overlap an edge: a push leaves it at the body radius only to
    /// rounding. The checks made when a plan is read allow a quarter of it, so that a body pushed against one side of
    /// the narrowest place they accept still fits against the other, with a quarter of a millimetre to spare.
    public static let contactTolerance: Float = 0.0005
    /// Metres from the boundary that still count as on it. Sides of one outline that come this close count as
    /// touching, and every side has to be longer.
    public static let boundaryTolerance: Float = 0.001
    /// The longest displacement a move takes, in metres; a longer one is shortened to it. It is more than twenty times
    /// the diagonal of the largest room a plan can describe, so the body meets the walls long before.
    public static let longestMove: Float = 400
    /// The height of the floor.
    public static let floorHeight: Float = 0
    /// Degrees a facing may turn either way from the window.
    private static let facingLimit: Float = 360

    public let bodyRadius: Float
    /// The inner faces of the walls, counter-clockwise seen from above.
    public let boundary: [SIMD2<Float>]
    public let obstacles: [Obstacle]
    public let seats: [Seat]
    public let spawns: [Spawn]
    /// The spawn point where the player first stands up in the room, which the walk check starts from.
    public let standingSpawn: ContentID
    public let anchors: [Anchor]
    /// Every side of the boundary and of every obstacle: what a body is kept clear of.
    private let edges: [Edge]

    /// Reads a plan from its JSON file and checks it whole. Nothing is taken from a plan that is wrong in any part.
    public init(json data: Data) throws(RoomPlanFault) {
        // Judged before a byte is read, so that a file far beyond every other limit costs nothing to refuse.
        guard data.count <= Self.maximumFileSize else {
            throw .outOfRange("the file is \(data.count) bytes, more than the \(Self.maximumFileSize) a plan may have")
        }
        let file: PlanFile
        do {
            file = try StrictJSON.decode(PlanFile.self, from: data, format: Self.format, version: Self.version)
        } catch {
            switch error {
            case .notJSON: throw .notJSON
            case .unsupportedFormat(let found): throw .unsupportedFormat(found)
            case .unsupportedVersion(let found): throw .unsupportedVersion(found)
            case .unknownKey(let path): throw .unknownKey(path)
            case .invalidValue(let path): throw .invalidValue("\(path): missing, null, of the wrong type or not allowed")
            }
        }
        try self.init(file)
    }

    /// Every number comes out of the file through `PlanNumber`, which refuses one no Float can hold under its own key
    /// before any rule sees it, and every point through `PlanFile.Point.ground()`, which also refuses one too far from
    /// the origin.
    private init(_ file: PlanFile) throws(RoomPlanFault) {
        // The lengths of the lists first, since every later check goes through them.
        for (path, count) in file.lists where count > Self.maximumListLength {
            throw .outOfRange("\(path): \(count) entries, more than the \(Self.maximumListLength) a list may hold")
        }
        let corners = file.boundary.count + file.obstacles.reduce(0) { $0 + $1.outline.count }
        guard corners <= Self.maximumCorners else {
            throw .outOfRange("boundary and obstacles: \(corners) corners in all, more than the \(Self.maximumCorners) "
                              + "a plan may have")
        }
        try Self.requireUniqueNames(file)
        guard let standingIndex = file.spawns.firstIndex(where: { $0.name == file.standingSpawn }) else {
            throw .unknownName("standingSpawn: no spawn point is called \(file.standingSpawn)")
        }

        let radius = try file.bodyRadius.float()
        guard Self.bodyRadiusRange.contains(radius) else {
            throw .bodyRadiusOutOfRange("bodyRadius: \(shown(radius)) m is outside \(shown(Self.bodyRadiusRange.lowerBound))"
                                        + "...\(shown(Self.bodyRadiusRange.upperBound)) m")
        }

        let boundary = try file.boundary.ground()
        try Self.requireRoom(boundary)
        var obstacles: [Obstacle] = []
        for (index, entry) in file.obstacles.enumerated() {
            let obstacle = Obstacle(name: entry.name, outline: try entry.outline.ground())
            let place = "obstacles.\(index) (\(obstacle.name))"
            if let problem = simplicityProblem(of: obstacle.outline) { throw .notSimplePolygon("\(place): \(problem)") }
            if let problem = outsideProblem(of: obstacle.outline, in: boundary) { throw .outsideBoundary("\(place): \(problem)") }
            obstacles.append(obstacle)
        }
        var seats: [Seat] = []
        for (index, entry) in file.seats.enumerated() {
            let place = "seats.\(index) (\(entry.name))"
            let position = try entry.position.ground()
            guard encloses(boundary, position) else {
                throw .outsideBoundary("\(place): the seat at \(shownInPlan(position)) is not inside the boundary")
            }
            seats.append(Seat(name: entry.name, position: position, facing: try Self.facing(entry.facingDegrees, of: place),
                              rise: try entry.rise.ground()))
        }
        var spawns: [Spawn] = []
        for (index, entry) in file.spawns.enumerated() {
            let facing = try Self.facing(entry.facingDegrees, of: "spawns.\(index) (\(entry.name))")
            spawns.append(Spawn(name: entry.name, position: try entry.position.ground(), facing: facing))
        }
        var anchors: [Anchor] = []
        for (index, entry) in file.anchors.enumerated() {
            let place = "anchors.\(index) (\(entry.name)).reach"
            let reach = try entry.reach.float()
            guard reach > 0 else { throw .outOfRange("\(place): an anchor has to be reachable from somewhere") }
            guard reach <= Self.maximumReach else {
                throw .outOfRange("\(place): \(shown(reach)) m is more than the \(shown(Self.maximumReach)) m an anchor "
                                  + "may be acted on from")
            }
            anchors.append(Anchor(name: entry.name, position: try entry.position.ground(), reach: reach))
        }

        bodyRadius = radius
        self.boundary = boundary
        self.obstacles = obstacles
        self.seats = seats
        self.spawns = spawns
        standingSpawn = file.standingSpawn
        self.anchors = anchors
        edges = ([boundary] + obstacles.map(\.outline)).flatMap { outline in
            sides(of: outline).map { Edge(start: $0.0, end: $0.1) }
        }

        let room = try requireStandingRoom()
        try requireWalkable(from: standingIndex, room: room)
    }

    /// The spawn point called `name`. A scene in the room starts the body at one: the story's save point names it.
    public func spawn(named name: ContentID) throws(SpawnPointFault) -> Spawn {
        guard let spawn = spawns.first(where: { $0.name == name }) else { throw .unknown(name) }
        return spawn
    }

    // MARK: - Checks

    private static func requireUniqueNames(_ file: PlanFile) throws(RoomPlanFault) {
        let lists: [(String, [ContentID])] = [
            ("obstacles", file.obstacles.map(\.name)), ("seats", file.seats.map(\.name)),
            ("spawns", file.spawns.map(\.name)), ("anchors", file.anchors.map(\.name)),
        ]
        for (list, names) in lists {
            var seen = Set<ContentID>()
            for (index, name) in names.enumerated() where !seen.insert(name).inserted {
                throw .duplicateName("\(list).\(index).name: \(name) is already the name of an earlier entry")
            }
        }
    }

    /// The rules for the boundary alone.
    private static func requireRoom(_ boundary: [SIMD2<Float>]) throws(RoomPlanFault) {
        if let problem = simplicityProblem(of: boundary) { throw .notSimplePolygon("boundary: \(problem)") }
        let box = bounds(of: boundary)
        let span = box.high - box.low
        guard span.x <= maximumExtent, span.y <= maximumExtent else {
            throw .boundaryTooLarge("boundary: it spans \(shown(span.x)) by \(shown(span.y)) m, more than "
                                    + "\(shown(maximumExtent)) m")
        }
        let area = areaSeenFromAbove(boundary)
        guard area > 0 else {
            throw .clockwiseBoundary("boundary: its corners run clockwise seen from above; list them counter-clockwise")
        }
        guard area > minimumArea else {
            throw .boundaryTooSmall("boundary: it encloses \(shown(area)) m², which has to be more than "
                                    + "\(shown(minimumArea)) m²")
        }
    }

    /// A facing in the file, in degrees counter-clockwise from Blender's +y, as a yaw within -π...π.
    private static func facing(_ number: PlanNumber, of place: String) throws(RoomPlanFault) -> Float {
        let degrees = try number.float()
        guard abs(degrees) <= facingLimit else {
            throw .outOfRange("\(place).facingDegrees: \(shown(degrees))° is not within -\(shown(facingLimit))"
                              + "...\(shown(facingLimit))°")
        }
        return wrappedAngle(Float(-Double(degrees) * .pi / 180))
    }

    /// The standing room at each spawn point and at each seat's rise, in the plan's order.
    private struct PlacesRoom {
        var spawns: [Float] = []
        var rises: [Float] = []
    }

    /// Requires standing room at every spawn point and at every seat's rise, and says how much each has.
    private func requireStandingRoom() throws(RoomPlanFault) -> PlacesRoom {
        var room = PlacesRoom()
        for (index, spawn) in spawns.enumerated() {
            guard let found = standingRoom(at: spawn.position) else {
                throw .noClearance("spawns.\(index) (\(spawn.name)) at \(shownInPlan(spawn.position)): "
                                   + describe(standing(at: spawn.position)))
            }
            room.spawns.append(found)
        }
        for (index, seat) in seats.enumerated() {
            guard let found = standingRoom(at: seat.rise) else {
                throw .noClearance("seats.\(index) (\(seat.name)), rise at \(shownInPlan(seat.rise)): "
                                   + describe(standing(at: seat.rise)))
            }
            room.rises.append(found)
        }
        return room
    }

    /// Walks from the spawn point at `standingIndex` and requires the walk to come to every place the plan names.
    private func requireWalkable(from standingIndex: Int, room: PlacesRoom) throws(RoomPlanFault) {
        let grid = walk(from: spawns[standingIndex].position, room: room.spawns[standingIndex])
        // Every place lies within a cell's diagonal of the grid positions round it. Deep in a corner sharper than a
        // right angle those may all lack room while one farther out along the corner has it, and a body walks in from
        // there: so the last step may start from as far as the body's standing room. That is farther than the
        // diagonal for every radius `bodyRadiusRange` allows (`RoomPlanTests` holds the two to that), and still less
        // than twice the standing room, which `keepsRoom` requires.
        let lastStep = requiredRoom
        func comesTo(_ place: SIMD2<Float>, room placeRoom: Float) -> Bool {
            grid.reached(within: lastStep, of: place) { keepsRoom(from: $0, $1, to: place, placeRoom) }
        }
        for (index, spawn) in spawns.enumerated() where !comesTo(spawn.position, room: room.spawns[index]) {
            throw .unreachable("spawns.\(index) (\(spawn.name)): a body walking from \(standingSpawn) never comes to "
                               + shownInPlan(spawn.position))
        }
        for (index, seat) in seats.enumerated() where !comesTo(seat.rise, room: room.rises[index]) {
            throw .unreachable("seats.\(index) (\(seat.name)): a body walking from \(standingSpawn) never comes to its "
                               + "rise at \(shownInPlan(seat.rise))")
        }
        for (index, anchor) in anchors.enumerated()
        where !grid.reached(within: anchor.reach, of: anchor.position, where: { _, _ in true }) {
            throw .unreachable("anchors.\(index) (\(anchor.name)): a body walking from \(standingSpawn) never comes "
                               + "within \(shown(anchor.reach)) m of \(shownInPlan(anchor.position))")
        }
    }

    /// What the walk check knows of a grid position.
    private enum GridSpot {
        case unmeasured
        /// The body has no standing room there.
        case closed
        /// The body has `room` metres of standing room there.
        case open(room: Float)
    }

    /// The grid positions a body comes to walking from `origin`, where it has `originRoom` metres of standing room,
    /// each with the room it has there: positions `gridStep` apart along x and z through `origin`, reached one
    /// straight step at a time with standing room all along every step.
    private func walk(from origin: SIMD2<Float>, room originRoom: Float) -> WalkedGrid {
        var grid = WalkedGrid(origin: origin, over: bounds(of: boundary))
        // A position is measured the first time the walk comes next to it, and may be reached later by another step.
        var spots = [GridSpot](repeating: .unmeasured, count: grid.rooms.count)
        var queue: [(cell: SIMD2<Int>, room: Float)] = [(cell: .zero, room: originRoom)]
        grid.rooms[grid.index(.zero)] = originRoom
        var next = 0
        while next < queue.count {
            let (cell, room) = queue[next]
            next += 1
            for step in [SIMD2<Int>(1, 0), SIMD2(-1, 0), SIMD2(0, 1), SIMD2(0, -1)] {
                let neighbour = cell &+ step
                guard grid.contains(neighbour) else { continue }
                let at = grid.index(neighbour)
                guard grid.rooms[at] == nil else { continue }
                if case .unmeasured = spots[at] {
                    spots[at] = standingRoom(at: grid.position(neighbour)).map { .open(room: $0) } ?? .closed
                }
                guard case .open(let neighbourRoom) = spots[at],
                      keepsRoom(from: grid.position(cell), room, to: grid.position(neighbour), neighbourRoom) else { continue }
                grid.rooms[at] = neighbourRoom
                queue.append((cell: neighbour, room: neighbourRoom))
            }
        }
        return grid
    }

    // MARK: - Standing room

    /// Where a point lies for a body centred on it.
    private enum Standing {
        case outsideBoundary
        case insideObstacle(Int)
        /// On the floor, `room` metres from the nearest wall or obstacle side.
        case floor(room: Float)
    }

    private func standing(at point: SIMD2<Float>) -> Standing {
        guard point.x.isFinite, point.y.isFinite, encloses(boundary, point) else { return .outsideBoundary }
        if let index = obstacles.firstIndex(where: { encloses($0.outline, point) }) { return .insideObstacle(index) }
        var nearest = Float.infinity
        for edge in edges { nearest = min(nearest, simd_distance_squared(edge.closestPoint(to: point), point)) }
        return .floor(room: nearest.squareRoot())
    }

    /// The standing room the checks made when a plan is read require: the body radius less a quarter of
    /// `contactTolerance`.
    private var requiredRoom: Float { bodyRadius - Self.contactTolerance / 4 }

    /// The metres from `point` to the nearest wall or obstacle side when they are at least `requiredRoom`; nil when
    /// they are not, or when the point is not on the floor.
    private func standingRoom(at point: SIMD2<Float>) -> Float? {
        guard case .floor(let room) = standing(at: point), room >= requiredRoom else { return nil }
        return room
    }

    /// Whether a body may end a move centred on `point`.
    private func fits(_ point: SIMD2<Float>) -> Bool {
        guard case .floor(let room) = standing(at: point) else { return false }
        return room >= bodyRadius - Self.contactTolerance
    }

    /// Whether a body keeps `requiredRoom` all along the straight step from `start`, where it has `startRoom`, to
    /// `end`, where it has `endRoom`. Both have at least that room, and the step is shorter than twice it.
    private func keepsRoom(from start: SIMD2<Float>, _ startRoom: Float, to end: SIMD2<Float>, _ endRoom: Float) -> Bool {
        let required = requiredRoom
        // No point of the step is nearer to an edge than the room at either end, less its way from that end. Most
        // steps have room enough to spare for that to settle it.
        if (startRoom + endRoom - simd_distance(start, end)) / 2 >= required { return true }
        // The same bound keeps every edge off the step. Of two segments that do not meet, the nearest points include
        // an end of one of them; the ends of the step have room enough, which leaves the corners of the plan.
        let step = Edge(start: start, end: end)
        return edges.allSatisfy { step.distance(to: $0.start) >= required }
    }

    private func describe(_ standing: Standing) -> String {
        switch standing {
        case .outsideBoundary: "it is outside the boundary"
        case .insideObstacle(let index): "it is inside obstacle \(obstacles[index].name)"
        case .floor(let room):
            "a wall or obstacle is \(shown(room)) m away, and the body needs \(shown(requiredRoom)) m"
        }
    }

    /// Pushes a body centred on `point` out of every edge it overlaps, round after round, until a round pushes
    /// nothing or `pushRounds` have run.
    private func pushedOut(_ point: SIMD2<Float>) -> SIMD2<Float> {
        var point = point
        for _ in 0..<Self.pushRounds {
            var pushed = false
            for edge in edges {
                let closest = edge.closestPoint(to: point)
                let offset = point - closest
                let distance = simd_length(offset)
                // A centre right on an edge has no side to be pushed to; the move that brought it there fails below.
                if distance > 0, distance < bodyRadius {
                    point = closest + offset * (bodyRadius / distance)
                    pushed = true
                }
            }
            if !pushed { break }
        }
        return point
    }
}

// MARK: - Walking

extension RoomPlan: WalkableSurface {
    /// Whether the body fits with its centre on `point`: inside the boundary, outside every obstacle, and at least
    /// the body radius, less `contactTolerance`, from every wall and obstacle side.
    public func isWalkable(_ point: SIMD2<Float>) -> Bool { fits(point) }

    /// The floor where the body fits; nil elsewhere.
    public func groundHeight(at point: SIMD2<Float>) -> Float? { fits(point) ? Self.floorHeight : nil }

    /// The displacement is taken in pieces no longer than half the body radius, so that no piece carries the centre
    /// across an edge. After each piece the body is pushed out of every edge it overlaps, for up to `pushRounds`
    /// rounds, which slides it along walls and round corners. A piece the pushes do not leave standing, as deep in a
    /// corner too sharp for them, or one that leaves the body where it was, ends the move at the piece before.
    ///
    /// A move is not tried again in shorter pieces: when the first piece of a long displacement cannot be taken, the
    /// body stays where it is, even where a shorter displacement the same way would have carried it part of the way.
    public func resolveMove(from start: SIMD2<Float>, by displacement: SIMD2<Float>) -> SIMD2<Float> {
        guard displacement.x.isFinite, displacement.y.isFinite, fits(start) else { return start }
        var travel = displacement
        if simd_length(travel) > Self.longestMove {
            // Divided by its larger part first, so that a huge displacement keeps its direction instead of overflowing.
            let direction = travel / max(abs(travel.x), abs(travel.y))
            travel = direction * (Self.longestMove / simd_length(direction))
        }
        let pieces = Int((simd_length(travel) / (bodyRadius / 2)).rounded(.up))
        var position = start
        for _ in 0..<pieces {
            let next = pushedOut(position + travel / Float(pieces))
            // A piece that leaves the body where it was would do so every time after; one that does not leave it
            // standing is not taken.
            guard next != position, fits(next) else { break }
            position = next
        }
        return position
    }
}

// MARK: - The walk check's grid

/// Grid positions `gridStep` apart along x and z through the walk's origin, over the bounds of the boundary, and the
/// standing room at each one the walk came to, so that the places a plan names are each looked up among the positions
/// round them.
private struct WalkedGrid {
    let origin: SIMD2<Float>
    /// The lowest and the highest cell along each axis, counted in steps from the origin. They lie on or beyond the
    /// bounds of the boundary, where no body has room.
    let first: SIMD2<Int>
    let last: SIMD2<Int>
    /// Positions to a row.
    let columns: Int
    /// The standing room at each position the walk came to, row by row; nil at every other.
    var rooms: [Float?]

    init(origin: SIMD2<Float>, over box: (low: SIMD2<Float>, high: SIMD2<Float>)) {
        self.origin = origin
        first = SIMD2<Int>(((box.low - origin) / RoomPlan.gridStep).rounded(.down))
        last = SIMD2<Int>(((box.high - origin) / RoomPlan.gridStep).rounded(.up))
        columns = last.x - first.x + 1
        rooms = Array(repeating: nil, count: columns * (last.y - first.y + 1))
    }

    func contains(_ cell: SIMD2<Int>) -> Bool {
        (first.x...last.x).contains(cell.x) && (first.y...last.y).contains(cell.y)
    }

    func index(_ cell: SIMD2<Int>) -> Int { (cell.y - first.y) * columns + (cell.x - first.x) }

    /// Counted from the origin rather than added up step by step, so that positions do not drift.
    func position(_ cell: SIMD2<Int>) -> SIMD2<Float> { origin + RoomPlan.gridStep * SIMD2<Float>(cell) }

    /// Whether the walk came to a position within `distance` of `point` that `accepts` takes, given its room.
    func reached(
        within distance: Float, of point: SIMD2<Float>, where accepts: (_ position: SIMD2<Float>, _ room: Float) -> Bool
    ) -> Bool {
        // The cells of the square the distance spans round the point, rounded outwards to whole cells.
        let low = SIMD2<Int>(((point - distance - origin) / RoomPlan.gridStep).rounded(.down))
        let high = SIMD2<Int>(((point + distance - origin) / RoomPlan.gridStep).rounded(.up))
        guard low.x <= last.x, low.y <= last.y, high.x >= first.x, high.y >= first.y else { return false }
        for y in max(low.y, first.y)...min(high.y, last.y) {
            for x in max(low.x, first.x)...min(high.x, last.x) {
                let cell = SIMD2(x, y)
                guard let room = rooms[index(cell)] else { continue }
                let position = position(cell)
                if simd_distance(position, point) <= distance, accepts(position, room) { return true }
            }
        }
        return false
    }
}

// MARK: - The file

/// A number as the file writes it, at full width so that one beyond a Float is still reported under its own key,
/// with the dotted path it was read from. A plan takes every number out of the file through `float()`, which refuses
/// one no Float can hold, so that no number reaches a check, or the plan, without that test.
private struct PlanNumber: Decodable {
    private let value: Double
    /// Where the number is in the file, dotted the way `StrictJSON` names a field.
    let path: String

    init(from decoder: any Decoder) throws {
        value = try decoder.singleValueContainer().decode(Double.self)
        path = StrictJSON.dotted(decoder.codingPath)
    }

    /// The number at the precision the game works in.
    func float() throws(RoomPlanFault) -> Float {
        let float = Float(value)
        guard float.isFinite else { throw .nonFiniteNumber(path) }
        return float
    }

    /// The number as a coordinate of a point, which also has to lie within `RoomPlan.maximumCoordinate` of zero.
    func coordinate() throws(RoomPlanFault) -> Float {
        let coordinate = try float()
        guard abs(coordinate) <= RoomPlan.maximumCoordinate else {
            throw .outOfRange("\(path): \(shown(coordinate)) m lies more than \(shown(RoomPlan.maximumCoordinate)) m "
                              + "from the origin")
        }
        return coordinate
    }
}

/// The file as written: Blender plan coordinates, and every number a `PlanNumber`.
private struct PlanFile: Decodable {
    struct Point: Decodable {
        let x: PlanNumber
        let y: PlanNumber

        enum CodingKeys: String, CodingKey, CaseIterable { case x, y }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            x = try values.decode(PlanNumber.self, forKey: .x)
            y = try values.decode(PlanNumber.self, forKey: .y)
        }

        /// The point in world ground coordinates.
        func ground() throws(RoomPlanFault) -> SIMD2<Float> {
            let east = try x.coordinate(), north = try y.coordinate()
            return SIMD2(east, -north)
        }
    }

    struct Obstacle: Decodable {
        let name: ContentID
        let outline: [Point]

        enum CodingKeys: String, CodingKey, CaseIterable { case name, outline }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            name = try values.decode(ContentID.self, forKey: .name)
            outline = try values.decode([Point].self, forKey: .outline)
        }
    }

    struct Seat: Decodable {
        let name: ContentID
        let position: Point
        let facingDegrees: PlanNumber
        let rise: Point

        enum CodingKeys: String, CodingKey, CaseIterable { case name, position, facingDegrees, rise }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            name = try values.decode(ContentID.self, forKey: .name)
            position = try values.decode(Point.self, forKey: .position)
            facingDegrees = try values.decode(PlanNumber.self, forKey: .facingDegrees)
            rise = try values.decode(Point.self, forKey: .rise)
        }
    }

    struct Spawn: Decodable {
        let name: ContentID
        let position: Point
        let facingDegrees: PlanNumber

        enum CodingKeys: String, CodingKey, CaseIterable { case name, position, facingDegrees }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            name = try values.decode(ContentID.self, forKey: .name)
            position = try values.decode(Point.self, forKey: .position)
            facingDegrees = try values.decode(PlanNumber.self, forKey: .facingDegrees)
        }
    }

    struct Anchor: Decodable {
        let name: ContentID
        let position: Point
        let reach: PlanNumber

        enum CodingKeys: String, CodingKey, CaseIterable { case name, position, reach }

        init(from decoder: any Decoder) throws {
            let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
            name = try values.decode(ContentID.self, forKey: .name)
            position = try values.decode(Point.self, forKey: .position)
            reach = try values.decode(PlanNumber.self, forKey: .reach)
        }
    }

    let bodyRadius: PlanNumber
    let boundary: [Point]
    let obstacles: [Obstacle]
    let seats: [Seat]
    let spawns: [Spawn]
    let standingSpawn: ContentID
    let anchors: [Anchor]

    enum CodingKeys: String, CodingKey, CaseIterable {
        case format, version, bodyRadius, boundary, obstacles, seats, spawns, standingSpawn, anchors
    }

    init(from decoder: any Decoder) throws {
        let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        bodyRadius = try values.decode(PlanNumber.self, forKey: .bodyRadius)
        boundary = try values.decode([Point].self, forKey: .boundary)
        obstacles = try values.decode([Obstacle].self, forKey: .obstacles)
        seats = try values.decode([Seat].self, forKey: .seats)
        spawns = try values.decode([Spawn].self, forKey: .spawns)
        standingSpawn = try values.decode(ContentID.self, forKey: .standingSpawn)
        anchors = try values.decode([Anchor].self, forKey: .anchors)
    }

    /// Every list in the file with its dotted path and length.
    var lists: [(path: String, count: Int)] {
        [(path: "boundary", count: boundary.count), (path: "obstacles", count: obstacles.count),
         (path: "seats", count: seats.count), (path: "spawns", count: spawns.count),
         (path: "anchors", count: anchors.count)]
            + obstacles.enumerated().map { (path: "obstacles.\($0.offset).outline", count: $0.element.outline.count) }
    }
}

extension [PlanFile.Point] {
    /// The corners of an outline in world ground coordinates.
    fileprivate func ground() throws(RoomPlanFault) -> [SIMD2<Float>] {
        var corners: [SIMD2<Float>] = []
        corners.reserveCapacity(count)
        for point in self { corners.append(try point.ground()) }
        return corners
    }
}

// MARK: - Plane geometry in world ground coordinates

/// A side of the boundary or of an obstacle.
private struct Edge: Equatable, Sendable {
    let start: SIMD2<Float>
    let end: SIMD2<Float>

    /// Plans have no side of zero length: an outline never gives a corner twice in a row.
    func closestPoint(to point: SIMD2<Float>) -> SIMD2<Float> {
        let along = end - start
        return start + along * simd_clamp(simd_dot(point - start, along) / simd_length_squared(along), 0, 1)
    }

    func distance(to point: SIMD2<Float>) -> Float { simd_distance(closestPoint(to: point), point) }
}

/// Each corner of `outline` with the next one, the last with the first.
private func sides(of outline: [SIMD2<Float>]) -> [(SIMD2<Float>, SIMD2<Float>)] {
    Array(zip(outline, outline.dropFirst() + outline.prefix(1)))
}

/// The corners of the smallest upright rectangle round `outline`, which has at least one corner.
private func bounds(of outline: [SIMD2<Float>]) -> (low: SIMD2<Float>, high: SIMD2<Float>) {
    outline.dropFirst().reduce((low: outline[0], high: outline[0])) { (low: simd_min($0.low, $1), high: simd_max($0.high, $1)) }
}

/// Twice the area of the triangle a b c seen from above: positive when a, b, c turn counter-clockwise. Seen from
/// above with x to the right, +z points down the page, which is why this is the plain cross product turned round.
private func turn(_ a: SIMD2<Float>, _ b: SIMD2<Float>, _ c: SIMD2<Float>) -> Float {
    let u = b - a, v = c - a
    return u.y * v.x - u.x * v.y
}

/// The area `outline` encloses seen from above: positive when it runs counter-clockwise, negative when clockwise.
/// The triangles are taken from its first corner rather than from the origin, so that a room far from the origin
/// keeps the digits of its own size instead of spending them on its distance.
private func areaSeenFromAbove(_ outline: [SIMD2<Float>]) -> Float {
    sides(of: outline).reduce(0) { $0 + turn(outline[0], $1.0, $1.1) } / 2
}

/// Whether `point` lies inside `outline`, counting where a ray towards +x crosses it. A point on a side may fall
/// either way.
private func encloses(_ outline: [SIMD2<Float>], _ point: SIMD2<Float>) -> Bool {
    // Every move asks this of every outline, so it walks the corners in place instead of pairing them up first.
    var inside = false
    var a = outline[outline.count - 1]
    for b in outline {
        if (a.y > point.y) != (b.y > point.y), point.x < a.x + (point.y - a.y) * (b.x - a.x) / (b.y - a.y) {
            inside.toggle()
        }
        a = b
    }
    return inside
}

private func distance(from point: SIMD2<Float>, toSidesOf outline: [SIMD2<Float>]) -> Float {
    sides(of: outline).reduce(Float.infinity) { min($0, Edge(start: $1.0, end: $1.1).distance(to: point)) }
}

/// Whether segments a b and c d, both longer than `boundaryTolerance`, cross: the ends of each lie on opposite sides
/// of the line through the other, each more than `boundaryTolerance` from it. Segments that run along each other or
/// only touch do not cross, however the rounding of their coordinates falls.
private func cross(_ a: SIMD2<Float>, _ b: SIMD2<Float>, _ c: SIMD2<Float>, _ d: SIMD2<Float>) -> Bool {
    /// 1 or -1 for the side of the line through `start` and `end` that `point` lies on, 0 within the tolerance of it.
    func side(of point: SIMD2<Float>, _ start: SIMD2<Float>, _ end: SIMD2<Float>) -> Int {
        let offset = turn(start, end, point) / simd_distance(start, end)
        return offset > RoomPlan.boundaryTolerance ? 1 : offset < -RoomPlan.boundaryTolerance ? -1 : 0
    }
    return side(of: a, c, d) * side(of: b, c, d) < 0 && side(of: c, a, b) * side(of: d, a, b) < 0
}

/// Metres between the segments a b and c d, both longer than `boundaryTolerance`: 0 where they cross, however
/// shallowly, and otherwise the distance from the nearest end of one to the other.
private func gap(between a: SIMD2<Float>, _ b: SIMD2<Float>, and c: SIMD2<Float>, _ d: SIMD2<Float>) -> Float {
    // A crossing is judged by the sides of each line the ends of the other lie on, with no tolerance: two segments
    // that cross by less than it can have every end farther than it from the other segment. Ends that only come near
    // the other segment are left to the distances.
    func opposite(_ one: Float, _ other: Float) -> Bool { (one > 0 && other < 0) || (one < 0 && other > 0) }
    if opposite(turn(c, d, a), turn(c, d, b)), opposite(turn(a, b, c), turn(a, b, d)) { return 0 }
    let first = Edge(start: a, end: b), second = Edge(start: c, end: d)
    return min(second.distance(to: a), second.distance(to: b), first.distance(to: c), first.distance(to: d))
}

/// Why `outline` is not a simple polygon, or nil when it is one. Sides that come within `boundaryTolerance` of each
/// other count as touching.
private func simplicityProblem(of outline: [SIMD2<Float>]) -> String? {
    let count = outline.count
    guard count >= 3 else { return "it has \(count) corners; an outline needs at least three" }
    for index in outline.indices where outline[index] == outline[(index + 1) % count] {
        return "corner \(index) is given twice in a row"
    }
    let tolerance = RoomPlan.boundaryTolerance
    for (index, side) in sides(of: outline).enumerated() where simd_distance(side.0, side.1) <= tolerance {
        return "side \(index) is no longer than \(shown(tolerance)) m"
    }
    for i in 0..<count {
        let a = outline[i], b = outline[(i + 1) % count]
        for j in (i + 1)..<count {
            let c = outline[j], d = outline[(j + 1) % count]
            if j == i + 1 || (i == 0 && j == count - 1) {
                // Neighbouring sides share one corner. Folded back onto each other, the far end of one lies on the other.
                let (shared, one, other) = j == i + 1 ? (b, a, d) : (a, b, c)
                if Edge(start: shared, end: other).distance(to: one) <= tolerance
                    || Edge(start: shared, end: one).distance(to: other) <= tolerance {
                    return "sides \(i) and \(j) fold back onto each other"
                }
            } else if gap(between: a, b, and: c, d) <= tolerance {
                return "sides \(i) and \(j) touch or cross"
            }
        }
    }
    return nil
}

/// Why `outline` is not inside `boundary`, or nil when it is: every corner and the middle of every side lie inside
/// or on it, no side crosses a wall, and no corner and no stretch of wall of the boundary lies inside the outline.
/// Touching a wall is allowed, and so is a corner of the boundary on a side of the outline.
private func outsideProblem(of outline: [SIMD2<Float>], in boundary: [SIMD2<Float>]) -> String? {
    func within(_ point: SIMD2<Float>) -> Bool {
        encloses(boundary, point) || distance(from: point, toSidesOf: boundary) <= RoomPlan.boundaryTolerance
    }
    for (index, corner) in outline.enumerated() where !within(corner) {
        return "corner \(index) at \(shownInPlan(corner)) is outside the boundary"
    }
    for (index, side) in sides(of: outline).enumerated() {
        if !within((side.0 + side.1) / 2) { return "side \(index) leaves the boundary" }
        if sides(of: boundary).contains(where: { cross(side.0, side.1, $0.0, $0.1) }) {
            return "side \(index) crosses a wall"
        }
    }
    // A stretch of wall that dips into the room between two corners on one side of the outline can leave part of it
    // outside the room with every corner and side of it within: the dip's own corner then lies inside the outline.
    for (index, corner) in boundary.enumerated()
    where encloses(outline, corner) && distance(from: corner, toSidesOf: outline) > RoomPlan.boundaryTolerance {
        return "it covers corner \(index) of the boundary at \(shownInPlan(corner))"
    }
    // The dip's corner may instead lie on a side of the outline, or nearer one than the tolerance, with the walls of
    // the dip still running through the outline; or a corner of the outline may lie on a wall of the dip, with the
    // wall running into the outline from there to the dip's corner and the middle of the wall outside it. With no
    // side of the outline crossing a wall, a wall goes into or out of the outline only at its own ends or where a
    // corner of the outline lies on it. Each stretch of wall between those lies wholly inside the outline, wholly
    // outside it or along a side of it, and its middle tells which. Of an outline inside the room no stretch of wall
    // can lie inside, so this refuses no outline that is.
    for (index, wall) in sides(of: boundary).enumerated() {
        let run = wall.1 - wall.0
        let cornersOnWall = outline.compactMap { corner -> Float? in
            let share = simd_dot(corner - wall.0, run) / simd_length_squared(run)
            guard share > 0, share < 1,
                  simd_distance(wall.0 + share * run, corner) <= RoomPlan.boundaryTolerance else { return nil }
            return share
        }
        let cuts = ([0] + cornersOnWall + [1]).sorted()
        for (start, end) in zip(cuts, cuts.dropFirst()) {
            let middle = wall.0 + (start + end) / 2 * run
            if encloses(outline, middle) && distance(from: middle, toSidesOf: outline) > RoomPlan.boundaryTolerance {
                return "it covers side \(index) of the boundary between \(shownInPlan(wall.0 + start * run)) and "
                    + shownInPlan(wall.0 + end * run)
            }
        }
    }
    return nil
}

/// A length, an area, an angle or a coordinate as a message shows it: with as many digits as tell it from every other
/// Float, so that a value just outside a range is never shown as the bound it misses.
private func shown(_ value: Float) -> String { "\(value)" }

/// A world ground point as the plan file writes it.
private func shownInPlan(_ point: SIMD2<Float>) -> String { "(\(shown(point.x)), \(shown(-point.y)))" }
