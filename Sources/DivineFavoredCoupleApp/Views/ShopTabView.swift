// ShopTabView.swift
// DivineFavoredCoupleApp
//
// Redesigned shop interface with grid layout and purchase confirmation

import SwiftUI
import GameKernel

struct ShopTabView: View {
    @EnvironmentObject var gameState: GameStateManager
    @State private var showingPurchaseConfirm = false
    @State private var selectedItem: ShopItem?
    @State private var purchaseSuccess = false
    
    var body: some View {
        ZStack {
            XianxiaGradients.darkBackground.ignoresSafeArea()
            
            ScrollView {
                VStack(spacing: 24) {
                    // Title
                    ShopTitleView()
                        .padding(.top, 20)
                    
                    // Wallet
                    ShopWalletCard(
                        merit: gameState.merit.gongde,
                        coupons: gameState.coupons
                    )
                    
                    // Shop Categories
                    ShopCategorySection(
                        title: "功能道具",
                        items: ShopItem.functionalItems,
                        onSelect: { item in
                            selectedItem = item
                            showingPurchaseConfirm = true
                        }
                    )
                    
                    ShopCategorySection(
                        title: "资源补给",
                        items: ShopItem.resourceItems,
                        onSelect: { item in
                            selectedItem = item
                            showingPurchaseConfirm = true
                        }
                    )
                    
                    // Purchase result
                    if !gameState.lastPurchaseResult.isEmpty {
                        PurchaseResultBanner(message: gameState.lastPurchaseResult)
                    }
                }
                .padding()
            }
            
            // Purchase confirmation dialog
            if showingPurchaseConfirm, let item = selectedItem {
                PurchaseConfirmDialog(
                    item: item,
                    currentMerit: gameState.merit.gongde,
                    currentCoupons: gameState.coupons,
                    onConfirm: {
                        Task {
                            await performPurchase(item)
                            showingPurchaseConfirm = false
                            purchaseSuccess = true
                        }
                    },
                    onCancel: {
                        showingPurchaseConfirm = false
                    }
                )
                .transition(.opacity.combined(with: .scale(scale: 0.95)))
            }
            
            // Success animation
            if purchaseSuccess {
                PurchaseSuccessOverlay {
                    purchaseSuccess = false
                }
            }
        }
        .animation(.spring(response: 0.3, dampingFraction: 0.8), value: showingPurchaseConfirm)
        .animation(.spring(response: 0.3, dampingFraction: 0.8), value: purchaseSuccess)
    }
    
    private func performPurchase(_ item: ShopItem) async {
        switch item.action {
        case .concealment:
            await gameState.activateConcealment()
        case .augury:
            await gameState.useAugury()
        case .defense:
            await gameState.activateDefense()
        case .claimDaily:
            await gameState.claimDaily()
        case .buyMerit:
            // Placeholder for merit purchase
            break
        case .buyReserve:
            // Placeholder for reserve purchase
            break
        }
    }
}

// MARK: - Shop Title

struct ShopTitleView: View {
    @State private var glowOpacity: Double = 0.4
    
    var body: some View {
        VStack(spacing: 8) {
            Text("天机阁")
                .font(.system(size: 36, weight: .bold, design: .serif))
                .foregroundStyle(
                    LinearGradient(
                        colors: [Folio.jade, Folio.river, Folio.jade],
                        startPoint: .leading,
                        endPoint: .trailing
                    )
                )
                .shadow(color: Folio.jade.opacity(glowOpacity), radius: 15)
            
            Text("「功德换天机，天机券抵扣」")
                .font(.system(size: 14, design: .serif))
                .foregroundColor(.gray)
                .italic()
        }
        .onAppear {
            withAnimation(.easeInOut(duration: 2).repeatForever(autoreverses: true)) {
                glowOpacity = 0.7
            }
        }
    }
}

// MARK: - Wallet Card

struct ShopWalletCard: View {
    let merit: Int64
    let coupons: Int64
    
