// SectProgress.swift
// 宗门系统（MVP）：等级/声望/护法/每日宗门任务
//
// 目标：
// - 数据可持久化（SaveState）
// - 逻辑可复算（纯函数/可测试）
// - UI 可消费（进度/奖励/可领取）

import Foundation

// MARK: - Sect Models

/// 宗门进度（玩家视角）
public struct SectProgress: Codable, Sendable, Equatable {
    public var sectId: String
    public var sectName: String

    /// 宗门等级（1..）
    public var level: Int
    /// 声望（累计）
    public var reputation: Int64

    /// 宗门任务线阶段（MVP）
    /// - 1 表示已入门（有任务线）；0/负数视为未初始化，会在 decode 时归一化为 1。
    public var questStage: Int

    /// 今日计数器（用于任务线/统计；key = `SectTaskTrigger.rawValue`）
    public var dailyCounters: [String: Int]

    /// 护法名册
    public var guardians: [SectGuardian]

    /// 今日宗门任务
    public var dailyTasks: [SectTask]
    /// 上次刷新 dayKey（UTC 天）
    public var lastDailyRefreshDayKey: Int64?

    public init(
        sectId: String = "cangyun_sect",
        sectName: String = "苍云宗",
        level: Int = 1,
        reputation: Int64 = 0,
        questStage: Int = 1,
        dailyCounters: [String: Int] = [:],
        guardians: [SectGuardian] = SectGuardian.defaults,
        dailyTasks: [SectTask] = [],
        lastDailyRefreshDayKey: Int64? = nil
    ) {
        self.sectId = sectId
        self.sectName = sectName
        self.level = max(1, level)
        self.reputation = max(0, reputation)
        self.questStage = max(1, questStage)
        self.dailyCounters = dailyCounters
        self.guardians = guardians
        self.dailyTasks = dailyTasks
        self.lastDailyRefreshDayKey = lastDailyRefreshDayKey
    }

    // MARK: - Codable Migration (forward-compatible)
    //
    // 注意：SectProgress 会被写入存档（SaveState.v4+）。
    // 后续新增字段时必须 decodeIfPresent + 默认值，避免旧存档解码失败。
    private enum CodingKeys: String, CodingKey {
        case sectId
        case sectName
        case level
        case reputation
        case questStage
        case dailyCounters
        case guardians
        case dailyTasks
        case lastDailyRefreshDayKey
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)

        self.sectId = try c.decodeIfPresent(String.self, forKey: .sectId) ?? "cangyun_sect"
        self.sectName = try c.decodeIfPresent(String.self, forKey: .sectName) ?? "苍云宗"

        let lvl = try c.decodeIfPresent(Int.self, forKey: .level) ?? 1
        self.level = max(1, lvl)

        let rep = try c.decodeIfPresent(Int64.self, forKey: .reputation) ?? 0
        self.reputation = max(0, rep)

        let stage = try c.decodeIfPresent(Int.self, forKey: .questStage) ?? 1
        self.questStage = max(1, stage)

        let counters = try c.decodeIfPresent([String: Int].self, forKey: .dailyCounters) ?? [:]
        // sanitize
        self.dailyCounters = counters.mapValues { max(0, $0) }

