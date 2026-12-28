import Combine
import GameKernel
import simd

/// The game's one frame function, and the only writer of the state of play.
///
/// The play host calls `runFrame` once per display frame. A frame reads the window's standing and the player's
/// input, moves the road or the arena on, keeps the world around them alive, publishes what the heads-up display
/// shows, and says what to draw, if anything. The interface tells the session what it shows through `facts`.
@MainActor
final class PlaySession: ObservableObject {
    /// One walk along a road.
    struct WorldVisit {
        fileprivate(set) var stage: WorldStage
        let scene: CangyunRuntimeScene
        /// What stopped the walk. From then on the road holds and shows where it stopped.
        fileprivate(set) var fault: PlayFault?
    }

    /// What one frame shows of the road or the arena.
    private struct Shot {
        let figure: WorldFrame.Figure
        let camera: CameraPose
        let projection: CameraProjection
        let scene: CangyunRuntimeScene?
        let godRays: RenderState.GodRayRenderState
    }

    let renderState = RenderState()
    /// The pointer calls for the window the play host binds it to.
    let windowPointer = WindowPointerSystem()
    let hub: InputHub
    /// Carries a frame's exits to the interface and its actions to the arena, until both read frames themselves.
    let router = LegacyActionRouter()
    /// The controller, read once by every frame. Unlike the window's keyboard and mouse it belongs to no window, and
    /// what it holds and whether it has gone must outlast any one host.
    private let pads: GamepadSource
    /// Ground contacts and scene actions use the same presentation clock.
    private let sounds: any WalkSoundSink
    @Published private(set) var hud = PlayHUD()

    /// Publish the transition, not each frame of a replay.
    private final class Playback {
        let plan: ChapterReplay
        var performance: ChapterPerformance

        init(_ plan: ChapterReplay) {
            self.plan = plan
            self.performance = ChapterPerformance(route: plan.route)
        }
    }
    @Published private var replay: Playback?
    var watchingReplay: Bool { replay != nil }

    var availableReplay: ChapterReplay? {
        guard !settings.reduceMotion, facts.canPlay,
              case .encounter(.note(let note)) = facts.page,
              let visit, visit.fault == nil, visit.stage.guide.prompt == .note(note),
              let plan = visit.scene.replays.first(where: { $0.route == note.route && $0.noteID == note.id.rawValue })
        else { return nil }
        return plan
    }

    @discardableResult
    func startReplay() -> Bool {
        guard let plan = availableReplay else { return false }
        replay = Playback(plan)
        needsPresentation = true
        return true
    }

    func closeReplay() {
        if replay != nil {
            replay = nil
            needsPresentation = true
        }
    }

    /// The state of play as of the latest facts and the host's standing.
    private(set) var mode = PlayModeMachine()
    private(set) var visit: WorldVisit?
    /// The arena's camera, made by the first frame the arena is shown in.
    private(set) var arena: ArenaStage?
    private(set) var ambience = AmbienceClock()

    /// What the interface shows. A change holds or releases play at once.
    var facts = PlayFacts() {
        didSet {
            guard facts != oldValue else { return }
            if facts.page != oldValue.page || !facts.canPlay { closeReplay() }
            followPauseForControllerLoss()
            applyMode()
        }
    }
    /// Whether the system asks for less motion.
    var systemReducesMotion = false {
        didSet { if systemReducesMotion != oldValue { applySettings() } }
    }
    /// Where the traveller looks during a conversation, as the conversation directs: (yaw, pitch) in radians away from
    /// where she faces, a positive yaw to her right and a positive pitch up.
    var conversationGlance = SIMD2<Float>.zero

    private var host = PlayModeMachine.Host.inactive
    /// The play host that drives the frames.
    private weak var driver: AnyObject?
    private var arenaFault: CameraFault?
    private var drawFault: DrawFault?
    private var framesDrawn = 0
    private var needsPresentation = true
    private var preferencesFailure: PlayPreferencesStore.Failure?
    private var loadedPreferences = false
    /// The pause has been in front of the player since the controller they were using went.
    private var pausedForControllerLoss = false

    /// - Parameters:
    ///   - pointer: The pointer calls to use instead of the window's own, as tests do.
    ///   - gamepads: Where controllers are read from: the GameController framework, or a test's own.
    ///   - sounds: Ground contacts and chapter sound cues.
    init(pointer: (any PointerSystem)? = nil, gamepads: any GamepadSystem, sounds: any WalkSoundSink) {
        let hub = InputHub(pointer: PointerCapture(system: pointer ?? windowPointer))
        self.hub = hub
        pads = GamepadSource(hub: hub, system: gamepads)
        self.sounds = sounds
        hub.takesInMenus = { [router] in router.takesInMenus($0) }
        applyMode()
    }

    // MARK: - The road

