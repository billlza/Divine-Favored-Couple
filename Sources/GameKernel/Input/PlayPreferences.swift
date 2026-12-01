import Foundation

public enum PreferencesError: Error, Equatable, Sendable {
    case tooLarge(bytes: Int)
    /// The data is not a JSON object that Foundation can read. Foundation also reports a number
    /// it cannot represent this way, without saying which key held it.
    case notJSON
    case unsupportedFormat(String)
    case unsupportedVersion(Int)
    /// A key this version does not define, as a dotted path.
    case unknownKey(String)
    /// A value that is missing, null, of the wrong type or not one of the allowed names, as a dotted path.
    case invalidValue(String)
    /// A number outside the range the setting allows, as a dotted path.
    case outOfRange(String)
    case unknownAction(String)
    case unknownSource(String)
    case binding(BindingError)
}

/// How pointer and stick travel become camera and movement input. Every value is inside its range.
public struct LookSettings: Equatable, Sendable {
    public static let sensitivityRange: ClosedRange<Float> = 0.25...4
    public static let deadZoneRange: ClosedRange<Float> = 0.05...0.40
    public static let firstPersonFOVRange: ClosedRange<Float> = 44...60
    public static let defaults = LookSettings(shipped: ())

    public let mouseSensitivity: Float
    public let stickSensitivity: Float
    public let invertMouseY: Bool
    public let invertStickY: Bool
    public let invertStickX: Bool
    /// Inner radius of the look stick's dead zone.
    public let stickDeadZone: Float
    /// Inner radius of the movement stick's dead zone.
    public let moveDeadZone: Float
    /// Vertical field of view in degrees.
    public let firstPersonFOV: Float
    public let headBob: Bool

    private init(shipped: Void) {
        mouseSensitivity = 1
        stickSensitivity = 1
        invertMouseY = false
        invertStickY = false
        invertStickX = false
        stickDeadZone = 0.12
        moveDeadZone = 0.15
        firstPersonFOV = 50
        headBob = true
    }

    public init(
        mouseSensitivity: Float = defaults.mouseSensitivity, stickSensitivity: Float = defaults.stickSensitivity,
        invertMouseY: Bool = defaults.invertMouseY, invertStickY: Bool = defaults.invertStickY,
        invertStickX: Bool = defaults.invertStickX, stickDeadZone: Float = defaults.stickDeadZone,
        moveDeadZone: Float = defaults.moveDeadZone, firstPersonFOV: Float = defaults.firstPersonFOV,
        headBob: Bool = defaults.headBob
    ) throws(PreferencesError) {
        try require(mouseSensitivity, in: Self.sensitivityRange, "look.mouseSensitivity")
        try require(stickSensitivity, in: Self.sensitivityRange, "look.stickSensitivity")
        try require(stickDeadZone, in: Self.deadZoneRange, "look.stickDeadZone")
        try require(moveDeadZone, in: Self.deadZoneRange, "look.moveDeadZone")
        try require(firstPersonFOV, in: Self.firstPersonFOVRange, "look.firstPersonFOV")
        self.mouseSensitivity = mouseSensitivity
        self.stickSensitivity = stickSensitivity
        self.invertMouseY = invertMouseY
        self.invertStickY = invertStickY
        self.invertStickX = invertStickX
        self.stickDeadZone = stickDeadZone
        self.moveDeadZone = moveDeadZone
        self.firstPersonFOV = firstPersonFOV
        self.headBob = headBob
    }
}

public struct AccessibilitySettings: Equatable, Sendable {
    public enum HoldMode: String, CaseIterable, Codable, Sendable { case hold, toggle }
    public enum MotionPreference: String, CaseIterable, Codable, Sendable { case system, on, off }
    public enum SubtitleScale: String, CaseIterable, Codable, Sendable { case small, medium, large }

    public static let cameraShakeRange: ClosedRange<Float> = 0...1
    public static let defaults = AccessibilitySettings(shipped: ())

    public let sprintMode: HoldMode
    public let interactHold: HoldMode
    public let reduceCameraMotion: MotionPreference
    public let cameraShake: Float
    public let subtitleScale: SubtitleScale
    public let subtitleBackdrop: Bool
    public let dialogueAutoAdvance: Bool
    public let autoRecentre: Bool

    private init(shipped: Void) {
        sprintMode = .hold
        interactHold = .hold
        reduceCameraMotion = .system
        cameraShake = 1
        subtitleScale = .medium
        subtitleBackdrop = true
        dialogueAutoAdvance = true
        autoRecentre = true
    }

