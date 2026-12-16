import SwiftUI

/// 国风·古画风「设置」面板（卷轴式布局 + 墨色分栏）
struct SettingsPanel: View {
    @EnvironmentObject private var renderState: RenderState
    @ObservedObject private var audio = AudioService.shared

    enum Category: String, CaseIterable, Identifiable {
        case graphics = "画面"
        case audio = "音律"
        case controls = "操作"
        case about = "关于"

        var id: String { rawValue }

        var icon: String {
            switch self {
            case .graphics: return "sparkles.rectangle.stack"
            case .audio: return "music.note"
            case .controls: return "keyboard"
            case .about: return "seal"
            }
        }
    }

    @Environment(\.accessibilityReduceMotion) private var reducedMotion
    @State private var category: Category = .graphics

    var body: some View {
        ZStack {
            InkScrollBackground()
                .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))

            HStack(spacing: 0) {
                // 左侧：卷轴目录
                VStack(alignment: .leading, spacing: 10) {
                    ForEach(Category.allCases) { c in
                        InkNavItem(
                            title: c.rawValue,
                            icon: c.icon,
                            isSelected: category == c
                        ) {
                            withAnimation(Folio.motion(reducedMotion)) { category = c }
                            AudioService.shared.playSFX(.uiTap)
                        }
                    }

                    Spacer()

                }
                .frame(width: 190)
                .padding(16)
                .background(
                    InkSideRail()
                )

                // 右侧：内容（宣纸卡片）
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        switch category {
                        case .graphics:
                            graphicsSection
                        case .audio:
                            audioSection
                        case .controls:
                            controlsSection
                        case .about:
                            aboutSection
                        }
                    }
                    .padding(18)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: 18, style: .continuous)
                    .stroke(Color.black.opacity(0.12), lineWidth: 1)
            )
        }
        .foregroundStyle(Color(hex: "1b1b1b"))
    }

    // MARK: - Sections

    private var graphicsSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            InkSectionHeader(title: "画面 · 观感")

            InkCard {
                InkPickerRow(
                    title: "画质预设",
                    subtitle: "调整风景细节与光影精度",
                    selection: $renderState.visualQualityTier
                ) {
                    ForEach(RenderState.VisualQualityTier.allCases) { tier in
                        Text(tier.title).tag(tier)
                    }
                }

                InkToggleRow(
                    title: "动态分辨率",
                    subtitle: "帧率优先，自动调节内部渲染比例",
                    isOn: Binding(
                        get: { renderState.dynamicResolutionEnabled },
                        set: { renderState.dynamicResolutionEnabled = $0 }
                    )
                )

                InkToggleRow(
                    title: "TAA（时间累积抗锯齿）",
                    subtitle: "更稳的画面，但可能略柔",
                    isOn: Binding(
                        get: { renderState.taaEnabled },
                        set: { renderState.taaEnabled = $0 }
                    )
                )

                InkToggleRow(
                    title: "SSAO（环境光遮蔽）",
                    subtitle: "增强贴地与空间感",
                    isOn: $renderState.ssaoEnabled
                )
            }

            InkSectionHeader(title: "调色 · 风格")

            InkCard {
                InkToggleRow(
                    title: "启用调色",
                    subtitle: "Tonemap + 白平衡 + LUT",
                    isOn: Binding(
                        get: { renderState.colorGradingPP.enabled },
                        set: { renderState.colorGradingPP.enabled = $0 }
                    )
                )

                Divider().opacity(0.15)

                InkPickerRow(
                    title: "Tonemap 曲线",
                    subtitle: "ACES / Hable",
                    selection: Binding(
                        get: { renderState.colorGradingPP.tonemapMode },
                        set: { renderState.colorGradingPP.tonemapMode = $0 }
                    )
                ) {
                    ForEach(RenderState.TonemapMode.allCases) { m in
                        Text(m.title).tag(m)
                    }
                }
                .disabled(!renderState.colorGradingPP.enabled)

                InkSliderRow(
                    title: "色温",
                    subtitle: "冷 ↔ 暖",
                    value: Binding(
                        get: { renderState.colorGradingPP.temperature },
                        set: { renderState.colorGradingPP.temperature = max(-1, min(1, $0)) }
                    ),
                    range: -1...1
                )
                .disabled(!renderState.colorGradingPP.enabled)

                InkSliderRow(
                    title: "色彩偏移",
                    subtitle: "洋红 ↔ 青绿",
                    value: Binding(
                        get: { renderState.colorGradingPP.tint },
                        set: { renderState.colorGradingPP.tint = max(-1, min(1, $0)) }
                    ),
                    range: -1...1
                )
                .disabled(!renderState.colorGradingPP.enabled)

                InkPickerRow(
                    title: "LUT 风格",
                    subtitle: "一键出片（可叠加对比/饱和）",
                    selection: Binding(
                        get: { renderState.colorGradingPP.lutMode },
                        set: { renderState.colorGradingPP.lutMode = $0 }
                    )
                ) {
                    ForEach(RenderState.ColorLUTMode.allCases) { m in
                        Text(m.title).tag(m)
                    }
                }
                .disabled(!renderState.colorGradingPP.enabled)

                InkSliderRow(
                    title: "LUT 强度",
                    subtitle: "淡墨 ↔ 浓墨",
                    value: Binding(
                        get: { renderState.colorGradingPP.lutStrength },
                        set: { renderState.colorGradingPP.lutStrength = max(0, min(1, $0)) }
                    ),
                    range: 0...1
                )
                .disabled(!renderState.colorGradingPP.enabled || renderState.colorGradingPP.lutMode == .none)

                Divider().opacity(0.15)

                InkButtonRow(title: "打开高级画面调参", subtitle: "雾效/遮挡/泛光/更多") {
                    NotificationCenter.default.post(
                        name: Notification.Name("DFC.OpenPanel"),
                        object: PanelType.renderTuning
                    )
                    AudioService.shared.playSFX(.uiTap)
                }
            }
        }
    }

    private var audioSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            InkSectionHeader(title: "音律 · 混音")

            InkCard {
                InkToggleRow(title: "静音", subtitle: "一键闭音", isOn: $audio.isMuted)
                InkToggleRow(title: "对白朗读", subtitle: audio.hasMandarinDialogue ? "角色普通话配音 · 合成语音" : "角色配音资源缺失",
                             isOn: $audio.spokenLinesEnabled).disabled(!audio.hasMandarinDialogue)
                InkToggleRow(title: "音量避让", subtitle: "受击与无双期间压低背景音", isOn: $audio.duckingEnabled)

                Divider().opacity(0.15)

                InkSliderRow(title: "主音量", subtitle: "Master", value: $audio.masterVolume, range: 0...1)
                InkSliderRow(title: "音效", subtitle: "SFX", value: $audio.sfxVolume, range: 0...1)
                InkSliderRow(title: "配乐", subtitle: "BGM", value: $audio.bgmVolume, range: 0...1)

                Divider().opacity(0.15)

                InkButtonRow(title: "试听 · 按键音", subtitle: "uiTap") {
                    AudioService.shared.playSFX(.uiTap)
                }
                InkButtonRow(title: "试听 · 受击音", subtitle: "hit") {
                    AudioService.shared.playSFX(.hit)
                }
            }
        }
    }

    private var characterStatus: String {
        switch renderState.character3DRuntimeAssetStatus {
        case .ready: "在场景中显示李清然的立体形象"
        case .unchecked: "正在检查角色资源"
        case .blocked(let reason): "角色资源未就绪 · " + reason
        }
    }

    private var controlsSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            InkSectionHeader(title: "操作 · 键位")

            InkCard {
                InkToggleRow(
                    title: "显示李清然",
                    subtitle: characterStatus,
                    isOn: Binding(
                        get: { renderState.use3DCharacter },
                        set: { renderState.set3DCharacterEnabled($0) }
                    )
                )

                Divider().opacity(0.15)

                InkKeyRow(key: "Esc", action: "行旅菜单与返回")
                InkKeyRow(key: "M", action: "行旅中打开山河图志")
                InkKeyRow(key: "↑ ↓ / ↵", action: "翻阅图志与菜单 / 确认")
                InkKeyRow(key: "WASD / 方向键", action: "移动")
                InkKeyRow(key: "Q / 鼠标中键", action: "行旅中镜头回到身后")
                InkKeyRow(key: "F / E", action: "平西镇街口交谈")
                InkKeyRow(key: "R", action: "章回中观察物件")
                InkKeyRow(key: "鼠标右键", action: "开篇中近看所指之处，再按返回原景")
                InkKeyRow(key: "C", action: "在开篇或图志中切换素模与材质")
                InkKeyRow(key: "Space", action: "无双")
                InkKeyRow(key: "J", action: "普攻（与 K 同按触发格挡）")
                InkKeyRow(key: "K", action: "跳跃（与 J 同按触发格挡）")
                InkKeyRow(key: "Shift", action: "演武时闪避")
                InkKeyRow(key: "滚轮 / 双指滚动", action: "近看时调整倍率，行旅中推拉视野")
                InkKeyRow(key: "移动鼠标", action: "转动视角")
                InkKeyRow(key: "按住 ⌘", action: "暂时放开鼠标指针，用来点按画面上的按钮")
                InkKeyRow(key: "U/I/O/L", action: "功法技能槽")
                InkKeyRow(key: ",", action: "行旅中打开设置")

            }
        }
    }

    private var aboutSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            InkSectionHeader(title: "关于 · 印记")

            InkCard {
                HStack(alignment: .top) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text("Divine-Favored Couple")
                            .font(.system(size: 18, weight: .semibold, design: .serif))
                        Text("国风渲染 · 宗门系统 · 战斗节奏")
                            .font(.caption)
                            .foregroundStyle(Color.black.opacity(0.6))
                    }
                    Spacer()
                    InkSealBadge(text: "内测")
                }

                Divider().opacity(0.15)

                InkButtonRow(title: "重置画面调色", subtitle: "回到默认（ACES）") {
                    AudioService.shared.playSFX(.reset)
                    renderState.colorGradingPP = RenderState.ColorGradingPostProcessState()
                }
            }
        }
    }
}

