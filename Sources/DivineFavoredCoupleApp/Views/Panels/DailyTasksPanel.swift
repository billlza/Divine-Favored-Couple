// DailyTasksPanel.swift
// 今日事务面板 - 显示今日事件/战报
// Requirements: 11.x - 热点右键菜单的"今日事务"功能

import SwiftUI
import GameKernel

/// 今日事务面板
public struct DailyTasksPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    let onClose: () -> Void
    
    public init(onClose: @escaping () -> Void) {
        self.onClose = onClose
    }
    
    public var body: some View {
        VStack(spacing: 0) {
            // 标题栏
            HStack {
                Image(systemName: "calendar.badge.clock")
                    .foregroundColor(.cyan)
                
                Text("今日事务")
                    .font(.headline)
                    .foregroundColor(.white)
                
                Spacer()
                
                // 日期显示
                Text(todayDateString)
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.6))
                
                Spacer()
                
                // 关闭按钮
                Button(action: onClose) {
                    Image(systemName: "xmark.circle.fill")
                        .font(.system(size: 20))
                        .foregroundColor(.white.opacity(0.6))
                }
                .buttonStyle(.plain)
            }
            .padding()
            .background(Color.black.opacity(0.3))
            
            // 内容区域
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    // 日功德领取状态
                    DailyRewardSection()
                    
                    Divider()
                        .background(Color.white.opacity(0.2))
                    
                    // 今日战报
                    TodayBattleReportsSection(reports: todayReports)
                    
                    Divider()
                        .background(Color.white.opacity(0.2))
                    
                    // 今日统计
                    TodayStatsSection(reports: todayReports)
                }
                .padding()
            }
        }
        .background(
            RoundedRectangle(cornerRadius: 16)
                .fill(.ultraThinMaterial)
                .overlay(
                    RoundedRectangle(cornerRadius: 16)
                        .stroke(Color.white.opacity(0.1), lineWidth: 1)
                )
        )
        .frame(width: 550, height: 480)
    }
    
    private var todayDateString: String {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "zh_CN")
        formatter.dateFormat = "yyyy年MM月dd日 EEEE"
        return formatter.string(from: Date())
    }
    
    private var todayReports: [BattleReport] {
        let calendar = Calendar.current
        let startOfDay = calendar.startOfDay(for: Date())
        let startTimestamp = Int64(startOfDay.timeIntervalSince1970)
        
        return gameState.battleReports.filter { $0.timestamp >= startTimestamp }
    }
}

// MARK: - Daily Reward Section

struct DailyRewardSection: View {
    @EnvironmentObject var gameState: GameStateManager
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "gift.fill")
                    .foregroundColor(.yellow)
                Text("日功德")
                    .font(.subheadline.bold())
                    .foregroundColor(.white)
            }
            
            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text(canClaimDaily ? "可领取" : "已领取")
                        .font(.caption)
                        .foregroundColor(canClaimDaily ? .green : .gray)
                    
                    Text("每日功德 +\(gameState.merit.daily)")
                        .font(.caption2)
                        .foregroundColor(.white.opacity(0.7))
                }
                
                Spacer()
                
                Button(action: {
                    Task { await gameState.claimDaily() }
                }) {
                    Text(canClaimDaily ? "领取" : "已领取")
                        .font(.caption.bold())
                        .foregroundColor(canClaimDaily ? .black : .gray)
                        .padding(.horizontal, 16)
                        .padding(.vertical, 8)
                        .background(canClaimDaily ? Color.yellow : Color.gray.opacity(0.3))
                        .cornerRadius(8)
                }
                .buttonStyle(.plain)
                .disabled(!canClaimDaily)
            }
            .padding()
            .background(Color.white.opacity(0.05))
            .cornerRadius(8)
        }
    }
    
    private var canClaimDaily: Bool {
        guard let lastClaim = gameState.saveState.player.lastDailyClaimDate else {
            return true
        }
        let calendar = Calendar.current
        let lastClaimDate = Date(timeIntervalSince1970: TimeInterval(lastClaim))
        return !calendar.isDateInToday(lastClaimDate)
    }
}

// MARK: - Today Battle Reports Section

struct TodayBattleReportsSection: View {
    let reports: [BattleReport]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "doc.text.fill")
                    .foregroundColor(.orange)
                Text("今日事件 (\(reports.count))")
                    .font(.subheadline.bold())
                    .foregroundColor(.white)
            }
            
            if reports.isEmpty {
                Text("今日尚无事件发生")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.5))
                    .padding()
                    .frame(maxWidth: .infinity)
                    .background(Color.white.opacity(0.05))
                    .cornerRadius(8)
            } else {
                VStack(spacing: 6) {
                    ForEach(reports.suffix(10), id: \.id) { report in
                        DailyBattleReportRow(report: report)
                    }
                    
                    if reports.count > 10 {
                        Text("...还有 \(reports.count - 10) 条记录")
                            .font(.caption2)
                            .foregroundColor(.white.opacity(0.5))
                    }
                }
            }
        }
    }
}

