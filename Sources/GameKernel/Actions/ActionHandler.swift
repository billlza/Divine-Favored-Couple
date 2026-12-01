import Foundation

// MARK: - Action Types

/// 玩家可执行的动作
public enum GameAction: Sendable {
    case claimDaily
    case activateConcealment(duration: Int64, payWithT: Bool)
    case useAugury(payWithT: Bool)
    case activateDefense(cost: Int64)
    case pullGacha(count: Int)
}

// MARK: - Action Result

/// 动作执行结果
public struct ActionResult: Sendable, Equatable {
    public let success: Bool
    public let message: String
    public let deltas: Deltas
    public let newBacklashMilli: Int64?
    
    public init(
        success: Bool,
        message: String,
        deltas: Deltas = Deltas(),
        newBacklashMilli: Int64? = nil
    ) {
        self.success = success
        self.message = message
        self.deltas = deltas
        self.newBacklashMilli = newBacklashMilli
    }
    
    public static func failure(_ message: String) -> ActionResult {
        ActionResult(success: false, message: message)
    }
}

// MARK: - Action Handler

/// 动作处理器
/// 处理所有玩家动作，更新游戏状态
public struct ActionHandler: Sendable {
    
    public init() {}
    
    /// 执行动作
    public func execute(
        _ action: GameAction,
        state: inout SaveState,
        currentTimestamp: Int64
    ) -> ActionResult {
        switch action {
        case .claimDaily:
            return executeClaimDaily(state: &state, currentTimestamp: currentTimestamp)
            
        case .activateConcealment(let duration, let payWithT):
            return executeActivateConcealment(
                state: &state,
                duration: duration,
                payWithT: payWithT,
                currentTimestamp: currentTimestamp
            )
            
        case .useAugury(let payWithT):
            return executeUseAugury(state: &state, payWithT: payWithT, currentTimestamp: currentTimestamp)
            
        case .activateDefense(let cost):
            return executeActivateDefense(state: &state, cost: cost)
            
        case .pullGacha(let count):
            return executePullGacha(state: &state, count: count)
        }
    }
    
    // MARK: - Claim Daily (11.1)
    
    /// 领取每日功德
    /// - 检查 dayKey 避免重复领取
    /// - 30% 溢出进入 Y
    /// - 更新 LuckScore
    private func executeClaimDaily(
        state: inout SaveState,
        currentTimestamp: Int64
    ) -> ActionResult {
        // 计算当前日期的 dayKey（UTC 天数）
        let currentDayKey = currentTimestamp / 86400
        
        // 检查是否已领取
        if let lastClaimDate = state.player.lastDailyClaimDate {
            let lastDayKey = lastClaimDate / 86400
            if lastDayKey >= currentDayKey {
                return .failure("今日已领取每日功德")
            }
        }
        
        // 执行领取
        let result = state.player.merit.grantDaily()
        
        // 溢出进入 Y
        state.player.yBuffer += result.overflowToY
        
        // 更新领取日期
        state.player.lastDailyClaimDate = currentTimestamp
        
        // 重置每日推演次数
        state.player.dailyAuguryUses = 0
        
        // 更新 LuckScore
        let mapping = LuckMapping(
            positiveScale: Double(state.player.merit.cap),
            negativeScale: Double(abs(state.player.merit.debtLimit))
        )
        state.player.luck = mapping.map(gongde: state.player.merit.gongde)
        
        return ActionResult(
            success: true,
            message: "领取每日功德 +\(result.grantedToG)" + 
                    (result.overflowToY > 0 ? "，溢出 +\(result.overflowToY) 余庆" : ""),
            deltas: Deltas(
                g: result.grantedToG,
                y: result.overflowToY
            )
        )
    }

    
    // MARK: - Activate Concealment (11.3)
    
