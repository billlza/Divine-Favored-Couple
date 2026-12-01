// AuguryTabView.swift
// DivineFavoredCoupleApp
//
// Redesigned augury interface with mystical animations and hexagram symbols

import SwiftUI
import GameKernel

struct AuguryTabView: View {
    @EnvironmentObject var gameState: GameStateManager
    @State private var lastAuguryResult: String = ""
    @State private var isPerforming = false
    @State private var showResult = false
    @State private var resultText: String = ""
    
    var body: some View {
        ZStack {
            XianxiaGradients.darkBackground.ignoresSafeArea()
            
            ScrollView {
                VStack(spacing: 28) {
                    // Title
                    AuguryTitleView()
                        .padding(.top, 20)
                    
                    // Hexagram Display
                    AnimatedHexagramDisplay(isAnimating: isPerforming)
                        .frame(height: 240)
                    
                    // Backlash Warning
                    BacklashWarningPanel(
                        backlashMilli: gameState.backlashMilli,
                        luck: gameState.luck.displayValue
                    )
                    
                    // Augury Button
                    AuguryActionButton(
                        coupons: gameState.coupons,
                        isPerforming: isPerforming,
                        onPerform: performAugury
                    )
                    
                    // Result
                    if showResult && !resultText.isEmpty {
                        AuguryResultView(result: resultText)
                            .transition(.asymmetric(
                                insertion: .scale(scale: 0.9).combined(with: .opacity),
                                removal: .opacity
                            ))
                    }
                    
                    // Concealment Panel
                    ConcealmentControlPanel(
                        isActive: gameState.concealmentActive,
                        onActivate: {
                            Task { await gameState.activateConcealment() }
                        }
                    )
                }
                .padding()
            }
            
            // Performing Animation Overlay
            if isPerforming {
                AuguryAnimationOverlay()
                    .transition(.opacity)
            }
        }
        .animation(.spring(response: 0.4, dampingFraction: 0.8), value: showResult)
        .animation(.easeInOut(duration: 0.3), value: isPerforming)
    }
    
    private func performAugury() {
        Task {
            isPerforming = true
            showResult = false
            
            // Animation duration
            try? await Task.sleep(for: .seconds(2))
            
            await gameState.useAugury()
            resultText = gameState.lastPurchaseResult
            
            isPerforming = false
            
            withAnimation(.spring(response: 0.5, dampingFraction: 0.7)) {
                showResult = true
            }
        }
    }
}

// MARK: - Title View

struct AuguryTitleView: View {
    @State private var glowOpacity: Double = 0.4
    
    var body: some View {
        VStack(spacing: 8) {
            Text("天机推演")
                .font(.system(size: 36, weight: .bold, design: .serif))
                .foregroundStyle(
                    LinearGradient(
                        colors: [Folio.wisteria, Folio.jade, Folio.wisteria],
                        startPoint: .leading,
                        endPoint: .trailing
                    )
                )
                .shadow(color: Folio.wisteria.opacity(glowOpacity), radius: 15)
            
            Text("「窥探天机，必有代价」")
                .font(.system(size: 14, design: .serif))
                .foregroundColor(.gray)
                .italic()
        }
        .onAppear {
            withAnimation(.easeInOut(duration: 2.5).repeatForever(autoreverses: true)) {
                glowOpacity = 0.8
            }
        }
    }
}

// MARK: - Animated Hexagram Display

struct AnimatedHexagramDisplay: View {
    let isAnimating: Bool
    
    @State private var rotation: Double = 0
    @State private var innerRotation: Double = 0
    @State private var pulseScale: CGFloat = 1.0
    @State private var particlePhase: Double = 0
    
