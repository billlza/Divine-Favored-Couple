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

    func testIssuingTheLastSealSurvivesPauseAndIgnoresRepeatedInput() {
        var clock = WarningClock()
        let choice = Double(RetreatPath.pursuit)
        clock.setPlaying(true, at: 20)
        XCTAssertFalse(clock.cast(at: 22))
        XCTAssertEqual(clock.playhead(at: 60), choice)
        clock.waitForSeal()
        clock.setPlaying(false, at: 61)
        clock.setPlaying(true, at: 78)
        XCTAssertEqual(clock.seal, .waiting)
        XCTAssertEqual(clock.playhead(at: 92), choice)
        XCTAssertTrue(clock.cast(at: 110))
        XCTAssertEqual(clock.playhead(at: 110.25), choice + 0.25)
        XCTAssertFalse(clock.cast(at: 110.5))
        clock.setPlaying(false, at: 110.75)
        clock.setPlaying(true, at: 200)
        clock.waitForSeal()
        XCTAssertEqual(clock.seal, .cast)
        XCTAssertEqual(clock.playhead(at: 200.25), choice + 1)
    }

    func testBothFeetStayDownWhileTheTableSticksAndWhenTheWolvesReachTheWindow() {
        for interval: ClosedRange<Float> in [6.62...7.14, 8.51...8.74, 11.08...17.57] {
            let start = RetreatPath.stride(at: interval.lowerBound)
            for tick in stride(from: interval.lowerBound, through: interval.upperBound, by: 1 / 120) {
                let current = RetreatPath.stride(at: tick)
                for (planted, foot) in [(start.left, current.left), (start.right, current.right)] {
                    XCTAssertLessThan(simd_distance(planted.position, foot.position), 0.0001)
                    XCTAssertEqual(foot.position.y, 0.108, accuracy: 0.0001)
                }
            }
        }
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
        let labels = [47: "Dodge", 73: "Platter", 86: "Run", 102: "Sill", 143: "Lock",
                      178: "PushTable", 228: "ToWindow", 261: "AtLattice", 268: "DoorRush",
                      276: "DoorFire",
                      319: "WindowFire", 346: "LastWolf", 370: "SkyFire", 408: "AfterStorm"]
        let wolves = try (0..<5).map { try set.required("Wolf" + String($0)) }
        let charms = try (0..<5).map { try set.required("Thunder" + String($0)) }
        let positions = wolves.map(\.simdPosition)
        let table = try set.required("ServingTable")
        let stool = try set.required("ElmStool")
        let atSupper = table.simdPosition
        let byTable = stool.simdPosition
        let flying = try set.required("FlyingSeal")
        let latch = try set.required("DoorSeal")
        let actorByWindow = RetreatPath.stride(at: RetreatPath.window).body.position
        var dragged = SIMD3<Float>.zero
        var last: [UInt8]?
        // Skip release and other key frames. The same physical pose must be
        // reached even when a redraw was missed during the change of camera.
        for frame in [0, 31, 47, 60, 73, 82, 86, 95, 102, 110, 120, 126, 130, 132, 143, 155, 169, 178,
                      204, 228, 261, 268, 276, 292, 319, 337, 346, 356, 370, 391, 408, 435] {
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
                let moving = (60...423).contains(frame)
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
                    XCTAssertLessThan(simd_distance(table.simdPosition, atSupper), 0.0001)
                case 178:
                    XCTAssertTrue((0.05...0.15).contains(table.simdPosition.x - atSupper.x))
                case 204:
                    dragged = table.simdPosition
                    XCTAssertEqual(dragged.x - atSupper.x, 0.264, accuracy: 0.0001)
                    XCTAssertEqual(dragged.y - atSupper.y, -0.502, accuracy: 0.0001)
                case 228:
                    XCTAssertEqual(table.simdPosition, dragged)
                    XCTAssertLessThan(actor.presentation.simdWorldPosition.z, 0.25)
                case 261:
                    // A snapshot has no persistent drawable. Project with the
                    // size of the captured frame, not the renderer’s idle viewport.
                    let camera = set.camera.presentation
                    let lens = try XCTUnwrap(camera.camera)
                    let face = camera.simdConvertPosition(head.presentation.simdWorldPosition, from: nil)
                    let depth = -face.z
                    XCTAssertTrue((Float(lens.zNear)...Float(lens.zFar)).contains(depth))
                    let halfWidth = depth * tan(Float(lens.fieldOfView) * .pi / 360)
                    let halfHeight = halfWidth * Float(size.height / size.width)
                    XCTAssertLessThan(abs(face.x), halfWidth * 0.85, "Keep 120 pixels clear on either side")
                    XCTAssertLessThan(abs(face.y), halfHeight * (380 / 480), "Keep 100 pixels above and below")
                case 268:
                    XCTAssertLessThan(simd_distance(actor.presentation.simdWorldPosition, actorByWindow * scale), 0.0001)
                    XCTAssertEqual(wolves.filter { !$0.isHidden }.count, 5)
                case 276:
                    XCTAssertFalse(charms[2].isHidden || charms[0].isHidden)
                    XCTAssertTrue(charms[1].isHidden && charms[3].isHidden && charms[4].isHidden)
                case 292:
                    XCTAssertEqual(wolves.indices.filter { !wolves[$0].isHidden }, [1, 3, 4])
                case 319:
                    XCTAssertFalse(charms[3].isHidden || charms[4].isHidden)
                case 337, 346:
                    XCTAssertEqual(wolves.indices.filter { !wolves[$0].isHidden }, [1])
                    XCTAssertTrue(flying.isHidden)
                case 356:
                    XCTAssertFalse(flying.isHidden)
                    XCTAssertFalse(latch.isHidden)
                    XCTAssertGreaterThan(simd_distance(flying.simdWorldPosition, latch.simdWorldPosition), 2)
                case 370:
                    XCTAssertFalse(charms[1].isHidden)
                    XCTAssertGreaterThan(simd_distance(wolves[1].simdPosition, positions[1]), 2)
                case 391, 408:
                    XCTAssertTrue(wolves.allSatisfy(\.isHidden) && flying.isHidden)
                case 435:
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
            XCTAssertTrue(flying.isHidden && charms.allSatisfy(\.isHidden))
            XCTAssertEqual(table.simdPosition, moment == .safe ? dragged : atSupper)
            if moment != .safe { XCTAssertEqual(stool.simdPosition, byTable) }
            for (node, original) in zip(wolves, positions) {
                XCTAssertEqual(node.simdPosition, original)
                XCTAssertEqual(node.isHidden, moment == .safe)
                XCTAssertEqual(node.opacity, 1)
            }
            for joint in [left, right] {
                XCTAssertEqual(try XCTUnwrap(joint.constraints?.first).influenceFactor, 0)
            }
        }
    }

    func testHandsetSeesTheHillsideBeyondTheWindowAndTheEscapePath() throws {
        let set = try RainSet(.hut)
        let story = try XCTUnwrap(set.performance)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        let aspect = HandsetFeed.aspect
        try set.pose(.frame(.warning, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1, aspect: aspect)
        story.stage(.warning, reducedMotion: false)
        let store = try set.required("WoodStore")
        for name in ["Rocky_banks", "Ridge_Rain_cedar", "Ridge_Drooping_cedar_sprays"] {
            let layer = try XCTUnwrap(store.childNodes { node, _ in node.geometry?.name == name }.first)
            XCTAssertFalse(layer.isHidden)
            let bounds = layer.boundingBox
            XCTAssertLessThan(bounds.min.x, -7)
            XCTAssertGreaterThan(bounds.max.x, 12)
        }
        for (tick, label) in [(328, "WideWindow"), (383, "WidePursuit")] {
            let t = Double(tick) / 24
            story.playWarning(at: t, aspect: aspect)
            let image = renderer.snapshot(atTime: t, with: CGSize(width: 2080, height: 960),
                                          antialiasingMode: .multisampling2X)
            _ = try inspectStageFrame(image, named: label)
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
