import MetalKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RetreatTests: XCTestCase {
    func testWaitingForThePhoneAndPausingDoNotSpendTheWarning() {
        var clock = WarningClock()
        XCTAssertEqual(clock.elapsed(at: 500), 0)
        clock.setPlaying(true, at: 510)
        clock.setPlaying(true, at: 511)
        clock.setPlaying(false, at: 513.25)
        XCTAssertEqual(clock.elapsed(at: 611), 3.25)
        clock.setPlaying(true, at: 620)
        XCTAssertEqual(clock.elapsed(at: 621), 4.25)
        XCTAssertEqual(clock.elapsed(at: 620 + RetreatPath.duration - 3.25), RetreatPath.duration, accuracy: 1e-8)
    }

    func testFootfallsStayPlantedWithReachableKneesAndClearTheSill() {
        var crossed = Set<Int>()
        let first = Int(ceil(RetreatPath.rise * 120))
        let end = Int(RetreatPath.fold * 120)
        var previous = RetreatPath.stride(at: RetreatPath.rise)
        for sample in first...end {
            let stride = RetreatPath.stride(at: Float(sample) / 120)
            XCTAssertLessThan(simd_distance(previous.body.position, stride.body.position), 0.062, "sample \(sample)")
            for (sign, foot) in [(1, stride.left), (-1, stride.right)] {
                let hip = stride.body.point(RetreatPath.hip + SIMD3(0.085 * Float(sign), 0, 0))
                XCTAssertLessThan(simd_distance(hip, foot.position), 0.856)
                if (1.97...2.14).contains(foot.position.x) {
                    crossed.insert(sign)
                    XCTAssertGreaterThan(foot.position.y, 0.19)
                    XCTAssertTrue((0.04...0.81).contains(foot.position.z))
                }
            }
            previous = stride
        }
        XCTAssertEqual(crossed, [-1, 1])
        for contact in 1...12 {
            let t = RetreatPath.start + Float(contact) * RetreatPath.beat
            let arrive = RetreatPath.stride(at: t - 0.078)
            let leave = RetreatPath.stride(at: t + 0.078)
            let left = contact.isMultiple(of: 2)
            let a = left ? arrive.left : arrive.right
            let b = left ? leave.left : leave.right
            XCTAssertLessThan(simd_distance(a.position, b.position), 0.0001)
            XCTAssertGreaterThan(abs(simd_dot(a.rotation.vector, b.rotation.vector)), 0.99999)
        }
    }

    func testRunRendersInTheChapterAndResetsForReplayAndReducedMotion() throws {
        let set = try RainSet(.hut)
        let story = try XCTUnwrap(set.performance)
        let actor = try XCTUnwrap(set.actor)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.isPlaying = true
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        renderer.autoenablesDefaultLighting = false
        let plate = try set.required("Washed_platter")
        let door = try set.required("DoorPivot")
        let bolt = try set.required("DoorLatch")
        let wolf = try set.required("Wolf2")
        let start = try set.required("WashMark")
        let end = try set.required("RefugeMark")
        let scale = set.stage.metresPerUnit
        let initial = plate.simdWorldPosition
        let ambush = wolf.simdWorldPosition
        func part(_ name: String) throws -> SCNNode {
            try XCTUnwrap(actor.childNodes { node, _ in node.geometry?.name == name }.first)
        }
        let shoe = try part("Flight_shoe_R")
        let skirt = try part("Flight_overskirt")
        let folded = try part("Storm_gathered_skirt")
        let bones = try XCTUnwrap(shoe.skinner?.bones)
        let head = try XCTUnwrap(bones.first { $0.name == "head" })
        let left = try XCTUnwrap(bones.first { $0.name == "foot_L" })
        let right = try XCTUnwrap(bones.first { $0.name == "foot_R" })
        try set.pose(.frame(.warning, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        story.stage(.warning, reducedMotion: false)
        let labels = [47: "Dodge", 73: "Platter", 86: "Run", 102: "Sill", 143: "Lock"]
        var last: [UInt8]?
        // Skip release and other key frames. The same physical pose must be
        // reached even when a redraw was missed during the change of camera.
        for frame in [0, 31, 47, 60, 73, 82, 86, 95, 102, 110, 120, 126, 130, 132, 143, 155, 169] {
            try autoreleasepool {
                let t = Double(frame) / 24
                SCNTransaction.begin()
                SCNTransaction.disableActions = true
                story.playWarning(at: t, aspect: RainShot.compositionAspect)
                SCNTransaction.commit()
                renderer.sceneTime = t
                let size = labels[frame] == nil ? CGSize(width: 320, height: 192) : CGSize(width: 1600, height: 960)
                let image = renderer.snapshot(atTime: t, with: size, antialiasingMode: .multisampling2X)
                if let name = labels[frame] {
                    let pixels = try inspectStageFrame(image, named: name)
                    if let last {
                        XCTAssertGreaterThan(zip(last, pixels).count { abs(Int($0) - Int($1)) > 12 }, pixels.count / 6, name)
                    }
                    last = pixels
                }
                let moving = (60...155).contains(frame)
                XCTAssertEqual(shoe.isHidden, !moving)
                XCTAssertEqual(skirt.isHidden, !moving)
                XCTAssertEqual(folded.isHidden, moving)
                XCTAssertEqual(bolt.isHidden, frame < 131)
                XCTAssertGreaterThan(head.presentation.simdWorldPosition.y, 0)
                if moving {
                    let stride = RetreatPath.stride(at: Float(t))
                    for (bone, goal) in [(left, stride.left), (right, stride.right)] {
                        XCTAssertLessThan(simd_distance(bone.presentation.simdWorldPosition, goal.position * scale),
                                          0.0001, "Unplanted ankle at \(frame)")
                    }
                }
                switch frame {
                case 47:
                    XCTAssertLessThan(head.presentation.simdWorldPosition.y, 0.39)
                    XCTAssertGreaterThan(simd_distance(ambush, wolf.presentation.simdWorldPosition), 0.45)
                case 73:
                    XCTAssertGreaterThan(plate.presentation.simdWorldPosition.y, 1.2)
                case 86:
                    XCTAssertGreaterThan(plate.presentation.simdWorldPosition.x, 4.1)
                    XCTAssertGreaterThan(actor.presentation.simdWorldPosition.x, 3)
                case 102:
                    XCTAssertGreaterThan(abs(door.presentation.simdOrientation.angle), 1.5)
                    XCTAssertLessThan(head.presentation.simdWorldPosition.x, 1.9)
                case 120, 126, 130:
                    let pivot = door.presentation.simdWorldPosition / scale
                    let hip = actor.presentation.simdConvertPosition(RetreatPath.hip, to: nil) / scale
                    XCTAssertGreaterThan(simd_distance(SIMD2(hip.x, hip.z), SIMD2(pivot.x, pivot.z)), 1.29)
                case 143:
                    XCTAssertLessThan(abs(door.presentation.simdOrientation.angle), 0.001)
                    XCTAssertFalse(try set.required("SealLight").isHidden)
                case 169:
                    XCTAssertLessThan(simd_distance(actor.presentation.simdWorldPosition, end.simdWorldPosition), 0.0001)
                default: break
                }
            }
        }
        for moment: RentalMoment in [.safe, .wolves, .warning] {
            story.stage(moment, reducedMotion: true)
            story.playWarning(at: 4.3, aspect: HandsetFeed.aspect)
            XCTAssertTrue(shoe.isHidden && skirt.isHidden && !folded.isHidden)
            XCTAssertEqual(bolt.isHidden, moment != .safe)
            XCTAssertLessThan(simd_distance(actor.simdWorldPosition, (moment == .safe ? end : start).simdWorldPosition), 0.0001)
            XCTAssertLessThan(simd_distance(plate.simdWorldPosition, initial), 0.0001)
            XCTAssertLessThan(simd_distance(wolf.simdWorldPosition, ambush), 0.0001)
            XCTAssertTrue(try set.required("SealLight").isHidden)
            for joint in [left, right] {
                XCTAssertEqual(try XCTUnwrap(joint.constraints?.first).influenceFactor, 0)
            }
        }
    }

    func testInteriorShotKeepsBothRightCornersOnTheTimberWall() throws {
        let set = try RainSet(.hut)
        let story = try XCTUnwrap(set.performance)
        let lens = try XCTUnwrap(set.camera.camera)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        let shot = RainShot.frame(.warning, paper: false, throughHandset: false)
        for aspect in [RainShot.compositionAspect, HandsetFeed.aspect] {
            try set.pose(shot, yaw: 0, elevation: 0, zoom: 1, aspect: aspect)
            story.stage(.warning, reducedMotion: false)
            var farthest: Float = -.infinity
            for tick in 95...155 {
                let t = Double(tick) / 24
                story.playWarning(at: t, aspect: aspect)
                let eye = set.camera.simdWorldPosition / set.stage.metresPerUnit
                let width = tan(Float(lens.fieldOfView) * .pi / 360)
                let height = width / Float(aspect)
                // wanqing_shelter builds the east return to Z = 2.052 m.
                // Cast through both corners. Pitch makes the two rays different.
                for y in [-height, height] {
                    let ray = set.camera.simdConvertVector([width, y, -1], to: nil)
                    XCTAssertGreaterThan(ray.x, 0)
                    let z = eye.z + ray.z * (2.03 - eye.x) / ray.x
                    farthest = max(farthest, z)
                }
                if tick == 124 && aspect == HandsetFeed.aspect {
                    let image = renderer.snapshot(atTime: t, with: CGSize(width: 2080, height: 960),
                                                  antialiasingMode: .multisampling2X)
                    _ = try inspectStageFrame(image, named: "WideDoor")
                }
            }
            XCTAssertLessThan(farthest, 2.052, "The sky shows past the wall at aspect \(aspect)")
        }
    }
}
