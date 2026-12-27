import GameKernel

/// What the game's interface is showing, as far as play depends on it. The play session turns it into
/// the state of play; the interface hands over a new one whenever something it shows changes.
struct PlayFacts: Equatable, Sendable {
    /// The story scene over the play, if any.
    enum StoryLayer: Equatable, Sendable {
        case none
        /// A story choice laid over the arena.
        case choice(dismissable: Bool)
        /// The rental room's chapter, which takes the arena's place.
        case rental(dismissable: Bool)

        /// Whether the player may turn to something else while it is up.
        var dismissable: Bool {
            switch self {
            case .none: true
            case .choice(let dismissable), .rental(let dismissable): dismissable
            }
        }
    }

    /// Whether the game has loaded a save it can play.
    var canPlay = false
    /// The page in front, if any.
    var page: GamePage?
    /// Whether a story decision is being written to the save.
    var committingChoice = false
    var story = StoryLayer.none

    /// The story the interface shows: none on the road; the rental room while a rental decision is up or being
    /// written; otherwise the choice that is up.
    static func story(showing choice: StoryChoice?, writingRentalChoice: Bool, onTheRoad: Bool) -> StoryLayer {
        guard !onTheRoad else { return .none }
        if choice?.checkpoint != nil || writingRentalChoice {
            // A decision being written may already have been taken down; nothing then holds the player.
            return .rental(dismissable: choice.map { $0.dismissLabel != nil } ?? true)
        }
        return choice.map { .choice(dismissable: $0.dismissLabel != nil) } ?? .none
    }

    /// Whether the scene itself is in front, with no page and no story over it.
    var sceneInFront: Bool { page == nil && story == .none }

    /// Whether the atlas may be opened from where the player is.
    var allowsAtlas: Bool {
        guard !committingChoice, story.dismissable else { return false }
        switch page {
        case nil, .menu?, .journey?, .keepsake?: return true
        case .streetConversation?, .rentalReplay?, .panel?, .encounter?: return false
        }
    }

    /// The state of play these facts make. The scene is the road while the player walks it, otherwise the arena,
    /// unless the rental room takes its place. An overlay is opaque only where its backdrop is.
    func machine(onTheRoad: Bool, host: PlayModeMachine.Host) -> PlayModeMachine {
        guard canPlay else { return PlayModeMachine(scene: .title, activity: .roaming, overlay: .opaque, host: host) }
        if case .rental = story { return PlayModeMachine(scene: .room, activity: .roaming, overlay: .opaque, host: host) }
        let scene: PlayModeMachine.Scene = onTheRoad ? .world : .arena
        switch page {
        case .menu?, .journey?, .keepsake?, .rentalReplay?:
            return PlayModeMachine(scene: scene, activity: .roaming, overlay: .opaque, host: host)
        case .panel?, .encounter?:
            return PlayModeMachine(scene: scene, activity: .roaming, overlay: .translucent, host: host)
        case .streetConversation?:
            return PlayModeMachine(scene: scene, activity: .conversation, overlay: .none, host: host)
        case nil:
            let overlay: PlayModeMachine.Overlay = if case .choice = story { .translucent } else { .none }
            return PlayModeMachine(scene: scene, activity: .roaming, overlay: overlay, host: host)
        }
    }
}
