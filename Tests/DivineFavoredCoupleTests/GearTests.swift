import XCTest
@testable import GameKernel

final class GearTests: XCTestCase {
    private func loot(_ count: Int, seed: UInt64 = 2) -> SaveState {
        var state = SaveState(rngState: seed)
        for i in 0..<count { _ = state.collectGearAfterVictory(at: Int64(i + 1)) }
        return state
    }

    func testGradeOrderAndRareThresholdsForAllThreeSlots() throws {
        XCTAssertEqual(GearGrade.allCases.map(\.name).joined(), "白绿蓝紫灰靛青金红橙")
        for (rank, grade) in GearGrade.allCases.enumerated() {
            XCTAssertEqual(rank, grade.rank)
            var rng = SeededRNG(seed: 3)
            for slot in GearSlot.allCases {
                let pattern = GearPattern.drop(slot: slot, grade: grade, using: &rng)
                XCTAssertEqual(pattern.slot, slot)
            }
        }
        // First seeded ticket lands exactly on the lower boundary of each rare grade.
        for (seed, grade) in [(4474, GearGrade.gold), (3247, .red), (86525, .orange)] {
            let state = loot(1, seed: UInt64(seed))
            let sword = try XCTUnwrap(state.gear.items.first)
            XCTAssertEqual(sword.grade, grade)
            XCTAssertTrue(sword.locked)
        }
        let all = loot(50)
        XCTAssertEqual(all.gear.items.prefix(3).map(\.slot), [.weapon, .armor, .relic])
        XCTAssertTrue(Set(all.gear.items.map(\.pattern)).isSuperset(of: [.ironSword, .blackScale, .plainString]))
    }

    func testReplayingATimestampOrReloadCannotChangeTheRoll() throws {
        var state = loot(3)
        let before = state
        var restored = try JSONDecoder().decode(SaveState.self, from: JSONEncoder().encode(state))
        for timestamp: Int64 in [-1, 0, 2, 3] {
            _ = state.collectGearAfterVictory(at: timestamp)
            XCTAssertEqual(state, before)
        }
        XCTAssertEqual(state.collectGearAfterVictory(at: 4), restored.collectGearAfterVictory(at: 4))
        XCTAssertEqual(state, restored)
    }

    func testAllThreeSlotsAndAWeaponSwapAffectExactlyTheirCombatStats() throws {
        var bag = loot(30).gear
        for piece in bag.items.prefix(3) { _ = try bag.apply(.equip(piece)) }
        let first = bag.items[0]
        let next = try XCTUnwrap(bag.items.dropFirst().first { $0.slot == .weapon })
        let stats = bag.bonuses
        XCTAssertEqual(stats.outgoing(100, skill: false), 100 + first.bonus)
        XCTAssertEqual(stats.outgoing(100, skill: true), 100 + first.bonus + bag.items[2].bonus)
        XCTAssertEqual(stats.incoming(100), Int32(100 - bag.items[1].bonus))
        _ = try bag.apply(.equip(next))
        XCTAssertEqual(bag.wearing(.weapon)?.id, next.id)
        XCTAssertFalse(bag.items[0].equipped)
        XCTAssertEqual(bag.items.filter(\.equipped).count, 3)
        for piece in bag.items.filter(\.equipped) { _ = try bag.apply(.remove(piece)) }
        XCTAssertEqual(bag.bonuses, GearBonuses())
    }

    func testTemperConsumesOreAtEveryStepAndStaleOrUnfundedQuotesDoNothing() throws {
        var bag = loot(15).gear
        XCTAssertEqual(bag.ore, 30)
        for stage in 1...5 {
            let piece = bag.items[0]
            XCTAssertEqual(piece.grade, .white)
            XCTAssertEqual(piece.nextCost, stage * 2)
            _ = try bag.apply(.temper(piece))
            XCTAssertEqual(bag.items[0].bonus, piece.bonus + 2)
            XCTAssertEqual(bag.items[0].level, stage)
            XCTAssertEqual(bag.ore, 30 - stage * (stage + 1))
            try assertRefused(.temper(piece), .changed, in: &bag)
        }
        XCTAssertNil(bag.items[0].nextCost)
        try assertRefused(.temper(bag.items[0]), .fullyTempered, in: &bag)
        let price = try XCTUnwrap(bag.items[1].nextCost)
        try assertRefused(.temper(bag.items[1]), .missingOre(price), in: &bag)
        let receipt = bag.items[0]
        _ = try bag.apply(.melt(receipt))
        XCTAssertEqual(bag.ore, 18, "base 3 plus half of 30 invested")
        try assertRefused(.melt(receipt), .changed, in: &bag)
    }

