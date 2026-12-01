// GachaTabView.swift
// DivineFavoredCoupleApp
//
// Redesigned gacha interface with animated koi pond and dramatic reveal animations

import SwiftUI
import GameKernel

struct GachaTabView: View {
    @EnvironmentObject var gameState: GameStateManager
    @State private var showResults = false
    @State private var isAnimatingPull = false
    
    var body: some View {
        ZStack {
            XianxiaGradients.darkBackground.ignoresSafeArea()
            
            ScrollView {
                VStack(spacing: 32) {
                    // Title
                    GachaTitleView()
                        .padding(.top, 20)
                    
                    // Animated Koi Pond
                    AnimatedKoiPond()
                        .frame(height: 280)
                    
                    // Pull Buttons
                    GachaPullButtons(
                        onSinglePull: performSinglePull,
                        onTenPull: performTenPull,
                        isDisabled: isAnimatingPull || gameState.showingGachaAnimation,
                        currentMerit: gameState.merit.gongde
                    )
                    
                    // Pity Info
                    GachaPityInfo()
                    
                    // Results
                    if showResults && !gameState.lastGachaResults.isEmpty {
                        GachaResultsGrid(results: gameState.lastGachaResults)
                            .transition(.asymmetric(
                                insertion: .scale(scale: 0.9).combined(with: .opacity),
                                removal: .opacity
                            ))
                    }
                }
                .padding()
                .frame(maxWidth: .infinity)
            }
            
            // Pull Animation Overlay
            if isAnimatingPull {
                GachaPullAnimationOverlay(
                    results: gameState.lastGachaResults,
                    onComplete: {
                        withAnimation(.spring(response: 0.4, dampingFraction: 0.8)) {
                            isAnimatingPull = false
                            showResults = true
                        }
                    }
                )
                .transition(.opacity)
            }
        }
    }
    
    private func performSinglePull() {
        Task {
            withAnimation { isAnimatingPull = true }
            await gameState.singlePull()
        }
    }
    
    private func performTenPull() {
        Task {
            withAnimation { isAnimatingPull = true }
            await gameState.tenPull()
        }
    }
}

// MARK: - Title View

struct GachaTitleView: View {
    @State private var glowOpacity: Double = 0.5
    
    var body: some View {
        VStack(spacing: 8) {
            Text("锦鲤池")
                .font(.system(size: 36, weight: .bold, design: .serif))
                .foregroundStyle(
                    LinearGradient(
                        colors: [Folio.brass, Folio.amber, Folio.brass],
                        startPoint: .leading,
                        endPoint: .trailing
                    )
                )
                .shadow(color: Folio.amber.opacity(glowOpacity), radius: 20)
            
            Text("「天机不可泄露，唯有缘者得之」")
                .font(.system(size: 14, design: .serif))
                .foregroundColor(.gray)
                .italic()
        }
        .onAppear {
            withAnimation(.easeInOut(duration: 2).repeatForever(autoreverses: true)) {
                glowOpacity = 0.8
            }
        }
    }
}

// MARK: - Animated Koi Pond

struct AnimatedKoiPond: View {
    @State private var rippleScale: CGFloat = 0.8
    @State private var rippleOpacity: Double = 0.6
    @State private var koiRotation: Double = 0
    @State private var koiOffset: CGFloat = 0
    @State private var particlePhase: Double = 0
    
    var body: some View {
        ZStack {
            // Water ripples
            ForEach(0..<3, id: \.self) { i in
                Circle()
                    .stroke(
                        LinearGradient(
                            colors: [Folio.jade.opacity(0.3), Folio.river.opacity(0.1)],
                            startPoint: .top,
                            endPoint: .bottom
                        ),
                        lineWidth: 2
                    )
                    .frame(width: 200 + CGFloat(i) * 60, height: 200 + CGFloat(i) * 60)
                    .scaleEffect(rippleScale + CGFloat(i) * 0.1)
                    .opacity(rippleOpacity - Double(i) * 0.15)
            }
            
            // Glow background
            Circle()
                .fill(
                    RadialGradient(
                        colors: [
                            Folio.jade.opacity(0.4),
                            Folio.wisteria.opacity(0.2),
                            Color.clear
                        ],
                        center: .center,
                        startRadius: 0,
                        endRadius: 150
                    )
                )
                .frame(width: 300, height: 300)
            
            // Floating particles
            ForEach(0..<12, id: \.self) { i in
                PondParticle(index: i, phase: particlePhase)
            }
            
            // Koi fish
            KoiFish(rotation: koiRotation, offset: koiOffset)
        }
        .onAppear {
            // Ripple animation
            withAnimation(.easeInOut(duration: 3).repeatForever(autoreverses: true)) {
                rippleScale = 1.0
                rippleOpacity = 0.3
            }
            
            // Koi swimming animation
            withAnimation(.easeInOut(duration: 4).repeatForever(autoreverses: true)) {
                koiRotation = 15
                koiOffset = 20
            }
            
            // Particle animation
            withAnimation(.linear(duration: 8).repeatForever(autoreverses: false)) {
                particlePhase = .pi * 2
            }
        }
    }
}

