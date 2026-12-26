import Foundation

public enum GearAction: Equatable, Sendable {
    case equip(GearPiece), remove(GearPiece), toggleLock(GearPiece), temper(GearPiece), melt(GearPiece)

    var expected: GearPiece {
        switch self {
        case .equip(let item), .remove(let item), .toggleLock(let item), .temper(let item), .melt(let item):
            item
        }
    }
}

public enum GearError: Error, LocalizedError, Equatable, Sendable {
    case changed, protected, fullyTempered, missingOre(Int), storageFull

    public var errorDescription: String? {
        switch self {
        case .changed: "装备已变动，请重新查看。"
        case .protected: "穿戴中或已锁定的装备不能熔炼。"
        case .fullyTempered: "此物已淬炼至最高层。"
        case .missingOre(let amount): "还缺 \(amount) 份精铁。"
        case .storageFull: "精铁仓已满，请先淬炼其他装备。"
        }
    }
}

/// Single ownership of each drop. Equipping moves no copies between lists.
public struct GearState: Codable, Equatable, Sendable {
    public static let capacity = 50
    public private(set) var items: [GearPiece] = []
    public private(set) var ore = 0
    /// Overflow is held as-is. Freeing a slot transfers it without another roll.
    public private(set) var waiting: GearPiece?
    private var drops = 0
    private var lastVictory: Int64?

    public init() {}

    /// Never put the "new" label on an older piece after melting the latest one.
    public var latestDropID: Int? { drops == 0 ? nil : drops }

    public func wearing(_ slot: GearSlot) -> GearPiece? {
        items.first { $0.equipped && $0.slot == slot }
    }

    public var bonuses: GearBonuses {
        var stats = GearBonuses()
        stats.attack = wearing(.weapon)?.bonus ?? 0
        stats.reduction = wearing(.armor)?.bonus ?? 0
        stats.technique = wearing(.relic)?.bonus ?? 0
        return stats
    }

    /// No mutation on a failed quote. Always check the current instance, not just the type of item.
    public mutating func apply(_ action: GearAction) throws -> String {
        let piece = action.expected
        guard let index = items.firstIndex(of: piece) else { throw GearError.changed }
        switch action {
        case .equip:
            guard !piece.equipped else { throw GearError.changed }
            if let worn = items.firstIndex(where: { $0.equipped && $0.slot == piece.slot }) {
                items[worn].equipped = false
            }
            items[index].equipped = true
            return "已装备 \(piece.title)"
        case .remove:
            guard piece.equipped else { throw GearError.changed }
            items[index].equipped = false
            return "已卸下 \(piece.title)"
        case .toggleLock:
            items[index].locked.toggle()
            return (items[index].locked ? "已锁定 " : "已解锁 ") + piece.title
        case .temper:
            guard let cost = piece.nextCost else { throw GearError.fullyTempered }
            guard ore >= cost else { throw GearError.missingOre(cost - ore) }
            ore -= cost
            items[index].level += 1
            return "\(items[index].title) · 消耗精铁 \(cost)"
        case .melt:
            guard !piece.equipped, !piece.locked else { throw GearError.protected }
            guard ore <= Int.max - piece.meltYield else { throw GearError.storageFull }
            ore += piece.meltYield
            items.remove(at: index)
            var receipt = "已熔炼 \(piece.title) · 获得精铁 \(piece.meltYield)"
            if let waiting {
                items.append(waiting)
                self.waiting = nil
                receipt += " · 收入 \(waiting.title)"
            }
            return receipt
        }
    }

    /// Called only by encounter settlement. A clock rewind cannot repeat a receipt.
    fileprivate mutating func collect(at now: Int64, rngState: inout UInt64) -> String {
        guard now >= 0, lastVictory.map({ now > $0 }) ?? true else {
            return "战利品未重复发放，请核对系统时间。"
        }
        lastVictory = now
        guard waiting == nil else { return "乾坤袋和代存位已满，未拾取本场战利品。" }
        guard drops < Int.max, ore <= Int.max - 2 else { return "装备或精铁仓已满，未拾取本场战利品。" }

        var rng = SeededRNG(state: rngState)
        let slots = GearSlot.allCases
        // First victories introduce the weapon, armor and relic in that order.
        let slot = drops < slots.count ? slots[drops] : slots[Int(rng.nextUInt64(upperBound: UInt64(slots.count)))]
        let grade = GearGrade.draw(using: &rng)
        let pattern = GearPattern.drop(slot: slot, grade: grade, using: &rng)
        rngState = rng.state
        drops += 1
        ore += 2
        let piece = GearPiece(id: drops, pattern: pattern, grade: grade, locked: grade.rank >= GearGrade.gold.rank)
        if items.count == Self.capacity {
            waiting = piece
            return "来不及收入乾坤袋，已代存 \(piece.title) · 精铁 +2。腾出一格即收入。"
        }
        items.append(piece)
        return "拾得 \(piece.title) · 精铁 +2"
    }

    private enum CodingKeys: CodingKey { case items, ore, waiting, drops, lastVictory }

    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        items = try c.decode([GearPiece].self, forKey: .items)
        ore = try c.decode(Int.self, forKey: .ore)
        waiting = c.contains(.waiting) ? try c.decode(GearPiece.self, forKey: .waiting) : nil
        drops = try c.decode(Int.self, forKey: .drops)
        lastVictory = c.contains(.lastVictory) ? try c.decode(Int64.self, forKey: .lastVictory) : nil

        guard ore >= 0, drops >= 0, lastVictory.map({ drops > 0 && $0 >= drops - 1 }) ?? (drops == 0),
              items.count <= Self.capacity,
              waiting.map({ items.count == Self.capacity && !$0.equipped && $0.level == 0 && $0.id == drops }) ?? true
        else {
            throw DecodingError.dataCorruptedError(forKey: .items, in: c, debugDescription: "Invalid gear ledger.")
        }
        var occupied = Set<GearSlot>()
        var previous = 0
        let all = items + (waiting.map { [$0] } ?? [])
        for item in all {
            guard item.id > previous, item.id <= drops, item.followsDropRules,
                  item.id > GearSlot.allCases.count || item.slot == GearSlot.allCases[item.id - 1],
                  (0...GearPiece.maxLevel).contains(item.level),
                  !item.equipped || occupied.insert(item.slot).inserted
            else {
                throw DecodingError.dataCorruptedError(forKey: .items, in: c, debugDescription: "Invalid gear item \(item.id).")
            }
            previous = item.id
        }
        // Unmelted pieces account for every unit. Each melted piece can only
        // raise the balance by its base yield; invested ore is never profitable.
        let maxYield = 3 + GearGrade.orange.rank * 2
        let melted = drops - all.count
        let invested = all.reduce(0) { $0 + $1.spent }
        guard drops <= Int.max / (maxYield + 2),
              ore <= 2 * drops + melted * maxYield - invested,
              melted > 0 || ore == 2 * drops - invested else {
            throw DecodingError.dataCorruptedError(forKey: .ore, in: c, debugDescription: "Unfunded forge balance.")
        }
    }
}

public extension SaveState {
    /// Persist the outcome and the RNG cursor together in the same v7 save.
    mutating func collectGearAfterVictory(at timestamp: Int64) -> String {
        gear.collect(at: timestamp, rngState: &rngState)
    }
}
