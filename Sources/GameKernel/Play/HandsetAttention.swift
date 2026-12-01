import Foundation

/// A request the phone cannot follow from where it is held.
public enum HandsetFault: Error, Equatable, Sendable {
    /// The hold has no move for the request.
    case illegal(HandsetAttention.Hold, HandsetAttention.Request)
    /// The move exists, but what is in progress keeps the phone where it is.
    case blocked(HandsetAttention.Hold, HandsetAttention.Request, Set<HandsetAttention.Blocker>)
}

/// How the phone in the rented room is held, and whether the player may walk while it is.
///
/// The phone is picked up from the desk and held upright, turned sideways to watch the live feed of the game,
/// brought close until its screen fills the view and moved back again. From any of those holds it can be lowered out
/// of view, and raising it again returns it to the hold it came from. No request puts it back on the desk; a scene
/// that starts with it there starts from a new value.
///
/// While a purchase or another commit is in progress, or while the scripted warning exchange plays, nothing lowers
/// the phone and the player cannot move it at all: only the story moves it then. A request that the hold has no move
/// for is an error whoever makes it, and is reported as such even while something blocks.
///
/// What is in progress is not kept here: every call says which blockers are. The scene director therefore starts a
/// commit or the warning only while the phone is raised, as the purchase is made on its screen and the warning plays
/// through it. One started with the phone on the desk or lowered would keep the player from raising it until it ended.
public struct HandsetAttention: Equatable, Sendable {
    /// A way of holding the phone up to look at it.
    public enum Raised: String, CaseIterable, Sendable {
        /// Upright, as for the bank and the home screen.
        case portrait
        /// Sideways, watching the live feed of the game.
        case focus
        /// Close to the eyes, so that the screen fills the view.
        case app
    }

    public enum Hold: Hashable, Sendable {
        /// Lying on the desk.
        case rest
        case raised(Raised)
        /// Lowered out of view from the raised hold it remembers.
        case lowered(from: Raised)
    }

    public enum Request: String, CaseIterable, Sendable {
        /// From the desk to upright.
        case pickUp
        /// From upright to sideways.
        case turnSideways
        /// From sideways to close.
        case bringCloser
        /// From close back to sideways.
        case moveBack
        /// From any raised hold out of view.
        case lower
        /// From out of view back to the hold it was lowered from.
        case raise
    }

    /// Something in progress that holds the phone where it is. Each call says which are in progress.
    public enum Blocker: String, CaseIterable, Sendable {
        /// A purchase or another commit.
        case commit
        /// The scripted warning exchange.
        case scriptedWarning
    }

    public private(set) var hold: Hold

    public init(hold: Hold = .rest) {
        self.hold = hold
    }

    /// The player asks for `request`. When it throws, the hold is as it was: the hold has no such move, or something
    /// in `blockers` is in progress.
    public mutating func playerRequests(_ request: Request, blockers: Set<Blocker>) throws(HandsetFault) {
        let next = try destination(of: request)
        guard blockers.isEmpty else { throw .blocked(hold, request, blockers) }
        hold = next
    }

    /// The story moves the phone as a scene directs. It may do so while `blockers` keep the player from it, except
    /// lower it. When it throws, the hold is as it was.
    public mutating func storyRequests(_ request: Request, blockers: Set<Blocker>) throws(HandsetFault) {
        let next = try destination(of: request)
        guard request != .lower || blockers.isEmpty else { throw .blocked(hold, request, blockers) }
        hold = next
    }

    /// Whether the player may walk: the phone is on the desk or lowered, the player is standing, and nothing in
    /// `blockers` is in progress.
    public func allowsWalking(stance: FirstPersonRig.Stance, blockers: Set<Blocker>) -> Bool {
        guard stance == .standing, blockers.isEmpty else { return false }
        switch hold {
        case .rest, .lowered: return true
        case .raised: return false
        }
    }

    /// The hold `request` leads to from the current one.
    private func destination(of request: Request) throws(HandsetFault) -> Hold {
        // Every pair is written out, so that a new hold, way of holding or request does not build until its moves
        // are decided.
        switch (request, hold) {
        case (.pickUp, .rest): .raised(.portrait)
        case (.turnSideways, .raised(.portrait)): .raised(.focus)
        case (.bringCloser, .raised(.focus)): .raised(.app)
        case (.moveBack, .raised(.app)): .raised(.focus)
        case (.lower, .raised(let raised)): .lowered(from: raised)
        case (.raise, .lowered(let raised)): .raised(raised)
        case (.pickUp, .raised), (.pickUp, .lowered),
             (.turnSideways, .rest), (.turnSideways, .raised(.focus)), (.turnSideways, .raised(.app)),
             (.turnSideways, .lowered),
             (.bringCloser, .rest), (.bringCloser, .raised(.portrait)), (.bringCloser, .raised(.app)),
             (.bringCloser, .lowered),
             (.moveBack, .rest), (.moveBack, .raised(.portrait)), (.moveBack, .raised(.focus)), (.moveBack, .lowered),
             (.lower, .rest), (.lower, .lowered),
             (.raise, .rest), (.raise, .raised):
            throw .illegal(hold, request)
        }
    }
}