struct KoiFish: View {
    let rotation: Double
    let offset: CGFloat
    
    @State private var tailWag: Double = 0
    
    var body: some View {
        Image(systemName: "fish.fill")
            .resizable()
            .aspectRatio(contentMode: .fit)
            .frame(width: 100, height: 100)
            .foregroundStyle(
                LinearGradient(
                    colors: [Folio.amber, Folio.warning, Folio.rosewood],
                    startPoint: .topLeading,
                    endPoint: .bottomTrailing
                )
            )
            .shadow(color: Folio.amber.opacity(0.6), radius: 25)
            .rotationEffect(.degrees(rotation + tailWag))
            .offset(x: offset, y: -offset / 2)
            .onAppear {
                withAnimation(.easeInOut(duration: 0.5).repeatForever(autoreverses: true)) {
                    tailWag = 5
                }
            }
    }
}

struct PondParticle: View {
    let index: Int
    let phase: Double
    
    var body: some View {
        Circle()
            .fill(particleColor)
            .frame(width: particleSize, height: particleSize)
            .offset(x: xOffset, y: yOffset)
            .opacity(opacity)
    }
    
    private var particleColor: Color {
        [Folio.jade, .white, Folio.brass, Folio.amber][index % 4].opacity(0.7)
    }
    
    private var particleSize: CGFloat {
        CGFloat(3 + (index % 4))
    }
    
    private var baseAngle: Double {
        Double(index) * (.pi * 2 / 12)
    }
    
    private var radius: CGFloat {
        CGFloat(80 + (index % 3) * 30)
    }
    
    private var xOffset: CGFloat {
        cos(baseAngle + phase) * radius
    }
    
    private var yOffset: CGFloat {
        sin(baseAngle + phase) * radius * 0.6
    }
    
    private var opacity: Double {
        0.4 + sin(phase + Double(index)) * 0.3
    }
}

// MARK: - Pull Buttons

struct GachaPullButtons: View {
    private static let singlePullCost: Int64 = 160
    private static let tenPullCost: Int64 = singlePullCost * 10

    let onSinglePull: () -> Void
    let onTenPull: () -> Void
    let isDisabled: Bool
    let currentMerit: Int64
    
    var body: some View {
        HStack(spacing: 24) {
            GachaPullButton(
                title: "单抽",
                cost: Self.singlePullCost,
                action: onSinglePull,
                isDisabled: isDisabled || currentMerit < Self.singlePullCost
            )
            
            GachaPullButton(
                title: "十连",
                cost: Self.tenPullCost,
                action: onTenPull,
                isDisabled: isDisabled || currentMerit < Self.tenPullCost
            )
        }
    }
}

struct GachaPullButton: View {
    let title: String
    let cost: Int64
    let action: () -> Void
    let isDisabled: Bool
    
    @State private var isPressed = false
    @State private var isHovered = false
    