    public init(
        sprintMode: HoldMode = defaults.sprintMode, interactHold: HoldMode = defaults.interactHold,
        reduceCameraMotion: MotionPreference = defaults.reduceCameraMotion, cameraShake: Float = defaults.cameraShake,
        subtitleScale: SubtitleScale = defaults.subtitleScale, subtitleBackdrop: Bool = defaults.subtitleBackdrop,
        dialogueAutoAdvance: Bool = defaults.dialogueAutoAdvance, autoRecentre: Bool = defaults.autoRecentre
    ) throws(PreferencesError) {
        try require(cameraShake, in: Self.cameraShakeRange, "accessibility.cameraShake")
        self.sprintMode = sprintMode
        self.interactHold = interactHold
        self.reduceCameraMotion = reduceCameraMotion
        self.cameraShake = cameraShake
        self.subtitleScale = subtitleScale
        self.subtitleBackdrop = subtitleBackdrop
        self.dialogueAutoAdvance = dialogueAutoAdvance
        self.autoRecentre = autoRecentre
    }
}

/// Everything the player can change about input. The file form stores only what differs from the defaults.
public struct PlayPreferences: Equatable, Sendable {
    public static let maximumBytes = 64 * 1024
    public static let defaults = PlayPreferences(look: .defaults, accessibility: .defaults, bindings: .defaults)

    public var look: LookSettings
    public var accessibility: AccessibilitySettings
    public var bindings: InputBindings

    public init(look: LookSettings, accessibility: AccessibilitySettings, bindings: InputBindings) {
        self.look = look
        self.accessibility = accessibility
        self.bindings = bindings
    }

    /// Reads a preferences file. Nothing is taken from a file that is wrong in any part.
    public static func decode(_ data: Data) throws(PreferencesError) -> PlayPreferences {
        guard data.count <= maximumBytes else { throw .tooLarge(bytes: data.count) }
        let document = try parse(data)

        let shippedLook = LookSettings.defaults
        let look = try LookSettings(
            mouseSensitivity: document.look?.mouseSensitivity ?? shippedLook.mouseSensitivity,
            stickSensitivity: document.look?.stickSensitivity ?? shippedLook.stickSensitivity,
            invertMouseY: document.look?.invertMouseY ?? shippedLook.invertMouseY,
            invertStickY: document.look?.invertStickY ?? shippedLook.invertStickY,
            invertStickX: document.look?.invertStickX ?? shippedLook.invertStickX,
            stickDeadZone: document.look?.stickDeadZone ?? shippedLook.stickDeadZone,
            moveDeadZone: document.look?.moveDeadZone ?? shippedLook.moveDeadZone,
            firstPersonFOV: document.look?.firstPersonFOV ?? shippedLook.firstPersonFOV,
            headBob: document.look?.headBob ?? shippedLook.headBob)
        let shippedAccess = AccessibilitySettings.defaults
        let accessibility = try AccessibilitySettings(
            sprintMode: document.accessibility?.sprintMode ?? shippedAccess.sprintMode,
            interactHold: document.accessibility?.interactHold ?? shippedAccess.interactHold,
            reduceCameraMotion: document.accessibility?.reduceCameraMotion ?? shippedAccess.reduceCameraMotion,
            cameraShake: document.accessibility?.cameraShake ?? shippedAccess.cameraShake,
            subtitleScale: document.accessibility?.subtitleScale ?? shippedAccess.subtitleScale,
            subtitleBackdrop: document.accessibility?.subtitleBackdrop ?? shippedAccess.subtitleBackdrop,
            dialogueAutoAdvance: document.accessibility?.dialogueAutoAdvance ?? shippedAccess.dialogueAutoAdvance,
            autoRecentre: document.accessibility?.autoRecentre ?? shippedAccess.autoRecentre)
        let overrides = BindingOverrides(
            keyboardMouse: try sources(named: document.keyboardMouse?.buttons),
            gamepad: try sources(named: document.gamepad?.buttons))
        let bindings: InputBindings
        do {
            bindings = try InputBindings(overrides: overrides)
        } catch {
            throw .binding(error)
        }
        return PlayPreferences(look: look, accessibility: accessibility, bindings: bindings)
    }

