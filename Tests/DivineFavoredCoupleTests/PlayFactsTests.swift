import GameKernel
import XCTest
@testable import DivineFavoredCoupleApp

final class PlayFactsTests: XCTestCase {
    private typealias Scene = PlayModeMachine.Scene
    private typealias Activity = PlayModeMachine.Activity
    private typealias Overlay = PlayModeMachine.Overlay

    private static let pages: [GamePage?] = [nil, .menu, .journey, .keepsake, .streetConversation, .rentalReplay,
                                           .encounter(.onward(CangyunJourney.stops[0]))]
        + PanelType.allCases.map { .panel($0) }

    private static func choice(rental: Bool, dismissable: Bool) -> StoryChoice {
        StoryChoice(id: "choice", title: "抉择", body: "……", options: [StoryChoice.Option(id: "a", title: "甲", description: "")],
                    dismissLabel: dismissable ? "稍后再说" : nil, checkpoint: rental ? .openPhone : nil)
    }

    /// No story, then a rental and a plain choice, each with and without a way to set it aside.
    private static let choices: [StoryChoice?] = [nil] + [true, false].flatMap { rental in
        [true, false].map { choice(rental: rental, dismissable: $0) }
    }

    /// The rule the game view used for whether the atlas may open, copied as it stood.
    private func formerCanBrowse(choice: StoryChoice?, onTheRoad: Bool, committing: Bool, page: GamePage?) -> Bool {
        let story = onTheRoad ? nil : choice
        return !committing && (story == nil || story?.dismissLabel != nil) &&
            (page == nil || page == .menu || page == .journey || page == .keepsake)
    }

    func testTheAtlasOpensExactlyWhenTheGameViewUsedToLetIt() {
        var cells = 0
        for onTheRoad in [false, true] {
            for choice in Self.choices {
                for writing in [false, true] {
                    for committing in [false, true] {
                        for page in Self.pages {
                            for canPlay in [false, true] {
                                let facts = PlayFacts(
                                    canPlay: canPlay, page: page, committingChoice: committing,
                                    story: PlayFacts.story(showing: choice, writingRentalChoice: writing, onTheRoad: onTheRoad))
                                XCTAssertEqual(facts.allowsAtlas, formerCanBrowse(
                                    choice: choice, onTheRoad: onTheRoad, committing: committing, page: page),
                                               "road \(onTheRoad), \(String(describing: choice)), writing \(writing), "
                                               + "committing \(committing), \(String(describing: page)), canPlay \(canPlay)")
                                cells += 1
                            }
                        }
                    }
                }
            }
        }
        XCTAssertEqual(cells, 2 * 5 * 2 * 2 * (7 + PanelType.allCases.count) * 2)
    }

    /// The rule the game view used for whether the world was in front, copied as it stood.
    private func formerWorldVisible(choice: StoryChoice?, onTheRoad: Bool, writing: Bool, page: GamePage?) -> Bool {
        let story = onTheRoad ? nil : choice
        return page == nil && story == nil && !writing
    }

    /// The scene is in front exactly when the game view used to show the world. A rental decision is written only
    /// from the rental room, which is never shown on the road, so that combination does not occur.
    func testTheSceneIsInFrontExactlyWhenTheGameViewShowedTheWorld() {
        var cells = 0
        for onTheRoad in [false, true] {
            for choice in Self.choices {
                for writing in [false, true] where !(onTheRoad && writing) {
                    for committing in [false, true] {
                        for page in Self.pages {
                            let facts = PlayFacts(
                                canPlay: true, page: page, committingChoice: committing,
                                story: PlayFacts.story(showing: choice, writingRentalChoice: writing, onTheRoad: onTheRoad))
                            XCTAssertEqual(facts.sceneInFront, formerWorldVisible(
                                choice: choice, onTheRoad: onTheRoad, writing: writing, page: page),
                                           "road \(onTheRoad), \(String(describing: choice)), writing \(writing), "
                                           + "committing \(committing), \(String(describing: page))")
                            cells += 1
                        }
                    }
                }
            }
        }
        XCTAssertEqual(cells, 3 * 5 * 2 * (7 + PanelType.allCases.count))
    }

