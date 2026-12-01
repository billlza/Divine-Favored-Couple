import Foundation

/// What the frame loop has to do, given everything that is going on.
public struct PlayDirective: Equatable, Sendable {
    /// Whether the fixed-step simulation advances.
    public let simulationRuns: Bool
    /// Whether the world around the player keeps moving: weather, crowds, idle animation, sound beds.
    public let ambienceRuns: Bool
    /// Whether the pointer should be captured for looking around.
    public let pointerWanted: Bool
    /// What input means right now.
    public let inputContext: InputContext

    public init(simulationRuns: Bool, ambienceRuns: Bool, pointerWanted: Bool, inputContext: InputContext) {
        self.simulationRuns = simulationRuns
        self.ambienceRuns = ambienceRuns
        self.pointerWanted = pointerWanted
        self.inputContext = inputContext
    }
}

/// The state of play as four regions that change independently of one another.
///
/// Nothing here is derived from anything else, so no combination is contradictory:
/// the directive is recomputed from all four whenever one of them changes.
public struct PlayModeMachine: Equatable, Sendable {
    /// Where the player is.
    public enum Scene: String, CaseIterable, Sendable {
        /// The title screen: a place without a player in it.
        case title
        case room
        case world
        case arena
    }

    /// What the player is doing there.
    public enum Activity: String, CaseIterable, Sendable {
        case roaming
        case conversation
        /// A scripted passage that plays by itself.
        case cinematic
    }

    /// What lies over the scene.
    public enum Overlay: String, CaseIterable, Sendable {
        case none
        /// The scene stays visible and alive behind it.
        case translucent
        /// The scene is hidden.
        case opaque
    }

    /// Whether the game has the player's attention.
    public enum Host: String, CaseIterable, Sendable {
        case active
        /// The window is not the one being used, or is not visible.
        case inactive
    }

    public var scene: Scene
    public var activity: Activity
    public var overlay: Overlay
    public var host: Host

    public init(scene: Scene = .title, activity: Activity = .roaming, overlay: Overlay = .none, host: Host = .inactive) {
        self.scene = scene
        self.activity = activity
        self.overlay = overlay
        self.host = host
    }

    public var directive: PlayDirective {
        let context = inputContext
        let attended = host == .active
        return PlayDirective(
            // An overlay holds the simulation; the title screen has none to run.
            simulationRuns: attended && overlay == .none && scene != .title,
            ambienceRuns: attended && overlay != .opaque,
            pointerWanted: attended && context.capturesPointer,
            inputContext: context)
    }

    /// What the scene and the activity make of input once overlays are accounted for.
    /// It does not depend on the host: a game that is not attended to receives no input at all.
    private var inputContext: InputContext {
        guard overlay == .none else { return .menu }
        switch (scene, activity) {
        case (.title, _): return .menu
        case (_, .conversation): return .dialogue
        case (_, .cinematic): return .cinematic
        case (.room, .roaming): return .room
        case (.world, .roaming): return .world
        case (.arena, .roaming): return .arena
        }
    }
}
