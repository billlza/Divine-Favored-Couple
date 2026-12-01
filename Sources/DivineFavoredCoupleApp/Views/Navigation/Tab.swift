// Tab.swift
// DivineFavoredCoupleApp
//
// Tab enum for main navigation with F1-F5 shortcuts

import SwiftUI

/// Main navigation tabs for the app
/// F1-F5 keyboard shortcuts (note: SwiftUI onKeyPress doesn't directly support F keys)
public enum Tab: String, CaseIterable, Sendable {
    case scene = "世界"
    case home = "主页"
    case gacha = "锦鲤池"
    case shop = "商店"
    case augury = "推演"
    
    /// SF Symbol icon for the tab
    public var icon: String {
        switch self {
        case .scene: return "mountain.2.fill"
        case .home: return "house.fill"
        case .gacha: return "drop.fill"
        case .shop: return "cart.fill"
        case .augury: return "sparkles"
        }
    }
    
    /// Accent color for the tab
    public var accentColor: Color {
        switch self {
        case .scene: return .cyan
        case .home: return .yellow
        case .gacha: return .orange
        case .shop: return .green
        case .augury: return .purple
        }
    }
    
    /// Display title
    public var title: String { rawValue }
    
    /// F-key shortcut number (F1-F5)
    public var shortcutKey: Int {
        switch self {
        case .scene: return 1
        case .home: return 2
        case .gacha: return 3
        case .shop: return 4
        case .augury: return 5
        }
    }
    
    /// Shortcut key display string
    public var shortcutKeyDisplay: String {
        "F\(shortcutKey)"
    }
}
