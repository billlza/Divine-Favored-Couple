import GameKernel
import Metal
import SwiftUI

struct CangyunJourneyView: View {
    /// The scene of the road the traveller is on, which a journey along the same road takes up again.
    let currentScene: CangyunRuntimeScene?
    @EnvironmentObject private var game: GameStateManager
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Binding var selection: Int
    let onBack: () -> Void
    let replay: (() -> Void)?
    let onEnter: (CangyunWalkRoute, CangyunRuntimeScene, CangyunWalkCheckpoint?) throws -> Void

    @State private var landscape: AtlasLandscape?
    @State private var displayedID: String?
    @State private var modelError: String?
    @State private var clay = false
    @State private var inspecting = false
    @State private var request: TravelRequest?
    @State private var error: String?
    @FocusState private var focused: Bool

    private struct TravelRequest: Identifiable {
        let id = UUID()
        let route: CangyunWalkRoute.ID
        let checkpoint: CangyunWalkCheckpoint?
    }

    private let stops = CangyunJourney.stops
    private var stop: CangyunJourney.Stop { stops[selection] }

    var body: some View {
        GeometryReader { geometry in
            let inset = max(32, min(geometry.size.width * 0.045, 70))
            let rail = min(310, geometry.size.width * 0.27)
            ZStack {
                Folio.deep.ignoresSafeArea()
                if displayedID == stop.id, let landscape {
                    AtlasLandscapeView(landscape: landscape, clay: clay)
                        .accessibilityLabel(stop.name + "，拖动环视，滚轮拉近，双击复位")
                } else if let modelError, displayedID == stop.id {
                    ContentUnavailableView("三维场景未能载入", systemImage: "cube", description: Text(modelError))
                } else {
                    ProgressView("载入三维场景…").tint(Folio.paper)
                }
                if inspecting {
                    VStack {
                        HStack {
                            Text(stop.name).font(Folio.title(21)).foregroundStyle(Folio.paper)
                            Spacer()
                            clayControl
                            FolioCommand(title: "返回图志", key: "空格") { inspecting = false }
                        }
                        .padding(16).background(Folio.deep.opacity(0.76))
                        Spacer()
                    }
                } else {
                    LinearGradient(stops: [
                        .init(color: Folio.deep.opacity(0.94), location: 0),
                        .init(color: Folio.deep.opacity(0.91), location: 0.25),
                        .init(color: Folio.deep.opacity(0.23), location: 0.49),
                        .init(color: .clear, location: 0.81)
                    ], startPoint: .leading, endPoint: .trailing).allowsHitTesting(false)
                    LinearGradient(stops: [
                        .init(color: Folio.deep.opacity(0.68), location: 0),
                        .init(color: .clear, location: 0.26),
                        .init(color: .black.opacity(0.02), location: 0.43),
                        .init(color: Folio.deep.opacity(0.94), location: 1)
                    ], startPoint: .top, endPoint: .bottom).allowsHitTesting(false)
                    VStack(spacing: 0) {
                        HStack {
                            FolioMasthead(section: "山河图志")
                            Spacer()
                            if let replay { FolioCommand(title: "重温出租屋", icon: "iphone", action: replay) }
                            FolioCommand(title: "返回", key: "Esc", action: onBack)
                        }
                        .padding(.vertical, 18)
                        Rectangle().fill(Folio.rule).frame(height: 1)
                        HStack(spacing: 0) {
                            index(width: rail)
                            Spacer(minLength: 28)
                            details
                                .frame(maxWidth: min(660, geometry.size.width * 0.57), maxHeight: .infinity, alignment: .bottomLeading)
                                .padding(.bottom, 30)
                        }
                        Rectangle().fill(Folio.rule).frame(height: 1)
                        HStack {
                            KeyLegend(key: "↑ ↓")
                            Text("翻阅地点").font(.caption)
                            Spacer()
                            Text("拖动环视 · 滚轮拉近").font(.caption)
                            clayControl
                            FolioCommand(title: "观景", key: "空格") { inspecting = true }
                            Spacer()
                            Text("第 \(selection + 1) 景 / 共 \(stops.count) 景").font(.caption.monospacedDigit())
                        }.foregroundStyle(Folio.mist).padding(.vertical, 16)
                    }
                    .padding(.horizontal, inset)
                    .padding(.top, 6)
                }
            }
        }
        .focusable().focusEffectDisabled().focused($focused)
        .onAppear { focused = true }
        .onKeyPress(keys: [.upArrow, .downArrow], phases: [.down, .repeat]) { press in
            guard request == nil else { return .handled }
            choose(selection + (press.key == .upArrow ? -1 : 1))
            return .handled
        }
        .onKeyPress("c") {
            guard request == nil else { return .handled }
            clay.toggle()
            return .handled
        }
        .onKeyPress(.space) {
            guard request == nil else { return .handled }
            inspecting.toggle()
            return .handled
        }
        .onKeyPress(keys: [.leftArrow, .rightArrow], phases: [.down, .repeat]) { press in
            if displayedID == stop.id {
                landscape?.orbit(horizontal: press.key == .leftArrow ? -16 : 16, vertical: 0)
            }
            return .handled
        }
        .task(id: stop.id) {
            let id = stop.id
            landscape = nil
            modelError = nil
            do {
                let loaded = try await AtlasLandscapeLoader.shared.load(id)
                try Task.checkCancellation()
                landscape = loaded
                displayedID = id
            } catch {
                guard !Task.isCancelled else { return }
                modelError = error.localizedDescription
                displayedID = id
            }
        }
        .task(id: request?.id) {
            guard let request else { return }
            await travel(request)
        }
    }