    var body: some View {
        ZStack {
            // Outer rotating ring
            Circle()
                .stroke(
                    AngularGradient(
                        colors: [Folio.wisteria.opacity(0.6), Folio.jade.opacity(0.4), Folio.river.opacity(0.5), Folio.wisteria.opacity(0.6)],
                        center: .center
                    ),
                    lineWidth: 3
                )
                .frame(width: 220, height: 220)
                .rotationEffect(.degrees(rotation))
            
            // Inner rotating ring
            Circle()
                .stroke(
                    AngularGradient(
                        colors: [Folio.jade.opacity(0.4), Folio.wisteria.opacity(0.3), Folio.jade.opacity(0.4)],
                        center: .center
                    ),
                    lineWidth: 2
                )
                .frame(width: 180, height: 180)
                .rotationEffect(.degrees(-innerRotation))
            
            // Glow background
            Circle()
                .fill(
                    RadialGradient(
                        colors: [
                            Folio.wisteria.opacity(isAnimating ? 0.4 : 0.2),
                            Folio.jade.opacity(0.1),
                            Color.clear
                        ],
                        center: .center,
                        startRadius: 0,
                        endRadius: 100
                    )
                )
                .frame(width: 200, height: 200)
                .scaleEffect(pulseScale)
            
            // Mystical particles
            ForEach(0..<8, id: \.self) { i in
                HexagramParticle(index: i, phase: particlePhase, isAnimating: isAnimating)
            }
            
            // Hexagram lines
            VStack(spacing: 10) {
                ForEach(0..<6, id: \.self) { index in
                    AnimatedHexagramLine(
                        index: index,
                        isAnimating: isAnimating
                    )
                }
            }
        }
        .onAppear {
            // Continuous rotation
            withAnimation(.linear(duration: 20).repeatForever(autoreverses: false)) {
                rotation = 360
            }
            withAnimation(.linear(duration: 15).repeatForever(autoreverses: false)) {
                innerRotation = 360
            }
            // Pulse
            withAnimation(.easeInOut(duration: 2).repeatForever(autoreverses: true)) {
                pulseScale = 1.1
            }
            // Particles
            withAnimation(.linear(duration: 6).repeatForever(autoreverses: false)) {
                particlePhase = .pi * 2
            }
        }
    }
}

struct AnimatedHexagramLine: View {
    let index: Int
    let isAnimating: Bool
    
    @State private var isBroken: Bool = false
    @State private var opacity: Double = 0.6
    
    var body: some View {
        HStack(spacing: isBroken ? 12 : 0) {
            if isBroken {
                Rectangle()
                    .fill(lineGradient)
                    .frame(width: 38, height: 8)
                    .cornerRadius(2)
                Rectangle()
                    .fill(lineGradient)
                    .frame(width: 38, height: 8)
                    .cornerRadius(2)
            } else {
                Rectangle()
                    .fill(lineGradient)
                    .frame(width: 88, height: 8)
                    .cornerRadius(2)
            }
        }
        .opacity(opacity)
        .shadow(color: lineColor.opacity(0.5), radius: isAnimating ? 8 : 4)
        .onAppear {
            isBroken = index % 2 == 0
            
            // Animate opacity when performing
            if isAnimating {
                withAnimation(.easeInOut(duration: 0.3).delay(Double(index) * 0.1).repeatForever(autoreverses: true)) {
                    opacity = 1.0
                }
            }
        }
        .onChange(of: isAnimating) { _, newValue in
            if newValue {
                // Randomize lines during animation
                withAnimation(.easeInOut(duration: 0.2).repeatForever(autoreverses: true)) {
                    isBroken = Bool.random()
                    opacity = 1.0
                }
            } else {
                withAnimation(.easeOut(duration: 0.3)) {
                    opacity = 0.6
                }
            }
        }
    }
    
    private var lineColor: Color {
        index % 2 == 0 ? Folio.wisteria : Folio.jade
    }
    
    private var lineGradient: LinearGradient {
        LinearGradient(
            colors: [lineColor, lineColor.opacity(0.7)],
            startPoint: .leading,
            endPoint: .trailing
        )
    }
}

struct HexagramParticle: View {
    let index: Int
    let phase: Double
    let isAnimating: Bool
    
    var body: some View {
        Circle()
            .fill(particleColor)
            .frame(width: particleSize, height: particleSize)
            .offset(x: xOffset, y: yOffset)
            .opacity(isAnimating ? 0.8 : 0.4)
    }
    
    private var particleColor: Color {
        [Folio.wisteria, Folio.jade, .white, Folio.river][index % 4].opacity(0.8)
    }
    
    private var particleSize: CGFloat {
        CGFloat(3 + (index % 3))
    }
    
    private var baseAngle: Double {
        Double(index) * (.pi * 2 / 8)
    }
    
