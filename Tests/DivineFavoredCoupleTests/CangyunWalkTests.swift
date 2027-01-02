import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

final class CangyunWalkTests: XCTestCase {
    func testForwardInputCanFollowTheSlopingWestWallAtTheTownGate() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let start = CangyunWalkPoint(x: -0.18, distance: 13.201722)
        var point = start
        for _ in 0..<120 {
            point = route.move(from: point, by: SIMD2(0, 0.04))
            XCTAssertTrue(route.contains(point))
        }
        XCTAssertGreaterThan(point.distance - start.distance, 4.7)
    }

    func testAuthoredRouteHasContinuousGroundInBothDirections() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        var point = route.spawn
        for sign: Float in [1, -1] {
            for _ in 0..<1800 {
                point = route.move(from: point, by: SIMD2(0.01 * sign, 0.036 * sign))
                XCTAssertTrue(route.contains(point))
                XCTAssertNotNil(route.height(at: point))
            }
        }
    }

    func testWanqingPorchKeepsTheTimberBelowBothApproaches() throws {
        let route = try CangyunWalkRoute.load(.wanqing)
        // Front edge and top of the original timber in the packed landscape.
        let threshold: Float = -0.9287
        let top: Float = 0.2712
        for direction: Float in [-1, 1] {
            let start = CangyunWalkPoint(x: 0, distance: threshold - direction * 0.51)
            XCTAssertTrue(route.contains(start))
            var point = start
            var floor = try XCTUnwrap(route.height(at: point))
            for step in 1...102 {
                point = route.move(from: point, by: SIMD2(0, direction * 0.01))
                let next = try XCTUnwrap(route.height(at: point))
                XCTAssertGreaterThanOrEqual((next - floor) * direction, -1e-6)
                XCTAssertLessThanOrEqual(abs(next - floor), 0.0042)
                floor = next
                if step == 51 {
                    XCTAssertEqual(point.distance, threshold, accuracy: 0.00001)
                    XCTAssertLessThanOrEqual(top - floor, 0.175)
                    let checkpoint = CangyunWalkCheckpoint(route: .wanqing, point: point, facing: 0)
                    let stored = try JSONEncoder().encode(checkpoint)
                    let restored = try route.restore(JSONDecoder().decode(CangyunWalkCheckpoint.self, from: stored))
                    XCTAssertEqual(restored.y, floor, accuracy: 0.00001)
                }
            }
            XCTAssertEqual(point.distance, threshold + direction * 0.51, accuracy: 0.00001)
        }
    }

    func testLargeStepsStopAtWallsAndRouteEnds() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        for delta in [SIMD2<Float>(100, 0), SIMD2(-100, 0), SIMD2(0, -100)] {
            let point = route.move(from: route.spawn, by: delta)
            XCTAssertTrue(route.contains(point))
            XCTAssertLessThan(abs(point.x), 7)
            XCTAssertGreaterThan(point.distance, -8)
            XCTAssertLessThan(point.distance, 36)
        }
        for x: Float in [0, -100] {
            let ridge = route.move(from: route.spawn, by: SIMD2(x, 100))
            XCTAssertTrue(route.contains(ridge))
            XCTAssertLessThan(abs(ridge.x), 7)
            XCTAssertEqual(ridge.distance, 95.6, accuracy: 0.001)
            let end = route.move(from: route.spawn, by: SIMD2(x, 200))
            XCTAssertTrue(route.contains(end))
            XCTAssertEqual(end.distance, 166 - CangyunWalkRoute.bodyRadius, accuracy: 0.001)
            XCTAssertEqual(route.move(from: end, by: SIMD2(0, 1)), end)
        }
    }

    func testSidewaysSweepCannotSkipANarrowerIntermediateCrossSection() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let start = CangyunWalkPoint(x: -2.06, distance: -7.5)
        XCTAssertTrue(route.contains(start))
        let end = route.move(from: start, by: SIMD2(4.9, 42.0))
        XCTAssertTrue(route.contains(end))
        // Inspect the complete accepted displacement, including its edge-slide.
        XCTAssertLessThan(end.distance, 36)
    }

    func testNonfiniteDisplacementAndInvalidCheckpointAreRejected() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        XCTAssertEqual(route.move(from: route.spawn, by: SIMD2(.nan, .infinity)), route.spawn)
        for point in [CangyunWalkPoint(x: .nan, distance: 0), CangyunWalkPoint(x: 100, distance: 0),
                      CangyunWalkPoint(x: 0, distance: 99)] {
            XCTAssertThrowsError(try route.restore(.init(route: .pingxi, point: point, facing: 0)))
        }
    }

    func testCheckpointUsesAuthoredFloorAndSurvivesSaveRoundTrip() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let point = route.move(from: route.spawn, by: SIMD2(1, 12))
        let checkpoint = CangyunWalkCheckpoint(route: .pingxi, point: point, facing: 1.2)
        var save = SaveState()
        save.walkCheckpoint = checkpoint
        let data = try JSONEncoder().encode(save)
        let loaded = try JSONDecoder().decode(SaveState.self, from: data)
        XCTAssertEqual(loaded.walkCheckpoint, checkpoint)
        XCTAssertEqual(try route.restore(checkpoint).y, try XCTUnwrap(route.height(at: point)))
    }

    func testVersionFiveKeepsOpeningStoryAndHasNoWalkCheckpoint() throws {
        var state = SaveState()
        try state.narrative.advance(with: .openPhone)
        state.schemaVersion = 5
        let loaded = try JSONDecoder().decode(SaveState.self, from: JSONEncoder().encode(state))
        XCTAssertEqual(loaded.narrative, state.narrative)
        XCTAssertNil(loaded.walkCheckpoint)
    }

    func testNovelStopsKeepOrderAndSeparateTheTwoChapter583Entries() throws {
        XCTAssertEqual(CangyunJourney.stops.map(\.id), [
            "wanqing", "mountain_patrol", "qingyun", "qingyun_duel", "tianquan", "ascendant_lodge",
            "jiange", "wetland", "lingxi", "longteng", "dead_site", "linchuan", "blood_kiln",
            "sect_sendoff", "zhongzhou", "ruins", "wilds", "sect_standoff", "rosy_cliff",
            "soul_edge", "dragon_breath", "jade_report", "ghost_disc", "vacant_court", "wall_strike", "yang_mirror", "hidden_sign", "immortal_array", "silent_news", "closed_city", "broken_illusion", "two_lamps", "jade_boxes", "one_use", "twin_manuals", "four_patients", "crystal_crossing", "yaochi_cell", "sword_tomb", "soul_bloom", "hunt_briefing", "summit_post", "quiet_reply", "array_edge", "silent_peak", "intercept", "dragon_lake", "returned_gift", "star_chart", "auction", "spirit_sight", "reversed_rite", "ember_arm", "osaka_height", "soul_visit", "pepper_memory", "roving_healers", "hidden_errand",
            "strange_ingredient", "jiange_assembly", "yaochi_furnace", "lingxi_storm", "lost_disciple",
            "dan_ruins", "sky_trace", "phoenix_litter", "council", "yaochi_garden",
            "yaochi_elixir", "shelter", "spring_witness", "two_skies", "moon_rescue", "held_answer", "bait_plan", "bare_scroll", "clear_pool", "soul_lamp", "inverted_pool", "parting_bank", "river_pass", "returning_flame", "muted_jade", "zhenwu_array", "zhenwu", "needle_light", "black_tide", "roof_watch", "black_saber", "scarred_gate", "qingfeng_visit", "unfamiliar_jade", "night_dispatch", "street_supper", "quiet_mirror", "golden_flame", "black_smoke", "chorus", "elder_warning", "closed_week", "stitched_turtle", "unraised_hand", "rain_stag", "sword_praise", "grey_omen", "sky_barge", "tiger_spire",
            "thunder_basin", "peach_isle", "vault", "yueying", "spirit_mine", "cangbo", "nightclub",
            "pingxi_flight", "pingxi", "hunter_house", "youdu", "tiger_sword", "demon_tower",
            "undercourt", "north_gate", "wedding", "farewell", "canglan", "soul_room", "gate_mirror",
            "fire_bridge", "thunder_prison", "execution_dais", "cloud_kiosk", "kunlun_peak",
            "tower_city", "coliseum", "arena_final", "gale", "sea_palace", "abyss", "night_camp",
            "lotus_sea", "ascension_desk", "heaven_gate", "century_avenue", "sword_mist", "daluo",
        ])
        let stops = CangyunJourney.stops
        XCTAssertEqual(stops.map(\.walkingRoute), CangyunWalkRoute.ID.allCases)
        XCTAssertEqual(Set(stops.map(\.source)).count, stops.count)
        let canglan = try XCTUnwrap(stops.first { $0.walkingRoute == .canglan })
        let fireBridge = try XCTUnwrap(stops.first { $0.walkingRoute == .fireBridge })
        XCTAssertEqual(canglan.source.lastPathComponent, "7543642306637726233")
        XCTAssertTrue(canglan.chapter.contains("你也配"))
        XCTAssertEqual(fireBridge.source.lastPathComponent, "7576653273092850201")
        XCTAssertTrue(fireBridge.chapter.contains("火毒之桥"))
        let pingxi = try XCTUnwrap(stops.first { $0.walkingRoute == .pingxi })
        XCTAssertEqual(pingxi.source.lastPathComponent, "7516192458456171070")
        XCTAssertTrue(pingxi.chapter.contains("民女刘翠娥"))
    }
}
