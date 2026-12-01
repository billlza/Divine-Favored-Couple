import SwiftUI
import GameKernel

struct HomeTabView: View {
    var body: some View {
        ScrollView {
            VStack(spacing: 22) {
                HStack(alignment: .center, spacing: 38) {
                    CharacterCard().frame(width: 252)
                    StatusPanel()
                }
                EventLogPanel()
            }
            .frame(maxWidth: 920)
            .padding(24)
            .frame(maxWidth: .infinity)
        }
    }
}

struct CharacterCard: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        ZStack(alignment: .bottomLeading) {
            RainStageView(moment: .meal)
            LinearGradient(colors: [.clear, Folio.deep.opacity(0.96)], startPoint: .center, endPoint: .bottom)
            VStack(alignment: .leading, spacing: 7) {
                Text("李清然").font(Folio.title(31)).tracking(3).foregroundStyle(Folio.paper)
                Text(luckDescription).font(.caption).foregroundStyle(Folio.brass)
            }.padding(17)
        }
        .frame(height: 274)
        .overlay { Rectangle().strokeBorder(Folio.rule, lineWidth: 0.8) }
    }

    var luckDescription: String {
        let value = gameState.luck.displayValue
        if value > 60 { return "「天命所归，万事顺遂」" }
        if value > 30 { return "「气运亨通，福星高照」" }
        if value > 0 { return "「运势平稳，小有机缘」" }
        if value > -30 { return "「时运不济，宜静待时」" }
        if value > -60 { return "「霉运缠身，诸事不顺」" }
        return "「天道示警，大凶之兆」"
    }

}

struct StatusPanel: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("修行近况").font(Folio.title(24)).tracking(2).foregroundStyle(Folio.paper)
            Rectangle().fill(Folio.rule).frame(height: 1)

            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                StatusItem(title: "功德上限", value: "\(gameState.merit.cap)")
                StatusItem(title: "每日发放", value: "\(gameState.merit.daily)")
                StatusItem(title: "透支下限", value: "\(gameState.merit.debtLimit)")
                StatusItem(title: "余庆缓冲", value: "\(gameState.yBuffer)")
                StatusItem(title: "护道资源", value: "\(gameState.reserve)")
                StatusItem(title: "天机券", value: "\(gameState.coupons)")
                StatusItem(title: "遮掩状态", value: gameState.concealmentActive ? "✓ 激活" : "未激活")
                StatusItem(title: "威胁等级", value: String(format: "%.1f%%", Double(gameState.threatLevel) / 10.0))
            }
        }
        .padding()
    }
}

struct StatusItem: View {
    let title: String
    let value: String

    var body: some View {
        HStack {
            Text(title)
                .font(.subheadline)
                .foregroundStyle(Folio.mist)
            Spacer()
            Text(value)
                .font(.subheadline)
                .foregroundStyle(Folio.paper)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .overlay(alignment: .bottom) { Rectangle().fill(Folio.rule.opacity(0.5)).frame(height: 1) }
    }
}

struct EventLogPanel: View {
    @EnvironmentObject var gameState: GameStateManager

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("事件日志")
                    .font(.headline)
                    .foregroundColor(.white)

                Spacer()

                Button("领取日功德") {
                    Task { await gameState.claimDaily() }
                }
                .buttonStyle(FolioButtonStyle())
            }
            
            // 分支选择面板
            if let branches = gameState.pendingBranches, !branches.isEmpty {
                BranchSelectionPanel(branches: branches)
            }

            if gameState.battleReports.isEmpty {
                VStack(spacing: 8) {
                    Image(systemName: "leaf.fill")
                        .font(.title)
                        .foregroundColor(.green.opacity(0.5))
                    Text("天道未动，风平浪静")
                        .font(.subheadline)
                        .foregroundColor(.gray)
                        .italic()
                    Text("领取日功德后将触发天机变化")
                        .font(.caption)
                        .foregroundColor(.gray.opacity(0.7))
                }
                .frame(maxWidth: .infinity, alignment: .center)
                .padding()
            } else {
                ForEach(gameState.battleReports.suffix(10).reversed(), id: \.id) { report in
                    BattleReportCard(report: report)
                }
            }
        }
        .padding()
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
    }
}

