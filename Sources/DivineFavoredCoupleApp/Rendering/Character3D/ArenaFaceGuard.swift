import Foundation
import Metal
import simd

/// Local coordinates in the heroine's bind pose. The mask uses a one-bone
/// palette taken from the live head, including the gaze and the walking lean.
/// Colour and key shadow use these same two buffers.
struct ArenaFaceGuard {
    /// Linear, premultiplied RGBA16F. A clear texel lets the live sky through.
    struct Reflection: Decodable {
        let center: SIMD3<Float>
        let radius: Float
        let radiance: Data

        static let width = 256, height = 128, levels = 5
        static let pixelBytes = 8

        func validate() throws {
            let count = (0..<Self.levels).reduce(0) { bytes, i in
                bytes + (Self.width >> i) * (Self.height >> i) * Self.pixelBytes
            }
            guard [center.x, center.y, center.z].allSatisfy({ abs($0) < 100 }), (20...60).contains(radius),
                  radiance.count == count else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            try radiance.withUnsafeBytes { (data: UnsafeRawBufferPointer) in
                // Nonnegative half-floats sort as UInt16. Validate before GPU
                // upload, including on Intel where Swift lacks native Float16.
                let one: UInt16 = 0x3c00, sixteen: UInt16 = 0x4c00
                var brightest: UInt16 = 0
                for offset in stride(from: 0, to: count, by: Self.pixelBytes) {
                    func channel(_ i: Int) -> UInt16 {
                        UInt16(littleEndian: data.loadUnaligned(fromByteOffset: offset + 2 * i, as: UInt16.self))
                    }
                    let peak = max(channel(0), channel(1), channel(2))
                    let cover = channel(3)
                    guard peak <= sixteen, cover <= one, cover > 0 || peak == 0,
                          offset >= Self.width * Self.pixelBytes || cover == 0,
                          offset / (Self.width * Self.pixelBytes) != Self.height - 1 || cover == one else {
                        throw CangyunRuntimeScene.LoadError.invalidAsset
                    }
                    brightest = max(brightest, peak)
                }
                guard brightest > 0 else { throw CangyunRuntimeScene.LoadError.invalidAsset }
            }
        }

        func texture(on device: MTLDevice) throws -> MTLTexture {
            try validate()
            let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float,
                width: Self.width, height: Self.height, mipmapped: true)
            desc.mipmapLevelCount = Self.levels
            desc.usage = .shaderRead
            desc.storageMode = .shared
            guard let texture = device.makeTexture(descriptor: desc) else {
                throw CangyunRuntimeScene.LoadError.allocationFailed
            }
            texture.label = "Silver · arena reflection"
            try radiance.withUnsafeBytes { (bytes: UnsafeRawBufferPointer) in
                guard let start = bytes.baseAddress else { throw CangyunRuntimeScene.LoadError.invalidAsset }
                var offset = 0
                for i in 0..<Self.levels {
                    let w = Self.width >> i, h = Self.height >> i
                    texture.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: i,
                                    withBytes: start + offset, bytesPerRow: w * Self.pixelBytes)
                    offset += w * h * Self.pixelBytes
                }
            }
            return texture
        }
    }

    struct Fitting: Decodable {
        let reflection: Reflection
        let points: [SIMD3<Float>]
        let normals: [SIMD3<Float>]
        let indices: [UInt32]

        func validate() throws {
            guard (500...8192).contains(points.count), normals.count == points.count,
                  (1500...50000).contains(indices.count), indices.count.isMultiple(of: 3),
                  points.allSatisfy({ (-0.095...0.095).contains($0.x) && (1.425...1.64).contains($0.y)
                                       && (-0.155 ... -0.03).contains($0.z) }),
                  normals.allSatisfy({ abs(simd_length($0) - 1) < 0.0001 }),
                  indices.allSatisfy({ Int($0) < points.count }) else {
                throw CangyunRuntimeScene.LoadError.invalidAsset
            }
            for i in stride(from: 0, to: indices.count, by: 3) {
                let a = points[Int(indices[i])], b = points[Int(indices[i+1])], c = points[Int(indices[i+2])]
                guard simd_length(simd_cross(b-a, c-a)) > 1e-10 else {
                    throw CangyunRuntimeScene.LoadError.invalidAsset
                }
            }
        }
    }

    let gallery: MTLTexture
    let probe: SIMD4<Float>
    let vertices: MTLBuffer
    let triangles: MTLBuffer
    let indexCount: Int
    let silver = CharacterSurfaceMaterial(color: [0.849, 0.885, 0.951], roughness: 0.235, metallic: 0.89,
                                                  surface: .metal, albedo: nil, detail: nil)

    init(_ fitting: Fitting, device: MTLDevice) throws {
        try fitting.validate()
        gallery = try fitting.reflection.texture(on: device)
        probe = SIMD4(fitting.reflection.center, fitting.reflection.radius)
        let profile = zip(fitting.points, fitting.normals).map { position, normal in
            let axis = abs(normal.y) < 0.94 ? SIMD3<Float>(0,1,0) : SIMD3<Float>(0,0,1)
            let tangent = simd_normalize(simd_cross(axis, normal))
            return CharacterVertex(position: position, normal: normal, tangent: SIMD4(tangent, 1),
                                   uv: SIMD2(position.x, position.y))
        }
        func buffer<T>(_ values: [T]) throws -> MTLBuffer {
            try values.withUnsafeBytes { raw in
                guard let start = raw.baseAddress,
                      let result = device.makeBuffer(bytes: start, length: raw.count, options: .storageModeShared)
                else { throw CangyunRuntimeScene.LoadError.allocationFailed }
                return result
            }
        }
        vertices = try buffer(profile)
        triangles = try buffer(fitting.indices)
        indexCount = fitting.indices.count
    }
}