    private var radius: CGFloat {
        CGFloat(90 + (index % 2) * 20)
    }
    
    private var xOffset: CGFloat {
        cos(baseAngle + phase) * radius
    }
    
    private var yOffset: CGFloat {
        sin(baseAngle + phase) * radius
    }
}

// MARK: - Backlash Warning Panel

struct BacklashWarningPanel: View {
    let backlashMilli: Int64
    let luck: Double
    
    private var backlashPoints: Double {
        Double(backlashMilli) / 1000.0
    }
    
    private var backlashPenalty: Double {
        min(30.0, backlashPoints * 5.0)
    }
    
    var body: some View {
        VStack(spacing: 14) {
            HStack {
                Text("反噬状态")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundColor(.white)
                
                Spacer()
                
                if backlashPoints >= 5 {
                    HStack(spacing: 4) {
                        Image(systemName: "exclamationmark.triangle.fill")
                            .foregroundColor(Folio.warning)
                        Text("危险")
                            .foregroundColor(Folio.warning)
                    }
                    .font(.system(size: 12, weight: .medium))
                    .pulsingGlow(color: Folio.warning, isActive: true)
                }
            }
            
            HStack(spacing: 24) {
                BacklashStatItem(
                    value: String(format: "%.1f", backlashPoints),
                    label: "反噬点数",
                    color: backlashColor
                )
                
                BacklashStatItem(
                    value: String(format: "-%.1f", backlashPenalty),
                    label: "运势惩罚",
                    color: Folio.warning
                )
                
                BacklashStatItem(
                    value: String(format: "%.1f", luck),
                    label: "当前运势",
                    color: luckColor
                )
            }
            
            // Progress bar
            GeometryReader { geometry in
                ZStack(alignment: .leading) {
                    RoundedRectangle(cornerRadius: 4)
                        .fill(Color.white.opacity(0.1))
                        .frame(height: 8)
                    
                    RoundedRectangle(cornerRadius: 4)
                        .fill(
                            LinearGradient(
                                colors: [Folio.brass, Folio.amber, Folio.warning],
                                startPoint: .leading,
                                endPoint: .trailing
                            )
                        )
                        .frame(width: geometry.size.width * backlashProgress, height: 8)
                }
            }
            .frame(height: 8)
            
            Text(backlashWarning)
                .font(.system(size: 12))
                .foregroundColor(backlashColor)
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 14)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 14)
                        .stroke(backlashPoints >= 5 ? Folio.warning.opacity(0.3) : Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
    
    private var backlashProgress: CGFloat {
        min(1.0, CGFloat(backlashPoints) / 6.0)
    }
    
    private var backlashColor: Color {
        if backlashPoints >= 5 { return Folio.warning }
        if backlashPoints >= 3 { return Folio.amber }
        return Folio.brass
    }
    
    private var backlashWarning: String {
        if backlashPoints >= 5 { return "⚠️ 反噬深重，速速清除" }
        if backlashPoints >= 3 { return "反噬渐深，宜早清除" }
        if backlashPoints >= 1 { return "略有反噬，尚可承受" }
        return "身心清净，无有反噬"
    }
    
    private var luckColor: Color {
        if luck > 30 { return Folio.jade }
        if luck > 0 { return Folio.brass }
        if luck > -30 { return Folio.amber }
        return Folio.warning
    }
}

struct BacklashStatItem: View {
    let value: String
    let label: String
    let color: Color
    
    var body: some View {
        VStack(spacing: 4) {
            Text(value)
                .font(.system(size: 22, weight: .bold, design: .rounded))
                .foregroundColor(color)
            Text(label)
                .font(.system(size: 11))
                .foregroundColor(.gray)
        }
        .frame(maxWidth: .infinity)
    }
}

// MARK: - Augury Action Button

struct AuguryActionButton: View {
    let coupons: Int64
    let isPerforming: Bool
    let onPerform: () -> Void
    
    @State private var isHovered = false
    @State private var isPressed = false
    
