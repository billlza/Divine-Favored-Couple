import GameKernel
import XCTest

final class PlayModeTests: XCTestCase {
    private typealias Machine = PlayModeMachine

    private func directive(_ scene: Machine.Scene, _ activity: Machine.Activity = .roaming,
                           _ overlay: Machine.Overlay = .none, _ host: Machine.Host = .active) -> PlayDirective {
        Machine(scene: scene, activity: activity, overlay: overlay, host: host).directive
    }

    private func expect(_ directive: PlayDirective, simulation: Bool, ambience: Bool, pointer: Bool, _ context: InputContext,
                        file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(directive, PlayDirective(simulationRuns: simulation, ambienceRuns: ambience, pointerWanted: pointer,
                                                inputContext: context), file: file, line: line)
    }

    func testAGameStartsOnItsTitleWithoutTheWindowsAttention() {
        let machine = Machine()
        XCTAssertEqual(machine.scene, .title)
        XCTAssertEqual(machine.activity, .roaming)
        XCTAssertEqual(machine.overlay, .none)
        XCTAssertEqual(machine.host, .inactive)
        expect(machine.directive, simulation: false, ambience: false, pointer: false, .menu)
    }

    func testRoamingRunsEverythingInTheScenesOwnContext() {
        expect(directive(.world), simulation: true, ambience: true, pointer: true, .world)
        expect(directive(.room), simulation: true, ambience: true, pointer: true, .room)
        expect(directive(.arena), simulation: true, ambience: true, pointer: true, .arena)
        // The title screen is a menu over a living backdrop: there is nobody in it to simulate.
        for activity in Machine.Activity.allCases {
            expect(directive(.title, activity), simulation: false, ambience: true, pointer: false, .menu)
        }
    }

    func testConversationsAndScriptedPassagesKeepRunningInTheirOwnContexts() {
        for scene in [Machine.Scene.world, .room, .arena] {
            expect(directive(scene, .conversation), simulation: true, ambience: true, pointer: true, .dialogue)
            expect(directive(scene, .cinematic), simulation: true, ambience: true, pointer: true, .cinematic)
        }
    }

    func testATranslucentOverlayHoldsTheSimulationButNotTheWorldAroundIt() {
        for scene in Machine.Scene.allCases {
            for activity in Machine.Activity.allCases {
                expect(directive(scene, activity, .translucent), simulation: false, ambience: true, pointer: false, .menu)
                expect(directive(scene, activity, .opaque), simulation: false, ambience: false, pointer: false, .menu)
            }
        }
    }

    func testLosingTheWindowsAttentionPausesEverythingAndLetsThePointerGo() {
        for scene in Machine.Scene.allCases {
            for activity in Machine.Activity.allCases {
                for overlay in Machine.Overlay.allCases {
                    let attended = directive(scene, activity, overlay, .active)
                    let unattended = directive(scene, activity, overlay, .inactive)
                    expect(unattended, simulation: false, ambience: false, pointer: false, attended.inputContext)
                }
            }
        }
    }

    func testTheRegionsChangeIndependentlyAndComeBackAsTheyWere() {
        var machine = Machine(scene: .world, activity: .conversation, overlay: .none, host: .active)
        expect(machine.directive, simulation: true, ambience: true, pointer: true, .dialogue)

        // The journal opens over the conversation, then the window loses focus, and both are undone in the other order.
        machine.overlay = .translucent
        expect(machine.directive, simulation: false, ambience: true, pointer: false, .menu)
        machine.host = .inactive
        expect(machine.directive, simulation: false, ambience: false, pointer: false, .menu)
        XCTAssertEqual(machine.activity, .conversation)
        XCTAssertEqual(machine.scene, .world)
        machine.overlay = .none
        expect(machine.directive, simulation: false, ambience: false, pointer: false, .dialogue)
        machine.host = .active
        expect(machine.directive, simulation: true, ambience: true, pointer: true, .dialogue)

        machine.activity = .roaming
        expect(machine.directive, simulation: true, ambience: true, pointer: true, .world)
        machine.scene = .room
        expect(machine.directive, simulation: true, ambience: true, pointer: true, .room)
        machine.overlay = .opaque
        machine.scene = .title
        machine.overlay = .none
        expect(machine.directive, simulation: false, ambience: true, pointer: false, .menu)
    }

    func testNoCombinationAsksForAnythingThatContradictsItself() {
        var seen = 0
        for scene in Machine.Scene.allCases {
            for activity in Machine.Activity.allCases {
                for overlay in Machine.Overlay.allCases {
                    for host in Machine.Host.allCases {
                        let result = directive(scene, activity, overlay, host)
                        let name = "\(scene) \(activity) \(overlay) \(host)"
                        seen += 1
                        if result.pointerWanted {
                            XCTAssertTrue(result.inputContext.capturesPointer, name)
                            XCTAssertTrue(result.simulationRuns, name)
                        }
                        if result.simulationRuns {
                            XCTAssertTrue(result.ambienceRuns, name)
                            XCTAssertNotEqual(result.inputContext, .menu, name)
                            XCTAssertEqual(host, .active, name)
                            XCTAssertEqual(overlay, .none, name)
                        }
                        if overlay != .none { XCTAssertEqual(result.inputContext, .menu, name) }
                        XCTAssertEqual(result.ambienceRuns, host == .active && overlay != .opaque, name)
                    }
                }
            }
        }
        XCTAssertEqual(seen, 72)
    }
}
