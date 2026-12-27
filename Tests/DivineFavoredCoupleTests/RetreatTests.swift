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
        let end = Int(WindowSalute.watch * 120)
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

    func testTheBreathAndHairFollowTheLastSealBeforeSheKneels() throws {
        let t: Float = 17.46
        let rest = RetreatPath.Pose(position: .zero, rotation: RetreatPath.yaw(0))
        func pose(_ time: Float) throws -> RefugePath {
            try XCTUnwrap(RefugePath(time, refuge: rest))
        }
        let start = try pose(WindowSalute.watch)
        let held = try pose(t)
        let turning = try pose(RefugePath.turn)
        XCTAssertEqual(start.support, held.support)
        XCTAssertEqual(start.stride.left.position, held.stride.left.position)
        XCTAssertGreaterThan((start.body.rotation.inverse * held.body.rotation).angle, 0.012)
        XCTAssertLessThan((start.body.rotation.inverse * turning.body.rotation).angle, 0.001)
        let lock = WindowSalute.hair(at: t, segment: 1)
        XCTAssertGreaterThan(abs(lock.imag.x), 0.006)
        XCTAssertEqual(try pose(t).body.rotation.vector, held.body.rotation.vector)
        XCTAssertLessThan(WindowSalute.hair(at: RefugePath.lower, segment: 2).angle, 0.001)
    }

    func testKneelingKeepsTheHemFixedAndTransfersWeightToBothHands() throws {
        XCTAssertNil(WindowSalute(WindowSalute.kneel - 0.001))
        XCTAssertNil(WindowSalute(RefugePath.lift))
        let floor = SIMD3<Float>(0.18, 0.517, 0.32)
        let anchor = WindowSalute.anchor + WindowSalute.heading.act(floor - RetreatPath.hip)
        var previous: SIMD3<Float>?
        for index in 2430..<3018 {
            let pose = try XCTUnwrap(WindowSalute(Float(index) / 120))
            XCTAssertLessThan(simd_distance(pose.body.point(pose.fixed(floor)), anchor), 0.00001)
            let shoulders = pose.body.point([0, 1.38, 0])
            if let previous { XCTAssertLessThan(simd_distance(previous, shoulders), 0.022) }
            previous = shoulders
            if (2730...2810).contains(index) {
                XCTAssertEqual(pose.depth, 1)
                for side: Float in [-1, 1] {
                    let wrist = pose.body.point(pose.wrist(side))
                    XCTAssertEqual(wrist.y, 0.044, accuracy: 0.0001)
                    XCTAssertLessThan(wrist.y, shoulders.y)
                }
            }
        }
    }

    func testLeftPalmLeadsAndTheRightHeelPlantsBeforeStanding() throws {
        for t: Float in [21.62, 24.18] {
            let pose = try XCTUnwrap(WindowSalute(t))
            XCTAssertGreaterThan(pose.placement(1), pose.placement(-1) + 0.09)
            let lead = pose.body.point(pose.wrist(1))
            let other = pose.body.point(pose.wrist(-1))
            XCTAssertLessThan(lead.y, other.y - 0.032)
        }
        let door = RetreatPath.Pose(position: .zero, rotation: RetreatPath.yaw(0))
        let planted = try XCTUnwrap(RefugePath(25.81, refuge: door))
        XCTAssertEqual(planted.stride.right.position.y, 0.108, accuracy: 0.0001)
        XCTAssertGreaterThan(planted.kneeling, 0.76)
        XCTAssertGreaterThan(planted.breath, 0.85)
    }

    func testClothLagsBehindTheStepAndComesToRestOnTheSameFrameAfterSeeking() throws {
        let door = RetreatPath.Pose(position: .zero, rotation: RetreatPath.yaw(0))
        func cloth(_ time: Float, _ side: Float) throws -> RefugeCloth {
            RefugeCloth(try XCTUnwrap(RefugePath(time, refuge: door)), side: side)
        }
        let footfall = RefugePath.walk + 4 * RefugePath.stepDuration
        let left = try cloth(footfall, 1)
        let right = try cloth(footfall, -1)
        XCTAssertGreaterThan(abs(left.skirt.z - right.skirt.z), 0.065)
        XCTAssertGreaterThan(abs(left.sleeve.z - right.sleeve.z), 0.05)
        for sign: Float in [1, -1] {
            let bow = try cloth(23, sign)
            XCTAssertEqual(bow.skirt, .zero)
            XCTAssertEqual(bow.turn, 0)
            let arrived = try cloth(RetreatPath.rest, sign)
            let settling = try cloth(32.87, sign)
            XCTAssertGreaterThan(simd_length(settling.skirt), 0.001)
            let end = try cloth(Float(RetreatPath.duration), sign)
            XCTAssertEqual(arrived.skirt, .zero)
            XCTAssertEqual(arrived.turn, 0)
            XCTAssertEqual(end.sleeve, .zero)
        }
        let replay = try cloth(footfall, 1)
        XCTAssertEqual(replay.skirt, left.skirt)
        XCTAssertEqual(replay.sleeve, left.sleeve)
    }

    func testTheWindowAndDoorShareOneContinuousCameraAndTwoPlantedFeet() throws {
        typealias Path = RetreatPath
        let set = try RainSet(.hut)
        let scale = set.stage.metresPerUnit
        let door = try set.required("RefugeMark")
        let origin = try set.required("ActorMark")
        let rest = Path.Pose(position: door.simdWorldPosition / scale,
                             rotation: door.simdWorldOrientation * origin.simdWorldOrientation.inverse)
        let end: RefugePath.Shot = (try set.required("ShelterEye").simdWorldPosition / scale,
                                    try set.required("ShelterAim").simdWorldPosition / scale, 24)
        var prior = try XCTUnwrap(RefugePath(WindowSalute.watch, refuge: rest))
        let start = Path.stride(at: Path.window)
        XCTAssertLessThan(simd_distance(prior.body.position, start.body.position), 0.0001)
        var leftSteps = 0, rightSteps = 0
        for tick in 2000...4020 {
            let time = Float(tick) / 120
            let pose = try XCTUnwrap(RefugePath(time, refuge: rest))
            let a = prior.camera(end: end), b = pose.camera(end: end)
            XCTAssertLessThan(simd_distance(a.eye, b.eye), 0.024, "camera at \(tick)")
            XCTAssertLessThan(simd_distance(a.aim, b.aim), 0.021)
            XCTAssertLessThan(abs(a.lens - b.lens), 0.31)
            XCTAssertLessThan(simd_distance(prior.body.point(Path.hip), pose.body.point(Path.hip)), 0.011)
            XCTAssertLessThan(simd_distance(prior.body.point([0, 1.52, 0]), pose.body.point([0, 1.52, 0])), 0.014)
            for (before, now) in [(prior.stride.left, pose.stride.left), (prior.stride.right, pose.stride.right)] {
                XCTAssertLessThan(simd_distance(before.position, now.position), 0.027)
            }
            let l = pose.stride.left.position.y, r = pose.stride.right.position.y
            XCTAssertEqual(min(l, r), 0.108, accuracy: 0.0001, "Both feet lost contact at \(tick)")
            if (RefugePath.walk..<RefugePath.arrive).contains(time) {
                if l > 0.118 && prior.stride.left.position.y <= 0.118 { leftSteps += 1 }
                if r > 0.118 && prior.stride.right.position.y <= 0.118 { rightSteps += 1 }
            }
            prior = pose
        }
        XCTAssertEqual(leftSteps, 5)
        XCTAssertEqual(rightSteps, 6)
        XCTAssertLessThan(simd_distance(prior.body.position, rest.position), 0.00001)
        XCTAssertGreaterThan(abs(simd_dot(prior.body.rotation.vector, rest.rotation.vector)), 0.99999)
        XCTAssertLessThan(simd_distance(prior.camera(end: end).eye, end.eye), 0.00001)
        XCTAssertLessThan(simd_distance(prior.camera(end: end).aim, end.aim), 0.00001)
    }

    func testRainSteamFollowsTheStrikeAndRewindsWithTheFire() throws {
        let seal = ThunderSeal(name: "Storm", from: SIMD3(1, 3, 0), impact: SIMD3(0, 0.8, 0),
                               at: 1, burnsUntil: 5)
        let steam = try XCTUnwrap(seal.node.childNode(withName: "RainSteam", recursively: true))
        seal.update(1.03)
        XCTAssertTrue(steam.isHidden)
        seal.update(1.64)
        XCTAssertFalse(steam.isHidden)
        let weight = steam.opacity
        XCTAssertGreaterThan(weight, 0.90)
        seal.update(4.8)
        XCTAssertLessThan(steam.opacity, weight * 0.2)
        seal.update(5)
        XCTAssertTrue(seal.node.isHidden)
        seal.update(1.64)
        XCTAssertFalse(seal.node.isHidden || steam.isHidden)
        XCTAssertEqual(steam.opacity, weight)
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
        let stocking = try part("Flight_stocking_R")
        let wall = try set.required("SouthBoards")
        let lamp = try set.required("BambooLamp_001")
        let beam = SIMD3<Float>(0, 0, 2.55 - lamp.simdPosition.z)
        let hangingPoint = lamp.simdConvertPosition(beam, to: nil)
        let lampRest = lamp.simdWorldPosition
        let kneeling = try part("Kneeling_folds")
        let bones = try XCTUnwrap(shoe.skinner?.bones)
        let anchor = try XCTUnwrap(bones.first { $0.name == "Kneel_hem" })
        let contacts = try ["L", "R"].map { side in
            (try part("Rinse_hand_" + side), try part("Rinse_hanging_sleeve_" + side),
             try set.required("PalmContact_" + side))
        }
        let hair = try XCTUnwrap(bones.first { $0.name == "hair_2" })
        let face = try XCTUnwrap(part("Qingran_complexion").morpher)
        let blink = try XCTUnwrap(face.targets.firstIndex { $0.name == "Blink" })
        let glow = try set.required("WindowReturn")
        let paper = try set.material("Lattice_wash", below: set.required("Mended"))
        func weather() throws -> SCNVector3 {
            guard let value = paper.value(forKey: "paperWeather") as? NSValue else {
                throw StageAssetError.missing("窗纸雨光")
            }
            return value.scnVector3Value
        }
        let head = try XCTUnwrap(bones.first { $0.name == "head" })
        let left = try XCTUnwrap(bones.first { $0.name == "foot_L" })
        let right = try XCTUnwrap(bones.first { $0.name == "foot_R" })
        try set.pose(.frame(.warning, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        story.stage(.warning, reducedMotion: false)
        let labels = [47: "Dodge", 73: "Platter", 86: "Run", 102: "Sill", 143: "Lock",
                      178: "PushTable", 228: "ToWindow", 261: "AtLattice", 268: "DoorRush",
                      276: "DoorFire",
                      319: "WindowFire", 346: "LastWolf", 370: "SkyFire", 408: "AfterStorm",
                      459: "Lower", 506: "Salute", 549: "Kowtow", 584: "RiseAgain", 624: "Plant",
                      674: "Aisle", 742: "AtBar", 766: "SitDown", 800: "DoorRest"]
        let reactions = [417: "Glare", 425: "Reflect"]
        var lastReaction: [UInt8]?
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
        let support = try XCTUnwrap(bones.first { $0.name == "Wrist_L" })
        let sleeveJoint = try XCTUnwrap(bones.first { $0.name == "Brace_L" })
        var previousElbow: simd_quatf?
        var previousGrip: simd_quatf?
        // Skip release and other key frames. The same physical pose must be
        // reached even when a redraw was missed during the change of camera.
        for frame in [0, 31, 47, 60, 73, 82, 86, 95, 102, 110, 120, 126, 130, 132, 143, 155, 169, 178,
                      204, 228, 261, 268, 276, 292, 319, 337, 346, 356, 370, 391, 408, 417, 425, 435,
                      449, 450, 459, 470, 485, 486, 506, 525, 539, 549, 556, 570, 584, 598, 603, 604, 615, 624,
                      644, 661, 674, 686, 700, 715, 722, 723, 724, 725, 726, 727, 728, 742, 753, 754, 755,
                      756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 772, 775, 776, 779, 788, 800, 804] {
            try autoreleasepool {
                let t = Double(frame) / 24
                SCNTransaction.begin()
                SCNTransaction.disableActions = true
                story.playWarning(at: t, aspect: RainShot.compositionAspect)
                SCNTransaction.commit()
                renderer.sceneTime = t
                let capture = labels[frame] != nil || reactions[frame] != nil
                let size = capture ? CGSize(width: 1600, height: 960) : CGSize(width: 320, height: 192)
                let image = renderer.snapshot(atTime: t, with: size, antialiasingMode: .multisampling2X)
                if let name = labels[frame] {
                    let pixels = try inspectStageFrame(image, named: name)
                    if let last {
                        XCTAssertGreaterThan(zip(last, pixels).count { abs(Int($0) - Int($1)) > 12 }, pixels.count / 6, name)
                    }
                    last = pixels
                }
                // Compare the two facial beats to one another. Keep the
                // original wide shot comparisons, including AfterStorm to Lower.
                if let name = reactions[frame] {
                    let pixels = try inspectStageFrame(image, named: name)
                    if let lastReaction {
                        let changed = zip(lastReaction, pixels).count { abs(Int($0) - Int($1)) > 12 }
                        XCTAssertGreaterThan(changed, pixels.count / 6, name)
                    }
                    lastReaction = pixels
                }
                // The orientation of the gripping palm must not switch
                // to the complementary arc as she withdraws the elbow.
                if (722...728).contains(frame) || (753...768).contains(frame) {
                    let now = support.presentation.simdWorldOrientation
                    if let previousGrip {
                        XCTAssertGreaterThan(abs(simd_dot(previousGrip.vector, now.vector)), 0.84, "wrist at \(frame)")
                    }
                    let elbow = sleeveJoint.presentation.simdWorldOrientation
                    if let previousElbow {
                        let halfAngle = acos(min(1, abs(simd_dot(previousElbow.vector, elbow.vector))))
                        XCTAssertLessThan(2 * halfAngle, 0.45, "Forearm at \(frame)")
                    }
                    previousElbow = elbow
                    previousGrip = now
                } else {
                    previousElbow = nil
                    previousGrip = nil
                }
                let standing = frame >= 60
                let gathered = frame >= 400
                let lowered = (486..<604).contains(frame)
                XCTAssertEqual(wall.isHidden, !gathered)
                XCTAssertLessThan(simd_distance(lamp.simdConvertPosition(beam, to: nil), hangingPoint), 0.0001)
                if frame == 143 { XCTAssertGreaterThan(simd_distance(lampRest, lamp.simdWorldPosition), 0.018) }
                XCTAssertEqual(kneeling.isHidden, !gathered)
                XCTAssertEqual(stocking.isHidden, !standing || gathered)
                if gathered {
                    XCTAssertGreaterThanOrEqual(try minimumHeight(kneeling) / scale, 0.019)
                    XCTAssertGreaterThanOrEqual(try minimumHeight(shoe) / scale, 0.019)
                }
                if lowered {
                    let fixed = anchor.presentation.simdWorldPosition
                    XCTAssertLessThan(simd_distance(fixed, WindowSalute.anchor * scale), 0.0001)
                    // The wrist can be clear while the rolled cloth beneath
                    // it cuts through the 19 mm floor in wanqing_layout.py.
                    for (hand, sleeve, patch) in contacts {
                        let palm = try minimumHeight(hand) / scale
                        XCTAssertGreaterThanOrEqual(palm, 0.019)
                        XCTAssertGreaterThanOrEqual(try minimumHeight(sleeve) / scale, 0.019)
                        if frame == 506 || frame == 598 {
                            // Keep the palms in front of the folded cloth at
                            // knee height, on both sides of the prostration.
                            let ahead = WindowSalute.heading.act([0, 0, 1])
                            let front = try minimumProjection(hand, along: ahead) / scale
                            XCTAssertGreaterThan(front - simd_dot(WindowSalute.anchor, ahead), 0.26)
                        }
                        if frame == 549 || frame == 556 {
                            XCTAssertLessThan(palm, 0.021)
                            XCTAssertFalse(patch.isHidden)
                        }
                    }
                    XCTAssertEqual(try minimumHeight(kneeling) / scale, 0.023, accuracy: 0.0002)
                }
                XCTAssertEqual(shoe.isHidden, !standing)
                XCTAssertEqual(skirt.isHidden, !standing || gathered)
                XCTAssertEqual(folded.isHidden, standing)
                XCTAssertEqual(bolt.isHidden, frame < 131)
                XCTAssertGreaterThan(head.presentation.simdWorldPosition.y, 0)
                if standing {
                    let seat = RetreatPath.Pose(position: end.simdWorldPosition / scale,
                                               rotation: end.simdWorldOrientation * (try set.required("ActorMark")).simdWorldOrientation.inverse)
                    let stride = RefugePath(Float(t), refuge: seat)?.stride ?? RetreatPath.stride(at: Float(t))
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
                case 417:
                    // A quick involuntary blink after the last flash.
                    XCTAssertGreaterThan(face.weight(forTargetAt: blink), 0.96)
                case 425:
                    // She watches the fire through lowered lids before the shake.
                    let closure = face.weight(forTargetAt: blink)
                    XCTAssertGreaterThan(closure, 0.08)
                    XCTAssertLessThan(closure, 0.26)
                case 435:
                    XCTAssertGreaterThan(try weather().z, 0.5)
                    XCTAssertLessThan(simd_distance(actor.presentation.simdWorldPosition, actorByWindow * scale), 0.0001)
                    XCTAssertFalse(glow.isHidden || charms[1].isHidden)
                    XCTAssertTrue(try XCTUnwrap(charms[1].childNode(withName: "RainFire", recursively: true)).opacity > 0)
                case 506, 598:
                    XCTAssertGreaterThan(head.presentation.simdWorldPosition.y, 0.88)
                    XCTAssertEqual(face.weight(forTargetAt: blink), 0, accuracy: 0.001)
                case 539:
                    let lead = try minimumHeight(part("Rinse_hand_L")) / scale
                    let other = try minimumHeight(part("Rinse_hand_R")) / scale
                    XCTAssertLessThan(lead, 0.021)
                    XCTAssertGreaterThan(other - lead, 0.005)
                case 549, 556:
                    let apron = try bowCoordinates(kneeling, scale: scale)
                    for (_, sleeve, _) in contacts {
                        let cap = try bowCoordinates(sleeve, scale: scale)
                        let clearance = try shoulderClearance(cap, against: apron)
                        XCTAssertGreaterThan(clearance, 0.002, "Sleeve root crossed the skirt at frame \(frame)")
                    }
                    XCTAssertLessThan(head.presentation.simdWorldPosition.y, 0.39)
                    XCTAssertEqual(face.weight(forTargetAt: blink), 1, accuracy: 0.001)
                    XCTAssertFalse(glow.isHidden || charms[1].isHidden)
                case 644:
                    XCTAssertGreaterThan(try weather().z, 0.09)
                    XCTAssertFalse(charms[1].isHidden)
                case 742:
                    let grip = support.presentation.simdWorldPosition / scale
                    XCTAssertLessThan(simd_distance(grip, SIMD3(1.808, 1.1178, 0.482)), 0.001)
                case 772...779:
                    // The right palm passes the tabletop during the descent.
                    // Its fingertips must already be on the door side of the edge.
                    let rightPalm = try part("Rinse_hand_R")
                    let near = try minimumProjection(rightPalm, along: [1, 0, 0])
                    XCTAssertGreaterThan(near / scale, 1.128, "Right hand through table at \(frame)")
                case 800, 804:
                    XCTAssertTrue(glow.isHidden && charms[1].isHidden)
                    XCTAssertEqual(try weather().y, 0)
                    XCTAssertEqual(try weather().z, 0)
                    XCTAssertLessThan(simd_distance(actor.presentation.simdWorldPosition, end.simdWorldPosition), 0.0001)
                default: break
                }
            }
        }
        let seated = actor.simdWorldTransform
        let camera = set.camera.simdWorldTransform
        let lens = try XCTUnwrap(set.camera.camera).fieldOfView
        story.stage(.safe, reducedMotion: false)
        try set.pose(.frame(.safe, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        XCTAssertEqual(try weather().x, 0)
        XCTAssertFalse(kneeling.isHidden || shoe.isHidden)
        XCTAssertTrue(stocking.isHidden && folded.isHidden)
        for column in 0..<4 {
            XCTAssertLessThan(simd_distance(actor.simdWorldTransform[column], seated[column]), 0.0001)
            XCTAssertLessThan(simd_distance(set.camera.simdWorldTransform[column], camera[column]), 0.0001)
        }
        XCTAssertEqual(try XCTUnwrap(set.camera.camera).fieldOfView, lens, accuracy: 0.0001)
        // Interrupt at the lowest point, with both the lash override and
        // the skirt anchors still active. A reduced-motion replay must
        // release them even if the end of the first take was never shown.
        story.stage(.warning, reducedMotion: false)
        story.playWarning(at: 23, aspect: HandsetFeed.aspect)
        XCTAssertFalse(kneeling.isHidden)
        XCTAssertEqual(face.weight(forTargetAt: blink), 1)
        for moment: RentalMoment in [.safe, .wolves, .warning] {
            story.stage(moment, reducedMotion: true)
            story.playWarning(at: 4.3, aspect: HandsetFeed.aspect)
            XCTAssertTrue(shoe.isHidden && skirt.isHidden && kneeling.isHidden && !folded.isHidden)
            XCTAssertEqual(face.weight(forTargetAt: blink), 0)
            XCTAssertTrue(glow.isHidden && wall.isHidden)
            XCTAssertLessThan(simd_distance(lamp.simdWorldPosition, lampRest), 0.00001)
            XCTAssertTrue(contacts.allSatisfy { $0.2.isHidden })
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
            for joint in [left, right, anchor, hair] {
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
        for (tick, label) in [(328, "WideWindow"), (383, "WidePursuit"),
                              (408, "WideWatch"), (459, "WideLower"), (549, "WideSalute"),
                              (644, "WideStand"), (686, "WideAisle"), (766, "WideSit")] {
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

private extension RetreatTests {
    /// Evaluate the live skin after SceneKit constraint resolution. Using
    /// the bind bounding box would miss both the wrist turn and the cuff.
    func minimumHeight(_ node: SCNNode) throws -> Float {
        try minimumProjection(node, along: [0, 1, 0])
    }

    func minimumProjection(_ node: SCNNode, along axis: SIMD3<Float>) throws -> Float {
        try XCTUnwrap(skinnedPoints(node).lazy.map { simd_dot($0, axis) }.min())
    }

    func bowCoordinates(_ node: SCNNode, scale: Float) throws -> [SIMD3<Float>] {
        let inverse = WindowSalute.heading.inverse
        return try skinnedPoints(node).map { inverse.act($0 / scale - WindowSalute.anchor) }
    }

    /// Project from the shoulders towards the knees along the bow axis.
    /// Test both diagonals of each quad so the result does not depend on
    /// which one the USD importer chooses. Units are metres.
    func shoulderClearance(_ sleeve: [SIMD3<Float>], against skirt: [SIMD3<Float>]) throws -> Float {
        typealias Point = SIMD3<Float>
        let columns = 80
        guard skirt.count == 41 * columns, sleeve.count == 56 * 64 else {
            throw StageAssetError.missing("跪裙及袖山网格")
        }
        let cap = sleeve.prefix(9 * 64)
        let minCap = cap.reduce(cap[0], simd_min)
        let maxCap = cap.reduce(cap[0], simd_max)
        var closest = Float.infinity
        func check(_ a: Point, _ b: Point, _ c: Point) {
            let u = b - a, v = c - a
            let det = u.x * v.y - u.y * v.x
            guard abs(det) > 1e-10 else { return }
            let low = simd_min(a, simd_min(b, c)), high = simd_max(a, simd_max(b, c))
            guard high.x >= minCap.x, low.x <= maxCap.x, high.y >= minCap.y, low.y <= maxCap.y else { return }
            for p in cap where p.x >= low.x && p.x <= high.x && p.y >= low.y && p.y <= high.y {
                let q = p - a
                let s = (q.x * v.y - q.y * v.x) / det
                let t = (u.x * q.y - u.y * q.x) / det
                if s >= 0, t >= 0, s + t <= 1 { closest = min(closest, q.z - s * u.z - t * v.z) }
            }
        }
        for row in 0..<40 {
            for column in 0..<columns {
                let i = row * columns + column, j = row * columns + (column + 1) % columns
                let a = skirt[i], b = skirt[j], c = skirt[j + columns], d = skirt[i + columns]
                check(a, b, c)
                check(a, c, d)
                check(a, b, d)
                check(b, c, d)
            }
        }
        guard closest.isFinite else { throw StageAssetError.missing("袖山与膝前衣褶投影") }
        return closest
    }

    func skinnedPoints(_ node: SCNNode) throws -> [SIMD3<Float>] {
        let skin = try XCTUnwrap(node.skinner)
        let points = try XCTUnwrap(skin.baseGeometry?.sources(for: .vertex).first)
        let indices = skin.boneIndices, weights = skin.boneWeights
        let inverse = try XCTUnwrap(skin.boneInverseBindTransforms)
        let width = weights.componentsPerVector
        guard points.vectorCount > 0, points.componentsPerVector == 3,
              points.usesFloatComponents, points.bytesPerComponent == 4,
              weights.usesFloatComponents, weights.bytesPerComponent == 4,
              indices.componentsPerVector == width, width > 0, !indices.usesFloatComponents,
              indices.vectorCount == points.vectorCount, weights.vectorCount == points.vectorCount,
              inverse.count == skin.bones.count else { throw StageAssetError.missing("跪姿蒙皮数据") }

        let bind = simd_float4x4(skin.baseGeometryBindTransform)
        let transforms = zip(skin.bones, inverse).map { bone, rest in
            bone.presentation.simdWorldTransform * simd_float4x4(rest.scnMatrix4Value) * bind
        }
        let vertices = try components(points, Float.self)
        let factors = try components(weights, Float.self)
        let joints: [Int]
        switch indices.bytesPerComponent {
        case 1: joints = try components(indices, UInt8.self).map(Int.init)
        case 2: joints = try components(indices, UInt16.self).map(Int.init)
        case 4: joints = try components(indices, UInt32.self).map(Int.init)
        default: throw StageAssetError.missing("跪姿骨骼索引")
        }
        return try (0..<points.vectorCount).map { vertex in
            let i = vertex * 3
            let point = SIMD4(vertices[i], vertices[i + 1], vertices[i + 2], 1)
            var position = SIMD4<Float>.zero
            for k in vertex * width..<(vertex + 1) * width where factors[k] != 0 {
                guard transforms.indices.contains(joints[k]) else { throw StageAssetError.missing("跪姿骨骼范围") }
                position += factors[k] * (transforms[joints[k]] * point)
            }
            guard position.x.isFinite, position.y.isFinite, position.z.isFinite else {
                throw StageAssetError.missing("跪姿蒙皮顶点")
            }
            return SIMD3(position.x, position.y, position.z)
        }
    }

    func components<T: BitwiseCopyable>(_ source: SCNGeometrySource, _ type: T.Type) throws -> [T] {
        let count = source.componentsPerVector
        let stride = source.dataStride
        let bytes = MemoryLayout<T>.size
        guard source.dataOffset >= 0, stride >= count * bytes,
              source.dataOffset + (source.vectorCount - 1) * stride + count * bytes <= source.data.count
        else { throw StageAssetError.missing("跪姿顶点范围") }
        return source.data.withUnsafeBytes { raw in
            (0..<(source.vectorCount * count)).map { i in
                let offset = source.dataOffset + (i / count) * stride + (i % count) * bytes
                return raw.loadUnaligned(fromByteOffset: offset, as: T.self)
            }
        }
    }
}
