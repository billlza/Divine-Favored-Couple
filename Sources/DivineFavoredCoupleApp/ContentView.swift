import GameKernel
import SwiftUI

struct ContentView: View {
    @EnvironmentObject private var game: GameStateManager
    @Environment(\.scenePhase) private var scenePhase
    @Environment(\.accessibilityReduceMotion) private var reducedMotion
    @StateObject private var session = PlaySession(gamepads: GameControllerPads(), sounds: AudioService.shared)
    @State private var navigation = GameNavigation()
    @State private var selectedMenuRow = 0
    @State private var selectedStop = CangyunJourney.stops.firstIndex { $0.walkingRoute == .pingxi } ?? 0
    @State private var sectHallWing = SectHallWing.overview
    @State private var inspectingStory = false
    @State private var writingRentalChoice = false
    @State private var inspectingReplay = false
    /// How often the player has asked the street conversation for its next line.
    @State private var conversationAdvances = 0
    @State private var chapterInput: ChapterInput?
    @ObservedObject private var audio = AudioService.shared

    private var story: StoryChoice? { session.onTheRoad ? nil : game.activeStoryChoice }

    /// What play depends on of what is shown now.
    private var facts: PlayFacts { facts(showing: navigation) }

    var body: some View {
        let facts = facts
        ZStack {
            Folio.deep.ignoresSafeArea()
            if game.canPlay {
                GameSceneView(session: session, onNavigate: navigate,
                              showingPanel: Binding(get: { currentPanel }, set: { if let panel = $0 { open(.panel(panel)) } }),
                              chromeVisible: facts.sceneInFront, onJourney: { open(.journey) }, onMenu: { open(.menu) })
                    .allowsHitTesting(facts.sceneInFront)
                    .accessibilityHidden(!facts.sceneInFront)
                if facts.sceneInFront, let verb = interactionVerb {
                    VStack {
                        Spacer()
                        RoadPrompt(key: session.hud.interactionKey, verb: verb, action: interact)
                    }
                    .padding(.bottom, 66)
                }
                if case .rental = facts.story {
                    OpeningChapterView(progress: game.saveState.narrative, inspecting: $inspectingStory,
                                       active: navigation.current == nil, pause: { open(.menu) },
                                       finished: { open(.keepsake) }, commit: commitRentalAction)
                        .accessibilityHidden(navigation.current != nil)
                        .allowsHitTesting(navigation.current == nil)
                } else if let story, navigation.current == nil {
                    StoryChoiceOverlay(choice: story, openJourney: { open(.journey) })
                }
                if let page = navigation.current {
                    folio(page).transition(.opacity)
                }
            } else {
                PersistenceRecoveryView()
            }
        }
        .overlay(alignment: .top) {
            VStack(spacing: 6) {
                ForEach(session.hud.notices, id: \.self) { notice in
                    Text(notice).font(.callout).foregroundStyle(Folio.warning)
                        .padding(.horizontal, 14).padding(.vertical, 6)
                        .background(Folio.deep.opacity(0.82), in: Capsule())
                }
            }
            .padding(.top, 86).allowsHitTesting(false)
        }
        .tint(Folio.brass)
        .preferredColorScheme(.dark)
        .environmentObject(session.renderState)
        .environmentObject(audio)
        .onChange(of: facts, initial: true) { _, facts in session.facts = facts }
        .onChange(of: reducedMotion, initial: true) { _, reduced in
            session.systemReducesMotion = reduced
            // The router's targets keep a copy of this view, whose motion setting has just changed.
            connectRouter()
        }
        .onAppear(perform: connectSession)
        // The targets hold this view's own closures; letting go of them lets the view go.
        .onDisappear { session.router.targets = nil }
        .onChange(of: scenePhase) { _, phase in
            if phase != .active, let checkpoint = session.walkCheckpoint {
                Task { await game.saveWalkCheckpoint(checkpoint) }
            }
        }
        .onChange(of: game.canPlay, initial: true) { _, canPlay in
            if !canPlay {
                navigation.resume()
            } else if game.saveState.narrative.nextDecision == nil, navigation.current == nil, !session.onTheRoad {
                navigation.open(.journey)
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("DFC.DebugPresentStoryChoice")), perform: present)
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("DFC.PresentStoryChoice")), perform: present)
        .onReceive(NotificationCenter.default.publisher(for: Notification.Name("DFC.OpenPanel"))) { note in
            if let panel = note.object as? PanelType, game.canPlay {
                if panel == .sectHall { sectHallWing = .overview }
                open(.panel(panel))
            }
        }
    }

    private var currentPanel: PanelType? {
        if case .panel(let panel) = navigation.current { return panel }
        return nil
    }

    /// What play depends on of what is shown with `navigation`.
    private func facts(showing navigation: GameNavigation) -> PlayFacts {
        PlayFacts(canPlay: game.canPlay, page: navigation.current, committingChoice: game.isCommittingStoryChoice,
                  story: PlayFacts.story(showing: game.activeStoryChoice, writingRentalChoice: writingRentalChoice,
                                         onTheRoad: session.onTheRoad))
    }

    /// Hands the session where saves go, the player's preferences and the ways out of the scene.
    private func connectSession() {
        game.walkCheckpointProvider = { [weak session = session] in session?.walkCheckpoint }
        session.loadPreferences(from: .beside(game.saveURL))
        connectRouter()
    }

    private func connectRouter() {
        session.router.targets = LegacyActionRouter.Targets(
            state: session.renderState, game: game, allowsAtlas: { facts.allowsAtlas }, back: back,
            journey: toggleJourney, interact: interact, readingChapter: {
                if case .encounter = navigation.current { return true }
                return false
            }, chapterKey: { chapterInput = ChapterInput(action: $0) }, panel: { open(.panel($0)) },
            advanceConversation: { conversationAdvances += 1 }, pauseForLostController: pauseForLostController)
    }

    /// Opens the pause menu over play for a controller that went while the player was using it. A page already in front
    /// is left as it is.
    private func pauseForLostController() {
        guard navigation.current == nil else { return }
        open(.menu)
    }

    @ViewBuilder private func folio(_ page: GamePage) -> some View {
        switch page {
        case .rentalReplay:
            OpeningChapterView(progress: NarrativeProgress(), inspecting: $inspectingReplay, active: true,
                               pause: back, finished: back)
                .onDisappear { inspectingReplay = false }
        case .keepsake: KeepsakeView(close: back, browse: { open(.journey) })
        case .encounter(let prompt):
            let visit = navigation.visit
            let replay = session.availableReplay.map { plan in
                ChapterEncounterView.Replay(title: plan.title, playing: session.watchingReplay, start: {
                    guard navigation.visit == visit, navigation.current == .encounter(prompt) else { return }
                    session.startReplay()
                }, close: {
                    if navigation.visit == visit { session.closeReplay() }
                })
            }
            ChapterEncounterView(prompt: prompt, input: chapterInput, replay: replay, dismiss: {
                if navigation.visit == visit { back() }
            }, remember: { note in
                guard navigation.visit == visit, navigation.current == .encounter(.note(note)),
                      let current = session.walkCheckpoint else { throw CancellationError() }
                try await game.rememberJourneyNote(note, at: current)
                if navigation.visit == visit { back() }
            }, enter: { arrival in
                guard navigation.visit == visit, navigation.current == .encounter(prompt), game.canPlay,
                      case .onward(let next) = prompt, next.walkingRoute == arrival.route.id,
                      let index = CangyunJourney.stops.firstIndex(of: next) else { throw CancellationError() }
                try session.enterWorld(arrival.route, scene: arrival.scene, checkpoint: arrival.checkpoint)
                selectedStop = index
                resumeWorld()
            })
            .id(visit)
        case .streetConversation:
            StreetConversationView(advances: conversationAdvances, glance: { session.conversationGlance = $0 },
                                   onClose: back)
        case .menu:
            PauseMenu(onTheRoad: session.onTheRoad, selected: $selectedMenuRow, open: open, resume: back,
                      story: returnToStory)
        case .journey:
            let visit = navigation.visit
            CangyunJourneyView(currentScene: session.scene, selection: $selectedStop, onBack: back,
                               resumeRoad: {
                                   guard navigation.current == .journey, navigation.visit == visit,
                                         session.onTheRoad else { return }
                                   resumeWorld()
                               },
                               replay: game.saveState.narrative.isComplete ? { open(.rentalReplay) } : nil) { route, scene, checkpoint in
                // A cancelled page can still be on screen during its fade-out.
                guard navigation.current == .journey, navigation.visit == visit else { throw CancellationError() }
                try session.enterWorld(route, scene: scene, checkpoint: checkpoint)
                resumeWorld()
            }
            .id(visit)
        case .panel(let panel):
            PanelContainer(type: panel, sectHallWing: $sectHallWing, onClose: back)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Folio.deep.opacity(0.90))
                .id(panel)
        }
    }

    @MainActor private func commitRentalAction(_ action: RentalAction) async -> Bool {
        guard !writingRentalChoice, let decision = action.checkpoint,
              let choice = game.activeStoryChoice, choice.checkpoint == decision,
              let option = choice.options.first(where: { $0.firstImpression == action.impression })
        else { return false }
        // The domain retracts the choice while saving. Keep the physical scene mounted until disk commits.
        writingRentalChoice = true
        defer { writingRentalChoice = false }
        await game.selectStoryChoiceOption(option)
        return game.canPlay && game.saveState.narrative.decisions.last == decision
    }

    /// Shows `next`. Play hears of it at once, so that a hold starts before a page has faded in.
    private func show(_ next: GameNavigation) {
        session.facts = facts(showing: next)
        withAnimation(Folio.motion(reducedMotion)) { navigation = next }
    }

    private func open(_ page: GamePage) {
        guard game.canPlay, !game.isCommittingStoryChoice else { return }
        var next = navigation
        next.open(page)
        show(next)
        AudioService.shared.playSFX(.uiTap)
    }

    private func back() {
        guard !game.isCommittingStoryChoice else { return }
        if session.watchingReplay {
            session.closeReplay()
        } else if navigation.current == .rentalReplay && inspectingReplay {
            inspectingReplay = false
        } else if navigation.pages == [.keepsake], !session.onTheRoad {
            navigation.resume()
            open(.journey)
        } else if navigation.current != nil {
            var next = navigation
            next.back()
            show(next)
        } else if let story {
            if inspectingStory { inspectingStory = false }
            else if story.checkpoint != nil { open(.menu) }
            else if story.dismissLabel != nil { game.dismissStoryChoice() }
        } else {
            open(.menu)
        }
    }

    private var interactionVerb: String? {
        if session.hud.canTalkAtGate { return "与陈怀安交谈" }
        return session.hud.prompt?.verb
    }

    private func interact() {
        guard facts.sceneInFront else { return }
        if session.hud.canTalkAtGate {
            open(.streetConversation)
        } else if let prompt = session.hud.prompt {
            chapterInput = nil
            open(.encounter(prompt))
        }
    }

    private func toggleJourney() {
        if navigation.current == .journey { back() } else if facts.allowsAtlas { open(.journey) }
    }

    private func resumeWorld() {
        var next = navigation
        next.resume()
        show(next)
    }

    private func returnToStory() {
        if let checkpoint = session.leaveWorld() {
            Task { await game.saveWalkCheckpoint(checkpoint) }
        }
        if game.activeStoryChoice == nil { game.continueOpeningChapter() }
        resumeWorld()
    }

    private func navigate(_ hotspot: HotspotDestination) {
        switch hotspot {
        case .sectHall, .guardianAltar:
            sectHallWing = hotspot == .sectHall ? .overview : .guardians
            open(.panel(.sectHall))
        case .trainingGround, .scriptureLibrary: open(.panel(.skillEquip))
        case .augury, .starChart: open(.panel(.augury))
        case .dailyReward: open(.panel(.dailyTasks))
        }
    }

    private func present(_ note: Notification) {
        guard let choice = note.object as? StoryChoice, game.canPlay else { return }
        game.presentStoryChoice(choice)
        if !session.onTheRoad, game.activeStoryChoice?.id == choice.id { resumeWorld() }
    }
}
