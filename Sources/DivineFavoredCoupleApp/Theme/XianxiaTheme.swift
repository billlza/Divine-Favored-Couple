// XianxiaTheme.swift
// DivineFavoredCoupleApp
//
// Unified xianxia theme with color palette, fonts, and button styles

import SwiftUI

// MARK: - Color Palette

public struct XianxiaColors {
    // Primary colors
    public static let gold = Folio.brass
    public static let jade = Folio.jade
    public static let crimson = Folio.seal
    public static let purple = Folio.wisteria
    public static let cyan = Folio.river
    
    // Background colors
    public static let darkBackground = Folio.deep
    public static let cardBackground = Folio.paper.opacity(0.05)
    public static let glassBackground = Folio.paper.opacity(0.1)
    
    // Text colors
    public static let primaryText = Folio.paper
    public static let secondaryText = Folio.mist
    public static let tertiaryText = Folio.mist.opacity(0.78)
    
    // Severity colors
    public static let positive = Folio.jade
    public static let neutral = Folio.brass
    public static let warning = Folio.amber
    public static let critical = Folio.warning
    
    // Resource colors
    public static let merit = Folio.brass
    public static let luck = Folio.jade
    public static let reserve = Folio.river
    public static let coupon = Folio.wisteria
}

// MARK: - Gradients

public struct XianxiaGradients {
    public static let goldShimmer = LinearGradient(
        colors: [Folio.brass, Folio.amber, Folio.brass],
        startPoint: .leading,
        endPoint: .trailing
    )
    
    public static let purpleMystic = LinearGradient(
        colors: [Folio.wisteria, Folio.river, Folio.wisteria],
        startPoint: .topLeading,
        endPoint: .bottomTrailing
    )
    
    public static let cyanGlow = LinearGradient(
        colors: [Folio.jade, Folio.river, Folio.jade],
        startPoint: .leading,
        endPoint: .trailing
    )
    
    public static let fireGradient = LinearGradient(
        colors: [Folio.amber, Folio.seal, Folio.rosewood],
        startPoint: .topLeading,
        endPoint: .bottomTrailing
    )
    
    public static let darkBackground = LinearGradient(
        colors: [Folio.ink, Folio.deep],
        startPoint: .top,
        endPoint: .bottom
    )
}

// MARK: - Font Styles

public struct XianxiaFonts {
    public static func title(_ size: CGFloat = 28) -> Font {
        Folio.title(size)
    }
    
    public static func headline(_ size: CGFloat = 18) -> Font {
        .system(size: size, weight: .semibold)
    }
    
    public static func body(_ size: CGFloat = 15) -> Font {
        .system(size: size)
    }
    
    public static func caption(_ size: CGFloat = 12) -> Font {
        .system(size: size)
    }
    
    public static func number(_ size: CGFloat = 16) -> Font {
        .system(size: size, weight: .bold, design: .rounded)
    }
    
    public static func shortcut(_ size: CGFloat = 10) -> Font {
        .system(size: size, design: .monospaced)
    }
}

// MARK: - Button Styles

public struct XianxiaButtonStyle: ButtonStyle {
    let color: Color
    let isEnabled: Bool
    
    public init(color: Color = XianxiaColors.gold, isEnabled: Bool = true) {
        self.color = color
        self.isEnabled = isEnabled
    }
    
    public func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .padding(.horizontal, 24)
            .padding(.vertical, 12)
            .background(
                RoundedRectangle(cornerRadius: 12)
                    .fill(
                        isEnabled
                            ? LinearGradient(colors: [color, color.opacity(0.8)], startPoint: .top, endPoint: .bottom)
                            : LinearGradient(colors: [.gray.opacity(0.3), .gray.opacity(0.2)], startPoint: .top, endPoint: .bottom)
                    )
                    .overlay(
                        RoundedRectangle(cornerRadius: 12)
                            .stroke(color.opacity(isEnabled ? 0.5 : 0.2), lineWidth: 1)
                    )
            )
            .foregroundColor(isEnabled ? .white : .gray)
            .scaleEffect(configuration.isPressed ? 0.96 : 1.0)
            .shadow(color: isEnabled ? color.opacity(0.4) : .clear, radius: configuration.isPressed ? 5 : 10)
            .animation(.easeInOut(duration: 0.1), value: configuration.isPressed)
    }
}

public struct XianxiaSecondaryButtonStyle: ButtonStyle {
    let color: Color
    
    public init(color: Color = .white) {
        self.color = color
    }
    