    var body: some View {
        Button(action: onPerform) {
            HStack(spacing: 10) {
                Image(systemName: "sparkle.magnifyingglass")
                    .font(.system(size: 18))
                
                Text("推演天机")
                    .font(.system(size: 17, weight: .semibold))
                
                if coupons > 0 {
                    Text("(\(coupons)券)")
                        .font(.system(size: 13))
                        .opacity(0.8)
                }
            }
            .foregroundColor(.white)
            .padding(.horizontal, 32)
            .padding(.vertical, 14)
            .background(
                RoundedRectangle(cornerRadius: 14)
                    .fill(
                        LinearGradient(
                            colors: [Folio.wisteria, Folio.river],
                            startPoint: .leading,
                            endPoint: .trailing
                        )
                    )
                    .overlay(
                        RoundedRectangle(cornerRadius: 14)
                            .stroke(
                                LinearGradient(
                                    colors: [Folio.jade.opacity(0.5), Folio.wisteria.opacity(0.3)],
                                    startPoint: .top,
                                    endPoint: .bottom
                                ),
                                lineWidth: isHovered ? 2 : 1
                            )
                    )
            )
            .scaleEffect(isPressed ? 0.96 : (isHovered ? 1.03 : 1.0))
            .shadow(color: Folio.wisteria.opacity(isHovered ? 0.5 : 0.3), radius: isHovered ? 15 : 10)
        }
        .buttonStyle(.plain)
        .disabled(isPerforming)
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

// MARK: - Augury Result View

struct AuguryResultView: View {
    let result: String
    
    @State private var revealedCharacters: Int = 0
    
    var body: some View {
        VStack(spacing: 12) {
            HStack {
                Image(systemName: "scroll.fill")
                    .foregroundColor(Folio.jade)
                Text("推演结果")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundColor(.white)
            }
            
            Text(displayedText)
                .font(.system(size: 15, design: .serif))
                .foregroundColor(Folio.jade)
                .multilineTextAlignment(.center)
                .padding(.horizontal, 8)
        }
        .padding(16)
        .frame(maxWidth: .infinity)
        .background(
            RoundedRectangle(cornerRadius: 14)
                .fill(Folio.jade.opacity(0.1))
                .overlay(
                    RoundedRectangle(cornerRadius: 14)
                        .stroke(Folio.jade.opacity(0.3), lineWidth: 1)
                )
        )
        .onAppear {
            animateText()
        }
    }
    
    private var displayedText: String {
        String(result.prefix(revealedCharacters))
    }
    
    private func animateText() {
        revealedCharacters = 0
        let totalCharacters = result.count
        
        for i in 0..<totalCharacters {
            DispatchQueue.main.asyncAfter(deadline: .now() + Double(i) * 0.03) {
                withAnimation(.easeOut(duration: 0.05)) {
                    revealedCharacters = i + 1
                }
            }
        }
    }
}

// MARK: - Concealment Control Panel

struct ConcealmentControlPanel: View {
    let isActive: Bool
    let onActivate: () -> Void
    
    @State private var isHovered = false
    
    var body: some View {
        VStack(spacing: 12) {
            HStack {
                Image(systemName: "eye.slash.fill")
                    .foregroundColor(Folio.wisteria)
                Text("遮掩天机")
                    .font(.system(size: 15, weight: .semibold))
                    .foregroundColor(.white)
                
                Spacer()
                
                if isActive {
                    HStack(spacing: 4) {
                        Circle()
                            .fill(Folio.jade)
                            .frame(width: 8, height: 8)
                        Text("已激活")
                            .font(.system(size: 12))
                            .foregroundColor(Folio.jade)
                    }
                }
            }
            
            Text("激活遮掩可降低高危事件概率 50%，持续 1 小时")
                .font(.system(size: 12))
                .foregroundColor(.gray)
                .frame(maxWidth: .infinity, alignment: .leading)
            
            Button(action: onActivate) {
                HStack(spacing: 6) {
                    Image(systemName: "eye.slash.fill")
                        .font(.system(size: 14))
                    Text("激活遮掩")
                        .font(.system(size: 14, weight: .medium))
                    
                    HStack(spacing: 2) {
                        Image(systemName: "sparkles")
                            .font(.system(size: 10))
                        Text("50")
                            .font(.system(size: 12))
                    }
                    .foregroundColor(Folio.brass)
                }
                .foregroundColor(.white)
                .padding(.horizontal, 20)
                .padding(.vertical, 10)
                .background(
                    RoundedRectangle(cornerRadius: 10)
                        .fill(isActive ? Color.gray.opacity(0.3) : Folio.wisteria.opacity(0.3))
                        .overlay(
                            RoundedRectangle(cornerRadius: 10)
                                .stroke(Folio.wisteria.opacity(isHovered ? 0.5 : 0.3), lineWidth: 1)
                        )
                )
                .scaleEffect(isHovered && !isActive ? 1.02 : 1.0)
            }
            .buttonStyle(.plain)
            .disabled(isActive)
            .onHover { hovering in
                withAnimation(.easeInOut(duration: 0.15)) {
                    isHovered = hovering
                }
            }
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 14)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 14)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
    }
}

// MARK: - Augury Animation Overlay

struct AuguryAnimationOverlay: View {
    @State private var rotation: Double = 0
    @State private var scale: CGFloat = 0.8
    @State private var glowIntensity: Double = 0.3
    
