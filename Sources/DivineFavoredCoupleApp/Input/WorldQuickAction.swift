import GameKernel

enum WorldQuickAction: String, CaseIterable {
    case conceal = "遮掩"
    case augury = "推演"
    case defend = "护道"
    case gacha = "锦鲤池"

    @MainActor func disabledReason(_ game: GameStateManager) -> String? {
        switch self {
        case .conceal where game.concealmentActive: "遮掩已生效"
        case .defend where game.reserve < 50 - min(50, game.yBuffer): "余庆与护道合计需 50"
        case .gacha where game.merit.gongde < 160: "需要 160 功德"
        default: nil
        }
    }

    /// Acts only while the arena is played: not behind a page or a window that lost the player, nor on the road.
    @MainActor func perform(game: GameStateManager, state: RenderState, open: (PanelType) -> Void) {
        guard game.canPlay, state.arenaPhase == .live else { return }
        if let reason = disabledReason(game) {
            game.lastPurchaseResult = reason
            return
        }
        let action: GameAction
        let effect: String
        switch self {
        case .conceal: action = .activateConcealment(duration: 3600, payWithT: false); effect = "concealment"
        case .augury: action = .useAugury(payWithT: false); effect = "augury"
        case .defend: action = .activateDefense(cost: 50); effect = "defense"
        case .gacha: open(.gacha); return
        }
        Task { @MainActor in
            if await game.executeAction(action), state.arenaPhase == .live {
                state.activateVFX(skillId: effect)
            }
        }
    }
}
