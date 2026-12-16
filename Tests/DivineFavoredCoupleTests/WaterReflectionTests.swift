import AppKit
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class WaterReflectionTests: XCTestCase {
    private let width = 800
    private let height = 480

    /// The small red sphere is above the water. Its direct image is outside
    /// the measured region. Only the planar image should enter that region.
    func testReflectionAcrossTheRiverBed() throws {
        let room = try RainSet(.flute)
        try room.pose(.frame(.meal, paper: false, throughHandset: false, flute: true),
                      yaw: 0, elevation: 0, zoom: 1)
        try checkImage(room, centre: [0.602, 0.44, -5.904], radius: 0.22, mirror: "Reflected bank",
                       columns: 133..<205, rows: 384..<448, minimum: 200)
    }

    func testReflectionThroughTheWetlandWindow() throws {
        let room = try RainSet(.rental)
        try room.pose(.frame(.television, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        try XCTUnwrap(room.desk).stage(broadcast: true, lifted: false, reducedMotion: true)
        try checkImage(room, centre: [-5.973, -0.004, -18.433], radius: 0.357, mirror: "Reflected wetland",
                       columns: 372..<398, rows: 207..<227, minimum: 22)
    }

    func testDripPoolReflectsIntoTheHollowsOnlyInTheLeakingHut() throws {
        let set = try RainSet(.hut)
        let actor = try XCTUnwrap(set.performance)
        let reflection = try set.required("Reflected roof")
        let broken = try set.required("Leaking")
        let film = try set.material("Roof_seep", below: broken)
        let mark = try set.required("RainStrike").simdWorldPosition
        XCTAssertEqual(reflection.simdWorldPosition.y, mark.y - 0.00045, accuracy: 0.00001)
        XCTAssertEqual(broken.childNodes { child, _ in child === reflection }.count, 1)
        XCTAssertFalse(film.writesToDepthBuffer)
        for moment in [RentalMoment.leak, .repaired, .wolves, .meal, .leak] {
            actor.stage(moment, reducedMotion: true)
            XCTAssertEqual(broken.isHidden, moment != .leak)
        }
        set.setClay(true)
        XCTAssertTrue(reflection.isHidden)
        set.setClay(false)
        XCTAssertFalse(reflection.isHidden)
        XCTAssertTrue(try set.material("Roof_seep", below: broken) === film)
        try set.pose(.frame(.leak, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        try checkImage(set, centre: mark + [-0.06, 0.15, -0.30], radius: 0.064, mirror: "Reflected roof",
                       columns: 8..<153, rows: 403..<476, minimum: 80)
    }

    func testReflectionInTheClearingAndVisibilityOutsideTheWolfScene() throws {
        let room = try RainSet(.hut)
        let actor = try XCTUnwrap(room.performance)
        let mirror = try room.required("Reflected pines")
        let water = try room.required("TrailRunoff")
        let field = try XCTUnwrap(mirror.parent)
        let active = try XCTUnwrap(room.material("Standing_water", below: water))
        for (moment, reduced, visible, moving) in [(RentalMoment.meal, false, false, false),
                                                    (.wolves, false, true, true),
                                                    (.warning, true, true, false),
                                                    (.safe, false, false, false),
                                                    (.wolves, true, true, false)] {
            actor.stage(moment, reducedMotion: reduced)
            XCTAssertEqual(water.isHidden, !visible)
            XCTAssertEqual(field.isHidden, !visible)
            let rate = try XCTUnwrap(active.value(forKey: "rainTimeScale") as? NSNumber)
            XCTAssertEqual(rate.floatValue, moving ? 1 : 0)
        }
        room.setClay(true)
        XCTAssertTrue(mirror.isHidden)
        room.setClay(false)
        XCTAssertFalse(mirror.isHidden)
        XCTAssertTrue(try room.material("Standing_water", below: water) === active)
        try room.pose(.frame(.wolves, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        try checkImage(room, centre: [4.167, 0.203, -1.767], radius: 0.134, mirror: "Reflected pines",
                       columns: 417..<487, rows: 422..<470, minimum: 180)
    }

    func testNaturalWolfSilhouetteInThePuddle() throws {
        let set = try RainSet(.hut)
        try XCTUnwrap(set.performance).stage(.wolves, reducedMotion: true)
        try set.pose(.frame(.wolves, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        let wolf = try set.required("Wolf0")
        let mirror = try set.required("Reflected pines")
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        set.scene.isPaused = true
        // This strip ends below the toes. Compare the same region with the
        // mirror hidden to separate the silhouette from any direct shadow.
        func strip() throws -> [UInt8] {
            try pixels(renderer, 333..<457, 436..<461).map(\.y)
        }
        let full = try strip()
        wolf.isHidden = true
        let empty = try strip()
        mirror.isHidden = true
        let direct = try strip()
        wolf.isHidden = false
        let restored = try strip()
        let hits = zip(full, empty).count { Int($1) - Int($0) > 5 }
        let shadow = zip(direct, restored).count { Int($0) - Int($1) > 5 }
        XCTAssertGreaterThan(hits - shadow, 200)
    }

    private func checkImage(_ set: RainSet, centre: SIMD3<Float>, radius: CGFloat, mirror: String,
                            columns: Range<Int>, rows: Range<Int>, minimum: Int) throws {
        let reflector = try set.required(mirror)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        set.scene.isPaused = true
        let testLight = SCNSphere(radius: radius)
        let paint = SCNMaterial()
        paint.lightingModel = .constant
        paint.diffuse.contents = NSColor.red
        paint.emission.contents = NSColor.red
        paint.emission.intensity = 2
        testLight.materials = [paint]
        let marker = SCNNode(geometry: testLight)
        marker.simdPosition = centre
        marker.castsShadow = false
        let empty = try red(renderer, columns, rows)
        set.scene.rootNode.addChildNode(marker)
        let reflected = try red(renderer, columns, rows)
        reflector.isHidden = true
        let direct = try red(renderer, columns, rows)
        reflector.isHidden = false
        marker.removeFromParentNode()
        let restored = try red(renderer, columns, rows)
        XCTAssertGreaterThan(reflected - max(empty, direct, restored), minimum, mirror)
    }

    private func red(_ renderer: SCNRenderer, _ columns: Range<Int>, _ rows: Range<Int>) throws -> Int {
        try pixels(renderer, columns, rows).count { Int($0.x) - Int(max($0.y, $0.z)) > 18 }
    }

    private func pixels(_ renderer: SCNRenderer, _ columns: Range<Int>, _ rows: Range<Int>) throws -> [SIMD3<UInt8>] {
        let frame = renderer.snapshot(atTime: 0.6, with: CGSize(width: width, height: height), antialiasingMode: .multisampling4X)
        let image = try XCTUnwrap(frame.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let format = CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                              bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: format))
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        let data = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
        var pixels: [SIMD3<UInt8>] = []
        pixels.reserveCapacity(rows.count * columns.count)
        for y in rows {
            for x in columns {
                let i = 4 * (y * width + x)
                pixels.append(SIMD3(data[i], data[i + 1], data[i + 2]))
            }
        }
        return pixels
    }
}
