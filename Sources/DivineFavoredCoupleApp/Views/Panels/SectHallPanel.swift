// SectHallPanel.swift
// 宗门大殿：以 SectProgress 为数据源的宗门主玩法空间

import SwiftUI
import GameKernel

public enum SectHallWing: String, CaseIterable, Identifiable, Sendable {
    case overview
    case guardians
    case tasks

    public var id: String { rawValue }

    var title: String {
        switch self {
        case .overview: return "宗门总览"
        case .guardians: return "护法坛"
        case .tasks: return "今日事务"
        }
    }

    var icon: String {
        switch self {
        case .overview: return "mountain.2"
        case .guardians: return "shield.lefthalf.filled"
        case .tasks: return "scroll"
        }
    }
}

public struct SectHallPanel: View {
    @EnvironmentObject var gameState: GameStateManager
    @Binding private var selectedWing: SectHallWing
    @State private var didEnter = false

    public init(selectedWing: Binding<SectHallWing>) {
        _selectedWing = selectedWing
    }

    public var body: some View {
        GeometryReader { geometry in
            ZStack {
                SectSanctumBackdrop(reputationProgress: reputationProgress)

                VStack(spacing: 0) {
                    SectHero(
                        sect: sect,
                        reputationProgress: reputationProgress,
                        nextRequirement: sect.nextLevelRequirement,
                        assignedCount: sect.assignedGuardians.count,
                        maxGuardians: sect.maxGuardianSlots,
                        completedTasks: completedTaskCount,
                        totalTasks: sect.dailyTasks.count,
                        didEnter: didEnter
                    )
                    .padding(.horizontal, 24)
                    .padding(.top, 22)
                    .padding(.bottom, 14)

                    SectWingSwitcher(selection: $selectedWing)
                        .padding(.horizontal, 24)
                        .padding(.bottom, 12)

                    Rectangle()
                        .fill(
                            LinearGradient(
                                colors: [.clear, Color.white.opacity(0.18), .clear],
                                startPoint: .leading,
                                endPoint: .trailing
                            )
                        )
                        .frame(height: 1)

                    ScrollView {
                        VStack(spacing: 22) {
                            switch selectedWing {
                            case .overview:
                                overviewContent
                            case .guardians:
                                guardiansContent
                            case .tasks:
                                tasksContent
                            }
                        }
                        .padding(.horizontal, 24)
                        .padding(.vertical, 22)
                        .frame(minHeight: max(320, geometry.size.height - 245), alignment: .top)
                    }
                    .scrollIndicators(.hidden)
                }
            }
        }
        .onAppear {
            gameState.refreshSectDailyIfNeeded()
            withAnimation(.spring(response: 0.6, dampingFraction: 0.82)) {
                didEnter = true
            }
        }
    }

    private var sect: SectProgress {
        gameState.saveState.player.sect
    }

    private var overviewContent: some View {
        VStack(spacing: 22) {
            SectRealmMap(sect: sect)

            HStack(alignment: .top, spacing: 18) {
                SectQuestlineView(sect: sect)
                    .frame(maxWidth: .infinity, alignment: .top)

                SectActionRitesView(
                    concealmentActive: gameState.concealmentActive,
                    threatLevel: gameState.threatLevel,
                    onClaimDaily: {
                        Task { await gameState.claimDaily() }
                    },
                    onAugury: {
                        Task { await gameState.useAugury() }
                    },
                    onDefense: {
                        Task { await gameState.activateDefense() }
                    }
                )
                .frame(width: 270, alignment: .top)
            }

            SectRecentReportsView(reports: Array(gameState.battleReports.suffix(4).reversed()))
        }
    }

    private var guardiansContent: some View {
        VStack(alignment: .leading, spacing: 18) {
            SectionHeader(
                eyebrow: "护法坛",
                title: "镇守山门的人，也在塑造你的宗门性格",
                subtitle: "任命护法会影响宗门事务奖励；槽位随宗门等级解锁。"
            )

            LazyVGrid(columns: [GridItem(.adaptive(minimum: 230), spacing: 14)], spacing: 14) {
                ForEach(sect.guardians) { guardian in
                    GuardianInsignia(
                        guardian: guardian,
                        assignedCount: sect.assignedGuardians.count,
                        maxSlots: sect.maxGuardianSlots
                    ) {
                        gameState.toggleSectGuardian(id: guardian.id)
                    }
                }
            }
        }
    }