/// 每日战报单行（避免与 BattleReportView 中的 BattleReportRow 冲突）
struct DailyBattleReportRow: View {
    let report: BattleReport
    
    var body: some View {
        HStack(spacing: 8) {
            // 严重等级图标
            severityIcon
            
            VStack(alignment: .leading, spacing: 2) {
                Text(report.eventName)
                    .font(.caption.bold())
                    .foregroundColor(.white)
                    .lineLimit(1)
                
                Text(timeString)
                    .font(.caption2)
                    .foregroundColor(.white.opacity(0.5))
            }
            
            Spacer()
            
            // 数值变化
            deltaView
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color.white.opacity(0.05))
        .cornerRadius(6)
    }
    
    private var severityIcon: some View {
        let (icon, color): (String, Color) = {
            switch report.finalSeverity {
            case .s0: return ("leaf", .green)
            case .s1: return ("exclamationmark.triangle", .yellow)
            case .s2: return ("exclamationmark.2", .orange)
            case .s3: return ("bolt.fill", .red)
            }
        }()
        
        return Image(systemName: icon)
            .font(.system(size: 14))
            .foregroundColor(color)
            .frame(width: 20)
    }
    
    private var timeString: String {
        let date = Date(timeIntervalSince1970: TimeInterval(report.timestamp))
        let formatter = DateFormatter()
        formatter.dateFormat = "HH:mm"
        return formatter.string(from: date)
    }
    
    @ViewBuilder
    private var deltaView: some View {
        HStack(spacing: 4) {
            if report.deltas.g != 0 {
                DailyDeltaLabel(value: report.deltas.g, label: "G")
            }
            if report.deltas.y != 0 {
                DailyDeltaLabel(value: report.deltas.y, label: "Y")
            }
            if report.deltas.reserve != 0 {
                DailyDeltaLabel(value: report.deltas.reserve, label: "R")
            }
        }
    }
}

struct DailyDeltaLabel: View {
    let value: Int64
    let label: String
    
    var body: some View {
        Text("\(value > 0 ? "+" : "")\(value)\(label)")
            .font(.system(size: 10, design: .monospaced))
            .foregroundColor(value > 0 ? .green : .red)
    }
}

// MARK: - Today Stats Section

struct TodayStatsSection: View {
    let reports: [BattleReport]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Image(systemName: "chart.bar.fill")
                    .foregroundColor(.cyan)
                Text("今日统计")
                    .font(.subheadline.bold())
                    .foregroundColor(.white)
            }
            
            HStack(spacing: 16) {
                StatItem(
                    icon: "sparkles",
                    label: "功德变化",
                    value: totalDeltaG,
                    color: totalDeltaG >= 0 ? .green : .red
                )
                
                StatItem(
                    icon: "exclamationmark.triangle",
                    label: "事件数",
                    value: Int64(reports.count),
                    color: .yellow
                )
                
                StatItem(
                    icon: "bolt",
                    label: "高危事件",
                    value: Int64(highSeverityCount),
                    color: .orange
                )
            }
            .padding()
            .background(Color.white.opacity(0.05))
            .cornerRadius(8)
        }
    }
    
    private var totalDeltaG: Int64 {
        reports.reduce(Int64(0)) { $0 + $1.deltas.g }
    }
    
    private var highSeverityCount: Int {
        reports.filter { $0.finalSeverity == .s2 || $0.finalSeverity == .s3 }.count
    }
}

struct StatItem: View {
    let icon: String
    let label: String
    let value: Int64
    let color: Color
    
    var body: some View {
        VStack(spacing: 4) {
            Image(systemName: icon)
                .foregroundColor(color)
            
            Text(value >= 0 && label == "功德变化" ? "+\(value)" : "\(value)")
                .font(.system(size: 16, weight: .bold, design: .monospaced))
                .foregroundColor(color)
            
            Text(label)
                .font(.caption2)
                .foregroundColor(.white.opacity(0.6))
        }
        .frame(maxWidth: .infinity)
    }
}

// MARK: - Preview

#Preview("Daily Tasks Panel") {
    ZStack {
        Color.black.ignoresSafeArea()
        
        DailyTasksPanel(onClose: {})
            .environmentObject(GameStateManager())
    }
}

