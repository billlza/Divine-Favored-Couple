import SwiftUI
import GameKernel
import Combine
import Foundation

@MainActor
final class GameStateManager: ObservableObject {
    // MARK: - Published State
    @Published private(set) var saveState: SaveState
    @Published var lastGachaResults: [GachaOutcome] = []
    @Published var showingGachaAnimation: Bool = false
    @Published var lastPurchaseResult: String = ""
    @Published var battleReports: [BattleReport] = []
    enum PersistencePhase { case loading, ready, blocked, saveFailed }
    @Published private(set) var persistencePhase: PersistencePhase = .loading
    @Published private(set) var persistenceError: (any Error)?
    @Published private(set) var lastSavedAt: Date?
    @Published private(set) var isCommittingStoryChoice = false
    var isLoading: Bool { persistencePhase == .loading }
    var canPlay: Bool { persistencePhase == .ready }
    var canRecoverBackup: Bool {
        guard persistencePhase == .blocked,
              let error = persistenceError as? SaveManager.SaveError else { return false }
        switch error {
        case .invalidData, .backupRequiresRecovery: return true
        default: return false
        }
    }
    @Published var pendingBranches: [EventBranch]? = nil
    @Published var activeStoryChoice: StoryChoice? = nil

    // MARK: - Computed Properties
    var merit: MeritState { saveState.player.merit }
    var luck: LuckScore { saveState.player.luck }
    var reserve: Int64 { saveState.player.reserve }
    var yBuffer: Int64 { saveState.player.yBuffer }
    var backlashMilli: Int64 { saveState.player.backlashMilli }
    var coupons: Int64 { saveState.shop.coupons }
    var isFrozen: Bool { saveState.world.isFrozen }
    var concealmentActive: Bool {
        guard let until = saveState.player.concealmentUntilUtc else { return false }
        return until > Int64(Date().timeIntervalSince1970)
    }
    var concealmentRemainingSeconds: Int {
        guard let until = saveState.player.concealmentUntilUtc else { return 0 }
        let remaining = until - Int64(Date().timeIntervalSince1970)
        return max(0, Int(remaining))
    }
    var isInDebt: Bool { saveState.player.merit.gongde < 0 }
    var threatLevel: Int64 { saveState.world.threatLevel }

    // Convenience properties for Metal rendering
    var currentG: Int64 { saveState.player.merit.gongde }
    var gCap: Int64 { saveState.player.merit.cap }
    var currentY: Int64 { saveState.player.yBuffer }
    var currentT: Int64 { saveState.shop.coupons }
    var luckScore: Double { Double(saveState.player.luck.displayValue) }
    var isConcealmentActive: Bool { concealmentActive }
    var auguryTickets: Int64 { saveState.shop.coupons }

    // MARK: - Services
    private let actionHandler = ActionHandler()
    private let eventWeightCalculator = EventWeightCalculator()
    private let eventProcessor = EventProcessor()
    private let gachaEngine = GachaEngine()
    private let saveService: SaveService
    private var eventConfigs: [EventConfig] = []

    // MARK: - Runtime (non-persisted) casting state

    private struct PendingEquippedSkillCast: Sendable {
        let slotIndex: Int
        let skillId: String      // EquippedSkill.id (for validation)
        let skillName: String
        let vfxId: String        // RenderState skillId
    }

    /// 技能结算对齐到 active：在 windup 阶段先“起手”，到 active 起点才扣费/CD。
    /// 这里用运行时结构避免污染存档。
    private var pendingEquippedSkillCastsBySlot: [Int: PendingEquippedSkillCast] = [:]

    let saveURL: URL
    private var isStartingSession = false
    private var saveAttempt: UInt64 = 0
    var walkCheckpointProvider: (() -> CangyunWalkCheckpoint?)?

    init(
        saveURL: URL = URL.applicationSupportDirectory
            .appendingPathComponent("DivineFavoredCouple", isDirectory: true)
            .appendingPathComponent("save.json"),
        saveService: SaveService = SaveService(),
        automaticallyLoad: Bool = true
    ) {
        self.saveURL = saveURL
        self.saveService = saveService
        self.saveState = SaveState()
        if automaticallyLoad {
            Task { await loadGame() }
        }
    }

    // MARK: - Sect (MVP)

    var sect: SectProgress { saveState.player.sect }

    /// 确保今日宗门任务已生成
    func refreshSectDailyIfNeeded() {
        guard canPlay else { return }
        let now = Int64(Date().timeIntervalSince1970)
        saveState.player.sect.refreshDailyTasksIfNeeded(currentTimestamp: now)
    }