    private var tasksContent: some View {
        VStack(alignment: .leading, spacing: 18) {
            SectionHeader(
                eyebrow: "今日宗门事务",
                title: "日课、护道、战报都应回到宗门账册里",
                subtitle: guardianBonusText ?? "完成事务可获得声望与资源，推动宗门任务线。"
            )

            if sect.dailyTasks.isEmpty {
                EmptySectTasksView {
                    gameState.refreshSectDailyIfNeeded()
                }
            } else {
                VStack(spacing: 10) {
                    ForEach(sect.dailyTasks) { task in
                        SectTaskRow(task: task) {
                            Task { await gameState.claimSectTask(taskId: task.id) }
                        }
                    }
                }
            }
        }
    }

    private var reputationProgress: Double {
        guard let nextReq = sect.nextLevelRequirement else { return 1.0 }
        guard nextReq > 0 else { return 0.0 }
        return min(1.0, Double(sect.reputation) / Double(nextReq))
    }

    private var completedTaskCount: Int {
        sect.dailyTasks.filter { $0.isComplete }.count
    }

    private var guardianBonusText: String? {
        let bonusReserve = sect.assignedGuardians.reduce(Int64(0)) { $0 + $1.bonus.reserve }
        let bonusRep = sect.assignedGuardians.reduce(Int64(0)) { $0 + $1.bonus.reputation }
        if bonusReserve == 0 && bonusRep == 0 { return nil }

        var parts: [String] = []
        if bonusReserve != 0 { parts.append("护道 +\(bonusReserve)") }
        if bonusRep != 0 { parts.append("声望 +\(bonusRep)") }
        return "护法加成：" + parts.joined(separator: "，")
    }
}

private struct SectSanctumBackdrop: View {
    let reputationProgress: Double

    var body: some View {
        TimelineView(.animation) { timeline in
            let time = timeline.date.timeIntervalSinceReferenceDate

            Canvas { context, size in
                drawMountains(context: &context, size: size)
                drawSpiritRiver(context: &context, size: size, time: time)
                drawStarDust(context: &context, size: size, time: time)
            }
            .background(
                ZStack {
                    LinearGradient(
                        colors: [
                            Color(red: 0.025, green: 0.05, blue: 0.07),
                            Color(red: 0.025, green: 0.12, blue: 0.13),
                            Color(red: 0.07, green: 0.05, blue: 0.12)
                        ],
                        startPoint: .topLeading,
                        endPoint: .bottomTrailing
                    )

                    RadialGradient(
                        colors: [
                            Color(red: 0.0, green: 0.78, blue: 0.58).opacity(0.34 + 0.18 * reputationProgress),
                            Color.clear
                        ],
                        center: UnitPoint(x: 0.22, y: 0.18),
                        startRadius: 0,
                        endRadius: 420
                    )

                    RadialGradient(
                        colors: [
                            Color(red: 0.93, green: 0.68, blue: 0.22).opacity(0.23),
                            Color.clear
                        ],
                        center: UnitPoint(x: 0.76, y: 0.25),
                        startRadius: 0,
                        endRadius: 360
                    )
                }
            )
        }
    }

    private func drawMountains(context: inout GraphicsContext, size: CGSize) {
        let far = Path { path in
            path.move(to: CGPoint(x: 0, y: size.height * 0.57))
            path.addLine(to: CGPoint(x: size.width * 0.12, y: size.height * 0.38))
            path.addLine(to: CGPoint(x: size.width * 0.28, y: size.height * 0.52))
            path.addLine(to: CGPoint(x: size.width * 0.44, y: size.height * 0.31))
            path.addLine(to: CGPoint(x: size.width * 0.62, y: size.height * 0.5))
            path.addLine(to: CGPoint(x: size.width * 0.83, y: size.height * 0.29))
            path.addLine(to: CGPoint(x: size.width, y: size.height * 0.46))
            path.addLine(to: CGPoint(x: size.width, y: size.height))
            path.addLine(to: CGPoint(x: 0, y: size.height))
            path.closeSubpath()
        }

        context.fill(far, with: .color(Color(red: 0.05, green: 0.14, blue: 0.16).opacity(0.86)))

        let near = Path { path in
            path.move(to: CGPoint(x: 0, y: size.height * 0.78))
            path.addLine(to: CGPoint(x: size.width * 0.16, y: size.height * 0.56))
            path.addLine(to: CGPoint(x: size.width * 0.28, y: size.height * 0.69))
            path.addLine(to: CGPoint(x: size.width * 0.48, y: size.height * 0.47))
            path.addLine(to: CGPoint(x: size.width * 0.67, y: size.height * 0.72))
            path.addLine(to: CGPoint(x: size.width * 0.88, y: size.height * 0.52))
            path.addLine(to: CGPoint(x: size.width, y: size.height * 0.66))
            path.addLine(to: CGPoint(x: size.width, y: size.height))
            path.addLine(to: CGPoint(x: 0, y: size.height))
            path.closeSubpath()
        }

        context.fill(near, with: .color(Color(red: 0.03, green: 0.08, blue: 0.09).opacity(0.9)))
    }

