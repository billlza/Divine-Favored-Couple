import AppKit
import Metal
import SceneKit
import XCTest
import os
@testable import DivineFavoredCoupleApp

/// Sample the renderer's world-space particle stripes. Birth events are dense,
/// whereas collision events supply indices into the active particle pool.
private final class DropEvents: Sendable {
    private let points = OSAllocatedUnfairLock(initialState: [SIMD3<Float>]())
    var recorded: [SIMD3<Float>] { points.withLock { $0 } }

    func observe(_ emitter: SCNParticleSystem, event: SCNParticleEvent) {
        let property: SCNParticleSystem.ParticleProperty = event == .birth ? .position : .contactPoint
        emitter.handle(event, forProperties: [property]) { [points] data, stride, indices, count in
            for j in 0..<count {
                let particle = indices.map { Int($0[j]) } ?? j
                let address = data[0].advanced(by: stride[0] * particle)
                // SceneKit supplies three floats, without SIMD3's trailing padding.
                let point = SIMD3<Float>(address.loadUnaligned(as: Float.self),
                                         address.loadUnaligned(fromByteOffset: 4, as: Float.self),
                                         address.loadUnaligned(fromByteOffset: 8, as: Float.self))
                points.withLock { $0.append(point) }
            }
        }
    }
}

@MainActor
final class RainDetailTests: XCTestCase {
    func testOnlyWaterContactsStartWavesAndRepairsStopThem() throws {
        let set = try RainSet(.hut)
        let actor = try XCTUnwrap(set.performance)
        let target = try set.required("RainStrike").simdWorldPosition
        let drops = try XCTUnwrap(set.required("Drip").particleSystems?.first)
        let waves = try XCTUnwrap(drops.systemSpawnedOnCollision)
        XCTAssertNotNil(waves.particleImage)
        let contacts = DropEvents(), births = DropEvents()
        contacts.observe(drops, event: .collision)
        births.observe(waves, event: .birth)
        let renderer = try render(set)
        renderer.isPlaying = true
        actor.stage(.leak, reducedMotion: false)
        try set.pose(.frame(.leak, paper: false, throughHandset: false), yaw: 0, elevation: 0, zoom: 1)
        func draw(_ frames: Range<Int>) {
            for frame in frames {
                let t = Double(frame) / 24
                renderer.sceneTime = t
                _ = renderer.snapshot(atTime: t, with: .init(width: 320, height: 192), antialiasingMode: .none)
            }
        }
        draw(0..<14)
        XCTAssertTrue(contacts.recorded.isEmpty && births.recorded.isEmpty)
        draw(14..<48)
        let impacts = contacts.recorded
        XCTAssertGreaterThanOrEqual(impacts.count, 3)
        XCTAssertEqual(births.recorded.count, impacts.count)
        for (hit, wave) in zip(impacts, births.recorded) {
            XCTAssertLessThan(simd_distance(hit, target), 0.0007)
            XCTAssertLessThan(simd_distance(hit, wave), 0.00001)
        }
        actor.stage(.repaired, reducedMotion: false)
        draw(48..<74)
        actor.stage(.leak, reducedMotion: true)
        draw(74..<100)
        XCTAssertEqual(contacts.recorded, impacts)
        XCTAssertEqual(births.recorded.count, impacts.count)
    }

    func testWindowLightCannotShineThroughTheNoseAndClosedLips() throws {
        let set = try RainSet(.hut)
        let actor = try XCTUnwrap(set.performance)
        actor.stage(.reply(.voice), reducedMotion: true)
        let renderer = try render(set)
        try set.pose(.frame(.reply(.voice), paper: false, throughHandset: false), yaw: 0.58, elevation: 0.017, zoom: 0.24)
        set.camera.simdPosition.y += 0.035
        set.camera.camera?.wantsDepthOfField = false
        set.camera.camera?.bloomIntensity = 0
        let width = 1080, height = 648
        let shot = renderer.snapshot(atTime: 0.6, with: CGSize(width: width, height: height), antialiasingMode: .multisampling4X)
        let image = try XCTUnwrap(shot.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                              bytesPerRow: width * 4, space: space,
                                              bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        let pixels = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
        // Narrow to the mouth and nose. The ear, lamp and cornea may legitimately be bright.
        var blue = 0, warm = 0
        for y in 220..<428 {
            for x in 248..<594 {
                let i = 4 * (x + width * y)
                let r = Int(pixels[i]), b = Int(pixels[i + 2])
                if b > 185, b > r + 18 { blue += 1 }
                if r > 90, r > b + 25 { warm += 1 }
            }
        }
        XCTAssertGreaterThan(warm, 32_000, "Expected the lower part of the face")
        XCTAssertLessThan(blue, 5, "The window is shining through a closed mouth")
    }

    private func render(_ set: RainSet) throws -> SCNRenderer {
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = set.scene
        renderer.pointOfView = set.camera
        renderer.autoenablesDefaultLighting = false
        return renderer
    }
}
