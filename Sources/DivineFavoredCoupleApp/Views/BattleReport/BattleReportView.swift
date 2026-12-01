// BattleReportView.swift
// DivineFavoredCoupleApp
//
// Battle report view with timeline format and branch selection

import SwiftUI
import GameKernel

// MARK: - Battle Report View

public struct BattleReportView: View {
    let reports: [BattleReportItem]
    let onBranchSelect: ((String, Int) -> Void)?
    
    @State private var expandedReportId: String?
    
    public init(
        reports: [BattleReportItem],
        onBranchSelect: ((String, Int) -> Void)? = nil
    ) {
        self.reports = reports
        self.onBranchSelect = onBranchSelect
    }
    
    public var body: some View {
        ScrollView {
            VStack(spacing: 0) {
                ForEach(reports) { report in
                    BattleReportRow(
                        report: report,
                        isExpanded: expandedReportId == report.id,
                        onToggle: {
                            withAnimation(.spring(response: 0.3, dampingFraction: 0.8)) {
                                expandedReportId = expandedReportId == report.id ? nil : report.id
                            }
                        },
                        onBranchSelect: { branchIndex in
                            onBranchSelect?(report.id, branchIndex)
                        }
                    )
                    
                    if report.id != reports.last?.id {
                        TimelineConnector()
                    }
                }
            }
            .padding()
        }
    }
}

// MARK: - Battle Report Item Model

public struct BattleReportItem: Identifiable, Sendable {
    public let id: String
    public let timestamp: Date
    public let title: String
    public let description: String
    public let severity: ReportSeverity
    public let deltas: [ResourceDelta]
    public let branches: [BranchOption]?
    
    public init(
        id: String = UUID().uuidString,
        timestamp: Date,
        title: String,
        description: String,
        severity: ReportSeverity,
        deltas: [ResourceDelta] = [],
        branches: [BranchOption]? = nil
    ) {
        self.id = id
        self.timestamp = timestamp
        self.title = title
        self.description = description
        self.severity = severity
        self.deltas = deltas
        self.branches = branches
    }
}

public enum ReportSeverity: String, Sendable {
    case positive
    case neutral
    case warning
    case critical
    
    var color: Color {
        switch self {
        case .positive: return .green
        case .neutral: return .yellow
        case .warning: return .orange
        case .critical: return .red
        }
    }
    
    var icon: String {
        switch self {
        case .positive: return "checkmark.circle.fill"
        case .neutral: return "info.circle.fill"
        case .warning: return "exclamationmark.triangle.fill"
        case .critical: return "xmark.octagon.fill"
        }
    }
}

public struct ResourceDelta: Identifiable, Sendable {
    public let id = UUID()
    public let name: String
    public let value: Int64
    public let icon: String
    
    public init(name: String, value: Int64, icon: String) {
        self.name = name
        self.value = value
        self.icon = icon
    }
    
    var isPositive: Bool { value >= 0 }
    var displayValue: String {
        value >= 0 ? "+\(value)" : "\(value)"
    }
}

public struct BranchOption: Identifiable, Sendable {
    public let id = UUID()
    public let title: String
    public let description: String
    public let cost: String?
    public let risk: BranchRisk
    
    public init(title: String, description: String, cost: String? = nil, risk: BranchRisk = .low) {
        self.title = title
        self.description = description
        self.cost = cost
        self.risk = risk
    }
}

public enum BranchRisk: String, Sendable {
    case low, medium, high
    
    var color: Color {
        switch self {
        case .low: return .green
        case .medium: return .yellow
        case .high: return .red
        }
    }
}

// MARK: - Battle Report Row

