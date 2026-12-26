import Foundation

/// Equipment has its own scale. Do not use gacha rarity to sort or price it.
public enum GearGrade: String, CaseIterable, Codable, Sendable {
    case white, green, blue, purple, grey, indigo, cyan, gold, red, orange

    public var name: String {
        switch self {
        case .white: "白"
        case .green: "绿"
        case .blue: "蓝"
        case .purple: "紫"
        case .grey: "灰"
        case .indigo: "靛"
        case .cyan: "青"
        case .gold: "金"
        case .red: "红"
        case .orange: "橙"
        }
    }

    /// The ordinal is derived from the declared order, never from the material's RGB value.
    public var rank: Int { Self.allCases.prefix { $0 != self }.count }

    /// Uniform roll on 0..<100_000, in cumulative order. The last three occupy 30, 8 and 2 tickets.
    static func draw(using rng: inout SeededRNG) -> Self {
        switch rng.nextUInt64(upperBound: 100_000) {
        case 0..<50_000: .white
        case ..<75_000: .green
        case ..<88_000: .blue
        case ..<95_000: .purple
        case ..<98_000: .grey
        case ..<99_400: .indigo
        case ..<99_960: .cyan
        case ..<99_990: .gold
        case ..<99_998: .red
        default: .orange
        }
    }
}

public enum GearSlot: String, CaseIterable, Codable, Sendable {
    case weapon, armor, relic

    public var title: String {
        switch self {
        case .weapon: "武器"
        case .armor: "防具"
        case .relic: "法宝"
        }
    }

    public var effect: String {
        switch self {
        case .weapon: "攻击"
        case .armor: "减伤"
        case .relic: "招式增伤"
        }
    }
}

public enum GearPattern: String, Codable, Sendable {
    case ironSword, blackScale, plainString
    case quilt, mirror
    case beads, banner

    public var slot: GearSlot {
        switch self {
        case .ironSword, .blackScale, .plainString: .weapon
        case .quilt, .mirror: .armor
        case .beads, .banner: .relic
        }
    }

    public var name: String {
        switch self {
        case .ironSword: "铁剑"
        case .blackScale: "黑鳞剑"
        case .plainString: "素弦剑"
        case .quilt: "夹棉护衣"
        case .mirror: "护心镜"
        case .beads: "串珠"
        case .banner: "阵旗"
        }
    }

    static func drop(slot: GearSlot, grade: GearGrade, using rng: inout SeededRNG) -> Self {
        switch slot {
        case .weapon:
            if grade == .white { return .ironSword }
            return rng.nextUInt64(upperBound: 2) == 0 ? .blackScale : .plainString
        case .armor: return grade == .white ? .quilt : .mirror
        case .relic: return grade == .white ? .beads : .banner
        }
    }
}

/// A visible item also serves as the confirmation snapshot. Revalidate it before charging or melting.
public struct GearPiece: Identifiable, Codable, Equatable, Sendable {
    public let id: Int
    public let pattern: GearPattern
    public let grade: GearGrade
    public internal(set) var level = 0
    public internal(set) var equipped = false
    public internal(set) var locked = false

    public var slot: GearSlot { pattern.slot }
    public var title: String { "\(grade.name) · \(pattern.name) +\(level)" }
    public static let maxLevel = 5

    public var bonus: Int { 3 + grade.rank * 3 + level * 2 }
    public var nextBonus: Int? { level == Self.maxLevel ? nil : bonus + 2 }
    public var nextCost: Int? { level == Self.maxLevel ? nil : cost(of: level + 1) }

    private func cost(of stage: Int) -> Int { stage * 2 + grade.rank }

    /// The base yield is independent of previous upgrades. Only half the spent ore can return.
    var spent: Int { (0..<level).reduce(0) { $0 + cost(of: $1 + 1) } }
    public var meltYield: Int { 3 + grade.rank * 2 + spent / 2 }

    var followsDropRules: Bool {
        switch pattern {
        case .ironSword, .quilt, .beads: grade == .white
        case .blackScale, .plainString, .mirror, .banner: grade != .white
        }
    }
}

public struct GearBonuses: Equatable, Sendable {
    public internal(set) var attack = 0
    public internal(set) var reduction = 0
    public internal(set) var technique = 0

    public init() {}

    /// Combat hits only. Round once after summing weapon and relic percentages.
    public func outgoing(_ base: Int, skill: Bool) -> Int {
        let percent = attack + (skill ? technique : 0)
        // Keep rounding consistent for one-point hits and avoid overflow for outlier callers.
        let (total, overflow) = base.addingReportingOverflow(
            base / 100 * percent + (base % 100 * percent + 50) / 100
        )
        return overflow ? Int.max : total
    }

    public func incoming(_ base: Int32) -> Int32 {
        guard base > 0 else { return 0 }
        return max(1, Int32((Int64(base) * Int64(100 - reduction) + 50) / 100))
    }
}
