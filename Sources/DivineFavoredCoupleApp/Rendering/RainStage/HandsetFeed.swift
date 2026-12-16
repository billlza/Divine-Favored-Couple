import AppKit
import MetalKit
import SceneKit

/// A second camera draws the actual hut into the LCD material. Both passes use
/// the view's Metal queue, so the phone samples a finished frame with no CPU readback.
@MainActor final class HandsetFeed {
    let stage: RainStageSet
    let color: MTLTexture
    private let renderer: SCNRenderer
    private let pass = MTLRenderPassDescriptor()
    private let queue: MTLCommandQueue
    // A raised handset spans about 2,000 pixels in the default Retina window.
    // Keep the panel's 13:6 UV aspect even when the view is first laid out.
    private static let viewport = CGRect(x: 0, y: 0, width: 2080, height: 960)
    static var aspect: Double { viewport.width / viewport.height }

    init(view: SCNView, hut: RainSet) throws {
        guard let device = view.device, let queue = view.commandQueue else { throw StageAssetError.missing("Metal") }
        stage = hut.stage
        self.queue = queue
        renderer = SCNRenderer(device: device, options: nil)
        renderer.scene = hut.scene
        renderer.pointOfView = hut.camera
        renderer.autoenablesDefaultLighting = false
        let desc = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .bgra8Unorm_srgb, width: Int(Self.viewport.width), height: Int(Self.viewport.height), mipmapped: true)
        desc.usage = [.renderTarget, .shaderRead]
        desc.storageMode = .private
        guard let color = device.makeTexture(descriptor: desc) else { throw StageAssetError.missing("手机彩色帧缓冲") }
        self.color = color
        // Only the resolved colour survives this render pass. On Apple GPUs
        // keep the four colour and depth samples in tile memory.
        let samples = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: color.pixelFormat, width: color.width, height: color.height, mipmapped: false)
        samples.textureType = .type2DMultisample
        samples.sampleCount = 4
        samples.storageMode = device.supportsFamily(.apple2) ? .memoryless : .private
        samples.usage = .renderTarget
        guard let surface = device.makeTexture(descriptor: samples) else { throw StageAssetError.missing("手机多采样帧缓冲") }
        samples.pixelFormat = .depth32Float
        guard let depth = device.makeTexture(descriptor: samples) else { throw StageAssetError.missing("手机深度缓冲") }
        pass.colorAttachments[0].texture = surface
        pass.colorAttachments[0].resolveTexture = color
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .multisampleResolve
        pass.depthAttachment.texture = depth
        pass.depthAttachment.clearDepth = 1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
    }

    func draw(at time: TimeInterval) throws {
        guard let command = queue.makeCommandBuffer() else { throw StageAssetError.missing("手机画面指令缓冲") }
        command.label = "Wanqing handset camera"
        renderer.render(atTime: time, viewport: Self.viewport, commandBuffer: command, passDescriptor: pass)
        guard let blit = command.makeBlitCommandEncoder() else { throw StageAssetError.missing("手机缩略图指令") }
        blit.generateMipmaps(for: color)
        blit.endEncoding()
        command.commit()
    }
}
