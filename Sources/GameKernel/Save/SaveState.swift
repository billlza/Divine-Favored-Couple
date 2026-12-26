import Foundation

public struct PlayerState: Codable, Sendable, Equatable {
    public var merit: MeritState
    public var luck: LuckScore
    public var backlash: BacklashState
    public var backlashMilli: Int64  // 1000 = 1.0R，支持 0.5R
    public var reserve: Int64
    public var yBuffer: Int64
    public var hpPermille: Int64  // 0-1000，1000 = 100% HP
    public var gachaPity: Int
    public var legendaryPity: Int
    public var character: CharacterState
    public var dailyAuguryUses: Int
    /// UTC day of the most recent paid or free reading. Older saves have only the count.
    public var lastAuguryDay: Int64?
    public var lastDailyClaimDate: Int64?  // UTC 秒
    public var concealmentUntilUtc: Int64?  // 遮掩天机有效期
    public var defenseValue: Int64  // 护道强度 0-1000
    
    /// UIOL 技能槽装配（4 槽位，nil 表示空）
    public var equippedSkills: [EquippedSkill?]
    
    /// 已学习的功法 ID 列表
    public var learnedSkillIds: [String]
    
    /// 技能冷却结束时间戳（skillId -> UTC 秒）
    public var skillCooldowns: [String: Int64]

    /// 宗门进度（等级/声望/护法/宗门任务）
    public var sect: SectProgress

    // MARK: - Codable Migration (v4)
    //
    // 注意：新增字段如果是非可选，旧存档 (v1/v2/v3) 缺 key 会导致解码失败并触发“新开档”。
    // 这里用 decodeIfPresent + 默认值保证向后兼容。
    private enum CodingKeys: String, CodingKey {
        case merit
        case luck
        case backlash
        case backlashMilli
        case reserve
        case yBuffer
        case hpPermille
        case gachaPity
        case legendaryPity
        case character
        case dailyAuguryUses
        case lastAuguryDay
        case lastDailyClaimDate
        case concealmentUntilUtc
        case defenseValue
        case equippedSkills
        case learnedSkillIds
        case skillCooldowns
        case sect
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)

        self.merit = try container.decode(MeritState.self, forKey: .merit)
        self.luck = try container.decode(LuckScore.self, forKey: .luck)
        self.backlash = try container.decode(BacklashState.self, forKey: .backlash)
        self.backlashMilli = try container.decode(Int64.self, forKey: .backlashMilli)
        self.reserve = try container.decode(Int64.self, forKey: .reserve)
        self.yBuffer = try container.decode(Int64.self, forKey: .yBuffer)
        self.hpPermille = try container.decode(Int64.self, forKey: .hpPermille)
        self.gachaPity = try container.decode(Int.self, forKey: .gachaPity)
        self.legendaryPity = try container.decode(Int.self, forKey: .legendaryPity)
        self.character = try container.decode(CharacterState.self, forKey: .character)
        self.dailyAuguryUses = try container.decode(Int.self, forKey: .dailyAuguryUses)
        self.lastAuguryDay = try container.decodeIfPresent(Int64.self, forKey: .lastAuguryDay)
        guard dailyAuguryUses >= 0, lastAuguryDay.map({ $0 >= 0 }) ?? true, backlashMilli >= 0 else {
            throw DecodingError.dataCorruptedError(
                forKey: .dailyAuguryUses, in: container, debugDescription: "Invalid augury history."
            )
        }
        self.lastDailyClaimDate = try container.decodeIfPresent(Int64.self, forKey: .lastDailyClaimDate)
        self.concealmentUntilUtc = try container.decodeIfPresent(Int64.self, forKey: .concealmentUntilUtc)
        self.defenseValue = try container.decode(Int64.self, forKey: .defenseValue)

        let defaultEquipped: [EquippedSkill?] = Array(repeating: nil, count: SkillSlot.allCases.count)
        var equipped = try container.decodeIfPresent([EquippedSkill?].self, forKey: .equippedSkills) ?? defaultEquipped
        if equipped.count < SkillSlot.allCases.count {
            equipped.append(contentsOf: Array(repeating: nil, count: SkillSlot.allCases.count - equipped.count))
        } else if equipped.count > SkillSlot.allCases.count {
            equipped = Array(equipped.prefix(SkillSlot.allCases.count))
        }
        self.equippedSkills = equipped

        self.learnedSkillIds = try container.decodeIfPresent([String].self, forKey: .learnedSkillIds)
            ?? ["sword_control", "golden_bell", "spirit_burst", "teleport"]

        self.skillCooldowns = try container.decodeIfPresent([String: Int64].self, forKey: .skillCooldowns) ?? [:]

