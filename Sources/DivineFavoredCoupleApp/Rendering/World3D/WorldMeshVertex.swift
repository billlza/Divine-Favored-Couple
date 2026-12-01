import simd
import Metal

struct WorldMeshVertex: Sendable {
    var position: SIMD3<Float>
    var texCoord: SIMD2<Float>
    var color: SIMD4<Float>

    static var descriptor: MTLVertexDescriptor {
        let descriptor = MTLVertexDescriptor()
        descriptor.attributes[0].format = .float3
        descriptor.attributes[0].offset = MemoryLayout<Self>.offset(of: \.position)!
        descriptor.attributes[1].format = .float2
        descriptor.attributes[1].offset = MemoryLayout<Self>.offset(of: \.texCoord)!
        descriptor.attributes[2].format = .float4
        descriptor.attributes[2].offset = MemoryLayout<Self>.offset(of: \.color)!
        descriptor.layouts[0].stride = MemoryLayout<Self>.stride
        return descriptor
    }
}
