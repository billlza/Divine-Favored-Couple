import SwiftUI

/// A drop touches the water once per cycle. Its clock is decorative only.
/// A skipped frame or a paused window never changes the underlying load.
struct InkRipple: Equatable {
    let drop: Double
    let spread: Double

    init(time: TimeInterval, still: Bool) {
        let cycles = time / 2.4
        let phase = still ? 0.52 : cycles - floor(cycles)
        drop = min(1, phase / 0.4)
        spread = max(0, (phase - 0.4) / 0.6)
    }
}

/// Only the small ink seal redraws while the scenery is being prepared.
/// Stop its display link for an inactive window or reduced motion.
struct JourneyActivity: View {
    let message: String
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.scenePhase) private var phase

    var body: some View {
        HStack(spacing: 13) {
            TimelineView(.animation(minimumInterval: 1.0 / 24, paused: still)) { tick in
                let ripple = InkRipple(time: tick.date.timeIntervalSinceReferenceDate, still: still)
                Canvas { context, size in
                    let center = CGPoint(x: size.width * 0.5, y: size.height * 0.70)
                    for layer in 0...2 {
                        let wave = ripple.spread + Double(layer) / 3
                        let age = wave - floor(wave)
                        let radius = 3 + (center.x - 4) * sqrt(age)
                        let height = radius * 0.28
                        let ring = CGRect(x: center.x - radius, y: center.y - height,
                                          width: radius * 2, height: height * 2)
                        context.stroke(Path(ellipseIn: ring), with: .color(Folio.brass.opacity(0.82 * (1 - age))),
                                       lineWidth: 0.95)
                    }
                    let y = 3 + (center.y - 3) * ripple.drop * ripple.drop
                    let bead = Path(ellipseIn: CGRect(x: center.x - 1.6, y: y - 2, width: 3.2, height: 4))
                    context.fill(bead, with: .color(Folio.paper.opacity(1 - ripple.spread)))
                }
            }
            .frame(width: 62, height: 34)
            .accessibilityHidden(true)
            Text(message).font(.system(size: 14, weight: .medium)).tracking(1.8)
                .foregroundStyle(Folio.paper)
        }
        .accessibilityElement(children: .combine)
    }

    private var still: Bool { reduced || phase != .active }
}

/// The lamp and its reflection share the coordinates of wanqing_rain.jpg.
/// Keep the painted scene stationary and relight just the pool and doorway.
/// The crop follows FolioArtwork's aspect-fill, anchored on the right.
struct WanqingLamplight: View {
    static let painting = CGSize(width: 1672, height: 941)
    private static let patch = CGRect(x: 1040, y: 390, width: 440, height: 400)
    private static let wick = CGPoint(x: 246, y: 138)
    @Environment(\.scenePhase) private var phase
    @Environment(\.accessibilityReduceMotion) private var reduced

    static func frame(in viewport: CGSize) -> CGRect {
        let scale = max(viewport.width / painting.width, viewport.height / painting.height)
        return CGRect(x: viewport.width - (painting.width - patch.minX) * scale,
                      y: viewport.height * 0.5 + (patch.minY - painting.height * 0.5) * scale,
                      width: patch.width * scale, height: patch.height * scale)
    }

    var body: some View {
        if !reduced, phase == .active {
            GeometryReader { geometry in
                let area = Self.frame(in: geometry.size)
                TimelineView(.animation(minimumInterval: 1.0 / 20)) { tick in
                    Canvas { context, size in
                        let t = tick.date.timeIntervalSinceReferenceDate
                        let flicker = 0.79 + 0.14 * sin(5.1 * t) + 0.07 * sin(11 * t)
                        context.scaleBy(x: size.width / Self.patch.width, y: size.height / Self.patch.height)
                        let glow = Gradient(colors: [Folio.brass.opacity(0.56 * flicker),
                                                     Folio.amber.opacity(0.18 * flicker), .clear])
                        context.fill(Path(CGRect(origin: .zero, size: Self.patch.size)),
                                     with: .radialGradient(glow, center: Self.wick, startRadius: 0, endRadius: 102))

                        // Rain only sparkles as it crosses the warm cone.
                        for i in 0..<25 {
                            let rank = Double(i)
                            let cycle = rank * 0.618 + t * (1.9 + 0.42 * sin(rank))
                            let y = 246 * (cycle - floor(cycle)) + 22
                            let x = 236 + 107 * sin(13.7 * rank) - 0.09 * (y - 130)
                            let falloff = max(0, 1 - hypot(x - Self.wick.x, y - Self.wick.y) / 108)
                            var line = Path()
                            line.move(to: CGPoint(x: x, y: y))
                            line.addLine(to: CGPoint(x: x - 1.2, y: y + 13))
                            context.stroke(line, with: .color(Folio.paper.opacity(falloff * 0.56)), lineWidth: 1.2)
                        }
                        for i in 0..<13 {
                            let rank = Double(i)
                            let crest = 0.5 + 0.5 * sin(4.1 * t + rank * 2.1)
                            let x = 235 + 13 * sin(2.1 * t + rank * 1.7)
                            let y = 304 + 4.4 * rank
                            let radius = 3 + 14 * crest
                            let dash = CGRect(x: x - radius, y: y, width: 2 * radius, height: 1.9)
                            context.fill(Path(ellipseIn: dash), with: .color(Folio.brass.opacity(0.67 * flicker * crest)))
                        }
                    }
                }
                .frame(width: area.width, height: area.height)
                .position(x: area.midX, y: area.midY)
            }
            .clipped()
            .blendMode(.screen)
            .accessibilityHidden(true)
        }
    }
}