    /// The file form: sorted keys, so equal preferences always produce the same bytes.
    public func encode() throws -> Data {
        let shippedLook = LookSettings.defaults
        let shippedAccess = AccessibilitySettings.defaults
        let overrides = bindings.overrides
        let document = Document(
            format: Self.formatName,
            version: Self.formatVersion,
            keyboardMouse: ButtonSection(buttons: Self.names(of: overrides.keyboardMouse)),
            gamepad: ButtonSection(buttons: Self.names(of: overrides.gamepad)),
            look: LookSection(
                mouseSensitivity: changed(look.mouseSensitivity, from: shippedLook.mouseSensitivity),
                stickSensitivity: changed(look.stickSensitivity, from: shippedLook.stickSensitivity),
                invertMouseY: changed(look.invertMouseY, from: shippedLook.invertMouseY),
                invertStickY: changed(look.invertStickY, from: shippedLook.invertStickY),
                invertStickX: changed(look.invertStickX, from: shippedLook.invertStickX),
                stickDeadZone: changed(look.stickDeadZone, from: shippedLook.stickDeadZone),
                moveDeadZone: changed(look.moveDeadZone, from: shippedLook.moveDeadZone),
                firstPersonFOV: changed(look.firstPersonFOV, from: shippedLook.firstPersonFOV),
                headBob: changed(look.headBob, from: shippedLook.headBob)),
            accessibility: AccessibilitySection(
                sprintMode: changed(accessibility.sprintMode, from: shippedAccess.sprintMode),
                interactHold: changed(accessibility.interactHold, from: shippedAccess.interactHold),
                reduceCameraMotion: changed(accessibility.reduceCameraMotion, from: shippedAccess.reduceCameraMotion),
                cameraShake: changed(accessibility.cameraShake, from: shippedAccess.cameraShake),
                subtitleScale: changed(accessibility.subtitleScale, from: shippedAccess.subtitleScale),
                subtitleBackdrop: changed(accessibility.subtitleBackdrop, from: shippedAccess.subtitleBackdrop),
                dialogueAutoAdvance: changed(accessibility.dialogueAutoAdvance, from: shippedAccess.dialogueAutoAdvance),
                autoRecentre: changed(accessibility.autoRecentre, from: shippedAccess.autoRecentre)))
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return try encoder.encode(document)
    }

    // MARK: - File form

    private static let formatName = "dfc.input"
    private static let formatVersion = 1

    private static func parse(_ data: Data) throws(PreferencesError) -> Document {
        do {
            return try StrictJSON.decode(Document.self, from: data, format: formatName, version: formatVersion)
        } catch {
            switch error {
            case .notJSON: throw .notJSON
            case .unsupportedFormat(let format): throw .unsupportedFormat(format)
            case .unsupportedVersion(let version): throw .unsupportedVersion(version)
            case .unknownKey(let path): throw .unknownKey(path)
            case .invalidValue(let path): throw .invalidValue(path)
            }
        }
    }

    /// Names are resolved in sorted order so that a file with several mistakes always reports the same one.
    private static func sources(named buttons: [String: [String]]?) throws(PreferencesError) -> [InputAction: [ButtonSource]] {
        var result: [InputAction: [ButtonSource]] = [:]
        for (actionName, sourceNames) in (buttons ?? [:]).sorted(by: { $0.key < $1.key }) {
            guard let action = InputAction(rawValue: actionName) else { throw .unknownAction(actionName) }
            var sources: [ButtonSource] = []
            for sourceName in sourceNames {
                guard let source = ButtonSource(name: sourceName) else { throw .unknownSource(sourceName) }
                sources.append(source)
            }
            result[action] = sources
        }
        return result
    }

    private static func names(of table: [InputAction: [ButtonSource]]) -> [String: [String]] {
        var result: [String: [String]] = [:]
        for (action, sources) in table { result[action.rawValue] = sources.map(\.name) }
        return result
    }
}

private func require(_ value: Float, in range: ClosedRange<Float>, _ path: String) throws(PreferencesError) {
    // NaN and the infinities are outside every range.
    guard range.contains(value) else { throw .outOfRange(path) }
}

private func changed<Value: Equatable>(_ value: Value, from shipped: Value) -> Value? {
    value == shipped ? nil : value
}

// MARK: - Documents

private extension KeyedDecodingContainer {
    /// Read at full width so that a number beyond a Float is still attributed to its key:
    /// it becomes infinite here and then fails the setting's range check.
    func number(_ key: Key) throws -> Float? {
        try present(Double.self, key).map { Float($0) }
    }
}

private struct Document: Codable {
    var format: String
    var version: Int
    var keyboardMouse: ButtonSection?
    var gamepad: ButtonSection?
    var look: LookSection?
    var accessibility: AccessibilitySection?

    enum CodingKeys: String, CodingKey, CaseIterable {
        case format, version, keyboardMouse, gamepad, look, accessibility
    }

    init(format: String, version: Int, keyboardMouse: ButtonSection, gamepad: ButtonSection,
         look: LookSection, accessibility: AccessibilitySection) {
        self.format = format
        self.version = version
        self.keyboardMouse = keyboardMouse
        self.gamepad = gamepad
        self.look = look
        self.accessibility = accessibility
    }

    init(from decoder: any Decoder) throws {
        let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        format = try values.decode(String.self, forKey: .format)
        version = try values.decode(Int.self, forKey: .version)
        keyboardMouse = try values.present(ButtonSection.self, .keyboardMouse)
        gamepad = try values.present(ButtonSection.self, .gamepad)
        look = try values.present(LookSection.self, .look)
        accessibility = try values.present(AccessibilitySection.self, .accessibility)
    }
}

