import CoreImage
import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

final class CangyunRuntimeTests: XCTestCase {
    func testPackagedHubCanLoadWithoutADocumentsPack() throws {
        let root = try XCTUnwrap(AppResources.bundle.resourceURL)
        let folder = AssetPackPathFinder.buildPackPath(baseURL: root, packId: AssetConfig.ScenePack.packId,
                                                      version: AssetConfig.ScenePack.version)
        let data = try Data(contentsOf: folder.appendingPathComponent("scene.json"))
        let pack = try JSONDecoder().decode(SceneAssetPack.self, from: data)
        XCTAssertEqual(pack.sceneId, AssetConfig.ScenePack.packId)
        XCTAssertEqual(pack.version, AssetConfig.ScenePack.version)
        let files = pack.layers.map(\.textureFile) + pack.particleConfig.emitters.map(\.texture)
        for name in Set(files) {
            let actual = try XCTUnwrap(CIImage(contentsOf: folder.appendingPathComponent(name)), name)
            XCTAssertGreaterThan(actual.extent.width, 1)
        }
    }

    /// The road's scene and its GPU resources, drawn where the walk lands, where it first reaches the street and
    /// where it ends. How she walks there, is held and comes back is `WorldStageTests`' and `PlaySessionTests`'.
    @MainActor
    func testTheActualSceneIsDrawnWhereTheWalkLandsInTheStreetAndAtItsEnd() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        XCTAssertLessThan(scene.batches.count, 100)
        XCTAssertGreaterThan(scene.vertices.length, 1_000_000)
        let scanned = scene.materials.filter { $0.texture != nil && !$0.cutout }
        XCTAssertGreaterThan(scanned.count, 4)
        XCTAssertTrue(scanned.allSatisfy { $0.detail?.pixelFormat == .rgba8Unorm || $0.detail?.pixelFormat == .bgra8Unorm })
        XCTAssertTrue(scene.materials.contains { $0.cutout && $0.texture?.width == 1536 })
        XCTAssertEqual(scene.daylight.sky.width, 2048)
        XCTAssertEqual(scene.daylight.shadow.pixelFormat, .depth32Float)