    private var clayControl: some View {
        FolioCommand(title: clay ? "恢复材质" : "查看素模", key: "C") { clay.toggle() }
    }

    private func index(width: CGFloat) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("苍云界行旅").font(Folio.title(32)).tracking(3).foregroundStyle(Folio.paper)
                .padding(.vertical, 13)
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(spacing: 3) {
                        ForEach(stops.indices, id: \.self) { i in
                            let item = stops[i], active = i == selection
                            Button {
                                choose(i)
                                focused = true
                            } label: {
                                HStack(spacing: 12) {
                                    Image(systemName: active ? "diamond.fill" : "diamond")
                                        .font(.system(size: 7)).foregroundStyle(active ? Folio.brass : Folio.mist.opacity(0.6))
                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(item.name).font(Folio.title(17))
                                        Text(item.chapter).font(.system(size: 11)).foregroundStyle(active ? Folio.brass : Folio.mist)
                                    }
                                    Spacer(minLength: 0)
                                    if item.walkingRoute != nil {
                                        Image(systemName: "figure.walk").font(.system(size: 13)).accessibilityLabel("可步行")
                                    }
                                }
                                .foregroundStyle(active ? Folio.paper : Folio.mist)
                                .padding(.horizontal, 12).frame(height: 53)
                                .background {
                                    if active {
                                        LinearGradient(colors: [Folio.brass.opacity(0.19), Folio.brass.opacity(0.025)], startPoint: .leading, endPoint: .trailing).allowsHitTesting(false)
                                            .overlay(alignment: .leading) { Rectangle().fill(Folio.brass).frame(width: 2) }
                                    }
                                }
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .accessibilityAddTraits(active ? .isSelected : [])
                            .id(i)
                        }
                    }
                }
                .scrollIndicators(.hidden)
                .onChange(of: selection) { _, value in
                    withAnimation(Folio.motion(reduced)) { proxy.scrollTo(value) }
                }
            }
        }
        .frame(width: width)
        .frame(maxHeight: .infinity, alignment: .top)
        .padding(.top, 13)
        .disabled(request != nil)
    }

    private var details: some View {
        VStack(alignment: .leading, spacing: 13) {
            HStack(spacing: 10) {
                Seal(text: stop.walkingRoute == nil ? "览" : "游")
                Text(stop.walkingRoute == nil ? "风物图录" : "可步行游历")
                    .font(.system(size: 12, weight: .medium)).tracking(2).foregroundStyle(Folio.brass)
            }
            Text(stop.name).font(Folio.title(42)).tracking(2).foregroundStyle(Folio.paper)
            Text(stop.summary).font(.system(size: 15)).lineSpacing(5).foregroundStyle(Folio.paper)
            Link(destination: stop.source) {
                Label(stop.chapter, systemImage: "book.pages")
                    .font(.caption).foregroundStyle(Folio.brass)
            }
            if let error { Text(error).font(.callout).foregroundStyle(Folio.warning).textSelection(.enabled) }
            if let route = stop.walkingRoute {
                HStack(spacing: 10) {
                    let saved = game.saveState.walkCheckpoint.flatMap { $0.route == route ? $0 : nil }
                    FolioCommand(title: request != nil ? "正在入境…" : (saved == nil ? "从树林步行进镇" : "从存处继续"),
                                 key: "↵", primary: true) {
                        request = TravelRequest(route: route, checkpoint: saved)
                    }
                    .keyboardShortcut(.defaultAction)
                    if saved != nil {
                        FolioCommand(title: "从树林步行进镇", icon: "figure.walk") {
                            request = TravelRequest(route: route, checkpoint: nil)
                        }
                    }
                }
                .padding(.top, 7).disabled(request != nil)
            }
        }
    }

    private func choose(_ index: Int) {
        guard stops.indices.contains(index), index != selection else { return }
        selection = index
        error = nil
    }

    @MainActor private func travel(_ trip: TravelRequest) async {
        defer { if request?.id == trip.id { request = nil } }
        error = nil
        do {
            let route = try CangyunWalkRoute.load(trip.route)
            let scene: CangyunRuntimeScene
            if let current = currentScene, current.route == trip.route {
                scene = current
            } else {
                scene = try await Self.loadScene(trip.route)
            }
            try Task.checkCancellation()
            try onEnter(route, scene, trip.checkpoint)
        } catch is CancellationError {
            return
        } catch {
            if !Task.isCancelled { self.error = error.localizedDescription }
        }
    }

    private nonisolated static func loadScene(_ route: CangyunWalkRoute.ID) async throws -> CangyunRuntimeScene {
        try Task.checkCancellation()
        guard let device = MTLCreateSystemDefaultDevice() else { throw CangyunRuntimeScene.LoadError.allocationFailed }
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        return try CangyunRuntimeScene.load(route, device: device, colorFormat: format)
    }
}
