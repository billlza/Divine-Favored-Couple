import MetalKit
import simd
import XCTest
@testable import DivineFavoredCoupleApp

final class WorldDepthFogTests: XCTestCase {
    func testPingxiDepthPassPreservesTheAuthoredMistWithoutChangingCourtFog() {
        let normal = WorldDepthFogUniforms()
        let valley = WorldDepthFogUniforms(pingxi: true)
        XCTAssertEqual(normal.colorAndDensity.w, 0.0045)
        XCTAssertEqual(normal.depthRange.w, 0.95)
        XCTAssertEqual(valley.depthRange.z, normal.depthRange.z)
        XCTAssertGreaterThan(valley.colorAndDensity.w, 0)
        XCTAssertLessThan(valley.colorAndDensity.w, normal.colorAndDensity.w)
        XCTAssertLessThan(valley.depthRange.w, 0.4)
    }

    func testActualDepthFogIsUniformAndIncreasesWithDistance() throws {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let library = try XCTUnwrap(MetalLibraryLoader.loadLibrary(device: device))
        let pipeline = MTLRenderPipelineDescriptor()
        pipeline.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
        pipeline.fragmentFunction = library.makeFunction(name: "worldDepthFogFragmentShader")
        pipeline.colorAttachments[0].pixelFormat = .rgba8Unorm
        let state = try device.makeRenderPipelineState(descriptor: pipeline)
        let inputDescription = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm,width: 32,height: 32,mipmapped: false)
        inputDescription.storageMode = .shared;inputDescription.usage = [.shaderRead,.renderTarget]
        let input = try XCTUnwrap(device.makeTexture(descriptor: inputDescription))
        let output = try XCTUnwrap(device.makeTexture(descriptor: inputDescription))
        let base = [UInt8](repeating: 26,count: 32*32*4)
        base.withUnsafeBytes { input.replace(region: MTLRegionMake2D(0,0,32,32),mipmapLevel: 0,withBytes: $0.baseAddress!,bytesPerRow: 128) }
        let depthDescription = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .depth32Float,width: 32,height: 32,mipmapped: false)
        depthDescription.storageMode = .private;depthDescription.usage = [.renderTarget,.shaderRead]
        let depth = try XCTUnwrap(device.makeTexture(descriptor: depthDescription))
        let samplerDescription = MTLSamplerDescriptor();samplerDescription.minFilter = .linear;samplerDescription.magFilter = .linear
        let sampler = try XCTUnwrap(device.makeSamplerState(descriptor: samplerDescription))
        let queue = try XCTUnwrap(device.makeCommandQueue())
        var values: [Float] = []
        for distance: Float in [3,80,350] {
            let command = try XCTUnwrap(queue.makeCommandBuffer())
            var fog = WorldDepthFogUniforms()
            let n = fog.depthRange.x, f = fog.depthRange.y
            let z = f/(f-n) - f*n/((f-n)*distance)
            let clear = MTLRenderPassDescriptor();clear.depthAttachment.texture = depth
            clear.depthAttachment.loadAction = .clear;clear.depthAttachment.storeAction = .store
            clear.depthAttachment.clearDepth = Double(z)
            try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: clear)).endEncoding()
            let pass = MTLRenderPassDescriptor();pass.colorAttachments[0].texture = output
            pass.colorAttachments[0].loadAction = .clear;pass.colorAttachments[0].storeAction = .store
            let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
            encoder.setRenderPipelineState(state)
            encoder.setFragmentTexture(input,index: 0);encoder.setFragmentTexture(depth,index: 1)
            encoder.setFragmentSamplerState(sampler,index: 0)
            encoder.setFragmentBytes(&fog,length: MemoryLayout<WorldDepthFogUniforms>.stride,index: 0)
            // The picture fills the whole input here.
            var picture = MetalRenderer.ContentRect(texture: input,area: MetalRenderer.ContentArea(width: 32,height: 32))
            encoder.setFragmentBytes(&picture,length: MemoryLayout<MetalRenderer.ContentRect>.stride,index: 1)
            encoder.drawPrimitives(type: .triangleStrip,vertexStart: 0,vertexCount: 4)
            encoder.endEncoding();command.commit();command.waitUntilCompleted()
            XCTAssertEqual(command.status,.completed)
            var bytes = [UInt8](repeating: 0,count: 32*32*4)
            output.getBytes(&bytes,bytesPerRow: 128,from: MTLRegionMake2D(0,0,32,32),mipmapLevel: 0)
            let red = stride(from: 0,to: bytes.count,by: 4).map { Float(bytes[$0])/255 }
            XCTAssertLessThanOrEqual(try XCTUnwrap(red.max())-XCTUnwrap(red.min()),1/255)
            let opacity = min(fog.depthRange.w,1-exp(-max(0,distance-fog.depthRange.z)*fog.colorAndDensity.w))
            let expected = (26.0/255)*(1-opacity)+fog.colorAndDensity.x*opacity
            XCTAssertEqual(red[0],expected,accuracy: 2/255)
            values.append(red[0])
        }
        XCTAssertLessThan(values[0],values[1]);XCTAssertLessThan(values[1],values[2])
    }
}
