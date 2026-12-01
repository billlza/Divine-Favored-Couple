import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

/// The router carries a frame's ways out to the interface and the arena's actions to its encounter. Walking, looking
/// and the wheel on the road, and looking in the arena, belong to the play session.
final class LegacyActionRouterTests: XCTestCase {
    /// A router wired to a scene, counting the calls that leave the scene.
    @MainActor
    private final class Rig {
        let hub: InputHub
        let game: GameStateManager
        let router = LegacyActionRouter()
        let state = RenderState()
        var backs = 0, journeys = 0, interactions = 0, advances = 0
        var panels: [PanelType] = []

        init(in context: InputContext, game: GameStateManager, allowsAtlas: Bool = true) {
            hub = makeHub(in: context)
            self.game = game
            // The first movement after taking the pointer is never the hand.
            hub.pointerMoved(by: .zero)
            router.targets = LegacyActionRouter.Targets(
                state: state, game: game, allowsAtlas: { allowsAtlas },
                back: { [unowned self] in self.backs += 1 }, journey: { [unowned self] in self.journeys += 1 },
                interact: { [unowned self] in self.interactions += 1 },
                panel: { [unowned self] in self.panels.append($0) },
                advanceConversation: { [unowned self] in self.advances += 1 })
        }

        /// Every way out taken so far: back, journey, interact, panel and conversation, in that order.
        var exits: [Int] { [backs, journeys, interactions, panels.count, advances] }

        func step() {
            router.route(hub.advance(by: 1 / 60))
        }

        func tap(_ code: UInt16) {
            hub.keyDown(code)
            step()
            hub.keyUp(code)
            step()
        }
    }

    // MARK: - The road

    @MainActor
    func testRoadActionsLeaveTheSceneThroughTheirOwnDoors() async throws {
        let rig = Rig(in: .world, game: await makePlayableGame(for: self))
        rig.hub.keyDown(Key.f)
        rig.step()
        rig.step()
        rig.step()
        XCTAssertEqual(rig.interactions, 1, "once per press, however long it is held")
        rig.hub.keyUp(Key.f)
        rig.tap(Key.e)
        XCTAssertEqual(rig.interactions, 2)
        rig.tap(Key.comma)
        XCTAssertEqual(rig.panels, [.settings])
        rig.tap(Key.m)
        XCTAssertEqual(rig.journeys, 1)
        rig.tap(Key.escape)
        XCTAssertEqual(rig.backs, 1)
        XCTAssertEqual(rig.exits, [1, 1, 2, 1, 0])

        // Nothing of the arena, of the old shortcuts, of a conversation or of a page answers on the road; walking,
        // looking and the wheel are the road's own and never reach the arena.
        let before = rig.state.combatDummy, azimuth = rig.state.arenaViewAzimuth
        rig.hub.pointerMoved(by: SIMD2(30, 30))
        rig.hub.scrolled(by: 2)
        rig.hub.modifierChanged(Key.shift, .pressed)
        for code in [Key.w, Key.a, Key.q, Key.j, Key.k, Key.u, Key.i, Key.o, Key.l, Key.r, Key.space, Key.g, Key.one,
                     Key.enter, Key.tab] {
            rig.tap(code)
        }
        XCTAssertEqual(rig.state.combatDummy, before)
        XCTAssertEqual(rig.state.activeVFX.count, 0)
        XCTAssertTrue(rig.state.character3DIsGrounded)
        XCTAssertEqual(rig.state.moveInput, .zero)
        XCTAssertEqual(rig.state.arenaViewAzimuth, azimuth)
        XCTAssertEqual(rig.exits, [1, 1, 2, 1, 0])

        let closed = Rig(in: .world, game: rig.game, allowsAtlas: false)
        closed.tap(Key.m)
        XCTAssertEqual(closed.journeys, 0, "the atlas stays shut while a choice is being written")
    }

    // MARK: - A conversation