private struct ButtonSection: Codable {
    var buttons: [String: [String]]?

    enum CodingKeys: String, CodingKey, CaseIterable { case buttons }

    init(buttons: [String: [String]]) { self.buttons = buttons }

    init(from decoder: any Decoder) throws {
        let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        buttons = try values.present([String: [String]].self, .buttons)
    }
}

private struct LookSection: Codable {
    var mouseSensitivity: Float?
    var stickSensitivity: Float?
    var invertMouseY: Bool?
    var invertStickY: Bool?
    var invertStickX: Bool?
    var stickDeadZone: Float?
    var moveDeadZone: Float?
    var firstPersonFOV: Float?
    var headBob: Bool?

    enum CodingKeys: String, CodingKey, CaseIterable {
        case mouseSensitivity, stickSensitivity, invertMouseY, invertStickY, invertStickX
        case stickDeadZone, moveDeadZone, firstPersonFOV, headBob
    }

    init(mouseSensitivity: Float?, stickSensitivity: Float?, invertMouseY: Bool?, invertStickY: Bool?,
         invertStickX: Bool?, stickDeadZone: Float?, moveDeadZone: Float?, firstPersonFOV: Float?, headBob: Bool?) {
        self.mouseSensitivity = mouseSensitivity
        self.stickSensitivity = stickSensitivity
        self.invertMouseY = invertMouseY
        self.invertStickY = invertStickY
        self.invertStickX = invertStickX
        self.stickDeadZone = stickDeadZone
        self.moveDeadZone = moveDeadZone
        self.firstPersonFOV = firstPersonFOV
        self.headBob = headBob
    }

    init(from decoder: any Decoder) throws {
        let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        mouseSensitivity = try values.number(.mouseSensitivity)
        stickSensitivity = try values.number(.stickSensitivity)
        invertMouseY = try values.present(Bool.self, .invertMouseY)
        invertStickY = try values.present(Bool.self, .invertStickY)
        invertStickX = try values.present(Bool.self, .invertStickX)
        stickDeadZone = try values.number(.stickDeadZone)
        moveDeadZone = try values.number(.moveDeadZone)
        firstPersonFOV = try values.number(.firstPersonFOV)
        headBob = try values.present(Bool.self, .headBob)
    }
}

private struct AccessibilitySection: Codable {
    var sprintMode: AccessibilitySettings.HoldMode?
    var interactHold: AccessibilitySettings.HoldMode?
    var reduceCameraMotion: AccessibilitySettings.MotionPreference?
    var cameraShake: Float?
    var subtitleScale: AccessibilitySettings.SubtitleScale?
    var subtitleBackdrop: Bool?
    var dialogueAutoAdvance: Bool?
    var autoRecentre: Bool?

    enum CodingKeys: String, CodingKey, CaseIterable {
        case sprintMode, interactHold, reduceCameraMotion, cameraShake
        case subtitleScale, subtitleBackdrop, dialogueAutoAdvance, autoRecentre
    }

    init(sprintMode: AccessibilitySettings.HoldMode?, interactHold: AccessibilitySettings.HoldMode?,
         reduceCameraMotion: AccessibilitySettings.MotionPreference?, cameraShake: Float?,
         subtitleScale: AccessibilitySettings.SubtitleScale?, subtitleBackdrop: Bool?,
         dialogueAutoAdvance: Bool?, autoRecentre: Bool?) {
        self.sprintMode = sprintMode
        self.interactHold = interactHold
        self.reduceCameraMotion = reduceCameraMotion
        self.cameraShake = cameraShake
        self.subtitleScale = subtitleScale
        self.subtitleBackdrop = subtitleBackdrop
        self.dialogueAutoAdvance = dialogueAutoAdvance
        self.autoRecentre = autoRecentre
    }

    init(from decoder: any Decoder) throws {
        let values = try strictContainer(of: decoder, keyedBy: CodingKeys.self)
        sprintMode = try values.present(AccessibilitySettings.HoldMode.self, .sprintMode)
        interactHold = try values.present(AccessibilitySettings.HoldMode.self, .interactHold)
        reduceCameraMotion = try values.present(AccessibilitySettings.MotionPreference.self, .reduceCameraMotion)
        cameraShake = try values.number(.cameraShake)
        subtitleScale = try values.present(AccessibilitySettings.SubtitleScale.self, .subtitleScale)
        subtitleBackdrop = try values.present(Bool.self, .subtitleBackdrop)
        dialogueAutoAdvance = try values.present(Bool.self, .dialogueAutoAdvance)
        autoRecentre = try values.present(Bool.self, .autoRecentre)
    }
}
