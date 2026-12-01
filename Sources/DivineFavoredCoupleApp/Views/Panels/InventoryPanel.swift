// InventoryPanel.swift
// 背包面板 (C)
// Requirements: Platform Scope (C)

import SwiftUI
import GameKernel

/// 背包面板内容
public struct InventoryPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    
    public init() {}
    
    public var body: some View {
        VStack(spacing: 16) {
            // 背包容量
            HStack {
                Text("背包容量")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.7))
                
                Spacer()
                
                Text("0 / 50")
                    .font(.subheadline)
                    .foregroundColor(.white)
            }
            .padding(.horizontal)
            
            // 物品网格
            ScrollView {
                LazyVGrid(columns: Array(repeating: GridItem(.fixed(60), spacing: 8), count: 6), spacing: 8) {
                    // 空槽位占位
                    ForEach(0..<30, id: \.self) { index in
                        InventorySlot(item: nil, index: index)
                    }
                }
                .padding()
            }
            
            // 底部信息
            HStack {
                Text("提示: 点击物品查看详情，右键使用或丢弃")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.5))
                
                Spacer()
            }
            .padding(.horizontal)
            .padding(.bottom, 8)
        }
    }
}

/// 背包槽位
struct InventorySlot: View {
    let item: InventoryItem?
    let index: Int
    
    @State private var isHovered = false
    
    var body: some View {
        ZStack {
            // 槽位背景
            RoundedRectangle(cornerRadius: 8)
                .fill(Color.white.opacity(0.05))
                .overlay(
                    RoundedRectangle(cornerRadius: 8)
                        .stroke(Color.white.opacity(isHovered ? 0.3 : 0.1), lineWidth: 1)
                )
            
            if let item = item {
                // 物品图标
                Image(systemName: item.icon)
                    .font(.system(size: 24))
                    .foregroundColor(item.rarityColor)
                
                // 数量
                if item.quantity > 1 {
                    Text("\(item.quantity)")
                        .font(.system(size: 10, weight: .bold))
                        .foregroundColor(.white)
                        .padding(2)
                        .background(Color.black.opacity(0.6))
                        .cornerRadius(4)
                        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
                        .padding(4)
                }
            }
        }
        .frame(width: 60, height: 60)
        .onHover { hovering in
            isHovered = hovering
        }
    }
}

/// 背包物品
struct InventoryItem: Identifiable {
    let id: String
    let name: String
    let icon: String
    let rarity: ItemRarity
    let quantity: Int
    let description: String
    
    var rarityColor: Color {
        switch rarity {
        case .common: return .gray
        case .uncommon: return .green
        case .rare: return .blue
        case .epic: return .purple
        case .legendary: return .orange
        }
    }
}

/// 物品稀有度
enum ItemRarity: String, Codable {
    case common     // 普通
    case uncommon   // 优秀
    case rare       // 稀有
    case epic       // 史诗
    case legendary  // 传说
}

// MARK: - Preview

#Preview("Inventory Panel") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        InventoryPanel()
            .frame(width: 500, height: 450)
    }
}
