import AppKit
import GameKernel
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class AtlasLandscapeTests: XCTestCase {
    func testEveryCatalogueStopRendersGeometryAtMultipleDepthsFromTwoCameras() async throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        for stop in CangyunJourney.stops {
            let landscape = try await AtlasLandscapeLoader.shared.load(stop.id)
            try autoreleasepool {
                let root = landscape.scene.rootNode
                let camera = landscape.camera
                let original = root.childNodes { n, _ in n.geometry != nil && !(n.geometry is SCNFloor) }
                let surfaces = try original.map { try XCTUnwrap($0.geometry) }
                let tanHalfFOV = tan(Float(landscape.shot.lens) * .pi / 360)
                var names = Set<String>()
                var distances = [Float]()
                for v: Float in [-0.82, -0.46, -0.06, 0.35] {
                    for u: Float in [-0.81, -0.42, 0, 0.43, 0.80] {
                        let ray = camera.simdWorldFront + tanHalfFOV * (u * camera.simdWorldRight + (v * 0.58) * camera.simdWorldUp)
                        let hit = root.hitTestWithSegment(from: SCNVector3(landscape.shot.eye),
                            to: SCNVector3(landscape.shot.eye + ray * Float(landscape.shot.far)),
                            options: [SCNHitTestOption.backFaceCulling.rawValue: false, SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.closest.rawValue]).first
                        if let hit {
                            names.insert(hit.node.name ?? "")
                            distances.append(simd_dot(SIMD3<Float>(hit.worldCoordinates)-landscape.shot.eye, camera.simdWorldFront))
                        }
                    }
                }
                XCTAssertGreaterThan(names.count, 2, stop.id)
                XCTAssertGreaterThan(try XCTUnwrap(distances.max()), 1.4 * (try XCTUnwrap(distances.min())), stop.id)
                let renderer = SCNRenderer(device: device, options: nil)
                renderer.scene = landscape.scene
                renderer.pointOfView = camera
                let front = try frame(renderer, stop: stop.id, label: "model")
                landscape.orbit(horizontal: -74, vertical: 12)
                let side = try frame(renderer, stop: stop.id, label: "orbit")
                XCTAssertGreaterThan(pixelChange(front, side), 2, stop.id)
                landscape.setClay(true)
                for n in original {
                    XCTAssertTrue(n.geometry?.sources(for: .texcoord).isEmpty == true)
                    XCTAssertTrue(n.geometry?.sources(for: .color).isEmpty == true)
                }
                let clay = try frame(renderer, stop: stop.id, label: "clay")
                XCTAssertGreaterThan(pixelChange(side, clay), 4, stop.id)
                landscape.setClay(false)
                for (node, geometry) in zip(original, surfaces) { XCTAssertTrue(node.geometry === geometry) }
                landscape.resetView()
                XCTAssertLessThan(simd_distance(camera.simdPosition, landscape.shot.eye), 0.001)
            }
        }
    }

    func testQingyunApproachKeepsTheAuthoredTreadsAboveTheTerrain() async throws {
        let landscape = try await AtlasLandscapeLoader.shared.load("qingyun")
        // Metres measured vertically on the original Blender stairs, from the first landing to the court.
        let samples: [(Float, Float)] = [(-29,4.4780),(-26,5.3104),(-23,6.1580),(-21,6.6671),
            (-18,7.0328),(-16,7.0305),(-12,8.0235),(-9,8.8776),(-6,9.5868),(-4,9.5774)]
        for (y, height) in samples {
            let hit = try XCTUnwrap(landscape.scene.rootNode.hitTestWithSegment(
                from: SCNVector3(0.12,13,-y), to: SCNVector3(0.12,-6,-y),
                options: [SCNHitTestOption.backFaceCulling.rawValue: false, SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.closest.rawValue]).first)
            XCTAssertTrue(hit.node.name?.hasPrefix("Weathered_flagstone_") == true, "y=\(y), \(hit.node.name ?? "")")
            XCTAssertEqual(Float(hit.worldCoordinates.y), height, accuracy: 0.002)
        }
    }

    private func frame(_ renderer: SCNRenderer, stop: String, label: String) throws -> [UInt8] {
        let evidence = ProcessInfo.processInfo.environment["DFC_ATLAS_EVIDENCE"]
        let size = evidence == nil ? CGSize(width: 320, height: 184) : CGSize(width: 960, height: 554)
        let frame = renderer.snapshot(atTime: 0, with: size, antialiasingMode: .multisampling2X)
        let image = try XCTUnwrap(frame.cgImage(forProposedRect: nil, context: nil, hints: nil))
        if let evidence {
            let url = URL(fileURLWithPath: evidence).appendingPathComponent("\(stop)-\(label).jpg")
            try XCTUnwrap(NSBitmapImageRep(cgImage: image).representation(using: .jpeg, properties: [.compressionFactor: 0.92]))
                .write(to: url)
        }
        let width = 144, height = 84
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width*4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
        let bytes = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
        return Array(UnsafeBufferPointer(start: bytes, count: width*height*4))
    }

    private func pixelChange(_ a: [UInt8], _ b: [UInt8]) -> Double {
        var difference = 0
        for i in a.indices where i % 4 != 3 { difference += abs(Int(a[i])-Int(b[i])) }
        return Double(difference) / Double(a.count/4*3)
    }
}