    private func drawSpiritRiver(context: inout GraphicsContext, size: CGSize, time: TimeInterval) {
        var vein = Path()
        let lift = CGFloat(sin(time * 0.42)) * 12
        vein.move(to: CGPoint(x: -40, y: size.height * 0.76 + lift))
        vein.addCurve(
            to: CGPoint(x: size.width + 60, y: size.height * 0.55 - lift),
            control1: CGPoint(x: size.width * 0.24, y: size.height * 0.62 - lift),
            control2: CGPoint(x: size.width * 0.64, y: size.height * 0.86 + lift)
        )

        context.stroke(
            vein,
            with: .color(Color(red: 0.44, green: 0.98, blue: 0.82).opacity(0.22)),
            style: StrokeStyle(lineWidth: 24, lineCap: .round)
        )
        context.stroke(
            vein,
            with: .color(Color(red: 0.95, green: 0.72, blue: 0.28).opacity(0.38)),
            style: StrokeStyle(lineWidth: 2, lineCap: .round, dash: [10, 18], dashPhase: time * 18)
        )
    }

    private func drawStarDust(context: inout GraphicsContext, size: CGSize, time: TimeInterval) {
        let seeds: [(CGFloat, CGFloat, CGFloat)] = [
            (0.12, 0.2, 1.0), (0.19, 0.42, 0.7), (0.34, 0.17, 0.9), (0.44, 0.33, 0.6),
            (0.58, 0.16, 0.8), (0.69, 0.39, 1.1), (0.82, 0.22, 0.7), (0.9, 0.48, 0.9),
            (0.27, 0.72, 0.5), (0.76, 0.74, 0.6)
        ]

        for (index, seed) in seeds.enumerated() {
            let drift = CGFloat(sin(time * Double(seed.2) + Double(index))) * 8
            let rect = CGRect(
                x: size.width * seed.0 + drift,
                y: size.height * seed.1 - drift * 0.35,
                width: 3 + seed.2 * 2,
                height: 3 + seed.2 * 2
            )
            context.fill(Ellipse().path(in: rect), with: .color(Color.white.opacity(0.22 + 0.1 * seed.2)))
        }
    }
}

private struct SectHero: View {
    let sect: SectProgress
    let reputationProgress: Double
    let nextRequirement: Int64?
    let assignedCount: Int
    let maxGuardians: Int
    let completedTasks: Int
    let totalTasks: Int
    let didEnter: Bool

    var body: some View {
        HStack(alignment: .center, spacing: 24) {
            VStack(alignment: .leading, spacing: 12) {
                Text("苍云正殿")
                    .font(.system(size: 13, weight: .semibold))
                    .foregroundColor(Color(red: 0.85, green: 0.94, blue: 0.82).opacity(0.78))
                    .tracking(2)

                Text(sect.sectName)
                    .font(.system(size: 48, weight: .bold, design: .serif))
                    .foregroundStyle(
                        LinearGradient(
                            colors: [
                                Color(red: 0.99, green: 0.88, blue: 0.53),
                                Color(red: 0.56, green: 0.98, blue: 0.82)
                            ],
                            startPoint: .leading,
                            endPoint: .trailing
                        )
                    )
                    .shadow(color: Color(red: 0.0, green: 0.85, blue: 0.58).opacity(0.35), radius: 16)

                Text("山门开阖，灵脉归流；每日事务、护法任命与任务线在此归宗。")
                    .font(.system(size: 14, weight: .medium))
                    .foregroundColor(.white.opacity(0.74))
                    .lineSpacing(4)
                    .frame(maxWidth: 520, alignment: .leading)

                HStack(spacing: 10) {
                    SectMetricPill(icon: "seal", label: "宗门等级", value: "Lv.\(sect.level)", tint: .yellow)
                    SectMetricPill(icon: "person.2.wave.2", label: "护法", value: "\(assignedCount)/\(maxGuardians)", tint: .teal)
                    SectMetricPill(icon: "checklist.checked", label: "事务", value: "\(completedTasks)/\(totalTasks)", tint: .green)
                }
            }

            Spacer(minLength: 12)

            SectSeal(progress: reputationProgress, level: sect.level)
                .frame(width: 160, height: 160)
        }
        .opacity(didEnter ? 1 : 0)
        .offset(y: didEnter ? 0 : 12)
    }
}