        self.guardians = try c.decodeIfPresent([SectGuardian].self, forKey: .guardians) ?? SectGuardian.defaults
        self.dailyTasks = try c.decodeIfPresent([SectTask].self, forKey: .dailyTasks) ?? []
        self.lastDailyRefreshDayKey = try c.decodeIfPresent(Int64.self, forKey: .lastDailyRefreshDayKey)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(sectId, forKey: .sectId)
        try c.encode(sectName, forKey: .sectName)
        try c.encode(level, forKey: .level)
        try c.encode(reputation, forKey: .reputation)
        try c.encode(questStage, forKey: .questStage)
        try c.encode(dailyCounters, forKey: .dailyCounters)
        try c.encode(guardians, forKey: .guardians)
        try c.encode(dailyTasks, forKey: .dailyTasks)
        try c.encodeIfPresent(lastDailyRefreshDayKey, forKey: .lastDailyRefreshDayKey)
    }

    // MARK: - Derived

    /// 可任命护法槽位数（等级提升解锁）
    public var maxGuardianSlots: Int {
        // L1=1, L2=2, L3+=3
        min(3, 1 + max(0, level - 1))
    }

    public var assignedGuardians: [SectGuardian] {
        guardians.filter { $0.isAssigned }
    }

    /// 下一等级所需声望（nil 表示无上限/暂未定义）
    public var nextLevelRequirement: Int64? {
        let next = level + 1
        return SectProgress.reputationRequired(for: next)
    }

    // MARK: - Sect Questline (MVP)

    public struct QuestStepStatus: Sendable, Equatable {
        public let stage: Int
        public let title: String
        public let objective: String
        public let progress: String
    }

    public struct QuestAdvanceResult: Sendable, Equatable {
        public let fromStage: Int
        public let toStage: Int
        public let title: String
        public let body: String
        public let deltas: Deltas
        public let reputationGained: Int64
        public let didLevelUp: Bool
        public let newLevel: Int
    }

    public func currentQuestStepStatus() -> QuestStepStatus {
        func c(_ t: SectTaskTrigger) -> Int { dailyCounters[t.rawValue] ?? 0 }

        switch max(1, questStage) {
        case 1:
            return QuestStepStatus(
                stage: 1,
                title: "入门礼",
                objective: "领取日功德 1 次；施放功法 2 次。",
                progress: "日功德 \(min(c(.claimDaily), 1))/1 · 功法 \(min(c(.castSkill), 2))/2"
            )
        case 2:
            return QuestStepStatus(
                stage: 2,
                title: "巡山录",
                objective: "处理今日事件 2 次；护道演练 1 次。",
                progress: "事件 \(min(c(.eventOccurred), 2))/2 · 护道 \(min(c(.activateDefense), 1))/1"
            )
        case 3:
            return QuestStepStatus(
                stage: 3,
                title: "问心一卦",
                objective: "做出分支选择 1 次；完成推演 1 次。",
                progress: "选择 \(min(c(.chooseBranch), 1))/1 · 推演 \(min(c(.useAugury), 1))/1"
            )
        case 4:
            return QuestStepStatus(
                stage: 4,
                title: "回禀复命",
                objective: "领取宗门事务奖励 2 次。",
                progress: "领取 \(min(c(.claimSectTask), 2))/2"
            )
        default:
            return QuestStepStatus(
                stage: questStage,
                title: "宗门大道",
                objective: "任务线暂告一段落（MVP）。",
                progress: "—"
            )
        }
    }

    /// 检查并推进宗门任务线（事件链）
    /// - 返回：若阶段推进，则返回一次“任务线事件”（由上层写入战报/UI），否则 nil。
    public mutating func checkAndAdvanceQuestline(currentTimestamp: Int64) -> QuestAdvanceResult? {
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)

        func c(_ t: SectTaskTrigger) -> Int { dailyCounters[t.rawValue] ?? 0 }
        let oldLevel = level

        switch questStage {
        case 1:
            let ok = c(.claimDaily) >= 1 && c(.castSkill) >= 2
            guard ok else { return nil }
            questStage = 2
            let rep: Int64 = 60
            reputation = max(0, reputation + rep)
            updateLevelIfNeeded()
            return QuestAdvanceResult(
                fromStage: 1,
                toStage: 2,
                title: "入门礼成",
                body: "你以日课稳住根基，又以功法打磨灵路。宗门认可你的“可教”。",
                deltas: Deltas(g: 15, t: 0, hp: 0, reserve: 20, y: 10),
                reputationGained: rep,
                didLevelUp: level != oldLevel,
                newLevel: level
            )
        case 2:
            let ok = c(.eventOccurred) >= 2 && c(.activateDefense) >= 1
            guard ok else { return nil }
            questStage = 3
            let rep: Int64 = 80
            reputation = max(0, reputation + rep)
            updateLevelIfNeeded()
            return QuestAdvanceResult(
                fromStage: 2,
                toStage: 3,
                title: "巡山归来",
                body: "你将今日异动整理成册，并以护道稳固洞府。护法点头，允你更进一步。",
                deltas: Deltas(g: 0, t: 0, hp: 0, reserve: 35, y: 12),
                reputationGained: rep,
                didLevelUp: level != oldLevel,
                newLevel: level
            )
        case 3:
            let ok = c(.chooseBranch) >= 1 && c(.useAugury) >= 1
            guard ok else { return nil }
            questStage = 4
            let rep: Int64 = 100
            reputation = max(0, reputation + rep)
            updateLevelIfNeeded()
            return QuestAdvanceResult(
                fromStage: 3,
                toStage: 4,
                title: "卦象已明",
                body: "问心一卦，知进退；一念抉择，立道心。长老赐下薄礼，命你回禀复命。",
                deltas: Deltas(g: 20, t: 1, hp: 0, reserve: 10, y: 0),
                reputationGained: rep,
                didLevelUp: level != oldLevel,
                newLevel: level
            )
        case 4:
            let ok = c(.claimSectTask) >= 2
            guard ok else { return nil }
            questStage = 5
            let rep: Int64 = 140
            reputation = max(0, reputation + rep)
            updateLevelIfNeeded()
            return QuestAdvanceResult(
                fromStage: 4,
                toStage: 5,
                title: "复命在册",
                body: "宗门事毕，功勋入册。你的名字被写入苍云宗的卷宗之中。",
                deltas: Deltas(g: 40, t: 0, hp: 0, reserve: 25, y: 25),
                reputationGained: rep,
                didLevelUp: level != oldLevel,
                newLevel: level
            )
        default:
            return nil
        }
    }

    // MARK: - Daily Tasks

    /// 按需刷新每日宗门任务
    public mutating func refreshDailyTasksIfNeeded(currentTimestamp: Int64) {
        let dayKey = currentTimestamp / 86_400
        guard lastDailyRefreshDayKey != dayKey else { return }
        lastDailyRefreshDayKey = dayKey
        dailyCounters = [:]
        dailyTasks = SectProgress.generateDailyTasks(dayKey: dayKey, level: level)
    }

    /// 记录一次“系统动作”（用于推进宗门任务）
    public mutating func recordAction(_ action: GameAction, currentTimestamp: Int64) {
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)

        switch action {
        case .claimDaily:
            advanceTasks(trigger: .claimDaily, amount: 1)
        case .useAugury:
            advanceTasks(trigger: .useAugury, amount: 1)
        case .activateDefense:
            advanceTasks(trigger: .activateDefense, amount: 1)
        case .pullGacha(let count):
            advanceTasks(trigger: .pullGacha, amount: max(1, count))
        case .activateConcealment:
            // MVP：遮掩不算“宗门任务触发器”（后续可加：遮掩=宗门隐修）
            break
        }
    }

    /// 记录一次“功法技能释放”（用于推进宗门任务）
    public mutating func recordSkillCast(skillId: String, currentTimestamp: Int64) {
        _ = skillId // 预留：按技能系别/稀有度派发任务
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)
        advanceTasks(trigger: .castSkill, amount: 1)
    }

    /// 记录一次“事件发生”（来自 BattleReport）
    public mutating func recordBattleReport(_ report: BattleReport, currentTimestamp: Int64) {
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)
        advanceTasks(trigger: .eventOccurred, amount: 1)

        if report.finalSeverity == .s3 {
            // MVP：将 S3 视为“危机处置”一次
            advanceTasks(trigger: .surviveS3, amount: 1)
        }
    }

    /// 记录一次“分支选择”
    public mutating func recordBranchChosen(currentTimestamp: Int64) {
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)
        advanceTasks(trigger: .chooseBranch, amount: 1)
    }

    private mutating func advanceTasks(trigger: SectTaskTrigger, amount: Int) {
        guard amount > 0 else { return }

        // Always record counts for questline/statistics (even if no matching task today)
        let key = trigger.rawValue
        dailyCounters[key] = max(0, (dailyCounters[key] ?? 0) + amount)

        for idx in dailyTasks.indices {
            guard dailyTasks[idx].trigger == trigger else { continue }
            guard !dailyTasks[idx].claimed else { continue }
            dailyTasks[idx].progress = min(
                dailyTasks[idx].targetCount,
                dailyTasks[idx].progress + amount
            )
        }
    }

    // MARK: - Claim

    public struct TaskClaimResult: Sendable, Equatable {
        public let deltas: Deltas
        public let reputationGained: Int64
        public let didLevelUp: Bool
        public let newLevel: Int

        public init(deltas: Deltas, reputationGained: Int64, didLevelUp: Bool, newLevel: Int) {
            self.deltas = deltas
            self.reputationGained = reputationGained
            self.didLevelUp = didLevelUp
            self.newLevel = newLevel
        }
    }

    /// 领取任务奖励（会在宗门进度里记声望与升级）
    public mutating func claimTask(taskId: String, currentTimestamp: Int64) -> TaskClaimResult? {
        refreshDailyTasksIfNeeded(currentTimestamp: currentTimestamp)
        guard let idx = dailyTasks.firstIndex(where: { $0.id == taskId }) else { return nil }
        let task = dailyTasks[idx]
        guard task.isComplete, !task.claimed else { return nil }

        let base = task.reward

        // Guardian bonuses (simple additive for MVP)
        let gBonusReserve = assignedGuardians.reduce(Int64(0)) { $0 + $1.bonus.reserve }
        let gBonusRep = assignedGuardians.reduce(Int64(0)) { $0 + $1.bonus.reputation }

        let totalRep = max(0, base.reputation + gBonusRep)
        let totalDeltas = Deltas(
            g: base.deltas.g,
            t: base.deltas.t,
            hp: base.deltas.hp,
            reserve: base.deltas.reserve + gBonusReserve,
            y: base.deltas.y
        )

        dailyTasks[idx].claimed = true

        // Trigger: claim sect task (may advance other tasks/questline)
        advanceTasks(trigger: .claimSectTask, amount: 1)

        let oldLevel = level
        reputation = max(0, reputation + totalRep)
        updateLevelIfNeeded()
        let didLevelUp = level != oldLevel

        return TaskClaimResult(
            deltas: totalDeltas,
            reputationGained: totalRep,
            didLevelUp: didLevelUp,
            newLevel: level
        )
    }

    // MARK: - Guardians

    /// 任命/撤换护法（超出槽位会拒绝）
    @discardableResult
    public mutating func toggleGuardian(id: String) -> Bool {
        guard let idx = guardians.firstIndex(where: { $0.id == id }) else { return false }
        if guardians[idx].isAssigned {
            guardians[idx].isAssigned = false
            return true
        }

        // Assign
        let assignedCount = guardians.filter { $0.isAssigned }.count
        guard assignedCount < maxGuardianSlots else { return false }
        guardians[idx].isAssigned = true
        return true
    }

    // MARK: - Leveling

    private mutating func updateLevelIfNeeded() {
        // Simple threshold-based leveling
        while let req = SectProgress.reputationRequired(for: level + 1), reputation >= req {
            level += 1
        }
        level = max(1, level)
    }

    /// L2=120, L3=360, L4=720, L5=1200（可继续扩展）
    public static func reputationRequired(for level: Int) -> Int64? {
        switch level {
        case ..<2: return 0
        case 2: return 120
        case 3: return 360
        case 4: return 720
        case 5: return 1200
        default:
            // MVP：只定义到 5 级，后续可做函数增长（如二次曲线）
            return nil
        }
    }

    // MARK: - Task Generation

    private struct TaskTemplate: Sendable {
        let trigger: SectTaskTrigger
        let title: String
        let detail: String
        let targetCount: Int
        let reward: SectTaskReward
        let minLevel: Int
    }

    private static func templates() -> [TaskTemplate] {
        [
            TaskTemplate(
                trigger: .claimDaily,
                title: "日课：领功德",
                detail: "向宗门报平安，领取日功德一次。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 10, t: 0, hp: 0, reserve: 20, y: 0), reputation: 12),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .useAugury,
                title: "推演：参悟天机",
                detail: "完成一次天机推演，回禀宗门长老。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 0, t: 0, hp: 0, reserve: 0, y: 15), reputation: 10),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .activateDefense,
                title: "护道：结界演练",
                detail: "主动激活护道一次，巩固洞府结界。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 0, t: 0, hp: 0, reserve: 10, y: 0), reputation: 10),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .castSkill,
                title: "功法：运转周天",
                detail: "施放任意功法技能 2 次，打磨手感与灵力回路。",
                targetCount: 2,
                reward: SectTaskReward(deltas: Deltas(g: 6, t: 0, hp: 0, reserve: 0, y: 6), reputation: 8),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .eventOccurred,
                title: "天道：观测变化",
                detail: "处理今日事件 2 次，整理战报上呈宗门。",
                targetCount: 2,
                reward: SectTaskReward(deltas: Deltas(g: 0, t: 0, hp: 0, reserve: 0, y: 12), reputation: 10),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .chooseBranch,
                title: "抉择：定心一念",
                detail: "在事件分支中做出 1 次选择，磨炼心性。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 8, t: 0, hp: 0, reserve: 0, y: 0), reputation: 12),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .claimSectTask,
                title: "回禀：领赏复命",
                detail: "领取任意宗门事务奖励 1 次，复命备案。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 0, t: 0, hp: 0, reserve: 8, y: 0), reputation: 8),
                minLevel: 1
            ),
            TaskTemplate(
                trigger: .surviveS3,
                title: "危机：镇压兽潮",
                detail: "化解一次 S3 危机（兽潮/劫难），宗门将重赏。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 0, t: 1, hp: 0, reserve: 40, y: 0), reputation: 30),
                minLevel: 2
            ),
            TaskTemplate(
                trigger: .pullGacha,
                title: "供奉：锦鲤祈愿",
                detail: "锦鲤池抽取 1 次，为宗门添福缘。",
                targetCount: 1,
                reward: SectTaskReward(deltas: Deltas(g: 25, t: 0, hp: 0, reserve: 0, y: 0), reputation: 18),
                minLevel: 2
            )
        ]
    }

    private static func generateDailyTasks(dayKey: Int64, level: Int) -> [SectTask] {
        // 按等级筛选
        let eligible = templates().filter { level >= $0.minLevel }

        // Deterministic shuffle by dayKey
        var rng = SeededRNG(seed: UInt64(bitPattern: dayKey) ^ UInt64(0xC0FFEE))
        var pool = eligible
        // Fisher–Yates
        if pool.count > 1 {
            for i in stride(from: pool.count - 1, through: 1, by: -1) {
                let j = Int(rng.nextUInt64(upperBound: UInt64(i + 1)))
                pool.swapAt(i, j)
            }
        }

        let count = min(pool.count, level >= 3 ? 4 : 3)
        let chosen = Array(pool.prefix(count))

        return chosen.map { t in
            SectTask(
                id: "sect_task_\(dayKey)_\(t.trigger.rawValue)",
                title: t.title,
                detail: t.detail,
                trigger: t.trigger,
                targetCount: max(1, t.targetCount),
                progress: 0,
                reward: t.reward,
                claimed: false
            )
        }
    }
}