    var body: some View {
        Button(action: action) {
            VStack(spacing: 6) {
                Text(title)
                    .font(.system(size: 18, weight: .bold))
                
                HStack(spacing: 4) {
                    Image(systemName: "sparkles")
                        .font(.system(size: 12))
                    Text("\(cost) 功德")
                        .font(.system(size: 13))
                }
                .opacity(0.9)
            }
            .foregroundColor(isDisabled ? .gray : .white)
            .frame(width: 120, height: 70)
            .background(
                RoundedRectangle(cornerRadius: 16)
                    .fill(
                        isDisabled
                            ? LinearGradient(colors: [.gray.opacity(0.3), .gray.opacity(0.2)], startPoint: .top, endPoint: .bottom)
                            : LinearGradient(colors: [Folio.amber, Folio.warning], startPoint: .top, endPoint: .bottom)
                    )
                    .overlay(
                        RoundedRectangle(cornerRadius: 16)
                            .stroke(
                                LinearGradient(colors: [Folio.brass.opacity(0.6), Folio.amber.opacity(0.3)], startPoint: .top, endPoint: .bottom),
                                lineWidth: isHovered ? 2 : 1
                            )
                    )
            )
            .scaleEffect(isPressed ? 0.95 : (isHovered ? 1.05 : 1.0))
            .shadow(color: isDisabled ? .clear : Folio.amber.opacity(isHovered ? 0.6 : 0.3), radius: isHovered ? 15 : 10)
        }
        .buttonStyle(.plain)
        .disabled(isDisabled)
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

// MARK: - Pity Info

struct GachaPityInfo: View {
    var body: some View {
        VStack(spacing: 12) {
            Text("概率说明")
                .font(.system(size: 15, weight: .semibold))
                .foregroundColor(.white)
            
            HStack(spacing: 16) {
                GachaRarityBadge(name: "普通", color: .gray, rate: "82%")
                GachaRarityBadge(name: "稀有", color: Folio.river, rate: "15%")
                GachaRarityBadge(name: "史诗", color: Folio.wisteria, rate: "2.7%")
                GachaRarityBadge(name: "传说", color: Folio.amber, rate: "0.3%")
            }
            
            Text("10抽保底史诗 · 90抽保底传说 · 75抽起软保底")
                .font(.system(size: 12))
                .foregroundColor(.gray)
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 12)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
}

struct GachaRarityBadge: View {
    let name: String
    let color: Color
    let rate: String
    
    var body: some View {
        VStack(spacing: 4) {
            Circle()
                .fill(color)
                .frame(width: 14, height: 14)
                .shadow(color: color.opacity(0.5), radius: 4)
            Text(name)
                .font(.system(size: 12))
                .foregroundColor(.white)
            Text(rate)
                .font(.system(size: 10))
                .foregroundColor(.gray)
        }
    }
}

// MARK: - Results Grid

struct GachaResultsGrid: View {
    let results: [GachaOutcome]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("抽卡结果")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundColor(.white)
                
                Spacer()
                
                if hasHighRarity {
                    Text("🎉 恭喜获得稀有物品!")
                        .font(.system(size: 12))
                        .foregroundColor(Folio.amber)
                }
            }
            
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 12), count: 5), spacing: 12) {
                ForEach(Array(results.enumerated()), id: \.offset) { index, outcome in
                    GachaResultCardView(outcome: outcome, index: index)
                }
            }
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 12)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
    
    private var hasHighRarity: Bool {
        results.contains { $0.rarity == "legendary" || $0.rarity == "epic" }
    }
}

struct GachaResultCardView: View {
    let outcome: GachaOutcome
    let index: Int
    
    @State private var isRevealed = false
    @State private var isFlipped = false
    
    var body: some View {
        ZStack {
            // Back of card
            RoundedRectangle(cornerRadius: 8)
                .fill(
                    LinearGradient(
                        colors: [Folio.wisteria.opacity(0.6), Folio.river.opacity(0.4)],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )
                )
                .frame(width: 60, height: 72)
                .overlay(
                    Image(systemName: "questionmark")
                        .font(.title2)
                        .foregroundColor(.white.opacity(0.5))
                )
                .opacity(isFlipped ? 0 : 1)
                .rotation3DEffect(.degrees(isFlipped ? 180 : 0), axis: (x: 0, y: 1, z: 0))
            
            // Front of card
            VStack(spacing: 4) {
                ZStack {
                    RoundedRectangle(cornerRadius: 8)
                        .fill(rarityGradient)
                        .frame(width: 60, height: 60)
                        .shadow(color: rarityColor.opacity(0.5), radius: isHighRarity ? 8 : 4)
                    
                    Image(systemName: rarityIcon)
                        .font(.title2)
                        .foregroundColor(.white)
                }
                
                Text(rarityName)
                    .font(.system(size: 10))
                    .foregroundColor(rarityColor)
            }
            .opacity(isFlipped ? 1 : 0)
            .rotation3DEffect(.degrees(isFlipped ? 0 : -180), axis: (x: 0, y: 1, z: 0))
        }
        .scaleEffect(isHighRarity && isFlipped ? 1.1 : 1.0)
        .onAppear {
            // Staggered flip animation
            DispatchQueue.main.asyncAfter(deadline: .now() + Double(index) * 0.1) {
                withAnimation(.spring(response: 0.5, dampingFraction: 0.7)) {
                    isFlipped = true
                }
            }
        }
    }
    
    private var rarityGradient: LinearGradient {
        switch outcome.rarity {
        case "legendary":
            return LinearGradient(colors: [Folio.amber, Folio.brass, Folio.amber], startPoint: .topLeading, endPoint: .bottomTrailing)
        case "epic":
            return LinearGradient(colors: [Folio.wisteria, Folio.rosewood], startPoint: .top, endPoint: .bottom)
        case "rare":
            return LinearGradient(colors: [Folio.river, Folio.jade], startPoint: .top, endPoint: .bottom)
        default:
            return LinearGradient(colors: [.gray, .gray.opacity(0.7)], startPoint: .top, endPoint: .bottom)
        }
    }
    
