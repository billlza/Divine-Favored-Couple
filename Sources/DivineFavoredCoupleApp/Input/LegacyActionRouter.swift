import GameKernel

/// Carries a frame's ways out to the interface and the arena's actions to its encounter, until the interface and
/// the arena read frames themselves. Walking, looking and the wheel on the road, and looking in the arena, are the
/// play session's.
@MainActor
final class LegacyActionRouter {
    /// Where the actions of one scene end up.
    struct Targets {
        let state: RenderState
        let game: GameStateManager
        /// Whether the atlas may be opened from where the player is.
        var allowsAtlas: () -> Bool = { false }
        var back: () -> Void = {}
        var journey: () -> Void = {}
        var interact: () -> Void = {}
        var readingChapter: () -> Bool = { false }
        var chapterKey: (InputAction) -> Void = { _ in }
        var panel: (PanelType) -> Void = { _ in }
        /// Moves the conversation on by one line.
        var advanceConversation: () -> Void = {}
        /// Opens the pause menu for a controller that went while the player was using it. The pause the player asks for
        /// is `back`'s.
        var pauseForLostController: () -> Void = {}
    }

    private static let skills: [InputAction] = [.arenaSkill1, .arenaSkill2, .arenaSkill3, .arenaSkill4]

    var targets: Targets?
    /// Attack and jump held together guard; the guard ends when either is let go.
    private var guarding = false

    /// Chapter slips share the player's menu bindings and controller.
    private static let chapterKeys: [InputAction] = [.menuConfirm, .menuLeft, .menuRight, .menuUp, .menuDown]

    func takesInMenus(_ action: InputAction) -> Bool {
        guard let targets, targets.game.canPlay else { return false }
        return action == .menuCancel || (targets.readingChapter() && Self.chapterKeys.contains(action))
    }

    /// Asks the interface to pause play, as a frame does when the controller the player was using has gone. The
    /// interface decides whether the pause can open now.
    func pauseForLostController() {
        targets?.pauseForLostController()
    }

    func route(_ frame: InputFrame) {
        guard let targets, targets.game.canPlay else { return }
        let state = targets.state
        let wasGuarding = guarding
        guarding = frame.down.contains(.arenaAttack) && frame.down.contains(.arenaJump)
        if wasGuarding && !guarding { state.stopAllVFX() }

        switch frame.context {
        case .menu:
            if frame.pressed.contains(.menuCancel) {
                targets.back()
            } else if targets.readingChapter(),
                      let command = Self.chapterKeys.first(where: { frame.pressed.contains($0) }) {
                targets.chapterKey(command)
            }
        case .world:
            if frame.pressed.contains(.pause) { targets.back() }
            if frame.pressed.contains(.openAtlas), targets.allowsAtlas() { targets.journey() }
            if frame.pressed.contains(.interact) { targets.interact() }
            if frame.pressed.contains(.openSettings) { targets.panel(.settings) }
        case .dialogue:
            if frame.pressed.contains(.pause) { targets.back() }
            if frame.pressed.contains(.dialogueAdvance) { targets.advanceConversation() }
        case .arena:
            if frame.pressed.contains(.pause) { targets.back() }
            guard state.arenaPhase == .live else { return }
            // The arena walks forward along −y where a frame says +y.
            let move = SIMD2(frame.move.x, -frame.move.y)
            if state.moveInput != move { state.setMoveInput(move) }
            if guarding {
                if !wasGuarding { state.activateVFX(skillId: "block_start") }
            } else {
                if frame.pressed.contains(.arenaAttack) { state.performAttack() }
                if frame.pressed.contains(.arenaJump) { state.performJump() }
            }
            if frame.pressed.contains(.arenaDodge) { state.performDodge() }
            if frame.pressed.contains(.arenaUltimate) { state.performUltimate() }
            for (slot, action) in Self.skills.enumerated() where frame.pressed.contains(action) {
                if targets.game.tryActivateSkill(slotIndex: slot, renderState: state),
                   SkillSlot(rawValue: slot).flatMap({ targets.game.equippedSkill(for: $0) }).flatMap({ SwordForm(rawValue: $0.id) }) == nil {
                    AudioService.shared.playSFX(.skill)
                }
            }
            if frame.pressed.contains(.arenaReset) { state.resetCombatDummy() }
        case .room, .cinematic:
            // Nothing in the game runs in these contexts yet.
            break
        }
    }
}