private struct SectSeal: View {
    let progress: Double
    let level: Int

    var body: some View {
        TimelineView(.animation) { timeline in
            let time = timeline.date.timeIntervalSinceReferenceDate
            ZStack {
                Circle()
                    .stroke(Color.white.opacity(0.12), lineWidth: 1)
                    .background(Circle().fill(Color.black.opacity(0.18)))

                Circle()
                    .trim(from: 0, to: max(0.02, progress))
                    .stroke(
                        AngularGradient(
                            colors: [.yellow, .teal, .cyan, .yellow],
                            center: .center
                        ),
                        style: StrokeStyle(lineWidth: 7, lineCap: .round)
                    )
                    .rotationEffect(.degrees(-90 + time * 4))
                    .shadow(color: .teal.opacity(0.55), radius: 10)

                ForEach(0..<6, id: \.self) { index in
                    Capsule()
                        .fill(index.isMultiple(of: 2) ? Color.yellow.opacity(0.65) : Color.teal.opacity(0.58))
                        .frame(width: 4, height: 18)
                        .offset(y: -66)
                        .rotationEffect(.degrees(Double(index) * 60 + time * 9))
                }

                VStack(spacing: 2) {
                    Text("宗印")
                        .font(.system(size: 15, weight: .semibold, design: .serif))
                        .foregroundColor(.white.opacity(0.68))
                    Text("\(Int(progress * 100))%")
                        .font(.system(size: 34, weight: .bold, design: .rounded))
                        .foregroundColor(.white)
                    Text("Lv.\(level)")
                        .font(.caption.weight(.semibold))
                        .foregroundColor(.yellow.opacity(0.85))
                }
            }
        }
    }
}

private struct SectMetricPill: View {
    let icon: String
    let label: String
    let value: String
    let tint: Color

    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: icon)
                .font(.system(size: 13, weight: .semibold))
                .foregroundColor(tint)
            VStack(alignment: .leading, spacing: 1) {
                Text(label)
                    .font(.system(size: 10, weight: .medium))
                    .foregroundColor(.white.opacity(0.55))
                Text(value)
                    .font(.system(size: 13, weight: .bold, design: .rounded))
                    .foregroundColor(.white)
            }
        }
        .padding(.horizontal, 10)
        .padding(.vertical, 7)
        .background(.white.opacity(0.075), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(tint.opacity(0.18), lineWidth: 1)
        )
    }
}

private struct SectWingSwitcher: View {
    @Binding var selection: SectHallWing

    var body: some View {
        HStack(spacing: 8) {
            ForEach(SectHallWing.allCases) { wing in
                Button {
                    withAnimation(.spring(response: 0.28, dampingFraction: 0.82)) {
                        selection = wing
                    }
                } label: {
                    HStack(spacing: 7) {
                        Image(systemName: wing.icon)
                            .font(.system(size: 13, weight: .semibold))
                        Text(wing.title)
                            .font(.system(size: 13, weight: .semibold))
                    }
                    .foregroundColor(selection == wing ? .black : .white.opacity(0.72))
                    .padding(.horizontal, 14)
                    .padding(.vertical, 9)
                    .background(
                        RoundedRectangle(cornerRadius: 8)
                            .fill(selection == wing ? Color(red: 0.72, green: 0.96, blue: 0.78) : Color.white.opacity(0.06))
                    )
                }
                .buttonStyle(.plain)
            }

            Spacer()
        }
    }
}

private struct SectRealmMap: View {
    let sect: SectProgress

