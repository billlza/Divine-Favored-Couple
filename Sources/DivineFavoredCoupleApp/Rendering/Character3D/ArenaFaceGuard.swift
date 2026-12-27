import Metal
import simd

/// Local coordinates in the heroine's bind pose. The mask uses a one-bone
/// palette taken from the live head, including the gaze and the walking lean.
/// Colour and key shadow use these same two buffers.
struct ArenaFaceGuard {
    struct Fitting: Decodable {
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

    let vertices: MTLBuffer
    let triangles: MTLBuffer
    let indexCount: Int
    let silver = CharacterSurfaceMaterial(color: [0.849, 0.885, 0.951], roughness: 0.292, metallic: 0.78,
                                                  surface: .metal, albedo: nil, detail: nil)

    init(_ fitting: Fitting, device: MTLDevice) throws {
        try fitting.validate()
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
