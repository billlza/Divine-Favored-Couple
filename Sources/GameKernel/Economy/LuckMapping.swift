import Foundation

/// Luck score [-100000, 100000] derived from 功德。
/// 使用 Int64 保证确定性，实际值 = value / 1000（即 -100.000 到 100.000）。
public struct LuckScore: Equatable, Sendable, Codable {
    /// 范围 -100000 到 100000，实际 LS = value / 1000
    public let value: Int64

    /// 从 Double 值初始化（会转换为 Int64 milli 格式）
    public init(clamped value: Double) {
        let milli = Int64(value * 1000)
        self.value = max(-100_000, min(100_000, milli))
    }
    
    /// 从 Int64 milli 值直接初始化
    public init(milli: Int64) {
        self.value = max(-100_000, min(100_000, milli))
    }
    
    /// 实际 LuckScore 值（-100 到 100）
    public var displayValue: Double {
        Double(value) / 1000.0
    }

    /// GoodMult = 2^(LS/50) * 1000，返回 Int64（1000 = 1.0）
    public var goodMult: Int64 {
        let ls = Double(value) / 1000.0
        return Int64(pow(2.0, ls / 50.0) * 1000.0)
    }

    /// BadMult = 2^(-LS/50) * 1000，返回 Int64（1000 = 1.0）
    public var badMult: Int64 {
        let ls = Double(value) / 1000.0
        return Int64(pow(2.0, -ls / 50.0) * 1000.0)
    }
    
    // MARK: - Legacy compatibility (Double-based)
    
    /// 兼容旧代码的 Double 乘数
    public var goodMultiplier: Double {
        Double(goodMult) / 1000.0
    }

    /// 兼容旧代码的 Double 乘数
    public var badMultiplier: Double {
        Double(badMult) / 1000.0
    }
}

public struct LuckMapping: Sendable {
    private let positiveScale: Double
    private let negativeScale: Double

    /// `positiveScale` 通常与 Cap 关联，`negativeScale` 与 DebtLimit 关联（用绝对值）。
    public init(positiveScale: Double, negativeScale: Double) {
        self.positiveScale = max(1, positiveScale)
        self.negativeScale = max(1, negativeScale)
    }

    /// 使用平滑双曲正切曲线映射功德余额到 LS。
    /// 返回 Int64 格式的 LuckScore（-100000 到 100000）
    public func map(gongde: Double) -> LuckScore {
        if gongde >= 0 {
            let ratio = gongde / positiveScale
            let ls = 100.0 * tanh(ratio)
            return LuckScore(clamped: ls)
        } else {
            let ratio = abs(gongde) / negativeScale
            let ls = -100.0 * tanh(ratio)
            return LuckScore(clamped: ls)
        }
    }
    
    /// 从 Int64 功德值映射
    public func map(gongde: Int64) -> LuckScore {
        map(gongde: Double(gongde))
    }
}