    public func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
            .background(
                RoundedRectangle(cornerRadius: 10)
                    .fill(color.opacity(0.1))
                    .overlay(
                        RoundedRectangle(cornerRadius: 10)
                            .stroke(color.opacity(0.3), lineWidth: 1)
                    )
            )
            .foregroundColor(color)
            .scaleEffect(configuration.isPressed ? 0.97 : 1.0)
            .animation(.easeInOut(duration: 0.1), value: configuration.isPressed)
    }
}

public struct XianxiaIconButtonStyle: ButtonStyle {
    let color: Color
    let size: CGFloat
    
    public init(color: Color = .white, size: CGFloat = 44) {
        self.color = color
        self.size = size
    }
    
    public func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .frame(width: size, height: size)
            .background(
                Circle()
                    .fill(color.opacity(configuration.isPressed ? 0.2 : 0.1))
            )
            .foregroundColor(color)
            .scaleEffect(configuration.isPressed ? 0.9 : 1.0)
            .animation(.easeInOut(duration: 0.1), value: configuration.isPressed)
    }
}

// MARK: - View Modifiers

public struct XianxiaCardModifier: ViewModifier {
    let cornerRadius: CGFloat
    let borderColor: Color
    
    public init(cornerRadius: CGFloat = 16, borderColor: Color = .white.opacity(0.1)) {
        self.cornerRadius = cornerRadius
        self.borderColor = borderColor
    }
    
    public func body(content: Content) -> some View {
        content
            .background(
                RoundedRectangle(cornerRadius: cornerRadius)
                    .fill(.ultraThinMaterial)
                    .overlay(
                        RoundedRectangle(cornerRadius: cornerRadius)
                            .stroke(borderColor, lineWidth: 1)
                    )
            )
    }
}

public struct XianxiaAppearAnimation: ViewModifier {
    @State private var isVisible = false
    let delay: Double
    
    public init(delay: Double = 0) {
        self.delay = delay
    }
    
    public func body(content: Content) -> some View {
        content
            .opacity(isVisible ? 1 : 0)
            .scaleEffect(isVisible ? 1 : 0.95)
            .onAppear {
                withAnimation(.spring(response: 0.4, dampingFraction: 0.8).delay(delay)) {
                    isVisible = true
                }
            }
    }
}

public struct XianxiaValueTransition: ViewModifier {
    let value: Int64
    @State private var displayValue: Int64 = 0
    
    public init(value: Int64) {
        self.value = value
    }
    
    public func body(content: Content) -> some View {
        content
            .onChange(of: value) { _, newValue in
                withAnimation(.spring(response: 0.3, dampingFraction: 0.7)) {
                    displayValue = newValue
                }
            }
            .onAppear {
                displayValue = value
            }
    }
}

public struct XianxiaButtonFeedback: ViewModifier {
    @State private var isPressed = false
    
    public func body(content: Content) -> some View {
        content
            .scaleEffect(isPressed ? 0.96 : 1.0)
            .animation(.easeInOut(duration: 0.1), value: isPressed)
            .simultaneousGesture(
                DragGesture(minimumDistance: 0)
                    .onChanged { _ in isPressed = true }
                    .onEnded { _ in isPressed = false }
            )
    }
}

// MARK: - View Extensions

public extension View {
    func xianxiaCard(cornerRadius: CGFloat = 16, borderColor: Color = .white.opacity(0.1)) -> some View {
        modifier(XianxiaCardModifier(cornerRadius: cornerRadius, borderColor: borderColor))
    }
    
    func xianxiaAppear(delay: Double = 0) -> some View {
        modifier(XianxiaAppearAnimation(delay: delay))
    }
    
    func xianxiaButtonFeedback() -> some View {
        modifier(XianxiaButtonFeedback())
    }
}

// MARK: - Background Gradient View

public struct XianxiaBackgroundGradient: View {
    public init() {}
    
    public var body: some View {
        ZStack {
            XianxiaGradients.darkBackground
                .ignoresSafeArea()
            
            // Subtle overlay pattern
            GeometryReader { geometry in
                Canvas { context, size in
                    // Draw subtle cloud pattern
                    for i in 0..<5 {
                        let x = CGFloat(i) * size.width / 4
                        let y = size.height * 0.3 + CGFloat(i % 2) * 50
                        
                        context.opacity = 0.03
                        context.fill(
                            Ellipse().path(in: CGRect(x: x - 100, y: y - 30, width: 200, height: 60)),
                            with: .color(.white)
                        )
                    }
                }
            }
        }
    }
}

// MARK: - Smooth Scroll Modifier

public struct SmoothScrollModifier: ViewModifier {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    
    public func body(content: Content) -> some View {
        if reduceMotion {
            content
        } else {
            content
                .scrollIndicators(.hidden)
        }
    }
}

public extension ScrollView {
    func smoothScroll() -> some View {
        modifier(SmoothScrollModifier())
    }
}
