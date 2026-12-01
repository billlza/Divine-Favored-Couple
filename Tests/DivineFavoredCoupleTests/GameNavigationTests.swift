import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

final class GameNavigationTests: XCTestCase {
    func testChildFoliosReturnToTheirActualCaller() {
        var navigation = GameNavigation()
        navigation.open(.menu)
        navigation.open(.panel(.settings))
        navigation.open(.panel(.renderTuning))
        navigation.back()
        XCTAssertEqual(navigation.current, .panel(.settings))
        navigation.back()
        XCTAssertEqual(navigation.current, .menu)
        navigation.open(.journey)
        let firstVisit = navigation.visit
        navigation.open(.journey)
        XCTAssertEqual(navigation.visit, firstVisit)
        navigation.back()
        XCTAssertEqual(navigation.current, .menu)
        navigation.open(.journey)
        XCTAssertNotEqual(navigation.visit, firstVisit)
        navigation.resume()
        XCTAssertNil(navigation.current)
        navigation.open(.journey)
        navigation.back()
        XCTAssertNil(navigation.current)
    }

    /// What each key means, asked the way the game asks: key code, then binding, then context.
    private func action(_ code: UInt16, in context: InputContext) -> InputAction? {
        MacKeyCodeMap.key(for: code).flatMap { InputBindings.defaults.action(for: .key($0), in: context) }
    }

    func testWalkingRetainsCameraAndMenuBindingsWithoutEnablingCombatInput() {
        let walking: [UInt16: InputAction] = [
            Key.a: .moveLeft, Key.s: .moveBack, Key.d: .moveRight, Key.w: .moveForward,
            Key.left: .moveLeft, Key.right: .moveRight, Key.down: .moveBack, Key.up: .moveForward,
            Key.q: .cameraRecentre, Key.f: .interact, Key.e: .interact, Key.comma: .openSettings,
            Key.m: .openAtlas, Key.escape: .pause,
        ]
        XCTAssertEqual(walking.count, 14)
        for (code, expected) in walking {
            XCTAssertEqual(action(code, in: .world), expected, "key \(code)")
        }
        // J K U I O L, 1–4, Space and H mean nothing on the road.
        for code in [Key.j, Key.k, Key.u, Key.i, Key.o, Key.l, Key.one, Key.two, Key.three, Key.four, Key.space, Key.h] {
            XCTAssertNil(action(code, in: .world), "key \(code)")
        }
        // Shift hurries the traveller on the road and dodges in the arena.
        XCTAssertEqual(action(Key.shift, in: .world), .sprint)
        XCTAssertEqual(action(Key.shiftRight, in: .world), .sprint)
        XCTAssertEqual(action(Key.shift, in: .arena), .arenaDodge)
        XCTAssertNil(action(Key.shiftRight, in: .arena))

        let arenaOnly = InputContext.arena.actions.actions.filter { !InputContext.world.actions.contains($0) }
        XCTAssertEqual(arenaOnly, [.arenaAttack, .arenaJump, .arenaDodge, .arenaUltimate, .arenaSkill1,
                                   .arenaSkill2, .arenaSkill3, .arenaSkill4, .arenaReset])
        for code in UInt16.min...UInt16.max {
            if let found = action(code, in: .world) {
                XCTAssertFalse(arenaOnly.contains(found), "key \(code) reaches \(found) on the road")
            }
        }
    }

    /// The same question asked of the running hub: on the road no key produces a frame with an arena action in it.
    @MainActor
    func testNoKeyReachesTheArenaFromTheRoad() {
        let hub = makeHub(in: .world)
        var heard = ActionSet()
        for code in Key.positions {
            hub.keyDown(code)
            let frame = hub.advance(by: 1 / 60)
            heard.formUnion(frame.pressed)
            XCTAssertEqual(frame.pressed, frame.down, "key \(code)")
            hub.keyUp(code)
            XCTAssertEqual(hub.advance(by: 1 / 60).down, [], "key \(code)")
        }
        XCTAssertEqual(heard, [.moveForward, .moveBack, .moveLeft, .moveRight, .sprint, .walkToggle, .interact,
                               .cameraRecentre, .openAtlas, .openSettings, .pause])

        let arena = makeHub(in: .arena)
        var fought = ActionSet()
        for code in Key.positions {
            arena.keyDown(code)
            fought.formUnion(arena.advance(by: 1 / 60).pressed)
            arena.keyUp(code)
        }
        XCTAssertEqual(fought, [.moveForward, .moveBack, .moveLeft, .moveRight, .arenaAttack, .arenaJump, .arenaDodge,
                                .arenaUltimate, .arenaSkill1, .arenaSkill2, .arenaSkill3, .arenaSkill4, .arenaReset,
                                .pause])
    }
}

