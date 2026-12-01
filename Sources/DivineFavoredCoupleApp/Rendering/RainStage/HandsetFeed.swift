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
    private let viewport = CGRect(x: 0, y: 0, width: 1040, height: 480)

    init(view: SCNView, hut: RainSet) throws {
        guard let device = view.device, let queue = view.commandQueue else { throw StageAssetError.missing("Metal") }
        stage = hut.stage
        self.queue = queue
        renderer = SCNRenderer(device: device, options: nil)
        renderer.scene = hut.scene
        renderer.pointOfView = hut.camera
        renderer.autoenablesDefaultLighting = false
        let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb, width: 1040, height: 480, mipmapped: false)
        desc.usage = [.renderTarget, .shaderRead]
        desc.storageMode = .private
        guard let color = device.makeTexture(descriptor: desc) else { throw StageAssetError.missing("手机彩色帧缓冲") }
        self.color = color
        desc.pixelFormat = .depth32Float
        desc.usage = .renderTarget
        guard let depth = device.makeTexture(descriptor: desc) else { throw StageAssetError.missing("手机深度缓冲") }
        pass.colorAttachments[0].texture = color
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.depthAttachment.texture = depth
        pass.depthAttachment.clearDepth = 1
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
    }

    func draw(at time: TimeInterval) {
        guard let command = queue.makeCommandBuffer() else { return }
        command.label = "Wanqing handset camera"
        renderer.render(atTime: time, viewport: viewport, commandBuffer: command, passDescriptor: pass)
        command.commit()
    }

}
