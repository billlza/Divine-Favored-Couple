import Metal
import XCTest
@testable import DivineFavoredCoupleApp

/// Exercise the real final pass at an asymmetric size, including the sampler and
/// upper-left texture origin. The reference integrates an analytic sloping edge.
final class EdgeAntialiasingTests: XCTestCase {
    private typealias Pixel = SIMD4<UInt8>
    private let width = 128
    private let height = 96

    func testStraightThreadsAndLowContrastDetailStayIntact() throws {
        let vertical = (0..<(width * height)).map { i -> Pixel in
            switch i % width {
            case 0, 16, 64, 127: return Pixel(232, 187, 121, 255)
            case 85...113: return Pixel(51, UInt8(46 + i % 7), 53, 255)
            default: return Pixel(50, 48, 51, 255)
            }
        }
        let horizontal = (0..<(width * height)).map { i -> Pixel in
            i / width == 47 ? Pixel(6, 26, 47, 255) : Pixel(199, 180, 154, 255)
        }
        for input in [vertical, horizontal] {
            let result = try filtered(input)
            let changed = zip(input, result).filter { $0 != $1 }.count
            XCTAssertEqual(changed, 0)
        }
    }

    func testSlopingSilhouettesApproachPixelAreaWithoutBrighteningTheFrame() throws {
        // Check an ink edge and a much paler roofline against the sky.
        try checkSlope(0.375, from: Pixel(12, 23, 31, 255), to: Pixel(167, 223, 249, 255))
        try checkSlope(0.0625, from: Pixel(126, 146, 162, 255), to: Pixel(179, 204, 211, 255))
    }

    private func checkSlope(_ slope: Double, from dark: Pixel, to light: Pixel) throws {
        var input = [Pixel]()
        var reference = [Double]()
        // Row endpoints land on sixteenths of a pixel. Integrate horizontally at 48 equally spaced midpoints.
        for y in 0..<height {
            let boundary = 26.0625 + slope * Double(y)
            for x in 0..<width {
                let distance = Double(x + 1) - boundary
                let high = distance > 0.5 + slope * 0.5
                input.append(high ? light : dark)
                var covered = 0.0
                for sample in 0..<48 {
                    covered += max(0, min(1, distance - slope * (Double(sample) + 0.5) / 48))
                }
                reference.append(Double(dark.y) + Double(light.y - dark.y) * covered / 48)
            }
        }
        let result = try filtered(input)
        func squaredError(_ image: [Pixel]) -> Double {
            zip(image, reference).reduce(0) { sum, pair in
                let error = Double(pair.0.y) - pair.1
                return sum + error * error
            }
        }
        XCTAssertLessThan(squaredError(result), 0.4 * squaredError(input))
        let change = zip(input, result).reduce(0) { $0 + Int($1.1.y) - Int($1.0.y) }
        XCTAssertLessThan(abs(change), 2 * height)
        XCTAssertTrue(result.allSatisfy { (dark.x...light.x).contains($0.x) && (dark.y...light.y).contains($0.y)
            && (dark.z...light.z).contains($0.z) && $0.w == 255 })
        let reversed = try filtered(Array(input.reversed()))
        XCTAssertEqual(zip(result, reversed.reversed()).filter { $0 != $1 }.count, 0)
    }

    private func filtered(_ input: [Pixel]) throws -> [Pixel] {
        let device = try XCTUnwrap(MTLCreateSystemDefaultDevice())
        let url = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().appendingPathComponent("Sources/DivineFavoredCoupleApp/Rendering/Shaders.metal")
        let library = try device.makeLibrary(source: MetalLibraryLoader.shaderSource([url]), options: nil)
        let state = MTLRenderPipelineDescriptor()
        state.vertexFunction = try XCTUnwrap(library.makeFunction(name: "fullscreenQuadVertexShader3D"))
        state.fragmentFunction = try XCTUnwrap(library.makeFunction(name: "fxaaFragmentShaderPP"))
        state.colorAttachments[0].pixelFormat = .bgra8Unorm
        let pipeline = try device.makeRenderPipelineState(descriptor: state)
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm,
                                                                  width: width, height: height, mipmapped: false)
        descriptor.storageMode = .shared
        descriptor.usage = .shaderRead
        let source = try XCTUnwrap(device.makeTexture(descriptor: descriptor))
        descriptor.usage = .renderTarget
        let output = try XCTUnwrap(device.makeTexture(descriptor: descriptor))
        let region = MTLRegionMake2D(0, 0, width, height)
        let row = width * MemoryLayout<Pixel>.stride
        try input.withUnsafeBytes {
            source.replace(region: region, mipmapLevel: 0, withBytes: try XCTUnwrap($0.baseAddress), bytesPerRow: row)
        }
        let sampler = MTLSamplerDescriptor()
        sampler.minFilter = .linear
        sampler.magFilter = .linear
        sampler.sAddressMode = .clampToEdge
        sampler.tAddressMode = .clampToEdge
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = output
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        let command = try XCTUnwrap(device.makeCommandQueue()?.makeCommandBuffer())
        let encoder = try XCTUnwrap(command.makeRenderCommandEncoder(descriptor: pass))
        var filter = MetalRenderer.EdgeFilter(input: source)
        encoder.setRenderPipelineState(pipeline)
        encoder.setFragmentBytes(&filter, length: MemoryLayout<MetalRenderer.EdgeFilter>.stride, index: 0)
        encoder.setFragmentTexture(source, index: 0)
        encoder.setFragmentSamplerState(try XCTUnwrap(device.makeSamplerState(descriptor: sampler)), index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        if let error = command.error { throw error }
        XCTAssertEqual(command.status, .completed)
        var result = [Pixel](repeating: .zero, count: width * height)
        try result.withUnsafeMutableBytes {
            output.getBytes(try XCTUnwrap($0.baseAddress), bytesPerRow: row, from: region, mipmapLevel: 0)
        }
        return result
    }
}