// MARK: - Ink UI Components (self-contained, no assets)

private struct InkScrollBackground: View {
    var body: some View {
        ZStack {
            LinearGradient(
                colors: [
                    Color(hex: "f5f0e6"),
                    Color(hex: "f1eadc"),
                    Color(hex: "ebe2d0")
                ],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            )

            // 墨韵云气（柔化大形）
            RoundedRectangle(cornerRadius: 22)
                .fill(
                    RadialGradient(
                        colors: [Color.black.opacity(0.10), .clear],
                        center: .topLeading,
                        startRadius: 10,
                        endRadius: 360
                    )
                )
                .blendMode(.multiply)
                .blur(radius: 18)
                .offset(x: -90, y: -120)

            RoundedRectangle(cornerRadius: 22)
                .fill(
                    RadialGradient(
                        colors: [Color(hex: "2f2b3a").opacity(0.10), .clear],
                        center: .bottomTrailing,
                        startRadius: 10,
                        endRadius: 420
                    )
                )
                .blendMode(.multiply)
                .blur(radius: 22)
                .offset(x: 120, y: 160)

            // 金线边（细）
            RoundedRectangle(cornerRadius: 18, style: .continuous)
                .stroke(Color(hex: "c7a86a").opacity(0.35), lineWidth: 1)
                .padding(1)
        }
    }
}