    func testProtectedItemsAndMeltAfterUnlockRequireCurrentQuote() throws {
        var bag = loot(3).gear
        let starting = bag.items[0]
        _ = try bag.apply(.toggleLock(starting))
        try assertRefused(.melt(starting), .changed, in: &bag)
        try assertRefused(.melt(bag.items[0]), .protected, in: &bag)
        _ = try bag.apply(.toggleLock(bag.items[0]))
        _ = try bag.apply(.equip(bag.items[0]))
        try assertRefused(.melt(bag.items[0]), .protected, in: &bag)
        _ = try bag.apply(.remove(bag.items[0]))
        _ = try bag.apply(.melt(bag.items[0]))
        XCTAssertEqual(bag.items.map(\.id), [2, 3])
        _ = try bag.apply(.melt(bag.items[1]))
        XCTAssertFalse(bag.items.contains { $0.id == bag.latestDropID })
    }

    func testFullBagKeepsTheReservedDropAcrossReloadUntilASlotOpens() throws {
        let before = loot(GearState.capacity + 1)
        var state = try JSONDecoder().decode(SaveState.self, from: JSONEncoder().encode(before))
        let waiting = try XCTUnwrap(state.gear.waiting)
        XCTAssertEqual(before, state)
        let message = state.collectGearAfterVictory(at: 78)
        XCTAssertTrue(message.contains("已满"))
        XCTAssertEqual(state.rngState, before.rngState)
        XCTAssertEqual(state.gear.waiting, waiting)
        XCTAssertEqual(state.gear.ore, before.gear.ore)
        _ = try state.gear.apply(.melt(state.gear.items[0]))
        XCTAssertEqual(state.gear.items.count, GearState.capacity)
        XCTAssertEqual(state.gear.items.last, waiting)
        XCTAssertNil(state.gear.waiting)
        let data = try JSONEncoder().encode(state)
        XCTAssertEqual(try JSONDecoder().decode(SaveState.self, from: data), state)
    }

    func testRejectsInvalidInstancesAndImpossibleBalancesInsteadOfResetting() throws {
        let data = try JSONEncoder().encode(loot(20).gear)
        let initial = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let items = try XCTUnwrap(initial["items"] as? [[String: Any]])
        let index = try XCTUnwrap(items.dropFirst().firstIndex { $0["pattern"] as? String == "ironSword" })
        func reject(_ key: String, _ value: Any) throws {
            var record = initial
            record[key] = value
            let bad = try JSONSerialization.data(withJSONObject: record)
            XCTAssertThrowsError(try JSONDecoder().decode(GearState.self, from: bad))
        }
        try reject("ore", -1)
        try reject("ore", 41)
        try reject("waiting", items[0])
        try reject("lastVictory", NSNull())
        for (key, value) in [("id", 0 as Any), ("grade", "gold"), ("pattern", "bogus"), ("level", 6)] {
            var changed = items
            changed[0][key] = value
            try reject("items", changed)
        }
        var worn = items
        worn[0]["equipped"] = true
        worn[index]["equipped"] = true
        try reject("items", worn)
        worn[index] = items[0]
        try reject("items", worn)
    }

    private func assertRefused(_ action: GearAction, _ problem: GearError, in bag: inout GearState) throws {
        let before = bag
        XCTAssertThrowsError(try bag.apply(action)) { XCTAssertEqual($0 as? GearError, problem) }
        XCTAssertEqual(before, bag)
    }
}
