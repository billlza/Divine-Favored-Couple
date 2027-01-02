import GameKernel
import Metal
import XCTest
import simd
@testable import DivineFavoredCoupleApp

extension ChapterEncounterTests {
    func testMovingInspectionsFollowBothReversalsAtTheDoor() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.unraisedHand, device: device)
        let motion = try XCTUnwrap(scene.daylight.motion)
        let stride = try XCTUnwrap(motion.tracks.firstIndex { $0.name == "Wang Shouyi | stride" })
        let fixed = ["unraised_hand.tray", "unraised_hand.door"]
        XCTAssertEqual(Set(scene.inspections.compactMap { $0.value.track == nil ? $0.key : nil }), Set(fixed))
        for key in ["wait", "again", "tide", "pace"] {
            let lens = try XCTUnwrap(scene.inspections["unraised_hand." + key])
            XCTAssertEqual(lens.track, stride)
            let distance = simd_distance(lens.reference.eye, lens.reference.target)
            for tick in 0...960 {
                let time = Float(tick) / 48
                let view = try XCTUnwrap(lens.camera(at: time, motion: motion))
                let hip = motion.tracks[stride].matrix(at: motion.sampleFrame(seconds: time))
                let towardLens = simd_normalize(view.eye - view.target)
                let f = hip * SIMD4<Float>(1, 0, 0, 0)
                XCTAssertEqual(simd_distance(view.eye, view.target), distance, accuracy: 0.0001)
                if key != "pace" {
                    XCTAssertGreaterThan(simd_dot(towardLens, SIMD3(f.x, f.y, f.z)), 0.84)
                }
                // Neither the door panels nor the tray can pass in front of the lens.
                XCTAssertLessThan(-view.eye.z, 2.85)
            }
            XCTAssertEqual(lens.camera(at: 0, motion: motion), lens.reference)
        }
    }

    func testMovingInspectionsStayInTheActorsFrameWhenReopened() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.nightDispatch, device: device)
        let motion = try XCTUnwrap(scene.daylight.motion)
        let route = try XCTUnwrap(scene.walkway)
        let expected = [
            "night_dispatch.pass": "Courier | bank",
            "night_dispatch.wind": "Courier | bank",
            "night_dispatch.signal": "Wang Shouyi | arm +1 | wrist",
            "night_dispatch.listen": "Wang Shouyi | neck"
        ]
        XCTAssertEqual(motion.still, 240)
        XCTAssertEqual(Set(scene.inspections.compactMap { $0.value.track == nil ? nil : $0.key }),
                       Set(expected.keys))
        let reduced = try XCTUnwrap(ChapterPerformance(route: .nightDispatch).phase(reduceMotion: true))
        for (key, joint) in expected {
            let lens = try XCTUnwrap(scene.inspections[key])
            let index = try XCTUnwrap(lens.track)
            XCTAssertEqual(motion.tracks[index].name, joint)
            XCTAssertNil(lens.camera(at: nil, motion: motion))
            XCTAssertNil(lens.camera(at: .nan, motion: motion))
            XCTAssertNil(lens.camera(at: 15, motion: nil))
            let still = try XCTUnwrap(lens.camera(at: 10, motion: motion))
            XCTAssertLessThan(simd_distance(still.eye, lens.reference.eye), 0.0001)
            XCTAssertLessThan(simd_distance(still.target, lens.reference.target), 0.0001)

            // Keep the lens in the same joint frame through both halves of a
            // seek. A world-space target left at the bridge would miss by 47 m.
            let times: [Float] = [18.4375, 7.8125, 10, 14.3125, reduced.originAndAge.w, 18.4375]
            for time in times {
                let camera = try XCTUnwrap(lens.camera(at: time, motion: motion))
                let pose = motion.pose(seconds: time)[index]
                let inverse = simd_inverse(pose)
                let eye = inverse * SIMD4(camera.eye, 1)
                let target = inverse * SIMD4(camera.target, 1)
                XCTAssertLessThan(simd_distance(eye, SIMD4(still.eye, 1)), 0.0001, key)
                XCTAssertLessThan(simd_distance(target, SIMD4(still.target, 1)), 0.0001, key)
                XCTAssertEqual(camera.fieldOfView, still.fieldOfView)
                XCTAssertNoThrow(try camera.viewMatrix())
                if time == reduced.originAndAge.w {
                    XCTAssertGreaterThan(simd_distance(camera.target, still.target), 40)
                }
            }
            var record = JourneyInspection(note: key, eye: still.eye, target: still.target,
                                           fieldOfView: still.fieldOfView, mount: joint)
            XCTAssertThrowsError(try JourneyInspection.checked([record], route: route))
            record.mount = "missing carrier"
            XCTAssertThrowsError(try JourneyInspection.checked([record], route: route, motion: motion))
        }
        let fixed = try XCTUnwrap(scene.inspections["night_dispatch.ponder"])
        XCTAssertEqual(fixed.camera(at: nil, motion: nil), fixed.reference)
    }
}