    /// 激活遮掩天机
    /// - 设置 concealmentUntilUtc
    /// - 支持 G 或 T 支付
    /// - T 支付累积 0.5R (500 milli)
    private func executeActivateConcealment(
        state: inout SaveState,
        duration: Int64,
        payWithT: Bool,
        currentTimestamp: Int64
    ) -> ActionResult {
        // 遮掩天机基础成本（可配置）
        let baseCost: Int64 = 50
        
        if payWithT {
            // 使用天机券支付
            if state.shop.coupons < baseCost {
                return .failure("天机券不足，需要 \(baseCost) T")
            }
            
            state.shop.coupons -= baseCost
            
            // T 支付累积 0.5R (500 milli)
            state.player.backlashMilli += 500
            
            // 设置遮掩有效期
            state.player.concealmentUntilUtc = currentTimestamp + duration
            
            return ActionResult(
                success: true,
                message: "遮掩天机已激活（天机券），反噬 +0.5",
                deltas: Deltas(t: -baseCost),
                newBacklashMilli: state.player.backlashMilli
            )
        } else {
            // 使用功德支付
            let spendResult = state.player.merit.spend(amount: baseCost)
            
            switch spendResult {
            case .success:
                // 更新 LuckScore
                let mapping = LuckMapping(
                    positiveScale: Double(state.player.merit.cap),
                    negativeScale: Double(abs(state.player.merit.debtLimit))
                )
                state.player.luck = mapping.map(gongde: state.player.merit.gongde)
                
                // 设置遮掩有效期
                state.player.concealmentUntilUtc = currentTimestamp + duration
                
                return ActionResult(
                    success: true,
                    message: "遮掩天机已激活",
                    deltas: Deltas(g: -baseCost)
                )
                
            case .debtLimitReached:
                return .failure("功德不足，已达透支下限")
                
            case .invalidAmount:
                return .failure("无效金额")
            }
        }
    }
    
    // MARK: - Use Augury (11.5)
    
    /// 使用天机推演
    /// - 首次免费，后续递增成本
    /// - 累积反噬
    private func executeUseAugury(
        state: inout SaveState,
        payWithT: Bool,
        currentTimestamp: Int64
    ) -> ActionResult {
        let dailyUses = state.player.dailyAuguryUses
        
        // 首次免费
        if dailyUses == 0 {
            state.player.dailyAuguryUses += 1
            
            // 首次反噬 = 1000 milli (1.0R)
            let backlashIncrease: Int64 = 1000
            state.player.backlashMilli += backlashIncrease
            
            return ActionResult(
                success: true,
                message: "天机推演（首次免费），反噬 +1.0",
                deltas: Deltas(),
                newBacklashMilli: state.player.backlashMilli
            )
        }
        
        // 后续递增成本：base_cost * 1.2^daily_uses
        // 使用 Int64 算术：baseCost = 50, 每次 * 1200 / 1000
        var cost: Int64 = 50
        for _ in 0..<dailyUses {
            cost = cost * 1200 / 1000
        }
        
        // 反噬增加 = 1 + (daily_uses / 2)，转换为 milli
        // 如果 payWithT，额外 +0.5R
        let baseBacklashMilli: Int64 = 1000 + Int64(dailyUses / 2) * 1000
        let extraBacklashMilli: Int64 = payWithT ? 500 : 0
        let totalBacklashMilli = baseBacklashMilli + extraBacklashMilli
        
        if payWithT {
            // 使用天机券支付
            if state.shop.coupons < cost {
                return .failure("天机券不足，需要 \(cost) T")
            }
            
            state.shop.coupons -= cost
            state.player.dailyAuguryUses += 1
            state.player.backlashMilli += totalBacklashMilli
            
            let backlashDisplay = Double(totalBacklashMilli) / 1000.0
            return ActionResult(
                success: true,
                message: "天机推演（天机券），反噬 +\(String(format: "%.1f", backlashDisplay))",
                deltas: Deltas(t: -cost),
                newBacklashMilli: state.player.backlashMilli
            )
        } else {
            // 使用功德支付
            let spendResult = state.player.merit.spend(amount: cost)
            
            switch spendResult {
            case .success:
                state.player.dailyAuguryUses += 1
                state.player.backlashMilli += totalBacklashMilli
                
                // 更新 LuckScore
                let mapping = LuckMapping(
                    positiveScale: Double(state.player.merit.cap),
                    negativeScale: Double(abs(state.player.merit.debtLimit))
                )
                state.player.luck = mapping.map(gongde: state.player.merit.gongde)
                
                let backlashDisplay = Double(totalBacklashMilli) / 1000.0
                return ActionResult(
                    success: true,
                    message: "天机推演，反噬 +\(String(format: "%.1f", backlashDisplay))",
                    deltas: Deltas(g: -cost),
                    newBacklashMilli: state.player.backlashMilli
                )
                
            case .debtLimitReached:
                return .failure("功德不足，已达透支下限")
                
            case .invalidAmount:
                return .failure("无效金额")
            }
        }
    }
    
