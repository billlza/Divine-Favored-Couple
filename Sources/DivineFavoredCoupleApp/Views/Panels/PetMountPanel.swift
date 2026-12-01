// PetMountPanel.swift
// 宠物坐骑面板 (B)
// Requirements: Platform Scope (B)

import SwiftUI
import GameKernel

/// 宠物坐骑面板内容
public struct PetMountPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    
    @State private var selectedTab: PetMountTab = .pets
    
    public init() {}
    
    public var body: some View {
        VStack(spacing: 0) {
            // 标签切换
            HStack(spacing: 0) {
                PetMountTabButton(
                    title: "宠物",
                    icon: "pawprint.fill",
                    isSelected: selectedTab == .pets
                ) {
                    selectedTab = .pets
                }
                
                PetMountTabButton(
                    title: "坐骑",
                    icon: "hare.fill",
                    isSelected: selectedTab == .mounts
                ) {
                    selectedTab = .mounts
                }
            }
            .padding(.horizontal)
            .padding(.top, 8)
            
            Divider()
                .background(Color.white.opacity(0.2))
                .padding(.top, 8)
            
            // 内容
            switch selectedTab {
            case .pets:
                PetsView()
            case .mounts:
                MountsView()
            }
        }
    }
}

enum PetMountTab {
    case pets
    case mounts
}

/// 标签按钮
struct PetMountTabButton: View {
    let title: String
    let icon: String
    let isSelected: Bool
    let action: () -> Void
    
    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                Text(title)
            }
            .font(.system(size: 14, weight: isSelected ? .semibold : .regular))
            .foregroundColor(isSelected ? .white : .white.opacity(0.6))
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .background(
                RoundedRectangle(cornerRadius: 8)
                    .fill(isSelected ? Color.pink.opacity(0.3) : Color.clear)
            )
        }
        .buttonStyle(.plain)
    }
}

/// 宠物视图
struct PetsView: View {
    var body: some View {
        VStack(spacing: 16) {
            // 当前宠物
            HStack {
                Text("当前宠物")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.7))
                
                Spacer()
            }
            .padding(.horizontal)
            .padding(.top, 16)
            
            // 空状态
            VStack(spacing: 12) {
                Image(systemName: "pawprint")
                    .font(.system(size: 48))
                    .foregroundColor(.white.opacity(0.3))
                
                Text("暂无宠物")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.5))
                
                Text("通过锦鲤池或任务获取宠物")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.4))
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            
            Spacer()
        }
    }
}

/// 坐骑视图
struct MountsView: View {
    var body: some View {
        VStack(spacing: 16) {
            // 当前坐骑
            HStack {
                Text("当前坐骑")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.7))
                
                Spacer()
                
                // 召唤按钮
                Button(action: {}) {
                    HStack(spacing: 4) {
                        Image(systemName: "sparkles")
                        Text("召唤 (Z)")
                    }
                    .font(.system(size: 12))
                    .foregroundColor(.pink)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    .background(Color.pink.opacity(0.2))
                    .cornerRadius(6)
                }
                .buttonStyle(.plain)
                .disabled(true)
            }
            .padding(.horizontal)
            .padding(.top, 16)
            
            // 空状态
            VStack(spacing: 12) {
                Image(systemName: "hare")
                    .font(.system(size: 48))
                    .foregroundColor(.white.opacity(0.3))
                
                Text("暂无坐骑")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.5))
                
                Text("通过锦鲤池或任务获取坐骑")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.4))
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            
            Spacer()
        }
    }
}

// MARK: - Preview

#Preview("Pet Mount Panel") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        PetMountPanel()
            .frame(width: 500, height: 400)
    }
}