    /// 领取宗门任务奖励
    func claimSectTask(taskId: String) async {
        guard canPlay else { return }
        let now = Int64(Date().timeIntervalSince1970)
        saveState.player.sect.refreshDailyTasksIfNeeded(currentTimestamp: now)

        guard let result = saveState.player.sect.claimTask(taskId: taskId, currentTimestamp: now) else {
            lastPurchaseResult = "该任务暂不可领取"
            return
        }

        // Apply deltas to SaveState
        if result.deltas.g != 0 {
            saveState.player.merit.add(result.deltas.g)
        }
        if result.deltas.t != 0 {
            saveState.shop.coupons = max(0, saveState.shop.coupons + result.deltas.t)
        }
        if result.deltas.reserve != 0 {
            saveState.player.reserve = max(0, saveState.player.reserve + result.deltas.reserve)
        }
        if result.deltas.y != 0 {
            saveState.player.yBuffer = max(0, saveState.player.yBuffer + result.deltas.y)
        }
        if result.deltas.hp != 0 {
            saveState.player.hpPermille = max(0, min(1000, saveState.player.hpPermille + result.deltas.hp))
        }

        // 写入一条“宗门任务”战报（接入现有事件/战报展示体系）
        appendSectTaskReport(timestamp: now, deltas: result.deltas)

        // Update LuckScore after any G change
        let mapping = LuckMapping(
            positiveScale: Double(saveState.player.merit.cap),
            negativeScale: Double(abs(saveState.player.merit.debtLimit))
        )
        saveState.player.luck = mapping.map(gongde: saveState.player.merit.gongde)

        var msg = "宗门任务已领取：声望 +\(result.reputationGained)"
        if result.didLevelUp {
            msg += "（升至 \(result.newLevel) 级）"
        }
        lastPurchaseResult = msg

        // 领取任务本身也会推进任务线（claimSectTask 计数）
        processSectQuestlineAdvances(currentTimestamp: now)

        await saveGame()
    }

    private func appendSectTaskReport(timestamp: Int64, deltas: Deltas) {
        let trigger = TriggerReason(
            candidates: [],
            totalWeight: 0,
            selectedEventId: "sect_task",
            luckScore: saveState.player.luck.value,
            threatLevel: saveState.world.threatLevel,
            backlashPoints: Int(saveState.player.backlashMilli / 1000),
            concealmentActive: concealmentActive,
            isInDebt: isInDebt
        )
        let roll = RollResult(roll: 0, rngState: saveState.rngState)

        let report = BattleReport(
            timestamp: timestamp,
            eventId: "sect_task",
            eventName: "宗门任务完成",
            contentVersion: saveState.contentVersion,
            originalSeverity: .s0,
            finalSeverity: .s0,
            downgradeReason: nil,
            isNearDeath: false,
            triggerReason: trigger,
            rollResult: roll,
            deltas: deltas,
            protection: nil,
            branchChoices: nil,
            selectedBranch: nil
        )
        battleReports.append(report)
    }

    private func applyDeltasToSaveState(_ deltas: Deltas) {
        if deltas.g != 0 {
            saveState.player.merit.add(deltas.g)
        }
        if deltas.t != 0 {
            saveState.shop.coupons = max(0, saveState.shop.coupons + deltas.t)
        }
        if deltas.reserve != 0 {
            saveState.player.reserve = max(0, saveState.player.reserve + deltas.reserve)
        }
        if deltas.y != 0 {
            saveState.player.yBuffer = max(0, saveState.player.yBuffer + deltas.y)
        }
        if deltas.hp != 0 {
            saveState.player.hpPermille = max(0, min(1000, saveState.player.hpPermille + deltas.hp))
        }
    }

    private func appendSectQuestlineReport(timestamp: Int64, advance: SectProgress.QuestAdvanceResult) {
        let trigger = TriggerReason(
            candidates: [],
            totalWeight: 0,
            selectedEventId: "sect_quest",
            luckScore: saveState.player.luck.value,
            threatLevel: saveState.world.threatLevel,
            backlashPoints: Int(saveState.player.backlashMilli / 1000),
            concealmentActive: concealmentActive,
            isInDebt: isInDebt
        )
        let roll = RollResult(roll: 0, rngState: saveState.rngState)

        let report = BattleReport(
            timestamp: timestamp,
            eventId: "sect_quest_stage_\(advance.toStage)",
            eventName: "宗门任务线：\(advance.title)",
            contentVersion: saveState.contentVersion,
            originalSeverity: .s0,
            finalSeverity: .s0,
            downgradeReason: nil,
            isNearDeath: false,
            triggerReason: trigger,
            rollResult: roll,
            deltas: advance.deltas,
            protection: nil,
            branchChoices: nil,
            selectedBranch: nil
        )
        battleReports.append(report)
    }

    /// 检查宗门任务线是否推进；推进则发放奖励并写入战报（事件链）
    private func processSectQuestlineAdvances(currentTimestamp: Int64) {
        while let advance = saveState.player.sect.checkAndAdvanceQuestline(currentTimestamp: currentTimestamp) {
            applyDeltasToSaveState(advance.deltas)

            // Update LuckScore after any G change
            let mapping = LuckMapping(
                positiveScale: Double(saveState.player.merit.cap),
                negativeScale: Double(abs(saveState.player.merit.debtLimit))
            )
            saveState.player.luck = mapping.map(gongde: saveState.player.merit.gongde)

            appendSectQuestlineReport(timestamp: currentTimestamp, advance: advance)

            // brief toast text (UI will show full battle report)
            lastPurchaseResult = "任务线推进：\(advance.title)"
        }
    }