    var body: some View {
        ZStack {
            Color.black.opacity(0.7)
                .ignoresSafeArea()
            
            // Mystical particles
            ForEach(0..<20, id: \.self) { i in
                AuguryParticle(index: i)
            }
            
            // Central glow
            Circle()
                .fill(
                    RadialGradient(
                        colors: [Folio.wisteria.opacity(glowIntensity), Folio.jade.opacity(glowIntensity * 0.5), .clear],
                        center: .center,
                        startRadius: 0,
                        endRadius: 150
                    )
                )
                .frame(width: 300, height: 300)
                .scaleEffect(scale)
            
            // Rotating symbol
            Image(systemName: "sparkle.magnifyingglass")
                .font(.system(size: 60))
                .foregroundStyle(
                    LinearGradient(
                        colors: [Folio.wisteria, Folio.jade],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )
                )
                .rotationEffect(.degrees(rotation))
                .shadow(color: Folio.wisteria.opacity(0.8), radius: 20)
            
            VStack {
                Spacer()
                Text("天机运转中...")
                    .font(.system(size: 16, weight: .medium, design: .serif))
                    .foregroundColor(.white.opacity(0.8))
                    .padding(.bottom, 100)
            }
        }
        .onAppear {
            withAnimation(.linear(duration: 2).repeatForever(autoreverses: false)) {
                rotation = 360
            }
            withAnimation(.easeInOut(duration: 1).repeatForever(autoreverses: true)) {
                scale = 1.2
                glowIntensity = 0.6
            }
        }
    }
}

struct AuguryParticle: View {
    let index: Int
    
    @State private var offset: CGSize = .zero
    @State private var opacity: Double = 0
    
    var body: some View {
        Circle()
            .fill(particleColor)
            .frame(width: CGFloat(3 + index % 4), height: CGFloat(3 + index % 4))
            .offset(offset)
            .opacity(opacity)
            .onAppear {
                let angle = Double(index) * (.pi * 2 / 20)
                let radius: CGFloat = CGFloat(100 + (index % 3) * 50)
                
                withAnimation(.easeInOut(duration: Double.random(in: 1.5...2.5)).repeatForever(autoreverses: true)) {
                    offset = CGSize(
                        width: cos(angle) * radius,
                        height: sin(angle) * radius
                    )
                    opacity = Double.random(in: 0.5...0.9)
                }
            }
    }
    
    private var particleColor: Color {
        [Folio.wisteria, Folio.jade, .white, Folio.river][index % 4]
    }
}

// MARK: - Pulsing Glow Modifier

struct PulsingGlowModifier: ViewModifier {
    let color: Color
    let isActive: Bool
    
    @State private var glowOpacity: Double = 0.3
    
    func body(content: Content) -> some View {
        content
            .shadow(color: color.opacity(isActive ? glowOpacity : 0), radius: 8)
            .onAppear {
                if isActive {
                    withAnimation(.easeInOut(duration: 0.8).repeatForever(autoreverses: true)) {
                        glowOpacity = 0.8
                    }
                }
            }
    }
}

extension View {
    func pulsingGlow(color: Color, isActive: Bool) -> some View {
        modifier(PulsingGlowModifier(color: color, isActive: isActive))
    }
}