    var body: some View {
        HStack(spacing: 0) {
            WalletItem(
                icon: "sparkles",
                value: "\(merit)",
                label: "功德",
                color: Folio.brass
            )
            
            Divider()
                .frame(height: 50)
                .background(Color.white.opacity(0.2))
            
            WalletItem(
                icon: "ticket.fill",
                value: "\(coupons)",
                label: "天机券",
                color: Folio.jade
            )
            
            Divider()
                .frame(height: 50)
                .background(Color.white.opacity(0.2))
            
            WalletItem(
                icon: "percent",
                value: "80%",
                label: "VIP汇率",
                color: Folio.jade
            )
        }
        .padding(.vertical, 20)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 16)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
}

struct WalletItem: View {
    let icon: String
    let value: String
    let label: String
    let color: Color
    
    var body: some View {
        VStack(spacing: 6) {
            Image(systemName: icon)
                .font(.system(size: 20))
                .foregroundColor(color)
            
            Text(value)
                .font(.system(size: 22, weight: .bold, design: .rounded))
                .foregroundColor(.white)
            
            Text(label)
                .font(.system(size: 11))
                .foregroundColor(.gray)
        }
        .frame(maxWidth: .infinity)
    }
}

// MARK: - Shop Category Section

struct ShopCategorySection: View {
    let title: String
    let items: [ShopItem]
    let onSelect: (ShopItem) -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(title)
                .font(.system(size: 16, weight: .semibold))
                .foregroundColor(.white)
            
            LazyVGrid(columns: [
                GridItem(.flexible(), spacing: 12),
                GridItem(.flexible(), spacing: 12)
            ], spacing: 12) {
                ForEach(items) { item in
                    ShopItemCardView(item: item, onTap: { onSelect(item) })
                }
            }
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 16)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
}

// MARK: - Shop Item Model

struct ShopItem: Identifiable {
    let id = UUID()
    let name: String
    let description: String
    let icon: String
    let iconColor: Color
    let cost: Int
    let costType: CostType
    let action: ShopAction
    
    enum CostType {
        case merit
        case coupon
        case free
    }
    
    static let functionalItems: [ShopItem] = [
        ShopItem(
            name: "遮掩天机",
            description: "降低高危事件概率50%，持续1小时",
            icon: "eye.slash.fill",
            iconColor: Folio.wisteria,
            cost: 50,
            costType: .merit,
            action: .concealment
        ),
        ShopItem(
            name: "天机推演",
            description: "预测未来事件走向",
            icon: "sparkle.magnifyingglass",
            iconColor: Folio.jade,
            cost: 0,
            costType: .coupon,
            action: .augury
        ),
        ShopItem(
            name: "护道结界",
            description: "提升离线生存率",
            icon: "shield.fill",
            iconColor: Folio.river,
            cost: 50,
            costType: .merit,
            action: .defense
        ),
        ShopItem(
            name: "领取日功德",
            description: "每日一次免费领取",
            icon: "gift.fill",
            iconColor: Folio.brass,
            cost: 0,
            costType: .free,
            action: .claimDaily
        )
    ]
    
    static let resourceItems: [ShopItem] = [
        ShopItem(
            name: "功德补给",
            description: "购买100功德",
            icon: "sparkles",
            iconColor: Folio.brass,
            cost: 10,
            costType: .coupon,
            action: .buyMerit
        ),
        ShopItem(
            name: "余庆补给",
            description: "购买50余庆",
            icon: "heart.fill",
            iconColor: Folio.rosewood,
            cost: 20,
            costType: .coupon,
            action: .buyReserve
        )
    ]
}

enum ShopAction {
    case concealment
    case augury
    case defense
    case claimDaily
    case buyMerit
    case buyReserve
}

// MARK: - Shop Item Card

struct ShopItemCardView: View {
    let item: ShopItem
    let onTap: () -> Void
    
    @State private var isHovered = false
    @State private var isPressed = false
    