/// The same painted folio opens a saved journey and its chapter. A portrait
/// card or pause menu already has a title, so only show the art behind it.
struct JourneyLoadingView: View {
    var stage: RainStageSet?
    var preparation: RainStagePreparation?
    var backdrop = false

    private var artwork: String {
        switch stage {
        case .rental: "chapter_window"
        case .landing: "chapter_amulet"
        case .hut, .flute, nil: "wanqing_rain"
        }
    }

    private var message: String {
        guard let stage else { return "正在读取旅程" }
        guard let preparation else { return "正在载入" + stage.location }
        return preparation.message
    }

    var body: some View {
        GeometryReader { geometry in
            ZStack(alignment: .leading) {
                FolioArtwork(name: artwork, fileExtension: "jpg", alignment: .trailing) {
                    if !backdrop && artwork == "wanqing_rain" { WanqingLamplight() }
                }
                LinearGradient(stops: [
                    .init(color: Folio.deep.opacity(0.88), location: 0),
                    .init(color: Folio.deep.opacity(0.63), location: 0.32),
                    .init(color: Folio.deep.opacity(0.06), location: 0.72)
                ], startPoint: .leading, endPoint: .trailing)
                if !backdrop {
                    let width = geometry.size.width
                    VStack(alignment: .leading, spacing: 21) {
                        HStack(spacing: 13) {
                            CangyunMark().frame(width: 38, height: 38)
                            Text(stage == nil ? "苍云界" : "天道眷侣")
                                .font(Folio.title(17)).tracking(4).foregroundStyle(Folio.brass)
                        }
                        HStack(alignment: .top, spacing: 10) {
                            Text(stage?.location ?? "天道眷侣")
                                .font(Folio.title(min(74, width * 0.052))).tracking(7)
                            if stage != nil { Seal(text: "序").padding(.top, 7).accessibilityHidden(true) }
                        }
                        .foregroundStyle(Folio.paper)
                        Rectangle().fill(LinearGradient(colors: [Folio.brass, Folio.rule, .clear],
                                                       startPoint: .leading, endPoint: .trailing))
                            .frame(width: min(390, width * 0.35), height: 1)
                        JourneyActivity(message: message)
                    }
                    .padding(.leading, width * 0.105)
                    .shadow(color: Folio.deep.opacity(0.42), radius: 8)
                }
            }
            .background(Folio.deep)
        }
        .allowsHitTesting(false)
        .accessibilityHidden(backdrop)
    }
}

/// Keep failures distinct from the loading curtain. Retrying is an explicit
/// new request, never an automatic loop over a damaged resource.
struct SceneLoadFailure: View {
    let reason: String
    let retry: () -> Void

    var body: some View {
        VStack(spacing: 12) {
            Label("场景未能载入", systemImage: "exclamationmark.circle")
                .foregroundStyle(Folio.warning).font(Folio.title(20))
            Text(reason).font(.callout).textSelection(.enabled).foregroundStyle(Folio.paper)
                .multilineTextAlignment(.center).lineLimit(4).help(reason)
            FolioCommand(title: "重新载入", icon: "arrow.clockwise", action: retry)
        }
        .padding(20)
        .frame(maxWidth: 390)
        .background(Folio.deep.opacity(0.93))
        .overlay { Rectangle().strokeBorder(Folio.rule) }
    }
}
