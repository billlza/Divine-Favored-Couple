// NotificationManager.swift
// DivineFavoredCoupleApp
//
// Notification queue manager for event notifications

import SwiftUI
import Combine
import GameKernel

/// Event notification model
public struct EventNotification: Identifiable, Sendable {
    public let id: UUID
    public let message: String
    public let severity: EventSeverity
    public let timestamp: Date
    public let icon: String?
    
    public init(
        id: UUID = UUID(),
        message: String,
        severity: EventSeverity,
        timestamp: Date = Date(),
        icon: String? = nil
    ) {
        self.id = id
        self.message = message
        self.severity = severity
        self.timestamp = timestamp
        self.icon = icon
    }
}

/// Notification queue manager
/// Manages FIFO queue of notifications with auto-dismiss
@MainActor
public final class NotificationManager: ObservableObject {
    @Published public private(set) var currentNotification: EventNotification?
    @Published public private(set) var queue: [EventNotification] = []
    
    /// Duration to display each notification (seconds)
    public var displayDuration: TimeInterval = 3.0
    
    /// Maximum queue size
    public var maxQueueSize: Int = 10
    
    private var dismissTask: Task<Void, Never>?
    
    public init() {}
    
    /// Show a notification (adds to queue)
    public func show(_ notification: EventNotification) {
        // Limit queue size
        if queue.count >= maxQueueSize {
            queue.removeFirst()
        }
        
        queue.append(notification)
        processQueue()
    }
    
    /// Show a notification with convenience parameters
    public func show(
        message: String,
        severity: EventSeverity = .s0,
        icon: String? = nil
    ) {
        show(EventNotification(
            message: message,
            severity: severity,
            icon: icon
        ))
    }
    
    /// Dismiss current notification immediately
    public func dismissCurrent() {
        dismissTask?.cancel()
        currentNotification = nil
        processQueue()
    }
    
    /// Clear all notifications
    public func clearAll() {
        dismissTask?.cancel()
        currentNotification = nil
        queue.removeAll()
    }
    
    private func processQueue() {
        // Don't process if already showing
        guard currentNotification == nil else { return }
        
        // Get next notification
        guard !queue.isEmpty else { return }
        let next = queue.removeFirst()
        
        withAnimation(.spring(response: 0.3, dampingFraction: 0.7)) {
            currentNotification = next
        }
        
        // Schedule auto-dismiss
        dismissTask?.cancel()
        dismissTask = Task { [weak self] in
            try? await Task.sleep(for: .seconds(self?.displayDuration ?? 3.0))
            
            guard !Task.isCancelled else { return }
            
            await MainActor.run { [weak self] in
                withAnimation(.easeOut(duration: 0.25)) {
                    self?.currentNotification = nil
                }
                self?.processQueue()
            }
        }
    }
}

// MARK: - Convenience Extensions

public extension NotificationManager {
    /// Show positive notification (green)
    func showPositive(_ message: String, icon: String? = "checkmark.circle.fill") {
        show(message: message, severity: .s0, icon: icon)
    }
    
    /// Show neutral notification (yellow)
    func showNeutral(_ message: String, icon: String? = "info.circle.fill") {
        show(message: message, severity: .s1, icon: icon)
    }
    
    /// Show warning notification (orange)
    func showWarning(_ message: String, icon: String? = "exclamationmark.triangle.fill") {
        show(message: message, severity: .s2, icon: icon)
    }
    
    /// Show critical notification (red)
    func showCritical(_ message: String, icon: String? = "xmark.octagon.fill") {
        show(message: message, severity: .s3, icon: icon)
    }
}