    /// Whether the traveller is on the road rather than in the arena.
    var onTheRoad: Bool { visit != nil }

    /// Where the traveller stands on the road, in the form a save keeps; nil off the road.
    var walkCheckpoint: CangyunWalkCheckpoint? { visit?.stage.checkpoint }

    /// The scene the road is drawn in while the player is on it.
    var scene: CangyunRuntimeScene? { visit?.scene }

    /// Puts the traveller on `route`, drawn in `scene`, at `checkpoint` or at the route's spawn.
    ///
    /// - Throws: `RouteError.invalidLayout` when the scene belongs to another route, `RouteError.invalidCheckpoint`
    ///   when the checkpoint is off the route, and what the stage throws when she cannot be stood there.
    func enterWorld(_ route: CangyunWalkRoute, scene: CangyunRuntimeScene, checkpoint: CangyunWalkCheckpoint?) throws {
        guard scene.route == route.id else { throw CangyunWalkRoute.RouteError.invalidLayout(route.id) }
        let stage = try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(), settings: settings)
        closeReplay()
        visit = WorldVisit(stage: stage, scene: scene)
        needsPresentation = true
        applyMode()
    }

    /// Takes the traveller off the road and returns where she stood; nil when she was not on it.
    func leaveWorld() -> CangyunWalkCheckpoint? {
        guard let visit else { return nil }
        closeReplay()
        self.visit = nil
        needsPresentation = true
        applyMode()
        return visit.stage.checkpoint
    }

    // MARK: - The host

    /// Whether `host` may drive play. The first host to ask does until it is dismissed, or until it is gone;
    /// any other is refused meanwhile.
    func admits(_ host: AnyObject) -> Bool {
        if let driver { return driver === host }
        driver = host
        return true
    }

    /// Lets go of `host`, which drives play no more. Another host may then be admitted.
    func dismiss(_ host: AnyObject) {
        if driver === host { driver = nil }
    }

    /// Takes the window's standing. Keys, the pointer and the controller follow it at once; play follows it from the
    /// next frame.
    func synchroniseHost(_ focus: HostFocus) {
        host = focus.attended ? .active : .inactive
        hub.synchronise(with: focus)
    }

    /// Asks for the next frame to be drawn even while play is held, as after a change of the drawable's size.
    func requestPresentation() {
        needsPresentation = true
    }

    /// How drawing the latest frame went. A fault is told by the next frame and for as long as frames fail.
    func recordDraw(fault: DrawFault?) {
        drawFault = fault
    }

    /// Runs one display frame `interval` seconds after the previous one, with the window standing as `focus`.
    /// Returns what to draw, or nil when nothing is to be drawn.
    func runFrame(interval: Double, focus: HostFocus, aspect: Float = 1) -> WorldFrame? {
        synchroniseHost(focus)
        applyMode()
        // The controller is read against the standing just taken, and before the input is resolved, so what it does
        // counts in this frame; a pause it calls for holds this frame already.
        pads.poll()
        answerControllerLoss()
        // One state of play for the whole frame: an exit taken during it changes the input and the arena at once,
        // and the rest from the next frame.
        let machine = mode
        let directive = machine.directive
        let input = hub.advance(by: Float(interval))
        let elapsed = ambience.advance(by: interval, running: directive.ambienceRuns)
        let ambienceSeconds = Float(elapsed)
        let shot: Shot?
        if visit != nil {
            shot = walk(input, interval: interval, elapsed: elapsed, directive: directive)
        } else if machine.scene == .arena {
            shot = playArena(input, ambienceSeconds: ambienceSeconds, directive: directive, aspect: aspect)
        } else {
            router.route(input)
            renderState.update(dt: ambienceSeconds)
            shot = nil
        }
        renderState.updateCangyunScene(dt: ambienceSeconds)
        publishHUD()
        // What is hidden behind an opaque page is never drawn, not even when a picture was asked for.
        guard directive.ambienceRuns || (needsPresentation && machine.overlay != .opaque), let shot else { return nil }
        needsPresentation = false
        framesDrawn += 1
        return WorldFrame(
            ordinal: framesDrawn, interval: interval, ambienceSeconds: ambienceSeconds, ambienceTime: ambience.time,
            figure: shot.figure, camera: shot.camera, projection: shot.projection, scene: shot.scene,
            godRays: shot.godRays, reduceMotion: settings.reduceMotion, performance: replay?.performance ?? visit?.stage.performance)
    }

    // MARK: - Preferences and notices

    /// Reads the player's preferences once. A file that cannot be used leaves the defaults in force
    /// and the file untouched, and the next frame says so for as long as the game runs.
    func loadPreferences(from store: PlayPreferencesStore) {
        guard !loadedPreferences else { return }
        loadedPreferences = true
        do {
            hub.apply(try store.load())
            applySettings()
        } catch {
            preferencesFailure = error
        }
    }

    /// What the player is told for as long as a problem lasts.
    static func notices(preferences: PlayPreferencesStore.Failure?, pointer: PointerFailure?,
                        controller: ControllerLoss?) -> [String] {
        var notices: [String] = []
        if let preferences {
            notices.append("操作设置无法使用，已按默认按键运行，原文件未作改动（\(preferences)）")
        }
        if let pointer {
            let trouble = pointer.step.returnsPointer
                ? "鼠标指针没能交还系统，指针可能暂时看不见"
                : "系统没有交出鼠标指针，暂时不能用鼠标转动视角"
            notices.append("\(trouble)（\(pointer.step.rawValue) \(pointer.code)）")
        }
        if controller != nil {
            notices.append("手柄已断开，请重新连接手柄")
        }
        return notices
    }

    // MARK: - Inside a frame

    /// The player's choices for travel and the camera, with the system's wish where they defer to it.
    private var settings: PlaySettings {
        PlaySettings(accessibility: hub.preferences.accessibility, systemReducesMotion: systemReducesMotion)
    }

    private func applySettings() {
        if settings.reduceMotion { closeReplay() }
        visit?.stage.settings = settings
    }

    /// Makes the state of play from the facts, the road and the host, and hands it to the input and the arena.
    private func applyMode() {
        mode = facts.machine(onTheRoad: visit != nil, host: host)
        let directive = mode.directive
        hub.setContext(directive.inputContext)
        renderState.enterArenaPhase(visit != nil ? .hidden : directive.simulationRuns ? .live : .held)
    }

    /// Answers a controller that went while the player was using it. A controller in use again is the answer. Until
    /// then the heads-up display asks for it back, and play pauses once the player is at the window with the scene
    /// itself in front of them, as a page or a story in front holds play already: the interface is asked by every frame
    /// until the pause is up. Going back to play after the pause is an answer too.
    private func answerControllerLoss() {
        guard hub.controllerLoss != nil else { return }
        if hub.activeDevice == .gamepad {
            settleControllerLoss()
            return
        }
        if facts.canPlay, facts.sceneInFront, host == .active { router.pauseForLostController() }
        // The pause may have been up already when the controller went.
        followPauseForControllerLoss()
    }

    /// Once the pause has been in front of the player for a lost controller, going back to play answers the request,
    /// whichever page the player leaves for it: the pause, or the atlas opened from it to travel. A pause seen before
    /// the controller went, or before the game could no longer be played, is not the pause for it. The display says so
    /// from the next frame.
    private func followPauseForControllerLoss() {
        guard hub.controllerLoss != nil, facts.canPlay else {
            pausedForControllerLoss = false
            return
        }
        if facts.page == .menu {
            pausedForControllerLoss = true
        } else if facts.page == nil, pausedForControllerLoss {
            settleControllerLoss()
        }
    }

    private func settleControllerLoss() {
        hub.acknowledgeControllerLoss()
        pausedForControllerLoss = false
    }

    /// One frame of the road: the simulation and the feet that land in it, the exits, the weather, and the
    /// traveller's pose.
    private func walk(_ input: InputFrame, interval: Double, elapsed: Double, directive: PlayDirective) -> Shot? {
        let ambienceSeconds = Float(elapsed)
        guard var visit else { return nil }
        // In a conversation she looks where it directs her; otherwise ahead.
        visit.stage.glance = directive.inputContext == .dialogue ? conversationGlance : .zero
        let shown: PlayFrame
        do {
            let previous = visit.stage.performance
            shown = try visit.stage.advance(
                input, frameSeconds: interval, directive: visit.fault == nil ? directive : Self.holding(directive))
            for footstep in shown.footsteps {
                sounds.sound(footstep, on: visit.stage.ground)
            }
            for effect in visit.stage.performance.sounds(since: previous) { sounds.sound(effect) }
        } catch {
            // Nothing has changed: the road shows where it stopped, and holds from here on.
            visit.fault = error
            shown = visit.stage.shown
        }
        self.visit = visit
        router.route(input)
        renderState.update(dt: ambienceSeconds)
        if let replay {
            if availableReplay == nil {
                closeReplay()
            } else if directive.ambienceRuns, interval <= FixedStepClock.longestInterval {
                let previous = replay.performance
                replay.performance.advance(distance: replay.plan.startDistance, seconds: elapsed)
                for effect in replay.performance.sounds(since: previous) { sounds.sound(effect) }
            }
        }
        let figure = visit.stage.prepareCharacter(in: renderState, scene: visit.scene, time: ambience.time,
                                                  seconds: ambienceSeconds, playback: replay?.performance)
        var light = renderState.godRayState
        // The imported meshes carry their own lighting. Screen-space light sources
        // from the legacy parallax pack are expressed in that pack's camera.
        light.enabled = false
        let phase = (replay?.performance ?? visit.stage.performance).phase(reduceMotion: settings.reduceMotion)
        var camera = shown.camera
        if let inspection = visit.scene.inspection(
            page: facts.page, guide: visit.stage.guide, figure: figure, phase: phase
        ) {
            if let replay, let phase {
                camera = replay.plan.camera(at: phase.originAndAge.w, inspection: inspection)
            } else {
                camera = inspection
            }
        }
        return Shot(figure: figure, camera: camera, projection: .outdoor, scene: visit.scene, godRays: light)
    }

    /// One frame of the arena: its camera's look, the arena's own actions, the weather and the encounter, and the
    /// camera following the traveller.
    private func playArena(_ input: InputFrame, ambienceSeconds: Float, directive: PlayDirective,
                           aspect: Float) -> Shot? {
        let state = renderState
        var stage: ArenaStage
        if let arena {
            stage = arena
        } else {
            do {
                stage = try ArenaStage(facing: Self.subject(in: state), floor: state.character3DGroundY)
            } catch {
                arenaFault = error
                router.route(input)
                state.update(dt: ambienceSeconds)
                return nil
            }
        }
        if input.context == .arena { stage.look(input) }
        router.route(input)
        // The traveller is steered against the camera the player sees.
        state.arenaViewAzimuth = stage.azimuth
        state.update(dt: ambienceSeconds)
        state.updateArena3DCharacter(time: ambience.time, seconds: ambienceSeconds)
        let conditions = OrbitCameraRig.Conditions(
            device: input.device, autoRecentre: settings.autoRecentre, reduceMotion: settings.reduceMotion)
        let camera: CameraPose
        do {
            camera = try stage.update(following: Self.subject(in: state),
                                      seconds: directive.simulationRuns ? ambienceSeconds : 0, conditions: conditions)
            arenaFault = nil
        } catch {
            arenaFault = error
            arena = stage
            return nil
        }
        let encounter = stage.frameEncounter(camera, player:state.character3DPosition,
            enemy:state.combatEnemy.isAlive ? state.combatEnemy.position : nil,
            seconds:directive.simulationRuns ? ambienceSeconds : 0, defeated:state.isPlayerDefeated)
        let framed = state.castCamera(encounter, reduceMotion: settings.reduceMotion, aspect: aspect)
        arena = stage
        return Shot(
            figure: WorldFrame.Figure(position: state.character3DPosition, facing: state.character3DYawRadians,
                                      ground: state.character3DGroundY),
            camera: framed,
            projection: stage.projection, scene: nil, godRays: state.godRayState)
    }

    /// Publishes the heads-up display when it differs from what is shown.
    private func publishHUD() {
        var next = PlayHUD()
        let sceneFault: String?
        if let visit {
            next.location = visit.stage.location
            next.fastestGait = visit.stage.simulation.motor.gaitLimit
            next.chapter = visit.stage.guide.stop.chapter
            let heroReady = renderState.character3DRuntimeAssetStatus.isReady && renderState.use3DCharacter
            let acceptsAction = mode.directive.inputContext == .world && visit.fault == nil && drawFault == nil
            if acceptsAction && (heroReady || !visit.stage.route.id.needsHeroine) {
                next.prompt = visit.stage.guide.prompt
                next.canTalkAtGate = visit.stage.isInTown && next.prompt == nil
            }
            next.interactionKey = PlayHUD.interactionKey(
                hub.preferences.bindings.sources(for: .interact, device: hub.activeDevice).first)
            sceneFault = visit.fault.map { PlayHUD.fault(for: $0) }
        } else {
            sceneFault = arenaFault.map { PlayHUD.fault(for: $0) }
        }
        next.fault = sceneFault ?? drawFault.map { PlayHUD.fault(for: $0) }
        if case .blocked = renderState.character3DRuntimeAssetStatus, visit?.stage.route.id.needsHeroine != false {
            next.characterBlocked = true
        }
        next.notices = Self.notices(preferences: preferencesFailure, pointer: hub.pointer.failure,
                                    controller: hub.controllerLoss)
        if next != hud { hud = next }
    }

    /// The arena's traveller as the camera follows her.
    private static func subject(in state: RenderState) -> OrbitCameraRig.Subject {
        OrbitCameraRig.Subject(position: state.character3DPosition, facing: state.character3DYawRadians)
    }

    /// `directive` with the simulation held.
    private static func holding(_ directive: PlayDirective) -> PlayDirective {
        PlayDirective(simulationRuns: false, ambienceRuns: directive.ambienceRuns, pointerWanted: directive.pointerWanted,
                      inputContext: directive.inputContext)
    }
}
