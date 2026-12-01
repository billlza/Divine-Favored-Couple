// TopSegmentedControl.swift
// DivineFavoredCoupleApp
//
// Top navigation segmented control with F1-F5 shortcuts and badge indicators

import SwiftUI

/// Top segmented control for main navigation
/// Displays 5 tabs with F1-F5 shortcut hints and notification badges
public struct TopSegmentedControl: View {
    @Binding var selectedTab: Tab
    let badgeCounts: [Tab: Int]
    
    public init(selectedTab: Binding<Tab>, badgeCounts: [Tab: Int] = [:]) {
        self._selectedTab = selectedTab
        self.badgeCounts = badgeCounts
    }
    
    public var body: some View {
        HStack(spacing: 4) {
            ForEach(Tab.allCases, id: \.self) { tab in
                SegmentButton(
                    tab: tab,
                    isSelected: selectedTab == tab,
                    badgeCount: badgeCounts[tab] ?? 0
                ) {
                    withAnimation(.easeInOut(duration: 0.25)) {
                        selectedTab = tab
                    }
                }
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 6)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 16)
                        .stroke(Color.white.opacity(0.2), lineWidth: 1)
                )
        )
    }
}

/// Individual segment button with hover effects and badge
public struct SegmentButton: View {
    let tab: Tab
    let isSelected: Bool
    let badgeCount: Int
    let action: () -> Void
    
    @State private var isHovered = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    
    public init(tab: Tab, isSelected: Bool, badgeCount: Int, action: @escaping () -> Void) {
        self.tab = tab
        self.isSelected = isSelected
        self.badgeCount = badgeCount
        self.action = action
    }
    
    public var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                ZStack(alignment: .topTrailing) {
                    Image(systemName: tab.icon)
                        .font(.system(size: 14))
                    
                    // Badge indicator
                    if badgeCount > 0 {
                        Circle()
                            .fill(Color.red)
                            .frame(width: 6, height: 6)
                            .offset(x: 3, y: -3)
                    }
                }
                
                Text(tab.title)
                    .font(.system(size: 13, weight: isSelected ? .semibold : .regular))
                
                // F1-F5 shortcut hint
                Text(tab.shortcutKeyDisplay)
                    .font(.system(size: 9, design: .monospaced))
                    .foregroundColor(.white.opacity(0.4))
                    .padding(.horizontal, 4)
                    .padding(.vertical, 2)
                    .background(Color.white.opacity(0.1))
                    .cornerRadius(3)
            }
            .foregroundColor(isSelected ? .white : .gray)
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(
                RoundedRectangle(cornerRadius: 8)
                    .fill(isSelected ? tab.accentColor.opacity(0.3) : Color.clear)
                    .overlay(
                        RoundedRectangle(cornerRadius: 8)
                            .stroke(isSelected ? tab.accentColor.opacity(0.5) : Color.clear, lineWidth: 1)
                    )
            )
            .scaleEffect(scaleEffect)
        }
        .buttonStyle(.plain)
        .onHover { hovering in
            if reduceMotion {
                isHovered = hovering
            } else {
                withAnimation(.easeInOut(duration: 0.15)) {
                    isHovered = hovering
                }
            }
        }
        .accessibilityLabel("\(tab.title), \(tab.shortcutKeyDisplay)")
        .accessibilityHint(badgeCount > 0 ? "\(badgeCount)个通知" : "")
        .accessibilityAddTraits(isSelected ? .isSelected : [])
    }
    
    private var scaleEffect: CGFloat {
        if reduceMotion { return 1.0 }
        return isHovered && !isSelected ? 1.02 : 1.0
    }
}

/// Tab content transition modifier
public struct TabContentTransition: ViewModifier {
    let tab: Tab
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    
    public func body(content: Content) -> some View {
        content
            .transition(reduceMotion ? .opacity : .asymmetric(
                insertion: .opacity.combined(with: .scale(scale: 0.98)),
                removal: .opacity
            ))
            .animation(reduceMotion ? nil : .easeInOut(duration: 0.25), value: tab)
    }
}

public extension View {
    /// Apply tab content transition animation
    func tabContentTransition(for tab: Tab) -> some View {
        modifier(TabContentTransition(tab: tab))
    }
}

#if DEBUG
struct TopSegmentedControl_Previews: PreviewProvider {
    static var previews: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            
            VStack(spacing: 20) {
                TopSegmentedControl(
                    selectedTab: .constant(.home),
                    badgeCounts: [.home: 2, .augury: 1]
                )
                
                TopSegmentedControl(
                    selectedTab: .constant(.gacha),
                    badgeCounts: [:]
                )
            }
        }
    }
}
#endif