    private let nodes: [RealmNode] = [
        RealmNode(title: "山门", subtitle: "入门", icon: "door.left.hand.open", unlockLevel: 1),
        RealmNode(title: "藏经阁", subtitle: "功法", icon: "books.vertical", unlockLevel: 1),
        RealmNode(title: "护法坛", subtitle: "镇守", icon: "shield", unlockLevel: 1),
        RealmNode(title: "观星台", subtitle: "推演", icon: "sparkles", unlockLevel: 2),
        RealmNode(title: "灵泉", subtitle: "余庆", icon: "drop", unlockLevel: 3)
    ]

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            SectionHeader(
                eyebrow: "宗门地脉",
                title: "一座可生长的山门，不是一张任务清单",
                subtitle: "等级提升会让更多宗门设施进入日常循环。"
            )

            HStack(spacing: 0) {
                ForEach(Array(nodes.enumerated()), id: \.element.title) { index, node in
                    RealmNodeView(node: node, isUnlocked: sect.level >= node.unlockLevel)

                    if index < nodes.count - 1 {
                        Rectangle()
                            .fill(
                                LinearGradient(
                                    colors: [
                                        Color.teal.opacity(sect.level >= nodes[index + 1].unlockLevel ? 0.65 : 0.16),
                                        Color.yellow.opacity(sect.level >= nodes[index + 1].unlockLevel ? 0.55 : 0.12)
                                    ],
                                    startPoint: .leading,
                                    endPoint: .trailing
                                )
                            )
                            .frame(height: 2)
                            .frame(maxWidth: .infinity)
                    }
                }
            }
            .padding(.vertical, 8)
        }
    }
}

private struct RealmNode {
    let title: String
    let subtitle: String
    let icon: String
    let unlockLevel: Int
}

private struct RealmNodeView: View {
    let node: RealmNode
    let isUnlocked: Bool

    var body: some View {
        VStack(spacing: 7) {
            ZStack {
                Circle()
                    .fill(isUnlocked ? Color.teal.opacity(0.2) : Color.white.opacity(0.05))
                    .frame(width: 48, height: 48)
                Circle()
                    .stroke(isUnlocked ? Color.yellow.opacity(0.55) : Color.white.opacity(0.14), lineWidth: 1)
                    .frame(width: 48, height: 48)
                Image(systemName: node.icon)
                    .font(.system(size: 17, weight: .semibold))
                    .foregroundColor(isUnlocked ? .yellow : .white.opacity(0.42))
            }

            Text(node.title)
                .font(.system(size: 12, weight: .semibold))
                .foregroundColor(isUnlocked ? .white : .white.opacity(0.44))
            Text(isUnlocked ? node.subtitle : "Lv.\(node.unlockLevel)")
                .font(.system(size: 10, weight: .medium))
                .foregroundColor(isUnlocked ? .teal.opacity(0.9) : .white.opacity(0.34))
        }
        .frame(width: 76)
    }
}

private struct SectQuestlineView: View {
    let sect: SectProgress

    var body: some View {
        let status = sect.currentQuestStepStatus()

        return VStack(alignment: .leading, spacing: 14) {
            SectionHeader(
                eyebrow: "任务线",
                title: status.title,
                subtitle: status.objective
            )

            HStack(alignment: .center, spacing: 14) {
                ZStack {
                    RoundedRectangle(cornerRadius: 8)
                        .fill(Color.black.opacity(0.22))
                        .frame(width: 88, height: 88)
                    RoundedRectangle(cornerRadius: 8)
                        .stroke(Color.yellow.opacity(0.4), lineWidth: 1)
                        .frame(width: 88, height: 88)
                    VStack(spacing: 2) {
                        Text("第")
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.5))
                        Text("\(status.stage)")
                            .font(.system(size: 34, weight: .bold, design: .serif))
                            .foregroundColor(.yellow)
                        Text("段")
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.5))
                    }
                }

                VStack(alignment: .leading, spacing: 10) {
                    Text(status.progress)
                        .font(.system(size: 16, weight: .semibold))
                        .foregroundColor(.white)
                    Text("阶段推进后会写入战报，并直接反馈到声望、护道和余庆。")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundColor(.white.opacity(0.58))
                        .lineSpacing(3)

                    ProgressView(value: questProgress(status.progress))
                        .progressViewStyle(.linear)
                        .tint(.yellow)
                }
            }
        }
        .padding(16)
        .background(Color.black.opacity(0.18), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(Color.white.opacity(0.11), lineWidth: 1)
        )
    }

    private func questProgress(_ text: String) -> Double {
        let numbers = text
            .split(whereSeparator: { !$0.isNumber })
            .compactMap { Double($0) }
        guard numbers.count >= 2 else { return 0.12 }

        var completed = 0.0
        var total = 0.0
        var index = 0
        while index + 1 < numbers.count {
            completed += min(numbers[index], numbers[index + 1])
            total += max(1, numbers[index + 1])
            index += 2
        }
        return total > 0 ? min(1, completed / total) : 0.12
    }
}