    /// 任命/撤换护法
    func toggleSectGuardian(id: String) {
        guard canPlay else { return }
        let ok = saveState.player.sect.toggleGuardian(id: id)
        if !ok {
            lastPurchaseResult = "护法槽位不足（提升宗门等级可解锁更多）"
        } else {
            if let g = saveState.player.sect.guardians.first(where: { $0.id == id }) {
                lastPurchaseResult = g.isAssigned ? "已任命护法：\(g.name)" : "已撤换护法：\(g.name)"
            }
        }
        Task { await saveGame() }
    }

    // MARK: - Skill Equip / Use (Persisted to SaveState)

    /// 获取指定槽位的装配技能
    func equippedSkill(for slot: SkillSlot) -> EquippedSkill? {
        let index = slot.index
        guard index < saveState.player.equippedSkills.count else { return nil }
        guard var skill = saveState.player.equippedSkills[index] else { return nil }
        // 从持久化冷却时间恢复 lastUsedTime
        if let cooldownEnd = saveState.player.skillCooldowns[skill.id] {
            let now = Int64(Date().timeIntervalSince1970)
            if cooldownEnd > now {
                skill.lastUsedTime = Date(timeIntervalSince1970: TimeInterval(cooldownEnd) - skill.cooldown)
            } else {
                skill.lastUsedTime = nil
            }
        }
        return skill
    }

    /// 获取所有装配技能数组
    var equippedSkillsArray: [EquippedSkill?] {
        SkillSlot.allCases.map { equippedSkill(for: $0) }
    }

    /// 获取已学功法列表
    var learnedSkills: [EquippedSkill] {
        saveState.player.learnedSkillIds.compactMap { skillRegistry[$0] }
    }

    /// 技能注册表（id -> 完整技能模板）
    private var skillRegistry: [String: EquippedSkill] {
        let core: [EquippedSkill] = [.swordControl, .goldenBell, .spiritBurst, .teleport]
        return Dictionary(uniqueKeysWithValues: (core + SwordForm.allCases.map(\.equipped)).map { ($0.id, $0) })
    }

    /// 装配技能到指定槽位
    func equip(skill: EquippedSkill, to slot: SkillSlot) {
        guard canPlay else { return }
        // 如果该技能已在其它槽位，先移除
        for (idx, existing) in saveState.player.equippedSkills.enumerated() {
            if existing?.id == skill.id {
                saveState.player.equippedSkills[idx] = nil
            }
        }
        // 装配到目标槽位
        let index = slot.index
        while saveState.player.equippedSkills.count <= index {
            saveState.player.equippedSkills.append(nil)
        }
        saveState.player.equippedSkills[index] = skill
        Task { await saveGame() }
    }

    func equipArenaSwordForms() {
        guard canPlay else { return }
        saveState.player.equippedSkills = SwordForm.arenaLoadout.map { $0.equipped }
        Task { await saveGame() }
    }

    /// 卸下槽位装备
    func unequip(slot: SkillSlot) {
        guard canPlay else { return }
        let index = slot.index
        guard index < saveState.player.equippedSkills.count else { return }
        saveState.player.equippedSkills[index] = nil
        Task { await saveGame() }
    }

    /// 自动装配技能到第一个空槽位
    func autoEquip(skill: EquippedSkill) -> Bool {
        guard canPlay else { return false }
        let maxSlots = max(0, min(saveState.player.character.equipmentSlots, SkillSlot.allCases.count))
        for slot in SkillSlot.allCases.prefix(maxSlots) {
            let index = slot.index
            if index >= saveState.player.equippedSkills.count || saveState.player.equippedSkills[index] == nil {
                equip(skill: skill, to: slot)
                return true
            }
        }
        return false
    }

