import Foundation
import Metal
import XCTest
import simd
@testable import DivineFavoredCoupleApp

final class StageFaceTests: XCTestCase {
    private func packet() throws -> (CharacterNativePackage, Data) {
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
        let model = try JSONDecoder().decode(CharacterNativePackage.self, from: Data(contentsOf: url))
        return (model, try model.indices.read(in: url.deletingLastPathComponent()))
    }

    func testIncompleteOrMisplacedFacesFailBeforeUpload() throws {
        let (model, indices) = try packet()
        let record = try XCTUnwrap(model.stageFace)
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        func rejected(_ sections: [StageFace.Section], _ hash: String) throws {
            XCTAssertThrowsError(try StageFace(.init(vertexSHA256: hash, sections: sections),
                                               package: model, indices: indices, device: device))
        }
        let face = try XCTUnwrap(record.sections.first)
        let hash = model.vertices.sha256
        let other = Array(record.sections.dropFirst())
        try rejected(other, hash)
        try rejected(record.sections + [face], hash)
        try rejected(record.sections, String(repeating: "0", count: 64))
        for start in [-1, 1, Int.max] {
            try rejected([.init(id: face.id, firstVertex: start, vertexCount: face.vertexCount,
                                sha256: face.sha256, data: face.data)] + other, hash)
        }
        var corrupt = face.data
        corrupt[0] ^= 1
        try rejected([.init(id: face.id, firstVertex: face.firstVertex, vertexCount: face.vertexCount,
                            sha256: face.sha256, data: corrupt)] + other, hash)
        corrupt.withUnsafeMutableBytes { bytes in
            bytes.storeBytes(of: Int16.max, toByteOffset: 16, as: Int16.self)
        }
        try rejected([.init(id: face.id, firstVertex: face.firstVertex, vertexCount: face.vertexCount,
                            sha256: CharacterNativePackage.File.hash(corrupt), data: corrupt)] + other, hash)
    }

    func testWarningCanBeScrubbedWithoutSpeakingThroughThePause() {
        let spoken = WarningExpression(at: 4.13)
        XCTAssertGreaterThan(spoken.weights.x, 0.79)
        XCTAssertEqual(spoken.weights.y, 0.611, accuracy: 0.0001)
        XCTAssertGreaterThan(WarningExpression(at: 1.93).lids, 0.99)
        XCTAssertEqual(spoken.weights.z, 1)
        XCTAssertEqual(WarningExpression(at: 7.25).weights.z, 1)
        XCTAssertEqual(WarningExpression(at: 13.75).weights.z, 1)
        XCTAssertEqual(WarningExpression(at: 7.25).weights.y, 0)
        XCTAssertGreaterThan(WarningExpression(at: 9.33).weights.y, 0.59)
        XCTAssertEqual(WarningExpression(at: 13.75).weights.y, 0)
        XCTAssertEqual(WarningExpression(at: 20).weights, .zero)
        XCTAssertEqual(WarningExpression(at: 4.13).weights, spoken.weights)
        XCTAssertEqual(WarningExpression(at: 0).weights, .zero)
    }

    func testMetalMovesTheActualMouthAndBothBrowsWithTheirTangentFrames() throws {
        let (model, indices) = try packet()
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let record = try XCTUnwrap(model.stageFace)
        let face = try StageFace(record, package: model, indices: indices, device: device)
        let shader = try XCTUnwrap(AppResources.bundle.url(forResource: "Shaders", withExtension: "metal"))
        let source = try MetalLibraryLoader.shaderSource([shader]) + """
        kernel void measureActing(device const ushort *slots [[buffer(0)]],
                                  device const FaceKey *samples [[buffer(1)]],
                                  device float4 *out [[buffer(2)]], uint i [[thread_position_in_grid]]) {
            float3 p = 0., n = float3(0,0,-1), t = float3(1,0,0);
            float3 base = n;
            if (slots[i]) performFace(samples[slots[i]], float3(.807,.611,1.), p, n, t);
            out[i] = float4(length(p), length(n-base), abs(dot(n,t)), abs(length(n)-1.)+abs(length(t)-1.));
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let pipeline = try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "measureActing")))
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let size = model.vertexCount * MemoryLayout<SIMD4<Float>>.stride
        let buffer = try XCTUnwrap(device.makeBuffer(length: size, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBuffer(face.slots, offset: 0, index: 0)
        encoder.setBuffer(face.targets, offset: 0, index: 1)
        encoder.setBuffer(buffer, offset: 0, index: 2)
        encoder.dispatchThreads(MTLSize(width: model.vertexCount, height: 1, depth: 1),
                                threadsPerThreadgroup: MTLSize(width: pipeline.threadExecutionWidth, height: 1, depth: 1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed)
        let p = buffer.contents().assumingMemoryBound(to: SIMD4<Float>.self)
        var seen = Set<Int>()
        for part in record.sections {
            var maximum = SIMD4<Float>.zero
            var error: Float = 0
            part.data.withUnsafeBytes { bytes in
                for j in 0..<part.vertexCount {
                    let i = part.firstVertex + j
                    seen.insert(i)
                    let offset = j * StageFace.stride
                    let brow = bytes.loadUnaligned(fromByteOffset: offset, as: SIMD4<Int16>.self)
                    let jaw = bytes.loadUnaligned(fromByteOffset: offset + 16, as: SIMD4<Int16>.self)
                    let composed = bytes.loadUnaligned(fromByteOffset: offset + 32, as: SIMD4<Int16>.self)
                    let opening = 0.807 * SIMD4<Float>(brow) + 0.611 * SIMD4<Float>(jaw)
                    let expected = simd_length(opening + SIMD4<Float>(composed)) * 1e-6
                    error = max(error, abs(p[i].x - expected))
                    maximum = simd_max(maximum, p[i])
                }
            }
            XCTAssertLessThan(error, 0.000001, part.id)
            XCTAssertGreaterThan(maximum.x, 0.001, part.id)
            XCTAssertGreaterThan(maximum.y, 0.0001, part.id)
            XCTAssertLessThan(max(maximum.z, maximum.w), 0.00001, part.id)
        }
        let unrelated = (0..<model.vertexCount).first { !seen.contains($0) && p[$0] != .zero }
        XCTAssertNil(unrelated)
    }
}