/// 护法
public struct SectGuardian: Codable, Sendable, Equatable, Identifiable {
    public let id: String
    public var name: String
    public var title: String
    public var bonus: SectGuardianBonus
    public var isAssigned: Bool

    public init(id: String, name: String, title: String, bonus: SectGuardianBonus, isAssigned: Bool = false) {
        self.id = id
        self.name = name
        self.title = title
        self.bonus = bonus
        self.isAssigned = isAssigned
    }

    public static let defaults: [SectGuardian] = [
        SectGuardian(
            id: "guardian_yunhe",
            name: "云鹤",
            title: "执事护法",
            bonus: SectGuardianBonus(reserve: 6, reputation: 2),
            isAssigned: true
        ),
        SectGuardian(
            id: "guardian_qingluo",
            name: "青萝",
            title: "巡山护法",
            bonus: SectGuardianBonus(reserve: 10, reputation: 0),
            isAssigned: false
        ),
        SectGuardian(
            id: "guardian_mojun",
            name: "墨君",
            title: "藏经护法",
            bonus: SectGuardianBonus(reserve: 0, reputation: 4),
            isAssigned: false
        )
    ]
}

/// 护法加成（MVP：只做可解释的加法）
public struct SectGuardianBonus: Codable, Sendable, Equatable {
    public var reserve: Int64
    public var reputation: Int64

