import Foundation

/// Core economy state for 功德（G）与相关上限。
/// 使用 Int64 保证确定性，避免浮点误差。
public struct MeritState: Sendable, Codable, Equatable {
    public private(set) var gongde: Int64
    public var cap: Int64
    public var daily: Int64

    /// 透支下限（负数），遵循设计：DebtLimit = -Daily。
    public var debtLimit: Int64 {
        -daily
    }

    public init(
        gongde: Int64 = 0,
        cap: Int64 = 1000,
        daily: Int64 = 120
    ) {
        self.gongde = gongde
        self.cap = cap
        self.daily = daily
    }
    
    /// 直接设置功德值（用于测试或特殊场景）
    public mutating func setGongde(_ value: Int64) {
        gongde = value
    }

    /// 发放每日功德，超出上限的 30% 进入余庆缓冲。
    /// 返回 (grantedToG, overflowToY)
    @discardableResult
    public mutating func grantDaily() -> DailyGrantResult {
        let availableHeadroom = max(0, cap - gongde)
        let grantToG = min(daily, availableHeadroom)
        let overflow = max(0, daily - availableHeadroom)
        // 30% 溢出进入 Y：overflow * 300 / 1000
        let overflowToY = overflow * 300 / 1000

        gongde += grantToG

        return DailyGrantResult(grantedToG: grantToG, overflowToY: overflowToY)
    }

    /// 功德支付，遵循 DebtLimit 约束。
    @discardableResult
    public mutating func spend(amount: Int64) -> SpendOutcome {
        guard amount >= 0 else { return .invalidAmount }

        let projected = gongde - amount
        if projected < debtLimit {
            return .debtLimitReached(current: gongde, limit: debtLimit)
        }

        gongde = projected
        return .success(remaining: gongde)
    }
    
    /// 增加功德（用于奖励等场景）
    public mutating func add(_ amount: Int64) {
        gongde += amount
    }
}

public struct DailyGrantResult: Sendable, Equatable {
    public let grantedToG: Int64
    public let overflowToY: Int64
    
    public init(grantedToG: Int64, overflowToY: Int64) {
        self.grantedToG = grantedToG
        self.overflowToY = overflowToY
    }
}

public enum SpendOutcome: CustomStringConvertible, Equatable, Sendable {
    case success(remaining: Int64)
    case debtLimitReached(current: Int64, limit: Int64)
    case invalidAmount

    public var description: String {
        switch self {
        case .success(let remaining):
            return "success (G=\(remaining))"
        case .debtLimitReached(let current, let limit):
            return "debt-limit-reached (G=\(current), limit=\(limit))"
        case .invalidAmount:
            return "invalid-amount"
        }
    }
}
