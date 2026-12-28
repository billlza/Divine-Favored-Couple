import AppKit
import GameKernel
import Metal
import SceneKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class AtlasLandscapeTests: XCTestCase {
    func testPingxiMasonryKeepsShadowDetailInTheGrass() async throws {
        let landscape = try await AtlasLandscapeLoader.shared.load("pingxi")
        let lens = try XCTUnwrap(landscape.camera.camera)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = landscape.scene
        renderer.pointOfView = landscape.camera

        // The left verge contains small leaves against the gaps between two stone courses.
        // Compare the same shot without contact shadows to separate lost detail from dark pigments.
        func verge() throws -> [Int] {
            let size = CGSize(width: 960, height: 576)
            let image = renderer.snapshot(atTime: 0, with: size, antialiasingMode: .multisampling4X)
            let cg = try XCTUnwrap(image.cgImage(forProposedRect: nil, context: nil, hints: nil))
            let crop = try XCTUnwrap(cg.cropping(to: CGRect(x: 135, y: 367, width: 249, height: 153)))
            let rgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
            let context = try XCTUnwrap(CGContext(data: nil, width: crop.width, height: crop.height,
                bitsPerComponent: 8, bytesPerRow: crop.width * 4, space: rgb,
                bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
            context.draw(crop, in: CGRect(x: 0, y: 0, width: crop.width, height: crop.height))
            let pixels = try XCTUnwrap(context.data).assumingMemoryBound(to: UInt8.self)
            return (0..<(crop.width * crop.height)).map { i in
                let p = pixels.advanced(by: 4 * i)
                return (54 * Int(p[0]) + 183 * Int(p[1]) + 19 * Int(p[2])) / 256
            }
        }
        let shaded = try verge()
        lens.screenSpaceAmbientOcclusionIntensity = 0
        let unshaded = try verge()
        XCTAssertEqual(shaded.count, unshaded.count)
        let loss = zip(unshaded, shaded).map { $0 - $1 }
        // Keep contact where blades emerge but avoid painting whole clusters black.
        XCTAssertGreaterThan(loss.filter { $0 > 6 }.count, loss.count / 50)
        XCTAssertLessThan(loss.filter { $0 > 42 }.count, loss.count / 100)
    }

    func testLakeReflectionChangesPixelsAndLeavesTheClayView() async throws {
        let landscape = try await AtlasLandscapeLoader.shared.load("dragon_lake")
        let root = landscape.scene.rootNode
        let mirrors = root.childNodes { node, _ in node.geometry is SCNFloor }
        XCTAssertEqual(mirrors.count, 1)
        let mirror = try XCTUnwrap(mirrors.first)
        XCTAssertEqual(mirror.parent?.name, "Detail_drownedSilver")
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = landscape.scene
        renderer.pointOfView = landscape.camera
        let water = try frame(renderer, stop: "dragon_lake", label: "reflected")
        mirror.isHidden = true
        let matte = try frame(renderer, stop: "dragon_lake", label: "without-reflection")
        XCTAssertGreaterThan(pixelChange(water, matte), 1)
        mirror.isHidden = false
        landscape.setClay(true)
        XCTAssertTrue(mirror.isHidden)
        landscape.setClay(false)
        XCTAssertFalse(mirror.isHidden)
        let restored = try frame(renderer, stop: "dragon_lake", label: "restored")
        XCTAssertLessThan(pixelChange(water, restored), 1)
    }

    func testDraggingBackAndForthKeepsTheAtlasHorizonLevel() async throws {
        let scene = try await AtlasLandscapeLoader.shared.load("two_skies")
        let lens = scene.camera
        let initial = lens.simdWorldUp
        for _ in 0..<4 {
            for (h, v): (CGFloat, CGFloat) in [(-100, -50), (71, 50), (100, 50), (-55, -30)] {
                scene.orbit(horizontal: h, vertical: v, magnification: -1)
                XCTAssertEqual(lens.simdWorldRight.y, 0, accuracy: 0.0001)
                let forward = simd_normalize(scene.shot.aim - lens.simdWorldPosition)
                XCTAssertLessThan(simd_distance(forward, lens.simdWorldFront), 0.0001)
            }
            scene.resetView()
            XCTAssertLessThan(simd_distance(lens.simdWorldUp, initial), 0.0001)
        }
    }

    func testTheSoundBarrierHasAnEdgeButShowsTheMessenger() async throws {
        let landscape = try await AtlasLandscapeLoader.shared.load("muted_jade")
        let barrier = try XCTUnwrap(landscape.scene.rootNode.childNode(
            withName: "Detail_silentGlass", recursively: true))
        let glass = try XCTUnwrap(barrier.geometry?.firstMaterial)
        XCTAssertFalse(barrier.castsShadow)
        XCTAssertFalse(glass.writesToDepthBuffer)
        XCTAssertTrue(glass.readsFromDepthBuffer)
        let renderer = SCNRenderer(device: try XCTUnwrap(MTLCreateSystemDefaultDevice()), options: nil)
        renderer.scene = landscape.scene
        renderer.pointOfView = landscape.camera
        defer {
            barrier.isHidden = false
            landscape.setClay(false)
            barrier.geometry?.firstMaterial = glass
        }
        let lit = try frame(renderer, stop: "muted_jade", label: "barrier")
        barrier.isHidden = true
        let clear = try frame(renderer, stop: "muted_jade", label: "uncovered")
        barrier.isHidden = false
        let stone = SCNMaterial()
        stone.lightingModel = .constant
        stone.diffuse.contents = NSColor.white
        barrier.geometry?.firstMaterial = stone
        let solid = try frame(renderer, stop: "muted_jade", label: "opaque")
        barrier.geometry?.firstMaterial = glass
        let edge = pixelChange(lit, clear)
        let occluded = pixelChange(solid, clear)
        XCTAssertGreaterThan(occluded, 10)
        XCTAssertGreaterThan(edge, 0.25)
        XCTAssertLessThan(edge, 0.32 * occluded)
        landscape.setClay(true)
        let neutral = try XCTUnwrap(barrier.geometry?.firstMaterial)
        XCTAssertFalse(neutral.writesToDepthBuffer)
        XCTAssertLessThan(neutral.transparency, 0.15)
        landscape.setClay(false)
        XCTAssertTrue(barrier.geometry?.firstMaterial === glass)
    }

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
                assertUnobstructed(landscape, stop: stop.id)
                let front = try frame(renderer, stop: stop.id, label: "model")
                landscape.orbit(horizontal: -74, vertical: 12)
                assertUnobstructed(landscape, stop: stop.id + " right")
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
                checkOrbitLimits(landscape, stop: stop.id)
                landscape.resetView()
                XCTAssertLessThan(simd_distance(camera.simdPosition, landscape.shot.eye), 0.001)
            }
        }
    }

    /// Mid-arc probes catch thin posts that clear the ends of a drag.
    private func checkOrbitLimits(_ landscape: AtlasLandscape, stop: String) {
        func check(_ h: CGFloat, _ v: CGFloat, _ pinch: CGFloat) {
            landscape.resetView()
            landscape.orbit(horizontal: h, vertical: v, magnification: pinch)
            assertUnobstructed(landscape, stop: "\(stop) at \(h),\(v),\(pinch)")
        }
        check(74, 12, 0)
        for pinch: CGFloat in [-1, 1] {
            for sign: CGFloat in [-1, 1] {
                check(53 * sign, 0, pinch)
                check(100 * sign, -50, pinch)
                check(100 * sign, 50, pinch)
            }
        }
    }

    /// A close lintel or a blossom across the entire lens can still produce
    /// a colourful picture that changes on orbit. Probe the actual foreground.
    private func assertUnobstructed(_ landscape: AtlasLandscape, stop: String) {
        let camera = landscape.camera
        let eye = camera.simdWorldPosition
        let aim = landscape.shot.aim
        let right = camera.simdWorldRight, up = camera.simdWorldUp
        let reach = simd_distance(eye, aim)
        var blocked = 0
        for x: Float in [-0.2, 0, 0.2] {
            for y: Float in [-0.12, 0, 0.12] {
                let ray = camera.simdWorldFront + right * x + up * y
                let end = eye + ray * reach * 0.22
                let hit = landscape.scene.rootNode.hitTestWithSegment(
                    from: SCNVector3(eye), to: SCNVector3(end),
                    options: [SCNHitTestOption.backFaceCulling.rawValue: false,
                              SCNHitTestOption.searchMode.rawValue: SCNHitTestSearchMode.any.rawValue])
                if !hit.isEmpty { blocked += 1 }
            }
        }
        XCTAssertLessThanOrEqual(blocked, 1, stop)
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
