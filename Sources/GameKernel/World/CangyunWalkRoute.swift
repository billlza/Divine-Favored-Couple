import Foundation

/// Metres along a scene's authored ground corridor. Blender uses +Y along the route,
/// whereas the app uses -Z. The other two axes are width and elevation.
public struct CangyunWalkPoint: Codable, Equatable, Sendable {
    public let x: Float
    public let distance: Float

    public init(x: Float, distance: Float) {
        self.x = x
        self.distance = distance
    }
}

public struct CangyunWalkCheckpoint: Codable, Equatable, Sendable {
    public let route: CangyunWalkRoute.ID
    public let point: CangyunWalkPoint
    public let facing: Float

    public init(route: CangyunWalkRoute.ID, point: CangyunWalkPoint, facing: Float) {
        self.route = route
        self.point = point
        self.facing = facing
    }
}

public struct CangyunWalkRoute: Sendable {
    public enum ID: String, Codable, Sendable { case pingxi }

    public enum RouteError: LocalizedError {
        case missing(ID)
        case invalidLayout(ID)
        case invalidCheckpoint(ID)

        public var errorDescription: String? {
            switch self {
            case .missing(let id): "找不到行旅地形数据（\(id.rawValue)）"
            case .invalidLayout(let id): "行旅地形数据无效（\(id.rawValue)）"
            case .invalidCheckpoint(let id): "落点超出可行走范围（\(id.rawValue)）"
            }
        }
    }

    private struct Station: Decodable, Sendable {
        let distance: Float
        let left: Float
        let right: Float
        let height: Float
    }

    private struct Layout: Decodable {
        let version: Int
        let id: ID
        let spawn: CangyunWalkPoint
        let townEntrance: Float
        let stations: [Station]
    }

    public static let bodyRadius: Float = 0.34
    public let id: ID
    public let spawn: CangyunWalkPoint
    public let townEntrance: Float
    private let stations: [Station]
    /// How far across the corridor a body keeps from its side edges: its radius, measured across the steepest edge.
    private let sideClearance: Float
    private let distanceLimits: ClosedRange<Float>
    /// The same for a camera lens, which keeps its own radius instead of the body's.
    private let lensSideClearance: Float
    private let lensDistanceLimits: ClosedRange<Float>

    public static func load(_ id: ID) throws -> Self {
        let resource = "cangyun_walk_\(id.rawValue)"
        guard let url = KernelResources.bundle.url(forResource: resource, withExtension: "json") else {
            throw RouteError.missing(id)
        }
        let layout = try JSONDecoder().decode(Layout.self, from: Data(contentsOf: url))
        guard layout.id == id else { throw RouteError.invalidLayout(id) }
        return try Self(layout)
    }

    private init(_ layout: Layout) throws {
        let rows = layout.stations
        guard layout.version == 1, (2...256).contains(rows.count),
              rows.allSatisfy({ [$0.distance, $0.left, $0.right, $0.height].allSatisfy(\.isFinite) }) else {
            throw RouteError.invalidLayout(layout.id)
        }
        var maxSideSlope: Float = 0
        for (a, b) in zip(rows, rows.dropFirst()) {
            let span = b.distance - a.distance
            guard span > 0, abs(b.height - a.height) / span <= 0.42 else {
                throw RouteError.invalidLayout(layout.id)
            }
            maxSideSlope = max(maxSideSlope, abs(b.left - a.left) / span, abs(b.right - a.right) / span)
        }
        let slant = hypot(1, maxSideSlope)
        let clearance = Self.bodyRadius * slant
        let start = rows[0].distance + Self.bodyRadius, end = rows[rows.count - 1].distance - Self.bodyRadius
        guard start < end, rows.allSatisfy({ $0.right - $0.left > 2 * clearance }),
              layout.townEntrance.isFinite, (start...end).contains(layout.townEntrance),
              layout.townEntrance > layout.spawn.distance else {
            throw RouteError.invalidLayout(layout.id)
        }
        id = layout.id
        stations = rows
        spawn = layout.spawn
        townEntrance = layout.townEntrance
        sideClearance = clearance
        distanceLimits = start...end
        // A lens is smaller than a body, so it has room wherever a body has.
        lensSideClearance = OrbitCameraRig.cameraRadius * slant
        lensDistanceLimits = (rows[0].distance + OrbitCameraRig.cameraRadius)...(rows[rows.count - 1].distance - OrbitCameraRig.cameraRadius)
        guard contains(spawn) else { throw RouteError.invalidLayout(id) }
    }

    public func height(at point: CangyunWalkPoint) -> Float? {
        guard contains(point) else { return nil }
        return section(at: point.distance).height
    }

    /// The local ground under a stride, including a change of grade at the nearest
    /// station. Distance increases along -Z. The authored track is level beyond either end.
    public struct Grade: Equatable, Sendable {
        public let offset: Float
        public let before: Float
        public let after: Float

        public func rise(by distance: Float) -> Float {
            let beyond = max(0, distance - offset) - max(0, -offset)
            return distance * before + beyond * (after - before)
        }
    }