    /// 从快捷键/按钮触发技能。返回 true 表示技能已进入施放管线，可以播放输入反馈。
    /// Only while the arena is played: not behind a page or a window that lost the player, nor on the road.
    @discardableResult
    func tryActivateSkill(slotIndex: Int, renderState: RenderState) -> Bool {
        guard canPlay, renderState.arenaPhase == .live else { return false }
        func fail(_ message: String) -> Bool {
            lastPurchaseResult = message
            renderState.setCombatMessage(message)
            return false
        }

        guard let slot = SkillSlot(rawValue: slotIndex) else {
            return fail("无效功法槽位")
        }
        guard let skill = equippedSkill(for: slot) else {
            return fail("\(slot.shortcutKey) 槽位未装配功法")
        }
        guard !renderState.isPlayerDefeated else {
            return fail("濒死倒地，无法施放 \(skill.name)。按 R 重置遭遇战")
        }

        if let form = SwordForm(rawValue: skill.id), renderState.use3DCharacter,
           renderState.character3DRenderer?.authoredRigPlayer?.swordActions[form.rawValue] == nil {
            return fail("当前角色包缺少「\(form.title)」动作，无法施放")
        }

        // 防止重复起手（按下瞬间不扣费/CD，active 才结算）
        if pendingEquippedSkillCastsBySlot[slotIndex] != nil {
            return fail("\(skill.name) 施法中…")
        }

        // 检查冷却
        let now = Int64(Date().timeIntervalSince1970)
        if let cooldownEnd = saveState.player.skillCooldowns[skill.id], cooldownEnd > now {
            let remaining = cooldownEnd - now
            return fail("\(skill.name) 冷却中（剩余 \(remaining)s）")
        }

        // 成本预校验（不扣费，active 起点才结算）
        if skill.cost.gongde > 0 {
            let projected = saveState.player.merit.gongde - skill.cost.gongde
            if projected < saveState.player.merit.debtLimit {
                return fail("功德不足（触及透支下限），无法施放 \(skill.name)")
            }
        }
        if skill.cost.reserve > 0, saveState.player.reserve < skill.cost.reserve {
            return fail("护道不足，无法施放 \(skill.name)")
        }
        if skill.cost.yBuffer > 0, saveState.player.yBuffer < skill.cost.yBuffer {
            return fail("余庆不足，无法施放 \(skill.name)")
        }

        // 注册 pending（直到 active 结算/取消）
        pendingEquippedSkillCastsBySlot[slotIndex] = PendingEquippedSkillCast(
            slotIndex: slotIndex,
            skillId: skill.id,
            skillName: skill.name,
            vfxId: skill.vfxId
        )

        let windupMessage = "起手 \(skill.name)…"
        lastPurchaseResult = windupMessage
        renderState.setCombatMessage(windupMessage)

        renderState.requestSkillCast(
            skillId: skill.vfxId,
            displayName: skill.name,
            onCommitAtActive: { [weak self, weak renderState] in
                guard let self, let renderState, self.canPlay else { return false }
                let now = Int64(Date().timeIntervalSince1970)

                guard let pending = self.pendingEquippedSkillCastsBySlot[slotIndex],
                      pending.skillId == skill.id else {
                    return false
                }

                // 装备是否仍在该槽位（允许玩家在 windup 期间换装/卸下）
                guard slotIndex < self.saveState.player.equippedSkills.count,
                      var equipped = self.saveState.player.equippedSkills[slotIndex],
                      equipped.id == skill.id else {
                    self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                    let msg = "技能已变更，施放取消"
                    self.lastPurchaseResult = msg
                    renderState.setCombatMessage(msg)
                    return false
                }

                // 再次校验冷却（可能被其它逻辑写入）
                if let cdEnd = self.saveState.player.skillCooldowns[equipped.id], cdEnd > now {
                    self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                    let msg = "\(equipped.name) 冷却中（未能结算）"
                    self.lastPurchaseResult = msg
                    renderState.setCombatMessage(msg)
                    return false
                }

                // 结算扣费
                if equipped.cost.gongde > 0 {
                    let projected = self.saveState.player.merit.gongde - equipped.cost.gongde
                    if projected < self.saveState.player.merit.debtLimit {
                        self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                        let msg = "功德不足（触及透支下限），施放失败"
                        self.lastPurchaseResult = msg
                        renderState.setCombatMessage(msg)
                        return false
                    }
                }
                if equipped.cost.reserve > 0, self.saveState.player.reserve < equipped.cost.reserve {
                    self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                    let msg = "护道不足，施放失败"
                    self.lastPurchaseResult = msg
                    renderState.setCombatMessage(msg)
                    return false
                }
                if equipped.cost.yBuffer > 0, self.saveState.player.yBuffer < equipped.cost.yBuffer {
                    self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                    let msg = "余庆不足，施放失败"
                    self.lastPurchaseResult = msg
                    renderState.setCombatMessage(msg)
                    return false
                }

                if equipped.cost.gongde > 0 {
                    let outcome = self.saveState.player.merit.spend(amount: equipped.cost.gongde)
                    if case .debtLimitReached = outcome {
                        self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                        let msg = "功德不足（触及透支下限），施放失败"
                        self.lastPurchaseResult = msg
                        renderState.setCombatMessage(msg)
                        return false
                    }
                }
                self.saveState.player.reserve = max(0, self.saveState.player.reserve - equipped.cost.reserve)
                self.saveState.player.yBuffer = max(0, self.saveState.player.yBuffer - equipped.cost.yBuffer)

                // 写入持久化冷却（active 起点）
                let cooldownEnd = now + Int64(equipped.cooldown)
                self.saveState.player.skillCooldowns[equipped.id] = cooldownEnd

                // 更新 lastUsedTime（用于 UI 冷却覆盖）
                equipped.markUsed()
                self.saveState.player.equippedSkills[slotIndex] = equipped

                // 宗门任务：active 结算时才计入“功法释放”
                self.saveState.player.sect.recordSkillCast(skillId: equipped.id, currentTimestamp: now)
                self.processSectQuestlineAdvances(currentTimestamp: now)

                let combatMessage = renderState.resolveEquippedSkillCombatEffect(equipped)

                // 更新 LuckScore（如有 G 变化）
                let mapping = LuckMapping(
                    positiveScale: Double(self.saveState.player.merit.cap),
                    negativeScale: Double(abs(self.saveState.player.merit.debtLimit))
                )
                self.saveState.player.luck = mapping.map(gongde: self.saveState.player.merit.gongde)

                self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex)
                self.lastPurchaseResult = combatMessage
                Task { await self.saveGame() }
                return true
            },
            onCancelled: { [weak self, weak renderState] reason in
                guard let self else { return }
                if let pending = self.pendingEquippedSkillCastsBySlot.removeValue(forKey: slotIndex) {
                    // 取消原因用于调试/提示
                    let msg: String
                    switch reason {
                    case "hit_interrupt":
                        msg = "受击打断：\(pending.skillName)"
                    case "dodge_interrupt":
                        msg = "闪避取消：\(pending.skillName)"
                    case "buffer_replaced", "buffer_replaced_by_cancel":
                        msg = "施法已替换：\(pending.skillName)"
                    default:
                        msg = "施法取消：\(pending.skillName)"
                    }
                    self.lastPurchaseResult = msg
                    renderState?.setCombatMessage(msg)
                }
            }
        )
        return true
    }

    /// 清理过期冷却
    func cleanupExpiredCooldowns() {
        guard canPlay else { return }
        let now = Int64(Date().timeIntervalSince1970)
        saveState.player.skillCooldowns = saveState.player.skillCooldowns.filter { $0.value > now }
    }

    // MARK: - Game Loop (3 分钟闭环)

    /// 执行动作并触发一次 tick
    @discardableResult
    func executeAction(_ action: GameAction) async -> Bool {
        guard canPlay else { return false }
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        let result = actionHandler.execute(action, state: &saveState, currentTimestamp: currentTimestamp)

        if result.success {
            // 宗门任务推进（仅成功动作计入）
            saveState.player.sect.recordAction(action, currentTimestamp: currentTimestamp)
            processSectQuestlineAdvances(currentTimestamp: currentTimestamp)
            // 每次动作后触发 1 次 tick
            await processTick()
        }

        lastPurchaseResult = result.message
        await saveGame()
        return result.success
    }

    // MARK: - Daily Merit

    func claimDaily() async {
        await executeAction(.claimDaily)
    }

    // MARK: - Concealment

    func activateConcealment(duration: Int64 = 3600, payWithT: Bool = false) async {
        await executeAction(.activateConcealment(duration: duration, payWithT: payWithT))
    }

    // MARK: - Augury

    func useAugury(payWithT: Bool = false) async {
        await executeAction(.useAugury(payWithT: payWithT))
    }

    // MARK: - Defense

    func activateDefense(cost: Int64 = 50) async {
        await executeAction(.activateDefense(cost: cost))
    }

    // MARK: - Gacha

    func singlePull() async {
        guard canPlay else { return }
        let costPerPull: Int64 = 160

        // Check if we can afford
        if saveState.player.merit.gongde - costPerPull < saveState.player.merit.debtLimit {
            lastPurchaseResult = "功德不足，锦鲤池只能使用功德支付"
            return
        }

        showingGachaAnimation = true
        try? await Task.sleep(for: .milliseconds(500))

        await executeAction(.pullGacha(count: 1))

        let outcome = await gachaEngine.singlePull()
        lastGachaResults = [outcome]

        showingGachaAnimation = false
    }

    func tenPull() async {
        guard canPlay else { return }
        let costPerPull: Int64 = 160
        let totalCost = costPerPull * 10

        // Check if we can afford
        if saveState.player.merit.gongde - totalCost < saveState.player.merit.debtLimit {
            lastPurchaseResult = "功德不足，锦鲤池只能使用功德支付"
            return
        }

        showingGachaAnimation = true
        try? await Task.sleep(for: .milliseconds(800))

        await executeAction(.pullGacha(count: 10))

        let outcomes = await gachaEngine.tenPull()
        lastGachaResults = outcomes

        showingGachaAnimation = false
    }

    // MARK: - Event Processing

    /// 处理单个 tick（在线模式）
    private func processTick() async {
        guard !saveState.world.isFrozen else { return }

        let currentTimestamp = Int64(Date().timeIntervalSince1970)

        // 创建选择上下文
        let context = EventWeightCalculator.SelectionContext(
            luckScore: saveState.player.luck.value,
            threatLevel: saveState.world.threatLevel,
            backlashPoints: Int(saveState.player.backlashMilli / 1000),
            concealmentActive: concealmentActive,
            isInDebt: isInDebt,
            currentHour: Calendar.current.component(.hour, from: Date()),
            playerRealm: 0
        )

        // 选择事件
        var rng = SeededRNG(state: saveState.rngState)
        guard let (event, result) = eventWeightCalculator.selectEventFromPool(
            events: eventConfigs,
            context: context,
            cooldowns: saveState.world.eventCooldowns,
            rng: &rng
        ) else {
            saveState.rngState = rng.state
            return
        }

        saveState.rngState = rng.state

        // 处理事件
        await processEvent(event, rouletteResult: result, timestamp: currentTimestamp)

        // 处理链式事件
        if let chainNextId = event.chainNext,
           let chainEvent = eventConfigs.first(where: { $0.id == chainNextId }) {
            await processEvent(chainEvent, rouletteResult: result, timestamp: currentTimestamp + 1)
        }
    }

    private func processEvent(_ event: EventConfig, rouletteResult: EventWeightCalculator.RouletteResult, timestamp: Int64) async {
        // 检查 S3 降级
        let hasProtection = eventProcessor.hasEnoughProtection(
            cost: abs(event.effects.deltaReserve),
            reserve: saveState.player.reserve,
            yBuffer: saveState.player.yBuffer
        )

        let downgradeResult = eventProcessor.checkS3Downgrade(
            severity: event.severity,
            lastS3Timestamp: saveState.world.lastS3Date,
            currentTimestamp: timestamp,
            hasProtection: hasProtection
        )

        // 更新 S3 时间戳
        if event.severity == .s3 && downgradeResult.finalSeverity == .s3 {
            saveState.world.lastS3Date = timestamp
        }

        // 设置救援窗口
        if let rescueDeadline = downgradeResult.rescueDeadline {
            saveState.world.rescueDeadline = rescueDeadline
        }

        // 应用事件效果
        saveState.player.merit.add(event.effects.deltaG)
        saveState.player.hpPermille = max(0, min(1000, saveState.player.hpPermille + event.effects.deltaHP))
        saveState.player.reserve = max(0, saveState.player.reserve + event.effects.deltaReserve)
        saveState.player.yBuffer = max(0, saveState.player.yBuffer + event.effects.deltaY)

        // 更新 LuckScore
        let mapping = LuckMapping(
            positiveScale: Double(saveState.player.merit.cap),
            negativeScale: Double(abs(saveState.player.merit.debtLimit))
        )
        saveState.player.luck = mapping.map(gongde: saveState.player.merit.gongde)

        // 更新冷却
        if event.cooldown > 0 {
            saveState.world.eventCooldowns[event.id] = event.cooldown
        }

        // 生成战报
        let report = BattleReport(
            timestamp: timestamp,
            eventId: event.id,
            eventName: event.name,
            contentVersion: saveState.contentVersion,
            originalSeverity: downgradeResult.originalSeverity,
            finalSeverity: downgradeResult.finalSeverity,
            downgradeReason: downgradeResult.downgradeReason,
            isNearDeath: downgradeResult.isNearDeath,
            triggerReason: TriggerReason(
                candidates: rouletteResult.candidates,
                totalWeight: rouletteResult.totalWeight,
                selectedEventId: rouletteResult.selectedEventId,
                luckScore: saveState.player.luck.value,
                threatLevel: saveState.world.threatLevel,
                backlashPoints: Int(saveState.player.backlashMilli / 1000),
                concealmentActive: concealmentActive,
                isInDebt: isInDebt
            ),
            rollResult: RollResult(roll: rouletteResult.roll, rngState: rouletteResult.rngStateAfterRoll),
            deltas: Deltas(from: event.effects),
            branchChoices: event.branches
        )

        battleReports.append(report)

        // 宗门：记录事件发生（用于更多任务类型/任务线）
        saveState.player.sect.recordBattleReport(report, currentTimestamp: timestamp)
        processSectQuestlineAdvances(currentTimestamp: timestamp)

        // 如果有分支选择，设置待处理分支
        if let branches = event.branches, !branches.isEmpty {
            pendingBranches = branches
        }
    }

    /// 选择分支
    func selectBranch(_ branch: EventBranch) async {
        guard canPlay else { return }
        guard let lastReport = battleReports.last else { return }
        let now = Int64(Date().timeIntervalSince1970)

        // 找到对应的事件
        guard let event = eventConfigs.first(where: { $0.id == lastReport.eventId }) else { return }

        // 处理分支
        let branchResult = eventProcessor.processBranch(branch: branch, baseEffects: event.effects)

        // 应用分支效果
        saveState.player.merit.add(branchResult.effects.deltaG)
        saveState.player.hpPermille = max(0, min(1000, saveState.player.hpPermille + branchResult.effects.deltaHP))
        saveState.player.reserve = max(0, saveState.player.reserve + branchResult.effects.deltaReserve)
        saveState.player.yBuffer = max(0, saveState.player.yBuffer + branchResult.effects.deltaY)

        // 更新 LuckScore
        let mapping = LuckMapping(
            positiveScale: Double(saveState.player.merit.cap),
            negativeScale: Double(abs(saveState.player.merit.debtLimit))
        )
        saveState.player.luck = mapping.map(gongde: saveState.player.merit.gongde)

        // 宗门：记录“分支选择”
        saveState.player.sect.recordBranchChosen(currentTimestamp: now)
        processSectQuestlineAdvances(currentTimestamp: now)

        pendingBranches = nil
        await saveGame()
    }

    // MARK: - Offline Processing

    private func processOfflineTime() async {
        let currentTimestamp = Int64(Date().timeIntervalSince1970)
        let lastSaveTimestamp = saveState.lastSaveTimestamp
        let elapsedSeconds = currentTimestamp - lastSaveTimestamp
        let elapsedHours = Int(elapsedSeconds / 3600)

        guard elapsedHours > 0 else { return }

        // 使用 OfflineSimulator 处理离线时间
        let simulator = OfflineSimulator(
            events: eventConfigs,
            contentVersion: saveState.contentVersion
        )
        let result = simulator.simulate(
            hours: elapsedHours,
            startState: saveState
        )

        saveState = result.finalState
        battleReports.append(contentsOf: result.reports)

        // 宗门：离线期间的事件也计入“事件发生”类任务
        for r in result.reports {
            saveState.player.sect.recordBattleReport(r, currentTimestamp: r.timestamp)
        }
        processSectQuestlineAdvances(currentTimestamp: currentTimestamp)

    }

    // MARK: - Save/Load

    @discardableResult
    func saveGame() async -> Bool {
        guard canPlay else { return false }
        return await persistCurrentSnapshot()
    }

    /// Save the lines on screen and the feet that reached them together.
    /// A failed write uses the same recovery and retry path as every save.
    func rememberJourneyNote(_ note: JourneyGuide.Note, at checkpoint: CangyunWalkCheckpoint) async throws {
        guard canPlay, !isCommittingStoryChoice else { throw CancellationError() }
        guard note.route == checkpoint.route else {
            throw CangyunWalkRoute.RouteError.invalidCheckpoint(checkpoint.route)
        }
        _ = try CangyunWalkRoute.load(checkpoint.route).restore(checkpoint)
        note.remember(in: &saveState.interactions)
        guard await persistCurrentSnapshot(at: checkpoint) else {
            if let persistenceError { throw persistenceError }
            throw CocoaError(.fileWriteUnknown)
        }
    }

    func saveWalkCheckpoint(_ checkpoint: CangyunWalkCheckpoint) async -> Bool {
        guard canPlay else { return false }
        do {
            _ = try CangyunWalkRoute.load(checkpoint.route).restore(checkpoint)
        } catch {
            persistenceError = error
            return false
        }
        return await persistCurrentSnapshot(at: checkpoint)
    }

    private func persistCurrentSnapshot(at explicitCheckpoint: CangyunWalkCheckpoint? = nil) async -> Bool {
        if let checkpoint = explicitCheckpoint ?? walkCheckpointProvider?() {
            saveState.walkCheckpoint = checkpoint
        }
        saveAttempt += 1
        let attempt = saveAttempt
        saveState.lastSaveTimestamp = Int64(Date().timeIntervalSince1970)
        let snapshot = saveState
        do {
            try await saveService.save(state: snapshot, to: saveURL)
            if attempt == saveAttempt {
                persistenceError = nil
                lastSavedAt = Date()
            }
            return true
        } catch {
            if attempt == saveAttempt {
                persistenceError = error
                persistencePhase = .saveFailed
                pendingEquippedSkillCastsBySlot.removeAll()
            }
            return false
        }
    }

    func retrySave() async {
        guard persistencePhase == .saveFailed, !isStartingSession else { return }
        isStartingSession = true
        defer { isStartingSession = false }
        persistencePhase = .loading
        if await persistCurrentSnapshot() {
            persistencePhase = .ready
            continueOpeningChapter()
        }
    }

    /// Initialization is the only path allowed to create a first save.
    /// A missing primary with an existing backup is a recovery case, not a new game.
    func loadGame() async {
        guard !isStartingSession, !canPlay, persistencePhase != .saveFailed else { return }
        isStartingSession = true
        defer { isStartingSession = false }
        await loadAndPrepareSession()
    }

    private func loadAndPrepareSession() async {
        persistencePhase = .loading
        persistenceError = nil
        do {
            do {
                saveState = try await saveService.load(from: saveURL)
            } catch SaveManager.SaveError.notFound {
                saveState = SaveState()
            }
            try await loadEventConfigs()
            _ = seedDefaultSkillLoadoutIfNeeded()
            saveState.schemaVersion = SaveState.currentVersion
            saveState.player.sect.refreshDailyTasksIfNeeded(
                currentTimestamp: Int64(Date().timeIntervalSince1970)
            )
            await processOfflineTime()
            guard await persistCurrentSnapshot() else { return }
            persistencePhase = .ready
            continueOpeningChapter()
        } catch {
            persistenceError = error
            persistencePhase = .blocked
            pendingEquippedSkillCastsBySlot.removeAll()
        }
    }

    func recoverBackup() async {
        guard canRecoverBackup, !isStartingSession else { return }
        isStartingSession = true
        defer { isStartingSession = false }
        persistencePhase = .loading
        do {
            let recovery = try await saveService.recover(
                from: saveURL, backupURL: SaveManager.backupURL(for: saveURL)
            )
            if let preserved = recovery.preservedPrimaryURL {
                lastPurchaseResult = "已恢复备份，原存档保留在 \(preserved.lastPathComponent)"
            } else {
                lastPurchaseResult = "已从备份恢复"
            }
            await loadAndPrepareSession()
        } catch {
            persistenceError = error
            persistencePhase = .blocked
        }
    }

    @discardableResult
    private func seedDefaultSkillLoadoutIfNeeded() -> Bool {
        let slots = SkillSlot.allCases.count
        if saveState.player.equippedSkills.count < slots {
            saveState.player.equippedSkills.append(contentsOf: Array(repeating: nil, count: slots - saveState.player.equippedSkills.count))
        } else if saveState.player.equippedSkills.count > slots {
            saveState.player.equippedSkills = Array(saveState.player.equippedSkills.prefix(slots))
        }

        let newForms = SwordForm.allCases.map(\.rawValue).filter { !saveState.player.learnedSkillIds.contains($0) }
        saveState.player.learnedSkillIds.append(contentsOf: newForms)
        guard saveState.player.equippedSkills.allSatisfy({ $0 == nil }) else { return !newForms.isEmpty }
        saveState.player.equippedSkills = SwordForm.arenaLoadout.map { $0.equipped }
        return true
    }

    private func loadEventConfigs() async throws {
        let loader = EventConfigLoader(mode: .debug)
        eventConfigs = try await loader.loadBundledEventConfigs()
    }

    // MARK: - Story Choices (3-option prompts)

    var backlashLayers: Int {
        Int(max(0, saveState.player.backlashMilli / 1000))
    }

    func presentStoryChoice(_ choice: StoryChoice) {
        guard canPlay, !isCommittingStoryChoice else { return }
        if let checkpoint = choice.checkpoint {
            guard saveState.narrative.nextDecision == checkpoint,
                  choice == OpeningChapter.choice(for: checkpoint, impression: saveState.narrative.firstImpression) else { return }
        }
        activeStoryChoice = choice
    }

    func continueOpeningChapter() {
        guard canPlay, !isCommittingStoryChoice,
              let decision = saveState.narrative.nextDecision else { return }
        presentStoryChoice(OpeningChapter.choice(for: decision, impression: saveState.narrative.firstImpression))
    }

    func dismissStoryChoice() {
        activeStoryChoice = nil
    }

    func selectStoryChoiceOption(_ option: StoryChoice.Option) async {
        guard canPlay, !isCommittingStoryChoice, let choice = activeStoryChoice,
              choice.options.contains(option) else { return }
        if let checkpoint = choice.checkpoint {
            guard saveState.narrative.nextDecision == checkpoint else { return }
        }
        isCommittingStoryChoice = true
        defer { isCommittingStoryChoice = false }
        // Validate cost
        if let g = option.cost.g, g > 0 {
            let projected = saveState.player.merit.gongde - g
            if projected < saveState.player.merit.debtLimit {
                lastPurchaseResult = "功德不足（触及透支下限）"
                return
            }
        }
        if let t = option.cost.t, t > 0 {
            if saveState.shop.coupons < t {
                lastPurchaseResult = "天机券不足，需要 \(t) T"
                return
            }
        }
        if let reserve = option.cost.reserve, reserve > 0, saveState.player.reserve < reserve {
            lastPurchaseResult = "护道不足，需要 \(reserve)"
            return
        }
        if let y = option.cost.y, y > 0, saveState.player.yBuffer < y {
            lastPurchaseResult = "余庆不足，需要 \(y)"
            return
        }

        // Apply cost
        if let g = option.cost.g, g > 0 {
            let outcome = saveState.player.merit.spend(amount: g)
            if case .debtLimitReached = outcome {
                lastPurchaseResult = "功德不足（触及透支下限）"
                return
            }
        }
        if let t = option.cost.t, t > 0 { saveState.shop.coupons = max(0, saveState.shop.coupons - t) }
        if let reserve = option.cost.reserve, reserve > 0 { saveState.player.reserve = max(0, saveState.player.reserve - reserve) }
        if let y = option.cost.y, y > 0 { saveState.player.yBuffer = max(0, saveState.player.yBuffer - y) }

        // Apply backlash layers (story penalty track)
        if option.backlashLayersDelta > 0 {
            saveState.player.backlashMilli += Int64(option.backlashLayersDelta) * 1000
        }

        // Apply effects
        for effect in option.effects {
            switch effect {
            case .setConcealment(let seconds):
                let now = Int64(Date().timeIntervalSince1970)
                saveState.player.concealmentUntilUtc = now + seconds
            case .clearConcealment:
                saveState.player.concealmentUntilUtc = nil
            case .addThreatLevel(let delta):
                saveState.world.threatLevel = max(0, saveState.world.threatLevel + delta)
            case .showToast(let message):
                lastPurchaseResult = message
            }
        }

        // Update LuckScore after any G change
        let mapping = LuckMapping(
            positiveScale: Double(saveState.player.merit.cap),
            negativeScale: Double(abs(saveState.player.merit.debtLimit))
        )
        saveState.player.luck = mapping.map(gongde: saveState.player.merit.gongde)

        if let checkpoint = choice.checkpoint {
            do {
                try saveState.narrative.advance(with: checkpoint, impression: option.firstImpression)
            } catch {
                persistenceError = error
                persistencePhase = .blocked
                return
            }
        }
        dismissStoryChoice()
        if await saveGame(), choice.checkpoint != nil {
            isCommittingStoryChoice = false
            continueOpeningChapter()
        }
    }
}
