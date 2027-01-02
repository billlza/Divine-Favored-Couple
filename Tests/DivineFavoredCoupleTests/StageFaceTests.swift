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
                                sha256: face.sha256, data: face.data, closure: face.closure)] + other, hash)
        }
        var corrupt = face.data
        corrupt[0] ^= 1
        try rejected([.init(id: face.id, firstVertex: face.firstVertex, vertexCount: face.vertexCount,
                            sha256: face.sha256, data: corrupt, closure: face.closure)] + other, hash)
        corrupt.withUnsafeMutableBytes { bytes in
            bytes.storeBytes(of: Int16.max, toByteOffset: 16, as: Int16.self)
        }
        try rejected([.init(id: face.id, firstVertex: face.firstVertex, vertexCount: face.vertexCount,
                            sha256: CharacterNativePackage.File.hash(corrupt), data: corrupt, closure: face.closure)] + other, hash)
    }

    func testLidFramesRejectMissingMisdirectedTruncatedAndInvalidRows() throws {
        let (model, _) = try packet()
        let record = try XCTUnwrap(model.stageFace)
        let skin = try XCTUnwrap(record.sections.first { $0.id == "Qingran complexion_0" })
        let teeth = try XCTUnwrap(record.sections.first { $0.id == "Teeth_0" })
        let frames = try XCTUnwrap(skin.closure)
        func withLids(_ section: StageFace.Section, _ lids: StageFace.LidFrames?) -> StageFace.Section {
            .init(id: section.id, firstVertex: section.firstVertex, vertexCount: section.vertexCount,
                  sha256: section.sha256, data: section.data, closure: lids)
        }
        XCTAssertNoThrow(try skin.validate())
        XCTAssertThrowsError(try withLids(skin, nil).validate())
        XCTAssertThrowsError(try withLids(teeth, frames).validate())
        func reject(_ data: Data, hash: String? = nil) {
            let sample = StageFace.LidFrames(sha256: hash ?? CharacterNativePackage.File.hash(data), data: data)
            XCTAssertThrowsError(try withLids(skin, sample).validate())
        }
        reject(frames.data, hash: String(repeating: "0", count: 64))
        reject(frames.data.dropLast())
        reject(Data(count: frames.data.count))
        for (offset, value) in [(0, Int16.max), (6, Int16.min), (14, 10_001)] {
            var data = frames.data
            data.withUnsafeMutableBytes {
                $0.storeBytes(of: value, toByteOffset: offset, as: Int16.self)
            }
            reject(data)
        }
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

    private func probe(_ model: CharacterNativePackage, _ indices: Data, _ record: StageFace.Record,
                       outputs: Int, vertices: Data? = nil, kernel: String) throws -> MTLBuffer {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let face = try StageFace(record, package: model, indices: indices, device: device)
        let vertexCount = record.sections.reduce(1) { $0 + $1.vertexCount }
        XCTAssertEqual(face.targets.length, vertexCount * StageFace.targetStride)
        let shader = try XCTUnwrap(AppResources.bundle.url(forResource: "Shaders", withExtension: "metal"))
        let source = try MetalLibraryLoader.shaderSource([shader]) + kernel
        let library = try device.makeLibrary(source: source, options: nil)
        let pipeline = try device.makeComputePipelineState(function: XCTUnwrap(library.makeFunction(name: "measureActing")))
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let command = try XCTUnwrap(queue.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
        let size = model.vertexCount * outputs * MemoryLayout<SIMD4<Float>>.stride
        let buffer = try XCTUnwrap(device.makeBuffer(length: size, options: .storageModeShared))
        encoder.setComputePipelineState(pipeline)
        encoder.setBuffer(face.slots, offset: 0, index: 0)
        encoder.setBuffer(face.targets, offset: 0, index: 1)
        encoder.setBuffer(buffer, offset: 0, index: 2)
        if let vertices {
            let points = try vertices.withUnsafeBytes { bytes in
                try XCTUnwrap(device.makeBuffer(bytes: XCTUnwrap(bytes.baseAddress), length: bytes.count,
                                                options: .storageModeShared))
            }
            encoder.setBuffer(points, offset: 0, index: 3)
        }
        encoder.dispatchThreads(MTLSize(width: model.vertexCount, height: 1, depth: 1),
                                threadsPerThreadgroup: MTLSize(width: pipeline.threadExecutionWidth, height: 1, depth: 1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed)
        return buffer
    }

    func testClosedLipPressMovesTheSkinButPreservesTheDentalArchAndEyeSockets() throws {
        let (model, indices) = try packet()
        XCTAssertEqual(model.vertexStride, 96)
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
        let raw = try model.vertices.read(in: url.deletingLastPathComponent())
        let record = try XCTUnwrap(model.stageFace)
        let buffer = try probe(model, indices, record, outputs: 2, vertices: raw, kernel: """
        kernel void measureActing(device const ushort *slots [[buffer(0)]],
                                  device const FaceKey *samples [[buffer(1)]],
                                  device float4 *out [[buffer(2)]],
                                  device const float4 *raw [[buffer(3)]], uint i [[thread_position_in_grid]]) {
            float3 p = raw[i*6].xyz, n = raw[i*6+1].xyz, t = raw[i*6+2].xyz;
            float3 delta = 0.;
            float error = 0.;
            if (slots[i]) {
                FaceKey key = samples[slots[i]];
                performFace(key, float3(.66,0.,1.), p, n, t);
                float3 a = p, b = p, m = n, u = t;
                purseLips(key, 0., a, m, u);
                error = length(a-p)+length(m-n)+length(u-t);
                purseLips(key, 1., b, n, t);
                delta = b-p;
                if (length(delta) > 0.) {
                    error += abs(length(n)-1.)+abs(length(t)-1.)+abs(dot(n,t));
                }
            }
            out[i*2] = float4(p, 1.);
            out[i*2+1] = float4(delta, error);
        }
        """)
        let samples = buffer.contents().assumingMemoryBound(to: SIMD4<Float>.self)
        var middle = 0, left = 0, right = 0, active = 0
        for section in record.sections {
            for i in section.firstVertex..<(section.firstVertex + section.vertexCount) {
                let p = samples[i*2], d = samples[i*2+1]
                XCTAssertLessThan(d.w, 0.0001)
                if d.x == 0 && d.y == 0 && d.z == 0 { continue }
                XCTAssertTrue(section.id.hasPrefix("Qingran complexion_"))
                XCTAssertLessThan(abs(p.x), 0.036)
                XCTAssertLessThan(abs(p.y - 1.494), 0.021)
                XCTAssertLessThan(p.z, -0.089)
                XCTAssertLessThanOrEqual(d.x*p.x, 0)
                XCTAssertLessThanOrEqual(d.z, 0)
                if abs(p.x) < 0.004 && d.z < -0.002 { middle += 1 }
                if d.y < -0.0025 {
                    if p.x < 0 { left += 1 } else { right += 1 }
                }
                active += 1
            }
        }
        XCTAssertGreaterThan(middle, 20)
        XCTAssertGreaterThan(min(left, right), 30)
        XCTAssertGreaterThan(active, 2_000)
    }

    func testMetalMovesTheActualMouthAndBothBrowsWithTheirTangentFrames() throws {
        let (model, indices) = try packet()
        let record = try XCTUnwrap(model.stageFace)
        let buffer = try probe(model, indices, record, outputs: 1, kernel: """
        kernel void measureActing(device const ushort *slots [[buffer(0)]],
                                  device const FaceKey *samples [[buffer(1)]],
                                  device float4 *out [[buffer(2)]], uint i [[thread_position_in_grid]]) {
            float3 p = 0., n = float3(0,0,-1), t = float3(1,0,0);
            float3 base = n;
            if (slots[i]) performFace(samples[slots[i]], float3(.807,.611,1.), p, n, t);
            out[i] = float4(length(p), length(n-base), abs(dot(n,t)), abs(length(n)-1.)+abs(length(t)-1.));
        }
        """)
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

    func testMetalTurnsBothLidFramesAndPreservesContactShadeBetweenKeys() throws {
        let (model, indices) = try packet()
        let record = try XCTUnwrap(model.stageFace)
        let buffer = try probe(model, indices, record, outputs: 10, kernel: """
        kernel void measureActing(device const ushort *slots [[buffer(0)]],
                                  device const FaceKey *samples [[buffer(1)]],
                                  device float4 *out [[buffer(2)]], uint i [[thread_position_in_grid]]) {
            for (uint j = 0; j <= 4; ++j) {
                float3 n = float3(0,0,-1), t = float3(1,0,0);
                float occlusion = .43;
                if (slots[i]) followLid(samples[slots[i]], .25 * j, n, t, occlusion);
                out[10*i + 2*j] = float4(n, occlusion);
                out[10*i + 2*j + 1] = float4(t, dot(n,t));
            }
        }
        """)
        let value = buffer.contents().assumingMemoryBound(to: SIMD4<Float>.self)
        for section in record.sections {
            var deviation: Float = 0
            let data = section.closure?.data ?? Data()
            data.withUnsafeBytes { rows in
                for i in 0..<section.vertexCount {
                    func frame(_ j: Int) -> SIMD4<Float> {
                        guard !rows.isEmpty else { return .zero }
                        let key = rows.loadUnaligned(fromByteOffset: i * 16 + j * 8, as: SIMD4<Int16>.self)
                        return SIMD4<Float>(key) * 1e-4
                    }
                    let mid = frame(0), end = frame(1)
                    let poses: [SIMD4<Float>] = [.zero, mid * 0.5, mid, (mid + end) * 0.5, end]
                    for (j, pose) in poses.enumerated() {
                        let swing = SIMD3<Float>(pose.x, pose.y, pose.z)
                        let angle = simd_length(swing)
                        let rotation = simd_quatf(angle: angle, axis: angle > 0 ? swing / angle : SIMD3(1, 0, 0))
                        let n = rotation.act(SIMD3<Float>(0, 0, -1))
                        let t = rotation.act(SIMD3<Float>(1, 0, 0))
                        let shade = min(1, max(0, 0.43 + pose.w))
                        let index = 10 * (section.firstVertex + i) + 2 * j
                        let ne = simd_length(value[index] - SIMD4(n, shade))
                        let te = simd_length(value[index + 1] - SIMD4(t, 0))
                        deviation = max(deviation, ne, te)
                    }
                }
            }
            XCTAssertLessThan(deviation, 0.00001, section.id)
        }
    }
}
