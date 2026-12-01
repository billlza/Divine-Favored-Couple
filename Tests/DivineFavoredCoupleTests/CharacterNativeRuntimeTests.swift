import CoreImage
import CryptoKit
@testable import GameKernel
import MetalKit
import XCTest
@testable import DivineFavoredCoupleApp

final class CharacterNativeRuntimeTests: XCTestCase {
    private var package: URL {
        URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Resources/LiQingran3D")
    }

    func testLightingUniformsHaveTheSameLayoutOnTheGPU() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader], header: shader.deletingLastPathComponent().appendingPathComponent("SwordLighting.metalh")) + """
        kernel void inspectCharacterLighting(constant LightingUniforms& lighting [[buffer(0)]],
            device float* out [[buffer(1)]]) {
            out[0] = sizeof(Light); out[1] = sizeof(LightingUniforms);
            out[2] = lighting.activeLightCount; out[3] = lighting.lights[0].type;
            out[4] = lighting.lights[0].intensity; out[5] = lighting.lights[0].color.x;
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let pipeline = try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "inspectCharacterLighting")))
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        var uniforms = LightingUniforms()
        uniforms.activeLightCount = 2
        uniforms.lights.0 = LightUniforms(Light(type: .directional, color: SIMD3(0.8,0.6,0.5), intensity: 2))
        let result = try XCTUnwrap(device.makeBuffer(length: 24, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&uniforms,length: MemoryLayout<LightingUniforms>.stride,index: 0)
        encoder.setBuffer(result,offset: 0,index: 1)
        encoder.dispatchThreads(MTLSize(width: 1,height: 1,depth: 1),threadsPerThreadgroup: MTLSize(width: 1,height: 1,depth: 1))
        encoder.endEncoding();command.commit();command.waitUntilCompleted()
        let values = result.contents().bindMemory(to: Float.self,capacity: 6)
        XCTAssertEqual(values[0],Float(MemoryLayout<LightUniforms>.stride))
        XCTAssertEqual(values[1],Float(MemoryLayout<LightingUniforms>.stride))
        XCTAssertEqual(values[2],2);XCTAssertEqual(values[3],0)
        XCTAssertEqual(values[4],2);XCTAssertEqual(values[5],0.8,accuracy: 0.001)
    }

    @MainActor
    func testBundledHumanRendersFromBothSidesAndWalksInTheActualWorld() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let renderer = try Character3DRenderer(device: device, asset: asset)
        XCTAssertTrue(renderer.usesMetreCoordinates)
        XCTAssertTrue(renderer.usesAuthoredSurfaces)
        XCTAssertGreaterThan(renderer.totalVertexCount, 100_000)
        XCTAssertEqual(renderer.boneCount, 60)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0))
        XCTAssertEqual(Set(mesh.meshes.keys), Set(MeshGroup.allCases))
        let eye = try XCTUnwrap(asset.authoredMaterials.values.first { $0.surface == .eye })
        let skin = try XCTUnwrap(asset.authoredMaterials.values.first { $0.surface == .skin && $0.albedo != nil })
        let irisAtlas = try XCTUnwrap(eye.albedo)
        let skinAtlas = try XCTUnwrap(skin.albedo)
        XCTAssertFalse(irisAtlas === skinAtlas)
        XCTAssertEqual(irisAtlas.width, 1024)
        XCTAssertEqual(skinAtlas.width, 4096)
        let detail = try XCTUnwrap(skin.detail)
        XCTAssertEqual(detail.width, 2048)
        XCTAssertFalse([MTLPixelFormat.rgba8Unorm_srgb, .bgra8Unorm_srgb].contains(detail.pixelFormat))
        XCTAssertLessThan(eye.roughness, skin.roughness)
        let rig = try XCTUnwrap(asset.authoredRig)
        XCTAssertEqual(Set(rig.clips.map(\.name)), ["idle", "walking"])
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let idle = palette(of: player)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        let walking = palette(of: player)
        XCTAssertNotEqual(walking, idle)
        // Whatever she was shown before, the same phase gives the same bones; travelling not at all, she stands.
        player.show(time: 2.9, traveller: try traveller(phase: 0.8, travelWeight: 0.4, lean: 0.05), gaze: .ahead)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        XCTAssertEqual(palette(of: player), walking)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 0), gaze: .ahead)
        XCTAssertEqual(palette(of: player), idle)

        let lights = renderer.lights
        renderer.lights = []
        // This deliberately flat lighting control has fewer shades. The lit
        // frames retain the broader colour check and must differ substantially.
        let ambient = try capture(renderer, device: device, eye: SIMD3(0,1.08,-3.0), target: SIMD3(0,0.92,0),
                                  name: "LiQingran_ambient_control", minimumShades: 30)
        renderer.lights = lights
        let lit = try capture(renderer, device: device, eye: SIMD3(0,1.08,-3.0), target: SIMD3(0,0.92,0), name: "LiQingran_front")
        XCTAssertGreaterThan(zip(ambient,lit).filter { abs(Int($0)-Int($1)) > 8 }.count,20_000)
        try capture(renderer, device: device, eye: SIMD3(1.5,1.15,-2.8), target: SIMD3(0,0.92,0), name: "LiQingran_quarter")
        try capture(renderer, device: device, eye: SIMD3(0,1.08,3.0), target: SIMD3(0,0.92,0), name: "LiQingran_back")
        try capture(renderer, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0), name: "LiQingran_portrait")
        // Her blink is timed by the shader from the ambience's time, on a cycle of 4.65 s: 2.625 s into it her eyes are
        // shut and 1.975 s into it they are open. Four seconds apart, a whole standing cycle, the rig stands alike, so
        // the shader's clock alone tells the two portraits apart.
        let paused = try Character3DRenderer(device: device, asset: asset)
        paused.update(time: 6.625, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let open = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                               name: "LiQingran_open")
        paused.update(time: 2.625, seconds: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let shut = try capture(paused, device: device, eye: SIMD3(0.12,1.64,-0.72), target: SIMD3(0,1.55,0),
                               name: "LiQingran_blink")
        XCTAssertGreaterThan(zip(open, shut).filter { abs(Int($0) - Int($1)) > 8 }.count, 500)

        let scene = try CangyunRuntimeScene.load(.pingxi, device: device)
        let state = RenderState()
        state.initialize3DCharacter(with: device)
        XCTAssertTrue(state.use3DCharacter)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
        XCTAssertEqual(state.character3DRenderer?.totalVertexCount, renderer.totalVertexCount)
        var stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        let route = stage.route
        let p = stage.simulation.motor.position
        renderer.modelMatrix.columns.3 = SIMD4(p,1)
        try capture(renderer, device: device, eye: p+SIMD3(0.8,1.6,-3.4), target: p+SIMD3(0,1,0),
                    name: "LiQingran_in_Pingxi", scene: scene)
        // Twelve seconds with forward held take her from the spawn into the town.
        var forward = InputFrame(context: .world, device: .keyboardMouse)
        forward.move = SIMD2(0, 1)
        forward.down = [.moveForward]
        let roaming = PlayModeMachine(scene: .world, activity: .roaming, overlay: .none, host: .active).directive
        for _ in 0..<1440 {
            _ = try stage.advance(forward, frameSeconds: FixedStepClock.stepSeconds, directive: roaming)
        }
        let end = stage.simulation.motor.position
        XCTAssertGreaterThan(-end.z, route.townEntrance)
        XCTAssertEqual(end.y, try XCTUnwrap(route.groundHeight(at: SIMD2(end.x, end.z))), accuracy: 0.001)
        XCTAssertTrue(route.isWalkable(SIMD2(end.x, end.z)))
        XCTAssertEqual(stage.shown.traveller.travelWeight, 1, "she is shown walking at full pace")
        renderer.update(time: 0.3, seconds: 0.3, traveller: stage.shown.traveller, gaze: stage.shown.gaze)
        renderer.modelMatrix.columns.3 = SIMD4(end,1)
        try capture(renderer, device: device, eye: end+SIMD3(0.5,1.6,3.3), target: end+SIMD3(0,1,0),
                    name: "LiQingran_walking_Pingxi", scene: scene)
        renderer.update(time: 0.6, seconds: 0.3, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        renderer.modelMatrix = simd_float4x4(diagonal: SIMD4(-1,1,-1,1))
        renderer.modelMatrix.columns.3 = SIMD4(end,1)
        try capture(renderer, device: device, eye: end+SIMD3(0.45,1.65,3.4), target: end+SIMD3(0,1.0,0),
                    name: "LiQingran_Pingxi_front", scene: scene)
        // Held behind a page for a second with forward still pressed, she stays where she stopped; played, the same
        // frames walk her on.
        let held = PlayModeMachine(scene: .world, activity: .roaming, overlay: .opaque, host: .active).directive
        var played = stage
        for _ in 0..<60 {
            _ = try stage.advance(forward, frameSeconds: 1.0 / 60, directive: held)
            _ = try played.advance(forward, frameSeconds: 1.0 / 60, directive: roaming)
        }
        XCTAssertEqual(stage.simulation.motor.position, end)
        XCTAssertGreaterThan(simd_distance(played.simulation.motor.position, end), 0.5)
        XCTAssertTrue(state.character3DRuntimeAssetStatus.isReady)
    }

    func testCorruptMeshAndInvalidRigCannotBecomeReady() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        var manifest = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: package.appendingPathComponent("liqingran.native.json"))) as? [String:Any])
        let url = directory.appendingPathComponent("liqingran.native.json")
        var badVertices = try XCTUnwrap(manifest["vertices"] as? [String:Any])
        let vertexName = try XCTUnwrap(badVertices["path"] as? String)
        var data = try Data(contentsOf: package.appendingPathComponent(vertexName));data[40] ^= 255
        try data.write(to: directory.appendingPathComponent(vertexName))
        try JSONSerialization.data(withJSONObject: manifest).write(to: url)
        XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
            XCTAssertTrue(error.localizedDescription.contains("digest mismatch"))
        }
        badVertices["path"] = "../"+vertexName;manifest["vertices"] = badVertices
        try JSONSerialization.data(withJSONObject: manifest).write(to: url)
        XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
            XCTAssertTrue(error.localizedDescription.contains("unsafe file"))
        }
        let rigURL = package.appendingPathComponent("liqingran.rig.json")
        var rig = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: rigURL)) as? [String:Any])
        var bones = try XCTUnwrap(rig["bones"] as? [[String:Any]])
        bones[1]["parent"] = 3;rig["bones"] = bones
        let decoded = try JSONDecoder().decode(CharacterRigAnimation.self, from: JSONSerialization.data(withJSONObject: rig))
        XCTAssertThrowsError(try decoded.validate())

        // A rig without a neck, whose head does not hang below its neck, or whose neck does not hang below its chest, has
        // nothing to turn to look with.
        let chest = 2, neck = 3, head = 4, shoulder = 8
        for names in [[neck: "collar"], [neck: "head", head: "neck"], [chest: "shoulder_L", shoulder: "chest"]] {
            var renamed = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: rigURL)) as? [String:Any])
            var named = try XCTUnwrap(renamed["bones"] as? [[String:Any]])
            XCTAssertEqual(named[chest]["name"] as? String, "chest")
            XCTAssertEqual(named[neck]["name"] as? String, "neck")
            XCTAssertEqual(named[head]["name"] as? String, "head")
            XCTAssertEqual(named[shoulder]["name"] as? String, "shoulder_L")
            XCTAssertEqual(named[shoulder]["parent"] as? Int, chest, "the shoulder hangs from the chest, not below the neck")
            for (index, name) in names { named[index]["name"] = name }
            renamed["bones"] = named
            let looking = try JSONDecoder().decode(CharacterRigAnimation.self,
                                                   from: JSONSerialization.data(withJSONObject: renamed))
            try looking.validate()
            XCTAssertThrowsError(try CharacterRigPlayer(rig: looking, device: device), "\(names)") { error in
                XCTAssertEqual(error.localizedDescription, "李清然人物资源校验失败 (rig chest, neck and head)")
            }
        }
    }

    /// The rig is posed from what is to be shown alone. Standing plays by the ambience's time and walking at the
    /// gait's phase, entered so that each foot is furthest forward where it lands; the walk runs on through the end of
    /// its clip without a jump; she leans about her soles towards her right for a positive lean; and her chest, neck
    /// and head each take their share of where she looks, while nothing below her chest moves for it.
    func testTheRigIsPosedFromTheAmbiencesTimeTheGaitAndTheGazeAlone() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        func bone(_ name: String) throws -> Int { try XCTUnwrap(rig.bones.firstIndex { $0.name == name }, name) }
        let footL = try bone("foot_L"), footR = try bone("foot_R")
        let chest = try bone("chest"), neck = try bone("neck"), head = try bone("head")
        let standing = try XCTUnwrap(rig.clips.first { $0.name == "idle" })
        let walking = try XCTUnwrap(rig.clips.first { $0.name == "walking" })

        // Standing plays by time: a whole standing cycle later, or earlier, she stands just as she did.
        let standingPeriod = Double(standing.frames.count) / Double(standing.fps)
        player.show(time: 1.25, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let stood = palette(of: player)
        for time in [1.25 + standingPeriod, 1.25 - standingPeriod] {
            player.show(time: time, traveller: try traveller(phase: 0.6, travelWeight: 0), gaze: .ahead)
            XCTAssertEqual(palette(of: player), stood, "\(time)")
        }
        player.show(time: 0, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        XCTAssertNotEqual(palette(of: player), stood, "standing moves on with time")

        // Walking plays at the gait's phase, whatever the time.
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        let upright = bones(of: player)
        player.show(time: 2.6, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: .ahead)
        for (index, posed) in bones(of: player).enumerated() {
            XCTAssertLessThan(simd_distance(posed.columns.3, upright[index].columns.3), 1e-5, rig.bones[index].name)
        }
        player.show(time: 0, traveller: try traveller(phase: 0.6, travelWeight: 1), gaze: .ahead)
        XCTAssertGreaterThan(simd_distance(bones(of: player)[footL].columns.3, upright[footL].columns.3), 0.05)

        // A foot is furthest forward where it lands: the left where the cycle begins, the right at its contact.
        let frames = walking.frames.count
        let contact = try XCTUnwrap(try LegacyLocomotion.walkOnly().clips.first).rightContact
        var atFrames: [[simd_float4x4]] = []
        for frame in 0..<frames {
            player.show(time: 0, traveller: try traveller(phase: Float(frame) / Float(frames), travelWeight: 1),
                        gaze: .ahead)
            atFrames.append(bones(of: player))
        }
        // She faces -z.
        let leftForward = atFrames.map { -$0[footL].columns.3.z }, rightForward = atFrames.map { -$0[footR].columns.3.z }
        XCTAssertEqual(leftForward[0], try XCTUnwrap(leftForward.max()), accuracy: 1e-5)
        XCTAssertEqual(rightForward[Int((contact * Float(frames)).rounded())], try XCTUnwrap(rightForward.max()),
                       accuracy: 1e-5)
        XCTAssertGreaterThan(leftForward[0] - leftForward[frames / 2], 0.3, "half a cycle on, the left foot is behind")

        // Between phases a tenth of a frame apart, through the end of the clip and on into its start, no bone moves
        // much further than a tenth of the most any bone moves from one of the clip's frames to the next.
        func farthest(_ a: [simd_float4x4], _ b: [simd_float4x4]) -> Float {
            zip(a, b).reduce(0) { max($0, simd_distance($1.0.columns.3, $1.1.columns.3)) }
        }
        let largest = (0..<frames).reduce(Float(0)) { max($0, farthest(atFrames[$1], atFrames[($1 + 1) % frames])) }
        XCTAssertGreaterThan(largest, 0.05)
        var previous = atFrames[0]
        for step in 1...(10 * frames) {
            player.show(time: 0, traveller: try traveller(phase: Float(step % (10 * frames)) / Float(10 * frames),
                                                          travelWeight: 1), gaze: .ahead)
            let posed = bones(of: player)
            XCTAssertLessThan(farthest(previous, posed), largest / 10 * 1.5, "at \(step) tenths of a frame")
            previous = posed
        }

        // A positive lean turns her about her soles, her head going to her right, the side she turns to.
        let lean: Float = 0.1
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1, lean: lean), gaze: .ahead)
        let leaning = bones(of: player)
        for (index, posed) in leaning.enumerated() {
            let p = upright[index].columns.3
            let rolled = SIMD4(p.x * cos(lean) + p.y * sin(lean), -p.x * sin(lean) + p.y * cos(lean), p.z, 1)
            XCTAssertLessThan(simd_distance(posed.columns.3, rolled), 1e-4, rig.bones[index].name)
        }
        XCTAssertGreaterThan(leaning[head].columns.3.x - upright[head].columns.3.x, 0.1)

        // Looking 0.6 rad to her right and 0.2 rad up, the chest takes 15 % of the turn, the neck brings it to 45 %
        // and the head to the whole, each pitched up first and then turned; below the chest nothing moves.
        let turn = SIMD2<Float>(0.6, 0.2)
        let target = SIMD3(sin(turn.x) * cos(turn.y), sin(turn.y), -cos(turn.x) * cos(turn.y))
        let gaze = try XCTUnwrap(GazeSolver.solve(eye: .zero, facing: 0, target: target))
        XCTAssertEqual(gaze.total.x, turn.x, accuracy: 1e-5)
        XCTAssertEqual(gaze.total.y, turn.y, accuracy: 1e-5)
        player.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: gaze)
        let looking = bones(of: player)
        func rotation(_ m: simd_float4x4) -> simd_float3x3 {
            simd_float3x3(SIMD3(m.columns.0.x, m.columns.0.y, m.columns.0.z), SIMD3(m.columns.1.x, m.columns.1.y, m.columns.1.z),
                          SIMD3(m.columns.2.x, m.columns.2.y, m.columns.2.z))
        }
        for (joint, share) in [(chest, Float(0.15)), (neck, 0.45), (head, 1)] {
            let turned = rotation(looking[joint]) * rotation(upright[joint]).inverse
            let expected = simd_float3x3(simd_quatf(angle: -turn.x * share, axis: SIMD3(0, 1, 0))
                                             * simd_quatf(angle: turn.y * share, axis: SIMD3(1, 0, 0)))
            for column in 0..<3 {
                XCTAssertLessThan(simd_distance(turned[column], expected[column]), 1e-4, "\(rig.bones[joint].name)")
            }
        }
        XCTAssertLessThan(simd_distance(looking[chest].columns.3, upright[chest].columns.3), 1e-6,
                          "the chest turns where it is")
        let eyes = rotation(looking[head]) * rotation(upright[head]).inverse * SIMD3<Float>(0, 0, -1)
        XCTAssertGreaterThan(eyes.x, 0.5, "to her right")
        XCTAssertGreaterThan(eyes.y, 0.15, "and up")
        func liesBelowTheChest(_ index: Int) -> Bool {
            var parent = rig.bones[index].parent
            while let above = parent {
                if above == chest { return true }
                parent = rig.bones[above].parent
            }
            return false
        }
        let unmoved = rig.bones.indices.filter { $0 != chest && !liesBelowTheChest($0) }
        XCTAssertTrue(unmoved.contains(footL) && unmoved.contains(footR))
        for index in unmoved {
            XCTAssertEqual(looking[index], upright[index], rig.bones[index].name)
        }

        // After all of that, the same time, traveller and gaze give the bones a new player gives them.
        let fresh = try CharacterRigPlayer(rig: rig, device: device)
        fresh.show(time: 0, traveller: try traveller(phase: 0.3, travelWeight: 1), gaze: gaze)
        XCTAssertEqual(palette(of: fresh), palette(of: player))
    }

    /// The bone palette the player last wrote.
    private func palette(of player: CharacterRigPlayer) -> Data {
        Data(bytes: player.buffer.contents(), count: player.buffer.length)
    }

    /// Standing at a time k frames into the idle clip, on any lap of it, shows the clip's frame k.
    func testStandingShowsTheIdleClipsFrameAtTheTime() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let idle = try XCTUnwrap(rig.clips.first { $0.name == "idle" })
        let period = Double(idle.frames.count) / Double(idle.fps)
        for k in [0, 7, 37, 61, 119] {
            let expected = posed(rig, idle.frames[k])
            for lap in [-1.0, 0, 2] {
                player.show(time: Double(k) / Double(idle.fps) + lap * period, traveller: try traveller(phase: 0.3, travelWeight: 0),
                            gaze: .ahead)
                for (index, bone) in bones(of: player).enumerated() {
                    XCTAssertLessThan(simd_distance(bone.columns.3, expected[index].columns.3), 1e-4,
                                      "frame \(k), lap \(lap), \(rig.bones[index].name)")
                }
            }
        }
    }

    /// Walking at phase k/30 shows the walking clip's frame (k + 22) mod 30, entered where the left foot lands. The feet
    /// alone cannot tell frame 22 from 23, where they stand equally far forward; every bone together can.
    func testWalkingAtAPhaseShowsTheClipFrameEnteredAtTheLeftContact() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        let walking = try XCTUnwrap(rig.clips.first { $0.name == "walking" })
        let frames = walking.frames.count
        XCTAssertEqual(frames, 30)
        XCTAssertEqual(LegacyLocomotion.leftContactPhase * Float(frames), 22, accuracy: 1e-5)
        for k in [0, 1, 8, 15, 29] {
            player.show(time: 0, traveller: try traveller(phase: Float(k) / Float(frames), travelWeight: 1), gaze: .ahead)
            let expected = posed(rig, walking.frames[(k + 22) % frames])
            for (index, bone) in bones(of: player).enumerated() {
                XCTAssertLessThan(simd_distance(bone.columns.3, expected[index].columns.3), 1e-4,
                                  "phase \(k)/\(frames), \(rig.bones[index].name)")
            }
        }
    }

    /// The travel weight is the share of the way from standing to walking: the root, which hangs from nothing, stands
    /// that share of the way between where standing and walking put it.
    func testTheTravelWeightIsTheShareOfTheWayFromStandingToWalking() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let rig = try XCTUnwrap(try CharacterNativePackage.loadBundled(device: device).authoredRig)
        XCTAssertNil(rig.bones[0].parent)
        let player = try CharacterRigPlayer(rig: rig, device: device)
        player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: 0), gaze: .ahead)
        let stood = bones(of: player)[0].columns.3
        player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: 1), gaze: .ahead)
        let walked = bones(of: player)[0].columns.3
        XCTAssertGreaterThan(simd_distance(stood, walked), 0.02, "walking carries the root away from where she stands")
        for weight: Float in [0.25, 0.5, 0.75] {
            player.show(time: 1, traveller: try traveller(phase: 0, travelWeight: weight), gaze: .ahead)
            XCTAssertLessThan(simd_distance(bones(of: player)[0].columns.3, stood + (walked - stood) * weight), 1e-5, "\(weight)")
        }
    }

    /// The bones of one of `rig`'s clip frames in her model space, found from the frame alone.
    private func posed(_ rig: CharacterRigAnimation, _ frame: [CharacterRigAnimation.Transform]) -> [simd_float4x4] {
        var world: [simd_float4x4] = []
        for (index, bone) in rig.bones.enumerated() {
            world.append((bone.parent.map { world[$0] } ?? matrix_identity_float4x4) * frame[index].matrix)
        }
        return world
    }

    /// Each bone as the player last posed it, in her model space.
    private func bones(of player: CharacterRigPlayer) -> [simd_float4x4] {
        let skin = player.buffer.contents().bindMemory(to: simd_float4x4.self, capacity: player.rig.bones.count)
        return player.rig.bones.indices.map { skin[$0] * simd_inverse(player.rig.bones[$0].inverseBindMatrix) }
    }

    /// The traveller at the origin facing -z, `phase` into the shipping clips' gait, with `travelWeight` of travelling
    /// over standing and leaning by `lean`.
    private func traveller(phase: Float, travelWeight: Float, lean: Float = 0) throws -> TravellerPose {
        let gait = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        return TravellerPose(position: .zero, facing: 0, gaitPhase: phase, cycle: gait.cycle,
                             playbackRate: gait.playbackRate, travelWeight: travelWeight, lean: lean)
    }

    @discardableResult
    private func capture(_ renderer: Character3DRenderer, device: MTLDevice, eye: SIMD3<Float>,
                         target: SIMD3<Float>, name: String, scene: CangyunRuntimeScene? = nil,
                         minimumShades: Int = 100) throws -> [UInt8] {
        let width = 1200, height = 1000
        let shader = package.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader], header: shader.deletingLastPathComponent().appendingPathComponent("SwordLighting.metalh"))
        let library = try device.makeLibrary(source: source, options: nil)
        let description = MTLRenderPipelineDescriptor()
        description.vertexFunction = library.makeFunction(name: "authoredCharacterVertexShader")
        description.fragmentFunction = library.makeFunction(name: "authoredCharacterFragmentShader")
        description.vertexDescriptor = CharacterVertex.vertexDescriptor
        description.colorAttachments[0].pixelFormat = .bgra8Unorm
        description.depthAttachmentPixelFormat = .depth32Float
        let pipeline = try device.makeRenderPipelineState(descriptor: description)
        let colorDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm,width: width,height: height,mipmapped: false)
        colorDescriptor.usage = [.renderTarget,.shaderRead];colorDescriptor.storageMode = .shared
        let color = try XCTUnwrap(device.makeTexture(descriptor: colorDescriptor))
        let depthDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,width: width,height: height,mipmapped: false)
        depthDescriptor.usage = .renderTarget;depthDescriptor.storageMode = .private
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = color;pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor = MTLClearColor(red: 0.16,green: 0.20,blue: 0.21,alpha: 1)
        pass.depthAttachment.texture = device.makeTexture(descriptor: depthDescriptor)
        pass.depthAttachment.loadAction = .clear;pass.depthAttachment.clearDepth = 1
        let queue = try XCTUnwrap(device.makeCommandQueue()), command = try XCTUnwrap(queue.makeCommandBuffer())
        let depthState = MTLDepthStencilDescriptor();depthState.isDepthWriteEnabled = true;depthState.depthCompareFunction = .less
        let depthTest = try XCTUnwrap(device.makeDepthStencilState(descriptor: depthState))
        let shadowImage = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float, width: 1536, height: 1536, mipmapped: false)
        shadowImage.usage = [.renderTarget, .shaderRead]
        shadowImage.storageMode = .private
        description.fragmentFunction = try XCTUnwrap(library.makeFunction(name: "authoredCharacterDepthCoverage"))
        description.colorAttachments[0].pixelFormat = .invalid
        let shadowPipeline = try device.makeRenderPipelineState(descriptor: description)
        renderer.walkDaylight = scene?.daylight
        CharacterKeyShadow.encode(renderer, on: command, texture: try XCTUnwrap(device.makeTexture(descriptor: shadowImage)),
                                  depthState: depthTest, strength: 0.65, biasMetres: 0.002) { _ in shadowPipeline }
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        encoder.setDepthStencilState(depthTest)
        let vp = projection(eye: eye,target: target,aspect: Float(width)/Float(height))
        if let scene {
            scene.encode(encoder, viewProjection: vp, eye: eye, time: 0, character: renderer)
        }
        encoder.setRenderPipelineState(pipeline)
        renderer.render(encoder: encoder,viewProjection: vp,cameraPosition: eye,pipelineForGroup: { _ in pipeline })
        encoder.endEncoding();command.commit();command.waitUntilCompleted()
        XCTAssertEqual(command.status,.completed,"\(String(describing: command.error))")
        var bytes = [UInt8](repeating: 0,count: width*height*4)
        color.getBytes(&bytes,bytesPerRow: width*4,from: MTLRegionMake2D(0,0,width,height),mipmapLevel: 0)
        XCTAssertGreaterThan(sampledColorCount(in: bytes, byteStride: 412), minimumShades)
        if let folder = ProcessInfo.processInfo.environment["DFC_CHARACTER_EVIDENCE"] {
            let directory = URL(fileURLWithPath: folder)
            try FileManager.default.createDirectory(at: directory,withIntermediateDirectories: true)
            let raw = try XCTUnwrap(CIImage(mtlTexture: color, options: [.colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!]))
            let image = raw.transformed(by: CGAffineTransform(translationX: 0,y: CGFloat(height)).scaledBy(x: 1,y: -1))
            try CIContext(mtlDevice: device).writePNGRepresentation(of: image,to: directory.appendingPathComponent(name+".png"),
                format: .RGBA8,colorSpace: CGColorSpaceCreateDeviceRGB())
        }
        return bytes
    }

    private func projection(eye: SIMD3<Float>, target: SIMD3<Float>, aspect: Float) -> simd_float4x4 {
        let f = simd_normalize(target-eye),right = simd_normalize(simd_cross(f,SIMD3<Float>(0,1,0)))
        let up = simd_cross(right,f)
        let view = simd_float4x4(columns: (
            SIMD4(right.x,up.x,-f.x,0),SIMD4(right.y,up.y,-f.y,0),SIMD4(right.z,up.z,-f.z,0),
            SIMD4(-simd_dot(right,eye),-simd_dot(up,eye),simd_dot(f,eye),1)))
        let y: Float = 2.4, near: Float = 0.04, far: Float = 900, z = far/(near-far)
        return simd_float4x4(columns:(SIMD4(y/aspect,0,0,0),SIMD4(0,y,0,0),SIMD4(0,0,z,-1),SIMD4(0,0,z*near,0)))*view
    }
}