    /// Return, Space, F and a click move a conversation on, once per press; Escape leaves it. Nothing else answers.
    @MainActor
    func testAConversationIsMovedOnByItsOwnKeysAndLeftWithEscape() async {
        let rig = Rig(in: .dialogue, game: await makePlayableGame(for: self))
        for code in [Key.enter, Key.space, Key.f] { rig.tap(code) }
        rig.hub.mouseDown(.left)
        rig.step()
        rig.hub.mouseUp(.left)
        rig.step()
        XCTAssertEqual(rig.advances, 4)
        rig.hub.keyDown(Key.enter)
        rig.step()
        rig.step()
        rig.step()
        rig.hub.keyUp(Key.enter)
        rig.step()
        XCTAssertEqual(rig.advances, 5, "once per press, however long it is held")

        for code in [Key.w, Key.e, Key.m, Key.comma, Key.q, Key.j, Key.k, Key.r, Key.u] { rig.tap(code) }
        XCTAssertEqual(rig.exits, [0, 0, 0, 0, 5])
        XCTAssertEqual(rig.state.combatDummy, RenderState.CombatDummyState())
        XCTAssertEqual(rig.state.moveInput, .zero)
        rig.tap(Key.escape)
        XCTAssertEqual(rig.exits, [1, 0, 0, 0, 5])
    }

    // MARK: - Pages

    @MainActor
    func testAPageOnlyHandsTheGameItsWayOut() async {
        let rig = Rig(in: .menu, game: await makePlayableGame(for: self))
        XCTAssertTrue(rig.router.takesInMenus(.menuCancel))
        for action in InputAction.allCases where action != .menuCancel {
            XCTAssertFalse(rig.router.takesInMenus(action), action.rawValue)
        }
        for code in [Key.up, Key.down, Key.left, Key.right, Key.enter, Key.space, Key.w, Key.q, Key.e, Key.m, Key.f] {
            rig.tap(code)
        }
        XCTAssertEqual(rig.exits, [0, 0, 0, 0, 0])
        XCTAssertEqual(rig.state.moveInput, .zero)
        rig.hub.keyDown(Key.escape)
        rig.step()
        rig.step()
        XCTAssertEqual(rig.exits, [1, 0, 0, 0, 0])
    }

    @MainActor
    func testNothingIsRoutedBeforeTheSaveIsReady() {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let waiting = GameStateManager(saveURL: folder.appendingPathComponent("save.json"), automaticallyLoad: false)
        XCTAssertFalse(waiting.canPlay)
        for context in [InputContext.menu, .world, .dialogue, .arena] {
            let rig = Rig(in: context, game: waiting)
            XCTAssertFalse(rig.router.takesInMenus(.menuCancel))
            for code in [Key.escape, Key.w, Key.m, Key.f, Key.j, Key.space, Key.enter] { rig.tap(code) }
            XCTAssertEqual(rig.exits, [0, 0, 0, 0, 0], "\(context)")
            XCTAssertEqual(rig.state.moveInput, .zero)
            XCTAssertEqual(rig.state.combatDummy, RenderState.CombatDummyState())
        }
        let unwired = LegacyActionRouter()
        XCTAssertFalse(unwired.takesInMenus(.menuCancel))
        unwired.route(InputFrame(context: .menu))
    }

    // MARK: - The arena

