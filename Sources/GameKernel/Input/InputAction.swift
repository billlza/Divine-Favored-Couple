import Foundation

/// What the player means, independent of the device that said it.
public enum InputAction: String, CaseIterable, Codable, Sendable {
    case moveForward, moveBack, moveLeft, moveRight
    case zoomIn, zoomOut
    case interact, sprint, walkToggle, cameraRecentre, pause, openAtlas, openSettings
    case dialogueAdvance, dialogueSkip, dialogueBacklog
    case menuUp, menuDown, menuLeft, menuRight, menuConfirm, menuCancel, menuPreviousTab, menuNextTab
    case arenaAttack, arenaJump, arenaDodge, arenaUltimate
    case arenaSkill1, arenaSkill2, arenaSkill3, arenaSkill4, arenaReset

    /// The single bit this action occupies in an `ActionSet`.
    fileprivate var mask: UInt64 {
        switch self {
        case .moveForward: 1 << 0
        case .moveBack: 1 << 1
        case .moveLeft: 1 << 2
        case .moveRight: 1 << 3
        case .zoomIn: 1 << 4
        case .zoomOut: 1 << 5
        case .interact: 1 << 6
        case .sprint: 1 << 7
        case .walkToggle: 1 << 8
        case .cameraRecentre: 1 << 9
        case .pause: 1 << 10
        case .openAtlas: 1 << 11
        case .openSettings: 1 << 12
        case .dialogueAdvance: 1 << 13
        case .dialogueSkip: 1 << 14
        case .dialogueBacklog: 1 << 15
        case .menuUp: 1 << 16
        case .menuDown: 1 << 17
        case .menuLeft: 1 << 18
        case .menuRight: 1 << 19
        case .menuConfirm: 1 << 20
        case .menuCancel: 1 << 21
        case .menuPreviousTab: 1 << 22
        case .menuNextTab: 1 << 23
        case .arenaAttack: 1 << 24
        case .arenaJump: 1 << 25
        case .arenaDodge: 1 << 26
        case .arenaUltimate: 1 << 27
        case .arenaSkill1: 1 << 28
        case .arenaSkill2: 1 << 29
        case .arenaSkill3: 1 << 30
        case .arenaSkill4: 1 << 31
        case .arenaReset: 1 << 32
        }
    }
}

/// A set of actions that costs one word, so a frame of input can be copied and compared freely.
public struct ActionSet: Equatable, Sendable, ExpressibleByArrayLiteral {
    private var bits: UInt64 = 0

    public init() {}

    public init(arrayLiteral elements: InputAction...) {
        for action in elements { bits |= action.mask }
    }

    public var isEmpty: Bool { bits == 0 }

    /// The members in declaration order.
    public var actions: [InputAction] { InputAction.allCases.filter(contains) }

    public func contains(_ action: InputAction) -> Bool { bits & action.mask != 0 }

    public mutating func insert(_ action: InputAction) { bits |= action.mask }

    public mutating func formUnion(_ other: ActionSet) { bits |= other.bits }
}

extension ActionSet: CustomStringConvertible {
    public var description: String { "[" + actions.map(\.rawValue).joined(separator: ", ") + "]" }
}

public enum InputAxis: String, CaseIterable, Sendable { case move, look, zoom }

/// What the game is currently listening for. A button means at most one action per context,
/// and a press belongs to the context it was made in.
public enum InputContext: String, CaseIterable, Sendable {
    case world, room, dialogue, cinematic, menu, arena

    public var actions: ActionSet {
        switch self {
        case .world: Self.worldActions
        case .room: Self.roomActions
        case .dialogue: Self.dialogueActions
        case .cinematic: Self.cinematicActions
        case .menu: Self.menuActions
        case .arena: Self.arenaActions
        }
    }

    public var axes: Set<InputAxis> {
        switch self {
        case .world: Self.roamingAxes
        case .room, .arena: Self.walkingAxes
        case .dialogue, .cinematic, .menu: []
        }
    }

    /// Menus are the only context driven by a visible pointer.
    public var capturesPointer: Bool { self != .menu }

    private static let worldActions: ActionSet = [
        .moveForward, .moveBack, .moveLeft, .moveRight, .zoomIn, .zoomOut, .sprint, .walkToggle,
        .interact, .cameraRecentre, .openAtlas, .openSettings, .pause,
    ]
    private static let roomActions: ActionSet = [.moveForward, .moveBack, .moveLeft, .moveRight, .interact, .pause]
    private static let dialogueActions: ActionSet = [.dialogueAdvance, .dialogueSkip, .dialogueBacklog, .pause]
    private static let cinematicActions: ActionSet = [.pause]
    private static let menuActions: ActionSet = [
        .menuUp, .menuDown, .menuLeft, .menuRight, .menuConfirm, .menuCancel, .menuPreviousTab, .menuNextTab,
    ]
    private static let arenaActions: ActionSet = [
        .moveForward, .moveBack, .moveLeft, .moveRight, .arenaAttack, .arenaJump, .arenaDodge, .arenaUltimate,
        .arenaSkill1, .arenaSkill2, .arenaSkill3, .arenaSkill4, .arenaReset, .pause,
    ]
    private static let roamingAxes: Set<InputAxis> = [.move, .look, .zoom]
    private static let walkingAxes: Set<InputAxis> = [.move, .look]
}