private struct SectActionRitesView: View {
    let concealmentActive: Bool
    let threatLevel: Int64
    let onClaimDaily: () -> Void
    let onAugury: () -> Void
    let onDefense: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader(
                eyebrow: "今日行仪",
                title: "把日常动作变成宗门节奏",
                subtitle: concealmentActive ? "遮掩仍在，适合稳步处理事务。" : "山门未遮掩，行动会改变天道权重。"
            )

            VStack(spacing: 8) {
                RiteButton(icon: "sun.max", title: "领取日功德", detail: "日课入账", tint: .yellow, action: onClaimDaily)
                RiteButton(icon: "sparkle.magnifyingglass", title: "推演天机", detail: "推进问心", tint: .cyan, action: onAugury)
                RiteButton(icon: "shield.righthalf.filled", title: "激活护道", detail: "威胁 \(threatLevel)", tint: .teal, action: onDefense)
            }
        }
        .padding(16)
        .background(Color.black.opacity(0.16), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(Color.white.opacity(0.1), lineWidth: 1)
        )
    }
}

private struct RiteButton: View {
    let icon: String
    let title: String
    let detail: String
    let tint: Color
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 10) {
                Image(systemName: icon)
                    .font(.system(size: 15, weight: .semibold))
                    .frame(width: 28, height: 28)
                    .foregroundColor(tint)
                    .background(tint.opacity(0.15), in: RoundedRectangle(cornerRadius: 7))

                VStack(alignment: .leading, spacing: 1) {
                    Text(title)
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundColor(.white)
                    Text(detail)
                        .font(.system(size: 11, weight: .medium))
                        .foregroundColor(.white.opacity(0.48))
                }

                Spacer()

                Image(systemName: "arrow.up.right")
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundColor(.white.opacity(0.45))
            }
            .padding(9)
            .background(Color.white.opacity(0.055), in: RoundedRectangle(cornerRadius: 8))
        }
        .buttonStyle(.plain)
    }
}

private struct SectRecentReportsView: View {
    let reports: [BattleReport]

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            SectionHeader(
                eyebrow: "近况",
                title: "战报会成为宗门的脉搏",
                subtitle: reports.isEmpty ? "暂无战报，今日山门清静。" : "最近事件已被收入宗门卷宗。"
            )

            if reports.isEmpty {
                Text("灵钟未响，云阶无尘。")
                    .font(.system(size: 13, weight: .medium, design: .serif))
                    .foregroundColor(.white.opacity(0.55))
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.vertical, 10)
            } else {
                HStack(spacing: 10) {
                    ForEach(reports, id: \.id) { report in
                        ReportSlip(report: report)
                    }
                }
            }
        }
    }
}

private struct ReportSlip: View {
    let report: BattleReport

    var body: some View {
        VStack(alignment: .leading, spacing: 7) {
            HStack(spacing: 6) {
                Circle()
                    .fill(color(for: report.finalSeverity))
                    .frame(width: 7, height: 7)
                Text(label(for: report.finalSeverity))
                    .font(.system(size: 10, weight: .semibold))
                    .foregroundColor(color(for: report.finalSeverity))
            }

            Text(report.eventName)
                .font(.system(size: 13, weight: .semibold))
                .foregroundColor(.white)
                .lineLimit(1)

            Text(deltaText)
                .font(.system(size: 11, weight: .medium))
                .foregroundColor(.white.opacity(0.52))
                .lineLimit(1)
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(Color.white.opacity(0.08), lineWidth: 1)
        )
    }

    private var deltaText: String {
        var parts: [String] = []
        if report.deltas.g != 0 { parts.append("功德 \(signed(report.deltas.g))") }
        if report.deltas.reserve != 0 { parts.append("护道 \(signed(report.deltas.reserve))") }
        if report.deltas.y != 0 { parts.append("余庆 \(signed(report.deltas.y))") }
        if report.deltas.hp != 0 { parts.append("HP \(signed(report.deltas.hp))") }
        return parts.isEmpty ? "无资源变化" : parts.joined(separator: " · ")
    }