    var body: some View {
        Button(action: onTap) {
            VStack(spacing: 10) {
                // Icon
                ZStack {
                    Circle()
                        .fill(item.iconColor.opacity(0.2))
                        .frame(width: 56, height: 56)
                    
                    Image(systemName: item.icon)
                        .font(.system(size: 24))
                        .foregroundColor(item.iconColor)
                }
                .shadow(color: item.iconColor.opacity(isHovered ? 0.4 : 0), radius: 10)
                
                // Name
                Text(item.name)
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundColor(.white)
                
                // Description
                Text(item.description)
                    .font(.system(size: 11))
                    .foregroundColor(.gray)
                    .multilineTextAlignment(.center)
                    .lineLimit(2)
                    .frame(height: 30)
                
                // Price
                HStack(spacing: 4) {
                    if item.costType == .free {
                        Text("免费")
                            .font(.system(size: 13, weight: .semibold))
                            .foregroundColor(Folio.jade)
                    } else {
                        Image(systemName: item.costType == .merit ? "sparkles" : "ticket.fill")
                            .font(.system(size: 11))
                            .foregroundColor(item.costType == .merit ? Folio.brass : Folio.jade)
                        
                        Text("\(item.cost)")
                            .font(.system(size: 13, weight: .semibold))
                            .foregroundColor(.white)
                    }
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(
                    Capsule()
                        .fill(item.iconColor.opacity(0.2))
                )
            }
            .padding(12)
            .frame(maxWidth: .infinity)
            .background(
                RoundedRectangle(cornerRadius: 12)
                    .fill(Color.white.opacity(isHovered ? 0.08 : 0.03))
                    .overlay(
                        RoundedRectangle(cornerRadius: 12)
                            .stroke(item.iconColor.opacity(isHovered ? 0.3 : 0.1), lineWidth: 1)
                    )
            )
            .scaleEffect(isPressed ? 0.97 : (isHovered ? 1.02 : 1.0))
        }
        .buttonStyle(.plain)
        .onHover { hovering in
            withAnimation(.easeInOut(duration: 0.15)) {
                isHovered = hovering
            }
        }
        .simultaneousGesture(
            DragGesture(minimumDistance: 0)
                .onChanged { _ in isPressed = true }
                .onEnded { _ in isPressed = false }
        )
    }
}

// MARK: - Purchase Confirm Dialog

struct PurchaseConfirmDialog: View {
    let item: ShopItem
    let currentMerit: Int64
    let currentCoupons: Int64
    let onConfirm: () -> Void
    let onCancel: () -> Void
    
    private var canAfford: Bool {
        switch item.costType {
        case .free: return true
        case .merit: return currentMerit >= Int64(item.cost)
        case .coupon: return currentCoupons >= Int64(item.cost)
        }
    }
    
    private var balanceText: String {
        if item.costType == .merit {
            return "\(currentMerit)"
        } else {
            return "\(currentCoupons)"
        }
    }
    
    var body: some View {
        ZStack {
            Color.black.opacity(0.6)
                .ignoresSafeArea()
                .onTapGesture { onCancel() }
            
            dialogContent
        }
    }
    
    private var dialogContent: some View {
        VStack(spacing: 20) {
            dialogHeader
            
            Divider()
                .background(Color.white.opacity(0.2))
            
            costBreakdown
            
            dialogButtons
        }
        .padding(24)
        .frame(width: 320)
        .background(dialogBackground)
    }
    
    private var dialogHeader: some View {
        VStack(spacing: 8) {
            ZStack {
                Circle()
                    .fill(item.iconColor.opacity(0.2))
                    .frame(width: 64, height: 64)
                
                Image(systemName: item.icon)
                    .font(.system(size: 28))
                    .foregroundColor(item.iconColor)
            }
            
            Text(item.name)
                .font(.system(size: 18, weight: .bold))
                .foregroundColor(.white)
            
            Text(item.description)
                .font(.system(size: 13))
                .foregroundColor(.gray)
                .multilineTextAlignment(.center)
        }
    }
    
    private var costBreakdown: some View {
        VStack(spacing: 8) {
            costRow
            balanceRow
            
            if !canAfford {
                insufficientFundsWarning
            }
        }
    }
    
    private var costRow: some View {
        HStack {
            Text("费用")
                .font(.system(size: 14))
                .foregroundColor(.gray)
            Spacer()
            costValue
        }
    }
    
