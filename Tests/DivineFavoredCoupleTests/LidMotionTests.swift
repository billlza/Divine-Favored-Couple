import Foundation
import Metal
import XCTest
@testable import DivineFavoredCoupleApp

final class LidMotionTests: XCTestCase {
    func testLegacyVerticesPreserveAuthoredMotionAndIgnoreUnassignedPadding() throws {
        XCTAssertEqual(CharacterVertex.stride, 96)
        XCTAssertEqual(CharacterVertex.lidOffset, 56)
        let lid = try XCTUnwrap(CharacterVertex.vertexDescriptor.attributes[6])
        XCTAssertEqual(lid.offset, 56)
        XCTAssertEqual(lid.format, .short4)
        for version in 1...3 {
            var data = Data(repeating: 0xff, count: CharacterVertex.stride * 2)
            data.withUnsafeMutableBytes { buffer in
                for i in [0, 96] {
                    buffer.storeBytes(of: Float(0.7), toByteOffset: i + 12, as: Float.self)
                    if version > 1 {
                        let pair = SIMD2<Float>(-0.01243, 0.002315)
                        buffer.storeBytes(of: pair, toByteOffset: i + 56, as: SIMD2<Float>.self)
                    }
                }
            }
            try CharacterNativePackage.upgradeVertices(&data, from: version)
            data.withUnsafeBytes { buffer in
                for i in [0, 96] {
                    let encoded = buffer.loadUnaligned(fromByteOffset: i + 56, as: SIMD4<Int16>.self)
                    XCTAssertEqual(encoded, version == 1 ? .zero : [0, -12430, 2315, 0])
                    XCTAssertEqual(buffer.loadUnaligned(fromByteOffset: i + 12, as: Float.self), version == 3 ? 0.7 : 0)
                    XCTAssertEqual(buffer.loadUnaligned(fromByteOffset: i + 28, as: Float.self), 0)
                    XCTAssertEqual(buffer.loadUnaligned(fromByteOffset: i + 64, as: UInt32.self), .max)
                }
            }
        }
    }

    func testMalformedLegacyLidsNeverReachIntegerConversion() {
        var short = Data(repeating: 0, count: 95)
        XCTAssertThrowsError(try CharacterNativePackage.upgradeVertices(&short, from: 2))
        for value: Float in [.nan, -.infinity, 0.031, -0.055] {
            var data = Data(repeating: 0, count: 96)
            data.withUnsafeMutableBytes {
                $0.storeBytes(of: value, toByteOffset: 56, as: Float.self)
            }
            for version in [2, 3, 4] {
                XCTAssertThrowsError(try CharacterNativePackage.upgradeVertices(&data, from: version))
            }
        }
    }

    /// A renderer can use the correct buffer offsets but still apply a linear interpolation.
    /// Evaluate the production displacement on a full sweep, including both endpoints.
    func testMetalFollowsTheClosedShapeAndItsMidpointCorrection() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let shader = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/Shaders.metal")
        let source = try MetalLibraryLoader.shaderSource([shader]) + """

        kernel void sweepLid(constant short4& motion [[buffer(0)]], device float4* result [[buffer(1)]],
                             uint index [[thread_position_in_grid]]) {
            result[index] = float4(lidDisplacement(motion, float(index) / 40.), 1.);
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let function = try XCTUnwrap(library.makeFunction(name: "sweepLid"))
        let pipeline = try device.makeComputePipelineState(function: function)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let result = try XCTUnwrap(device.makeBuffer(length: MemoryLayout<SIMD4<Float>>.stride * 41, options: .storageModeShared))
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        var motion = SIMD4<Int16>(-1_531, -12_480, 1_723, -2_496)
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&motion, length: MemoryLayout<SIMD4<Int16>>.stride, index: 0)
        encoder.setBuffer(result, offset: 0, index: 1)
        encoder.dispatchThreads(MTLSize(width: 41, height: 1, depth: 1),
                                threadsPerThreadgroup: MTLSize(width: 32, height: 1, depth: 1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        XCTAssertEqual(command.status, .completed, String(describing: command.error))
        let output = result.contents().bindMemory(to: SIMD4<Float>.self, capacity: 41)
        for i in 0...40 {
            let t = Float(i) / 40
            let arc = 1 - (2 * t - 1) * (2 * t - 1)
            XCTAssertEqual(output[i].x, -0.001531 * t, accuracy: 1e-8)
            XCTAssertEqual(output[i].y, -0.012480 * t, accuracy: 1e-8)
            XCTAssertEqual(output[i].z, 0.001723 * t - 0.002496 * arc, accuracy: 1e-8)
        }
    }
}
