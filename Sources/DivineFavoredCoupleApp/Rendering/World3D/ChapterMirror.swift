import GameKernel
import Metal
import simd

/// A disk has one source. A boundary opens onto the room, a portrait
/// renders only the live figure. Neither source can recurse into the desk.
final class ChapterMirror {
    enum Source {
        case room(CangyunRuntimeScene)
        case portrait(track: Int)
    }
    let source: Source
    var room: CangyunRuntimeScene? {
        if case .room(let scene) = source { return scene }
        return nil
    }
    let aperture: SIMD4<Float>
    let image: MTLTexture
    let depth: MTLTexture

    init(source: Source, aperture: SIMD4<Float>, device: MTLDevice, colorFormat: MTLPixelFormat) throws {
        try Task.checkCancellation()
        self.source = source
        self.aperture = aperture
        let size = 896
        func target(_ format: MTLPixelFormat, sampled: Bool) throws -> MTLTexture {
            let d = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: size, height: size,
                                                              mipmapped: sampled)
            d.storageMode = .private
            d.usage = sampled ? [.renderTarget, .shaderRead] : .renderTarget
            guard let texture = device.makeTexture(descriptor: d) else {
                throw CangyunRuntimeScene.LoadError.allocationFailed
            }
            return texture
        }
        image = try target(colorFormat, sampled: true)
        depth = try target(.depth32Float, sampled: false)
    }

    /// Transform the centre with the same sampled wrist used by both
    /// geometry passes. The disk has already been checked to be rigid.
    func visible(in frustum: WalkFrustum, actor: JourneyActor?) -> Bool {
        switch source {
        case .room: return frustum.intersects(aperture)
        case .portrait(let track):
            guard let actor, actor.pose.indices.contains(track) else { return false }
            var centre = actor.pose[track] * SIMD4(aperture.x, aperture.y, aperture.z, 1)
            centre.w = aperture.w
            return frustum.intersects(centre)
        }
    }

    /// Looking from the side reveals a little more of the far wall. Only
    /// the lens moves. The woman in the room cannot see the observer.
    func interiorFrame(for frame: WorldFrame) -> WorldFrame {
        var light = frame.godRays
        light.enabled = false
        if case .portrait = source {
            let centre = frame.figure.position + SIMD3<Float>(0, 1.527, 0)
            let lens = CameraPose(eye: centre + [0.047, 0.021, -0.776],
                                  target: centre, fieldOfView: 29.5)
            return WorldFrame(ordinal: frame.ordinal, interval: frame.interval, ambienceSeconds: frame.ambienceSeconds,
                              ambienceTime: frame.ambienceTime, figure: frame.figure, camera: lens,
                              projection: .outdoor, scene: nil, godRays: light, reduceMotion: frame.reduceMotion)
        }
        let delta = frame.camera.eye - SIMD3(aperture.x, aperture.y, aperture.z)
        let parallax = simd_clamp(delta / max(1, delta.z),
                                  SIMD3(repeating: -0.62), SIMD3(repeating: 0.62))
        let eye = SIMD3<Float>(3.419, 4.957, -15.96)
            + SIMD3<Float>(-0.141, 0, -0.213) * parallax.x + SIMD3<Float>(0, 0.121, 0) * parallax.y
        let lens = CameraPose(eye: eye, target: [0.713, 4.592, -13.459], fieldOfView: 24.4)
        return WorldFrame(ordinal: frame.ordinal, interval: frame.interval, ambienceSeconds: frame.ambienceSeconds,
                          ambienceTime: frame.ambienceTime, figure: frame.figure, camera: lens,
                          projection: .outdoor, scene: room, godRays: light, reduceMotion: frame.reduceMotion,
                          performance: frame.performance?.viewedRoom)
    }

    func pass() -> MTLRenderPassDescriptor {
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = image
        pass.colorAttachments[0].clearColor = MTLClearColorMake(0.181, 0.282, 0.316, 1)
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.depthAttachment.texture = depth
        pass.depthAttachment.loadAction = .clear
        pass.depthAttachment.storeAction = .dontCare
        pass.depthAttachment.clearDepth = 1
        return pass
    }
}
