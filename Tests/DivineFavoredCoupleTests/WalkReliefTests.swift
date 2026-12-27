import Metal
import XCTest
import simd
@testable import DivineFavoredCoupleApp

final class WalkReliefTests: XCTestCase {
    // Compare the actual walk fragment lighting with the equivalent explicit mesh
    // normal. The UV units are repeats per metre, including the exported V flip.
    func testMappedSlopesFollowTheSurfaceAtStreetAndCloseupScales() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/WalkLighting.metal")
        let source = try MetalLibraryLoader.shaderSource([url]) + """

        vertex WalkVertex samplePlate(uint id [[vertex_id]], constant float4& chart [[buffer(0)]],
                                      constant float4& normal [[buffer(1)]]) {
            float2 corner = float2(id == 1 ? 3 : -1, id == 2 ? 3 : -1);
            float2 p = corner * chart.z;
            float2 uv = chart.xy * (chart.w == 0 ? p : float2(p.y, -p.x));
            return {float4(corner, .5, 1), float3(p, 0), normal.xyz, uv, float4(.24, .19, .12, normal.w), 0};
        }
        """
        let library = try device.makeLibrary(source: source, options: nil)
        let pass = MTLRenderPipelineDescriptor()
        pass.vertexFunction = try XCTUnwrap(library.makeFunction(name: "samplePlate"))
        pass.fragmentFunction = try XCTUnwrap(library.makeFunction(name: "walkSurfaceFragment"))
        pass.colorAttachments[0].pixelFormat = .rgba16Float
        let pipeline = try device.makeRenderPipelineState(descriptor: pass)
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let sampler = try XCTUnwrap(device.makeSamplerState(descriptor: MTLSamplerDescriptor()))
        let pixel = MTLRegionMake2D(0, 0, 1, 1)
        let size = MemoryLayout<SIMD4<Float16>>.stride
        func texture(_ format: MTLPixelFormat, side: Int = 1, usage: MTLTextureUsage = .shaderRead) throws -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: side, height: side, mipmapped: false)
            d.usage = usage
            if format == .depth32Float { d.storageMode = .private }
            return try XCTUnwrap(device.makeTexture(descriptor: d))
        }
        let depth = try texture(.depth32Float)
        let color = try texture(.rgba16Float)
        let relief = try texture(.rgba16Float)
        var white = SIMD4<Float16>(repeating: 1)
        color.replace(region: pixel, mipmapLevel: 0, withBytes: &white, bytesPerRow: size)
        let target = try texture(.rgba16Float, side: 16, usage: .renderTarget)
        let descriptor = MTLRenderPassDescriptor()
        descriptor.colorAttachments[0].texture = target
        descriptor.colorAttachments[0].loadAction = .clear
        descriptor.colorAttachments[0].storeAction = .store
        func shade(_ chart: SIMD4<Float>, normal: SIMD3<Float>, mapped: Bool,
                   silt: Float? = nil, roughness: Float = 0.75) throws -> Float {
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: descriptor))
            encoder.setRenderPipelineState(pipeline)
            var uv = chart, axis = SIMD4(normal, silt ?? 0)
            encoder.setVertexBytes(&uv, length: MemoryLayout<SIMD4<Float>>.stride, index: 0)
            encoder.setVertexBytes(&axis, length: MemoryLayout<SIMD4<Float>>.stride, index: 1)
            var frame = WalkDaylight.Frame(projection: matrix_identity_float4x4, eyeTime: [0, 0, 3, 0])
            let coating: CangyunRuntimeScene.Material.Surface = silt == nil ? .solid : .silt
            var surface = WalkDaylight.Surface(color: [0.24, 0.19, 0.12, 1], response: [roughness, 1, 0, 2],
                                               maps: [coating.rawValue, mapped ? 1 : 0, 0, 0])
            var shadow = ShadowUniforms(), feet = TravelFooting.Shadows(), lights = SwordLamps()
            encoder.setFragmentBytes(&frame, length: MemoryLayout<WalkDaylight.Frame>.stride, index: 0)
            encoder.setFragmentBytes(&surface, length: MemoryLayout<WalkDaylight.Surface>.stride, index: 1)
            for slot in 2...5 { encoder.setFragmentBytes(&shadow, length: MemoryLayout<ShadowUniforms>.stride, index: slot) }
            encoder.setFragmentBytes(&feet, length: MemoryLayout<TravelFooting.Shadows>.stride, index: 6)
            encoder.setFragmentBytes(&lights, length: MemoryLayout<SwordLamps>.stride, index: 7)
            ChapterFooting.bind([], encoder: encoder)
            encoder.setFragmentBytes(&shadow, length: MemoryLayout<ShadowUniforms>.stride, index: 9)
            encoder.setFragmentTextures([color, relief, depth, depth, color, depth, depth, depth], range: 0..<8)
            encoder.setFragmentSamplerState(sampler, index: 0)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
            encoder.endEncoding()
            command.commit()
            command.waitUntilCompleted()
            if let error = command.error { throw error }
            var sample = SIMD4<Float16>.zero
            target.getBytes(&sample, bytesPerRow: size, from: MTLRegionMake2D(8, 8, 1, 1), mipmapLevel: 0)
            XCTAssertEqual(sample.w, 1)
            return Float(sample.x)
        }

        // The surface encoder already divides the two slopes by their own
        // repeat lengths. An oblong stone or thread must not flatten one axis.
        let charts: [SIMD4<Float>] = [[1, -1, 0.25, 0], [-1, -1, 0.25, 0], [0.25, 4, 0.25, 0],
                                      [3, -0.25, 0.25, 1], [1, -1, 0.0008, 0], [0, 0, 0.25, 0]]
        for slope: SIMD2<Float> in [[0.5, 0], [0, -0.5]] {
            var data = SIMD4<Float16>(Float16(0.5 + slope.x / 2), Float16(0.5 + slope.y / 2), 0.75, 1)
            relief.replace(region: pixel, mipmapLevel: 0, withBytes: &data, bytesPerRow: size)
            for chart in charts {
                var xy = slope * SIMD2(simd_sign(chart.x), simd_sign(chart.y)) * 0.72
                if chart.w != 0 { xy = SIMD2(-xy.y, xy.x) }
                let normal = SIMD3(xy.x, xy.y, sqrt(1 - simd_length_squared(xy)))
                let expected = try shade(chart, normal: normal, mapped: false)
                let actual = try shade(chart, normal: [0, 0, 1], mapped: true)
                XCTAssertEqual(actual, expected, accuracy: 0.001, "slope \(slope), chart \(chart)")
            }
        }

        // Identical albedo on both sides isolates specular and normal seams.
        // A full layer of silt must hide even a highly polished tilted stone.
        var polished = SIMD4<Float16>(0.75, 0.5, 0.25, 1)
        relief.replace(region: pixel, mipmapLevel: 0, withBytes: &polished, bytesPerRow: size)
        for cover: Float in [0, 0.25, 0.5, 0.75, 1] {
            let x = 0.36 * (1 - cover)
            let normal = SIMD3(x, 0, sqrt(1 - x * x))
            let expected = try shade(charts[0], normal: normal, mapped: false, roughness: 0.25 + 0.5 * cover)
            let actual = try shade(charts[0], normal: [0, 0, 1], mapped: true, silt: cover)
            XCTAssertEqual(actual, expected, accuracy: 0.001, "silt coverage \(cover)")
        }
    }
}
