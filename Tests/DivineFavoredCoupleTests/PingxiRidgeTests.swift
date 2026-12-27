import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

@MainActor
final class PingxiRidgeTests: XCTestCase {
    private let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive

    func testUpperCourtHasTwoPassagesAndASolidPlinthFromEitherDirection() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        let blocked = CangyunWalkPoint(x: 2.38, distance: 156)
        XCTAssertFalse(route.contains(blocked))
        XCTAssertNil(route.lensGroundHeight(at: SIMD2(blocked.x, -blocked.distance)))
        XCTAssertThrowsError(try route.restore(.init(route: .pingxi, point: blocked, facing: 0)))
        for x: Float in [-1.5, 5.85] {
            let start = CangyunWalkPoint(x: x, distance: 152)
            let arrival = route.move(from: start, by: SIMD2(0, 10))
            XCTAssertEqual(arrival, CangyunWalkPoint(x: x, distance: 162))
            XCTAssertEqual(route.move(from: arrival, by: SIMD2(0, -10)), start)
            let side = CangyunWalkPoint(x: x, distance: 156)
            let stopped = route.move(from: side, by: SIMD2(x < 0 ? 9 : -9, 0))
            XCTAssertEqual(stopped.x, x < 0 ? -0.36 : 5.12, accuracy: 0.001)
            XCTAssertTrue(route.contains(stopped))
            let sliding = route.move(from: stopped, by: SIMD2(x < 0 ? 1 : -1, 1))
            XCTAssertEqual(sliding, CangyunWalkPoint(x: stopped.x, distance: 157))
            var save = SaveState()
            save.walkCheckpoint = .init(route: .pingxi, point: sliding, facing: 0.34)
            let reopened = try JSONDecoder().decode(SaveState.self, from: JSONEncoder().encode(save))
            XCTAssertEqual(reopened.schemaVersion, 7)
            let restored = try route.restore(XCTUnwrap(reopened.walkCheckpoint))
            XCTAssertEqual(restored, SIMD3(sliding.x, 16, -157))
        }
        for (from, delta, limit): (Float, Float, Float) in [(148, 30, 153.46), (163, -80, 158.54)] {
            let hit = route.move(from: .init(x: blocked.x, distance: from), by: SIMD2(0, delta))
            XCTAssertEqual(hit.distance, limit, accuracy: 0.001)
            XCTAssertTrue(route.contains(hit))
        }
    }

    func testContinuousWalkPastTheOldEndToTheLookoutAndBack() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        var stage = try WorldStage(route: route, checkpoint: nil, clips: LegacyLocomotion.walkOnly(), settings: .init())
        var walk = InputFrame(context: .world, device: .keyboardMouse)
        walk.move = SIMD2(0, 1)
        walk.down = [.moveForward]
        var placesSeen = [stage.location]
        var previous = stage.simulation.motor.position
        for _ in 0..<6000 {
            _ = try stage.advance(walk, frameSeconds: 1.0 / 30, directive: roaming)
            let position = stage.simulation.motor.position
            XCTAssertLessThan(simd_distance(previous, position), 0.055)
            previous = position
            let lens = stage.shown.camera.eye
            let floor = try XCTUnwrap(route.lensGroundHeight(at: SIMD2(lens.x, lens.z)))
            XCTAssertGreaterThanOrEqual(lens.y - floor, SurfaceClearance.groundMargin)
            if stage.location != placesSeen.last { placesSeen.append(stage.location) }
            if -position.z >= 165.6 { break }
        }
        XCTAssertEqual(placesSeen, ["平西镇外树林", "平西镇街口", "平西镇 · 粮巷", "平西镇 · 田埂",
                                    "平西镇 · 岭上石道", "平西镇 · 望山亭"])
        XCTAssertGreaterThanOrEqual(-previous.z, 165.6)
        XCTAssertEqual(previous.y, 16)
        walk.move = SIMD2(0, -1)
        walk.down = [.moveBack]
        for _ in 0..<4500 {
            _ = try stage.advance(walk, frameSeconds: 1.0 / 30, directive: roaming)
            if -stage.simulation.motor.position.z < route.spawn.distance { break }
        }
        XCTAssertLessThan(-stage.simulation.motor.position.z, route.spawn.distance)
        XCTAssertEqual(stage.location, placesSeen.first)
    }

    func testUpperBendsKeepTheFootSlopeContinuousThroughEachKnot() throws {
        let route = try CangyunWalkRoute.load(.pingxi)
        for distance: Float in [36, 43, 55, 64, 78, 96, 105, 126, 147] {
            let at = route.move(from: route.spawn, by: SIMD2(0, distance - route.spawn.distance))
            let y = try XCTUnwrap(route.height(at: at))
            let grade = route.grade(near: at.distance)
            for shift in stride(from: Float(-0.4), through: 0.4, by: 0.01) {
                let next = route.move(from: at, by: SIMD2(0, shift))
                XCTAssertEqual(y + grade.rise(by: shift), try XCTUnwrap(route.height(at: next)), accuracy: 0.00001)
            }
        }
    }

    /// Only sky and the moving flight are drawn by the daylight pass. Depth
    /// therefore isolates the flock from moving highlights and foreground trees.
    func testCranesWriteDepthAndReturnToTheSamePoseAtTheSameTime() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let daylight = try CangyunRuntimeScene.load(.pingxi, device: device).daylight
        let camera = CameraPose(eye: [0, 16, -138], target: [0, 31, -164], fieldOfView: 28)
        let view = try CameraProjection.outdoor.matrix(fieldOfView: camera.fieldOfView, aspect: 1.6) * camera.viewMatrix()
        let width = 640, height = 400
        func target(_ format: MTLPixelFormat) throws -> MTLTexture {
            let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: width,
                                                               height: height, mipmapped: false)
            desc.storageMode = .shared
            desc.usage = .renderTarget
            return try XCTUnwrap(device.makeTexture(descriptor: desc))
        }
        let colour = try target(.bgra8Unorm)
        let depth = try target(.depth32Float)
        func flight(_ time: Float) throws -> [Float] {
            let pass = MTLRenderPassDescriptor()
            pass.colorAttachments[0].texture = colour
            pass.colorAttachments[0].loadAction = .clear
            pass.depthAttachment.texture = depth
            pass.depthAttachment.loadAction = .clear
            pass.depthAttachment.storeAction = .store
            pass.depthAttachment.clearDepth = 1
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
            let lit = daylight.frame(projection: view, eye: camera.eye, time: time)
            daylight.begin(encoder, frame: lit, character: nil, dummyPosition: nil)
            encoder.endEncoding()
            command.commit()
            command.waitUntilCompleted()
            XCTAssertEqual(command.status, .completed)
            var pixels = [Float](repeating: 1, count: width * height)
            depth.getBytes(&pixels, bytesPerRow: width * MemoryLayout<Float>.stride,
                           from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
            return pixels
        }
        let leading = try flight(5)
        XCTAssertGreaterThan(leading.filter { $0 < 1 }.count, 150)
        XCTAssertNotEqual(try flight(5.3), leading)
        XCTAssertEqual(try flight(5), leading)
    }

    func testCloudBanksMoveOverTheSameDistantSlopeAndReplayAtTheSameTime() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        // Look from above the pavilion towards the opposite ridge. Exclude the
        // trees, cranes and sky by requiring identical depth at more than 160 m.
        let camera = CameraPose(eye: [1, 22, -152], target: [1, 25, 100], fieldOfView: 14)
        let projection = try CameraProjection.outdoor.matrix(fieldOfView: camera.fieldOfView, aspect: 1.6)
        let view = try projection * camera.viewMatrix()
        let cut = projection * SIMD4<Float>(0, 0, -160, 1)
        let width = 384, height = 240
        func target(_ format: MTLPixelFormat) throws -> MTLTexture {
            let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: width,
                                                                height: height, mipmapped: false)
            desc.storageMode = .shared
            desc.usage = .renderTarget
            return try XCTUnwrap(device.makeTexture(descriptor: desc))
        }
        let colour = try target(.bgra8Unorm)
        let depth = try target(.depth32Float)
        func capture(_ time: Float) throws -> (colour: [UInt32], depth: [Float]) {
            let pass = MTLRenderPassDescriptor()
            pass.colorAttachments[0].texture = colour
            pass.colorAttachments[0].loadAction = .clear
            pass.colorAttachments[0].storeAction = .store
            pass.depthAttachment.texture = depth
            pass.depthAttachment.loadAction = .clear
            pass.depthAttachment.storeAction = .store
            pass.depthAttachment.clearDepth = 1
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
            scene.encode(encoder, viewProjection: view, eye: camera.eye, time: time)
            encoder.endEncoding()
            command.commit()
            command.waitUntilCompleted()
            XCTAssertEqual(command.status, .completed)
            var pixels = [UInt32](repeating: 0, count: width * height)
            var distances = [Float](repeating: 1, count: width * height)
            let rect = MTLRegionMake2D(0, 0, width, height)
            colour.getBytes(&pixels, bytesPerRow: width * 4, from: rect, mipmapLevel: 0)
            depth.getBytes(&distances, bytesPerRow: width * 4, from: rect, mipmapLevel: 0)
            return (pixels, distances)
        }
        let still = try capture(0)
        let later = try capture(18)
        let replay = try capture(0)
        let far = still.depth.indices.filter {
            still.depth[$0] > cut.z / cut.w && still.depth[$0] < 1 && still.depth[$0] == later.depth[$0]
        }
        XCTAssertGreaterThan(far.count, width * height / 5)
        let changed = far.filter { still.colour[$0] != later.colour[$0] }
        XCTAssertGreaterThan(changed.count, far.count / 10)
        XCTAssertTrue(still.colour == replay.colour)
    }

    func testPlayableViewsKeepSunCoverageOnTheRidgeAndThroughTheVillage() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        // Match the application's internal target. Only its last pass draws BGRA8.
        let format = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: .bgra8Unorm)
        let view = try CangyunRuntimeScene.load(.pingxi, device: device, colorFormat: format)
        XCTAssertEqual(view.materials.filter { $0.surface == .hillside }.count, 1)
        let route = try XCTUnwrap(view.walkway)
        let projection = view.daylight.sunShadow.lightViewProjectionMatrix
        for distance in stride(from: Float(-7), through: 165, by: 0.5) {
            let centre = route.move(from: route.spawn, by: SIMD2(0, distance - route.spawn.distance))
            for x: Float in [-32, 32] {
                let point = route.move(from: centre, by: SIMD2(x, 0))
                let y = try XCTUnwrap(route.height(at: point))
                for height: Float in [0, 6] {
                    let clip = projection * SIMD4(point.x, y + height, -point.distance, 1)
                    XCTAssertLessThan(max(abs(clip.x), abs(clip.y)), 1)
                    XCTAssertTrue((0...1).contains(clip.z))
                }
            }
        }
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        state.enterArenaPhase(.hidden)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        let renderer = MetalRenderer(device: device, pixelFormat: .bgra8Unorm, depthPixelFormat: .depth32Float)
        let layer = CAMetalLayer()
        layer.device = device
        layer.pixelFormat = .bgra8Unorm
        layer.framebufferOnly = false
        layer.drawableSize = CGSize(width: 1440, height: 900)
        let context = CIContext(mtlDevice: device)
        let srgb = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let shots: [(String, Float, Float, Float, Float)] = [
            ("Wood", -0.18, -4.4, 0, 0),
            ("Lane", 3.1, 34, 0, 0.12),
            ("Granary", 3, 48, 0, 0.12),
            ("Fields", 0.4, 77, 0, 0.24),
            ("Ridge", -2.4, 99, 0, 0.23),
            ("Ascent", -0.3, 128, 0, 0.22),
            ("Lookout", -1.2, 148, 0.27, 0.09),
            ("Summit", 1.2, 163, 0, 0.08),
            ("Descent", 0.55, 140, .pi, 0.03),
            ("Market", 4.38, 38, 1.08, 0.13),
            ("Harvest", 1.84, 64.7, -0.16, 0.1),
            ("Hedgerow", 0.98, 70, -1.07, -0.06),
            ("Orchard", -1.61, 91, 0.84, 0.05),
            ("Tea", -0.77, 155, 1.17, 0.06),
            ("Gorge", 4.7, 164, 0.21, 0.02),
            ("Valley", -2.8, 164, -0.34, 0.10),
            ("West", -1.0, 151, -.pi * 0.64, 0.10),
            ("Wall", 1.85, 29.5, -1.05, 0.12),
            ("LaneEnd", 1.93, 64.8, 0.48, 0.13)
        ]
        for (i, shot) in shots.enumerated() {
            try autoreleasepool {
                let (name, x, distance, yaw, pitch) = shot
                let saved = CangyunWalkCheckpoint(route: .pingxi, point: .init(x: x, distance: distance), facing: yaw)
                var stage = try WorldStage(route: route, checkpoint: saved, clips: LegacyLocomotion.walkOnly(), settings: .init())
                var look = InputFrame(context: .world, device: .keyboardMouse)
                look.lookRadians.y = pitch
                _ = try stage.advance(look, frameSeconds: 1.0 / 60, directive: roaming)
                let subject = stage.shown.traveller
                let time = Double(i + 1)
                state.update3DCharacter(time: time, seconds: 1.0 / 60, traveller: subject, gaze: stage.shown.gaze)
                var light = state.godRayState
                light.enabled = false
                let frame = WorldFrame(
                    ordinal: i + 1, interval: 1.0 / 60, ambienceSeconds: 1.0 / 60, ambienceTime: time,
                    figure: .init(position: subject.position, facing: subject.facing, ground: subject.position.y),
                    camera: stage.shown.camera, projection: .outdoor, scene: view, godRays: light, reduceMotion: false)
                let drawable = try XCTUnwrap(layer.nextDrawable())
                let done = expectation(description: "Presented \(name)")
                let submitted = try renderer.render(frame, renderState: state, outputSize: layer.drawableSize, scale: 1,
                    takeDrawable: { drawable }, completed: { seconds in
                        XCTAssertNotNil(seconds)
                        done.fulfill()
                    })
                XCTAssertEqual(submitted, .committed)
                wait(for: [done], timeout: 15)
                let raw = try XCTUnwrap(CIImage(mtlTexture: drawable.texture, options: [.colorSpace: srgb]))
                let image = raw.transformed(by: CGAffineTransform(translationX: 0, y: layer.drawableSize.height).scaledBy(x: 1, y: -1))
                var pixels = [UInt8](repeating: 0, count: 144 * 90 * 4)
                context.render(image.transformed(by: CGAffineTransform(scaleX: 0.1, y: 0.1)), toBitmap: &pixels,
                               rowBytes: 144 * 4, bounds: CGRect(x: 0, y: 0, width: 144, height: 90), format: .RGBA8, colorSpace: srgb)
                XCTAssertGreaterThan(sampledColorCount(in: pixels, byteStride: 28), 120)
                for channel in 0..<3 {
                    let levels = Set(stride(from: channel, to: pixels.count, by: 4).map { pixels[$0] })
                    XCTAssertGreaterThan(levels.count, 32, "Lost colour channel \(channel) in \(name)")
                }
                if let path = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
                    let directory = URL(fileURLWithPath: path)
                    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
                    try context.writePNGRepresentation(of: image, to: directory.appendingPathComponent(name + ".png"),
                                                       format: .RGBA8, colorSpace: srgb)
                }
            }
        }
    }
}