private struct InkSideRail: View {
    var body: some View {
        ZStack {
            LinearGradient(
                colors: [
                    Color(hex: "1f1b22").opacity(0.85),
                    Color(hex: "141117").opacity(0.92)
                ],
                startPoint: .top,
                endPoint: .bottom
            )
            .overlay(
                Rectangle()
                    .fill(Color(hex: "c7a86a").opacity(0.25))
                    .frame(width: 1),
                alignment: .trailing
            )
        }
    }
}

private struct InkNavItem: View {
    let title: String
    let icon: String
    let isSelected: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 10) {
                Image(systemName: icon)
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundStyle(isSelected ? Color(hex: "f5e5c5") : Color.white.opacity(0.6))
                Text(title)
                    .font(.system(size: 14, weight: .semibold, design: .serif))
                    .foregroundStyle(isSelected ? Color.white.opacity(0.95) : Color.white.opacity(0.7))
                Spacer()
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
            .background(
                ZStack {
                    if isSelected {
                        RoundedRectangle(cornerRadius: 12, style: .continuous)
                            .fill(Color.white.opacity(0.08))
                        RoundedRectangle(cornerRadius: 12, style: .continuous)
                            .stroke(Color(hex: "c7a86a").opacity(0.28), lineWidth: 1)
                    } else {
                        RoundedRectangle(cornerRadius: 12, style: .continuous)
                            .fill(Color.white.opacity(0.02))
                    }
                }
            )
        }
        .buttonStyle(.plain)
    }
}

private struct InkSectionHeader: View {
    let title: String
    var body: some View {
        HStack(spacing: 10) {
            Capsule()
                .fill(Color(hex: "1b1b1b").opacity(0.30))
                .frame(width: 10, height: 10)
            Text(title)
                .font(.system(size: 16, weight: .semibold, design: .serif))
            Spacer()
        }
    }
}