        var stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        try render(scene, device: device, position: stage.simulation.motor.position, name: "Pingxi_runtime_landing")
        // The stick held a little to the right of straight ahead.
        var stick = InputFrame(context: .world, device: .keyboardMouse)
        stick.move = SIMD2(0.14, 1)
        stick.moveIsAnalog = true
        let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        var drewTheStreet = false
        for _ in 0..<4800 {
            _ = try stage.advance(stick, frameSeconds: FixedStepClock.stepSeconds, directive: roaming)
            if stage.isInTown, !drewTheStreet {
                drewTheStreet = true
                try render(scene, device: device, position: stage.simulation.motor.position, name: "Pingxi_runtime_street")
            }
        }
        XCTAssertTrue(drewTheStreet)
        let end = stage.simulation.motor.position
        XCTAssertGreaterThan(-end.z, stage.route.townEntrance)
        try render(scene, device: device, position: end, name: "Pingxi_runtime_route_end")
    }

    @MainActor
    func testWalkCheckpointCommitsThroughTheExistingSaveService() async throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: folder) }
        let url = folder.appendingPathComponent("save.json")
        let game = GameStateManager(saveURL: url, automaticallyLoad: false)
        await game.loadGame()
        let route = try CangyunWalkRoute.load(.pingxi)
        let checkpoint = CangyunWalkCheckpoint(route: .pingxi,
            point: route.move(from: route.spawn, by: SIMD2(0.6, 12)), facing: 1.1)
        // A new route may already be presenting its spawn when the outgoing
        // route's explicit checkpoint reaches the save service.
        game.walkCheckpointProvider = { CangyunWalkCheckpoint(route: .pingxi, point: route.spawn, facing: 0) }
        let saved = await game.saveWalkCheckpoint(checkpoint)
        XCTAssertTrue(saved)
        let restored = GameStateManager(saveURL: url, automaticallyLoad: false)
        await restored.loadGame()
        XCTAssertEqual(restored.saveState.walkCheckpoint, checkpoint)
        XCTAssertEqual(restored.saveState.narrative, game.saveState.narrative)
    }

    @MainActor
    func testTrainingCourtHasAStationaryFloorAndModelledHorizonInMetal() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let court = try CangyunRuntimeScene.trainingCourt(device: device, colorFormat: .bgra8Unorm)
        XCTAssertNil(court.route)
        XCTAssertTrue(court.materials.contains { !$0.horizon && $0.texture != nil && $0.detail != nil })
        XCTAssertTrue(court.materials.contains { $0.horizon && $0.texture != nil })
        try render(court, device: device, position: .zero, name: "Court_spawn", horizonOrigin: .zero)
        let beyond = SIMD3<Float>(140, 0, 115)
        try render(court, device: device, position: beyond, name: "Court_horizon", horizonOrigin: beyond)
    }

    @MainActor
    func testAuthoredPostAndItsShadowFollowTheLiveCombatTarget() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let scene = try CangyunRuntimeScene.trainingCourt(device: device, colorFormat: .bgra8Unorm)
        XCTAssertTrue(scene.hasTrainingDummy)
        let post = RenderState.CombatDummyState().position
        let camera = post + SIMD3<Float>(0, 0, 4.3)
        let gone = try render(scene, device: device, position: camera, name: "Court_post_gone")
        let live = try render(scene, device: device, position: camera, name: "Court_post", dummyPosition: post)
        let moved = try render(scene, device: device, position: camera, name: "Court_post_moved",
                               dummyPosition: post + SIMD3<Float>(1.7, 0, 0))
        // Project a point on the actual floor in the middle of the cast shadow.
        // It is outside the post silhouette in all three images.
        let light = WalkDaylight.sun
        let floor = post - SIMD3(light.x, 0, light.z) * (1.07 / light.y)
        let eye = camera + SIMD3<Float>(0, 1.65, 0)
        let vp = projection(eye: eye, target: eye + SIMD3(0.09, -0.025, -1), aspect: 1104.0 / 621)
        func intensity(_ pixels: [UInt8], at world: SIMD3<Float>) -> Int {
            let clip = vp * SIMD4(world, 1)
            let x = Int((clip.x / clip.w + 1) * 552)
            let y = Int((1 - clip.y / clip.w) * 310.5)
            let start = 4 * (y * 1104 + x)
            return pixels[start..<start+3].reduce(0) { $0 + Int($1) }
        }
        XCTAssertGreaterThan(intensity(gone, at: floor) - intensity(live, at: floor), 18)
        XCTAssertEqual(intensity(moved, at: floor), intensity(gone, at: floor), accuracy: 3)
        let center = post + SIMD3<Float>(0, 1.04, 0)
        XCTAssertGreaterThan(abs(intensity(live, at: center) - intensity(gone, at: center)), 12)
        XCTAssertEqual(intensity(moved, at: center), intensity(gone, at: center), accuracy: 3)
    }

    @discardableResult
    private func render(_ scene: CangyunRuntimeScene, device: MTLDevice,
                        position: SIMD3<Float>, name: String, horizonOrigin: SIMD3<Float>? = nil,
                        dummyPosition: SIMD3<Float>? = nil) throws -> [UInt8] {
        let width = 1104, height = 621
        let colorDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm,
            width: width, height: height, mipmapped: false)
        colorDescriptor.usage = [.renderTarget, .shaderRead]
        colorDescriptor.storageMode = .shared
        let color = try XCTUnwrap(device.makeTexture(descriptor: colorDescriptor))
        let depthDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
            width: width, height: height, mipmapped: false)
        depthDescriptor.usage = .renderTarget
        depthDescriptor.storageMode = .private
        let depth = try XCTUnwrap(device.makeTexture(descriptor: depthDescriptor))
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = color
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.51, green: 0.57, blue: 0.6, alpha: 1)
        pass.depthAttachment.texture = depth
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.clearDepth = 1
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        let depthState = MTLDepthStencilDescriptor()
        depthState.depthCompareFunction = .less
        depthState.isDepthWriteEnabled = true
        encoder.setDepthStencilState(device.makeDepthStencilState(descriptor: depthState))
        let eye = position + SIMD3<Float>(0, 1.65, 0)
        let target = eye + SIMD3<Float>(0.09, -0.025, -1)
        scene.encode(encoder,
            viewProjection: projection(eye: eye, target: target, aspect: Float(width) / Float(height)),
            eye: eye, time: 0, horizonOrigin: horizonOrigin, dummyPosition: dummyPosition)
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, "\(String(describing: command.error))")
        var pixels = [UInt8](repeating: 0, count: width * height * 4)
        color.getBytes(&pixels, bytesPerRow: width * 4,
            from: MTLRegionMake2D(0, 0, width, height), mipmapLevel: 0)
        let sampled = stride(from: 0, to: pixels.count - 4, by: 732).map {
            UInt32(pixels[$0]) << 16 | UInt32(pixels[$0 + 1]) << 8 | UInt32(pixels[$0 + 2])
        }
        XCTAssertGreaterThan(Set(sampled).count, 120)
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let rawImage = try XCTUnwrap(CIImage(mtlTexture: color, options: [.colorSpace: colorSpace]))
        let image = rawImage.transformed(by: CGAffineTransform(translationX: 0, y: CGFloat(height)).scaledBy(x: 1, y: -1))
        let context = CIContext(mtlDevice: device)
        let bitmap = try XCTUnwrap(context.createCGImage(image, from: image.extent))
        XCTAssertGreaterThan(bitmap.bytesPerRow, width * 3)
        if let directory = ProcessInfo.processInfo.environment["DFC_WORLD_EVIDENCE"] {
            let folder = URL(fileURLWithPath: directory)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try context.writePNGRepresentation(of: image, to: folder.appendingPathComponent(name + ".png"),
                format: .RGBA8, colorSpace: colorSpace)
        }
        return pixels
    }

    private func projection(eye: SIMD3<Float>, target: SIMD3<Float>, aspect: Float) -> simd_float4x4 {
        let f = simd_normalize(target - eye)
        let right = simd_normalize(simd_cross(f, SIMD3<Float>(0, 1, 0)))
        let up = simd_cross(right, f)
        let view = simd_float4x4(columns: (
            SIMD4(right.x, up.x, -f.x, 0), SIMD4(right.y, up.y, -f.y, 0), SIMD4(right.z, up.z, -f.z, 0),
            SIMD4(-simd_dot(right, eye), -simd_dot(up, eye), simd_dot(f, eye), 1)
        ))
        let y: Float = 2.111111
        let near: Float = 0.1, far: Float = 900, z = far / (near - far)
        let perspective = simd_float4x4(columns: (
            SIMD4(y / aspect, 0, 0, 0), SIMD4(0, y, 0, 0),
            SIMD4(0, 0, z, -1), SIMD4(0, 0, z * near, 0)
        ))
        return perspective * view
    }
}
