import Foundation
import Metal
import simd

/// Local bind-space corrections for one pose on the bundled armature.
/// A record is a little-endian vertex index and three packed float3 vectors.
/// Only positions, normals and tangent directions on the named panels change.
/// In particular the extra word in each SIMD3 slot belongs to the source.
struct SeatedCostume: Decodable, Sendable {
    let vertexSHA256: String
    let indexSHA256: String
    let sha256: String
    let correctives: Data

    private typealias Failure = CangyunRuntimeScene.LoadError
    private static let stride = 40
    private static let panels: Set<String> = [
        "Tailored skirt_0", "Tailored sheer_0", "Rolled edge sheer_0", "Tailored tails_0",
        "Pendant_0", "Pendant_1", "Pendant_Tassel silk_0",
        "Turned seam sleeve_L_0", "Tailored sleeve_L_0", "Tailored sleeve_L_1", "Rolled edge sleeve_L_0",
        "Turned seam sleeve_R_0", "Tailored sleeve_R_0", "Tailored sleeve_R_1", "Rolled edge sleeve_R_0"
    ]

    /// Check membership in both directions. A correction may neither reach
    /// a face vertex through a shared corner nor leave a cuff behind.
    private func checkIndices(package: CharacterNativePackage, indices: Data) throws {
        let count = package.vertexCount
        var adjusted = [Bool](repeating: false, count: count)
        try correctives.withUnsafeBytes { bytes in
            var previous = -1
            for i in Swift.stride(from: 0, to: bytes.count, by: Self.stride) {
                let index = Int(bytes.loadUnaligned(fromByteOffset: i, as: UInt32.self))
                guard index > previous, index < count else { throw Failure.invalidAsset }
                adjusted[index] = true
                previous = index
            }
        }
        var found = [Bool](repeating: false, count: count)
        var required = Self.panels
        var cursor = 0
        try indices.withUnsafeBytes { raw in
            for part in package.parts {
                try Task.checkCancellation()
                guard part.indexStart == cursor, part.indexCount > 0, part.indexCount.isMultiple(of: 3),
                      part.indexCount <= package.indexCount - cursor else { throw Failure.invalidAsset }
                let applies = Self.panels.contains(part.id)
                if applies, required.remove(part.id) == nil { throw Failure.invalidAsset }
                for k in cursor..<(cursor + part.indexCount) {
                    let index = Int(raw.loadUnaligned(fromByteOffset: k * 4, as: UInt32.self))
                    guard index < count, adjusted[index] == applies else { throw Failure.invalidAsset }
                    if applies { found[index] = true }
                }
                cursor += part.indexCount
            }
        }
        guard cursor == package.indexCount, required.isEmpty, adjusted == found else { throw Failure.invalidAsset }
    }

    func fittedVertices(manifestURL: URL) throws -> Data {
        let package = try JSONDecoder().decode(CharacterNativePackage.self, from: Data(contentsOf: manifestURL))
        _ = try package.validatedFiles()
        guard package.schemaVersion == 4, vertexSHA256 == package.vertices.sha256,
              indexSHA256 == package.indices.sha256, !correctives.isEmpty,
              correctives.count <= package.vertexCount * Self.stride,
              correctives.count.isMultiple(of: Self.stride),
              CharacterNativePackage.File.hash(correctives) == sha256 else { throw Failure.invalidAsset }
        let root = manifestURL.deletingLastPathComponent()
        try checkIndices(package: package, indices: package.indices.read(in: root))
        var vertices = try package.vertices.read(in: root)
        try vertices.withUnsafeMutableBytes { target in
            try correctives.withUnsafeBytes { edits in
                for base in Swift.stride(from: 0, to: edits.count, by: Self.stride) {
                    let index = Int(edits.loadUnaligned(fromByteOffset: base, as: UInt32.self))
                    let out = index * package.vertexStride
                    func vector(_ offset: Int) -> SIMD3<Float> {
                        let i = base + offset
                        return SIMD3(edits.loadUnaligned(fromByteOffset: i, as: Float.self),
                                     edits.loadUnaligned(fromByteOffset: i + 4, as: Float.self),
                                     edits.loadUnaligned(fromByteOffset: i + 8, as: Float.self))
                    }
                    let p = vector(4), n = vector(16), t = vector(28)
                    let source = target.loadUnaligned(fromByteOffset: out, as: SIMD3<Float>.self)
                    guard simd_length(p) < 2, simd_distance(p, source) < 1,
                          abs(simd_length(n) - 1) < 0.001, abs(simd_length(t) - 1) < 0.001,
                          abs(simd_dot(n, t)) < 0.001 else { throw Failure.invalidAsset }
                    for k in 0..<3 {
                        let i = out + k * 16
                        target[i..<(i+12)].copyBytes(from: edits[(base+4+k*12)..<(base+16+k*12)])
                    }
                }
            }
        }
        return vertices
    }

    func buffer(device: MTLDevice) throws -> MTLBuffer {
        guard let url = AppResources.bundle.url(forResource: "liqingran.native", withExtension: "json")
        else { throw CharacterNativePackage.PackageError.missing }
        let data = try fittedVertices(manifestURL: url)
        try Task.checkCancellation()
        let result = data.withUnsafeBytes { bytes -> MTLBuffer? in
            guard let p = bytes.baseAddress else { return nil }
            return device.makeBuffer(bytes: p, length: bytes.count, options: .storageModeShared)
        }
        guard let result else { throw Failure.allocationFailed }
        return result
    }
}
