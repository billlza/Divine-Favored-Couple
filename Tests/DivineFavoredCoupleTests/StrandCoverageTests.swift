import Foundation
import Metal
import XCTest
@testable import DivineFavoredCoupleApp

final class StrandCoverageTests: XCTestCase {
    private var app: URL {
        URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp")
    }

    func testTasselProfilesBelongToJewelleryAndNeverTakeTheTravelDye() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let asset = try CharacterNativePackage.loadBundled(device: device)
        let url = try XCTUnwrap(AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json"))
        let data = try Data(contentsOf: url)
        let package = try JSONDecoder().decode(CharacterNativePackage.self, from: data)
        let tassels = package.materials.filter { $0.coverage == .tassel }
        XCTAssertEqual(tassels.compactMap(\.albedo).sorted(), ["AshThread.png", "TealThread.png"])
        let owners = Set(tassels.map(\.id))
        let drops = package.parts.filter { owners.contains($0.material) }
        XCTAssertEqual(Set(drops.map(\.id)), ["Pendant_Tassel silk_0", "Hairpin_Tassel silk_0",
                                             "Earring_L_Tassel silk_0", "Earring_R_Tassel silk_0"])
        XCTAssertTrue(drops.allSatisfy { $0.group == .ornaments })
        for material in tassels {
            let surface = try XCTUnwrap(asset.authoredMaterials[material.id])
            let profile = try XCTUnwrap(surface.albedo)
            XCTAssertEqual(surface.surface, .cloth)
            XCTAssertNil(surface.detail)
            XCTAssertNil(surface.travel)
            XCTAssertEqual(profile.width, 64)
            XCTAssertEqual(profile.height, 64)
            XCTAssertTrue(surface.dressedForTravel().albedo === profile)
            XCTAssertEqual(CharacterSurfaceUniforms(surface).hasStrandCoverage, 1)
        }
        var record = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let materials = try XCTUnwrap(record["materials"] as? [[String: Any]])
        let first = try XCTUnwrap(materials.firstIndex { $0["coverage"] as? String == "tassel" })
        for field in ["albedo", "coverage", "surface"] {
            var invalid = materials
            invalid[first][field] = field == "surface" ? "hair" : nil
            record["materials"] = invalid
            let bad = try JSONDecoder().decode(CharacterNativePackage.self, from: JSONSerialization.data(withJSONObject: record))
            XCTAssertThrowsError(try bad.dataTextureNames())
        }
    }

    func testOnlyTaggedHairUsesSignedTransverseOffsets() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let directory = app.appendingPathComponent("Resources/LiQingran3D")
        let filename = "liqingran.native.json"
        let data = try Data(contentsOf: directory.appendingPathComponent(filename))
        let package = try JSONDecoder().decode(CharacterNativePackage.self, from: data)
        let tagged = package.materials.filter { $0.coverage == .strand }
        XCTAssertEqual(tagged.compactMap(\.albedo).sorted(), ["Guard.png", "Lash.png"])
        let strands = Set(tagged.map(\.id))
        let strips = package.parts.filter { strands.contains($0.material) }
        let expected = [
            "Live lashes upper_0", "Live lashes lower_0", "Temple wisps_0", "Loose bangs_0",
            "Temple falls_0", "Silhouette Locks_0", "Silhouette Crown_0", "Silhouette Knot_0", "Silhouette Tail_0"
        ]
        XCTAssertEqual(strips.map(\.id).sorted(), expected.sorted())
        // The locks crossing the collar take their triangles from the short crown fibres.
        let falls = try XCTUnwrap(strips.first { $0.id == "Temple falls_0" })
        let crown = try XCTUnwrap(strips.first { $0.id == "Silhouette Crown_0" })
        XCTAssertEqual(falls.indexCount, 13 * 24 * 6)
        XCTAssertEqual(falls.indexCount + crown.indexCount, 12_090)
        XCTAssertTrue(strips.allSatisfy { $0.group == .hair })
        XCTAssertEqual(CharacterVertex.vertexDescriptor.attributes[8].offset, 28)
        XCTAssertEqual(CharacterVertex.stride, 96)

