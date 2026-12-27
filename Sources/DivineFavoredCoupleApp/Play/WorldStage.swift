import GameKernel
import simd

/// The road: the route the traveller walks and the simulation that moves her along it.
struct WorldStage: Sendable {
    /// A frame that takes no time and asks for nothing: it only lets the camera find its place clear of the route.
    private static let settling = PlayDirective(
        simulationRuns: true, ambienceRuns: false, pointerWanted: false, inputContext: .world)

    private(set) var simulation: PlaySimulation<CangyunWalkRoute>
    /// What the road shows until the next frame: the traveller between her latest steps and the camera on her.
    private(set) var shown: PlayFrame
    let standing: LocomotionAnimator
    private(set) var performance: ChapterPerformance
    private(set) var guide: JourneyGuide

    /// Places the traveller at `checkpoint`, or at the route's spawn facing along the road when there is none,
    /// and lets the camera settle behind her before the first picture is taken.
    ///
    /// - Throws: The route's `RouteError.invalidCheckpoint` when the checkpoint does not lie on the route,
    ///   and a `PlayFault` when the traveller cannot be stood there or the camera cannot settle.
    init(route: CangyunWalkRoute, checkpoint: CangyunWalkCheckpoint?, clips: LocomotionClipSet, settings: PlaySettings) throws {
        let saved = checkpoint ?? CangyunWalkCheckpoint(route: route.id, point: route.spawn, facing: 0)
        var simulation = try PlaySimulation(surface: route, placement: try route.placement(for: saved), clips: clips,
                                            settings: settings)
        shown = try simulation.advance(InputFrame(context: .world), frameSeconds: 0, directive: Self.settling,
                                       clearance: route.cameraClearance)
        self.simulation = simulation
        standing = simulation.animator
        shown = route.carried(shown)
        performance = ChapterPerformance(route: route.id)
        guide = try JourneyGuide(route: route)
        try guide.observe(shown, allows: performance.allows)
    }

    var route: CangyunWalkRoute { simulation.surface }

    /// Where the traveller stands, in the form a save keeps.
    var checkpoint: CangyunWalkCheckpoint { simulation.checkpoint }

    var settings: PlaySettings {
        get { simulation.settings }
        set { simulation.settings = newValue }
    }

    /// Where the traveller is directed to look; see `PlaySimulation.glance`.
    var glance: SIMD2<Float> {
        get { simulation.glance }
        set { simulation.glance = newValue }
    }

    /// Whether the traveller has passed the town gate.
    var isInTown: Bool { route.id == .pingxi && -simulation.motor.position.z >= route.townEntrance }

    /// What the road is made of where she stands: the town's paving past the gate, the forest's soil before it.
    var ground: Ground { -simulation.motor.position.z >= route.pavingStartsAt ? .stone : .soil }

    /// The name of the place she stands in.
    var location: String {
        if let district = route.district(at: -simulation.motor.position.z) { return district }
        // Every non-Pingxi layout supplies its initial district at decode time.
        return isInTown ? "平西镇街口" : "平西镇外树林"
    }

    /// Runs one rendered frame of the road; see `PlaySimulation.advance`. The camera keeps clear of the
    /// route's edges and ground. When it throws, nothing has changed.
    mutating func advance(_ input: InputFrame, frameSeconds: Double, directive: PlayDirective) throws(PlayFault) -> PlayFrame {
        let route = route
        var next = simulation
        if directive.simulationRuns, directive.inputContext == .world,
           !settings.reduceMotion, next.glance == .zero {
            next.glance = performance.glance(from: shown.traveller)
        }
        let frame = try next.advance(input, frameSeconds: frameSeconds, directive: directive,
                                     clearance: route.cameraClearance)
        if directive.simulationRuns, directive.inputContext == .world {
            do { try guide.observe(frame, allows: performance.allows) }
            catch { throw .interaction(error) }
        }
        // Staging is a per-frame request. A dialogue or a player glance
        // remains authoritative on subsequent frames.
        next.glance = simulation.glance
        simulation = next
        if directive.ambienceRuns, directive.simulationRuns, frameSeconds <= FixedStepClock.longestInterval {
            performance.advance(distance: -frame.traveller.position.z,
                                seconds: Float(min(frameSeconds, AmbienceClock.longestStep)))
        }
        shown = route.carried(frame)
        return shown
    }
}