struct BattleReportRow: View {
    let report: BattleReportItem
    let isExpanded: Bool
    let onToggle: () -> Void
    let onBranchSelect: (Int) -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // Header
            Button(action: onToggle) {
                HStack(spacing: 12) {
                    // Severity indicator
                    SeverityIndicator(severity: report.severity)
                    
                    // Content
                    VStack(alignment: .leading, spacing: 4) {
                        Text(report.title)
                            .font(.system(size: 15, weight: .semibold))
                            .foregroundColor(.white)
                        
                        Text(formattedTime)
                            .font(.system(size: 12))
                            .foregroundColor(.gray)
                    }
                    
                    Spacer()
                    
                    // Deltas preview
                    if !report.deltas.isEmpty && !isExpanded {
                        DeltasPreview(deltas: report.deltas)
                    }
                    
                    // Expand indicator
                    Image(systemName: "chevron.right")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundColor(.gray)
                        .rotationEffect(.degrees(isExpanded ? 90 : 0))
                }
                .padding(12)
                .background(
                    RoundedRectangle(cornerRadius: 12)
                        .fill(Color.white.opacity(isExpanded ? 0.08 : 0.04))
                        .overlay(
                            RoundedRectangle(cornerRadius: 12)
                                .stroke(report.severity.color.opacity(isExpanded ? 0.3 : 0.1), lineWidth: 1)
                        )
                )
            }
            .buttonStyle(.plain)
            
            // Expanded content
            if isExpanded {
                ExpandedContent(
                    report: report,
                    onBranchSelect: onBranchSelect
                )
                .transition(.asymmetric(
                    insertion: .opacity.combined(with: .move(edge: .top)),
                    removal: .opacity
                ))
            }
        }
    }
    
    private var formattedTime: String {
        let formatter = DateFormatter()
        formatter.dateFormat = "HH:mm"
        return formatter.string(from: report.timestamp)
    }
}

// MARK: - Severity Indicator

struct SeverityIndicator: View {
    let severity: ReportSeverity
    
    @State private var isPulsing = false
    
    var body: some View {
        ZStack {
            Circle()
                .fill(severity.color.opacity(0.2))
                .frame(width: 40, height: 40)
            
            Image(systemName: severity.icon)
                .font(.system(size: 18))
                .foregroundColor(severity.color)
        }
        .scaleEffect(isPulsing && severity == .critical ? 1.1 : 1.0)
        .onAppear {
            if severity == .critical {
                withAnimation(.easeInOut(duration: 0.8).repeatForever(autoreverses: true)) {
                    isPulsing = true
                }
            }
        }
    }
}

// MARK: - Deltas Preview

struct DeltasPreview: View {
    let deltas: [ResourceDelta]
    
    var body: some View {
        HStack(spacing: 8) {
            ForEach(deltas.prefix(2)) { delta in
                HStack(spacing: 2) {
                    Image(systemName: delta.icon)
                        .font(.system(size: 10))
                    Text(delta.displayValue)
                        .font(.system(size: 11, weight: .medium))
                }
                .foregroundColor(delta.isPositive ? .green : .red)
            }
        }
    }
}

// MARK: - Expanded Content

struct ExpandedContent: View {
    let report: BattleReportItem
    let onBranchSelect: (Int) -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            // Description
            Text(report.description)
                .font(.system(size: 13))
                .foregroundColor(.white.opacity(0.8))
                .padding(.horizontal, 12)
            
            // Resource deltas
            if !report.deltas.isEmpty {
                DeltasGrid(deltas: report.deltas)
            }
            
            // Branch options
            if let branches = report.branches, !branches.isEmpty {
                BranchOptionsView(
                    branches: branches,
                    onSelect: onBranchSelect
                )
            }
        }
        .padding(.top, 8)
        .padding(.bottom, 12)
    }
}

// MARK: - Deltas Grid

struct DeltasGrid: View {
    let deltas: [ResourceDelta]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("资源变化")
                .font(.system(size: 12, weight: .medium))
                .foregroundColor(.gray)
            
            LazyVGrid(columns: [
                GridItem(.flexible()),
                GridItem(.flexible())
            ], spacing: 8) {
                ForEach(deltas) { delta in
                    DeltaCard(delta: delta)
                }
            }
        }
        .padding(.horizontal, 12)
    }
}

struct DeltaCard: View {
    let delta: ResourceDelta
    
    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: delta.icon)
                .font(.system(size: 14))
                .foregroundColor(delta.isPositive ? .green : .red)
            
            Text(delta.name)
                .font(.system(size: 12))
                .foregroundColor(.white.opacity(0.7))
            
            Spacer()
            
            Text(delta.displayValue)
                .font(.system(size: 13, weight: .semibold, design: .rounded))
                .foregroundColor(delta.isPositive ? .green : .red)
        }
        .padding(10)
        .background(
            RoundedRectangle(cornerRadius: 8)
                .fill(Color.white.opacity(0.05))
        )
    }
}

