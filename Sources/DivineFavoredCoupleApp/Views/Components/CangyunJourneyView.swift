import GameKernel
import Metal
import SwiftUI

/// The destination alone cannot identify an import. A reader may return to
/// the same drawing or retry it while a previous request is winding down.
struct AtlasPreview {
    enum Page {
        case reading
        case ready(AtlasLandscape)
        case failed(String)
    }

    private(set) var page: Page = .reading
    private(set) var ticket = UUID()

    mutating func turnPage() {
        ticket = UUID()
        page = .reading
    }

    mutating func finish(_ result: Result<AtlasLandscape, Error>, ticket: UUID) {
        guard ticket == self.ticket, case .reading = page else { return }
        switch result {
        case .success(let landscape): page = .ready(landscape)
        case .failure(let error): page = .failed(error.localizedDescription)
        }
    }
}

/// Opening the atlas pauses the live road. A persisted checkpoint can be
/// several minutes behind it, and restoring even an equal position would
/// rebuild the traveller, the camera and the wind animation.
enum RoadContinuation: Equatable {
    case resume, restore(CangyunWalkCheckpoint), start

    init(route: CangyunWalkRoute.ID, live: CangyunWalkRoute.ID?, saved: CangyunWalkCheckpoint?) {
        if live == route {
            self = .resume
        } else if let saved, saved.route == route {
            self = .restore(saved)
        } else {
            self = .start
        }
    }

    func label(for stop: CangyunJourney.Stop) -> String {
        switch self {
        case .resume: "原地继续行走"
        case .restore: "从存处继续"
        case .start: stop.departure
        }
    }
}

/// Both the chapter-end crossing and the atlas perform the same checked GPU
/// import. The previous visit stays live until the new placement is accepted.
struct WalkRequest: Identifiable {
    let id = UUID()
    let route: CangyunWalkRoute.ID
    let checkpoint: CangyunWalkCheckpoint?

    struct Arrival {
        let route: CangyunWalkRoute
        let scene: CangyunRuntimeScene
        let checkpoint: CangyunWalkCheckpoint?
    }

    @MainActor func load(current: CangyunRuntimeScene?) async throws -> Arrival {
        try Task.checkCancellation()
        let ground = try CangyunWalkRoute.load(route)
        if let checkpoint { _ = try ground.restore(checkpoint) }
        let scene: CangyunRuntimeScene
        if let current, current.route == route {
            scene = current
        } else {
            scene = try await AtlasLandscapeLoader.shared.walkingScene(route)
        }
        try Task.checkCancellation()
        return Arrival(route: ground, scene: scene, checkpoint: checkpoint)
    }
}

struct CangyunJourneyView: View {
    /// The scene of the road the traveller is on, which a journey along the same road takes up again.
    let currentScene: CangyunRuntimeScene?
    @EnvironmentObject private var game: GameStateManager
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Binding var selection: Int
    let onBack: () -> Void
    let resumeRoad: () -> Void
    let replay: (() -> Void)?
    let onEnter: (CangyunWalkRoute, CangyunRuntimeScene, CangyunWalkCheckpoint?) throws -> Void

    @State private var preview = AtlasPreview()
    @State private var clay = false
    @State private var inspecting = false
    @State private var searching = false
    @State private var searchText = ""
    @State private var request: WalkRequest?
    @State private var error: String?
    @FocusState private var focused: Bool

    private let stops = CangyunJourney.stops
    private var stop: CangyunJourney.Stop { stops[selection] }

    var body: some View {
        GeometryReader { geometry in
            let inset = max(32, min(geometry.size.width * 0.045, 70))
            let rail = min(310, geometry.size.width * 0.27)
            ZStack {
                Folio.deep.ignoresSafeArea()
                if case .ready(let landscape) = preview.page {
                    AtlasLandscapeView(landscape: landscape, clay: clay)
                        .accessibilityLabel(stop.name + "，拖动环视，滚轮拉近，双击复位")
                        .transition(.opacity)
                } else {
                    JourneyLoadingView(backdrop: true)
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
                                .disabled(request != nil)
                            Spacer()
                            Text("第 \(selection + 1) 景 / 共 \(stops.count) 景").font(.caption.monospacedDigit())
                        }.foregroundStyle(Folio.mist).padding(.vertical, 16)
                    }
                    .padding(.horizontal, inset)
                    .padding(.top, 6)
                }
                if request == nil {
                    // Keep the index, back button and source notes usable during a read.
                    previewStatus.position(x: (geometry.size.width + (inspecting ? 0 : rail)) * 0.5,
                                           y: geometry.size.height * (inspecting ? 0.5 : 0.32))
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
            if request == nil, case .ready(let landscape) = preview.page {
                landscape.orbit(horizontal: press.key == .leftArrow ? -16 : 16, vertical: 0)
            }
            return .handled
        }
        .sheet(isPresented: $searching, onDismiss: { focused = true }) {
            JourneyFinder(current: stop, select: { target in
                if let index = stops.firstIndex(where: { $0.id == target.id }) { choose(index) }
            }, query: $searchText)
        }
        .task(id: preview.ticket) { [ticket = preview.ticket, id = stop.id] in
            guard case .reading = preview.page else { return }
            do {
                let loaded = try await AtlasLandscapeLoader.shared.load(id)
                try Task.checkCancellation()
                withAnimation(Folio.motion(reduced)) {
                    preview.finish(.success(loaded), ticket: ticket)
                }
            } catch {
                guard !Task.isCancelled else { return }
                preview.finish(.failure(error), ticket: ticket)
            }
        }
        .task(id: request?.id) {
            guard let request else { return }
            await travel(request)
        }
    }

