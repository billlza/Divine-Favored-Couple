import CryptoKit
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
    public enum ID: String, Codable, CaseIterable, Sendable {
        case wanqing, mountainPatrol = "mountain_patrol", qingyun, qingyunDuel = "qingyun_duel"
        case tianquan, ascendantLodge = "ascendant_lodge", jiange, wetland, lingxi, longteng
        case deadSite = "dead_site", linchuan, bloodKiln = "blood_kiln"
        case sectSendoff = "sect_sendoff", zhongzhou, ruins, wilds, sectStandoff = "sect_standoff"
        case rosyCliff = "rosy_cliff"
        case soulEdge = "soul_edge"
        case dragonBreath = "dragon_breath"
        case jadeReport = "jade_report"
        case ghostDisc = "ghost_disc"
        case vacantCourt = "vacant_court"
        case wallStrike = "wall_strike"
        case yangMirror = "yang_mirror"
        case hiddenSign = "hidden_sign"
        case immortalArray = "immortal_array"
        case silentNews = "silent_news"
        case closedCity = "closed_city"
        case brokenIllusion = "broken_illusion"
        case twoLamps = "two_lamps"
        case jadeBoxes = "jade_boxes"
        case oneUse = "one_use"
        case twinManuals = "twin_manuals"
        case fourPatients = "four_patients"
        case crystalCrossing = "crystal_crossing"
        case yaochiCell = "yaochi_cell", swordTomb = "sword_tomb"
        case soulBloom = "soul_bloom"
        case huntBriefing = "hunt_briefing"
        case summitPost = "summit_post"
        case quietReply = "quiet_reply"
        case arrayEdge = "array_edge"
        case silentPeak = "silent_peak"
        case intercept = "intercept"
        case dragonLake = "dragon_lake"
        case returnedGift = "returned_gift"
        case starChart = "star_chart"
        case auction = "auction"
        case spiritSight = "spirit_sight"
        case reversedRite = "reversed_rite"
        case emberArm = "ember_arm"
        case osakaHeight = "osaka_height"
        case soulVisit = "soul_visit", pepperMemory = "pepper_memory", rovingHealers = "roving_healers"
        case hiddenErrand = "hidden_errand", strangeIngredient = "strange_ingredient"
        case jiangeAssembly = "jiange_assembly", yaochiFurnace = "yaochi_furnace", lingxiStorm = "lingxi_storm"
        case lostDisciple = "lost_disciple", danRuins = "dan_ruins", skyTrace = "sky_trace"
        case phoenixLitter = "phoenix_litter"
        case council, yaochiGarden = "yaochi_garden", yaochiElixir = "yaochi_elixir", shelter
        case springWitness = "spring_witness"
        case twoSkies = "two_skies"
        case moonRescue = "moon_rescue"
        case heldAnswer = "held_answer"
        case baitPlan = "bait_plan"
        case bareScroll = "bare_scroll"
        case clearPool = "clear_pool"
        case soulLamp = "soul_lamp"
        case invertedPool = "inverted_pool"
        case partingBank = "parting_bank"
        case riverPass = "river_pass"
        case returningFlame = "returning_flame"
        case mutedJade = "muted_jade"
        case zhenwuArray = "zhenwu_array"
        case zhenwu
        case needleLight = "needle_light"
        case blackTide = "black_tide"
        case roofWatch = "roof_watch"
        case blackSaber = "black_saber"
        case scarredGate = "scarred_gate"
        case qingfengVisit = "qingfeng_visit"
        case unfamiliarJade = "unfamiliar_jade"
        case nightDispatch = "night_dispatch"
        case streetSupper = "street_supper"
        case quietMirror = "quiet_mirror"
        case goldenFlame = "golden_flame"
        case blackSmoke = "black_smoke"
        case chorus = "chorus"
        case elderWarning = "elder_warning"
        case closedWeek = "closed_week"
        case stitchedTurtle = "stitched_turtle"
        case unraisedHand = "unraised_hand"
        case rainStag = "rain_stag"
        case swordPraise = "sword_praise"
        case greyOmen = "grey_omen"
        case skyBarge = "sky_barge", tigerSpire = "tiger_spire"
        case thunderBasin = "thunder_basin", peachIsle = "peach_isle", vault, yueying
        case spiritMine = "spirit_mine", cangbo, nightclub, pingxiFlight = "pingxi_flight", pingxi
        case hunterHouse = "hunter_house", youdu, tigerSword = "tiger_sword"
        case demonTower = "demon_tower", undercourt, northGate = "north_gate", wedding, farewell
        case canglan, soulRoom = "soul_room", gateMirror = "gate_mirror", fireBridge = "fire_bridge"
        case thunderPrison = "thunder_prison", executionDais = "execution_dais"
        case cloudKiosk = "cloud_kiosk", kunlunPeak = "kunlun_peak", towerCity = "tower_city"
        case coliseum, arenaFinal = "arena_final", gale, seaPalace = "sea_palace", abyss
        case nightCamp = "night_camp", lotusSea = "lotus_sea", ascensionDesk = "ascension_desk"
        case heavenGate = "heaven_gate", centuryAvenue = "century_avenue", swordMist = "sword_mist"
        case daluo

        /// Chapters in which the source follows other people use a visitor's
        /// camera. A walking trail does not put Li Qingran into those events.
        public var isObserver: Bool {
            switch self {
            case .mountainPatrol, .qingyunDuel, .tianquan, .ascendantLodge, .wetland, .longteng,
                 .deadSite, .linchuan, .bloodKiln, .sectSendoff, .wilds, .sectStandoff, .rosyCliff,
                 .soulEdge, .dragonBreath, .jadeReport, .ghostDisc, .vacantCourt, .wallStrike, .yangMirror, .hiddenSign, .immortalArray, .silentNews, .closedCity, .brokenIllusion, .twoLamps, .jadeBoxes, .oneUse, .twinManuals, .fourPatients, .crystalCrossing, .yaochiCell, .swordTomb, .soulBloom, .huntBriefing, .summitPost, .quietReply, .arrayEdge, .silentPeak, .intercept, .dragonLake, .returnedGift, .starChart, .auction, .spiritSight, .reversedRite, .emberArm, .osakaHeight, .soulVisit, .pepperMemory, .rovingHealers, .hiddenErrand,
                 .strangeIngredient, .jiangeAssembly, .yaochiFurnace, .lingxiStorm, .lostDisciple,
                 .danRuins, .skyTrace, .phoenixLitter, .council,
                 .yaochiGarden, .yaochiElixir, .shelter, .springWitness, .twoSkies, .moonRescue, .heldAnswer, .baitPlan, .bareScroll, .clearPool, .soulLamp, .invertedPool, .partingBank, .riverPass, .returningFlame, .mutedJade, .zhenwuArray, .zhenwu, .needleLight, .blackTide, .roofWatch, .blackSaber, .scarredGate, .qingfengVisit, .unfamiliarJade, .nightDispatch, .streetSupper, .quietMirror, .goldenFlame, .blackSmoke, .chorus, .elderWarning, .closedWeek, .stitchedTurtle, .unraisedHand, .rainStag, .swordPraise, .greyOmen, .tigerSpire, .thunderBasin,
                 .peachIsle, .vault, .spiritMine, .cangbo, .nightclub, .tigerSword, .demonTower,
                 .undercourt, .canglan, .gateMirror, .fireBridge, .thunderPrison, .executionDais,
                 .cloudKiosk, .kunlunPeak, .towerCity, .coliseum, .arenaFinal, .gale, .seaPalace, .abyss,
                 .nightCamp, .lotusSea, .ascensionDesk, .heavenGate, .centuryAvenue, .daluo:
                true
            case .wanqing, .qingyun, .jiange, .lingxi, .zhongzhou, .ruins, .skyBarge, .yueying,
                 .pingxiFlight, .pingxi, .hunterHouse, .youdu, .northGate, .wedding, .farewell,
                 .soulRoom, .swordMist:
                false
            }
        }
    }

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
        var district: String?
    }

    private struct Layout: Decodable {
        let version: Int
        let id: ID
        let spawn: CangyunWalkPoint
        let townEntrance: Float?
        let pavingStartsAt: Float?
        let terrace: Terrace?
        let islands: [Terrace]?
        let stations: [Station]
        let roofs: [Roof]?
        let flight: FlightLayout?
    }

    /// An overhead obstacle spans the corridor. Bounds include the thickness
    /// of the lintel, but not the camera clearance, which is applied at use.
    private struct Roof: Decodable, Sendable {
        let near, far, height: Float
    }

    /// Solid plinths and courtyard islands. The same footprint sets
    /// the Blender dimensions and both the body and lens clearances.
    private struct Terrace: Decodable, Sendable {
        let left: Float
        let right: Float
        let near: Float
        let far: Float

        func expanded(by radius: Float) -> Self {
            Self(left: left - radius, right: right + radius, near: near - radius, far: far + radius)
        }

        func contains(_ point: CangyunWalkPoint) -> Bool {
            point.x > left && point.x < right && point.distance > near && point.distance < far
        }

        /// Intersect a swept centre with the open interior. Tangency is
        /// allowed. A step may start and finish clear yet cross both faces.
        func slide(from a: CangyunWalkPoint, to b: CangyunWalkPoint) -> CangyunWalkPoint {
            guard max(a.distance, b.distance) > near, min(a.distance, b.distance) < far,
                  max(a.x, b.x) > left, min(a.x, b.x) < right else { return b }

            func crossing(_ start: Float, _ end: Float, _ low: Float, _ high: Float) -> (entry: Float, exit: Float) {
                if start == end { return (-.infinity, .infinity) }
                let first = (low - start) / (end - start)
                let last = (high - start) / (end - start)
                return (min(first, last), max(first, last))
            }
            let x = crossing(a.x, b.x, left, right)
            let d = crossing(a.distance, b.distance, near, far)
            guard max(x.entry, d.entry) < min(x.exit, d.exit) else { return b }
            if x.entry > d.entry {
                return CangyunWalkPoint(x: a.x < b.x ? left : right, distance: b.distance)
            }
            return CangyunWalkPoint(x: b.x, distance: a.distance < b.distance ? near : far)
        }
    }

    /// Every court leaves two independent passages and a clear strip at
    /// each end. A single movement segment lies between successive stations,
    /// so it can meet at most one island even when the input spans the map.
    private static func barriers(in layout: Layout, clearance: Float) throws -> [Terrace] {
        if layout.id == .pingxi, let terrace = layout.terrace { return [terrace] }
        if layout.version == 3, layout.islands == nil { return [] }
        guard layout.version == 4, layout.flight == nil, layout.terrace == nil,
              let islands = layout.islands, (1...32).contains(islands.count) else {
            throw RouteError.invalidLayout(layout.id)
        }
        let rows = layout.stations
        var last = -1
        for island in islands {
            let body = island.expanded(by: bodyRadius)
            guard [island.left, island.right, island.near, island.far].allSatisfy(\.isFinite),
                  island.right - island.left >= bodyRadius, island.far - island.near >= bodyRadius,
                  let span = rows.indices.last(where: { rows[$0].distance < body.near }),
                  span > last, span + 1 < rows.count,
                  rows[span].height == rows[span + 1].height,
                  body.near - rows[span].distance >= 2 * bodyRadius,
                  rows[span + 1].distance - body.far >= 2 * bodyRadius,
                  rows[span...span + 1].allSatisfy({
                      body.left - $0.left >= clearance + 2 * bodyRadius &&
                      $0.right - body.right >= clearance + 2 * bodyRadius
                  }) else {
                throw RouteError.invalidLayout(layout.id)
            }
            last = span
        }
        return islands
    }

    public static let bodyRadius: Float = 0.34
    public let sourceDigest: String
    public let id: ID
    public let spawn: CangyunWalkPoint
    public let pavingStartsAt: Float

    /// The carrier has a horizontal deck even where the trajectory climbs.
    private struct FlightLayout: Decodable {
        let takeoff, landing: Float
    }

    public struct Flight: Sendable {
        public let takeoff, landing: Float
        public let startsAirborne: Bool

        public func support(at distance: Float) -> Float {
            let inside = startsAirborne ? landing - distance : min(distance - takeoff, landing - distance)
            let t = max(0, min(1, inside / 0.72 + 0.5))
            return t * t * (3 - 2 * t)
        }
    }
    public let flight: Flight?

    /// The start of the Pingxi street in the original v2 route coordinates.
    public var townEntrance: Float { pavingStartsAt }
    public var cameraSubject: OrbitCameraRig.Subject.Shape {
        if id.isObserver { return .witness }
        if id == .pingxiFlight { return .tandem }
        return roofs.isEmpty ? .traveller : .sheltered
    }
    public var extent: ClosedRange<Float> { distanceLimits }
    private let stations: [Station]
    private let roofs: [Roof]
    private let bodyBarriers, lensBarriers: [Terrace]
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
        return try decode(id, data: Data(contentsOf: url))
    }

    static func decode(_ id: ID, data: Data) throws -> Self {
        let layout = try JSONDecoder().decode(Layout.self, from: data)
        guard layout.id == id else { throw RouteError.invalidLayout(id) }
        let digest = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        return try Self(layout, digest: digest)
    }

    private init(_ layout: Layout, digest: String) throws {
        sourceDigest = digest
        let rows = layout.stations
        guard (2...256).contains(rows.count),
              rows.allSatisfy({ [$0.distance, $0.left, $0.right, $0.height].allSatisfy(\.isFinite) }),
              rows.compactMap(\.district).allSatisfy({ !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty }) else {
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
        guard start < end, rows.allSatisfy({ $0.district == nil || $0.distance <= end }),
              rows.allSatisfy({ $0.right - $0.left > 2 * clearance }) else {
            throw RouteError.invalidLayout(layout.id)
        }
        let paving: Float
        switch layout.id {
        case .pingxi:
            // The v2 terrace is compulsory. Both sides of the plinth must
            // remain passable with the full body radius on a level summit.
            guard layout.version == 2, layout.pavingStartsAt == nil, layout.islands == nil,
                  let gate = layout.townEntrance, let terrace = layout.terrace else {
                throw RouteError.invalidLayout(layout.id)
            }
            let body = terrace.expanded(by: Self.bodyRadius)
            guard terrace.left < terrace.right, terrace.near < terrace.far,
                  body.near > rows[rows.count - 2].distance, body.far < end,
                  rows.suffix(2).allSatisfy({ $0.height == rows[rows.count - 1].height &&
                      $0.left + clearance < body.left && $0.right - clearance > body.right }),
                  gate > layout.spawn.distance else {
                throw RouteError.invalidLayout(layout.id)
            }
            paving = gate
        default:
            // V3 is open across its width. V4 contains solid islands with
            // two navigable approaches, checked against individual spans below.
            guard (layout.version == 3 || layout.version == 4),
                  layout.townEntrance == nil, layout.terrace == nil,
                  rows[0].district != nil, let threshold = layout.pavingStartsAt else {
                throw RouteError.invalidLayout(layout.id)
            }
            paving = threshold
        }
        guard paving.isFinite, (start...end).contains(paving) else {
            throw RouteError.invalidLayout(layout.id)
        }
        let overhead = layout.roofs ?? []
        guard overhead.count <= 32 else { throw RouteError.invalidLayout(layout.id) }
        for roof in overhead {
            guard roof.near.isFinite, roof.far.isFinite, roof.height.isFinite, roof.near < roof.far,
                  roof.near >= rows[0].distance, roof.far <= rows[rows.count - 1].distance else {
                throw RouteError.invalidLayout(layout.id)
            }
            for (a, b) in zip(rows, rows.dropFirst()) where a.distance <= roof.far && b.distance >= roof.near {
                let slope = (b.height - a.height) / (b.distance - a.distance)
                let limit = slope >= 0 ? min(b.distance, roof.far) : max(a.distance, roof.near)
                let floor = a.height + (limit - a.distance) * slope
                guard roof.height - floor >= 1.94 else { throw RouteError.invalidLayout(layout.id) }
            }
        }
        if let ride = layout.flight {
            let startsAirborne = layout.id == .pingxiFlight
            let validBoarding = startsAirborne
                ? ride.takeoff == rows[0].distance && layout.spawn.distance + 1 < ride.landing
                : layout.id == .jiange && ride.takeoff > layout.spawn.distance + 1
            guard validBoarding, ride.takeoff.isFinite, ride.landing.isFinite,
                  ride.landing - ride.takeoff > 2, ride.landing < end - 1,
                  rows.contains(where: { $0.distance == ride.takeoff }),
                  rows.contains(where: { $0.distance == ride.landing }) else { throw RouteError.invalidLayout(layout.id) }
            flight = Flight(takeoff: ride.takeoff, landing: ride.landing, startsAirborne: startsAirborne)
        } else {
            guard layout.id != .jiange, layout.id != .pingxiFlight else { throw RouteError.invalidLayout(layout.id) }
            flight = nil
        }
        roofs = overhead
        id = layout.id
        stations = rows
        let islands = try Self.barriers(in: layout, clearance: clearance)
        bodyBarriers = islands.map { $0.expanded(by: Self.bodyRadius) }
        lensBarriers = islands.map { $0.expanded(by: OrbitCameraRig.cameraRadius) }
        spawn = layout.spawn
        pavingStartsAt = paving
        sideClearance = clearance
        distanceLimits = start...end
        // A lens is smaller than a body, so it has room wherever a body has.
        lensSideClearance = OrbitCameraRig.cameraRadius * slant
        lensDistanceLimits = (rows[0].distance + OrbitCameraRig.cameraRadius)...(rows[rows.count - 1].distance - OrbitCameraRig.cameraRadius)
        guard contains(spawn) else { throw RouteError.invalidLayout(id) }
    }

    /// Longitudinal profile shared by the road and its paved shoulder.
    /// Player placement still requires the full lateral containment check.
    public func profileHeight(at distance: Float) -> Float? {
        guard distanceLimits.contains(distance) else { return nil }
        return section(at: distance).height
    }

    public func height(at point: CangyunWalkPoint) -> Float? {
        guard contains(point) else { return nil }
        return section(at: point.distance).height
    }

    /// Every named span reachable from the normal point of entry.
    public var districts: [String] { stations.compactMap(\.district) }

    /// A new local name begins at its station and holds through the next unnamed spans.
    public func district(at distance: Float) -> String? {
        guard distanceLimits.contains(distance) else { return nil }
        return stations.last(where: { $0.distance <= distance && $0.district != nil })?.district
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

    /// Stay at the nearer dock outside the crossing. Align the waiting blade to the
    /// approaching foot before it starts travelling so boarding has no lateral cut.
    public func swordPosition(for feet: SIMD3<Float>) -> SIMD3<Float>? {
        guard let flight else { return nil }
        let d = -feet.z
        let stop = max(flight.takeoff, min(d, flight.landing))
        let row = section(at: stop)
        let centre = (row.left + row.right) * 0.5
        let share = (1 - min(1, abs(d - stop) / 1.8))
        let x = centre + (feet.x - centre) * share * share * (3 - 2 * share)
        return SIMD3(x, row.height, -stop)
    }

    /// On the approach to Pingxi, Chen stands ahead of Li on the same blade.
    /// Their feet are coplanar in flight. Beyond the landing the leading rider
    /// steps onto the path, which extends flat for a pace beyond its last station.
    /// All positions depend on distance, including after loading or backing up.
    public func sharedFlight(for feet: SIMD3<Float>) -> (leader: SIMD3<Float>, bladeOpacity: Float)? {
        guard id == .pingxiFlight, let flight else { return nil }
        let distance = -feet.z
        let advance: Float = 1.08
        if distance <= flight.landing {
            return (feet - SIMD3(0, 0, advance), 1)
        }
        func progress(_ offset: Float, _ length: Float) -> Float {
            let t = min(1, max(0, (distance - flight.landing - offset) / length))
            return t * t * (3 - 2 * t)
        }
        let ahead = distance + advance
        let end = min(ahead, distanceLimits.upperBound)
        let track = bounded(x: feet.x - 0.68, distance: end)
        let x = feet.x + (track.x - feet.x) * progress(0, 1.87)
        return (SIMD3(x, section(at: end).height, -ahead), 1 - progress(0.34, 0.94))
    }

    public func carried(_ frame: PlayFrame) -> PlayFrame {
        let pose = frame.traveller
        guard let share = flight?.support(at: -pose.position.z), share > 0 else { return frame }
        let rider = TravellerPose(position: pose.position, facing: pose.facing, gaitPhase: pose.gaitPhase,
                                  cycle: pose.cycle, playbackRate: pose.playbackRate,
                                  travelWeight: pose.travelWeight * (1 - share), lean: pose.lean * (1 - 0.62 * share))
        return PlayFrame(steps: frame.steps, traveller: rider, gaze: frame.gaze, camera: frame.camera,
                         footsteps: share >= 0.5 ? [] : frame.footsteps)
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
        let ground = 1 - (flight?.support(at: distance) ?? 0)
        return Grade(offset: stations[knot].distance - distance, before: slope(knot - 1) * ground,
                     after: slope(knot) * ground)
    }

    public func restore(_ checkpoint: CangyunWalkCheckpoint) throws -> SIMD3<Float> {
        guard checkpoint.route == id, checkpoint.facing.isFinite,
              abs(checkpoint.facing) <= 2 * .pi, let floor = height(at: checkpoint.point) else {
            throw RouteError.invalidCheckpoint(id)
        }
        return SIMD3(checkpoint.point.x, floor, -checkpoint.point.distance)
    }

    public func contains(_ point: CangyunWalkPoint) -> Bool {
        lies(point, within: distanceLimits, keeping: sideClearance) &&
            !bodyBarriers.contains { $0.contains(point) }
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
                let candidate = bounded(x: current.x + delta.x * (portion - used), distance: next)
                current = slide(from: current, to: candidate)
                if current.distance != next { return current }
                used = portion
            }
        }
        return slide(from: current, to: bounded(x: current.x + delta.x * (1 - used), distance: end))
    }

    private func slide(from a: CangyunWalkPoint, to b: CangyunWalkPoint) -> CangyunWalkPoint {
        for island in bodyBarriers {
            let result = island.slide(from: a, to: b)
            if result != b {
                // The outer wall can narrow while sliding along an end face.
                return result.distance == b.distance ? result : bounded(x: result.x, distance: result.distance)
            }
        }
        return b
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
    public func lensCeiling(at point: SIMD2<Float>) -> Float? {
        let margin = OrbitCameraRig.cameraRadius
        var lowest: Float?
        for roof in roofs where -point.y >= roof.near - margin && -point.y <= roof.far + margin {
            lowest = min(lowest ?? roof.height, roof.height)
        }
        return lowest.map { $0 - margin }
    }

    public func lensGroundHeight(at point: SIMD2<Float>) -> Float? {
        let point = CangyunWalkPoint(x: point.x, distance: -point.y)
        // Open air on both sides of the sword is part of the lens corridor
        // only. Trees begin beyond it. The extra space ends at the first
        // grove and never increases the rider's movement envelope.
        if id == .pingxiFlight, let flight, lensDistanceLimits.contains(point.distance) {
            let t = min(1, max(0, (flight.landing + 3 - point.distance) / 5))
            let span = 1.92 * t * t * (3 - 2 * t)
            let row = section(at: point.distance)
            guard point.x >= row.left + lensSideClearance - span,
                  point.x <= row.right - lensSideClearance + span else { return nil }
            return row.height
        }
        guard lies(point, within: lensDistanceLimits, keeping: lensSideClearance),
              !lensBarriers.contains(where: { $0.contains(point) }) else { return nil }
        return section(at: point.distance).height
    }
}
