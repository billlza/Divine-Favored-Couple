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