    func testTheStoryShownIsTheRoomsTheChoicesOrNoneAndNeverOnTheRoad() {
        let rental = Self.choice(rental: true, dismissable: false), aside = Self.choice(rental: false, dismissable: true)
        XCTAssertEqual(PlayFacts.story(showing: nil, writingRentalChoice: false, onTheRoad: false), .none)
        XCTAssertEqual(PlayFacts.story(showing: rental, writingRentalChoice: false, onTheRoad: false), .rental(dismissable: false))
        XCTAssertEqual(PlayFacts.story(showing: aside, writingRentalChoice: false, onTheRoad: false), .choice(dismissable: true))
        // While a rental decision is being written the room stays, even after the choice has been retracted.
        XCTAssertEqual(PlayFacts.story(showing: aside, writingRentalChoice: true, onTheRoad: false), .rental(dismissable: true))
        XCTAssertEqual(PlayFacts.story(showing: nil, writingRentalChoice: true, onTheRoad: false), .rental(dismissable: true))
        for choice in Self.choices {
            for writing in [false, true] {
                XCTAssertEqual(PlayFacts.story(showing: choice, writingRentalChoice: writing, onTheRoad: true), .none)
            }
        }
    }

    /// The table every page, story and place maps to. An overlay is opaque only where its backdrop is.
    func testEveryPageStoryAndPlaceHasItsSceneActivityAndOverlay() {
        let stories: [PlayFacts.StoryLayer] = [.none, .choice(dismissable: true), .choice(dismissable: false),
                                               .rental(dismissable: true), .rental(dismissable: false)]
        for onTheRoad in [false, true] {
            let current: Scene = onTheRoad ? .world : .arena
            for story in stories {
                for page in Self.pages {
                    for host in PlayModeMachine.Host.allCases {
                        let label = "road \(onTheRoad), \(story), \(String(describing: page)), \(host)"
                        let closed = PlayFacts(canPlay: false, page: page, committingChoice: false, story: story)
                            .machine(onTheRoad: onTheRoad, host: host)
                        XCTAssertEqual(closed, PlayModeMachine(scene: .title, activity: .roaming, overlay: .opaque, host: host),
                                       label)

                        let machine = PlayFacts(canPlay: true, page: page, committingChoice: false, story: story)
                            .machine(onTheRoad: onTheRoad, host: host)
                        XCTAssertEqual(machine.host, host, label)
                        let expected: (Scene, Activity, Overlay)
                        if case .rental = story {
                            expected = (.room, .roaming, .opaque)
                        } else {
                            switch page {
                            case .menu?, .journey?, .keepsake?, .rentalReplay?: expected = (current, .roaming, .opaque)
                            case .panel?, .encounter?: expected = (current, .roaming, .translucent)
                            case .streetConversation?: expected = (current, .conversation, .none)
                            case nil:
                                if case .choice = story { expected = (current, .roaming, .translucent) }
                                else { expected = (current, .roaming, .none) }
                            }
                        }
                        XCTAssertEqual(machine.scene, expected.0, label)
                        XCTAssertEqual(machine.activity, expected.1, label)
                        XCTAssertEqual(machine.overlay, expected.2, label)
                    }
                }
            }
        }
    }

    func testWhatEachSituationRunsAndListensTo() {
        func directive(_ page: GamePage?, _ story: PlayFacts.StoryLayer = .none, road: Bool = true,
                       host: PlayModeMachine.Host = .active) -> PlayDirective {
            PlayFacts(canPlay: true, page: page, committingChoice: false, story: story).machine(onTheRoad: road, host: host).directive
        }
        // Walking the road and playing the arena.
        XCTAssertEqual(directive(nil), PlayDirective(simulationRuns: true, ambienceRuns: true, pointerWanted: true,
                                                     inputContext: .world))
        XCTAssertEqual(directive(nil, road: false), PlayDirective(simulationRuns: true, ambienceRuns: true,
                                                                  pointerWanted: true, inputContext: .arena))
        // A panel or a story choice holds play while the world keeps moving behind it.
        XCTAssertEqual(directive(.panel(.settings)), PlayDirective(simulationRuns: false, ambienceRuns: true,
                                                                   pointerWanted: false, inputContext: .menu))
        XCTAssertEqual(directive(nil, .choice(dismissable: false), road: false),
                       PlayDirective(simulationRuns: false, ambienceRuns: true, pointerWanted: false, inputContext: .menu))
        // A page that hides the world holds everything.
        XCTAssertEqual(directive(.journey), PlayDirective(simulationRuns: false, ambienceRuns: false, pointerWanted: false,
                                                          inputContext: .menu))
        // The conversation keeps the pointer and listens for the dialogue's keys.
        XCTAssertEqual(directive(.streetConversation), PlayDirective(simulationRuns: true, ambienceRuns: true,
                                                                     pointerWanted: true, inputContext: .dialogue))
        // A window that is not being used runs nothing and takes nothing.
        XCTAssertEqual(directive(nil, host: .inactive), PlayDirective(simulationRuns: false, ambienceRuns: false,
                                                                      pointerWanted: false, inputContext: .world))
    }
}
