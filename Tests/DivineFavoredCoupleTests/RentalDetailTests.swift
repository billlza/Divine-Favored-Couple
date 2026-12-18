import AppKit
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class RentalDetailTests: XCTestCase {
    func testControlsReachTheRealReceiverRemoteAndPhone() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.rental])
        func node(_ name: String) throws -> SCNNode {
            try XCTUnwrap(view.scene?.rootNode.childNode(withName: name, recursively: true), name)
        }
        func centre(_ name: String) throws -> SCNHitTestResult {
            let target = try node(name)
            let bounds = target.boundingBox
            let local = (SIMD3<Float>(bounds.min) + SIMD3<Float>(bounds.max)) / 2
            let world = target.simdConvertPosition(local, to: nil)
            let point = view.projectPoint(SCNVector3(world))
            let screen = CGPoint(x: point.x, y: point.y)
            XCTAssertTrue(view.bounds.contains(screen), name)
            return try XCTUnwrap(player.controlHit(at: screen), "\(name) at \(screen), target \(world)")
        }
        func show(_ moment: RentalMoment, inspect: Bool = false, clay: Bool = false) throws {
            try player.update(.init(moment: moment, active: false, inspecting: inspect, handset: false, clay: clay, reducedMotion: true))
            // A paused view has no render loop. Hit testing uses its last presented camera, so draw each
            // cut on the actual view before aiming at the new prop, just as a player sees it.
            XCTAssertEqual(view.snapshot().size, view.bounds.size)
            let camera = try XCTUnwrap(view.pointOfView)
            let phone = try node("Handset")
            for item in [camera, phone] {
                for index in 0..<4 {
                    let current = item.presentation.simdWorldTransform[index]
                    XCTAssertLessThan(simd_distance(current, item.simdWorldTransform[index]), 0.00001)
                }
            }
        }

        try show(.television)
        let spill = try XCTUnwrap(node("BroadcastLight").light)
        XCTAssertGreaterThan(spill.intensity, 0)
        for name in ["SignalGlass", "Remote"] {
            let hit = try centre(name)
            XCTAssertEqual(player.action(for: hit), .turnOffTV,
                           "\(name) hit \(hit.node.name ?? "unnamed") at \(hit.simdWorldCoordinates)")
        }
        // These rays continued through the controls to the curtain and wetland
        // on a virtualized Mac. Project independent world points behind the props.
        for background in [SIMD3<Float>(-1.522665, 1.019544, -1.185715), SIMD3(0.639761, -0.44, -3.931057)] {
            let projected = view.projectPoint(SCNVector3(background))
            let hit = try XCTUnwrap(player.controlHit(at: CGPoint(x: projected.x, y: projected.y)))
            XCTAssertEqual(player.action(for: hit), .turnOffTV, hit.node.name ?? "unnamed surface")
            XCTAssertGreaterThan(simd_distance(hit.simdWorldCoordinates, background), 1)
        }
        XCTAssertNil(player.controlHit(at: CGPoint(x: -1, y: 60)))
        XCTAssertNil(player.action(for: try centre("DisplayPixels")))
        // Place an unrelated foreground prop on the same ray. A name containing
        // "remote" must not grant it the controls of the real device behind it.
        let cover = SCNNode(geometry: SCNSphere(radius: 0.05))
        cover.name = "Remote cable"
        let eye = try XCTUnwrap(view.pointOfView).simdWorldPosition
        let target = try node("Remote").simdWorldPosition
        let scene = try XCTUnwrap(view.scene)
        let mount = SCNNode()
        scene.rootNode.addChildNode(mount)
        mount.addChildNode(cover)
        cover.simdWorldPosition = (eye + target) * 0.5
        XCTAssertEqual(view.snapshot().size, view.bounds.size)
        let blocked = try centre("Remote")
        XCTAssertTrue(blocked.node === cover, blocked.node.name ?? "unnamed surface")
        XCTAssertNil(player.action(for: blocked))
        cover.isHidden = true
        XCTAssertEqual(view.snapshot().size, view.bounds.size)
        XCTAssertEqual(player.action(for: try centre("Remote")), .turnOffTV)
        cover.isHidden = false
        mount.isHidden = true
        XCTAssertEqual(view.snapshot().size, view.bounds.size)
        XCTAssertEqual(player.action(for: try centre("Remote")), .turnOffTV)
        mount.removeFromParentNode()
        let mark = try node("PhoneContact")
        XCTAssertFalse(mark.isHidden)
        try show(.desk)
        XCTAssertEqual(spill.intensity, 0)
        XCTAssertNil(player.action(for: try centre("SignalGlass")))
        XCTAssertEqual(player.action(for: try centre("DisplayPixels")), .liftPhone)
        try show(.home)
        XCTAssertTrue(mark.isHidden)
        XCTAssertEqual(player.action(for: try centre("DisplayPixels")), .openGame)
        try show(.home, inspect: true)
        XCTAssertFalse(mark.isHidden)
        XCTAssertNil(player.action(for: try centre("Printed_heading")))
        try show(.television, clay: true)
        XCTAssertTrue(try node("Reflected wetland").isHidden)
        XCTAssertEqual(player.action(for: try centre("SignalGlass")), .turnOffTV)
        try show(.television)
        XCTAssertFalse(try node("Reflected wetland").isHidden)
        XCTAssertGreaterThan(spill.intensity, 0)
    }

    func testRainDrainsInsideThePaneAndResetsWhenMotionIsReduced() throws {
        let set = try RainSet(.rental)
        let desk = try XCTUnwrap(set.desk)
        let foot = try set.required("RainFoot").simdWorldPosition
        let head = try set.required("RainHead").simdWorldPosition
        let drops = try (0..<18).map { try set.required(String(format: "Runoff%02d", $0)) }
        let still = drops.map(\.simdWorldPosition)
        let water = try set.material("Pond_glass", below: set.required("Wetland"))
        for _ in 0..<2 {
            desk.stage(broadcast: true, lifted: false, reducedMotion: false)
            XCTAssertTrue(drops.allSatisfy { $0.hasActions })
            XCTAssertEqual((water.value(forKey: "flow") as? NSNumber)?.floatValue, 1)
            desk.stage(broadcast: false, lifted: false, reducedMotion: true)
            XCTAssertEqual((water.value(forKey: "flow") as? NSNumber)?.floatValue, 0)
            for (node, point) in zip(drops, still) {
                XCTAssertFalse(node.hasActions)
                XCTAssertLessThan(simd_distance(node.simdWorldPosition, point), 0.00001)
                XCTAssertEqual(point.z, foot.z, accuracy: 0.0001)
                XCTAssertGreaterThan(point.y, foot.y)
                XCTAssertLessThan(point.y, head.y)
                XCTAssertEqual(node.simdScale, SIMD3(repeating: 1))
            }
        }
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        renderer.isPlaying = true
        try set.pose(.frame(.television, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        func heights(_ time: TimeInterval) -> [Float] {
            _ = renderer.snapshot(atTime: time, with: CGSize(width: 480, height: 288), antialiasingMode: .none)
            return drops.map { $0.presentation.simdWorldPosition.y }
        }
        desk.stage(broadcast: true, lifted: false, reducedMotion: false)
        let initial = heights(0)
        let after = heights(0.25)
        for (i, point) in still.enumerated() {
            XCTAssertEqual(initial[i], point.y, accuracy: 0.00001)
            XCTAssertLessThan(after[i], initial[i])
        }
        desk.stage(broadcast: true, lifted: false, reducedMotion: true)
        XCTAssertEqual(heights(0.5), heights(1))
        let run = RainPane.Run(bottom: foot.y, top: head.y, start: head.y, duration: 6)
        var last = head.y
        for tick in 0..<600 {
            let bead = run.sample(at: Double(tick) / 100)
            XCTAssertTrue((foot.y...head.y).contains(bead.height))
            XCTAssertLessThanOrEqual(bead.height, last)
            XCTAssertTrue((0...1).contains(bead.scale))
            last = bead.height
        }
        XCTAssertLessThan(last - foot.y, 0.001)
        XCTAssertEqual(run.sample(at: 6).scale, 0)
        XCTAssertEqual(run.sample(at: 6).height, head.y)
    }

    func testDeskKeepsItsIndependentSurfaceChannels() throws {
        let set = try RainSet(.rental)
        for (name, surface) in [("WritingDesk", "Oiled_cedar"), ("ReadingLamp", "Old_ivory")] {
            let material = try set.material(surface, below: set.required(name))
            let maps = try [material.diffuse, material.normal, material.roughness].map { try XCTUnwrap($0.contents as? URL) }
            XCTAssertEqual(Set(maps).count, 3)
            XCTAssertEqual(material.roughness.textureComponents, .red)
            XCTAssertEqual(material.roughness.mappingChannel, material.normal.mappingChannel)
            let original = material.normal.contents as? URL
            set.setClay(true)
            set.setClay(false)
            let restored = try set.material(surface, below: set.required(name))
            XCTAssertTrue(restored === material)
            XCTAssertEqual(restored.normal.contents as? URL, original)
        }
    }

    func testUnwrapAndKeepUseTheNearestSurfaceAndSkipMotionOnRevisit() async throws {
        let view = StageInputView(frame: CGRect(x: 0, y: 0, width: 1600, height: 960))
        let player = RainStagePlayer(view)
        defer { player.close() }
        try await player.assets.prepare([.landing])
        func play(_ moment: RentalMoment, paused: Bool = false, still: Bool = false) throws {
            try player.update(.init(moment: moment, active: !paused, inspecting: false, handset: false,
                                    clay: false, reducedMotion: still))
        }
        try play(.parcel)
        let root = try XCTUnwrap(view.scene?.rootNode)
        let palm = try XCTUnwrap(root.childNode(withName: "Reaching", recursively: true))
        let wrapped = try XCTUnwrap(root.childNode(withName: "Wrapped", recursively: true))
        let open = try XCTUnwrap(root.childNode(withName: "Opened", recursively: true))
        XCTAssertTrue(palm.isHidden, "A keepsake opened directly should not replay the reach")
        func touch(_ name: String) throws -> RentalAction? {
            XCTAssertEqual(view.snapshot().size, view.bounds.size)
            let target = try XCTUnwrap(root.childNode(withName: name, recursively: true))
            let (a, b) = target.boundingBox
            let centre = (SIMD3<Float>(a) + SIMD3<Float>(b)) * 0.5
            let p = view.projectPoint(SCNVector3(target.simdConvertPosition(centre, to: nil)))
            let point = CGPoint(x: p.x, y: p.y)
            XCTAssertTrue(view.bounds.contains(point))
            let hit = try XCTUnwrap(player.controlHit(at: point))
            return player.action(for: hit)
        }
        for still in [true, false, true, false] {
            try play(.landing, still: still)
            XCTAssertTrue(open.isHidden && !wrapped.isHidden)
            XCTAssertEqual(try touch("Parcel_on_sill"), .unwrap)
            try play(.parcel, still: still)
            XCTAssertTrue(wrapped.isHidden && !open.isHidden)
            XCTAssertEqual(palm.isHidden, still)
            XCTAssertEqual(palm.animationKeys.count, still ? 0 : 1)
            XCTAssertEqual(try touch("Sewn_charm"), .keepCharm)
            if !still {
                let key = try XCTUnwrap(palm.animationKeys.first)
                let clip = try XCTUnwrap(palm.animationPlayer(forKey: key))
                try play(.parcel, paused: true)
                XCTAssertTrue(view.scene?.isPaused == true)
                try play(.parcel)
                XCTAssertTrue(clip === palm.animationPlayer(forKey: key))
                try play(.parcel, still: true)
                XCTAssertTrue(palm.isHidden && !palm.hasActions && palm.animationKeys.isEmpty)
                try play(.parcel)
                XCTAssertTrue(palm.isHidden, "Turning motion back on must not restart the reach")
            }
            try play(.memory)
            XCTAssertTrue(palm.isHidden && palm.animationKeys.isEmpty)
            XCTAssertEqual(try touch("Sewn_charm"), .closeMemory)
        }
    }

    func testDoorCameraStopsBeforeThePanelOrFloor() throws {
        let room = try RainSet(.landing)
        let edge = try room.required("OpenDoor").simdWorldPosition
        for moment in [RentalMoment.landing, .parcel] {
            let shot = RainShot.frame(moment, paper: false, throughHandset: false)
            let target = try room.required(shot.name + "Aim").simdWorldPosition
            let barrier = edge - target
            for yaw: Float in [-1.48, 0, 1.48] {
                for zoom: Float in [0.55, 1, 1.7] {
                    try room.pose(shot, yaw: yaw, elevation: -0.67, zoom: zoom)
                    let delta = room.camera.simdPosition - target
                    XCTAssertGreaterThan(delta.y, 0)
                    XCTAssertGreaterThan(atan2(delta.x, delta.z), atan2(barrier.x, barrier.z) + 0.11)
                }
            }
        }
    }
}
