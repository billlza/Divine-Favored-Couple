import Foundation

public enum BindingError: Error, Equatable, Sendable {
    /// The action's sources are part of the game's contract and cannot be changed.
    case fixed(InputAction)
    /// The source is kept for leaving a screen or for the system; it stays exactly where the defaults put it.
    case reserved(ButtonSource)
    /// An action that can be active at the same time already uses the source.
    case conflict(ButtonSource, heldBy: InputAction)
    /// The action must keep at least one source on this kind of device.
    case required(InputAction, InputDeviceClass)
    /// The source does not belong to the device whose table it was placed in.
    case wrongDevice(ButtonSource, InputDeviceClass)
    /// Slots are filled from the front and limited to `InputBindings.slotLimit`.
    case slotOutOfRange(InputAction, Int)
}

/// What to do when the requested source already belongs to an action that shares a context.
public enum BindingResolution: Sendable {
    /// Refuse with `BindingError.conflict`.
    case reject
    /// Hand the previous source of the slot to the other action, or leave that action without it.
    case swap
}

/// The player's changes to the default table: for each listed action, the complete list of its sources on that device.
public struct BindingOverrides: Equatable, Sendable {
    public var keyboardMouse: [InputAction: [ButtonSource]]
    public var gamepad: [InputAction: [ButtonSource]]

    public init(keyboardMouse: [InputAction: [ButtonSource]] = [:], gamepad: [InputAction: [ButtonSource]] = [:]) {
        self.keyboardMouse = keyboardMouse
        self.gamepad = gamepad
    }

    public var isEmpty: Bool { keyboardMouse.isEmpty && gamepad.isEmpty }
}

/// Which sources trigger which action. Every value of this type satisfies the binding rules,
/// so a lookup never has to choose between two actions.
public struct InputBindings: Equatable, Sendable {
    public static let slotLimit = 4
    public static let defaults = InputBindings(unchecked: .shipped)

    private let tables: Tables
    private let lookup: [InputContext: [ButtonSource: InputAction]]

    public init(overrides: BindingOverrides) throws(BindingError) {
        var tables = Tables.shipped
        for (action, sources) in overrides.keyboardMouse { tables.keyboardMouse[action] = sources }
        for (action, sources) in overrides.gamepad { tables.gamepad[action] = sources }
        try self.init(validating: tables)
    }

    private init(validating tables: Tables) throws(BindingError) {
        for device in InputDeviceClass.allCases { try Self.validate(tables[device], on: device) }
        self.init(unchecked: tables)
    }

    /// Only for the shipped table, which `InputBindingsTests` holds to the same rules as any other.
    private init(unchecked tables: Tables) {
        self.tables = tables
        var lookup: [InputContext: [ButtonSource: InputAction]] = [:]
        for context in InputContext.allCases {
            var actions: [ButtonSource: InputAction] = [:]
            for action in context.actions.actions {
                for device in InputDeviceClass.allCases {
                    for source in tables[device][action] ?? [] { actions[source] = action }
                }
            }
            lookup[context] = actions
        }
        self.lookup = lookup
    }

    public static func == (lhs: InputBindings, rhs: InputBindings) -> Bool { lhs.tables == rhs.tables }

    /// The entries that differ from the defaults.
    public var overrides: BindingOverrides {
        BindingOverrides(keyboardMouse: changes(on: .keyboardMouse), gamepad: changes(on: .gamepad))
    }

    public func action(for source: ButtonSource, in context: InputContext) -> InputAction? {
        lookup[context]?[source]
    }

    /// The action's sources in slot order.
    public func sources(for action: InputAction, device: InputDeviceClass) -> [ButtonSource] {
        tables[device][action] ?? []
    }

