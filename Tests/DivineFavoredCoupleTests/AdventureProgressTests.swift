import Foundation
import XCTest
@testable import GameKernel

final class AdventureProgressTests: XCTestCase {
    private let day: Int64 = 86_400

    private func checkIn(_ state: inout SaveState, at time: Int64) throws -> AdventureProgress.CheckIn {
        guard case .available(let entry) = state.progression.checkInStatus(at: time) else {
            XCTFail("Expected an available check-in at \(time)")
            throw AdventureIssue.invalidTime
        }
        try state.perform(.checkIn(entry), at: time)
        return entry
    }

    private func roundTrip(_ state: SaveState) throws -> SaveState {
        try JSONDecoder().decode(SaveState.self, from: JSONEncoder().encode(state))
    }

    private func reject(_ action: AdventureAction, _ reason: AdventureIssue, in state: inout SaveState, at time: Int64 = 0,
                        file: StaticString = #filePath, line: UInt = #line) {
        let before = state
        XCTAssertThrowsError(try state.perform(action, at: time), file: file, line: line) { error in
            XCTAssertEqual(error as? AdventureIssue, reason, file: file, line: line)
        }
        XCTAssertEqual(state, before, "The failed action must not spend insight or alter the save", file: file, line: line)
    }

    func testCheckInsRespectUTCAndCannotReplayAfterReloadOrClockRollback() throws {
        var state = SaveState()
        let original = state
        let first = try checkIn(&state, at: 2 * day - 1)
        XCTAssertEqual(first.insight, 2)
        state = try roundTrip(state)
        reject(.checkIn(first), .checkedIn, in: &state, at: day)
        reject(.checkIn(first), .clockBackwards, in: &state)
        reject(.checkIn(first), .invalidTime, in: &state, at: -1)
        reject(.checkIn(first), .offerChanged, in: &state, at: 2 * day)

        for index in 2...8 {
            let entry = try checkIn(&state, at: day * Int64(index))
            XCTAssertEqual(entry.streak, index)
            XCTAssertEqual(entry.index, (index - 1) % 7)
            state = try roundTrip(state)
        }
        XCTAssertEqual(state.progression.insight, 26)
        let late = try checkIn(&state, at: 10 * day)
        XCTAssertEqual(late.streak, 1)
        XCTAssertEqual(try roundTrip(state).progression.insight, 28)
        XCTAssertEqual(state.rngState, original.rngState)
        XCTAssertEqual(state.player, original.player)
        XCTAssertEqual(state.narrative, original.narrative)

        // Daily merit and login belong to distinct existing/new actions.
        let handler = ActionHandler()
        XCTAssertTrue(handler.execute(.claimDaily, state: &state, currentTimestamp: 10 * day).success)
        XCTAssertFalse(handler.execute(.claimDaily, state: &state, currentTimestamp: 10 * day).success)
        reject(.checkIn(late), .checkedIn, in: &state, at: 10 * day)
        XCTAssertEqual(state.progression.insight, 28)
    }

    func testPauseBadgeTracksCheckInAndEarnedButUnclaimedStoryRewards() throws {
        var state = SaveState()
        XCTAssertEqual(state.availableInsightClaims(at: day), 1)
        try state.narrative.advance(with: .openPhone)
        try state.narrative.advance(with: .repairShelter)
        XCTAssertEqual(state.availableInsightClaims(at: day), 3)
        _ = try checkIn(&state, at: day)
        try state.perform(.collect(.repairShelter), at: day)
        XCTAssertEqual(state.availableInsightClaims(at: day), 1)
        XCTAssertEqual(state.availableInsightClaims(at: 0), 1)
        try state.perform(.collect(.openPhone), at: day)
        XCTAssertEqual(state.availableInsightClaims(at: day), 0)
        XCTAssertEqual(state.availableInsightClaims(at: 2 * day), 1)
    }

    func testManyPartialStreaksAndTheLargestUTCSecondStayDecodable() throws {
        var state = SaveState()
        var timestamp: Int64 = 0
        var total = 0
        for span in [1, 3, 6, 7, 8, 14, 21, 33] {
            for _ in 0..<span {
                total += try checkIn(&state, at: timestamp).insight
                timestamp += day
            }
            timestamp += day
            state = try roundTrip(state)
            XCTAssertEqual(state.progression.insight, total)
        }
        total += try checkIn(&state, at: .max).insight
        XCTAssertEqual(try roundTrip(state).progression.insight, total)
    }