    // MARK: - Activate Defense (11.7)
    
    /// 激活护道
    /// - Manual 模式消耗顺序：Y → Reserve
    /// - 更新 defenseValue
    private func executeActivateDefense(
        state: inout SaveState,
        cost: Int64
    ) -> ActionResult {
        // Manual 模式：Y → Reserve（可组合消耗）
        let availableY = state.player.yBuffer
        let availableReserve = state.player.reserve
        
        // 先消耗 Y
        let consumeY = min(availableY, cost)
        let remaining = cost - consumeY
        
        // 再消耗 Reserve
        let consumeReserve = min(availableReserve, remaining)
        
        // 检查是否足够
        let totalConsumed = consumeY + consumeReserve
        if totalConsumed < cost {
            return .failure("资源不足，需要 \(cost)，可用 Y=\(availableY) + Reserve=\(availableReserve)")
        }
        
        // 执行消耗
        state.player.yBuffer -= consumeY
        state.player.reserve -= consumeReserve
        
        // 更新 defenseValue（增加护道强度）
        state.player.defenseValue = min(1000, state.player.defenseValue + cost)
        
        return ActionResult(
            success: true,
            message: "护道已激活，消耗 Y=\(consumeY) Reserve=\(consumeReserve)",
            deltas: Deltas(reserve: -consumeReserve, y: -consumeY)
        )
    }
    
    // MARK: - Pull Gacha (11.8)
    
    /// 抽卡
    /// - 只消耗 G
    /// - T 和 Y 不可用
    private func executePullGacha(
        state: inout SaveState,
        count: Int
    ) -> ActionResult {
        // 单抽成本
        let costPerPull: Int64 = 160
        let totalCost = costPerPull * Int64(count)
        
        // 只能使用 G，不能使用 T 或 Y
        let spendResult = state.player.merit.spend(amount: totalCost)
        
        switch spendResult {
        case .success:
            // 更新 LuckScore
            let mapping = LuckMapping(
                positiveScale: Double(state.player.merit.cap),
                negativeScale: Double(abs(state.player.merit.debtLimit))
            )
            state.player.luck = mapping.map(gongde: state.player.merit.gongde)
            
            // 更新 pity 计数（简化实现，实际抽卡逻辑在 GachaEngine）
            state.player.gachaPity += count
            
            return ActionResult(
                success: true,
                message: "锦鲤池 x\(count)，消耗 \(totalCost) 功德",
                deltas: Deltas(g: -totalCost)
            )
            
        case .debtLimitReached:
            return .failure("功德不足，锦鲤池只能使用功德支付")
            
        case .invalidAmount:
            return .failure("无效金额")
        }
    }
}

// MARK: - Debt BadMult Penalty (11.10)

/// 计算带负债惩罚的 BadMult
/// G < 0 时 BadMult * 1.2
public func calculateBadMultWithDebtPenalty(luckScore: LuckScore, isInDebt: Bool) -> Int64 {
    var badMult = luckScore.badMult
    if isInDebt {
        badMult = badMult * 1200 / 1000
    }
    return badMult
}