    /// Puts `source` into a slot of `action`: an occupied slot is replaced, the slot after the last one is added.
    public func rebinding(
        _ action: InputAction, slot: Int, to source: ButtonSource, onConflict resolution: BindingResolution
    ) throws(BindingError) -> InputBindings {
        guard action != .pause else { throw .fixed(action) }
        guard !Self.reserved.contains(source) else { throw .reserved(source) }
        let device = source.deviceClass
        var table = tables[device]
        let current = table[action] ?? []
        guard slot >= 0, slot <= current.count, slot < Self.slotLimit else { throw .slotOutOfRange(action, slot) }
        let previous = slot < current.count ? current[slot] : nil
        if previous == source { return self }
        if let previous, Self.reserved.contains(previous) { throw .reserved(previous) }

        // Everyone who would share the source with `action` in some context, another slot of `action` included.
        var holders: [(action: InputAction, slot: Int)] = []
        for other in InputAction.allCases where Self.sharesContext(other, action) {
            if let held = (table[other] ?? []).firstIndex(of: source) { holders.append((other, held)) }
        }
        if let first = holders.first {
            guard resolution == .swap else { throw .conflict(source, heldBy: first.action) }
            for holder in holders {
                var theirs = table[holder.action] ?? []
                if let previous {
                    if holder.action != action, let owner = Self.owner(of: previous, besides: [action, holder.action],
                                                                        sharingContextWith: holder.action, in: table) {
                        throw .conflict(previous, heldBy: owner)
                    }
                    theirs[holder.slot] = previous
                } else {
                    theirs.remove(at: holder.slot)
                }
                table[holder.action] = theirs
            }
        }
        var slots = table[action] ?? []
        if slot < slots.count { slots[slot] = source } else { slots.append(source) }
        table[action] = slots
        return try replacing(table, on: device)
    }

    /// Empties a slot; the slots after it move up.
    public func clearing(_ action: InputAction, device: InputDeviceClass, slot: Int) throws(BindingError) -> InputBindings {
        guard action != .pause else { throw .fixed(action) }
        var table = tables[device]
        var slots = table[action] ?? []
        guard slots.indices.contains(slot) else { throw .slotOutOfRange(action, slot) }
        slots.remove(at: slot)
        table[action] = slots
        return try replacing(table, on: device)
    }

    // MARK: - Rules

    private typealias Table = [InputAction: [ButtonSource]]

    /// Escape and the pad's menu button always leave the current screen, Command belongs to the system,
    /// and holding Control hands the pointer back to the desktop.
    private static let reserved: Set<ButtonSource> = [
        .key(.escape), .key(.metaLeft), .key(.metaRight), .key(.controlLeft), .key(.controlRight), .pad(.menu),
    ]

    /// Without these the game cannot be operated on a device at all. `pause` needs no entry: it cannot change.
    private static let required: [InputAction] = [
        .menuConfirm, .menuCancel, .menuUp, .menuDown, .interact, .dialogueAdvance,
    ]

    /// Whether both actions can be listened for at the same moment. An action always collides with itself.
    private static func sharesContext(_ first: InputAction, _ second: InputAction) -> Bool {
        first == second || InputContext.allCases.contains { $0.actions.contains(first) && $0.actions.contains(second) }
    }

    /// The first action other than `excluded` that holds `source` and can be active together with `action`.
    private static func owner(
        of source: ButtonSource, besides excluded: [InputAction], sharingContextWith action: InputAction, in table: Table
    ) -> InputAction? {
        InputAction.allCases.first { other in
            !excluded.contains(other) && (table[other] ?? []).contains(source) && sharesContext(other, action)
        }
    }

    private static func validate(_ table: Table, on device: InputDeviceClass) throws(BindingError) {
        let shipped = Tables.shipped[device]
        var holders: [ButtonSource: [InputAction]] = [:]
        for action in InputAction.allCases {
            let sources = table[action] ?? []
            let original = shipped[action] ?? []
            if action == .pause, sources != original { throw .fixed(action) }
            if sources.count > slotLimit { throw .slotOutOfRange(action, slotLimit) }
            for (slot, source) in sources.enumerated() where reserved.contains(source) {
                guard slot < original.count, original[slot] == source else { throw .reserved(source) }
            }
            for (slot, source) in original.enumerated() where reserved.contains(source) {
                guard slot < sources.count, sources[slot] == source else { throw .reserved(source) }
            }
            for source in sources where source.deviceClass != device { throw .wrongDevice(source, device) }
            if sources.isEmpty, required.contains(action) { throw .required(action, device) }
            for source in sources {
                // This also refuses the same source twice in one action.
                for earlier in holders[source] ?? [] where sharesContext(earlier, action) {
                    throw .conflict(source, heldBy: earlier)
                }
                holders[source, default: []].append(action)
            }
        }
    }

    private func replacing(_ table: Table, on device: InputDeviceClass) throws(BindingError) -> InputBindings {
        var changed = tables
        changed[device] = table
        return try InputBindings(validating: changed)
    }