    @ViewBuilder private var previewStatus: some View {
        switch preview.page {
        case .reading:
            JourneyActivity(message: "正在展开图卷")
                .padding(.vertical, 10).padding(.horizontal, 18)
                .background(Folio.deep.opacity(0.74))
                .allowsHitTesting(false)
        case .failed(let reason):
            SceneLoadFailure(reason: reason) { preview.turnPage() }
        case .ready:
            EmptyView()
        }
    }

    private var clayControl: some View {
        FolioCommand(title: clay ? "恢复材质" : "查看素模", key: "C") { clay.toggle() }
    }

    private func index(width: CGFloat) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("山河行旅").font(Folio.title(32)).tracking(3).foregroundStyle(Folio.paper)
                .padding(.top, 9)
            FolioCommand(title: "按章寻景", key: "⌘F", icon: "magnifyingglass") { searching = true }
                .keyboardShortcut("f", modifiers: .command)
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
                                        Text(item.name).font(Folio.title(17)).lineLimit(1).minimumScaleFactor(0.78)
                                        Text(item.chapter).font(.system(size: 11)).foregroundStyle(active ? Folio.brass : Folio.mist)
                                    }
                                    Spacer(minLength: 0)
                                    Image(systemName: item.walkingRoute.isObserver ? "eye" : "figure.walk")
                                        .font(.system(size: 13)).accessibilityLabel(item.perspective)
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
                .onAppear { proxy.scrollTo(selection, anchor: .center) }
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
                Seal(text: stop.walkingRoute.isObserver ? "观" : "游")
                Text(stop.perspective)
                    .font(.system(size: 12, weight: .medium)).tracking(2).foregroundStyle(Folio.brass)
                if stop.walkingRoute != .pingxi {
                    JourneyNotebook(route: stop.walkingRoute, record: game.saveState.interactions)
                        .id(stop.id).disabled(request != nil)
                }
            }
            Text(stop.name).font(Folio.title(42)).tracking(2).foregroundStyle(Folio.paper)
                .lineLimit(1).minimumScaleFactor(0.64)
            Text(stop.summary).font(.system(size: 15)).lineSpacing(5).foregroundStyle(Folio.paper)
            JourneySources(stop: stop)
            if let error { Text(error).font(.callout).foregroundStyle(Folio.warning).textSelection(.enabled) }
            let route = stop.walkingRoute
            HStack(spacing: 10) {
                let continuation = RoadContinuation(route: route, live: currentScene?.route,
                                                    saved: game.saveState.walkCheckpoint)
                if request != nil {
                    JourneyActivity(message: "正在准备步行场景")
                    FolioCommand(title: "取消入境") { request = nil }
                } else {
                    FolioCommand(title: continuation.label(for: stop), key: "↵", primary: true) {
                        switch continuation {
                        case .resume: resumeRoad()
                        case .restore(let saved): request = WalkRequest(route: route, checkpoint: saved)
                        case .start: request = WalkRequest(route: route, checkpoint: nil)
                        }
                    }
                    .keyboardShortcut(.defaultAction)
                    if continuation != .start {
                        FolioCommand(title: "回到起点", icon: "figure.walk") {
                            request = WalkRequest(route: route, checkpoint: nil)
                        }
                    }
                }
            }
            .padding(.top, 7)
        }
    }

    private func choose(_ index: Int) {
        guard stops.indices.contains(index), index != selection else { return }
        selection = index
        preview.turnPage()
        error = nil
    }

    @MainActor private func travel(_ trip: WalkRequest) async {
        defer { if request?.id == trip.id { request = nil } }
        error = nil
        do {
            let arrival = try await trip.load(current: currentScene)
            guard request?.id == trip.id else { return }
            try onEnter(arrival.route, arrival.scene, arrival.checkpoint)
        } catch {
            guard !Task.isCancelled, request?.id == trip.id else { return }
            self.error = error.localizedDescription
        }
    }
}

/// The GPU upload itself cannot be interrupted. Serialize it with atlas imports
/// so repeated cancellations never queue several live copies of the terrain.
private extension AtlasLandscapeLoader {
    func walkingScene(_ route: CangyunWalkRoute.ID) throws -> sending CangyunRuntimeScene {
        try Task.checkCancellation()
        guard let device = MTLCreateSystemDefaultDevice() else { throw CangyunRuntimeScene.LoadError.allocationFailed }
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        let scene = try CangyunRuntimeScene.load(route, device: device, colorFormat: format)
        try Task.checkCancellation()
        return scene
    }
}