    @MainActor
    func testArenaKeysReachTheCombatEntryPoints() async {
        let rig = Rig(in: .arena, game: await makePlayableGame(for: self))
        rig.hub.keyDown(Key.d)
        rig.step()
        XCTAssertEqual(rig.state.moveInput, SIMD2(1, 0))
        rig.hub.keyUp(Key.d)
        // The mouse and the wheel are the arena camera's, which the play session turns.
        let azimuth = rig.state.arenaViewAzimuth
        rig.hub.pointerMoved(by: SIMD2(20, 0))
        rig.hub.scrolled(by: 3)
        rig.step()
        XCTAssertEqual(rig.state.arenaViewAzimuth, azimuth)

        rig.tap(Key.j)
        XCTAssertTrue(rig.state.activeVFX.contains { $0.skillId == "combat_attack" })
        XCTAssertTrue(rig.state.isCombatEngaged)

        rig.tap(Key.k)
        XCTAssertEqual(rig.state.combatDummy.lastMessage, "跃起！")
        XCTAssertFalse(rig.state.character3DIsGrounded)

        let dodging = Rig(in: .arena, game: rig.game)
        dodging.hub.modifierChanged(Key.shiftRight, .pressed)
        dodging.step()
        XCTAssertEqual(dodging.state.combatDummy, RenderState.CombatDummyState(), "only the left Shift dodges")
        dodging.hub.modifierChanged(Key.shift, .pressed)
        dodging.step()
        XCTAssertEqual(dodging.state.combatDummy.lastMessage, "闪避！")

        let finishing = Rig(in: .arena, game: rig.game)
        finishing.tap(Key.space)
        XCTAssertTrue(finishing.state.activeVFX.contains { $0.skillId == "combat_ultimate" })

        finishing.state.combatDummy.hp = 7
        finishing.tap(Key.r)
        XCTAssertEqual(finishing.state.combatDummy, RenderState.CombatDummyState())
        XCTAssertFalse(finishing.state.isCombatEngaged)
        finishing.tap(Key.escape)
        XCTAssertEqual(finishing.backs, 1)

        // Road actions mean nothing here.
        for code in [Key.m, Key.f, Key.e, Key.q, Key.comma] { finishing.tap(code) }
        XCTAssertEqual(finishing.exits, [1, 0, 0, 0, 0])
    }

    /// While the arena is held, only the way out is heard.
    @MainActor
    func testAHeldArenaHearsOnlyTheWayOut() async {
        let arena = Rig(in: .arena, game: await makePlayableGame(for: self))
        arena.state.enterArenaPhase(.held)
        let azimuth = arena.state.arenaViewAzimuth
        arena.hub.pointerMoved(by: SIMD2(30, 0))
        arena.hub.modifierChanged(Key.shift, .pressed)
        for code in [Key.d, Key.j, Key.k, Key.space, Key.u, Key.r] { arena.hub.keyDown(code) }
        arena.step()
        arena.step()
        XCTAssertEqual(arena.state.moveInput, .zero)
        XCTAssertEqual(arena.state.arenaViewAzimuth, azimuth)
        XCTAssertEqual(arena.state.combatDummy, RenderState.CombatDummyState())
        XCTAssertEqual(arena.state.activeVFX.count, 0)
        XCTAssertTrue(arena.state.character3DIsGrounded)
        XCTAssertEqual(arena.exits, [0, 0, 0, 0, 0])
        arena.tap(Key.escape)
        XCTAssertEqual(arena.exits, [1, 0, 0, 0, 0])
    }

    @MainActor
    func testAttackAndJumpTogetherGuardUntilEitherIsLetGo() async {
        let rig = Rig(in: .arena, game: await makePlayableGame(for: self))
        rig.hub.keyDown(Key.j)
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.map(\.skillId), ["combat_attack"])
        rig.hub.keyDown(Key.k)
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.map(\.skillId), ["combat_attack", "block_start"])
        XCTAssertTrue(rig.state.character3DIsGrounded, "the second key completes the guard instead of jumping")
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.count, 2, "the guard starts once")

        rig.hub.keyUp(Key.j)
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.count, 0, "letting either key go ends it")
        rig.hub.keyDown(Key.j)
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.map(\.skillId), ["block_start"], "and pressing it again guards again")

        // Leaving the arena with the guard up ends it as well.
        rig.hub.setContext(.menu)
        rig.step()
        XCTAssertEqual(rig.state.activeVFX.count, 0)
    }

    /// A fallen traveller casts nothing, which shows each key reaching its own slot without playing a sound.
    @MainActor
    func testSkillKeysAskForTheirOwnSlots() async throws {
        let game = await makePlayableGame(for: self)
        let rig = Rig(in: .arena, game: game)
        rig.state.playerCombatHP = 0
        let names = try SkillSlot.allCases.map { try XCTUnwrap(game.equippedSkill(for: $0)?.name) }
        XCTAssertEqual(Set(names).count, 4)
        for (code, name) in zip([Key.u, Key.i, Key.o, Key.l], names) {
            rig.tap(code)
            XCTAssertEqual(rig.state.combatDummy.lastMessage, "濒死倒地，无法施放 \(name)。按 R 重置遭遇战")
        }
    }
}