        self.sect = try container.decodeIfPresent(SectProgress.self, forKey: .sect) ?? SectProgress()
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)

        try container.encode(merit, forKey: .merit)
        try container.encode(luck, forKey: .luck)
        try container.encode(backlash, forKey: .backlash)
        try container.encode(backlashMilli, forKey: .backlashMilli)
        try container.encode(reserve, forKey: .reserve)
        try container.encode(yBuffer, forKey: .yBuffer)
        try container.encode(hpPermille, forKey: .hpPermille)
        try container.encode(gachaPity, forKey: .gachaPity)
        try container.encode(legendaryPity, forKey: .legendaryPity)
        try container.encode(character, forKey: .character)
        try container.encode(dailyAuguryUses, forKey: .dailyAuguryUses)
        try container.encodeIfPresent(lastAuguryDay, forKey: .lastAuguryDay)
        try container.encodeIfPresent(lastDailyClaimDate, forKey: .lastDailyClaimDate)
        try container.encodeIfPresent(concealmentUntilUtc, forKey: .concealmentUntilUtc)
        try container.encode(defenseValue, forKey: .defenseValue)
        try container.encode(equippedSkills, forKey: .equippedSkills)
        try container.encode(learnedSkillIds, forKey: .learnedSkillIds)
        try container.encode(skillCooldowns, forKey: .skillCooldowns)
        try container.encode(sect, forKey: .sect)
    }

    public init(
        merit: MeritState = MeritState(),
        luck: LuckScore = LuckScore(clamped: 0),
        backlash: BacklashState = BacklashState(),
        backlashMilli: Int64 = 0,
        reserve: Int64 = 0,
        yBuffer: Int64 = 0,
        hpPermille: Int64 = 1000,
        gachaPity: Int = 0,
        legendaryPity: Int = 0,
        character: CharacterState = CharacterState(),
        dailyAuguryUses: Int = 0,
        lastDailyClaimDate: Int64? = nil,
        concealmentUntilUtc: Int64? = nil,
        defenseValue: Int64 = 0,
        equippedSkills: [EquippedSkill?] = [nil, nil, nil, nil],
        learnedSkillIds: [String] = ["sword_control", "golden_bell", "spirit_burst", "teleport"],
        skillCooldowns: [String: Int64] = [:],
        sect: SectProgress = SectProgress()
    ) {
        self.merit = merit
        self.luck = luck
        self.backlash = backlash
        self.backlashMilli = backlashMilli
        self.reserve = reserve
        self.yBuffer = yBuffer
        self.hpPermille = hpPermille
        self.gachaPity = gachaPity
        self.legendaryPity = legendaryPity
        self.character = character
        self.dailyAuguryUses = dailyAuguryUses
        self.lastDailyClaimDate = lastDailyClaimDate
        self.concealmentUntilUtc = concealmentUntilUtc
        self.defenseValue = defenseValue
        self.equippedSkills = equippedSkills
        self.learnedSkillIds = learnedSkillIds
        self.skillCooldowns = skillCooldowns
        self.sect = sect
    }
}

public struct WorldState: Codable, Sendable, Equatable {
    public var lastS3Date: Int64?  // UTC 秒
    public var rescueDeadline: Int64?  // UTC 秒
    public var isFrozen: Bool
    public var eventCooldowns: [String: Int]
    public var reports: [EventReport]
    public var threatLevel: Int64  // 0-1000

    public init(
        lastS3Date: Int64? = nil,
        rescueDeadline: Int64? = nil,
        isFrozen: Bool = false,
        eventCooldowns: [String: Int] = [:],
        reports: [EventReport] = [],
        threatLevel: Int64 = 0
    ) {
        self.lastS3Date = lastS3Date
        self.rescueDeadline = rescueDeadline
        self.isFrozen = isFrozen
        self.eventCooldowns = eventCooldowns
        self.reports = reports
        self.threatLevel = threatLevel
    }
}


public struct ShopState: Codable, Sendable, Equatable {
    public var coupons: Int64  // 天机券 T
    public var vipRate: Int64  // 800 = 0.8
    
    public init(coupons: Int64 = 0, vipRate: Int64 = 800) {
        self.coupons = coupons
        self.vipRate = vipRate
    }
}

public struct CharacterState: Codable, Sendable, Equatable {
    public var name: String
    public var mood: Int64  // 0-1000，1000 = 100%
    public var hp: Int64  // 0-1000，1000 = 100%
    public var equipmentSlots: Int

    public init(name: String = "李清然", mood: Int64 = 1000, hp: Int64 = 1000, equipmentSlots: Int = 4) {
        self.name = name
        self.mood = mood
        self.hp = hp
        self.equipmentSlots = equipmentSlots
    }
}