struct BranchSelectionPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    let branches: [EventBranch]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("⚠️ 需要做出选择")
                .font(.headline)
                .foregroundColor(.orange)
            
            ForEach(branches, id: \.id) { branch in
                BranchOptionCard(branch: branch)
            }
        }
        .padding()
        .background(Color.orange.opacity(0.1))
        .cornerRadius(12)
    }
}

struct BranchOptionCard: View {
    @EnvironmentObject var gameState: GameStateManager
    let branch: EventBranch
    
    var body: some View {
        Button(action: {
            Task { await gameState.selectBranch(branch) }
        }) {
            HStack {
                VStack(alignment: .leading, spacing: 4) {
                    Text(branch.name)
                        .font(.subheadline)
                        .fontWeight(.semibold)
                        .foregroundColor(.white)
                    
                    Text(branch.description)
                        .font(.caption)
                        .foregroundColor(.gray)
                    
                    if branch.cost.hasAnyCost {
                        Text("消耗: \(costDescription)")
                            .font(.caption)
                            .foregroundColor(.yellow)
                    }
                }
                
                Spacer()
                
                Image(systemName: "chevron.right")
                    .foregroundColor(.gray)
            }
            .padding()
            .background(Color.white.opacity(0.05))
            .cornerRadius(8)
        }
        .buttonStyle(.plain)
    }
    
    var costDescription: String {
        var parts: [String] = []
        if let g = branch.cost.g, g > 0 { parts.append("\(g) G") }
        if let t = branch.cost.t, t > 0 { parts.append("\(t) T") }
        if let reserve = branch.cost.reserve, reserve > 0 { parts.append("\(reserve) 护道") }
        if let y = branch.cost.y, y > 0 { parts.append("\(y) 余庆") }
        return parts.joined(separator: ", ")
    }
}