    public func grade(near distance: Float) -> Grade {
        precondition(distance.isFinite)
        let right = stations.firstIndex { $0.distance > distance } ?? stations.count
        let knot: Int
        if right == 0 { knot = 0 }
        else if right == stations.count { knot = right - 1 }
        else { knot = distance - stations[right - 1].distance < stations[right].distance - distance ? right - 1 : right }
        func slope(_ index: Int) -> Float {
            guard index >= 0, index + 1 < stations.count else { return 0 }
            let a = stations[index], b = stations[index + 1]
            return (b.height - a.height) / (b.distance - a.distance)
        }
        return Grade(offset: stations[knot].distance - distance, before: slope(knot - 1), after: slope(knot))
    }

    public func restore(_ checkpoint: CangyunWalkCheckpoint) throws -> SIMD3<Float> {
        guard checkpoint.route == id, checkpoint.facing.isFinite,
              abs(checkpoint.facing) <= 2 * .pi, let floor = height(at: checkpoint.point) else {
            throw RouteError.invalidCheckpoint(id)
        }
        return SIMD3(checkpoint.point.x, floor, -checkpoint.point.distance)
    }

    public func contains(_ point: CangyunWalkPoint) -> Bool {
        lies(point, within: distanceLimits, keeping: sideClearance)
    }

    /// Whether `point` lies within `limits` along the corridor and at least `side` from its side edges.
    private func lies(_ point: CangyunWalkPoint, within limits: ClosedRange<Float>, keeping side: Float) -> Bool {
        guard point.x.isFinite, point.distance.isFinite, limits.contains(point.distance) else { return false }
        let row = section(at: point.distance)
        return point.x >= row.left + side && point.x <= row.right - side
    }

    /// Each station span is convex. Project the step at every crossed boundary
    /// so a forward-held key follows a slanted wall all the way through a bend.
    public func move(from start: CangyunWalkPoint, by delta: SIMD2<Float>) -> CangyunWalkPoint {
        guard contains(start), delta.x.isFinite, delta.y.isFinite else { return start }
        let end = min(distanceLimits.upperBound, max(distanceLimits.lowerBound, start.distance + delta.y))
        var current = start
        var used: Float = 0
        if end != start.distance {
            let forward = end > start.distance
            for i in stations.indices {
                let next = stations[forward ? i : stations.count - 1 - i].distance
                guard forward ? (next > current.distance && next < end) : (next < current.distance && next > end) else { continue }
                let portion = (next - start.distance) / delta.y
                current = bounded(x: current.x + delta.x * (portion - used), distance: next)
                used = portion
            }
        }
        return bounded(x: current.x + delta.x * (1 - used), distance: end)
    }

    /// `x` moved onto the corridor at `distance`. Every station is wider than a body (the layout is refused
    /// otherwise), and so is every point between two, so there is always room.
    private func bounded(x: Float, distance: Float) -> CangyunWalkPoint {
        let row = section(at: distance)
        let low = row.left + sideClearance, high = row.right - sideClearance
        return CangyunWalkPoint(x: min(max(x, low), high), distance: distance)
    }

    private func section(at distance: Float) -> Station {
        let i = stations.firstIndex { $0.distance > distance } ?? stations.count - 1
        let a = stations[i - 1], b = stations[i]
        let t = (distance - a.distance) / (b.distance - a.distance)
        return Station(distance: distance, left: a.left + t * (b.left - a.left),
                       right: a.right + t * (b.right - a.right), height: a.height + t * (b.height - a.height))
    }
}

/// World ground coordinates are (x, z); the route measures its distance along -z.
extension CangyunWalkRoute: WalkableSurface {
    public func isWalkable(_ point: SIMD2<Float>) -> Bool {
        contains(CangyunWalkPoint(x: point.x, distance: -point.y))
    }

    public func groundHeight(at point: SIMD2<Float>) -> Float? {
        height(at: CangyunWalkPoint(x: point.x, distance: -point.y))
    }

    public func resolveMove(from start: SIMD2<Float>, by displacement: SIMD2<Float>) -> SIMD2<Float> {
        let end = move(from: CangyunWalkPoint(x: start.x, distance: -start.y), by: SIMD2(displacement.x, -displacement.y))
        return SIMD2(end.x, -end.distance)
    }
}

/// A save keeps where on the road the traveller stood.
extension CangyunWalkRoute: RestorableSurface {
    public func placement(for checkpoint: CangyunWalkCheckpoint) throws -> SurfacePlacement {
        SurfacePlacement(position: try restore(checkpoint), facing: checkpoint.facing)
    }

    public func checkpoint(for placement: SurfacePlacement) -> CangyunWalkCheckpoint {
        CangyunWalkCheckpoint(
            route: id, point: CangyunWalkPoint(x: placement.position.x, distance: -placement.position.z),
            facing: placement.facing)
    }
}

/// A lens keeps `OrbitCameraRig.cameraRadius` from the corridor's edges and ends, measured as the body's
/// radius is: across the steepest side edge.
extension CangyunWalkRoute: LensGround {
    public func lensGroundHeight(at point: SIMD2<Float>) -> Float? {
        let point = CangyunWalkPoint(x: point.x, distance: -point.y)
        guard lies(point, within: lensDistanceLimits, keeping: lensSideClearance) else { return nil }
        return section(at: point.distance).height
    }
}
