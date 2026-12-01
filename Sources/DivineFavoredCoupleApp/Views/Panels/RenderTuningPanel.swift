import SwiftUI
import GameKernel

/// 画面调参面板：Fog / Occlusion / Bloom（实时生效）
struct RenderTuningPanel: View {
    @EnvironmentObject var renderState: RenderState
    let onClose: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    packSection
                    qualitySection
                    fogSection
                    occlusionSection
                    bloomSection
                    colorGradingSection
                }
                .padding(16)
            }

            HStack {
                Spacer()
                Button("关闭", action: onClose)
                    .buttonStyle(.borderedProminent)
            }
            .padding(12)
            .background(Color.black.opacity(0.2))
        }
        .foregroundColor(.white)
    }

    private var packSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Scene Pack")
                .font(.headline)

            Toggle("启用 3D 主角（WASD/方向键移动）", isOn: Binding(
                get: { renderState.use3DCharacter },
                set: { renderState.set3DCharacterEnabled($0) }
            ))

            Text(renderState.character3DRuntimeAssetStatus.message)
                .font(.caption)
                .foregroundColor(renderState.character3DRuntimeAssetStatus.isReady ? .green : .orange)

            Toggle("热加载（监听 scene.json 修改）", isOn: Binding(
                get: { renderState.hotReloadEnabled },
                set: { renderState.setHotReloadEnabled($0) }
            ))

            // Debug: Story choice prompts (Chapter 20-24 conversion)
            VStack(alignment: .leading, spacing: 8) {
                Text("Story Prompts (Debug)")
                    .font(.subheadline)
                    .foregroundColor(.white.opacity(0.8))

                HStack(spacing: 10) {
                    Button("Ch20 遮掩天机") {
                        let c = StoryChoice(
                            id: "ch20_conceal",
                            title: "天地异象 · 诸修窥伺",
                            body: "李清然服丹引动天象，窥伺将至。你可遮掩、压劫，或硬扛因果。",
                            options: [
                                .init(
                                    id: "conceal_t",
                                    title: "以术遮天（T）",
                                    description: "以天机遮掩，立刻大幅降低窥伺。但天道记账，反噬随身。",
                                    cost: BranchCost(t: 1),
                                    backlashLayersDelta: 1,
                                    effects: [
                                        .setConcealment(seconds: 60),
                                        .showToast(message: "以术遮天：遮掩已起，反噬 +1 层")
                                    ]
                                ),
                                .init(
                                    id: "conceal_g",
                                    title: "以德压劫（G）",
                                    description: "以功德平账，降低窥伺热度，少惹因果。",
                                    cost: BranchCost(g: 120),
                                    backlashLayersDelta: 0,
                                    effects: [
                                        .addThreatLevel(delta: -1),
                                        .showToast(message: "以德压劫：窥伺已缓")
                                    ]
                                ),
                                .init(
                                    id: "conceal_free",
                                    title: "硬扛天机（0）",
                                    description: "不遮掩，承受窥伺。战斗更凶险，但也更有收获。",
                                    cost: BranchCost(),
                                    backlashLayersDelta: 0,
                                    effects: [
                                        .addThreatLevel(delta: 1),
                                        .showToast(message: "硬扛因果：窥伺将至")
                                    ]
                                )
                            ],
                            dismissLabel: nil
                        )
                        // Presented by ContentView overlay (EnvironmentObject is GameStateManager)
                        NotificationCenter.default.post(name: .init("DFC.DebugPresentStoryChoice"), object: c)
                    }
                    .buttonStyle(.bordered)

                    Button("Ch24 护法布阵") {
                        let c = StoryChoice(
                            id: "ch24_guard",
                            title: "丹田新生 · 护法布阵",
                            body: "新生丹田易招祸。你可亲布、借护道、或以天机代偿。",
                            options: [
                                .init(
                                    id: "guard_g",
                                    title: "亲布·自备（G）",
                                    description: "请符师与跑腿置办，自行布阵，玩法更自由。",
                                    cost: BranchCost(g: 60),
                                    backlashLayersDelta: 0,
                                    effects: [
                                        .showToast(message: "亲布护法：阵势已成")
                                    ]
                                ),
                                .init(
                                    id: "guard_reserve",
                                    title: "宗门护法（护道）",
                                    description: "借宗门护道之力，稳妥护持，不惹反噬。",
                                    cost: BranchCost(reserve: 1),
                                    backlashLayersDelta: 0,
                                    effects: [
                                        .showToast(message: "宗门护法：护道已起")
                                    ]
                                ),
                                .init(
                                    id: "guard_t",
                                    title: "天机代偿（T）",
                                    description: "一键布置标准护法阵，并含一次救场。但逆天者，反噬记账。",
                                    cost: BranchCost(t: 1),
                                    backlashLayersDelta: 1,
                                    effects: [
                                        .showToast(message: "天机代偿：护法已启，反噬 +1 层")
                                    ]
                                )
                            ],
                            dismissLabel: nil
                        )
                        NotificationCenter.default.post(name: .init("DFC.DebugPresentStoryChoice"), object: c)
                    }
                    .buttonStyle(.bordered)
                }

                Text("提示：这是调参面板里的调试入口，正式剧情会由章节脚本触发。")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.55))
            }
            .padding(10)
            .background(Color.white.opacity(0.04))
            .cornerRadius(12)

            HStack(spacing: 12) {
                Button("立即 Reload Scene Pack") {
                    renderState.reloadScenePackNow()
                }
                .buttonStyle(.bordered)

                Spacer()

                if let t = renderState.lastPackReloadTime {
                    Text("Last: \(t.formatted(date: .omitted, time: .standard))")
                        .font(.caption)
                        .foregroundColor(.white.opacity(0.6))
                }
            }

            if !renderState.lastPackWarnings.isEmpty {
                VStack(alignment: .leading, spacing: 6) {
                    Text("Warnings")
                        .font(.subheadline)
                        .foregroundColor(.yellow)
                    ForEach(renderState.lastPackWarnings.prefix(6), id: \.self) { w in
                        Text("• \(w)")
                            .font(.caption)
                            .foregroundColor(.white.opacity(0.7))
                    }
                }
            }

            HStack(spacing: 12) {
                Button("重置主角位置") {
                    renderState.characterState.position = .zero
                    renderState.character3DPosition = SIMD3<Float>(0, 0, 0)
                    renderState.character3DYawRadians = 0
                }
                .buttonStyle(.bordered)
                Spacer()
            }
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private var qualitySection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Quality (AAA Visual)")
                .font(.headline)

            Picker("预设档位", selection: $renderState.visualQualityTier) {
                ForEach(RenderState.VisualQualityTier.allCases) { tier in
                    Text(tier.title).tag(tier)
                }
            }
            .pickerStyle(.segmented)

            Toggle("动态分辨率（自动调整渲染比例）", isOn: Binding(
                get: { renderState.dynamicResolutionEnabled },
                set: { renderState.dynamicResolutionEnabled = $0 }
            ))

            HStack {
                Text("静态渲染比例: \(renderState.renderScalePermille / 10)%")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.75))
                Spacer()
            }

            Slider(
                value: Binding(
                    get: { Double(renderState.renderScalePermille) },
                    set: { renderState.renderScalePermille = Int32($0) }
                ),
                in: 600...1000,
                step: 10
            )
            .disabled(renderState.dynamicResolutionEnabled)

            Toggle("TAA（时间累积抗锯齿）", isOn: Binding(
                get: { renderState.taaEnabled },
                set: { renderState.taaEnabled = $0 }
            ))

            HStack {
                Text("TAA 反馈: \(renderState.taaFeedbackPermille / 10)%")
                    .font(.caption)
                    .foregroundColor(.white.opacity(0.75))
                Spacer()
            }
            Slider(
                value: Binding(
                    get: { Double(renderState.taaFeedbackPermille) },
                    set: { renderState.taaFeedbackPermille = Int32($0) }
                ),
                in: 700...970,
                step: 5
            )
            .disabled(!renderState.taaEnabled)

            Divider().opacity(0.2)

            Toggle("SSAO（环境光遮蔽）", isOn: $renderState.ssaoEnabled)
            sliderRow("SSAO Strength", value: Binding(
                get: { renderState.ssaoStrength },
                set: { renderState.ssaoStrength = max(0.0, min(1.5, $0)) }
            ), range: 0...1.5)
            .disabled(!renderState.ssaoEnabled)

            sliderRow("SSAO Radius (px)", value: Binding(
                get: { renderState.ssaoRadiusPx },
                set: { renderState.ssaoRadiusPx = max(0.25, min(4.0, $0)) }
            ), range: 0.25...4.0)
            .disabled(!renderState.ssaoEnabled)

            sliderRow("Shadow Strength", value: Binding(
                get: { renderState.shadowStrength },
                set: { renderState.shadowStrength = max(0.0, min(1.0, $0)) }
            ), range: 0...1.0)
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private var fogSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Fog")
                .font(.headline)

            sliderRow("Density", value: Binding(
                get: { Float(renderState.fogState.densityPermille) / 1000.0 },
                set: { renderState.fogState.densityPermille = Int32(max(0, min(1000, Int($0 * 1000)))) }
            ), range: 0...1)

            sliderRow("Depth Start", value: Binding(
                get: { renderState.fogState.depthStart },
                set: { renderState.fogState.depthStart = max(0.0, min(1.0, $0)) }
            ), range: 0...1)

            sliderRow("Depth End", value: Binding(
                get: { renderState.fogState.depthEnd },
                set: { renderState.fogState.depthEnd = max(0.0, min(1.0, $0)) }
            ), range: 0...1)

            sliderRow("Noise Scale", value: Binding(
                get: { renderState.fogPP.noiseScale },
                set: { renderState.fogPP.noiseScale = max(0.25, min(16.0, $0)) }
            ), range: 0.25...16)

            sliderRow("Noise Speed", value: Binding(
                get: { renderState.fogPP.noiseSpeed },
                set: { renderState.fogPP.noiseSpeed = max(0.0, min(3.0, $0)) }
            ), range: 0...3)

            sliderRow("Multiplier", value: Binding(
                get: { renderState.fogPP.multiplier },
                set: { renderState.fogPP.multiplier = max(0.0, min(2.5, $0)) }
            ), range: 0...2.5)
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private var occlusionSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Occlusion Mask (God Rays)")
                .font(.headline)

            Toggle("Enabled", isOn: Binding(
                get: { renderState.occlusionPP.enabled },
                set: { renderState.occlusionPP.enabled = $0 }
            ))

            sliderRow("Threshold", value: Binding(
                get: { renderState.occlusionPP.threshold },
                set: { renderState.occlusionPP.threshold = max(0.0, min(1.0, $0)) }
            ), range: 0...1)

            sliderRow("Knee", value: Binding(
                get: { renderState.occlusionPP.knee },
                set: { renderState.occlusionPP.knee = max(0.0001, min(1.0, $0)) }
            ), range: 0.0001...1)

            sliderRow("Intensity", value: Binding(
                get: { renderState.occlusionPP.intensity },
                set: { renderState.occlusionPP.intensity = max(0.0, min(4.0, $0)) }
            ), range: 0...4)
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private var bloomSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Bloom")
                .font(.headline)

            Toggle("Enabled", isOn: Binding(
                get: { renderState.bloomPP.enabled },
                set: { renderState.bloomPP.enabled = $0 }
            ))

            sliderRow("Threshold", value: Binding(
                get: { renderState.bloomPP.threshold },
                set: { renderState.bloomPP.threshold = max(0.0, min(1.0, $0)) }
            ), range: 0...1)

            sliderRow("Knee", value: Binding(
                get: { renderState.bloomPP.knee },
                set: { renderState.bloomPP.knee = max(0.0001, min(1.0, $0)) }
            ), range: 0.0001...1)

            sliderRow("Intensity", value: Binding(
                get: { renderState.bloomPP.intensity },
                set: { renderState.bloomPP.intensity = max(0.0, min(2.5, $0)) }
            ), range: 0...2.5)
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private var colorGradingSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Tonemap + Color Grading")
                .font(.headline)

            Toggle("Enabled", isOn: Binding(
                get: { renderState.colorGradingPP.enabled },
                set: { renderState.colorGradingPP.enabled = $0 }
            ))

            Picker("Tonemap", selection: Binding(
                get: { renderState.colorGradingPP.tonemapMode },
                set: { renderState.colorGradingPP.tonemapMode = $0 }
            )) {
                ForEach(RenderState.TonemapMode.allCases) { mode in
                    Text(mode.title).tag(mode)
                }
            }
            .pickerStyle(.segmented)
            .disabled(!renderState.colorGradingPP.enabled)

            Divider().opacity(0.2)

            sliderRow("Temperature (Cool ↔ Warm)", value: Binding(
                get: { renderState.colorGradingPP.temperature },
                set: { renderState.colorGradingPP.temperature = max(-1.0, min(1.0, $0)) }
            ), range: -1.0...1.0)
            .disabled(!renderState.colorGradingPP.enabled)

            sliderRow("Tint (Magenta ↔ Green)", value: Binding(
                get: { renderState.colorGradingPP.tint },
                set: { renderState.colorGradingPP.tint = max(-1.0, min(1.0, $0)) }
            ), range: -1.0...1.0)
            .disabled(!renderState.colorGradingPP.enabled)

            Divider().opacity(0.2)

            Picker("LUT Look", selection: Binding(
                get: { renderState.colorGradingPP.lutMode },
                set: { renderState.colorGradingPP.lutMode = $0 }
            )) {
                ForEach(RenderState.ColorLUTMode.allCases) { mode in
                    Text(mode.title).tag(mode)
                }
            }
            .pickerStyle(.segmented)
            .disabled(!renderState.colorGradingPP.enabled)

            sliderRow("LUT Strength", value: Binding(
                get: { renderState.colorGradingPP.lutStrength },
                set: { renderState.colorGradingPP.lutStrength = max(0.0, min(1.0, $0)) }
            ), range: 0.0...1.0)
            .disabled(!renderState.colorGradingPP.enabled || renderState.colorGradingPP.lutMode == .none)

            sliderRow("Exposure", value: Binding(
                get: { renderState.colorGradingPP.exposure },
                set: { renderState.colorGradingPP.exposure = max(0.25, min(2.5, $0)) }
            ), range: 0.25...2.5)
            .disabled(!renderState.colorGradingPP.enabled)

            sliderRow("Contrast", value: Binding(
                get: { renderState.colorGradingPP.contrast },
                set: { renderState.colorGradingPP.contrast = max(0.5, min(1.8, $0)) }
            ), range: 0.5...1.8)
            .disabled(!renderState.colorGradingPP.enabled)

            sliderRow("Saturation", value: Binding(
                get: { renderState.colorGradingPP.saturation },
                set: { renderState.colorGradingPP.saturation = max(0.0, min(2.0, $0)) }
            ), range: 0.0...2.0)
            .disabled(!renderState.colorGradingPP.enabled)
        }
        .padding(12)
        .background(Color.white.opacity(0.06))
        .cornerRadius(12)
    }

    private func sliderRow(_ name: String, value: Binding<Float>, range: ClosedRange<Float>) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(name)
                    .font(.subheadline)
                Spacer()
                Text(String(format: "%.3f", value.wrappedValue))
                    .font(.system(size: 11, design: .monospaced))
                    .foregroundColor(.white.opacity(0.65))
            }
            Slider(value: value, in: range)
        }
    }
}
