import GameKernel
import XCTest

final class HandsetAttentionTests: XCTestCase {
    private typealias Attention = HandsetAttention
    private typealias Hold = HandsetAttention.Hold
    private typealias Blockers = Set<HandsetAttention.Blocker>

    /// Every hold there is: on the desk, and each way of holding the phone up, raised or lowered.
    private static let holds: [Hold] = [.rest] + Attention.Raised.allCases.map { .raised($0) }
        + Attention.Raised.allCases.map { .lowered(from: $0) }
    /// Every set of things in progress: the power set of the blockers.
    private static let blockerSets: [Blockers] = Attention.Blocker.allCases.reduce([[]]) { sets, blocker in
        sets + sets.map { $0.union([blocker]) }
    }

    /// The moves as the design lists them, written out one by one.
    private static let moves: [Hold: [Attention.Request: Hold]] = [
        .rest: [.pickUp: .raised(.portrait)],
        .raised(.portrait): [.turnSideways: .raised(.focus), .lower: .lowered(from: .portrait)],
        .raised(.focus): [.bringCloser: .raised(.app), .lower: .lowered(from: .focus)],
        .raised(.app): [.moveBack: .raised(.focus), .lower: .lowered(from: .app)],
        .lowered(from: .portrait): [.raise: .raised(.portrait)],
        .lowered(from: .focus): [.raise: .raised(.focus)],
        .lowered(from: .app): [.raise: .raised(.app)],
    ]

    private enum Driver: CaseIterable { case player, story }

    private func outcome(of request: Attention.Request, from hold: Hold, by driver: Driver, blockers: Blockers)
        -> Result<Hold, HandsetFault> {
        var attention = Attention(hold: hold)
        do {
            switch driver {
            case .player: try attention.playerRequests(request, blockers: blockers)
            case .story: try attention.storyRequests(request, blockers: blockers)
            }
            return .success(attention.hold)
        } catch {
            XCTAssertEqual(attention.hold, hold, "a refused request leaves the phone where it was")
            return .failure(error)
        }
    }

    func testEveryRequestFromEveryHoldByEitherDriverUnderEveryBlockerFollowsTheTable() {
        XCTAssertEqual(Attention().hold, .rest, "the phone starts on the desk")
        var tally: [String: Int] = [:]
        for hold in Self.holds {
            for request in Attention.Request.allCases {
                for blockers in Self.blockerSets {
                    for driver in Driver.allCases {
                        let expected: Result<Hold, HandsetFault>
                        if let target = Self.moves[hold]?[request] {
                            // While anything blocks, the player moves nothing and nobody lowers the phone.
                            let refused = !blockers.isEmpty && (driver == .player || request == .lower)
                            expected = refused ? .failure(.blocked(hold, request, blockers)) : .success(target)
                        } else {
                            expected = .failure(.illegal(hold, request))
                        }
                        let actual = outcome(of: request, from: hold, by: driver, blockers: blockers)
                        XCTAssertEqual(actual, expected, "\(driver) asks \(request) of \(hold) with \(blockers)")
                        switch actual {
                        case .success: tally["moved", default: 0] += 1
                        case .failure(.blocked): tally["blocked", default: 0] += 1
                        case .failure(.illegal): tally["illegal", default: 0] += 1
                        }
                    }
                }
            }
        }
        // 7 holds, 6 requests, 4 sets of blockers, 2 drivers; 10 moves exist.
        XCTAssertEqual(Self.holds.count, 7)
        XCTAssertEqual(Self.blockerSets.count, 4)
        XCTAssertEqual(Set(Self.blockerSets).count, 4, "no set of blockers twice")
        XCTAssertEqual(tally, ["moved": 41, "blocked": 39, "illegal": 256])
    }

    func testThePlayerWalksOnlyWithThePhoneDownWhileStandingAndUnblocked() {
        for hold in Self.holds {
            for stance in FirstPersonRig.Stance.allCases {
                for blockers in Self.blockerSets {
                    let down: Bool
                    switch hold {
                    case .rest, .lowered: down = true
                    case .raised: down = false
                    }
                    XCTAssertEqual(Attention(hold: hold).allowsWalking(stance: stance, blockers: blockers),
                                   down && stance == .standing && blockers.isEmpty, "\(hold), \(stance), \(blockers)")
                }
            }
        }
    }

    func testAnEveningWithThePhone() throws {
        var phone = Attention()
        XCTAssertTrue(phone.allowsWalking(stance: .standing, blockers: []))
        XCTAssertFalse(phone.allowsWalking(stance: .seated, blockers: []), "seated at the desk, nobody walks")
        try phone.playerRequests(.pickUp, blockers: [])
        XCTAssertEqual(phone.hold, .raised(.portrait))
        XCTAssertThrowsError(try phone.playerRequests(.bringCloser, blockers: [])) { error in
            XCTAssertEqual(error as? HandsetFault, .illegal(.raised(.portrait), .bringCloser), "upright is not sideways")
        }
        try phone.playerRequests(.turnSideways, blockers: [])
        try phone.playerRequests(.bringCloser, blockers: [])
        XCTAssertEqual(phone.hold, .raised(.app))

        // Mending the roof is a purchase: until it is through, the player cannot put the phone away or move it back.
        for request in [Attention.Request.lower, .moveBack] {
            XCTAssertThrowsError(try phone.playerRequests(request, blockers: [.commit])) { error in
                XCTAssertEqual(error as? HandsetFault, .blocked(.raised(.app), request, [.commit]))
            }
        }
        XCTAssertFalse(phone.allowsWalking(stance: .standing, blockers: [.commit]))
        // The story takes the phone back to the feed when the purchase goes through, but cannot lower it meanwhile.
        XCTAssertThrowsError(try phone.storyRequests(.lower, blockers: [.commit])) { error in
            XCTAssertEqual(error as? HandsetFault, .blocked(.raised(.app), .lower, [.commit]))
        }
        try phone.storyRequests(.moveBack, blockers: [.commit])
        XCTAssertEqual(phone.hold, .raised(.focus))

        // During the warning the phone stays up; afterwards it goes into the lap and comes back up to the feed.
        XCTAssertThrowsError(try phone.playerRequests(.lower, blockers: [.scriptedWarning]))
        try phone.playerRequests(.lower, blockers: [])
        XCTAssertEqual(phone.hold, .lowered(from: .focus))
        XCTAssertTrue(phone.allowsWalking(stance: .standing, blockers: []))
        XCTAssertFalse(phone.allowsWalking(stance: .standing, blockers: [.scriptedWarning]))
        XCTAssertThrowsError(try phone.playerRequests(.lower, blockers: [])) { error in
            XCTAssertEqual(error as? HandsetFault, .illegal(.lowered(from: .focus), .lower), "it is down already")
        }
        try phone.playerRequests(.raise, blockers: [])
        XCTAssertEqual(phone.hold, .raised(.focus))
        XCTAssertThrowsError(try phone.storyRequests(.pickUp, blockers: [])) { error in
            XCTAssertEqual(error as? HandsetFault, .illegal(.raised(.focus), .pickUp), "the story too keeps to the table")
        }
    }
}
