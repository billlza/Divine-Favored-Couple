import Foundation
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class JourneyClothTests: XCTestCase {
    func testResponsesStaySeparateDuringSubframeInterpolation() throws {
        typealias W = SIMD2<Float>
        let open = W(1, 0)
        var cast = Array(repeating: [W](repeating: .zero, count: 9), count: 4)
        for bed in 0..<4 { cast[bed][2 * bed + 1] = open }
        let schedule = try JourneyMorph.Responses.schedule(cast, count: 9)
        XCTAssertEqual(schedule, [0, 0, 1, 1, 2, 2, 3, 3, nil])
        XCTAssertEqual(MemoryLayout<JourneyMorph.Uniforms>.stride, 4 * MemoryLayout<SIMD4<Float>>.stride)
        XCTAssertEqual(JourneyMorph.Purpose.swallow(2).joint, "Bed 3 | expression")
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .fourPatients), .rounds)
        XCTAssertEqual(JourneyMorph.Purpose.expression(for: .fourPatients), .care)
        XCTAssertThrowsError(try JourneyMorph.Responses.schedule(Array(cast.dropLast()), count: 9))
        XCTAssertThrowsError(try JourneyMorph.Responses.schedule(cast, count: 8))
        XCTAssertThrowsError(try JourneyMorph.Responses.schedule(cast, count: 482))
        // Separate at the keyframes but overlapping halfway from tick 1 to 2.
        cast[1][2] = open
        XCTAssertThrowsError(try JourneyMorph.Responses.schedule(cast, count: 9))
        cast[1][1] = open
        XCTAssertThrowsError(try JourneyMorph.Responses.schedule(cast, count: 9))
    }

    private let curve: [SIMD2<Float>] = [.zero, [1, 0], [0, 1]]
    private let sample: [Float] = [0.12, 0, 0, 0, 0, 0, 1, 0, 0, 0.21, 0, 0, 0, 0, 1, 0]

    private func check(purpose: JourneyMorph.Purpose = .collapse, joint: String = "Tang | stride",
                       track: Int = 0, first: Int = 1, count: Int = 3, targets: Data? = nil,
                       weights: [SIMD2<Float>]? = nil, corners: [UInt32] = [1, 2, 3, 0, 0, 0]) throws {
        let point = [0,0,0,0,0,0,1]
        let bone: [String: Any] = ["name": joint, "pivot": [0,0,0], "samples": [point, point, point]]
        let clip: [String: Any] = ["tracks": [bone], "fps": 24, "still": 0, "radius": 2, "focus": [0,0,0]]
        let motion = try JSONDecoder().decode(JourneyMotion.self, from: JSONSerialization.data(withJSONObject: clip))
        let data = (sample + sample + sample).withUnsafeBytes { Data($0) }
        let binding = JourneyMorph.Binding(track: track, firstVertex: first, vertexCount: count,
                                           targets: targets ?? data, weights: weights ?? curve)
        let parts = [
            CangyunRuntimeScene.Part(anchor: .sequence, track: 0, glance: nil, blink: nil, start: 0, count: 3, material: 0),
            CangyunRuntimeScene.Part(anchor: nil, track: nil, glance: nil, blink: nil, start: 3, count: 3, material: 1)
        ]
        let vertices = Data(count: WalkVertexLayout.painted.byteCount * 4)
        let indices = corners.withUnsafeBytes { Data($0) }
        try binding.validate(for: purpose, motion: motion, parts: parts, vertices: vertices, indices: indices)
    }

    func testFingerClosureTraversesTheKnucklesBeforeAndAfterContact() throws {
        typealias Weights = SIMD2<Float>
        func verify(_ poses: [Weights], fps: Int = 24) throws {
            let binding = JourneyMorph.Binding(track: 0, firstVertex: 0, vertexCount: 3,
                                               targets: Data(), weights: poses)
            try binding.validateGrip(fps: fps)
        }
        let first = (0...10).map { Weights(Float($0) / 10, 0) }
        let second = (1...10).map { step in
            let t = Float(step) / 10
            return Weights(1 - t, t)
        }
        let closing = first + second
        let complete = closing + closing.reversed()
        XCTAssertNoThrow(try verify(complete))
        XCTAssertThrowsError(try verify(complete, fps: 30))
        XCTAssertThrowsError(try verify(closing + [.zero]))
        XCTAssertThrowsError(try verify(Array(complete.dropFirst())))
        XCTAssertThrowsError(try verify(first + first.reversed()))
        XCTAssertThrowsError(try verify(complete + complete))
        var missing = complete
        missing[14] = Weights(0.51, 0.4)
        XCTAssertThrowsError(try verify(missing))
        missing[14] = Weights(.nan, 0)
        XCTAssertThrowsError(try verify(missing))
        XCTAssertEqual(JourneyMorph.Purpose.grip(for: .wallStrike), .clench)
        XCTAssertNil(JourneyMorph.Purpose.grip(for: .ghostDisc))
    }

    func testWalkingFoldsAlternateAcrossTheWholeAscentAndProcession() throws {
        typealias Pose = SIMD2<Float>
        func verify(_ steps: Int, _ weights: [Pose]) throws {
            let binding = JourneyMorph.Binding(track: 0, firstVertex: 0, vertexCount: 3,
                                              targets: Data(), weights: weights)
            try binding.validateWalk(steps: steps, fps: 24)
        }
        let rise: [Float] = [0, 0.25, 0.5, 0.84, 1, 1, 0.75, 0.43, 0.16, 0]
        let left = rise.map { Pose($0, 0) }
        let right = rise.map { Pose(0, $0) }
        let pair = left + right
        let ascent = Array(repeating: pair, count: 9).flatMap { $0 }
        let procession = Array(repeating: pair, count: 16).flatMap { $0 }
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .soulLamp), .seeking)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .mutedJade), .seeking)
        XCTAssertEqual(JourneyMorph.Purpose.expression(for: .mutedJade), .quietQuery)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .partingBank), .withdrawal)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .yaochiGarden), .ascent)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .yaochiElixir), .procession)
        try verify(18, ascent)
        try verify(32, procession)
        XCTAssertThrowsError(try verify(32, ascent))
        XCTAssertThrowsError(try verify(18, procession))
        XCTAssertThrowsError(try verify(2, left + left))
        XCTAssertThrowsError(try verify(2, right + left))
        var crossed = pair
        crossed[2].y = 0.13
        XCTAssertThrowsError(try verify(2, crossed))
        var cut = pair
        cut.remove(at: 2)
        XCTAssertThrowsError(try verify(2, cut))
    }

    func testSharpRiseLeavesRoomForExactlyTwoSteps() throws {
        typealias Weight = SIMD2<Float>
        func validate(_ weights: [Weight]) throws {
            let rig = JourneyMorph.Binding(track: 0, firstVertex: 0, vertexCount: 3, targets: Data(), weights: weights)
            try rig.validateRise(fps: 24, urgent: true)
        }
        var poses = [Weight](repeating: .zero, count: 361)
        for i in 0..<182 { poses[i].x = min(1, Float(182 - i) / 20) }
        for frame in [195, 205] {
            for d in -4...4 { poses[frame + d].y = 1 - Float(abs(d)) / 4 }
        }
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .twoLamps), .urgentRise)
        XCTAssertEqual(JourneyMorph.Purpose.expression(for: .twoLamps), .summons)
        XCTAssertEqual(JourneyMorph.Purpose.companionExpression(for: .twoLamps), .failureReport)
        try validate(poses)
        for index in [0, 158, 172, 185, 195, 205, 215, 292] {
            var changed = poses
            if index < 185 { changed[index].x -= 0.12 } else { changed[index].y = 0.17 }
            XCTAssertThrowsError(try validate(changed))
        }
        XCTAssertThrowsError(try validate(Array(poses.dropLast())))
    }

    func testSeatAndDoorStopMustLeadToTwoCompleteWalks() throws {
        typealias Weight = SIMD2<Float>
        func validate(_ weights: [Weight]) throws {
            let binding = JourneyMorph.Binding(track: 0, firstVertex: 0, vertexCount: 3, targets: Data(), weights: weights)
            try binding.validateRise(fps: 24)
        }
        var weights = [Weight](repeating: .zero, count: 409)
        for i in 0..<200 { weights[i].x = min(1, Float(200-i)/32) }
        for frame in [217, 227, 237, 247, 294, 304, 314, 324, 334, 344] {
            for d in -4...4 { weights[frame+d].y = 1 - Float(abs(d))/4 }
        }
        try validate(weights)
        for frame in [178, 232, 264, 348, 379] {
            var broken = weights
            broken[frame] = [0, 1]
            XCTAssertThrowsError(try validate(broken))
        }
        var fewer = weights
        for i in 213...221 { fewer[i] = .zero }
        XCTAssertThrowsError(try validate(fewer))
        XCTAssertThrowsError(try validate(Array(weights.dropLast())))
    }

    func testGivingThanksRequiresThreeSupportedBowsAndAFullRecovery() throws {
        let standing = SIMD2<Float>.zero
        let knees = SIMD2<Float>(1, 0)
        let contact = SIMD2<Float>(0, 1)
        func clip(bows: Int = 3, hold: Int = 9, rise: Bool = true) -> JourneyMorph.Binding {
            var poses: [SIMD2<Float>] = [standing]
            func move(_ a: SIMD2<Float>, _ b: SIMD2<Float>) {
                for step in 1...16 { poses.append(a + (b-a) * Float(step) / 16) }
            }
            move(standing, knees)
            for _ in 0..<bows {
                move(knees, contact)
                poses.append(contentsOf: repeatElement(contact, count: hold))
                move(contact, knees)
            }
            if rise { move(knees, standing) }
            return JourneyMorph.Binding(track: 0, firstVertex: 0, vertexCount: 3,
                                        targets: Data(), weights: poses)
        }
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .danRuins), .prostration)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .arenaFinal), .collapse)
        XCTAssertNil(JourneyMorph.Purpose.garment(for: .swordTomb))
        try clip().validateBows(fps: 24)
        XCTAssertEqual(JourneyMorph.Purpose.garment(for: .reversedRite), .offering)
        try clip(bows: 1, rise: false).validateBows(fps: 24, offering: true)
        for invalid in [clip(bows: 1), clip(bows: 2, rise: false), clip(bows: 1, hold: 0, rise: false)] {
            XCTAssertThrowsError(try invalid.validateBows(fps: 24, offering: true))
        }
        for invalid in [clip(bows: 2), clip(bows: 4), clip(hold: 1), clip(rise: false)] {
            XCTAssertThrowsError(try invalid.validateBows(fps: 24))
        }
        XCTAssertThrowsError(try check(purpose: .prostration))
        XCTAssertThrowsError(try check(purpose: .prostration, joint: "Zhou | silk"))
    }

    func testSpeechCannotBorrowTheStrideOrTheClothRange() throws {
        let joint = "Broadcast | expression"
        let pose: [Float] = [0.011, 0, 0, 0, 0, 0, 1, 0, 0, 0.004, 0, 0, 0, 0, 1, 0]
        let bytes = (pose + pose + pose).withUnsafeBytes { Data($0) }
        try check(purpose: .speech, joint: joint, targets: bytes)
        try check(purpose: .counsel, joint: "Su | expression", targets: bytes)
        try check(purpose: .astonishment, joint: "Zhang | expression", targets: bytes)
        XCTAssertThrowsError(try check(purpose: .astonishment, joint: "Su | expression", targets: bytes))
        XCTAssertThrowsError(try check(purpose: .counsel, joint: "Zhang | expression", targets: bytes))
        try check(purpose: .protest, joint: "Danyun | expression", targets: bytes)
        XCTAssertThrowsError(try check(purpose: .counsel, joint: joint, targets: bytes))
        XCTAssertThrowsError(try check(purpose: .protest, joint: "Su | expression", targets: bytes))
        XCTAssertThrowsError(try check(purpose: .speech, targets: bytes))
        XCTAssertThrowsError(try check(purpose: .speech, joint: joint))
        XCTAssertThrowsError(try check(joint: joint, targets: bytes))
        var flat = pose
        flat[9] = 0.001
        let still = (flat + flat + flat).withUnsafeBytes { Data($0) }
        XCTAssertThrowsError(try check(purpose: .speech, joint: joint, targets: still))
    }

    func testEveryCornerBelongsToExactlyOneSideOfTheBinding() throws {
        try check()
        XCTAssertThrowsError(try check(track: -1))
        XCTAssertThrowsError(try check(first: Int.max))
        XCTAssertThrowsError(try check(count: Int.max))
        XCTAssertThrowsError(try check(corners: [1, 2, 0, 0, 0, 0]))
        XCTAssertThrowsError(try check(corners: [1, 2, 3, 0, 3, 0]))
        XCTAssertThrowsError(try check(corners: [1, 2, 2, 0, 0, 0]))
    }

    func testOnlyFiniteWeightsInTheRestGatherSettleTriangleAreAccepted() throws {
        XCTAssertThrowsError(try check(weights: [.zero, [1, 0]]))
        XCTAssertThrowsError(try check(weights: [[0.1, 0], [1, 0], [0, 1]]))
        for w: SIMD2<Float> in [[-0.1, 1], [0.2, 1], [0, 0], [.nan, 1], [0, .infinity]] {
            XCTAssertThrowsError(try check(weights: [.zero, [1, 0], w]))
        }
    }

    func testRejectsPaddingWrongHemisphereBrokenNormalsAndOversizedDisplacement() throws {
        XCTAssertThrowsError(try check(targets: Data(count: 191)))
        for (index, value): (Int, Float) in [(0, .nan), (0, 4), (3, 1), (14, -1), (14, 0.62), (15, 1)] {
            var values = sample + sample + sample
            values[16 + index] = value
            XCTAssertThrowsError(try check(targets: values.withUnsafeBytes { Data($0) }))
        }
    }
}