    @ViewBuilder
    private var costValue: some View {
        if item.costType == .free {
            Text("免费")
                .font(.system(size: 14))
                .foregroundColor(Folio.jade)
        } else {
            HStack(spacing: 4) {
                Image(systemName: item.costType == .merit ? "sparkles" : "ticket.fill")
                    .foregroundColor(item.costType == .merit ? Folio.brass : Folio.jade)
                Text("\(item.cost)")
                    .foregroundColor(.white)
            }
            .font(.system(size: 14))
        }
    }
    
    private var balanceRow: some View {
        HStack {
            Text("当前余额")
                .font(.system(size: 14))
                .foregroundColor(.gray)
            Spacer()
            HStack(spacing: 4) {
                Image(systemName: item.costType == .merit ? "sparkles" : "ticket.fill")
                    .foregroundColor(item.costType == .merit ? Folio.brass : Folio.jade)
                Text(balanceText)
                    .foregroundColor(.white)
            }
            .font(.system(size: 14))
        }
    }
    
    private var insufficientFundsWarning: some View {
        HStack {
            Image(systemName: "exclamationmark.triangle.fill")
                .foregroundColor(Folio.warning)
            Text("余额不足")
                .foregroundColor(Folio.warning)
        }
        .font(.system(size: 13))
    }
    
    private var dialogButtons: some View {
        HStack(spacing: 12) {
            cancelButton
            confirmButton
        }
    }
    
    private var cancelButton: some View {
        Button(action: onCancel) {
            Text("取消")
                .font(.system(size: 15, weight: .medium))
                .foregroundColor(.white)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
                .background(
                    RoundedRectangle(cornerRadius: 10)
                        .fill(Color.white.opacity(0.1))
                )
        }
        .buttonStyle(.plain)
    }
    
    private var confirmButton: some View {
        Button(action: onConfirm) {
            Text("确认购买")
                .font(.system(size: 15, weight: .semibold))
                .foregroundColor(.white)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
                .background(
                    RoundedRectangle(cornerRadius: 10)
                        .fill(canAfford ? item.iconColor : Color.gray)
                )
        }
        .buttonStyle(.plain)
        .disabled(!canAfford)
    }
    
    private var dialogBackground: some View {
        RoundedRectangle(cornerRadius: 20)
            .fill(.ultraThinMaterial)
            .overlay(
                RoundedRectangle(cornerRadius: 20)
                    .stroke(Color.white.opacity(0.1), lineWidth: 1)
            )
    }
}

// MARK: - Purchase Success Overlay

struct PurchaseSuccessOverlay: View {
    let onComplete: () -> Void
    
    @State private var scale: CGFloat = 0.5
    @State private var opacity: Double = 0
    
    var body: some View {
        ZStack {
            Color.black.opacity(0.4)
                .ignoresSafeArea()
            
            VStack(spacing: 16) {
                Image(systemName: "checkmark.circle.fill")
                    .font(.system(size: 60))
                    .foregroundColor(Folio.jade)
                
                Text("购买成功!")
                    .font(.system(size: 20, weight: .bold))
                    .foregroundColor(.white)
            }
            .scaleEffect(scale)
            .opacity(opacity)
        }
        .onAppear {
            withAnimation(.spring(response: 0.4, dampingFraction: 0.6)) {
                scale = 1.0
                opacity = 1.0
            }
            
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.2) {
                withAnimation(.easeOut(duration: 0.2)) {
                    opacity = 0
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) {
                    onComplete()
                }
            }
        }
    }
}

// MARK: - Purchase Result Banner

struct PurchaseResultBanner: View {
    let message: String
    
    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: "info.circle.fill")
                .foregroundColor(Folio.brass)
            
            Text(message)
                .font(.system(size: 13))
                .foregroundColor(Folio.brass)
        }
        .padding(12)
        .frame(maxWidth: .infinity)
        .background(
            RoundedRectangle(cornerRadius: 10)
                .fill(Folio.brass.opacity(0.1))
                .overlay(
                    RoundedRectangle(cornerRadius: 10)
                        .stroke(Folio.brass.opacity(0.3), lineWidth: 1)
                )
        )
    }
}
