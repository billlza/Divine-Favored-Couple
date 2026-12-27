import Foundation
import GameKernel
import Metal
import XCTest
import simd
@testable import DivineFavoredCoupleApp

final class ForelockWindTests: XCTestCase {
    func testWindRespectsTheAuthoredLocksAndSettlesAfterAReversal() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let hair = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.hair))
        let renderer = try Character3DRenderer(device: device, asset: asset)
        let wind = try XCTUnwrap(renderer.forelockWind)
        let indices = hair.indices.contents()
        var active = [String: Set<UInt8>]()
        var pinned = Set<String>()
        for part in hair.submeshes {
            for i in part.indexStart..<(part.indexStart + part.indexCount) {
                let index = indices.load(fromByteOffset: i * MemoryLayout<UInt32>.stride, as: UInt32.self)
                guard (wind.range.x..<wind.range.y).contains(index) else { continue }
                let slot = wind.slots.contents().load(fromByteOffset: Int(index - wind.range.x), as: UInt8.self)
                if slot == 0 {
                    pinned.insert(part.id)
                } else {
                    active[part.id, default: []].insert(slot)
                }
            }
        }
        // The lining/temple arches share a draw call with 28 mobile locks.
        XCTAssertTrue(pinned.contains(HairLayers.forelocks))
        XCTAssertEqual(active.keys.sorted(), ["Loose bangs_0", HairLayers.forelocks])
        XCTAssertEqual(active[HairLayers.forelocks]?.count, 28)
        XCTAssertEqual(active["Loose bangs_0"]?.count, 164)
        XCTAssertEqual(wind.tips.count, 1 + 28 + 164)
        XCTAssertLessThanOrEqual(wind.tips.count * MemoryLayout<SIMD4<Float>>.stride, 4096)
        let stage = try WorldStage(route: CangyunWalkRoute.load(.pingxi), checkpoint: nil,
                                   clips: LegacyLocomotion.walkOnly(), settings: PlaySettings())
        func step(_ dt: Float) {
            renderer.update(time: 0, seconds: dt, traveller: stage.shown.traveller, gaze: .ahead)
        }
        renderer.setWind(direction: [1, 0, 0], strength: 1)
        renderer.setWindTurbulence(0.3)
        for _ in 0..<60 { step(1 / 60) }
        let steady = wind.tips
        XCTAssertTrue(steady.dropFirst().allSatisfy { $0.x > 0 && $0.x <= 0.00801 && $0.y == 0 && $0.z == 0 })
        XCTAssertGreaterThan(Set(steady.dropFirst().map { Int($0.x * 1_000_000) }).count, 60)
        renderer.setWind(direction: [-1, 0, 0], strength: 1)
        step(0)
        XCTAssertEqual(wind.tips, steady)
        step(1 / 120)
        XCTAssertTrue(wind.tips.dropFirst().allSatisfy { $0.x > 0 })
        for _ in 0..<60 { step(1 / 60) }
        XCTAssertTrue(wind.tips.dropFirst().allSatisfy { $0.x < 0 })
        renderer.setWind(direction: .zero, strength: 0)
        for _ in 0..<120 { step(1 / 60) }
        XCTAssertTrue(wind.tips.allSatisfy { abs($0.x) < 0.000001 })
    }

    func testGustAndStepResponseAreIndependentOfFrameSubdivision() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let hair = try XCTUnwrap(asset.mesh(forLOD: 0)?.getMesh(.hair))
        func sample(_ fps: Int) throws -> [SIMD4<Float>] {
            let wind = try XCTUnwrap(ForelockWind(hair: hair, device: device))
            var result = [SIMD4<Float>]()
            for pressure: SIMD3<Float> in [[0.8, 0, -0.6], [-0.7, 0, 0.1], .zero] {
                for _ in 0..<(fps / 6) {
                    wind.advance(force: pressure, turbulence: 0.6, seconds: 1 / Float(fps))
                }
                result += wind.tips
            }
            return result
        }
        let baseline = try sample(120)
        for fps in [30, 60] {
            let shots = try sample(fps)
            XCTAssertEqual(shots.count, baseline.count)
            XCTAssertLessThan(try XCTUnwrap(zip(baseline, shots).map { simd_distance($0, $1) }.max()), 0.000001)
        }
    }

    func testMetalBendPinsTheRootAndTurnsWithTheHead() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + """
        kernel void testBrowResponse(constant CharacterUniforms& u [[buffer(0)]],
                                     device float4 *output [[buffer(1)]], uint id [[thread_position_in_grid]]) {
            float3 slope = 0.;
            if (id >= 9) {
                float h = id == 9 ? 1.461 : id == 10 ? 1.558 :
                          id == 11 ? 1.622 : id == 12 ? 1.495 : 1.6035;
                float3 bend = float3(.008, 0., -.013);
                slope = float3(.114, 0., -.172);
                float3 fitted = u.wearingFaceGuard == 0 ? bend : fitUnderSilver(h, bend, slope);
                output[id] = float4(fitted.xz, slope.xz);
                return;
            }
            if (id >= 4) {
                float y = id == 4 ? 1.622 : id == 5 ? 1.50 : 1.558;
                float3 p = float3(id == 7 ? -.063 : .063, y, -.086);
                float3 offset = cheekCurl(p, id == 8 ? 1.55 : 1.50, slope);
                output[id] = float4(offset, length(slope));
                return;
            }
            float4x4 skin = float4x4(1.);
            if (id == 3) { skin[0].x = -1.; skin[2].z = -1.; }
            float3 rest = float3(0., 1.56 + (id == 0 ? .09 : id == 1 ? .03 : 0.), -.107);
            float3 shift = forelockBend(rest, float4(.005, 0., 0., 1.56), skin, u, slope);
            output[id] = float4(shift, length(slope));
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let function = try XCTUnwrap(library.makeFunction(name: "testBrowResponse"))
        let pipeline = try device.makeComputePipelineState(function: function)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let samples = 14
        let output = try XCTUnwrap(device.makeBuffer(length: samples * MemoryLayout<SIMD4<Float>>.stride, options: .storageModeShared))
        var uniforms = CharacterUniforms()
        uniforms.wearingFaceGuard = 1
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&uniforms, length: MemoryLayout<CharacterUniforms>.stride, index: 0)
        encoder.setBuffer(output, offset: 0, index: 1)
        let grid = MTLSize(width: samples, height: 1, depth: 1)
        encoder.dispatchThreads(grid, threadsPerThreadgroup: grid)
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed)
        let vectors = output.contents().bindMemory(to: SIMD4<Float>.self, capacity: samples)
        XCTAssertEqual(vectors[0], .zero)
        XCTAssertGreaterThan(vectors[1].x, 0)
        XCTAssertLessThan(vectors[1].x, vectors[2].x)
        XCTAssertLessThan(vectors[1].w, vectors[2].w)
        XCTAssertEqual(vectors[2].x, 0.005, accuracy: 0.000001)
        XCTAssertEqual(vectors[2].x, -vectors[3].x, accuracy: 0.000001)
        XCTAssertLessThan(vectors[2].z, 0)
        // The rest bow leaves both endpoints and the shorter fringe alone.
        XCTAssertEqual(vectors[4], .zero)
        XCTAssertEqual(vectors[5], .zero)
        XCTAssertGreaterThan(vectors[6].x, 0)
        // Only the inward-curving side has to clear the longer return.
        XCTAssertLessThan(vectors[7].x, 0)
        XCTAssertGreaterThan(-vectors[7].x, vectors[6].x)
        XCTAssertLessThan(vectors[6].z, 0)
        XCTAssertLessThan(vectors[7].z, vectors[6].z)
        XCTAssertEqual(vectors[7].y, 0)
        XCTAssertEqual(vectors[8], .zero)
        // Verify the ABI, full gust outside the mask, pressure on the lining,
        // and opposite signs of the gradient at the cheek and brow.
        let bend = SIMD2<Float>(0.008, -0.013)
        let slope = SIMD2<Float>(0.114, -0.172)
        for (i, scale, rate) in [(9, 1, 0), (10, 0.1, 0), (11, 1, 0),
                                 (12, 0.55, -1.35 / 0.042), (13, 0.55, 1.35 / 0.027)] {
            let offset = Float(scale) * bend
            let derivative = Float(scale) * slope + Float(rate) * bend
            XCTAssertEqual(vectors[i].x, offset.x, accuracy: 0.000001)
            XCTAssertEqual(vectors[i].y, offset.y, accuracy: 0.000001)
            XCTAssertEqual(vectors[i].z, derivative.x, accuracy: 0.00001)
            XCTAssertEqual(vectors[i].w, derivative.y, accuracy: 0.00001)
        }
    }
}
