@testable import GameKernel
import Metal
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class TravelFootingTests: XCTestCase {
    /// Read the actual cloth soles and the skinning palette. The probe calls the very same
    /// post-skin transform as the scene and checks its output against the route's floor.
    func testMetalKeepsAPlantedSoleThroughTurnsStartsAndGradeChanges() throws {
        try checkContact(calibrated: false)
        try checkContact(calibrated: true)
    }

    /// The chapter boots are independent of the observer. Compare the
    /// skinned output (including the two millimetre solver lift) with the
    /// actual boards of the gallery and the flat top of the rock shelf.
    func testChapterSolesAtEveryFrameAndHalfFrame() throws {
        struct Packet: Decodable { let motion: JourneyMotion }
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let actor = try Character3DRenderer(device: device, asset: asset)
        let player = try XCTUnwrap(actor.authoredRigPlayer)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.innerRobe))
        let samples = try soles(in: mesh, bones: player.rig.bones)
        let pipeline = try probe(device)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let stance = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        let bytes = samples.count * MemoryLayout<SIMD4<Float>>.stride
        let input = try XCTUnwrap(samples.withUnsafeBytes { storage in
            device.makeBuffer(bytes: try XCTUnwrap(storage.baseAddress), length: storage.count)
        })
        let floors: [(CangyunWalkRoute.ID, Float)] = [(.quietReply, 6.37177), (.arrayEdge, 18.67), (.silentPeak, 23.671),
                                                 (.spiritSight, 19.21), (.heldAnswer, 9.855), (.baitPlan, 17.241)]
        for (id, floor) in floors {
            let route = try CangyunWalkRoute.load(id)
            let url = try XCTUnwrap(AppResources.bundle.url(forResource: id.rawValue + ".runtime", withExtension: "json"))
            let motion = try JSONDecoder().decode(Packet.self, from: Data(contentsOf: url)).motion
            let take = try XCTUnwrap(motion.heroine)
            try take.validate(expecting: XCTUnwrap(id.armature))
            let count = 2 * take.clip.frames.count - 1
            let output = try XCTUnwrap(device.makeBuffer(length: bytes * count, options: .storageModeShared))
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
            encoder.setComputePipelineState(pipeline)
            encoder.setBuffer(input, offset: 0, index: 0)
            var lowestRaw = Float.infinity
            for i in 0..<count {
                let sample = try XCTUnwrap(take.sample(at: Float(i) / 48))
                let point = take.position(for: sample)
                var drape = ChapterDrape.openAir
                drape.take = sample
                let pose = stance.pose(at: point, facing: take.facing)
                actor.update(time: Double(i) / 48, seconds: 0, traveller: pose, gaze: .ahead, drape: drape)
                let feet = try XCTUnwrap(player.footing)
                var state = CharacterUniforms()
                state.modelMatrix = CharacterPlacement.model(at: point, facing: take.facing, metreCoordinates: true)
                state.footing = feet.fit(route.grade(near: -point.z), model: state.modelMatrix)
                lowestRaw = min(lowestRaw, 0.002 - state.footing.correction.z)
                encoder.setBytes(&state, length: MemoryLayout<CharacterUniforms>.stride, index: 1)
                encoder.setBytes(player.buffer.contents(), length: player.buffer.length, index: 2)
                encoder.setBuffer(output, offset: i * bytes, index: 3)
                encoder.dispatchThreads(MTLSize(width: samples.count, height: 1, depth: 1),
                                        threadsPerThreadgroup: MTLSize(width: pipeline.threadExecutionWidth, height: 1, depth: 1))
            }
            encoder.endEncoding()
            command.commit()
            command.waitUntilCompleted()
            if let error = command.error { throw error }
            XCTAssertEqual(command.status, .completed)
            let result = output.contents().bindMemory(to: SIMD4<Float>.self, capacity: samples.count * count)
            var range = SIMD2<Float>(.infinity, -.infinity)
            for tick in 0..<count {
                var gap = Float.infinity
                for j in samples.indices { gap = min(gap, result[tick * samples.count + j].y - floor) }
                XCTAssertEqual(gap, take.origin.y + 0.002 - floor, accuracy: 0.00014, "\(id) at \(tick)/48")
                range = SIMD2(min(range.x, gap), max(range.y, gap))
            }
            print("Metal soles", id, count, "samples, raw low", lowestRaw, "final gap", range)
            XCTAssertGreaterThan(range.x, 0)
            XCTAssertLessThan(range.y, 0.0022)
        }
    }

    private func checkContact(calibrated: Bool) throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let actor = try Character3DRenderer(device: device, asset: asset)
        let player = try XCTUnwrap(actor.authoredRigPlayer)
        let route = try CangyunWalkRoute.load(.pingxi)
        let mesh = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.innerRobe))
        let samples = try soles(in: mesh, bones: player.rig.bones)
        let pipeline = try probe(device)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let animation = LocomotionAnimator(clips: try LegacyLocomotion.walkOnly())
        let count = 60
        let weights: [Float] = [0, 0.25, 0.5, 0.75, 1]
        let bytes = samples.count * MemoryLayout<SIMD4<Float>>.stride
        let input = try XCTUnwrap(samples.withUnsafeBytes { data in
            device.makeBuffer(bytes: try XCTUnwrap(data.baseAddress), length: data.count)
        })
        let output = try XCTUnwrap(device.makeBuffer(length: bytes * count * weights.count, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBuffer(input, offset: 0, index: 0)
        var frame = 0
        var uncorrected: Float = 0
        let locations: [Float] = [-3.1, -3, 1.6, 3.8, 4, 4.05, 7.88, 9.2, 16]
        for weight in weights {
            for step in 0..<count {
                let phase = Float(step) / Float(count)
                let facing = 2 * Float.pi * phase
                let lean: Float = step.isMultiple(of: 2) ? LocomotionAnimator.maximumLean : -LocomotionAnimator.maximumLean
                let distance = locations[frame % locations.count]
                let y = try XCTUnwrap(route.groundHeight(at: SIMD2(0.5, -distance)))
                let point = SIMD3<Float>(0.5, y, -distance)
                let pose = TravellerPose(position: point, facing: facing, gaitPhase: phase, cycle: animation.cycle,
                                         playbackRate: 1, travelWeight: weight, lean: lean)
                actor.update(time: 0.5, seconds: 0, traveller: pose, gaze: .ahead)
                let feet = try XCTUnwrap(player.footing)
                var state = CharacterUniforms()
                if calibrated {
                    state.modelMatrix = CharacterPlacement.model(at: point, facing: facing, metreCoordinates: true)
                } else {
                    state.modelMatrix = simd_float4x4(simd_quatf(angle: -facing, axis: [0, 1, 0]))
                    state.modelMatrix.columns.3 = SIMD4(point, 1)
                }
                let grade = route.grade(near: distance)
                state.footing = feet.fit(grade, model: state.modelMatrix)
                uncorrected = max(uncorrected, state.footing.correction.z)
                let shadows = feet.shadows(model: state.modelMatrix, grade: grade, strength: 1)
                XCTAssertEqual(simd_length(shadows.forward), 1, accuracy: 0.00001)
                XCTAssertEqual(max(shadows.left.w, shadows.right.w), 1, accuracy: 0.00001)
                encoder.setBytes(&state, length: MemoryLayout<CharacterUniforms>.stride, index: 1)
                encoder.setBytes(player.buffer.contents(), length: player.buffer.length, index: 2)
                encoder.setBuffer(output, offset: frame * bytes, index: 3)
                encoder.dispatchThreads(MTLSize(width: samples.count, height: 1, depth: 1),
                                        threadsPerThreadgroup: MTLSize(width: pipeline.threadExecutionWidth, height: 1, depth: 1))
                frame += 1
            }
        }
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, String(describing: command.error))
        XCTAssertGreaterThan(uncorrected, 0.009, "The sweep must include the short leg in mid-blend")
        let result = output.contents().bindMemory(to: SIMD4<Float>.self, capacity: samples.count * frame)
        for shot in 0..<frame {
            var gap = Float.greatestFiniteMagnitude
            for index in 0..<samples.count {
                let point = result[shot * samples.count + index]
                let floor = try XCTUnwrap(route.groundHeight(at: SIMD2(point.x, point.z)))
                gap = min(gap, point.y - floor)
            }
            XCTAssertEqual(gap, 0.002, accuracy: 0.0002, "calibrated \(calibrated), weight \(weights[shot / count]), phase \(shot % count)/\(count)")
        }
    }

    private func soles(in mesh: MeshData, bones: [CharacterRigAnimation.Bone]) throws -> [SIMD4<Float>] {
        let vertices = mesh.vertices.contents().bindMemory(to: CharacterVertex.self, capacity: mesh.vertexCount)
        let feet = bones.indices.filter { ["foot_L", "foot_R"].contains(bones[$0].name) }
        XCTAssertEqual(feet.count, 2)
        var result = [SIMD4<Float>]()
        for index in feet {
            let points = (0..<mesh.vertexCount).compactMap { id -> SIMD3<Float>? in
                let v = vertices[id]
                return v.boneIndices.x == index && v.boneWeights.x == 1 ? v.position : nil
            }
            let base = try XCTUnwrap(points.map(\.y).min())
            let sole = points.filter { $0.y < base + 0.0001 }
            XCTAssertGreaterThanOrEqual(sole.count, 48)
            result += sole.map { SIMD4($0, Float(index)) }
        }
        return result
    }

    private func probe(_ device: MTLDevice) throws -> MTLComputePipelineState {
        let folder = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering")
        let source = try MetalLibraryLoader.shaderSource([folder.appendingPathComponent("Shaders.metal")]) + """
        kernel void measureStreetContact(device const float4* points [[buffer(0)]], constant CharacterUniforms& u [[buffer(1)]],
                                         device const float4x4* bones [[buffer(2)]], device float4* out [[buffer(3)]],
                                         uint index [[thread_position_in_grid]]) {
            float4 point = points[index];
            float4 pose = bones[uint(point.w)] * float4(point.xyz, 1);
            float3 n = float3(0,-1,0), t = float3(1,0,0);
            out[index] = fitToStreet(pose, n, t, u);
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        return try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "measureStreetContact")))
    }
}