// MARK: - Branch Options View

struct BranchOptionsView: View {
    let branches: [BranchOption]
    let onSelect: (Int) -> Void
    
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("选择分支")
                .font(.system(size: 12, weight: .medium))
                .foregroundColor(.gray)
            
            ForEach(Array(branches.enumerated()), id: \.element.id) { index, branch in
                BranchCard(
                    branch: branch,
                    onSelect: { onSelect(index) }
                )
            }
        }
        .padding(.horizontal, 12)
    }
}

struct BranchCard: View {
    let branch: BranchOption
    let onSelect: () -> Void
    
    @State private var isHovered = false
    
    var body: some View {
        Button(action: onSelect) {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 4) {
                    HStack(spacing: 6) {
                        Text(branch.title)
                            .font(.system(size: 14, weight: .medium))
                            .foregroundColor(.white)
                        
                        // Risk indicator
                        Text(branch.risk.rawValue.uppercased())
                            .font(.system(size: 9, weight: .bold))
                            .foregroundColor(branch.risk.color)
                            .padding(.horizontal, 6)
                            .padding(.vertical, 2)
                            .background(
                                Capsule()
                                    .fill(branch.risk.color.opacity(0.2))
                            )
                    }
                    
                    Text(branch.description)
                        .font(.system(size: 12))
                        .foregroundColor(.gray)
                        .lineLimit(2)
                }
                
                Spacer()
                
                if let cost = branch.cost {
                    Text(cost)
                        .font(.system(size: 12, weight: .medium))
                        .foregroundColor(.yellow)
                }
                
                Image(systemName: "chevron.right")
                    .font(.system(size: 12))
                    .foregroundColor(.gray)
            }
            .padding(12)
            .background(
                RoundedRectangle(cornerRadius: 10)
                    .fill(Color.white.opacity(isHovered ? 0.08 : 0.04))
                    .overlay(
                        RoundedRectangle(cornerRadius: 10)
                            .stroke(Color.white.opacity(isHovered ? 0.2 : 0.1), lineWidth: 1)
                    )
            )
            .scaleEffect(isHovered ? 1.01 : 1.0)
        }
        .buttonStyle(.plain)
        .onHover { hovering in
            withAnimation(.easeInOut(duration: 0.15)) {
                isHovered = hovering
            }
        }
    }
}

// MARK: - Timeline Connector

struct TimelineConnector: View {
    var body: some View {
        HStack {
            Rectangle()
                .fill(Color.white.opacity(0.1))
                .frame(width: 2, height: 20)
                .padding(.leading, 31)
            Spacer()
        }
    }
}

// MARK: - Preview

#if DEBUG
struct BattleReportView_Previews: PreviewProvider {
    static var previews: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            
            BattleReportView(
                reports: [
                    BattleReportItem(
                        timestamp: Date(),
                        title: "遭遇小劫",
                        description: "在修炼途中遭遇心魔侵袭，幸得护道结界庇护，化险为夷。",
                        severity: .warning,
                        deltas: [
                            ResourceDelta(name: "功德", value: -50, icon: "sparkles"),
                            ResourceDelta(name: "余庆", value: -20, icon: "heart.fill")
                        ]
                    ),
                    BattleReportItem(
                        timestamp: Date().addingTimeInterval(-3600),
                        title: "获得机缘",
                        description: "偶遇仙人指点，获得珍贵功法。",
                        severity: .positive,
                        deltas: [
                            ResourceDelta(name: "功德", value: 100, icon: "sparkles")
                        ],
                        branches: [
                            BranchOption(title: "潜心修炼", description: "闭关三日，领悟功法奥义", cost: "30 功德", risk: .low),
                            BranchOption(title: "外出历练", description: "下山历练，以战养战", risk: .medium)
                        ]
                    )
                ]
            )
        }
    }
}
#endif