    private var rarityIcon: String {
        switch outcome.rarity {
        case "legendary": return "star.fill"
        case "epic": return "diamond.fill"
        case "rare": return "seal.fill"
        default: return "circle.fill"
        }
    }
    
    private var rarityName: String {
        switch outcome.rarity {
        case "legendary": return "传说"
        case "epic": return "史诗"
        case "rare": return "稀有"
        default: return "普通"
        }
    }
    
    private var rarityColor: Color {
        switch outcome.rarity {
        case "legendary": return Folio.amber
        case "epic": return Folio.wisteria
        case "rare": return Folio.river
        default: return .gray
        }
    }
    
    private var isHighRarity: Bool {
        outcome.rarity == "legendary" || outcome.rarity == "epic"
    }
}

// MARK: - Pull Animation Overlay

struct GachaPullAnimationOverlay: View {
    let results: [GachaOutcome]
    let onComplete: () -> Void
    
    @State private var phase: AnimationPhase = .gathering
    @State private var koiScale: CGFloat = 0.5
    @State private var koiRotation: Double = 0
    @State private var glowIntensity: Double = 0
    @State private var particleCount: Int = 0
    
    enum AnimationPhase {
        case gathering, spinning, revealing
    }
    
    var body: some View {
        ZStack {
            // Dark overlay
            Color.black.opacity(0.85)
                .ignoresSafeArea()
            
            // Particles
            ForEach(0..<particleCount, id: \.self) { i in
                AnimationParticle(index: i, phase: phase)
            }
            
            // Central glow
            Circle()
                .fill(
                    RadialGradient(
                        colors: [highestRarityColor.opacity(glowIntensity), .clear],
                        center: .center,
                        startRadius: 0,
                        endRadius: 200
                    )
                )
                .frame(width: 400, height: 400)
            
            // Koi
            VStack(spacing: 20) {
                Image(systemName: "fish.fill")
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .frame(width: 120, height: 120)
                    .foregroundStyle(
                        LinearGradient(
                            colors: [Folio.amber, Folio.warning, Folio.rosewood],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        )
                    )
                    .shadow(color: highestRarityColor.opacity(0.8), radius: 30)
                    .rotationEffect(.degrees(koiRotation))
                    .scaleEffect(koiScale)
                
                Text(phaseText)
                    .font(.system(size: 18, weight: .medium, design: .serif))
                    .foregroundColor(.white)
                    .opacity(phase == .revealing ? 0 : 1)
            }
        }
        .onAppear {
            runAnimation()
        }
    }
    
    private var highestRarityColor: Color {
        if results.contains(where: { $0.rarity == "legendary" }) { return Folio.amber }
        if results.contains(where: { $0.rarity == "epic" }) { return Folio.wisteria }
        if results.contains(where: { $0.rarity == "rare" }) { return Folio.river }
        return .gray
    }
    
    private var phaseText: String {
        switch phase {
        case .gathering: return "天机运转中..."
        case .spinning: return "锦鲤跃龙门..."
        case .revealing: return ""
        }
    }
    
    private func runAnimation() {
        // Phase 1: Gathering
        withAnimation(.easeOut(duration: 0.5)) {
            koiScale = 1.0
            particleCount = 20
        }
        
        // Phase 2: Spinning
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            phase = .spinning
            withAnimation(.linear(duration: 1.5)) {
                koiRotation = 720
                glowIntensity = 0.8
            }
        }
        
        // Phase 3: Reveal
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) {
            phase = .revealing
            withAnimation(.easeOut(duration: 0.3)) {
                koiScale = 1.5
                glowIntensity = 1.0
            }
        }
        
        // Complete
        DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) {
            onComplete()
        }
    }
}

struct AnimationParticle: View {
    let index: Int
    let phase: GachaPullAnimationOverlay.AnimationPhase
    
    @State private var offset: CGSize = .zero
    @State private var opacity: Double = 0
    
    var body: some View {
        Circle()
            .fill(particleColor)
            .frame(width: CGFloat(4 + index % 4), height: CGFloat(4 + index % 4))
            .offset(offset)
            .opacity(opacity)
            .onAppear {
                let angle = Double(index) * (.pi * 2 / 20)
                let radius: CGFloat = phase == .spinning ? 50 : 150
                
                withAnimation(.easeInOut(duration: 1.5).repeatForever(autoreverses: true)) {
                    offset = CGSize(
                        width: cos(angle) * radius,
                        height: sin(angle) * radius
                    )
                    opacity = 0.8
                }
            }
    }
    
    private var particleColor: Color {
        [Folio.jade, Folio.brass, Folio.amber, .white][index % 4]
    }
}