        let temp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: temp, withIntermediateDirectories: false)
        addTeardownBlock { try FileManager.default.removeItem(at: temp) }
        for file in [package.indices, package.rig, try XCTUnwrap(package.swordplay)] {
            try FileManager.default.copyItem(at: directory.appendingPathComponent(file.path), to: temp.appendingPathComponent(file.path))
        }
        let indices = try package.indices.read(in: directory)
        let first = try XCTUnwrap(strips.first)
        func vertex(at start: Int) -> Int {
            indices.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset: start * 4, as: UInt32.self)) }
        }
        let strand = vertex(at: first.indexStart)
        let temple = vertex(at: falls.indexStart)
        let threads = Set(package.materials.filter { $0.coverage == .tassel }.map(\.id))
        let drop = try XCTUnwrap(package.parts.first { threads.contains($0.material) })
        let tassel = vertex(at: drop.indexStart)
        let original = try package.vertices.read(in: directory)
        let url = temp.appendingPathComponent(filename)
        var manifest = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        var record = try XCTUnwrap(manifest["vertices"] as? [String: Any])
        let badOffsets: [(Int, Float)] = [
            (0, 0.0005), (strand, 0), (strand, 1e-9), (strand, 0.003), (strand, .nan), (tassel, 0), (temple, 0)
        ]
        let invalid = badOffsets.map { ($0.0, 28, $0.1, "offset") } + [
            (strand, 48, 0.5, "coordinates"), (strand, 52, 1, "coordinates"), (tassel, 48, 0.5, "coordinates")
        ]
        for (corner, field, value, reason) in invalid {
            var vertices = original
            vertices.withUnsafeMutableBytes {
                $0.storeBytes(of: value, toByteOffset: corner * 96 + field, as: Float.self)
            }
            record["sha256"] = CharacterNativePackage.File.hash(vertices)
            manifest["vertices"] = record
            try vertices.write(to: temp.appendingPathComponent(package.vertices.path))
            try JSONSerialization.data(withJSONObject: manifest).write(to: url)
            XCTAssertThrowsError(try CharacterNativePackage.load(manifestURL: url, device: device)) { error in
                XCTAssertTrue(error.localizedDescription.contains("strand \(reason) at vertex \(corner)"), "\(error)")
            }
        }
    }

    /// Use the shader's perspective divide and Swift's actual uniform layout. The
    /// projections include a foreshortened transverse axis and an oblique tangent.
    func testStrandWidthAndOpacityConserveProjectedAreaInBothDirections() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let source = try MetalLibraryLoader.shaderSource([app.appendingPathComponent("Rendering/Shaders.metal")]) + """
        kernel void measureStrand(constant CharacterUniforms& u [[buffer(0)]],
                                 device const float4* frames [[buffer(1)]],
                                 device float4* output [[buffer(2)]], uint i [[thread_position_in_grid]]) {
            float4 clip = frames[3*i];
            float scale = strandFootprint(clip, frames[3*i+1], frames[3*i+2], u.viewportSize);
            output[i] = float4(clip.xyz, scale);
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let kernel = try XCTUnwrap(library.makeFunction(name: "measureStrand"))
        let pipeline = try device.makeComputePipelineState(function: kernel)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let widths: [Float] = [-3, -0.875, -0.35, -0.05, 0.05, 0.35, 0.875, 3]
        let clip = SIMD4<Float>(0.5, -1, 0.6, 2)
        let ndc = SIMD2(clip.x, clip.y) / clip.w
        let tangent = SIMD2<Float>(0.6, 0.8)
        let normal = SIMD2(-tangent.y, tangent.x)
        for size: SIMD2<Float> in [SIMD2(960, 576), SIMD2(1280, 2160), .zero] {
            let shadow = size == .zero
            let pixels = (shadow ? SIMD2(960, 576) : size) / (2 * clip.w)
            var uniforms = CharacterUniforms()
            uniforms.viewportSize = size
            func derivative(_ vector: SIMD2<Float>, _ dw: Float) -> SIMD4<Float> {
                let xy = vector / pixels + dw * ndc
                return SIMD4(xy.x, xy.y, 0, dw)
            }
            var frames = [SIMD4<Float>]()
            for width in widths {
                frames.append(clip)
                frames.append(derivative(tangent * 12, -0.3))
                frames.append(derivative(normal * width + tangent * 0.5, 0.01))
            }
            let output = try XCTUnwrap(device.makeBuffer(length: widths.count * MemoryLayout<SIMD4<Float>>.stride,
                                                         options: .storageModeShared))
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(command.makeComputeCommandEncoder())
            encoder.setComputePipelineState(pipeline)
            encoder.setBytes(&uniforms, length: MemoryLayout<CharacterUniforms>.stride, index: 0)
            try frames.withUnsafeBytes {
                encoder.setBytes(try XCTUnwrap($0.baseAddress), length: $0.count, index: 1)
            }
            encoder.setBuffer(output, offset: 0, index: 2)
            encoder.dispatchThreads(MTLSize(width: widths.count, height: 1, depth: 1),
                                    threadsPerThreadgroup: MTLSize(width: widths.count, height: 1, depth: 1))
            encoder.endEncoding()
            command.commit()
            command.waitUntilCompleted()
            if let error = command.error { throw error }
            XCTAssertEqual(command.status, .completed)
            let values = output.contents().bindMemory(to: SIMD4<Float>.self, capacity: widths.count)
            for (index, width) in widths.enumerated() {
                let sample = values[index]
                let motion = (SIMD2(sample.x, sample.y) - SIMD2(clip.x, clip.y)) * pixels
                let radius = width + motion.x * normal.x + motion.y * normal.y
                let expected = shadow ? abs(width) : max(0.875, abs(width))
                XCTAssertEqual(abs(radius), expected, accuracy: 0.0001)
                XCTAssertEqual(radius * sample.w, width, accuracy: 0.0001)
                XCTAssertEqual(motion.x * tangent.x + motion.y * tangent.y, 0, accuracy: 0.0001)
                XCTAssertEqual(sample.z, clip.z)
                XCTAssertTrue((0...1).contains(sample.w))
            }
        }
    }
}
