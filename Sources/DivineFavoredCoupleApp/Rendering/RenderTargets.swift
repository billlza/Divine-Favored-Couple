import Metal
import MetalFX

extension MetalRenderer {
    /// The top left part of a target that a frame is drawn into, in pixels.
    struct ContentArea: Equatable {
        let width: Int
        let height: Int

        init(width: Int, height: Int) {
            precondition(width > 0 && height > 0, "a frame covers at least a pixel")
            self.width = width
            self.height = height
        }

        /// The part of a target half as wide and high that holds the same picture.
        var half: ContentArea { ContentArea(width: max(1, width / 2), height: max(1, height / 2)) }

        /// The viewport that covers the area.
        var viewport: MTLViewport {
            MTLViewport(originX: 0, originY: 0, width: Double(width), height: Double(height), znear: 0, zfar: 1)
        }
    }

    /// Where a pass's shader finds the picture in a texture that holds it in its top left part, as the shaders'
    /// `ContentRect` has it: the part's extent in the texture's coordinates, and half a texel, which keeps every tap
    /// inside the part.
    struct ContentRect {
        let extent: SIMD2<Float>
        let halfTexel: SIMD2<Float>

        init(texture: MTLTexture, area: ContentArea) {
            precondition(area.width <= texture.width && area.height <= texture.height,
                         "the picture lies inside its texture")
            let size = SIMD2<Float>(Float(texture.width), Float(texture.height))
            extent = SIMD2<Float>(Float(area.width), Float(area.height)) / size
            halfTexel = 0.5 / size
        }
    }

    /// Every texture a frame is drawn through, made together for one drawable's size and kept for as long as the
    /// drawable has it. A frame at a smaller scale is drawn into the top left part of each, so a change of scale makes
    /// nothing new.
    struct RenderTargets {
        let width: Int
        let height: Int
        let sceneColor: MTLTexture
        let sceneDepth: MTLTexture
        /// The White Stag's nearest surface, which it hides its far side behind and veils the cast's light behind, and
        /// how much of what lies behind that surface the stag covers.
        let stagDepth: MTLTexture
        let stagCover: MTLTexture
        let fog: MTLTexture
        let ambientOcclusion: MTLTexture
        let godRays: MTLTexture
        let bloomComposite: MTLTexture
        let finalComposite: MTLTexture
        let taaHistory: MTLTexture
        let taaOutput: MTLTexture
        let antialiased: MTLTexture
        /// Half as wide and high as the others, as are the three bloom targets after it.
        let occlusion: MTLTexture
        let bloomExtract: MTLTexture
        let bloomBlurA: MTLTexture
        let bloomBlurB: MTLTexture
        /// What every frame is brought up to: the whole drawable.
        let upscaled: MTLTexture
        /// The character's key-light shadow, the same whatever the drawable's size.
        let shadowMap: MTLTexture
        /// Brings each frame up to the drawable's size on a device that has MetalFX; a copy does elsewhere.
        let spatialScaler: (any MTLFXSpatialScaler)?

        /// Makes every target for a drawable `width` × `height` pixels large, in `color` and `depth`.
        ///
        /// - Throws: When the device cannot make one of them, or cannot make the spatial scaler it says it has.
        ///   Nothing is kept of a set that could not be made whole.
        init(device: MTLDevice, width: Int, height: Int, color: MTLPixelFormat, depth: MTLPixelFormat)
            throws(DrawFault) {
            precondition(width > 0 && height > 0, "targets cover at least a pixel")
            let fault = DrawFault.renderTargets(width: width, height: height)
            if MTLFXSpatialScalerDescriptor.supportsDevice(device) {
                // The scaler reads the frame's part of the whole-sized input, told anew by every frame.
                let descriptor = MTLFXSpatialScalerDescriptor()
                descriptor.inputWidth = width
                descriptor.inputHeight = height
                descriptor.outputWidth = width
                descriptor.outputHeight = height
                descriptor.colorTextureFormat = color
                descriptor.outputTextureFormat = color
                descriptor.colorProcessingMode = .perceptual
                guard let scaler = descriptor.makeSpatialScaler(device: device) else { throw fault }
                spatialScaler = scaler
            } else {
                spatialScaler = nil
            }

            func texture(_ format: MTLPixelFormat, _ width: Int, _ height: Int, _ usage: MTLTextureUsage)
                throws(DrawFault) -> MTLTexture {
                let descriptor = MTLTextureDescriptor.texture2DDescriptor(
                    pixelFormat: format, width: width, height: height, mipmapped: false)
                descriptor.usage = usage
                descriptor.storageMode = .private
                guard let made = device.makeTexture(descriptor: descriptor) else { throw fault }
                return made
            }
            // Some passes write through render encoders, the scaler through its own.
            let drawn: MTLTextureUsage = [.renderTarget, .shaderRead, .shaderWrite]
            // Depth is sampled by the fog, ambient occlusion and temporal passes.
            let depthUsage: MTLTextureUsage = [.renderTarget, .shaderRead]
            let half = ContentArea(width: width, height: height).half
            self.width = width
            self.height = height
            sceneColor = try texture(color, width, height, drawn)
            sceneDepth = try texture(depth, width, height, depthUsage)
            stagDepth = try texture(depth, width, height, depthUsage)
            stagCover = try texture(SwordArtRenderer.coverFormat, width, height, [.renderTarget, .shaderRead])
            fog = try texture(color, width, height, drawn)
            ambientOcclusion = try texture(color, width, height, drawn)
            godRays = try texture(color, width, height, drawn)
            bloomComposite = try texture(color, width, height, drawn)
            finalComposite = try texture(color, width, height, drawn)
            taaHistory = try texture(color, width, height, drawn)
            taaOutput = try texture(color, width, height, drawn)
            antialiased = try texture(color, width, height, drawn.union(spatialScaler?.colorTextureUsage ?? []))
            occlusion = try texture(color, half.width, half.height, drawn)
            bloomExtract = try texture(color, half.width, half.height, drawn)
            bloomBlurA = try texture(color, half.width, half.height, drawn)
            bloomBlurB = try texture(color, half.width, half.height, drawn)
            upscaled = try texture(color, width, height, drawn.union(spatialScaler?.outputTextureUsage ?? []))
            shadowMap = try texture(depth, 1024, 1024, depthUsage)
        }
    }
}