    func testEveryStoryDecisionUnlocksOnlyItsOwnRewardAndItSurvivesRelaunch() throws {
        var state = SaveState()
        for mission in NarrativeProgress.Decision.allCases {
            reject(.collect(mission), .locked, in: &state)
            try state.narrative.advance(with: mission, impression: mission == .offerMeal ? .gesture : nil)
            let narrative = state.narrative
            try state.perform(.collect(mission), at: 1)
            state = try roundTrip(state)
            XCTAssertEqual(state.narrative, narrative)
            reject(.collect(mission), .claimed, in: &state)
        }
        XCTAssertEqual(state.progression.insight, 16)
        XCTAssertEqual(state.progression.claimedMissions, state.narrative.decisions)
    }

    func testAllTwelvePathsRequireLearnedSkillsResourcesAndTheExactNextRank() throws {
        let catalog = AdventureProgress.skillCatalog
        XCTAssertEqual(catalog.count, 4 + SwordForm.allCases.count)
        for (id, skill) in catalog {
            var state = SaveState(player: PlayerState(learnedSkillIds: []))
            let first = AdventureAction.train(skillID: id, to: .practiced)
            reject(.train(skillID: "absent", to: .practiced), .unknownSkill, in: &state)
            reject(first, .unlearned, in: &state)
            state.player.learnedSkillIds = [id]
            reject(first, .insufficientInsight, in: &state)
            for mission in NarrativeProgress.Decision.allCases {
                try state.narrative.advance(with: mission)
                try state.perform(.collect(mission), at: 0)
            }
            reject(.train(skillID: id, to: .mastered), .offerChanged, in: &state)
            XCTAssertEqual(state.progression.potencyPermille(for: id), 1000)
            try state.perform(first, at: 0)
            XCTAssertEqual(state.progression.insight, 14)
            XCTAssertEqual(state.progression.potencyPermille(for: id), 1080)
            XCTAssertEqual(state.progression.trained(skill), skill)
            reject(first, .offerChanged, in: &state)
            try state.perform(.train(skillID: id, to: .refined), at: 0)
            let trained = state.progression.trained(skill)
            XCTAssertLessThan(trained.cooldown, skill.cooldown)
            XCTAssertGreaterThanOrEqual(trained.cooldown, 1)
            XCTAssertEqual(trained.cost, skill.cost)
            XCTAssertEqual(state.progression.trained(trained), trained, "An equipped skill cannot stack cooldown reductions")
            XCTAssertEqual(state.progression.insight, 9)
            let last = AdventureAction.train(skillID: id, to: .mastered)
            try state.perform(last, at: 0)
            state = try roundTrip(state)
            XCTAssertEqual(state.progression.insight, 0)
            XCTAssertEqual(state.progression.potencyPermille(for: id), 1180)
            XCTAssertEqual(state.progression.trained(skill), trained)
            reject(last, .mastered, in: &state)
        }
    }

    func testOnlyMissingProgressCanMigrateAndImpossibleLedgersFailClosed() throws {
        var state = SaveState()
        let id = EquippedSkill.goldenBell.id
        _ = try checkIn(&state, at: 0)
        try state.perform(.train(skillID: id, to: .practiced), at: 0)
        let encoded = try JSONEncoder().encode(state)
        var raw = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        let ledger = try XCTUnwrap(raw.removeValue(forKey: "progression") as? [String: Any])
        func decode(_ value: [String: Any]) throws -> SaveState {
            try JSONDecoder().decode(SaveState.self, from: JSONSerialization.data(withJSONObject: value))
        }
        for version in [6, 7] {
            raw["schemaVersion"] = version
            let old = try decode(raw)
            XCTAssertEqual(old.progression, AdventureProgress())
            XCTAssertEqual(old.player, state.player)
        }
        raw["progression"] = NSNull()
        XCTAssertThrowsError(try decode(raw))
        for (field, value): (String, Any) in [
            ("claimedMissions", ["rainy_night.open_phone"]),
            ("claimedMissions", ["rainy_night.open_phone", "rainy_night.open_phone"]),
            ("training", [id: 4]), ("training", [id: 7]), ("training", ["unknown": 2]),
            ("training", [SwordForm.breakingWaves.rawValue: 2]),
            ("lastCheckIn", ["day": 0, "streak": 0]),
            ("lastCheckIn", ["day": -1, "streak": 1]),
            ("lastCheckIn", NSNull()), ("checkInEarnings", Int.max), ("checkInEarnings", -1),
        ] {
            var invalid = ledger
            invalid[field] = value
            raw["progression"] = invalid
            XCTAssertThrowsError(try decode(raw), field)
        }
    }
}