struct BattleReportCard: View {
    let report: BattleReport
    @State private var isExpanded = false

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            // 折叠头部
            Button(action: { withAnimation { isExpanded.toggle() } }) {
                HStack {
                    Circle()
                        .fill(severityColor(report.finalSeverity))
                        .frame(width: 12, height: 12)

                    Text(report.eventName)
                        .font(.subheadline)
                        .fontWeight(.medium)
                        .foregroundColor(.white)
                        .lineLimit(1)

                    if report.originalSeverity != report.finalSeverity {
                        HStack(spacing: 2) {
                            Text(severityText(report.originalSeverity))
                                .font(.caption2)
                                .foregroundColor(.gray)
                            Image(systemName: "arrow.right")
                                .font(.caption2)
                                .foregroundColor(.gray)
                            Text(severityText(report.finalSeverity))
                                .font(.caption2)
                                .foregroundColor(.green)
                        }
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Color.green.opacity(0.2))
                        .cornerRadius(4)
                    }
                    
                    if report.isNearDeath {
                        HStack(spacing: 2) {
                            Image(systemName: "exclamationmark.triangle.fill")
                                .font(.caption)
                            Text("濒死")
                                .font(.caption)
                        }
                        .foregroundColor(.red)
                        .padding(.horizontal, 6)
                        .padding(.vertical, 2)
                        .background(Color.red.opacity(0.2))
                        .cornerRadius(4)
                    }

                    Spacer()

                    Text(formatTimestamp(report.timestamp))
                        .font(.caption)
                        .foregroundColor(.gray)
                    
                    Image(systemName: isExpanded ? "chevron.up" : "chevron.down")
                        .font(.caption)
                        .foregroundColor(.gray)
                }
            }
            .buttonStyle(.plain)
            
            // 展开详情
            if isExpanded {
                VStack(alignment: .leading, spacing: 8) {
                    Divider()
                        .background(Color.white.opacity(0.2))
                    
                    // 数值变化
                    if hasDeltas {
                        HStack(spacing: 12) {
                            if report.deltas.g != 0 {
                                DeltaTag(label: "G", value: report.deltas.g, color: .yellow)
                            }
                            if report.deltas.hp != 0 {
                                DeltaTag(label: "HP", value: report.deltas.hp, color: .red)
                            }
                            if report.deltas.reserve != 0 {
                                DeltaTag(label: "护道", value: report.deltas.reserve, color: .blue)
                            }
                            if report.deltas.y != 0 {
                                DeltaTag(label: "余庆", value: report.deltas.y, color: .green)
                            }
                        }
                    }
                    
                    // 降级原因
                    if let reason = report.downgradeReason {
                        HStack {
                            Image(systemName: "info.circle")
                                .foregroundColor(.cyan)
                            Text(downgradeReasonText(reason))
                                .font(.caption)
                                .foregroundColor(.cyan)
                        }
                    }
                    
                    // 权重计算详情
                    VStack(alignment: .leading, spacing: 4) {
                        Text("权重计算")
                            .font(.caption)
                            .fontWeight(.medium)
                            .foregroundColor(.gray)
                        
                        HStack {
                            Text("总权重: \(report.triggerReason.totalWeight)")
                                .font(.caption2)
                                .foregroundColor(.gray)
                            Text("Roll: \(report.rollResult.roll)")
                                .font(.caption2)
                                .foregroundColor(.gray)
                            Text("候选: \(report.triggerReason.candidates.count)")
                                .font(.caption2)
                                .foregroundColor(.gray)
                        }
                        
                        Text("LS=\(String(format: "%.1f", Double(report.triggerReason.luckScore) / 1000.0)) 威胁=\(report.triggerReason.threatLevel) 反噬=\(report.triggerReason.backlashPoints)")
                            .font(.caption2)
                            .foregroundColor(.gray)
                    }
                    .padding(8)
                    .background(Color.white.opacity(0.03))
                    .cornerRadius(6)
                }
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .background(Color.white.opacity(0.05))
        .cornerRadius(8)
    }
    
    var hasDeltas: Bool {
        report.deltas.g != 0 || report.deltas.hp != 0 || report.deltas.reserve != 0 || report.deltas.y != 0
    }

    func severityColor(_ severity: EventSeverity) -> Color {
        switch severity {
        case .s0: return .green
        case .s1: return .yellow
        case .s2: return .orange
        case .s3: return .red
        }
    }

    func severityText(_ severity: EventSeverity) -> String {
        switch severity {
        case .s0: return "吉"
        case .s1: return "小凶"
        case .s2: return "中凶"
        case .s3: return "大凶"
        }
    }
    
    func downgradeReasonText(_ reason: DowngradeReason) -> String {
        switch reason {
        case .s3_24h_limit: return "24小时内已触发过大凶，自动降级"
        case .no_protection: return "无保护资源，降级为濒死状态"
        }
    }
    
    func formatTimestamp(_ timestamp: Int64) -> String {
        let date = Date(timeIntervalSince1970: TimeInterval(timestamp))
        let formatter = DateFormatter()
        formatter.timeStyle = .short
        return formatter.string(from: date)
    }
}

struct DeltaTag: View {
    let label: String
    let value: Int64
    let color: Color
    
    var body: some View {
        HStack(spacing: 2) {
            Text(label)
                .font(.caption2)
            Text(value > 0 ? "+\(value)" : "\(value)")
                .font(.caption2)
                .fontWeight(.medium)
        }
        .foregroundColor(value > 0 ? .green : .red)
        .padding(.horizontal, 6)
        .padding(.vertical, 2)
        .background((value > 0 ? Color.green : Color.red).opacity(0.2))
        .cornerRadius(4)
    }
}
