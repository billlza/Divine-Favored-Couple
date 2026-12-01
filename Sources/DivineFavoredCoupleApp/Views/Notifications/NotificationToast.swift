// NotificationToast.swift
// DivineFavoredCoupleApp
//
// Toast notification view with severity-based styling and animations

import SwiftUI
import GameKernel

/// Toast notification view
/// Positive events: gold/green + slide up
/// Negative events: red/orange + shake
public struct NotificationToast: View {
    let notification: EventNotification
    var onDismiss: (() -> Void)?
    
    @State private var isShaking = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    
    public init(notification: EventNotification, onDismiss: (() -> Void)? = nil) {
        self.notification = notification
        self.onDismiss = onDismiss
    }
    
    public var body: some View {
        HStack(spacing: 12) {
            // Severity indicator
            if let icon = notification.icon {
                Image(systemName: icon)
                    .font(.system(size: 16))
                    .foregroundColor(severityColor)
            } else {
                Circle()
                    .fill(severityColor)
                    .frame(width: 8, height: 8)
            }
            
            Text(notification.message)
                .font(.subheadline)
                .foregroundColor(.white)
                .lineLimit(2)
            
            Spacer(minLength: 0)
            
            // Dismiss button
            if onDismiss != nil {
                Button(action: { onDismiss?() }) {
                    Image(systemName: "xmark")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundColor(.white.opacity(0.6))
                }
                .buttonStyle(.plain)
            }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, 12)
        .background(
            RoundedRectangle(cornerRadius: 12)
                .fill(severityColor.opacity(0.2))
                .overlay(
                    RoundedRectangle(cornerRadius: 12)
                        .stroke(severityColor.opacity(0.5), lineWidth: 1)
                )
                .background(
                    RoundedRectangle(cornerRadius: 12)
                        .fill(.ultraThinMaterial)
                )
        )
        .shadow(color: severityColor.opacity(0.3), radius: 10, y: 5)
        .offset(x: shakeOffset)
        .onAppear {
            if isHighSeverity && !reduceMotion {
                triggerShake()
            }
        }
        .accessibilityElement(children: .combine)
        .accessibilityLabel(notification.message)
        .accessibilityHint(severityAccessibilityHint)
    }
    
    private var severityColor: Color {
        switch notification.severity {
        case .s0: return .green
        case .s1: return .yellow
        case .s2: return .orange
        case .s3: return .red
        }
    }
    
    private var severityAccessibilityHint: String {
        switch notification.severity {
        case .s0: return "正面事件"
        case .s1: return "中性事件"
        case .s2: return "警告事件"
        case .s3: return "严重事件"
        }
    }
    
    private var isHighSeverity: Bool {
        notification.severity == .s2 || notification.severity == .s3
    }
    
    private var shakeOffset: CGFloat {
        isShaking ? 5 : 0
    }
    
    private func triggerShake() {
        Task {
            for _ in 0..<3 {
                withAnimation(.linear(duration: 0.05)) {
                    isShaking = true
                }
                try? await Task.sleep(for: .milliseconds(50))
                withAnimation(.linear(duration: 0.05)) {
                    isShaking = false
                }
                try? await Task.sleep(for: .milliseconds(50))
            }
        }
    }
}

/// Notification toast container overlay
public struct NotificationOverlay: View {
    @ObservedObject var manager: NotificationManager
    
    public init(manager: NotificationManager) {
        self.manager = manager
    }
    
    public var body: some View {
        VStack {
            if let notification = manager.currentNotification {
                NotificationToast(
                    notification: notification,
                    onDismiss: { manager.dismissCurrent() }
                )
                .transition(toastTransition(for: notification.severity))
                .padding(.horizontal, 20)
                .padding(.top, 60)
            }
            
            Spacer()
        }
        .animation(.spring(response: 0.3, dampingFraction: 0.7), value: manager.currentNotification?.id)
    }
    
    private func toastTransition(for severity: EventSeverity) -> AnyTransition {
        switch severity {
        case .s0, .s1:
            // Positive/neutral: slide from top
            return .asymmetric(
                insertion: .move(edge: .top).combined(with: .opacity),
                removal: .opacity
            )
        case .s2, .s3:
            // Warning/critical: scale + opacity
            return .asymmetric(
                insertion: .scale(scale: 0.9).combined(with: .opacity),
                removal: .opacity
            )
        }
    }
}

// MARK: - View Extension

public extension View {
    /// Add notification overlay to view
    func notificationOverlay(manager: NotificationManager) -> some View {
        overlay(alignment: .top) {
            NotificationOverlay(manager: manager)
        }
    }
}

#if DEBUG
struct NotificationToast_Previews: PreviewProvider {
    static var previews: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            
            VStack(spacing: 20) {
                NotificationToast(
                    notification: EventNotification(
                        message: "获得功德 +100",
                        severity: .s0,
                        icon: "sparkles"
                    )
                )
                
                NotificationToast(
                    notification: EventNotification(
                        message: "运势略有波动",
                        severity: .s1,
                        icon: "moon.stars"
                    )
                )
                
                NotificationToast(
                    notification: EventNotification(
                        message: "遭遇小劫，损失功德 50",
                        severity: .s2,
                        icon: "exclamationmark.triangle.fill"
                    )
                )
                
                NotificationToast(
                    notification: EventNotification(
                        message: "天劫降临！请立即处理",
                        severity: .s3,
                        icon: "bolt.fill"
                    )
                )
            }
            .padding()
        }
    }
}
#endif