    private func changes(on device: InputDeviceClass) -> Table {
        let shipped = Tables.shipped[device]
        return tables[device].filter { action, sources in sources != shipped[action] ?? [] }
    }

    /// One list per action and device. Every action has an entry, so two equal tables always compare equal.
    private struct Tables: Equatable, Sendable {
        var keyboardMouse: Table
        var gamepad: Table

        subscript(device: InputDeviceClass) -> Table {
            get {
                switch device {
                case .keyboardMouse: keyboardMouse
                case .gamepad: gamepad
                }
            }
            set {
                switch device {
                case .keyboardMouse: keyboardMouse = newValue
                case .gamepad: gamepad = newValue
                }
            }
        }

        static let shipped = Tables(
            keyboardMouse: [
                .moveForward: [.key(.keyW), .key(.arrowUp)],
                .moveBack: [.key(.keyS), .key(.arrowDown)],
                .moveLeft: [.key(.keyA), .key(.arrowLeft)],
                .moveRight: [.key(.keyD), .key(.arrowRight)],
                .zoomIn: [],
                .zoomOut: [],
                .interact: [.key(.keyF), .key(.keyE)],
                .sprint: [.key(.shiftLeft), .key(.shiftRight)],
                .walkToggle: [.key(.altLeft)],
                .cameraRecentre: [.key(.keyQ), .mouse(.middle)],
                .pause: [.key(.escape)],
                .openAtlas: [.key(.keyM)],
                .openSettings: [.key(.comma)],
                .dialogueAdvance: [.key(.enter), .key(.space), .key(.keyF), .mouse(.left)],
                .dialogueSkip: [.key(.tab)],
                .dialogueBacklog: [.key(.keyL)],
                .menuUp: [.key(.arrowUp), .key(.keyW)],
                .menuDown: [.key(.arrowDown), .key(.keyS)],
                .menuLeft: [.key(.arrowLeft), .key(.keyA)],
                .menuRight: [.key(.arrowRight), .key(.keyD)],
                .menuConfirm: [.key(.enter), .key(.space)],
                .menuCancel: [.key(.escape)],
                .menuPreviousTab: [.key(.keyQ)],
                .menuNextTab: [.key(.keyE)],
                .arenaAttack: [.key(.keyJ)],
                .arenaJump: [.key(.keyK)],
                .arenaDodge: [.key(.shiftLeft)],
                .arenaUltimate: [.key(.space)],
                .arenaSkill1: [.key(.keyU)],
                .arenaSkill2: [.key(.keyI)],
                .arenaSkill3: [.key(.keyO)],
                .arenaSkill4: [.key(.keyL)],
                .arenaReset: [.key(.keyR)],
            ],
            gamepad: [
                // The sticks move and look; the d-pad is left for zoom on the road.
                .moveForward: [],
                .moveBack: [],
                .moveLeft: [],
                .moveRight: [],
                .zoomIn: [.pad(.dpadUp)],
                .zoomOut: [.pad(.dpadDown)],
                .interact: [.pad(.south)],
                .sprint: [.pad(.east), .pad(.leftStickPress)],
                .walkToggle: [],
                .cameraRecentre: [.pad(.rightStickPress)],
                .pause: [.pad(.menu)],
                .openAtlas: [.pad(.view)],
                .openSettings: [],
                .dialogueAdvance: [.pad(.south)],
                .dialogueSkip: [.pad(.east)],
                .dialogueBacklog: [.pad(.view)],
                .menuUp: [.pad(.dpadUp)],
                .menuDown: [.pad(.dpadDown)],
                .menuLeft: [.pad(.dpadLeft)],
                .menuRight: [.pad(.dpadRight)],
                .menuConfirm: [.pad(.south)],
                .menuCancel: [.pad(.east)],
                .menuPreviousTab: [.pad(.leftShoulder)],
                .menuNextTab: [.pad(.rightShoulder)],
                .arenaAttack: [.pad(.west)],
                .arenaJump: [.pad(.south)],
                .arenaDodge: [.pad(.east)],
                .arenaUltimate: [.pad(.north)],
                .arenaSkill1: [.pad(.leftShoulder)],
                .arenaSkill2: [.pad(.rightShoulder)],
                .arenaSkill3: [.pad(.leftTrigger)],
                .arenaSkill4: [.pad(.rightTrigger)],
                .arenaReset: [.pad(.view)],
            ])
    }
}