    private func signed(_ value: Int64) -> String {
        value > 0 ? "+\(value)" : "\(value)"
    }

    private func color(for severity: EventSeverity) -> Color {
        switch severity {
        case .s0: return .green
        case .s1: return .yellow
        case .s2: return .orange
        case .s3: return .red
        }
    }

    private func label(for severity: EventSeverity) -> String {
        switch severity {
        case .s0: return "吉"
        case .s1: return "小凶"
        case .s2: return "中凶"
        case .s3: return "大凶"
        }
    }
}

private struct GuardianInsignia: View {
    let guardian: SectGuardian
    let assignedCount: Int
    let maxSlots: Int
    let onToggle: () -> Void

    private var canAssign: Bool {
        guardian.isAssigned || assignedCount < maxSlots
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(alignment: .top) {
                ZStack {
                    RoundedRectangle(cornerRadius: 8)
                        .fill(guardian.isAssigned ? Color.teal.opacity(0.2) : Color.white.opacity(0.06))
                    Image(systemName: guardian.isAssigned ? "shield.lefthalf.filled" : "shield")
                        .font(.system(size: 24, weight: .semibold))
                        .foregroundColor(guardian.isAssigned ? .yellow : .white.opacity(0.45))
                }
                .frame(width: 52, height: 52)

                Spacer()

                Text(guardian.isAssigned ? "镇守中" : "候命")
                    .font(.system(size: 11, weight: .semibold))
                    .foregroundColor(guardian.isAssigned ? .teal : .white.opacity(0.42))
                    .padding(.horizontal, 8)
                    .padding(.vertical, 5)
                    .background(Color.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 7))
            }

            VStack(alignment: .leading, spacing: 4) {
                Text(guardian.name)
                    .font(.system(size: 22, weight: .bold, design: .serif))
                    .foregroundColor(.white)
                Text(guardian.title)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(.white.opacity(0.52))
            }

            Text(guardian.bonus.description)
                .font(.system(size: 12, weight: .semibold))
                .foregroundColor(.yellow.opacity(0.82))

            Button(action: onToggle) {
                HStack {
                    Text(guardian.isAssigned ? "撤换护法" : "任命护法")
                        .font(.system(size: 13, weight: .bold))
                    Spacer()
                    Image(systemName: guardian.isAssigned ? "arrow.uturn.backward" : "plus")
                        .font(.system(size: 12, weight: .bold))
                }
                .foregroundColor(guardian.isAssigned ? .white.opacity(0.82) : .black)
                .padding(.horizontal, 12)
                .padding(.vertical, 10)
                .background(
                    RoundedRectangle(cornerRadius: 8)
                        .fill(guardian.isAssigned ? Color.white.opacity(0.08) : Color(red: 0.72, green: 0.96, blue: 0.78))
                )
            }
            .buttonStyle(.plain)
            .disabled(!canAssign)
            .opacity(canAssign ? 1 : 0.45)
        }
        .padding(14)
        .background(Color.black.opacity(0.18), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(guardian.isAssigned ? Color.teal.opacity(0.34) : Color.white.opacity(0.1), lineWidth: 1)
        )
    }
}

private struct SectTaskRow: View {
    let task: SectTask
    let onClaim: () -> Void