public struct SaveState: Codable, Sendable, Equatable {
    public static let currentVersion = 7  // v7: interaction record (once-only uses, seen lines and scenes)

    public var schemaVersion: Int
    public var luckModelVersion: Int  // LuckScore 公式版本
    public var contentVersion: String  // 事件表版本号
    public var saveId: String  // 存档唯一标识
    public var lastSaveTimestamp: Int64  // UTC 秒
    public var rngState: UInt64  // RNG 状态
    
    public var player: PlayerState
    public var world: WorldState
    public var shop: ShopState
    public var narrative: NarrativeProgress
    public var walkCheckpoint: CangyunWalkCheckpoint?
    public var interactions: InteractionRecord
    public var gear: GearState
    public var progression: AdventureProgress

    public init(
        schemaVersion: Int = SaveState.currentVersion,
        luckModelVersion: Int = 1,
        contentVersion: String = "1.0.0",
        saveId: String = UUID().uuidString,
        lastSaveTimestamp: Int64 = Int64(Date().timeIntervalSince1970),
        rngState: UInt64 = 1,
        player: PlayerState = PlayerState(),
        world: WorldState = WorldState(),
        shop: ShopState = ShopState(),
        narrative: NarrativeProgress = NarrativeProgress(),
        walkCheckpoint: CangyunWalkCheckpoint? = nil,
        interactions: InteractionRecord = InteractionRecord(),
        gear: GearState = GearState(),
        progression: AdventureProgress = AdventureProgress()
    ) {
        self.schemaVersion = schemaVersion
        self.luckModelVersion = luckModelVersion
        self.contentVersion = contentVersion
        self.saveId = saveId
        self.lastSaveTimestamp = lastSaveTimestamp
        self.rngState = rngState
        self.player = player
        self.world = world
        self.shop = shop
        self.narrative = narrative
        self.walkCheckpoint = walkCheckpoint
        self.interactions = interactions
        self.gear = gear
        self.progression = progression
    }

    private enum CodingKeys: String, CodingKey {
        case schemaVersion, luckModelVersion, contentVersion, saveId, lastSaveTimestamp, rngState
        case player, world, shop, narrative, walkCheckpoint, interactions, gear, progression
    }

    public init(from decoder: any Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        schemaVersion = try container.decode(Int.self, forKey: .schemaVersion)
        guard (1...Self.currentVersion).contains(schemaVersion) else {
            throw DecodingError.dataCorruptedError(
                forKey: .schemaVersion, in: container,
                debugDescription: "Unsupported save schema version: \(schemaVersion)"
            )
        }
        luckModelVersion = try container.decode(Int.self, forKey: .luckModelVersion)
        contentVersion = try container.decode(String.self, forKey: .contentVersion)
        saveId = try container.decode(String.self, forKey: .saveId)
        lastSaveTimestamp = try container.decode(Int64.self, forKey: .lastSaveTimestamp)
        guard lastSaveTimestamp >= 0 else {
            throw DecodingError.dataCorruptedError(
                forKey: .lastSaveTimestamp, in: container,
                debugDescription: "Save timestamps must be nonnegative UTC seconds."
            )
        }
        rngState = try container.decode(UInt64.self, forKey: .rngState)
        player = try container.decode(PlayerState.self, forKey: .player)
        world = try container.decode(WorldState.self, forKey: .world)
        shop = try container.decode(ShopState.self, forKey: .shop)
        if schemaVersion >= 5 {
            narrative = try container.decode(NarrativeProgress.self, forKey: .narrative)
        } else {
            narrative = NarrativeProgress()
        }
        if schemaVersion >= 6 {
            walkCheckpoint = try container.decodeIfPresent(CangyunWalkCheckpoint.self, forKey: .walkCheckpoint)
            if let checkpoint = walkCheckpoint {
                _ = try CangyunWalkRoute.load(checkpoint.route).restore(checkpoint)
            }
        } else {
            walkCheckpoint = nil
        }
        if schemaVersion >= 7 {
            interactions = try container.decode(InteractionRecord.self, forKey: .interactions)
        } else {
            interactions = InteractionRecord()
        }
        // Older v7 saves predate these ledgers. An absent key is an empty
        // history. Explicit nulls and invalid receipts must fail the load.
        gear = container.contains(.gear) ? try container.decode(GearState.self, forKey: .gear) : GearState()
        progression = container.contains(.progression)
            ? try container.decode(AdventureProgress.self, forKey: .progression)
            : AdventureProgress()
        try progression.validate(narrative: narrative, learnedSkillIDs: player.learnedSkillIds)
    }
}
