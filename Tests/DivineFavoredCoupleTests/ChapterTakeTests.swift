import Foundation
import GameKernel
import XCTest
import simd
@testable import DivineFavoredCoupleApp

@MainActor
final class ChapterTakeTests: XCTestCase {
    private func packet(_ district: String = "tianquan") throws -> ChapterTake {
        struct Motion: Decodable { let heroine: ChapterTake }
        struct Packet: Decodable { let motion: Motion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: district + ".runtime", withExtension: "json"))
        return try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion.heroine
    }

    func testNeedleworkKeepsBothPinchesAndSitsThroughTheSecondPull() throws {
        let take = try packet("needle_light")
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json"))
        let skeleton = try Data(contentsOf: url)
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self, from: skeleton)
        try take.validate(rigData: skeleton, expecting: .stitching)
        XCTAssertThrowsError(try take.validate(rigData: skeleton, expecting: .meditation))
        XCTAssertNotNil(take.costume)
        XCTAssertEqual(take.sample(at: 37)?.frame, 480)
        for side in ["L", "R"] {
            let slot = try XCTUnwrap(rig.bones.firstIndex { $0.name == "index_2_" + side })
            let bend = take.clip.frames[360][slot]
            let rest = rig.bones[slot].rest
            XCTAssertGreaterThan(simd_distance(rest.position, bend.position), 0.001)
            for other in [rest, .init(translation: rest.translation, rotation: bend.rotation)] {
                var frames = take.clip.frames
                frames[360][slot] = other
                let altered = ChapterTake(origin: take.origin, facing: take.facing, rigSHA256: take.rigSHA256,
                    clip: .init(name: take.clip.name, fps: take.clip.fps, frames: frames), costume: take.costume)
                XCTAssertThrowsError(try altered.validate(rigData: skeleton, expecting: .stitching))
            }
        }
        var standing = take
        standing.costume = nil
        XCTAssertThrowsError(try standing.validate(rigData: skeleton, expecting: .stitching))
        XCTAssertLessThan(NeedleExpression(at: 10.13).lids, NeedleExpression(at: 3.77).lids)
        for i in 0...480 {
            let face = NeedleExpression(at: Float(i) / 24)
            XCTAssertTrue((0...1).contains(face.lids))
            XCTAssertEqual(face.weights.y, 0)
        }
    }

    func testFistKeepsTheMeasuredCreasesAndDoesNotRelaxTheOtherBones() throws {
        let take = try packet("spirit_sight")
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json"))
        let skeleton = try Data(contentsOf: url)
        let rig = try JSONDecoder().decode(CharacterRigAnimation.self, from: skeleton)
        try take.validate(rigData: skeleton, expecting: .warning)
        let index = try XCTUnwrap(rig.bones.firstIndex { $0.name == "index_1_R" })
        let rest = rig.bones[index].rest
        let curled = take.clip.frames[88][index]
        XCTAssertGreaterThan(simd_distance(curled.position, rest.position), 0.001)
        for frame in [0, 480] {
            XCTAssertLessThan(simd_distance(take.clip.frames[frame][index].position, rest.position), 0.0002)
        }
        func reject(_ slot: Int, at frame: Int, replacing: CharacterRigAnimation.Transform) {
            var frames = take.clip.frames
            frames[frame][slot] = replacing
            let edit = ChapterTake(origin: take.origin, facing: take.facing, rigSHA256: take.rigSHA256,
                clip: .init(name: take.clip.name, fps: take.clip.fps, frames: frames))
            XCTAssertThrowsError(try edit.validate(rigData: skeleton, expecting: .warning))
        }
        reject(index, at: 88, replacing: rest)
        reject(index, at: 88, replacing: .init(translation: rest.translation, rotation: curled.rotation))
        reject(index, at: 0, replacing: curled)
        let other = try XCTUnwrap(rig.bones.firstIndex { $0.name == "index_1_L" })
        let left = take.clip.frames[88][other]
        var shifted = left.translation
        shifted[0] += 0.001
        reject(other, at: 88, replacing: .init(translation: shifted, rotation: left.rotation))
    }

    func testBindPoseWrongSlotLengthsAndDiscontinuousFramesAreRejected() throws {
        let take = try packet()
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.rig", withExtension: "json"))
        let skeleton = try Data(contentsOf: url)
        try take.validate(rigData: skeleton, expecting: .recovery)
        XCTAssertThrowsError(try take.validate(rigData: skeleton, expecting: .reply))
        XCTAssertThrowsError(try take.validate(rigData: skeleton + Data([10]), expecting: .recovery))
        func check(_ transform: (inout [[CharacterRigAnimation.Transform]]) -> Void) {
            var frames = take.clip.frames
            transform(&frames)
            let invalid = ChapterTake(origin: take.origin, facing: take.facing, rigSHA256: take.rigSHA256,
                clip: .init(name: take.clip.name, fps: take.clip.fps, frames: frames))
            XCTAssertThrowsError(try invalid.validate(rigData: skeleton, expecting: .recovery))
        }
        check { $0[13].removeLast() }
        check { $0[29] = $0[0] }
        check { $0[37][1] = .init(translation: [0, 1, 0], rotation: [0, 0, 0, 1]) }
        check { $0[9][0] = .init(translation: [0, 0.88, 0], rotation: [0, 0, 0, 0]) }
        check { $0[30][43] = .init(translation: [], rotation: [0]) }
        XCTAssertEqual(take.sample(at: -1)?.frame, 0)
        XCTAssertEqual(take.sample(at: 1.5)?.influence, 1)
        XCTAssertNil(take.sample(at: 6.75))
    }

    func testSevenStridesCurvePastTheAttendantsAndBothGatePosts() throws {
        let take = try packet()
        let animator = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        let start = take.origin
        var last = start
        var travel: Float = 0
        var nearest: Float = .infinity
        let localToWorld = CharacterPlacement.model(at: start, facing: take.facing, metreCoordinates: true)
        for i in 0...960 {
            let hero = ChapterCharacter.leavingGate(take, at: Float(i)/48, standing: animator)
            let p = hero.figure.position
            let step = simd_distance(p, last)
            XCTAssertLessThan(step, 0.03)
            XCTAssertEqual(p.y, start.y)
            XCTAssertLessThan(p.x, -3.37)
            for side: Float in [-1, 1] {
                for mark in [SIMD2<Float>(1.049, -0.091), SIMD2<Float>(3.111, 1.061)] {
                    let local = SIMD3(side*mark.x, 0, mark.y) / CharacterPlacement.metresPerUnit
                    let world = localToWorld * SIMD4(local, 1)
                    nearest = min(nearest, simd_distance(SIMD4(p, 1), world))
                }
            }
            travel += step
            last = p
        }
        print("Tianquan gate · least centre distance", nearest)
        XCTAssertGreaterThan(nearest, 0.91)
        XCTAssertEqual(travel, 7*LegacyLocomotion.walkStride, accuracy: 0.002)
    }

    func testRefusalKeepsTheDeckMarkAndTheCoilFollowsTheDeparture() throws {
        let take = try packet("grey_omen")
        try take.validate(expecting: .refusal)
        XCTAssertThrowsError(try take.validate(expecting: .praise))
        XCTAssertEqual(CangyunWalkRoute.ID.greyOmen.armature, .refusal)
        let refuse = DeckResponse(at: 26.47)
        XCTAssertGreaterThan(refuse.press, 0.33)
        XCTAssertLessThan(DeckResponse(at: 32.91).look.y, -0.001)
        XCTAssertGreaterThan(DeckResponse(at: 31.73).look.y, 0.001)
        for tick in 0...1824 {
            let time = Float(tick) / 48
            let sample = try XCTUnwrap(take.sample(at: time))
            XCTAssertEqual(take.position(for: sample), take.origin)
            let expression = DeckResponse(at: time)
            XCTAssertTrue((0...1).contains(expression.lids))
            XCTAssertLessThan(simd_length(expression.look), 0.0023)
        }
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "grey_omen.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        try DeckApproach.validate(motion)
        let carrier = try XCTUnwrap(motion.omen)
        let cloud = SIMD4<Float>(DeckApproach.origin, 1)
        for i in 0...912 {
            let moved = motion.tracks[carrier].matrix(at: Float(i)) * cloud
            XCTAssertLessThan(simd_distance(moved, cloud + SIMD4(DeckApproach.offset(at: i), 0)), 0.0001)
        }
        let before = motion.tracks[carrier].matrix(at: 750) * cloud
        XCTAssertEqual(before, cloud)
        let over = motion.tracks[carrier].matrix(at: 765) * cloud
        XCTAssertLessThan(over.x, -6.27)
        XCTAssertGreaterThan(over.y, 7.63)
        let outside = motion.tracks[carrier].matrix(at: 834) * cloud
        XCTAssertLessThan(outside.y, -23.17)
    }

    func testPraiseAlternatesSupportAndPausesForTheListener() throws {
        let take = try packet("sword_praise")
        try take.validate(expecting: .praise)
        XCTAssertThrowsError(try take.validate(expecting: .embroidery))
        XCTAssertEqual(CangyunWalkRoute.ID.swordPraise.armature, .praise)
        XCTAssertTrue(CangyunWalkRoute.ID.swordPraise.usesChapterPose)
        let explanation = PraiseExpression(at: 7.11)
        let question = PraiseExpression(at: 13.73)
        XCTAssertGreaterThan(explanation.weights.y, 0.3)
        XCTAssertGreaterThan(question.weights.y, 0.37)
        XCTAssertGreaterThan(question.irisTravel.y, explanation.irisTravel.y)
        XCTAssertLessThan(PraiseExpression(at: 4.83).irisTravel.x, 0)
        XCTAssertGreaterThan(explanation.irisTravel.x, 0)
        for tick in 0...960 {
            let t = Float(tick) / 48
            let sample = try XCTUnwrap(take.sample(at: t))
            XCTAssertEqual(take.position(for: sample), take.origin)
            XCTAssertEqual(sample.influence, 1)
            let face = PraiseExpression(at: t)
            if t < 3.37 || (8.47...11.21).contains(t) || t > 14.31 {
                XCTAssertEqual(face.weights.y, 0)
            }
            XCTAssertTrue((0...1).contains(face.lids))
            XCTAssertLessThan(simd_length(face.irisTravel), 0.0023)
            XCTAssertEqual(face.press * face.weights.y, 0, accuracy: 0.0001)
        }
        XCTAssertEqual(PraiseExpression(at: 7.11).weights, explanation.weights)

        func replacingHips(_ index: Int, with rest: Int) -> ChapterTake {
            var frames = take.clip.frames
            frames[index][0] = frames[rest][0]
            return ChapterTake(origin: take.origin, facing: take.facing, rigSHA256: take.rigSHA256,
                               clip: .init(name: take.clip.name, fps: take.clip.fps, frames: frames))
        }
        XCTAssertThrowsError(try replacingHips(114, with: 0).validate(expecting: .praise))
        XCTAssertThrowsError(try replacingHips(9, with: 177).validate(expecting: .praise))
    }

    func testEmbroideredReplyLowersGazeBeforeSpeakingAndBlushSurvivesThePause() throws {
        let take = try packet("stitched_turtle")
        try take.validate(expecting: .embroidery)
        XCTAssertThrowsError(try take.validate(expecting: .stitching))
        XCTAssertThrowsError(try take.validate(expecting: .apology))
        let start = EmbroideryExpression(at: 0)
        let pause = EmbroideryExpression(at: 6.37)
        XCTAssertEqual(start.irisTravel, .zero)
        XCTAssertLessThan(EmbroideryExpression(at: 3.71).irisTravel.y, -0.0016)
        XCTAssertGreaterThan(EmbroideryExpression(at: 10.11).irisTravel.y, 0.0003)
        XCTAssertLessThan(EmbroideryExpression(at: 15.63).irisTravel.y, -0.0013)
        XCTAssertGreaterThan(EmbroideryExpression(at: 5.17).lids, start.lids + 0.23)
        XCTAssertGreaterThan(EmbroideryExpression(at: 5.951).weights.y, 0.21)
        XCTAssertEqual(pause.weights.y, 0)
        XCTAssertGreaterThan(pause.blush, 0.87)
        XCTAssertGreaterThan(EmbroideryExpression(at: 6.561).weights.y, 0.39)
        XCTAssertLessThan(EmbroideryExpression(at: 13.71).blush, pause.blush - 0.51)
        XCTAssertGreaterThan(EmbroideryExpression(at: 18.31).blush, 0.73)
        for tick in 0...960 {
            let time = Float(tick) / 48
            let pose = try XCTUnwrap(take.sample(at: time))
            XCTAssertEqual(take.position(for: pose), take.origin)
            let expression = EmbroideryExpression(at: time)
            if time < 5.8 || time >= 7.39 || (6.33...6.41).contains(time) {
                XCTAssertEqual(expression.weights.y, 0)
            }
            XCTAssertTrue((0...1).contains(expression.blush))
            XCTAssertLessThan(simd_length(expression.irisTravel), 0.0023)
            XCTAssertTrue((0...1).contains(expression.lids))
            XCTAssertEqual(expression.press * expression.weights.y, 0, accuracy: 0.0001)
        }
        XCTAssertEqual(EmbroideryExpression(at: 6.37).weights, pause.weights)
    }

    func testApologyWaitsAfterTheFirstAttemptAndHoldsOnSeeking() throws {
        let take = try packet("held_answer")
        try take.validate(expecting: .apology)
        XCTAssertThrowsError(try take.validate(expecting: .reply))
        let frames = take.clip.frames
        XCTAssertEqual(frames.count, 481)
        let start = try XCTUnwrap(frames.first?.first?.position)
        for frame in frames {
            XCTAssertLessThan(simd_distance(try XCTUnwrap(frame.first?.position), start), 0.0002)
        }
        let raised = ApologyExpression(at: 4.77)
        let attempt = ApologyExpression(at: 5.247)
        XCTAssertLessThan(raised.lids, 0.02)
        XCTAssertGreaterThan(attempt.weights.y, 0.26)
        for tick in 141...165 {
            XCTAssertEqual(ApologyExpression(at: Float(tick) / 24).weights.y, 0)
        }
        let dip = ApologyExpression(at: 6.71)
        let reply = ApologyExpression(at: 7.31)
        XCTAssertGreaterThan(dip.lids, raised.lids + 0.3)
        XCTAssertGreaterThan(reply.weights.y, attempt.weights.y)
        XCTAssertEqual(ApologyExpression(at: 10.173).weights.y, 0)
        XCTAssertEqual(ApologyExpression(at: 5.247).weights, attempt.weights)
        let held = try XCTUnwrap(take.sample(at: 6.71))
        XCTAssertEqual(take.position(for: held), take.origin)
        XCTAssertEqual(take.sample(at: 6.71)?.frame, held.frame)
    }

    func testRescueQuestionBreathesBetweenPhrasesAndStopsBeforeTheReply() throws {
        let take = try packet("bait_plan")
        try take.validate(expecting: .question)
        XCTAssertThrowsError(try take.validate(expecting: .apology))
        let ask = RescueQuestion(at: 6.217)
        let rescue = RescueQuestion(at: 9.413)
        XCTAssertGreaterThan(ask.weights.y, 0.5)
        XCTAssertGreaterThan(rescue.weights.y, 0.5)
        XCTAssertGreaterThan(RescueQuestion(at: 8.489).lids, 0.97)
        for tick in 0...960 {
            let t = Float(tick) / 48
            let pose = try XCTUnwrap(take.sample(at: t))
            XCTAssertEqual(take.position(for: pose), take.origin)
            if t <= 5.18 || (8.41...8.65).contains(t) || t >= 10.81 {
                XCTAssertEqual(RescueQuestion(at: t).weights.y, 0)
            }
        }
        XCTAssertEqual(RescueQuestion(at: 6.217).weights, ask.weights)
    }

    func testReplyKeepsTheAuthoredStanceWhileOnlyTheFishLoop() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "quiet_reply.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let take = try XCTUnwrap(motion.heroine)
        try take.validate(expecting: .reply)
        XCTAssertThrowsError(try take.validate(expecting: .recovery))
        let shifted = ChapterTake(origin: take.origin + [0, 0, 0.001], facing: take.facing,
                                  rigSHA256: take.rigSHA256, clip: take.clip)
        XCTAssertThrowsError(try shifted.validate(expecting: .reply))
        let end = try XCTUnwrap(take.sample(at: 12))
        XCTAssertEqual(end.frame, 240)
        XCTAssertEqual(end.influence, 1)
        let channels = try XCTUnwrap(motion.ambientTracks)
        XCTAssertEqual(channels.count, 20)
        let pose = motion.pose(seconds: 5.75, ambience: 0)
        let drift = motion.pose(seconds: 5.75, ambience: 1.31)
        let loop = motion.pose(seconds: 5.75, ambience: 10)
        for i in pose.indices {
            XCTAssertTrue(simd_equal(pose[i], loop[i]))
            let swims = channels.contains(i)
            XCTAssertEqual(swims, motion.tracks[i].name.hasPrefix("Carp | "))
            XCTAssertEqual(simd_equal(pose[i], drift[i]), !swims)
        }
    }

    func testMountainExitRetainsTheCorrectCastAndContinuousMarks() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "array_edge.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let take = try XCTUnwrap(motion.heroine)
        try take.validate(expecting: .grass)
        let marks = try XCTUnwrap(take.marks)
        XCTAssertEqual(marks.count, 481)
        let half = try XCTUnwrap(take.sample(at: 209.5 / 24))
        XCTAssertLessThan(simd_distance(take.position(for: half), (marks[209] + marks[210]) * 0.5), 0.00001)
        for bad in [nil, Array(marks.dropLast()), [SIMD3<Float>](repeating: take.origin, count: marks.count)] {
            var changed = take
            changed.marks = bad
            XCTAssertThrowsError(try changed.validate(expecting: .grass))
        }
        var shifted = take
        shifted.marks?[176].z += 0.19
        XCTAssertThrowsError(try shifted.validate(expecting: .grass))
        var unrelated = try packet()
        unrelated.marks = marks
        XCTAssertThrowsError(try unrelated.validate(expecting: .recovery))

        var clock = ChapterPerformance(route: .arrayEdge)
        clock.advance(distance: -7, seconds: 1)
        for tick in 0...300 {
            let age = try XCTUnwrap(clock.age)
            XCTAssertEqual(age, Float(tick) / 24)
            XCTAssertEqual(RidgeCast.present("Qingran | carried sheath", at: age), tick < 300)
            XCTAssertEqual(RidgeCast.present("Lin Hao | feet", at: age), tick >= 300)
            clock.advance(distance: -2, seconds: 1.0 / 24)
        }
        XCTAssertEqual(clock.age, 12.5)
        clock.advance(distance: 7, seconds: 10)
        for position: Float in [51, 72, 3, -13] {
            clock.advance(distance: position, seconds: 1)
            XCTAssertEqual(clock.age, 20)
        }
        clock.advance(distance: -36, seconds: 1)
        XCTAssertNil(clock.age)
    }

    func testTwoFootfallsStopBeforeTheMoonlitArrival() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "silent_peak.runtime", withExtension: "json"))
        let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
        let take = try XCTUnwrap(motion.heroine)
        try take.validate(expecting: .peak)
        XCTAssertThrowsError(try take.validate(expecting: .grass))
        var misplaced = take
        misplaced.marks = [take.origin]
        XCTAssertThrowsError(try misplaced.validate(expecting: .peak))
        XCTAssertEqual(take.sample(at: 21)?.frame, 480)
        let feet = try XCTUnwrap(motion.soles)
        XCTAssertEqual(feet.count, 2)
        var airborne = [Set<Int>]()
        for foot in feet {
            let track = motion.tracks[try XCTUnwrap(foot.track)]
            let points = (0...960).map { tick in
                track.matrix(at: Float(tick) * 0.5) * SIMD4(foot.centre, 1)
            }
            let flight = Set(points.indices.filter { points[$0].y > 23.672 })
            let start = try XCTUnwrap(flight.min())
            let end = try XCTUnwrap(flight.max())
            XCTAssertEqual(flight, Set(start...end))
            XCTAssertTrue((65...119).contains(start))
            XCTAssertLessThanOrEqual(end, 119)
            XCTAssertTrue(points[120...].allSatisfy { simd_distance($0, points[120]) < 0.0001 })
            XCTAssertEqual(points[0].z - points[120].z, start < 90 ? 0.4685 : 0.937, accuracy: 0.0001)
            airborne.append(flight)
        }
        XCTAssertTrue(try XCTUnwrap(airborne.first).isDisjoint(with: XCTUnwrap(airborne.last)))

        var clock = ChapterPerformance(route: .silentPeak)
        clock.advance(distance: -2, seconds: 0.2)
        clock.advance(distance: -2, seconds: 17)
        XCTAssertEqual(clock.age, 8.25)
        let pause = try XCTUnwrap(clock.age)
        let arrival = motion.tracks.filter { $0.name.hasPrefix("Luo | ") }
        XCTAssertFalse(arrival.isEmpty)
        XCTAssertTrue(arrival.allSatisfy { $0.coverage(at: pause) == 0 })
        XCTAssertEqual(ChapterDrape.calm(at: pause), 0)
        clock.advance(distance: 5, seconds: 3.5)
        let still = try XCTUnwrap(clock.age)
        XCTAssertTrue(arrival.allSatisfy { $0.coverage(at: still) == 1 })
        XCTAssertEqual(ChapterDrape.calm(at: still), 1)
        let witness = try XCTUnwrap(motion.tracks.first { $0.name == "Luo | feet" })
        let point = witness.matrix(at: 24 * still) * SIMD4(witness.pivot, 1)
        XCTAssertGreaterThan(point.x - take.origin.x, 15)
        XCTAssertGreaterThan(point.y - take.origin.y, 6)
        clock.advance(distance: -25, seconds: 1)
        XCTAssertNil(clock.age)
    }

    func testPausingAtTheAnswerHoldsTheBlushAndDowncastEyes() throws {
        let route = try CangyunWalkRoute.load(.quietReply)
        let entry = CangyunWalkCheckpoint(route: .quietReply, point: .init(x: 0.43, distance: 3.63), facing: 0.49)
        var visit = try WorldStage(route: route, checkpoint: entry, clips: LegacyLocomotion.walkOnly(), settings: .init())
        let walk = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        let read = PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive
        let station = visit.checkpoint
        for _ in 0..<69 {
            _ = try visit.advance(.init(context: .world), frameSeconds: 1.0/30, directive: walk)
        }
        let lowered = visit.drape
        XCTAssertGreaterThan(try XCTUnwrap(lowered.eyelids), 0.3)
        XCTAssertGreaterThan(lowered.blush, 0.29)
        for _ in 0..<41 {
            _ = try visit.advance(.init(context: .world), frameSeconds: 1.0/30, directive: read)
        }
        XCTAssertEqual(visit.drape.blush, lowered.blush)
        XCTAssertEqual(visit.drape.eyelids, lowered.eyelids)
        for _ in 0..<115 {
            _ = try visit.advance(.init(context: .world), frameSeconds: 1.0/30, directive: walk)
        }
        XCTAssertEqual(visit.drape.blush, 1)
        XCTAssertEqual(visit.drape.eyelids, 0)
        XCTAssertEqual(visit.checkpoint, station)
    }

    func testTwoPartsPauseAndReducedMotionDoNotMoveTheVisitor() throws {
        let route = try CangyunWalkRoute.load(.tianquan)
        let checkpoint = CangyunWalkCheckpoint(route: .tianquan, point: .init(x: 0, distance: 1.3), facing: -1.12)
        var visit = try WorldStage(route: route, checkpoint: checkpoint, clips: LegacyLocomotion.walkOnly(),
                                   settings: .init())
        let walk = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        let read = PlayModeMachine(scene: .world, activity: .roaming, overlay: .translucent, host: .active).directive
        XCTAssertTrue(route.id.hasIndependentHeroine && route.id.isObserver)
        let atDoor = visit.checkpoint
        for _ in 0..<54 {
            _ = try visit.advance(.init(context: .world), frameSeconds: 1.0/30, directive: walk)
        }
        let first = visit.performance
        XCTAssertEqual(first.phase(reduceMotion: true)?.originAndAge.w, 2.39)
        for _ in 0..<36 {
            _ = try visit.advance(.init(context: read.inputContext), frameSeconds: 1.0/30, directive: read)
        }
        XCTAssertEqual(visit.performance.age, first.age)
        XCTAssertEqual(visit.performance.phase(reduceMotion: false), first.phase(reduceMotion: false))
        XCTAssertEqual(visit.checkpoint, atDoor)
        var show = visit.performance
        show.advance(distance: 7, seconds: 18)
        XCTAssertEqual(show.age, 12.875)
        show.advance(distance: 15, seconds: 0.25)
        XCTAssertEqual(show.phase(reduceMotion: true)?.originAndAge.w, 19.75)
        show.advance(distance: 9, seconds: 0.25)
        XCTAssertEqual(show.age, 13.375)
        show.advance(distance: -24, seconds: 0.1)
        XCTAssertNil(show.age)
    }
}
