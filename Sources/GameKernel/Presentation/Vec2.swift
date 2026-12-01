// Vec2.swift
// 通用 2D 向量（固定点数）
// Requirements: 8.5

import Foundation

/// 2D 向量，使用 Int32 固定点数（permille: 1000 = 1.0）
/// 用于替代 SIMD2<Float>，确保 Codable 和 JSON round-trip 精确性
public struct Vec2: Codable, Sendable, Equatable, Hashable {
    /// X 坐标（permille: 1000 = 1.0）
    public var x: Int32
    /// Y 坐标（permille: 1000 = 1.0）
    public var y: Int32
    
    public init(x: Int32, y: Int32) {
        self.x = x
        self.y = y
    }
    
    /// 转换为 Float 的 X 值
    public var floatX: Float { Float(x) / 1000.0 }
    /// 转换为 Float 的 Y 值
    public var floatY: Float { Float(y) / 1000.0 }
    
    /// 零向量
    public static let zero = Vec2(x: 0, y: 0)
    
    /// 从 Float 创建（会四舍五入到最近的 permille）
    public static func fromFloat(x: Float, y: Float) -> Vec2 {
        Vec2(x: Int32((x * 1000).rounded()), y: Int32((y * 1000).rounded()))
    }
}
