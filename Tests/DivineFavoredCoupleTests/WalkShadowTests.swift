import Foundation
import Metal
import simd
import XCTest
@testable import DivineFavoredCoupleApp

/// Shadow depths are rasterized by the same GPU that compares them.
/// The bare receiver covers the left half. A parallel sheet, nearer to
/// the light, casts a straight shadow on the right half.
final class WalkShadowTests: XCTestCase {
    private static let probe = """
    inline float planeAt(float2 p) { return .5 + .157*p.x - .231*p.y; }
    vertex float4 writeSlope(uint id [[vertex_id]]) {
        constexpr float2 tri[] = {{0,-1},{1,-1},{0,1},{0,1},{1,-1},{1,1}};
        bool blocked = id >= 6;
        float2 p = tri[id % 6] + float2(blocked ? 0. : -1., 0.);
        return float4(p, planeAt(p) - (blocked ? .037 : 0.), 1.);
    }
    kernel void inspectSlope(constant WalkShadow& light [[buffer(0)]],
                             depth2d<float> depth [[texture(0)]], device float* samples [[buffer(1)]],
                             uint2 pos [[thread_position_in_grid]]) {
        float2 px = float2(float(pos.x) / 8. - 4., float(pos.y) / 8. - 1.);
        float2 xy = px * 2. * light.texel;
        float3 p = float3(xy, planeAt(xy));
        float3 dx = float3(.25, 0., .157*.25);
        float3 dy = float3(0., .125, -.231*.125);
        samples[pos.x + 65*pos.y] = terrainVisibility(p, dx, dy, light, depth);
    }
    """

    func testSlopeStaysLitUntilTheOccluderAndFiltersAcrossItsEdge() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/WalkLighting.metal")
        let source = try MetalLibraryLoader.shaderSource([url]) + "\n" + Self.probe
        let library = try device.makeLibrary(source: source, options: nil)
        let render = MTLRenderPipelineDescriptor()
        render.vertexFunction = try XCTUnwrap(library.makeFunction(name: "writeSlope"))
        render.depthAttachmentPixelFormat = .depth32Float
        let raster = try device.makeRenderPipelineState(descriptor: render)
        let function = try XCTUnwrap(library.makeFunction(name: "inspectSlope"))
        let probe = try device.makeComputePipelineState(function: function)
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,
                                                                     width: 64, height: 32, mipmapped: false)
        descriptor.storageMode = .private
        descriptor.usage = [.shaderRead, .renderTarget]
        let map = try XCTUnwrap(device.makeTexture(descriptor: descriptor))
        let queue = try XCTUnwrap(device.makeCommandQueue())
        let work = try XCTUnwrap(queue.makeCommandBuffer())
        let pass = MTLRenderPassDescriptor()
        pass.depthAttachment.texture = map
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .store
        pass.depthAttachment.clearDepth = 1
        let state = MTLDepthStencilDescriptor()
        state.isDepthWriteEnabled = true
        state.depthCompareFunction = .lessEqual
        let write = try XCTUnwrap(device.makeDepthStencilState(descriptor: state))
        let encoder = try XCTUnwrap(work.makeRenderCommandEncoder(descriptor: pass))
        encoder.setRenderPipelineState(raster)
        encoder.setDepthStencilState(write)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 12)
        encoder.endEncoding()

        var light = ShadowUniforms()
        light.lightViewProjectionMatrix = matrix_identity_float4x4
        light.texelSize = SIMD2(1 / Float(map.width), 1 / Float(map.height))
        light.strength = 1
        light.bias = 0.0012
        let count = 65 * 17
        let output = try XCTUnwrap(device.makeBuffer(length: count * MemoryLayout<Float>.stride,
                                                    options: .storageModeShared))
        let read = try XCTUnwrap(work.makeComputeCommandEncoder())
        read.setComputePipelineState(probe)
        read.setBytes(&light, length: MemoryLayout<ShadowUniforms>.stride, index: 0)
        read.setBuffer(output, offset: 0, index: 1)
        read.setTexture(map, index: 0)
        read.dispatchThreads(.init(width: 65, height: 17, depth: 1),
                             threadsPerThreadgroup: .init(width: 8, height: 4, depth: 1))
        read.endEncoding()
        work.commit()
        work.waitUntilCompleted()
        if let error = work.error { throw error }
        XCTAssertEqual(work.status, .completed)
        let values = output.contents().bindMemory(to: Float.self, capacity: count)
        // A 3x3 box with bilinear sampling covers a linear three-texel
        // transition. Check the entire profile, including both plateaus,
        // while sweeping across the orthogonal subpixel phases.
        var worst: Float = 0
        for i in 0..<count {
            let distance = Float(i % 65) / 8 - 4
            let expected = max(0, min(1, 0.5 - distance / 3))
            guard values[i].isFinite else { return XCTFail("Non-finite visibility at \(i)") }
            worst = max(worst, abs(values[i] - expected))
        }
        XCTAssertLessThan(worst, 0.001)
    }
}
