// WindowConfig.swift
// 窗口配置
// Requirements: Platform Scope

import Foundation
import AppKit

/// 窗口配置
struct WindowConfig {
    /// 最小窗口尺寸
    static let minimumSize = CGSize(width: 1100, height: 720)
    
    /// 默认窗口尺寸
    static let defaultSize = CGSize(width: 1400, height: 900)
    
    /// 检测当前硬件并返回推荐的质量档位
    static func detectQualityLevel() -> QualityLevel {
        // 检测是否为 Apple Silicon
        var sysinfo = utsname()
        uname(&sysinfo)
        let machine = withUnsafePointer(to: &sysinfo.machine) {
            $0.withMemoryRebound(to: CChar.self, capacity: 1) {
                String(cString: $0)
            }
        }
        
        // Apple Silicon 机型以 "arm64" 开头
        let isAppleSilicon = machine.contains("arm64")
        
        if isAppleSilicon {
            // Apple Silicon: 检查内存决定 mid 或 high
            let memoryGB = ProcessInfo.processInfo.physicalMemory / (1024 * 1024 * 1024)
            if memoryGB >= 16 {
                return .high
            } else {
                return .mid
            }
        } else {
            // Intel Mac: 使用 low 档位
            return .low
        }
    }
    
    /// 用户偏好的质量档位 (可覆盖自动检测)
    static var userPreferredQuality: QualityLevel? {
        get {
            guard let rawValue = UserDefaults.standard.string(forKey: "preferredQualityLevel") else {
                return nil
            }
            return QualityLevel(rawValue: rawValue)
        }
        set {
            UserDefaults.standard.set(newValue?.rawValue, forKey: "preferredQualityLevel")
        }
    }
    
    /// 获取当前应使用的质量档位
    static var currentQualityLevel: QualityLevel {
        return userPreferredQuality ?? detectQualityLevel()
    }

    /// 是否显示性能 HUD（调试/调参用）
    static var showPerformanceOverlay: Bool {
        get { UserDefaults.standard.bool(forKey: "showPerformanceOverlay") }
        set { UserDefaults.standard.set(newValue, forKey: "showPerformanceOverlay") }
    }
}

// MARK: - 质量档位扩展

extension QualityLevel {
    /// 视差层数量
    var parallaxLayerCount: Int {
        switch self {
        case .low: return 6
        case .mid: return 8
        case .high: return 8
        }
    }
    
    /// 最大粒子数
    var particleMaxCount: Int {
        switch self {
        case .low: return 500
        case .mid: return 2000
        case .high: return 5000
        }
    }
    
    /// God Ray 采样数
    var godRaySamples: Int {
        switch self {
        case .low: return 12
        case .mid: return 28
        case .high: return 48
        }
    }
    
    /// 目标帧率
    var targetFPS: Int {
        return 60  // 所有档位都目标 60fps
    }
    
    /// 是否启用高级效果
    var advancedEffectsEnabled: Bool {
        switch self {
        case .low: return false
        case .mid, .high: return true
        }
    }
    
    /// 纹理质量
    var textureQuality: TextureQuality {
        switch self {
        case .low: return .low
        case .mid: return .medium
        case .high: return .high
        }
    }
}

/// 纹理质量
enum TextureQuality: String, Codable {
    case low
    case medium
    case high
    
    /// 纹理尺寸乘数
    var sizeMultiplier: Float {
        switch self {
        case .low: return 0.5
        case .medium: return 1.0
        case .high: return 2.0
        }
    }
}