private struct InkCard<Content: View>: View {
    let content: Content
    init(@ViewBuilder content: () -> Content) { self.content = content() }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            content
        }
        .padding(14)
        .background(
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Color.white.opacity(0.55))
                .overlay(
                    RoundedRectangle(cornerRadius: 16, style: .continuous)
                        .stroke(Color.black.opacity(0.10), lineWidth: 1)
                )
        )
    }
}

private struct InkToggleRow: View {
    let title: String
    let subtitle: String?
    @Binding var isOn: Bool

    var body: some View {
        HStack(alignment: .top, spacing: 10) {
            VStack(alignment: .leading, spacing: 2) {
                Text(title)
                    .font(.system(size: 13, weight: .semibold, design: .serif))
                if let subtitle {
                    Text(subtitle)
                        .font(.caption)
                        .foregroundStyle(Color.black.opacity(0.55))
                }
            }
            Spacer()
            Toggle("", isOn: $isOn)
                .labelsHidden()
        }
    }
}

private struct InkSliderRow: View {
    let title: String
    let subtitle: String?
    @Binding var value: Float
    let range: ClosedRange<Float>

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(title)
                        .font(.system(size: 13, weight: .semibold, design: .serif))
                    if let subtitle {
                        Text(subtitle)
                            .font(.caption)
                            .foregroundStyle(Color.black.opacity(0.55))
                    }
                }
                Spacer()
                Text(String(format: "%.2f", value))
                    .font(.system(size: 11, design: .monospaced))
                    .foregroundStyle(Color.black.opacity(0.55))
            }
            Slider(value: $value, in: range)
        }
    }
}

private struct InkPickerRow<Selection: Hashable, Content: View>: View {
    let title: String
    let subtitle: String?
    @Binding var selection: Selection
    let content: Content

    init(
        title: String,
        subtitle: String?,
        selection: Binding<Selection>,
        @ViewBuilder content: () -> Content
    ) {
        self.title = title
        self.subtitle = subtitle
        self._selection = selection
        self.content = content()
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(title)
                        .font(.system(size: 13, weight: .semibold, design: .serif))
                    if let subtitle {
                        Text(subtitle)
                            .font(.caption)
                            .foregroundStyle(Color.black.opacity(0.55))
                    }
                }
                Spacer()
            }
            Picker("", selection: $selection) { content }
                .pickerStyle(.segmented)
        }
    }
}

private struct InkButtonRow: View {
    let title: String
    let subtitle: String?
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(title)
                        .font(.system(size: 13, weight: .semibold, design: .serif))
                    if let subtitle {
                        Text(subtitle)
                            .font(.caption)
                            .foregroundStyle(Color.black.opacity(0.55))
                    }
                }
                Spacer()
                Image(systemName: "chevron.right")
                    .font(.system(size: 12, weight: .semibold))
                    .foregroundStyle(Color.black.opacity(0.35))
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
            .background(
                RoundedRectangle(cornerRadius: 12, style: .continuous)
                    .fill(Color.white.opacity(0.35))
                    .overlay(
                        RoundedRectangle(cornerRadius: 12, style: .continuous)
                            .stroke(Color.black.opacity(0.08), lineWidth: 1)
                    )
            )
        }
        .buttonStyle(.plain)
    }
}

private struct InkKeyRow: View {
    let key: String
    let action: String
    var body: some View {
        HStack {
            Text(key)
                .font(.system(size: 11, design: .monospaced))
                .foregroundStyle(Color.black.opacity(0.65))
                .padding(.horizontal, 8)
                .padding(.vertical, 4)
                .background(
                    RoundedRectangle(cornerRadius: 8, style: .continuous)
                        .fill(Color.black.opacity(0.06))
                )
            Text(action)
                .font(.system(size: 13, weight: .semibold, design: .serif))
            Spacer()
        }
    }
}

private struct InkSealBadge: View {
    let text: String
    var body: some View {
        Text(text)
            .font(.system(size: 12, weight: .black, design: .serif))
            .foregroundStyle(Color.white.opacity(0.95))
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(
                RoundedRectangle(cornerRadius: 10, style: .continuous)
                    .fill(Color(hex: "a3232a"))
                    .overlay(
                        RoundedRectangle(cornerRadius: 10, style: .continuous)
                            .stroke(Color.white.opacity(0.25), lineWidth: 1)
                    )
            )
            .rotationEffect(.degrees(-6))
    }
}