    var body: some View {
        HStack(spacing: 14) {
            ZStack {
                Circle()
                    .fill(task.isComplete ? Color.green.opacity(0.18) : Color.white.opacity(0.06))
                    .frame(width: 46, height: 46)
                Image(systemName: task.claimed ? "checkmark.seal.fill" : icon(for: task.trigger))
                    .font(.system(size: 17, weight: .semibold))
                    .foregroundColor(task.claimed ? .green : (task.isComplete ? .yellow : .white.opacity(0.5)))
            }

            VStack(alignment: .leading, spacing: 7) {
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(task.title)
                        .font(.system(size: 15, weight: .semibold))
                        .foregroundColor(.white)
                    Text(task.progressText)
                        .font(.system(size: 11, weight: .bold, design: .rounded))
                        .foregroundColor(task.isComplete ? .green : .white.opacity(0.48))
                }

                Text(task.detail)
                    .font(.system(size: 12, weight: .medium))
                    .foregroundColor(.white.opacity(0.52))
                    .lineLimit(1)

                ProgressView(value: Double(min(task.progress, task.targetCount)), total: Double(task.targetCount))
                    .progressViewStyle(.linear)
                    .tint(task.isComplete ? .green : .teal)
            }

            Spacer(minLength: 12)

            VStack(alignment: .trailing, spacing: 8) {
                Text(rewardText)
                    .font(.system(size: 11, weight: .medium))
                    .foregroundColor(.white.opacity(0.56))
                    .lineLimit(1)

                Button(action: onClaim) {
                    Text(task.claimed ? "已入册" : "领取")
                        .font(.system(size: 12, weight: .bold))
                        .foregroundColor(task.isComplete && !task.claimed ? .black : .white.opacity(0.45))
                        .padding(.horizontal, 14)
                        .padding(.vertical, 8)
                        .background(
                            RoundedRectangle(cornerRadius: 8)
                                .fill(task.isComplete && !task.claimed ? Color.yellow : Color.white.opacity(0.07))
                        )
                }
                .buttonStyle(.plain)
                .disabled(!task.isComplete || task.claimed)
            }
            .frame(width: 190, alignment: .trailing)
        }
        .padding(12)
        .background(Color.white.opacity(0.05), in: RoundedRectangle(cornerRadius: 8))
        .overlay(
            RoundedRectangle(cornerRadius: 8)
                .stroke(task.isComplete ? Color.green.opacity(0.24) : Color.white.opacity(0.08), lineWidth: 1)
        )
    }

    private var rewardText: String {
        var parts: [String] = []
        let deltas = task.reward.deltas
        if deltas.g != 0 { parts.append("功德 \(signed(deltas.g))") }
        if deltas.t != 0 { parts.append("天机券 \(signed(deltas.t))") }
        if deltas.reserve != 0 { parts.append("护道 \(signed(deltas.reserve))") }
        if deltas.y != 0 { parts.append("余庆 \(signed(deltas.y))") }
        if task.reward.reputation != 0 { parts.append("声望 +\(task.reward.reputation)") }
        return parts.isEmpty ? "奖励：无" : parts.joined(separator: " · ")
    }

    private func signed(_ value: Int64) -> String {
        value > 0 ? "+\(value)" : "\(value)"
    }

    private func icon(for trigger: SectTaskTrigger) -> String {
        switch trigger {
        case .claimDaily: return "sun.max"
        case .useAugury: return "sparkle.magnifyingglass"
        case .activateDefense: return "shield.righthalf.filled"
        case .pullGacha: return "drop.circle"
        case .castSkill: return "wand.and.stars"
        case .eventOccurred: return "waveform.path.ecg"
        case .chooseBranch: return "arrow.triangle.branch"
        case .claimSectTask: return "scroll"
        case .surviveS3: return "exclamationmark.shield"
        case .dodge: return "figure.run"
        case .defeatEnemy: return "bolt"
        }
    }
}

private struct EmptySectTasksView: View {
    let onRefresh: () -> Void

    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: "cloud.sun")
                .font(.system(size: 38, weight: .light))
                .foregroundColor(.yellow.opacity(0.75))

            Text("今日玉简尚未展开")
                .font(.system(size: 18, weight: .bold, design: .serif))
                .foregroundColor(.white)

            Button(action: onRefresh) {
                Text("刷新宗门事务")
                    .font(.system(size: 13, weight: .bold))
                    .foregroundColor(.black)
                    .padding(.horizontal, 16)
                    .padding(.vertical, 10)
                    .background(Color(red: 0.72, green: 0.96, blue: 0.78), in: RoundedRectangle(cornerRadius: 8))
            }
            .buttonStyle(.plain)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 46)
        .background(Color.white.opacity(0.045), in: RoundedRectangle(cornerRadius: 8))
    }
}

private struct SectionHeader: View {
    let eyebrow: String
    let title: String
    let subtitle: String

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(eyebrow)
                .font(.system(size: 11, weight: .bold))
                .foregroundColor(Color(red: 0.6, green: 0.95, blue: 0.78))
                .tracking(1.2)
            Text(title)
                .font(.system(size: 20, weight: .bold, design: .serif))
                .foregroundColor(.white)
                .lineLimit(2)
            Text(subtitle)
                .font(.system(size: 12, weight: .medium))
                .foregroundColor(.white.opacity(0.55))
                .lineLimit(2)
        }
    }
}