    public init(reserve: Int64 = 0, reputation: Int64 = 0) {
        self.reserve = reserve
        self.reputation = reputation
    }

    public var description: String {
        var parts: [String] = []
        if reserve != 0 { parts.append("护道 +\(reserve)") }
        if reputation != 0 { parts.append("声望 +\(reputation)") }
        return parts.isEmpty ? "无加成" : parts.joined(separator: "，")
    }
}

/// 任务触发器（用于从“行为”推进进度）
public enum SectTaskTrigger: String, Codable, Sendable, CaseIterable {
    case claimDaily
    case useAugury
    case activateDefense
    case pullGacha
    case castSkill
    case eventOccurred
    case chooseBranch
    case claimSectTask
    case surviveS3
    // 预留：与战斗/主角表现联动
    case dodge
    case defeatEnemy
}

/// 宗门任务
public struct SectTask: Codable, Sendable, Equatable, Identifiable {
    public var id: String
    public var title: String
    public var detail: String
    public var trigger: SectTaskTrigger
    public var targetCount: Int
    public var progress: Int
    public var reward: SectTaskReward
    public var claimed: Bool

    public init(
        id: String,
        title: String,
        detail: String,
        trigger: SectTaskTrigger,
        targetCount: Int,
        progress: Int = 0,
        reward: SectTaskReward,
        claimed: Bool = false
    ) {
        self.id = id
        self.title = title
        self.detail = detail
        self.trigger = trigger
        self.targetCount = max(1, targetCount)
        self.progress = max(0, progress)
        self.reward = reward
        self.claimed = claimed
    }

    public var isComplete: Bool { progress >= targetCount }
    public var progressText: String { "\(min(progress, targetCount))/\(targetCount)" }
}

/// 任务奖励
public struct SectTaskReward: Codable, Sendable, Equatable {
    public var deltas: Deltas
    public var reputation: Int64

    public init(deltas: Deltas = Deltas(), reputation: Int64 = 0) {
        self.deltas = deltas
        self.reputation = reputation
    }
}


