import Foundation

// MARK: - Event Configuration Model

/// 事件配置模型（使用 Int64 避免浮点误差）
public struct EventConfig: Codable, Sendable, Equatable {
    public let id: String
    public let name: String
    public let severity: EventSeverity
    public let realmMin: Int
    public let realmMax: Int
    public let threatLevel: Int64  // 0-1000，实际值 = threatLevel / 1000
    public let baseWeight: Int64   // 0-1000，实际值 = baseWeight / 1000
    public let conditions: EventConditions
    public let luckModifiers: LuckModifiers
    public let cooldown: Int
    public let chainNext: String?
    public let effects: EventEffects
    public let branches: [EventBranch]?
    
    public init(
        id: String,
        name: String,
        severity: EventSeverity,
        realmMin: Int = 0,
        realmMax: Int = 99,
        threatLevel: Int64 = 0,
        baseWeight: Int64 = 100,
        conditions: EventConditions = EventConditions(),
        luckModifiers: LuckModifiers = LuckModifiers(),
        cooldown: Int = 0,
        chainNext: String? = nil,
        effects: EventEffects = EventEffects(),
        branches: [EventBranch]? = nil
    ) {
        self.id = id
        self.name = name
        self.severity = severity
        self.realmMin = realmMin
        self.realmMax = realmMax
        self.threatLevel = threatLevel
        self.baseWeight = baseWeight
        self.conditions = conditions
        self.luckModifiers = luckModifiers
        self.cooldown = cooldown
        self.chainNext = chainNext
        self.effects = effects
        self.branches = branches
    }
}


// MARK: - Event Conditions

/// 事件触发条件
public struct EventConditions: Codable, Sendable, Equatable {
    public let timeRange: HourRange?
    public let requiresDebt: Bool?
    public let requiresBacklash: Bool?
    public let requiresDefense: Bool?
    
    public init(
        timeRange: HourRange? = nil,
        requiresDebt: Bool? = nil,
        requiresBacklash: Bool? = nil,
        requiresDefense: Bool? = nil
    ) {
        self.timeRange = timeRange
        self.requiresDebt = requiresDebt
        self.requiresBacklash = requiresBacklash
        self.requiresDefense = requiresDefense
    }
}

// MARK: - Hour Range

/// 时间范围（小时）
public struct HourRange: Codable, Sendable, Equatable {
    public let start: Int  // 0-23
    public let end: Int    // 0-23
    
    public init(start: Int, end: Int) {
        self.start = max(0, min(23, start))
        self.end = max(0, min(23, end))
    }
    
    /// 检查给定小时是否在范围内
    public func contains(hour: Int) -> Bool {
        if start <= end {
            return hour >= start && hour <= end
        } else {
            // 跨午夜的范围，如 22-6
            return hour >= start || hour <= end
        }
    }
}

// MARK: - Luck Modifiers

/// 运势修正器
public struct LuckModifiers: Codable, Sendable, Equatable {
    public let useBadMult: Bool  // true = 坏事件，false = 好事件
    public let multiplierScale: Int64  // 1000 = 1.0
    
    public init(useBadMult: Bool = false, multiplierScale: Int64 = 1000) {
        self.useBadMult = useBadMult
        self.multiplierScale = multiplierScale
    }
}

// MARK: - Event Effects

/// 事件效果（使用自定义 Decodable，缺字段默认为 0/空）
public struct EventEffects: Codable, Sendable, Equatable {
    public var deltaG: Int64
    public var deltaT: Int64
    public var deltaHP: Int64  // 0-1000，实际值 = deltaHP / 1000
    public var deltaReserve: Int64
    public var deltaY: Int64
    public var statusChanges: [String: String]
    public var reportText: String
    
    public init(
        deltaG: Int64 = 0,
        deltaT: Int64 = 0,
        deltaHP: Int64 = 0,
        deltaReserve: Int64 = 0,
        deltaY: Int64 = 0,
        statusChanges: [String: String] = [:],
        reportText: String = ""
    ) {
        self.deltaG = deltaG
        self.deltaT = deltaT
        self.deltaHP = deltaHP
        self.deltaReserve = deltaReserve
        self.deltaY = deltaY
        self.statusChanges = statusChanges
        self.reportText = reportText
    }
    
    // Custom Decodable: missing fields default to 0/empty
    private enum CodingKeys: String, CodingKey {
        case deltaG, deltaT, deltaHP, deltaReserve, deltaY, statusChanges, reportText
    }
    
    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        deltaG = try container.decodeIfPresent(Int64.self, forKey: .deltaG) ?? 0
        deltaT = try container.decodeIfPresent(Int64.self, forKey: .deltaT) ?? 0
        deltaHP = try container.decodeIfPresent(Int64.self, forKey: .deltaHP) ?? 0
        deltaReserve = try container.decodeIfPresent(Int64.self, forKey: .deltaReserve) ?? 0
        deltaY = try container.decodeIfPresent(Int64.self, forKey: .deltaY) ?? 0
        statusChanges = try container.decodeIfPresent([String: String].self, forKey: .statusChanges) ?? [:]
        reportText = try container.decodeIfPresent(String.self, forKey: .reportText) ?? ""
    }
}


// MARK: - Event Branch

/// 事件分支选项
public struct EventBranch: Codable, Sendable, Equatable {
    public let id: String
    public let name: String
    public let description: String
    public let cost: BranchCost
    public let outcome: EventEffects
    
    public init(
        id: String,
        name: String,
        description: String,
        cost: BranchCost,
        outcome: EventEffects
    ) {
        self.id = id
        self.name = name
        self.description = description
        self.cost = cost
        self.outcome = outcome
    }
}

// MARK: - Branch Cost

/// 分支消耗
public struct BranchCost: Codable, Sendable, Equatable {
    public let g: Int64?
    public let t: Int64?
    public let reserve: Int64?
    public let y: Int64?
    
    public init(g: Int64? = nil, t: Int64? = nil, reserve: Int64? = nil, y: Int64? = nil) {
        self.g = g
        self.t = t
        self.reserve = reserve
        self.y = y
    }
    
    /// 检查是否有任何消耗
    public var hasAnyCost: Bool {
        (g ?? 0) > 0 || (t ?? 0) > 0 || (reserve ?? 0) > 0 || (y ?? 0) > 0
    }
    
    /// 总消耗（用于显示）
    public var totalCost: Int64 {
        (g ?? 0) + (t ?? 0) + (reserve ?? 0) + (y ?? 0)
    }
}

// MARK: - Event Configuration File

/// 事件配置文件结构
public struct EventConfigFile: Codable, Sendable, Equatable {
    public let contentVersion: String
    public let events: [EventConfig]
    
    public init(contentVersion: String, events: [EventConfig]) {
        self.contentVersion = contentVersion
        self.events = events
    }
}
