import MetalKit
import GameKernel
import simd
import QuartzCore
import MetalFX
#if os(macOS)
import AppKit
#endif

/// Metal 渲染器: pipelines, render targets and the passes that draw one `WorldFrame`.
final class MetalRenderer {
    /// Full-resolution input to the final pass, after any dynamic upscaling.
    /// Kept in the same order as FxaaUniformsPP in Shaders.metal.
    struct EdgeFilter {
        let invResolution: SIMD2<Float>
        let edgeThreshold: Float = 0.125
        let edgeThresholdMin: Float = 0.0625
        let subpix: Float = 0.75

        init(input: MTLTexture) {
            invResolution = SIMD2(1 / Float(input.width), 1 / Float(input.height))
        }
    }

    private let device: MTLDevice
    private let commandQueue: MTLCommandQueue
    private let depthPixelFormat: MTLPixelFormat
    private let sampleCount: Int
    private let drawablePixelFormat: MTLPixelFormat
    private let internalColorPixelFormat: MTLPixelFormat
    
    // 渲染管线
    private var spritePipelineState: MTLRenderPipelineState?
    private var spriteAdditivePipelineState: MTLRenderPipelineState?
    private var fogPipelineState: MTLRenderPipelineState?
    private var fogOverlayPipelineState: MTLRenderPipelineState?
    private var vignettePipelineState: MTLRenderPipelineState?
    private var fogCompositePipelineStatePP: MTLRenderPipelineState?
    private var worldDepthFogPipelineState: MTLRenderPipelineState?
    private var ssaoCompositePipelineStatePP: MTLRenderPipelineState?
    private var taaResolvePipelineStatePP: MTLRenderPipelineState?
    private var godRaysPipelineStatePP: MTLRenderPipelineState?
    private var godRaysOcclusionPipelineStatePP: MTLRenderPipelineState?
    private var occlusionExtractPipelineStatePP: MTLRenderPipelineState?
    private var vignettePipelineStatePP: MTLRenderPipelineState?
    private var fxaaPipelineStatePP: MTLRenderPipelineState?
    private var copyPipelineStatePP: MTLRenderPipelineState?
    private var overlayBasePipelineState: MTLRenderPipelineState?
    private var bloomExtractPipelineState: MTLRenderPipelineState?
    private var bloomBlurPipelineState: MTLRenderPipelineState?
    private var bloomCompositePipelineState: MTLRenderPipelineState?
    private var packParticlePipelineState: MTLRenderPipelineState?
    private var packParticleUpdateComputePipelineState: MTLComputePipelineState?
    
    // 3D 角色渲染管线
    private var skinPipelineState: MTLRenderPipelineState?
    private var hairPipelineState: MTLRenderPipelineState?
    private var authoredCharacterPipelineState: MTLRenderPipelineState?
    private var shadowDepthPipelineAuthored: MTLRenderPipelineState?
    private var clothPipelineState: MTLRenderPipelineState?
    private var ornamentPipelineState: MTLRenderPipelineState?
    private var shadowPipelineState3D: MTLRenderPipelineState?
    private var shadowDepthPipelineSkin: MTLRenderPipelineState?
    private var shadowDepthPipelineHair: MTLRenderPipelineState?
    private var shadowDepthPipelineCloth: MTLRenderPipelineState?
    private var simple3DPipelineState: MTLRenderPipelineState?
    private var textured3DPipelineState: MTLRenderPipelineState?
    private var simple3DSamplerState: MTLSamplerState?
    
    // 深度状态
    private var depthStencilState: MTLDepthStencilState?
    private var depthStencilReadOnlyState: MTLDepthStencilState?
    
    // 渲染组件
    private var spriteBatch: SpriteBatch?
    private let textureManager: TextureManager

    // 2D 粒子系统（用于 pack/parallax 模式的粒子层）
    private var particleSystem: ParticleSystem?
    
    // 视口大小: the part of the targets the current frame is drawn into, in pixels.
    private var renderViewportSize: CGSize = .zero

    /// The targets frames are drawn through, made for the latest drawable's size; nil before the first frame, and
    /// while targets for a new size could not be made.
    private(set) var targets: RenderTargets?
    /// The part of the TAA history the previous frame left in it; nil while it holds no frame of the current targets,
    /// as while TAA is off. A frame drawn at another scale finds it holding none of its own size, and starts the
    /// history again.
    private var historyContent: ContentArea?

    // 3D LUTs (stylized looks)
    private var colorLUTIdentity3D: MTLTexture?
    private var colorLUT3DByMode: [RenderState.ColorLUTMode: MTLTexture] = [:]

    // Simple quad for grounding shadow (triangle strip)
    private var shadowQuadVertexBuffer: MTLBuffer?
    private var unitCylinderVertexBuffer: MTLBuffer?
    private var groundPlaneVertexBuffer: MTLBuffer?
    private var trainingRingVertexBuffer: MTLBuffer?
    private var unitCylinderVertexCount: Int = 0


    private(set) var swordArt: SwordArtRenderer?
    private var trainingCourt: Result<CangyunRuntimeScene, DrawFault>?
    private var arenaWolf: ArenaWolfRenderer?

    // Pack particle point buffers (≤3 draw calls)
    private var packParticleBufferDust: MTLBuffer?
    private var packParticleBufferLight: MTLBuffer?
    private var packParticleBufferSpirit: MTLBuffer?
    private var packParticleCap: Int = 0
    private var packParticleCountDust: Int = 0
    private var packParticleCountLight: Int = 0
    private var packParticleCountSpirit: Int = 0
    private var frameIndex: UInt32 = 0

    private struct PackParticleGPU {
        var position01: SIMD2<Float>
        var velocity: SIMD2<Float>
        var color: SIMD4<Float>
        var size: Float
        var life: Float
        var maxLife: Float
        var seed: UInt32
        var _pad: UInt32 = 0
    }
    
    private struct CharacterDraw {
        let renderer: Character3DRenderer
        let pipeline: MTLRenderPipelineState
        let pass: Character3DRenderer.RenderPass
    }

    init(device: MTLDevice, pixelFormat: MTLPixelFormat, depthPixelFormat: MTLPixelFormat, sampleCount: Int = 1) {
        precondition(depthPixelFormat != .invalid, "the world is drawn with depth")
        self.device = device
        self.commandQueue = device.makeCommandQueue()!
        self.depthPixelFormat = depthPixelFormat
        self.sampleCount = sampleCount
        self.drawablePixelFormat = pixelFormat
        self.internalColorPixelFormat = MetalRenderer.chooseInternalColorPixelFormat(device: device, fallback: pixelFormat)
        
        // 初始化组件
        self.spriteBatch = SpriteBatch(device: device)
        self.textureManager = TextureManager(device: device)
        
        // 创建渲染管线
        setupPipelines(internalPixelFormat: internalColorPixelFormat, drawablePixelFormat: drawablePixelFormat)
        setup3DPipelines(pixelFormat: internalColorPixelFormat)
        setupDepthStencilState()
    }
    
    private func bundledCourt() throws(DrawFault) -> CangyunRuntimeScene {
        if let trainingCourt { return try trainingCourt.get() }
        let result: Result<CangyunRuntimeScene, DrawFault>
        do { result = .success(try .trainingCourt(device: device, colorFormat: internalColorPixelFormat)) }
        catch { result = .failure(.scenery(error.localizedDescription)) }
        trainingCourt = result
        return try result.get()
    }

    static func chooseInternalColorPixelFormat(device: MTLDevice, fallback: MTLPixelFormat) -> MTLPixelFormat {
        // Prefer float16 render targets for "pseudo HDR" headroom (bloom/highlights),
        // but gracefully fall back if the device can't create a renderable rgba16Float texture.
        let preferred: MTLPixelFormat = .rgba16Float
        let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: preferred, width: 8, height: 8, mipmapped: false)
        desc.usage = [.renderTarget, .shaderRead, .shaderWrite]
        desc.storageMode = .private
        return device.makeTexture(descriptor: desc) != nil ? preferred : fallback
    }

    private func setupPipelines(internalPixelFormat: MTLPixelFormat, drawablePixelFormat: MTLPixelFormat) {
        guard let library = MetalLibraryLoader.loadLibrary(device: device) else {
            print("[MetalRenderer] Failed to create Metal library")
            return
        }
        
        // Sprite 管线
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "spriteVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "spriteFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = SpriteVertex.vertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            spritePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create sprite pipeline: \(error)")
        }
        
        // Sprite 加法混合管线（用于灵气丝带/粒子）
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "spriteVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "spriteFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .one
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .one
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .one
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = SpriteVertex.vertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            spriteAdditivePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create sprite additive pipeline: \(error)")
        }

        // Fog Overlay 管线（噪声 + depth mask 的雾叠加）
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertex")
            descriptor.fragmentFunction = library.makeFunction(name: "fogOverlayFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount

            fogOverlayPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create fog overlay pipeline: \(error)")
        }

        // Post-process pipelines (fullscreenQuadVertexShader3D)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "fogCompositeFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            fogCompositePipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
            descriptor.fragmentFunction = library.makeFunction(name: "worldDepthFogFragmentShader")
            worldDepthFogPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create fog composite PP pipeline: \(error)")
        }

        // SSAO composite (depth-only) – cheap grounding for 3D paths
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "ssaoCompositeFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            ssaoCompositePipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create SSAO PP pipeline: \(error)")
        }

        // TAA-lite resolve (history accumulation)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "taaResolveFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            taaResolvePipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create TAA resolve PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "godRaysSimpleFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            godRaysPipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create god rays PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "godRaysFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            godRaysOcclusionPipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create god rays occlusion PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "occlusionExtractFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            occlusionExtractPipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create occlusion extract PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "vignetteFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            vignettePipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create vignette PP pipeline: \(error)")
        }

        // FXAA (PP) – last-pass AA (cheap, big visual win)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "fxaaFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = drawablePixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            fxaaPipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create FXAA PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "copyFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            copyPipelineStatePP = try device.makeRenderPipelineState(descriptor: descriptor)
            // The overlay pass carries the scene's depth, so the copy that lays its base is built for that pass.
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            overlayBasePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create copy PP pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "bloomExtractFragmentShaderPP")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            bloomExtractPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create bloom extract pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "bloomBlurFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            bloomBlurPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create bloom blur pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "fullscreenQuadVertexShader3D")
            descriptor.fragmentFunction = library.makeFunction(name: "bloomCompositeFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = sampleCount
            bloomCompositePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create bloom composite pipeline: \(error)")
        }

        // Pack particle point-sprite pipeline
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "packParticleVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "packParticleFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = internalPixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .one
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .one
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .one
            // Match render pass depth attachment when 3D character path is active
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.rasterSampleCount = sampleCount
            packParticlePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create pack particle pipeline: \(error)")
        }

        // Pack particle compute update pipeline
        do {
            if let fn = library.makeFunction(name: "packParticleUpdateKernel") {
                packParticleUpdateComputePipelineState = try device.makeComputePipelineState(function: fn)
            } else {
                print("[MetalRenderer] packParticleUpdateKernel not found in library")
            }
        } catch {
            print("[MetalRenderer] Failed to create pack particle compute pipeline: \(error)")
        }
    }

    /// The targets for a drawable `width` × `height` pixels large, made anew only when that size changes. Those for
    /// the old size are let go of first, so that both sets are never held at once, and the TAA history starts again.
    @MainActor
    private func prepareTargets(width: Int, height: Int) throws(DrawFault) -> RenderTargets {
        if let targets, targets.width == width, targets.height == height { return targets }
        targets = nil
        historyContent = nil
        let made = try RenderTargets(device: device, width: width, height: height, color: internalColorPixelFormat,
                                     depth: depthPixelFormat)
        targets = made
        PerformanceMonitor.shared.showUpscaler(made.spatialScaler == nil ? "copy" : "MetalFX")
        return made
    }

    /// 设置 3D 角色渲染管线
    private func setup3DPipelines(pixelFormat: MTLPixelFormat) {
        guard let library = MetalLibraryLoader.loadLibrary(device: device) else {
            print("[MetalRenderer] Failed to create Metal library for 3D pipelines")
            return
        }
        
        // 检查 3D 着色器函数是否存在
        let skinVertex = library.makeFunction(name: "skinVertexShader")
        let skinFragment = library.makeFunction(name: "skinFragmentShader")
        print("[MetalRenderer] skinVertexShader: \(skinVertex != nil ? "found" : "NOT FOUND")")
        print("[MetalRenderer] skinFragmentShader: \(skinFragment != nil ? "found" : "NOT FOUND")")
        
        // 如果着色器不存在，跳过 3D 管线创建
        guard skinVertex != nil && skinFragment != nil else {
            print("[MetalRenderer] 3D shaders not found in default library, skipping 3D pipeline setup")
            return
        }
        
        // 3D vertex descriptors must come from the Swift vertex structs.
        // SIMD3 is 16-byte aligned in Swift; hand-written 12-byte offsets corrupt
        // normals, UVs and bone data as soon as meshes get dense.
        let characterVertexDescriptor = CharacterVertex.vertexDescriptor

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "authoredCharacterVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "authoredCharacterFragmentShader")
            descriptor.vertexDescriptor = characterVertexDescriptor
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.rasterSampleCount = sampleCount
            CharacterSurfaceMaterial.configureCoverage(descriptor.colorAttachments[0])
            authoredCharacterPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            descriptor.fragmentFunction = library.makeFunction(name: "authoredCharacterDepthCoverage")
            descriptor.colorAttachments[0].isBlendingEnabled = false
            descriptor.colorAttachments[0].pixelFormat = .invalid
            descriptor.rasterSampleCount = 1
            shadowDepthPipelineAuthored = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Authored character pipeline failed: \(error)")
        }
        
        // 皮肤管线
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = skinVertex
            descriptor.fragmentFunction = skinFragment
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = characterVertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            skinPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create skin pipeline: \(error)")
        }
        
        let hairVertexDescriptor = HairVertex.vertexDescriptor
        
        // 头发管线
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "hairVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "hairFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = hairVertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            hairPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create hair pipeline: \(error)")
        }
        
        let clothVertexDescriptor = ClothVertex.vertexDescriptor
        
        // 衣物管线
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "clothVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "clothFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = clothVertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            clothPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create cloth pipeline: \(error)")
        }
        
        // 饰品管线 (使用角色顶点描述符)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "skinVertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "ornamentFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = characterVertexDescriptor
            descriptor.rasterSampleCount = sampleCount
            
            ornamentPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create ornament pipeline: \(error)")
        }

        // Shadow depth-only pipelines (for shadow map pass)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "skinVertexShader")
            descriptor.fragmentFunction = nil
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = characterVertexDescriptor
            descriptor.rasterSampleCount = 1
            shadowDepthPipelineSkin = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create shadow depth pipeline (skin): \(error)")
        }
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "hairVertexShader")
            descriptor.fragmentFunction = nil
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = hairVertexDescriptor
            descriptor.rasterSampleCount = 1
            shadowDepthPipelineHair = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create shadow depth pipeline (hair): \(error)")
        }
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "clothVertexShader")
            descriptor.fragmentFunction = nil
            descriptor.depthAttachmentPixelFormat = depthPixelFormat
            descriptor.vertexDescriptor = clothVertexDescriptor
            descriptor.rasterSampleCount = 1
            shadowDepthPipelineCloth = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create shadow depth pipeline (cloth): \(error)")
        }

        // Grounding shadow pipeline (simple transparent radial)
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "vertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "characterGroundShadowFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat

            // Vertex layout matching `VertexIn` in Shaders.metal
            descriptor.vertexDescriptor = WorldMeshVertex.descriptor
            descriptor.rasterSampleCount = sampleCount

            shadowPipelineState3D = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create character shadow pipeline: \(error)")
        }

        // Allocate a reusable quad vertex buffer for the shadow (triangle strip)
        struct SimpleVertex {
            var position: SIMD3<Float>
            var texCoord: SIMD2<Float>
            var color: SIMD4<Float>
        }
        if shadowQuadVertexBuffer == nil {
            // Wider than tall (elliptical shadow under feet)
            let verts: [SimpleVertex] = [
                .init(position: SIMD3<Float>(-4.0, 0.0, -3.0), texCoord: SIMD2<Float>(0.0, 1.0), color: SIMD4<Float>(1, 1, 1, 1)),
                .init(position: SIMD3<Float>( 4.0, 0.0, -3.0), texCoord: SIMD2<Float>(1.0, 1.0), color: SIMD4<Float>(1, 1, 1, 1)),
                .init(position: SIMD3<Float>(-4.0, 0.0,  3.0), texCoord: SIMD2<Float>(0.0, 0.0), color: SIMD4<Float>(1, 1, 1, 1)),
                .init(position: SIMD3<Float>( 4.0, 0.0,  3.0), texCoord: SIMD2<Float>(1.0, 0.0), color: SIMD4<Float>(1, 1, 1, 1))
            ]
            shadowQuadVertexBuffer = device.makeBuffer(
                bytes: verts,
                length: verts.count * MemoryLayout<SimpleVertex>.stride,
                options: .storageModeShared
            )
        }

        // Simple world-space mesh pipeline for the playable arena, targets, and enemy.
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "vertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "simple3DFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat

            descriptor.vertexDescriptor = WorldMeshVertex.descriptor
            descriptor.rasterSampleCount = sampleCount

            simple3DPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create simple 3D world pipeline: \(error)")
        }

        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = library.makeFunction(name: "vertexShader")
            descriptor.fragmentFunction = library.makeFunction(name: "textured3DFragmentShader")
            descriptor.colorAttachments[0].pixelFormat = pixelFormat
            descriptor.colorAttachments[0].isBlendingEnabled = true
            descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
            descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
            descriptor.colorAttachments[0].sourceAlphaBlendFactor = .one
            descriptor.colorAttachments[0].destinationAlphaBlendFactor = .oneMinusSourceAlpha
            descriptor.depthAttachmentPixelFormat = depthPixelFormat

            descriptor.vertexDescriptor = WorldMeshVertex.descriptor
            descriptor.rasterSampleCount = sampleCount

            textured3DPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[MetalRenderer] Failed to create textured 3D world pipeline: \(error)")
        }

        let samplerDesc = MTLSamplerDescriptor()
        samplerDesc.minFilter = .linear
        samplerDesc.magFilter = .linear
        samplerDesc.mipFilter = .notMipmapped
        samplerDesc.sAddressMode = .clampToEdge
        samplerDesc.tAddressMode = .clampToEdge
        simple3DSamplerState = device.makeSamplerState(descriptor: samplerDesc)
        setupSimple3DGeometry()
    }

    private typealias Simple3DVertex = WorldMeshVertex

    private func setupSimple3DGeometry() {
        func makeBuffer(_ vertices: [Simple3DVertex]) -> MTLBuffer? {
            device.makeBuffer(
                bytes: vertices,
                length: vertices.count * MemoryLayout<Simple3DVertex>.stride,
                options: .storageModeShared
            )
        }

        func v(_ x: Float, _ y: Float, _ z: Float, _ shade: Float) -> Simple3DVertex {
            Simple3DVertex(
                position: SIMD3<Float>(x, y, z),
                texCoord: .zero,
                color: SIMD4<Float>(shade, shade, shade, 1)
            )
        }

        let lightDir = simd_normalize(SIMD3<Float>(-0.35, 0.85, 0.45))
        func lit(_ normal: SIMD3<Float>, floor: Float = 0.54) -> Float {
            let diffuse = max(0, simd_dot(simd_normalize(normal), lightDir))
            return min(1.12, floor + diffuse * (1.08 - floor))
        }

        func sv(_ position: SIMD3<Float>, _ normal: SIMD3<Float>, floor: Float = 0.54) -> Simple3DVertex {
            let shade = lit(normal, floor: floor)
            return Simple3DVertex(position: position, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1))
        }

        if unitCylinderVertexBuffer == nil {
            var vertices: [Simple3DVertex] = []
            let segments = 28
            let radius: Float = 0.5
            let y0: Float = -0.5
            let y1: Float = 0.5
            for i in 0..<segments {
                let a0 = Float(i) / Float(segments) * .pi * 2
                let a1 = Float(i + 1) / Float(segments) * .pi * 2
                let n0 = SIMD3<Float>(cos(a0), 0, sin(a0))
                let n1 = SIMD3<Float>(cos(a1), 0, sin(a1))
                let p0 = SIMD3<Float>(n0.x * radius, y0, n0.z * radius)
                let p1 = SIMD3<Float>(n1.x * radius, y0, n1.z * radius)
                let p2 = SIMD3<Float>(n1.x * radius, y1, n1.z * radius)
                let p3 = SIMD3<Float>(n0.x * radius, y1, n0.z * radius)

                vertices.append(sv(p0, n0, floor: 0.50))
                vertices.append(sv(p1, n1, floor: 0.50))
                vertices.append(sv(p2, n1, floor: 0.50))
                vertices.append(sv(p0, n0, floor: 0.50))
                vertices.append(sv(p2, n1, floor: 0.50))
                vertices.append(sv(p3, n0, floor: 0.50))

                let topCenter = SIMD3<Float>(0, y1, 0)
                vertices.append(sv(topCenter, SIMD3<Float>(0, 1, 0), floor: 0.72))
                vertices.append(sv(p3, SIMD3<Float>(0, 1, 0), floor: 0.72))
                vertices.append(sv(p2, SIMD3<Float>(0, 1, 0), floor: 0.72))

                let bottomCenter = SIMD3<Float>(0, y0, 0)
                vertices.append(sv(bottomCenter, SIMD3<Float>(0, -1, 0), floor: 0.42))
                vertices.append(sv(p1, SIMD3<Float>(0, -1, 0), floor: 0.42))
                vertices.append(sv(p0, SIMD3<Float>(0, -1, 0), floor: 0.42))
            }
            unitCylinderVertexCount = vertices.count
            unitCylinderVertexBuffer = makeBuffer(vertices)
        }

        if groundPlaneVertexBuffer == nil {
            let s: Float = 1
            groundPlaneVertexBuffer = makeBuffer([
                v(-s, 0, -s, 0.76), v( s, 0, -s, 0.82), v( s, 0,  s, 1.02),
                v(-s, 0, -s, 0.76), v( s, 0,  s, 1.02), v(-s, 0,  s, 0.86)
            ])
        }

        if trainingRingVertexBuffer == nil {
            var vertices: [Simple3DVertex] = []
            let segments = 96
            let inner: Float = 0.976
            let outer: Float = 1.0
            for i in 0..<segments {
                let a0 = Float(i) / Float(segments) * .pi * 2
                let a1 = Float(i + 1) / Float(segments) * .pi * 2
                let p0 = SIMD3<Float>(cos(a0) * inner, 0, sin(a0) * inner)
                let p1 = SIMD3<Float>(cos(a0) * outer, 0, sin(a0) * outer)
                let p2 = SIMD3<Float>(cos(a1) * outer, 0, sin(a1) * outer)
                let p3 = SIMD3<Float>(cos(a1) * inner, 0, sin(a1) * inner)
                let shade = 0.78 + 0.18 * abs(sin(a0 * 3))
                vertices.append(Simple3DVertex(position: p0, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
                vertices.append(Simple3DVertex(position: p1, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
                vertices.append(Simple3DVertex(position: p2, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
                vertices.append(Simple3DVertex(position: p0, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
                vertices.append(Simple3DVertex(position: p2, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
                vertices.append(Simple3DVertex(position: p3, texCoord: .zero, color: SIMD4<Float>(shade, shade, shade, 1)))
            }
            trainingRingVertexBuffer = makeBuffer(vertices)
        }
    }

    private func makeLiQingranReferenceReliefVertices() -> [Simple3DVertex] {
        var vertices: [Simple3DVertex] = []

        func appendLayer(
            topLeft: SIMD3<Float>,
            topRight: SIMD3<Float>,
            bottomLeft: SIMD3<Float>,
            bottomRight: SIMD3<Float>,
            uvRect: SIMD4<Float>,
            rows: Int,
            cols: Int,
            foldAmplitude: Float,
            shadeFloor: Float
        ) {
            WorldMeshBuilder.appendTexturedPanel(
                to: &vertices,
                topLeft: topLeft,
                topRight: topRight,
                bottomLeft: bottomLeft,
                bottomRight: bottomRight,
                uvRect: uvRect,
                rows: rows,
                cols: cols,
                normalHint: SIMD3<Float>(0, 0, -1),
                foldAmplitude: foldAmplitude,
                foldFrequency: 3.0,
                shadeFloor: shadeFloor,
                tint: SIMD3<Float>(1, 1, 1)
            )
        }

        // Full transparent cutout projection, curved into the local front plane.
        // The aspect ratio matches the reference image, while the alpha matte
        // removes the studio backdrop so this reads as a character skin rather
        // than a rectangular card.
        appendLayer(
            topLeft: SIMD3<Float>(-0.74, 2.13, -0.274),
            topRight: SIMD3<Float>(0.74, 2.13, -0.274),
            bottomLeft: SIMD3<Float>(-0.74, -0.02, -0.248),
            bottomRight: SIMD3<Float>(0.74, -0.02, -0.248),
            uvRect: SIMD4<Float>(0.0, 0.0, 1.0, 1.0),
            rows: 36,
            cols: 24,
            foldAmplitude: 0.018,
            shadeFloor: 0.98
        )

        // A second, shallow front slice reinforces the face, teal sash, flute,
        // and sword regions that define Li Qingran in the provided reference.
        appendLayer(
            topLeft: SIMD3<Float>(-0.54, 1.96, -0.292),
            topRight: SIMD3<Float>(0.54, 1.96, -0.292),
            bottomLeft: SIMD3<Float>(-0.60, 0.70, -0.274),
            bottomRight: SIMD3<Float>(0.60, 0.70, -0.274),
            uvRect: SIMD4<Float>(0.15, 0.07, 0.90, 0.63),
            rows: 18,
            cols: 14,
            foldAmplitude: 0.010,
            shadeFloor: 1.0
        )

        return vertices
    }
    
    /// 设置深度模板状态
    private func setupDepthStencilState() {
        guard depthPixelFormat != .invalid else {
            depthStencilState = nil
            depthStencilReadOnlyState = nil
            return
        }
        let descriptor = MTLDepthStencilDescriptor()
        descriptor.depthCompareFunction = .less
        descriptor.isDepthWriteEnabled = true
        depthStencilState = device.makeDepthStencilState(descriptor: descriptor)

        let ro = MTLDepthStencilDescriptor()
        ro.depthCompareFunction = .lessEqual
        ro.isDepthWriteEnabled = false
        depthStencilReadOnlyState = device.makeDepthStencilState(descriptor: ro)
    }


    /// Commits `buffer` with what `encode` puts into it, whatever `encode` meets: a fault it throws comes back with the
    /// buffer rather than thrown, since the buffer is committed all the same. `completed` runs exactly once, when the
    /// GPU is done with the buffer, with how long the GPU worked on it only when `encode` says the buffer holds a whole
    /// frame, drawn into a drawable, and the GPU finished it without an error; with nil otherwise.
    @MainActor
    static func submit(
        _ buffer: MTLCommandBuffer, completed: @escaping @Sendable (_ gpuSeconds: Double?) -> Void,
        encode: () throws(DrawFault) -> Bool
    ) -> FrameSubmission {
        let submission: FrameSubmission
        let whole: Bool
        do {
            whole = try encode()
            submission = .committed
        } catch {
            whole = false
            submission = .brokenOff(error)
        }
        buffer.addCompletedHandler { buffer in
            completed(whole && buffer.status == .completed ? buffer.gpuEndTime - buffer.gpuStartTime : nil)
        }
        buffer.commit()
        return submission
    }

    /// Draws `frame` for a drawable `outputSize` pixels large, at `scale` of its width and height. The camera and every
    /// moving thing come from the frame; `renderState` supplies the arena, the parallax layers, the effects and the
    /// render settings.
    ///
    /// The frame is drawn into the top left part of the targets that its scale makes of the drawable, and brought up
    /// to the drawable's size at the end. Every pass that reads a target reads that part of it only.
    ///
    /// The drawable is taken from `takeDrawable` once, after everything before the last pass is encoded, so that the
    /// main thread waits for one as briefly as it can. Every command buffer that is made is committed, and `completed`
    /// runs on a thread of Metal's once the GPU has finished with it, with how long the GPU worked on it; or with nil
    /// when the GPU reported an error instead, or when the frame reached no drawable, whose work is not a whole frame's.
    ///
    /// - Parameter scale: From 0.60 to 1.00.
    /// - Returns: What was sent to the GPU; only for a committed buffer does `completed` run. A fault met once the
    ///   buffer exists, such as a pass the cast needs that cannot be made, comes back with it.
    /// - Throws: Before anything is encoded, when the frame's lens cannot make a picture, when the cast or the wolf
    ///   cannot be prepared, or when the targets for the drawable's size cannot be made.
    @MainActor
    func render(
        _ frame: WorldFrame,
        renderState: RenderState,
        outputSize: CGSize,
        scale: Float,
        takeDrawable: () -> CAMetalDrawable?,
        completed: @escaping @Sendable (_ gpuSeconds: Double?) -> Void
    ) throws(DrawFault) -> FrameSubmission {
        let scenery: CangyunRuntimeScene?
        if let road = frame.scene { scenery = road }
        else if renderState.usesBundledTrainingCourt, !renderState.useCangyunScene { scenery = try bundledCourt() }
        else { scenery = nil }
        precondition((ResolutionGovernor.Step.coarsest.scale...1).contains(scale),
                     "a frame is drawn at 0.60 to 1.00 of the drawable")
        let width = max(1, Int(outputSize.width)), height = max(1, Int(outputSize.height))
        let content = ContentArea(width: max(1, Int((Float(width) * scale).rounded())),
                                  height: max(1, Int((Float(height) * scale).rounded())))
        // The 3D world is drawn into the frame's part of the targets, so its lens takes that part's shape.
        let viewProjection: simd_float4x4
        do {
            viewProjection = try frame.viewProjection(aspect: Float(content.width) / Float(content.height))
        } catch {
            throw .camera(error)
        }
        let swordPacket: SwordArtRenderer.Packet?
        // The sword's pipelines are built with the arena's first frame, not mid-cast, so the first cast does not stall
        // the frame it starts on, and a sword that cannot be drawn shows as the arena opens.
        let chapterDuel = frame.scene?.route == .gale || frame.scene?.route == .rainStag
        let swordPlayer = (frame.scene == nil || chapterDuel) && renderState.use3DCharacter
            ? renderState.character3DRenderer?.authoredRigPlayer : nil
        if let bank = swordPlayer?.rig.swordplay, swordArt?.source != bank.sourceSHA256 {
            do {
                swordArt = try SwordArtRenderer(device: device, format: internalColorPixelFormat,
                                                depth: depthPixelFormat, bank: bank)
            } catch { throw .scenery(error.localizedDescription) }
        }
        // Casts cut short keep their effects, lights and darkness under the cast under way while the picture lets go
        // of them.
        let swordMoments: [SwordMoment]
        if chapterDuel, let move = frame.figure.chapterStroke {
            swordMoments = [move]
        } else if frame.scene == nil, renderState.use3DCharacter {
            swordMoments = renderState.swordMomentsShown
        } else {
            swordMoments = []
        }
        if !swordMoments.isEmpty {
            guard let player = swordPlayer, let bank = player.rig.swordplay, let drawing = swordArt,
                  drawing.source == bank.sourceSHA256 else {
                throw .scenery("李清然的剑技动作未载入")
            }
            do {
                let model = createCharacterModelMatrix(figure: frame.figure, metreCoordinates: true)
                swordPacket = try drawing.prepare(moments: swordMoments, player: player, model: model,
                            eye: frame.camera.eye, reduced: frame.reduceMotion,
                            wind: SIMD3(cos(renderState.currentWindDirection), 0, sin(renderState.currentWindDirection)) * renderState.currentWindStrength)
            } catch { throw .scenery(error.localizedDescription) }
        } else { swordPacket = nil }
        let swordLamps = swordPacket?.lights ?? SwordLamps()
        renderState.character3DRenderer?.swordLamps = swordLamps
        let wolfFrame: ArenaWolfRenderer.Frame?
        if frame.scene == nil, renderState.combatEnemy.isAlive {
            do {
                if arenaWolf == nil { arenaWolf = try ArenaWolfRenderer(device:device, format:internalColorPixelFormat) }
                wolfFrame = arenaWolf?.frame(renderState, view:frame, projection:viewProjection)
            } catch { throw .scenery(error.localizedDescription) }
        } else { wolfFrame = nil }
        let targets = try prepareTargets(width: width, height: height)

        guard let commandBuffer = commandQueue.makeCommandBuffer() else {
            return .notCommitted
        }
        // From here on nothing is thrown: the buffer is committed whatever `encode` meets.
        return Self.submit(commandBuffer, completed: completed, encode: encode)

        /// Encodes the frame into the buffer; whether it reached a drawable, which it presents.
        func encode() throws(DrawFault) -> Bool {
            renderViewportSize = CGSize(width: content.width, height: content.height)

            // Encode GPU particle simulation (compute) on the SAME commandBuffer (best practice).
            // Must happen before any render pass that reads particle buffers.
            if scenery == nil, !renderState.useCangyunScene, renderState.parallaxLayers.contains(where: { $0.isParticleLayer }) {
                encodePackParticleSimulationGPU(commandBuffer: commandBuffer, renderState: renderState,
                                                seconds: frame.ambienceSeconds)
            }

            if let wolfFrame, let arenaWolf {
                do { try arenaWolf.shadowPass(commandBuffer, frame:wolfFrame) }
                catch { throw .scenery(error.localizedDescription) }
            }
            let actor: JourneyActor?
            do { actor = try scenery?.movingShadow(on: commandBuffer, for: frame) }
            catch { throw .scenery(error.localizedDescription) }
            let mirror = scenery?.mirror.flatMap {
                $0.visible(in: WalkFrustum(viewProjection), actor: actor, eye: frame.camera.eye) ? $0 : nil
            }
            let interior = mirror.flatMap { $0.interiorFrame(for: frame) }
            let subject = interior ?? frame
            renderState.character3DRenderer?.setScenery(interior?.scene ?? scenery)
            if subject.showsHeroine, renderState.use3DCharacter, let character = renderState.character3DRenderer,
               let depthState = depthStencilState {
                character.modelMatrix = createCharacterModelMatrix(figure: subject.figure,
                                                                   metreCoordinates: character.usesMetreCoordinates)
                let keyPipeline = character.usesAuthoredSurfaces ? shadowDepthPipelineAuthored : shadowDepthPipelineSkin
                if let keyPipeline, character.usesAuthoredSurfaces || (shadowDepthPipelineHair != nil && shadowDepthPipelineCloth != nil) {
                    do {
                        try CharacterKeyShadow.encode(
                            character, on: commandBuffer, texture: targets.shadowMap, depthState: depthState,
                            strength: renderState.shadowStrength, biasMetres: renderState.shadowBias,
                            lens: subject.camera.eye) { group in
                            if character.usesAuthoredSurfaces { return keyPipeline }
                            switch group {
                            case .hair: return self.shadowDepthPipelineHair
                            case .innerRobe, .outerRobe: return self.shadowDepthPipelineCloth
                            default: return keyPipeline
                            }
                        }
                    } catch { throw .scenery(error.localizedDescription) }
                } else {
                    character.shadowMapTexture = nil
                    character.shadowUniforms.strength = 0
                }
            }

            let water: RiverReflection.Pass
            if let scenery, let river = scenery.river {
                // A shallow film can reflect both the traveller's native
                // armature and the moving cast. The shadow map must already
                // belong to this frame when the second camera sees her.
                let figure = river.reflectsHeroine && frame.showsHeroine && renderState.use3DCharacter
                    ? try characterDraw(in: renderState, width: river.image.width, height: river.image.height)
                    : nil
                do {
                    water = try river.prepare(on: commandBuffer, scene: scenery, view: viewProjection, frame: frame,
                                              actor: actor, character: figure?.renderer) { encoder, projection, eye, light in
                        guard let figure else { return }
                        render3DCharacter(encoder: encoder, character: figure, viewProjection: projection,
                                          frame: frame, localLight: light, reflectedEye: eye)
                    }
                } catch { throw .scenery(error.localizedDescription) }
            } else {
                water = .off
            }

            if let mirror {
                switch mirror.source {
                case .handset(let lens):
                    guard let actor, let scenery else { throw .scenery("直播场景缺少人物动作") }
                    let view: SceneCapture
                    do { view = try lens.view(pose: actor.pose[lens.track]) }
                    catch { throw .camera(error) }
                    try encodeLocalView(mirror, view: view, frame: frame, scene: scenery,
                                        actor: actor, buffer: commandBuffer)
                case .wrist(let lens):
                    guard let scenery, let actor, actor.pose.indices.contains(lens.track),
                          let view = lens.view(from: frame.camera.eye, pose: actor.pose[lens.track]) else {
                        throw .scenery("阳魂镜缺少手腕姿态或有效视点")
                    }
                    try encodeLocalView(mirror, view: view, frame: frame, scene: scenery,
                                        actor: actor, buffer: commandBuffer)
                case .bronze(let lens):
                    guard let scenery, let view = lens.view(from: frame.camera.eye) else {
                        throw .scenery("妆镜缺少房间或有效视点")
                    }
                    try encodeLocalView(mirror, view: view, frame: frame, scene: scenery,
                                        actor: actor, buffer: commandBuffer)
                case .room, .portrait:
                    guard let interior else { throw .scenery("镜中场景缺少观察视点") }
                    try encodeMirror(mirror, frame: interior, state: renderState, buffer: commandBuffer)
                }
            }

            // Pass 1: render the scene into the frame's part of the scene targets
            guard let sceneEncoder = commandBuffer.makeRenderCommandEncoder(descriptor: {
                      let d = renderPass(to: targets.sceneColor, area: content, clear: true)
                      d.colorAttachments[0].clearColor = scenery == nil
                          ? MTLClearColor(red: 0.05, green: 0.05, blue: 0.1, alpha: 1.0)
                          : MTLClearColor(red: 0.51, green: 0.57, blue: 0.60, alpha: 1.0)
                      d.depthAttachment.texture = targets.sceneDepth
                      d.depthAttachment.loadAction = .clear
                      d.depthAttachment.storeAction = .store
                      d.depthAttachment.clearDepth = 1.0
                      return d
                  }()) else {
                return false
            }

            sceneEncoder.setViewport(content.viewport)

            // 创建统一变量（用于 2D sprite render）
            let uniforms = SpriteUniforms(
                projectionMatrix: SpriteUniforms.orthographicProjection(
                    width: Float(renderViewportSize.width),
                    height: Float(renderViewportSize.height)
                ),
                cameraOffset: SIMD2<Float>(
                    Float(renderState.cameraState.shakeOffset.x) / 1000.0,
                    Float(renderState.cameraState.shakeOffset.y) / 1000.0
                ),
                cameraZoom: Float(renderState.cameraState.zoomPermille) / 1000.0,
                time: Float(frame.ambienceTime)
            )

            // Render order into sceneTex:
            // Scene/Parallax → Particles → Character → VFX
            var localLight = JourneyLighting.Uniforms()
            if let scenery {
                localLight = scenery.encode(sceneEncoder, viewProjection: viewProjection, eye: frame.camera.eye,
                               time: frame.reduceMotion ? 0 : Float(frame.ambienceTime),
                               event: frame.performance?.phase(reduceMotion: frame.reduceMotion), actor: actor,
                               water: water, character: frame.showsHeroine ? renderState.character3DRenderer : nil,
                               horizonOrigin: frame.scene == nil ? frame.figure.position : nil,
                               dummyPosition: renderState.combatDummy.isAlive ? renderState.combatDummy.position : nil, swordLamps: swordLamps)
            } else if renderState.useCangyunScene, let sceneRenderer = renderState.cangyunSceneRenderer {
                sceneRenderer.render(encoder: sceneEncoder, viewportSize: outputSize)
            } else {
                renderParallaxLayers(encoder: sceneEncoder, renderState: renderState, uniforms: uniforms)
            }
            renderSimple3DWorld(encoder: sceneEncoder, renderState: renderState, viewProjection: viewProjection, frame: frame, hasGround: scenery != nil,
                                hasAuthoredDummy: scenery?.hasTrainingDummy == true)
            if let wolfFrame, let arenaWolf { arenaWolf.encode(sceneEncoder, frame:wolfFrame, swordLamps:swordLamps) }
            // Character/VFX are composited AFTER postprocess (see applyPostProcess) so bloom/godrays don't blow them out.

            sceneEncoder.endEncoding()

            // Post-process chain (fog -> god rays -> bloom -> vignette) to drawable
            guard let drawable = try applyPostProcess(commandBuffer: commandBuffer, takeDrawable: takeDrawable,
                                                      renderState: renderState, viewProjection: viewProjection,
                                                      frame: frame, targets: targets, content: content,
                                                      swordPacket: swordPacket, localLight: localLight) else { return false }
            commandBuffer.present(drawable)
            return true
        }
    }

    /// Encodes the post-process chain over the frame's `content` of `targets`, ending in the drawable `takeDrawable`
    /// gives. Returns the drawable it drew into, or nil when it had none to draw into.
    @MainActor
    private func applyPostProcess(
        commandBuffer: MTLCommandBuffer,
        takeDrawable: () -> CAMetalDrawable?,
        renderState: RenderState,
        viewProjection: simd_float4x4,
        frame: WorldFrame,
        targets: RenderTargets,
        content: ContentArea,
        swordPacket: SwordArtRenderer.Packet?,
        localLight: JourneyLighting.Uniforms
    ) throws(DrawFault) -> CAMetalDrawable? {
        let half = content.half
        let whole = ContentArea(width: targets.width, height: targets.height)
        let sceneTex = targets.sceneColor, depthTex = targets.sceneDepth
        let fogTex = targets.fog, aoTex = targets.ambientOcclusion, godTex = targets.godRays, occTex = targets.occlusion
        let bloomExtractTex = targets.bloomExtract, bloomA = targets.bloomBlurA, bloomB = targets.bloomBlurB
        let bloomCompositeTex = targets.bloomComposite, finalTex = targets.finalComposite
        let aaTex = targets.antialiased, upTex = targets.upscaled

        let samplerDesc = MTLSamplerDescriptor()
        samplerDesc.minFilter = .linear
        samplerDesc.magFilter = .linear
        samplerDesc.sAddressMode = .clampToEdge
        samplerDesc.tAddressMode = .clampToEdge
        samplerDesc.rAddressMode = .clampToEdge
        let sampler = device.makeSamplerState(descriptor: samplerDesc)

        /// Tells the pass's shader, at fragment buffer `index`, where the picture lies in `texture`, which holds it in
        /// its top left `area`.
        func setPicture(_ enc: MTLRenderCommandEncoder, in texture: MTLTexture, _ area: ContentArea, index: Int) {
            var rect = ContentRect(texture: texture, area: area)
            enc.setFragmentBytes(&rect, length: MemoryLayout<ContentRect>.stride, index: index)
        }

        // Metal shader uniform layouts
        struct GodRayUniformsMetal {
            var lightPosition: SIMD2<Float>
            var intensityPermille: Float
            var samples: Int32
            var decay: Float
            var density: Float
            var weight: Float
            var exposure: Float
        }
        struct VignetteUniformsMetal {
            var intensityPermille: Float
            var radius: Float
            var softness: Float
            var glowIntensityPermille: Float
            var glowColor: SIMD4<Float>
            var exposure: Float
            var contrast: Float
            var saturation: Float
            var tonemapMode: UInt32
            var temperature: Float
            var tint: Float
            var lutStrength: Float
            var _pad0: Float = 0
        }
        struct FogCompositeUniformsMetal {
            var densityPermille: Float
            var fogColor: SIMD3<Float>
            var noiseOffset: SIMD2<Float>
            var depthStart: Float
            var depthEnd: Float
            var noiseScale: Float
            var fogMultiplier: Float
        }

        let mistBank: UInt32 = frame.scene?.daylight.region?.mistBank == nil ? 0 : 1
        // Pass 2: Fog composite
        if frame.scene != nil || (renderState.usesBundledTrainingCourt && !renderState.useCangyunScene),
           let pso = worldDepthFogPipelineState,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: fogTex, area: content, clear: false)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(sceneTex, index: 0)
            enc.setFragmentTexture(depthTex, index: 1)
            enc.setFragmentSamplerState(sampler, index: 0)
            var fog = WorldDepthFogUniforms(pingxi: frame.scene?.route == .pingxi)
            if let site = frame.scene?.daylight.region {
                fog.colorAndDensity = SIMD4(site.air, site.extinction * 0.12)
                fog.depthRange.w = 0.22
            }
            fog.mistBank = mistBank
            fog.depthRange.x = frame.projection.near
            fog.depthRange.y = frame.projection.far
            enc.setFragmentBytes(&fog, length: MemoryLayout<WorldDepthFogUniforms>.stride, index: 0)
            setPicture(enc, in: sceneTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        } else if let pso = fogCompositePipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: fogTex, area: content, clear: false)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(sceneTex, index: 0)
            // Strict: fog textures must exist (pack or procedural). Never allow placeholder.
            guard let noise = (renderState.scenePackFogNoiseTexture ?? textureManager.getProceduralTexture(fileName: "fog_noise.png")) else {
                fatalError("[MetalRenderer] Missing fog noise texture (no pack, no procedural)")
            }
            guard let mask = (renderState.scenePackFogDepthMaskTexture ?? textureManager.getProceduralTexture(fileName: "depth_mask.png")) else {
                fatalError("[MetalRenderer] Missing fog depth mask texture (no pack, no procedural)")
            }
            enc.setFragmentTexture(noise, index: 1)
            enc.setFragmentTexture(mask, index: 2)
            enc.setFragmentSamplerState(sampler, index: 0)

            let fog = renderState.fogState
            let noiseOffset = renderState.fogNoiseOffset
            var u = FogCompositeUniformsMetal(
                densityPermille: Float(fog.densityPermille),
                fogColor: SIMD3<Float>(Float(fog.colorR)/1000, Float(fog.colorG)/1000, Float(fog.colorB)/1000),
                noiseOffset: SIMD2<Float>(Float(noiseOffset.x)/1000, Float(noiseOffset.y)/1000),
                depthStart: fog.depthStart,
                depthEnd: fog.depthEnd,
                noiseScale: renderState.fogPP.noiseScale,
                fogMultiplier: renderState.fogPP.multiplier
            )
            enc.setFragmentBytes(&u, length: MemoryLayout<FogCompositeUniformsMetal>.stride, index: 0)
            setPicture(enc, in: sceneTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 2.5: SSAO composite (fogTex + depth -> aoTex). Depth is only meaningful for 3D paths.
        if let pso = ssaoCompositePipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: aoTex, area: content, clear: true)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(fogTex, index: 0)
            enc.setFragmentTexture(depthTex, index: 1)
            enc.setFragmentSamplerState(sampler, index: 0)
            struct SsaoU {
                let invResolution: SIMD2<Float>
                let radiusPx, strength, bias: Float
                let mistBank: UInt32
            }
            let inv = SIMD2<Float>(1.0 / Float(max(1, aoTex.width)), 1.0 / Float(max(1, aoTex.height)))
            let ssaoStrength = renderState.ssaoEnabled ? max(0.0, renderState.ssaoStrength) : 0.0
            var su = SsaoU(
                invResolution: inv,
                radiusPx: max(0.25, renderState.ssaoRadiusPx),
                strength: ssaoStrength,
                bias: max(0.0001, renderState.ssaoBias),
                mistBank: mistBank
            )
            enc.setFragmentBytes(&su, length: MemoryLayout<SsaoU>.stride, index: 0)
            setPicture(enc, in: fogTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 3a: Occlusion extract (half-res) from scene (or fog). Using sceneTex gives crisper mask.
        if let pso = occlusionExtractPipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: occTex, area: half, clear: true)) {
            enc.setViewport(half.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(sceneTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            struct OccU { var threshold: Float; var knee: Float; var intensity: Float; var _pad: Float }
            let occ = renderState.occlusionPP
            var ou = OccU(
                threshold: occ.threshold,
                knee: max(0.0001, occ.knee),
                intensity: occ.enabled ? occ.intensity : 0.0,
                _pad: 0
            )
            enc.setFragmentBytes(&ou, length: MemoryLayout<OccU>.stride, index: 0)
            setPicture(enc, in: sceneTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 3b: God rays (occlusion-based) – use AO-applied scene as the base.
        var rays = frame.godRays
        if frame.scene == nil, renderState.usesBundledTrainingCourt, !renderState.useCangyunScene {
            let sun = viewProjection * SIMD4(WalkDaylight.sun, 0)
            if sun.w > 0 {
                rays.lightPosition01 = SIMD2(0.5 + sun.x/(2*sun.w), 0.5 - sun.y/(2*sun.w))
                rays.enabled = rays.enabled && (0...1).contains(rays.lightPosition01.x) && (0...1).contains(rays.lightPosition01.y)
            } else {
                rays.enabled = false
            }
        }
        if rays.enabled,
           let pso = godRaysOcclusionPipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: godTex, area: content, clear: false)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(aoTex, index: 0)
            enc.setFragmentTexture(occTex, index: 1)
            enc.setFragmentSamplerState(sampler, index: 0)

            var u = GodRayUniformsMetal(
                lightPosition: rays.lightPosition01,
                intensityPermille: Float(rays.intensityPermille),
                samples: rays.samples,
                decay: rays.decay,
                density: rays.density,
                weight: rays.weight,
                exposure: rays.exposure
            )
            enc.setFragmentBytes(&u, length: MemoryLayout<GodRayUniformsMetal>.stride, index: 0)
            setPicture(enc, in: aoTex, content, index: 1)
            setPicture(enc, in: occTex, half, index: 2)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        } else if let copyPSO = copyPipelineStatePP,
                  let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: godTex, area: content, clear: true)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(copyPSO)
            enc.setFragmentTexture(aoTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            setPicture(enc, in: aoTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 4: Bloom extract (half-res)
        if let pso = bloomExtractPipelineState,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: bloomExtractTex, area: half, clear: true)) {
            enc.setViewport(half.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(godTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            struct BloomU { var threshold: Float; var knee: Float; var intensity: Float; var _pad: Float }
            let bloom = renderState.bloomPP
            var bu = BloomU(
                threshold: bloom.threshold,
                knee: max(0.0001, bloom.knee),
                intensity: bloom.enabled ? bloom.intensity : 0.0,
                _pad: 0
            )
            enc.setFragmentBytes(&bu, length: MemoryLayout<BloomU>.stride, index: 0)
            setPicture(enc, in: godTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 5/6: Blur H/V
        if let pso = bloomBlurPipelineState {
            var dir = SIMD2<Float>(1, 0)
            if let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: bloomA, area: half, clear: true)) {
                enc.setViewport(half.viewport)
                enc.setRenderPipelineState(pso)
                enc.setFragmentTexture(bloomExtractTex, index: 0)
                enc.setFragmentSamplerState(sampler, index: 0)
                enc.setFragmentBytes(&dir, length: MemoryLayout<SIMD2<Float>>.stride, index: 0)
                setPicture(enc, in: bloomExtractTex, half, index: 1)
                enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
                enc.endEncoding()
            }

            dir = SIMD2<Float>(0, 1)
            if let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: bloomB, area: half, clear: true)) {
                enc.setViewport(half.viewport)
                enc.setRenderPipelineState(pso)
                enc.setFragmentTexture(bloomA, index: 0)
                enc.setFragmentSamplerState(sampler, index: 0)
                enc.setFragmentBytes(&dir, length: MemoryLayout<SIMD2<Float>>.stride, index: 0)
                setPicture(enc, in: bloomA, half, index: 1)
                enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
                enc.endEncoding()
            }
        }

        // Pass 7: Bloom composite (full-res)
        if let pso = bloomCompositePipelineState,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: bloomCompositeTex, area: content, clear: false)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(godTex, index: 0)
            enc.setFragmentTexture(bloomB, index: 1)
            enc.setFragmentSamplerState(sampler, index: 0)
            let cameraGlow = max(0.0, min(1.25, Float(renderState.cameraState.glowIntensityPermille) / 1000.0))
            let bloom = renderState.bloomPP
            var intensity: Float = bloom.enabled ? (cameraGlow * bloom.intensity) : 0.0
            enc.setFragmentBytes(&intensity, length: MemoryLayout<Float>.stride, index: 0)
            setPicture(enc, in: godTex, content, index: 1)
            setPicture(enc, in: bloomB, half, index: 2)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 7.5: Copy postprocessed scene into final composite texture, then overlay character/VFX WITHOUT bloom.
        // Every pipeline drawn here (the base copy, the world dim, the heroine, her sword and the sprite effects) is
        // built for the scene's depth, so the pass always carries it, whether or not the heroine is drawn.
        var castGlow: SwordArtRenderer.Packet?
        if let basePSO = overlayBasePipelineState {
            // overlay: character + vfx (2D sprite), not affected by bloom chain
            let uniforms = SpriteUniforms(
                projectionMatrix: SpriteUniforms.orthographicProjection(
                    width: Float(renderViewportSize.width),
                    height: Float(renderViewportSize.height)
                ),
                cameraOffset: SIMD2<Float>(0, 0),
                cameraZoom: 1.0,
                time: Float(frame.ambienceTime)
            )
            // base: copy bloomCompositeTex
            func world(_ enc: MTLRenderCommandEncoder) {
                enc.setRenderPipelineState(basePSO)
                enc.setFragmentTexture(bloomCompositeTex, index: 0)
                enc.setFragmentSamplerState(sampler, index: 0)
                setPicture(enc, in: bloomCompositeTex, content, index: 1)
                enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            }
            // Resolve dependencies before opening either the normal or the overlay encoder.
            let character: CharacterDraw?
            if frame.showsHeroine && renderState.use3DCharacter {
                character = try characterDraw(in: renderState, width: content.width, height: content.height)
            } else {
                character = nil
            }
            func heroine(_ enc: MTLRenderCommandEncoder) {
                if let character {
                    render3DCharacter(encoder: enc, character: character, viewProjection: viewProjection,
                                      frame: frame, localLight: localLight)
                }
            }
            func sprites(_ enc: MTLRenderCommandEncoder) {
                renderVFX(encoder: enc, renderState: renderState, uniforms: uniforms)
            }
            if let swordPacket, let swordArt {
                // The scene's god-ray target has been read for the last time by now: the cast's glow mask is drawn into
                // it.
                let canvas = SwordArtRenderer.Canvas(
                    picture: finalTex, depth: depthTex, background: bloomCompositeTex, glow: godTex,
                    stagDepth: targets.stagDepth, stagCover: targets.stagCover, area: content)
                do {
                    try swordArt.encodeOverlay(
                        swordPacket, on: commandBuffer, canvas: canvas, viewProjection: viewProjection,
                        eye: frame.camera.eye, keepDepth: renderState.taaEnabled,
                        world: world, heroine: heroine, sprites: sprites)
                } catch { throw .scenery(error.localizedDescription) }
                if swordPacket.effectCount > 0 { castGlow = swordPacket }
            } else if let enc = commandBuffer.makeRenderCommandEncoder(descriptor: {
                let d = renderPass(to: finalTex, area: content, clear: true)
                d.depthAttachment.texture = depthTex
                d.depthAttachment.loadAction = .load   // reuse depth from Pass 1 (scene depth)
                d.depthAttachment.storeAction = renderState.taaEnabled ? .store : .dontCare
                return d
            }()) {
                enc.setViewport(content.viewport)
                world(enc)
                heroine(enc)
                sprites(enc)
                enc.endEncoding()
            }
        }

        // The cast's glow: its mask, taken in the heroine's pass, spread over the blur targets, which are free again by
        // now, and added to the picture with the bloom of a landed blow.
        if let packet = castGlow, let swordArt {
            guard let blur = bloomBlurPipelineState, let sampler else { throw .scenery("剑光扩散管线未能建立") }
            let radius = max(0.80, Float(content.height) / 480) * packet.glow
            for (src, dest, srcArea, step) in [(godTex, bloomA, content, SIMD2(radius * 2, 0)),
                                               (bloomA, bloomB, half, SIMD2(0, radius))] {
                guard let pass = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: dest, area: half, clear: true))
                else { throw .scenery("剑光扩散无法绘制") }
                pass.setViewport(half.viewport)
                pass.setRenderPipelineState(blur)
                pass.setFragmentTexture(src, index: 0)
                pass.setFragmentSamplerState(sampler, index: 0)
                var direction = step
                pass.setFragmentBytes(&direction, length: MemoryLayout<SIMD2<Float>>.stride, index: 0)
                setPicture(pass, in: src, srcArea, index: 1)
                pass.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
                pass.endEncoding()
            }
            let target = renderPass(to: finalTex, area: content, clear: false)
            target.colorAttachments[0].loadAction = .load
            guard let composite = commandBuffer.makeRenderCommandEncoder(descriptor: target) else { throw .scenery("剑光无法与场景合成") }
            composite.setViewport(content.viewport)
            composite.setRenderPipelineState(swordArt.glowComposite)
            composite.setFragmentTexture(bloomB, index: 0)
            composite.setFragmentSamplerState(sampler, index: 0)
            setPicture(composite, in: bloomB, half, index: 1)
            var flare = SwordArtRenderer.flare(packet, viewProjection: viewProjection,
                                               aspect: Float(content.width) / Float(content.height))
            composite.setFragmentBytes(&flare, length: MemoryLayout<SwordArtRenderer.Flare>.stride, index: 2)
            composite.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            composite.endEncoding()
        }

        // Pass 7.75: TAA-lite resolve (finalTex + history + depth -> taaOutput), only over a history the previous
        // frame left at this frame's scale.
        var taaInputTex: MTLTexture = finalTex
        if renderState.taaEnabled, historyContent == content,
           let pso = taaResolvePipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: targets.taaOutput, area: content, clear: true)) {
            let out = targets.taaOutput
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(finalTex, index: 0)
            enc.setFragmentTexture(targets.taaHistory, index: 1)
            enc.setFragmentTexture(depthTex, index: 2)
            enc.setFragmentSamplerState(sampler, index: 0)
            struct TaaU { var invResolution: SIMD2<Float>; var feedback: Float; var depthReject: Float; var _pad: Float }
            var tu = TaaU(
                invResolution: SIMD2<Float>(1.0 / Float(max(1, out.width)), 1.0 / Float(max(1, out.height))),
                feedback: max(0.0, min(0.98, Float(renderState.taaFeedbackPermille) / 1000.0)),
                depthReject: max(0.0001, Float(renderState.taaDepthRejectPermille) / 1000.0),
                _pad: 0
            )
            enc.setFragmentBytes(&tu, length: MemoryLayout<TaaU>.stride, index: 0)
            setPicture(enc, in: finalTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
            taaInputTex = out
        }
        // The history keeps the frame as it is shown, for the next frame to resolve against, only while TAA is on: the
        // frame that turns it on finds none, and is shown as it is drawn.
        if renderState.taaEnabled, let blit = commandBuffer.makeBlitCommandEncoder() {
            blit.copy(from: taaInputTex, sourceSlice: 0, sourceLevel: 0, sourceOrigin: MTLOrigin(x: 0, y: 0, z: 0),
                      sourceSize: MTLSize(width: content.width, height: content.height, depth: 1),
                      to: targets.taaHistory, destinationSlice: 0, destinationLevel: 0,
                      destinationOrigin: MTLOrigin(x: 0, y: 0, z: 0))
            blit.endEncoding()
            historyContent = content
        } else {
            historyContent = nil
        }

        // Pass 8: Vignette (to AA buffer) – apply over (TAA or raw) final composite.
        if let pso = vignettePipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: aaTex, area: content, clear: true)) {
            enc.setViewport(content.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(taaInputTex, index: 0)
            let lutTex3D = colorLUTTexture3D(for: renderState.colorGradingPP.lutMode)
            enc.setFragmentTexture(lutTex3D, index: 1)
            enc.setFragmentSamplerState(sampler, index: 0)

            let cg = renderState.colorGradingPP
            let gradingEnabled = cg.enabled
            let lutEnabled = gradingEnabled && cg.lutMode != .none && (lutTex3D != nil) && cg.lutStrength > 0.0001
            var u = VignetteUniformsMetal(
                intensityPermille: Float(renderState.cameraState.vignetteIntensityPermille),
                radius: 0.75,
                softness: 0.35,
                glowIntensityPermille: Float(renderState.cameraState.glowIntensityPermille),
                glowColor: SIMD4<Float>(1.0, 0.95, 0.8, 0.0),
                exposure: gradingEnabled ? cg.exposure : 1.0,
                contrast: gradingEnabled ? cg.contrast : 1.0,
                saturation: gradingEnabled ? cg.saturation : 1.0,
                tonemapMode: gradingEnabled ? UInt32(cg.tonemapMode.rawValue) : UInt32(RenderState.TonemapMode.none.rawValue),
                temperature: gradingEnabled ? cg.temperature : 0.0,
                tint: gradingEnabled ? cg.tint : 0.0,
                lutStrength: lutEnabled ? cg.lutStrength : 0.0
            )
            enc.setFragmentBytes(&u, length: MemoryLayout<VignetteUniformsMetal>.stride, index: 0)
            setPicture(enc, in: taaInputTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 8.5: Upscale the frame's part of the AA buffer to the whole drawable's size (MetalFX if the device has
        // it, a copy otherwise).
        if let scaler = targets.spatialScaler {
            extendEdges(of: aaTex, beyond: content, commandBuffer: commandBuffer)
            scaler.colorTexture = aaTex
            scaler.outputTexture = upTex
            scaler.inputContentWidth = content.width
            scaler.inputContentHeight = content.height
            scaler.encode(commandBuffer: commandBuffer)
        } else if let copyPSO = copyPipelineStatePP,
                  let enc = commandBuffer.makeRenderCommandEncoder(descriptor: renderPass(to: upTex, area: nil, clear: true)) {
            enc.setViewport(whole.viewport)
            enc.setRenderPipelineState(copyPSO)
            enc.setFragmentTexture(aaTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            setPicture(enc, in: aaTex, content, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }

        // Pass 9: FXAA to drawable (cheap AA) using full-res upscaled input. The drawable is taken only now, with
        // everything before it encoded.
        guard let drawable = takeDrawable() else { return nil }
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = drawable.texture
        d.colorAttachments[0].loadAction = .clear
        d.colorAttachments[0].storeAction = .store
        d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
        let screen = ContentArea(width: drawable.texture.width, height: drawable.texture.height)

        if let pso = fxaaPipelineStatePP,
           let enc = commandBuffer.makeRenderCommandEncoder(descriptor: d) {
            enc.setViewport(screen.viewport)
            enc.setRenderPipelineState(pso)
            enc.setFragmentTexture(upTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            var filter = EdgeFilter(input: upTex)
            enc.setFragmentBytes(&filter, length: MemoryLayout<EdgeFilter>.stride, index: 0)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        } else if let copyPSO = copyPipelineStatePP,
                  let enc = commandBuffer.makeRenderCommandEncoder(descriptor: d) {
            enc.setViewport(screen.viewport)
            enc.setRenderPipelineState(copyPSO)
            enc.setFragmentTexture(upTex, index: 0)
            enc.setFragmentSamplerState(sampler, index: 0)
            setPicture(enc, in: upTex, whole, index: 1)
            enc.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
            enc.endEncoding()
        }
        return drawable
    }

    /// How many texels past the frame's part of its input the spatial scaler finds the part's edge. It reads a little
    /// beyond the content it is told of, as it would past the edge of a texture.
    static let scalerMargin = 4

    /// Copies the last column of `texture`'s top left `area` into the `scalerMargin` columns right of it, and then the
    /// last row, with those columns, into the rows below it, as far as the texture reaches: what is read just past the
    /// area is the picture's edge, as at the edge of a texture, rather than whatever an earlier frame or pass left.
    private func extendEdges(of texture: MTLTexture, beyond area: ContentArea, commandBuffer: MTLCommandBuffer) {
        let columns = min(Self.scalerMargin, texture.width - area.width)
        let rows = min(Self.scalerMargin, texture.height - area.height)
        if columns > 0, let blit = commandBuffer.makeBlitCommandEncoder() {
            for column in 0..<columns {
                blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0,
                          sourceOrigin: MTLOrigin(x: area.width - 1, y: 0, z: 0),
                          sourceSize: MTLSize(width: 1, height: area.height, depth: 1),
                          to: texture, destinationSlice: 0, destinationLevel: 0,
                          destinationOrigin: MTLOrigin(x: area.width + column, y: 0, z: 0))
            }
            blit.endEncoding()
        }
        // In a pass of its own, so that the rows take in the columns just copied.
        if rows > 0, let blit = commandBuffer.makeBlitCommandEncoder() {
            for row in 0..<rows {
                blit.copy(from: texture, sourceSlice: 0, sourceLevel: 0,
                          sourceOrigin: MTLOrigin(x: 0, y: area.height - 1, z: 0),
                          sourceSize: MTLSize(width: area.width + columns, height: 1, depth: 1),
                          to: texture, destinationSlice: 0, destinationLevel: 0,
                          destinationOrigin: MTLOrigin(x: 0, y: area.height + row, z: 0))
            }
            blit.endEncoding()
        }
    }

    /// A pass into `texture`, confined to its top left `area` when one is given: what lies beyond is neither cleared
    /// nor stored, nor drawn.
    private func renderPass(to texture: MTLTexture, area: ContentArea?, clear: Bool) -> MTLRenderPassDescriptor {
        let d = MTLRenderPassDescriptor()
        d.colorAttachments[0].texture = texture
        d.colorAttachments[0].loadAction = clear ? .clear : .dontCare
        d.colorAttachments[0].storeAction = .store
        d.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 1)
        if let area {
            d.renderTargetWidth = area.width
            d.renderTargetHeight = area.height
        }
        return d
    }

    // MARK: - 3D LUT (Stylized Looks)

    private func colorLUTTexture3D(for mode: RenderState.ColorLUTMode) -> MTLTexture? {
        ensureColorLUT3DTextures()
        if mode == .none { return colorLUTIdentity3D }
        return colorLUT3DByMode[mode] ?? colorLUTIdentity3D
    }

    private func ensureColorLUT3DTextures() {
        if colorLUTIdentity3D != nil { return }

        let size = 16
        colorLUTIdentity3D = makeLUT3D(size: size) { c in c }

        // Warm / Cool are gentle; user can stack with saturation/contrast.
        colorLUT3DByMode[.warm] = makeLUT3D(size: size) { c in
            var x = c
            x.x = min(1.0, x.x * 1.05)
            x.z = max(0.0, x.z * 0.97)
            return x
        }
        colorLUT3DByMode[.cool] = makeLUT3D(size: size) { c in
            var x = c
            x.x = max(0.0, x.x * 0.97)
            x.z = min(1.0, x.z * 1.05)
            return x
        }
        colorLUT3DByMode[.tealOrange] = makeLUT3D(size: size) { c in
            var x = c
            let l = max(0.0, min(1.0, 0.2126 * x.x + 0.7152 * x.y + 0.0722 * x.z))
            // Shadows → teal, highlights → orange
            x += SIMD3<Float>(0.00, 0.05, 0.07) * (1.0 - l)
            x += SIMD3<Float>(0.07, 0.03, -0.04) * l
            return SIMD3<Float>(max(0.0, min(1.0, x.x)), max(0.0, min(1.0, x.y)), max(0.0, min(1.0, x.z)))
        }
        colorLUT3DByMode[.purpleMist] = makeLUT3D(size: size) { c in
            var x = c
            let l = max(0.0, min(1.0, 0.2126 * x.x + 0.7152 * x.y + 0.0722 * x.z))
            x += SIMD3<Float>(0.06, 0.00, 0.08) * (1.0 - l)
            x += SIMD3<Float>(0.02, 0.01, 0.02) * l
            return SIMD3<Float>(max(0.0, min(1.0, x.x)), max(0.0, min(1.0, x.y)), max(0.0, min(1.0, x.z)))
        }
    }

    private func makeLUT3D(size: Int, transform: (SIMD3<Float>) -> SIMD3<Float>) -> MTLTexture? {
        guard size >= 2 else { return nil }

        let desc = MTLTextureDescriptor()
        desc.textureType = .type3D
        desc.pixelFormat = .rgba8Unorm
        desc.width = size
        desc.height = size
        desc.depth = size
        desc.mipmapLevelCount = 1
        desc.usage = [.shaderRead]
        desc.storageMode = .shared

        guard let tex = device.makeTexture(descriptor: desc) else { return nil }

        let bytesPerPixel = 4
        let bytesPerRow = size * bytesPerPixel
        let bytesPerImage = bytesPerRow * size
        var data = [UInt8](repeating: 0, count: bytesPerImage * size)

        func clamp01(_ v: Float) -> Float { max(0.0, min(1.0, v)) }

        for z in 0..<size {
            for y in 0..<size {
                for x in 0..<size {
                    let fx = Float(x) / Float(size - 1)
                    let fy = Float(y) / Float(size - 1)
                    let fz = Float(z) / Float(size - 1)
                    let c = transform(SIMD3<Float>(fx, fy, fz))
                    let r = UInt8(clamp01(c.x) * 255.0 + 0.5)
                    let g = UInt8(clamp01(c.y) * 255.0 + 0.5)
                    let b = UInt8(clamp01(c.z) * 255.0 + 0.5)
                    let a: UInt8 = 255

                    let idx = z * bytesPerImage + y * bytesPerRow + x * bytesPerPixel
                    data[idx + 0] = r
                    data[idx + 1] = g
                    data[idx + 2] = b
                    data[idx + 3] = a
                }
            }
        }

        data.withUnsafeBytes { buf in
            guard let base = buf.baseAddress else { return }
            // Note: On this SDK, MTLTexture uses the slice-based replace API. For 3D textures, slice must be 0.
            tex.replace(
                region: MTLRegionMake3D(0, 0, 0, size, size, size),
                mipmapLevel: 0,
                slice: 0,
                withBytes: base,
                bytesPerRow: bytesPerRow,
                bytesPerImage: bytesPerImage
            )
        }
        return tex
    }

    // (helper functions removed; uniforms are built inline to avoid tuple layout issues)
    
    // MARK: - Render Passes
    
    /// 渲染视差背景层
    @MainActor
    private func renderParallaxLayers(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        uniforms: SpriteUniforms
    ) {
        guard let spriteBatch = spriteBatch else { return }
        
        // 按深度排序渲染（Property 1: Parallax Layer Depth Ordering）
        let sortedLayers = renderState.parallaxLayers.sorted { $0.depthPermille < $1.depthPermille }
        
        for layer in sortedLayers {
            // 粒子层：由 ParticleSystem 动态生成粒子并渲染（避免静态整屏贴图）
            if layer.isParticleLayer {
                renderPackParticlesPointSprites(encoder: encoder, renderState: renderState, textureManager: textureManager)
                continue
            }

            // Strict: never silently render scene layers with placeholder.
            guard let texture = layer.texture else {
                fatalError("[MetalRenderer] Parallax layer texture is nil for layerId=\(layer.id)")
            }
            let pipelineState: MTLRenderPipelineState?
            switch layer.blendMode {
            case .additive:
                pipelineState = spriteAdditivePipelineState ?? spritePipelineState
            default:
                pipelineState = spritePipelineState
            }
            guard let activePipeline = pipelineState else { continue }
            
            // 计算滚动偏移（Property 2: Parallax Scroll Proportionality）
            let scrollFactor = Float(1000 - layer.depthPermille) / 1000.0
            let scrollX = Float(layer.scrollOffset.x) / 1000.0 * scrollFactor
            let scrollY = Float(layer.scrollOffset.y) / 1000.0 * scrollFactor
            
            // 应用风动偏移（Property 3: Wind Offset Application）
            let windX = Float(layer.windOffset.x) / 1000.0
            let windY = Float(layer.windOffset.y) / 1000.0
            
            let position = SIMD2<Float>(scrollX + windX, scrollY + windY)
            let size = SIMD2<Float>(Float(renderViewportSize.width), Float(renderViewportSize.height))
            let opacity = layer.opacity
            
            spriteBatch.begin()
            spriteBatch.draw(
                texture: texture,
                position: position,
                size: size,
                color: SIMD4<Float>(1, 1, 1, opacity)
            )
            spriteBatch.end(encoder: encoder, pipelineState: activePipeline, uniforms: uniforms)
        }
    }

    @MainActor
    private func renderPackParticlesPointSprites(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        textureManager: TextureManager
    ) {
        guard let pso = packParticlePipelineState else { return }
        // GPU simulated particle buffers are updated via compute each frame.
        ensurePackParticleSimulation(renderState: renderState)
        guard let bufD = packParticleBufferDust,
              let bufL = packParticleBufferLight,
              let bufS = packParticleBufferSpirit else { return }

        // uniforms
        struct PackParticleUniformsMetal { var viewportSize: SIMD2<Float> }
        var u = PackParticleUniformsMetal(viewportSize: SIMD2<Float>(Float(renderViewportSize.width), Float(renderViewportSize.height)))

        // textures
        let tDust = renderState.scenePackParticleTexturesByType[.dust]
            ?? textureManager.getProceduralTexture(fileName: "particle_dust.png")
        guard let tDust else { fatalError("[MetalRenderer] Missing dust particle texture (no pack, no procedural)") }
        let tLight = renderState.scenePackParticleTexturesByType[.lightPoint]
            ?? textureManager.getProceduralTexture(fileName: "particle_light.png")
        guard let tLight else { fatalError("[MetalRenderer] Missing light particle texture (no pack, no procedural)") }
        let tSpirit = renderState.scenePackParticleTexturesByType[.spiritualEnergy]
            ?? textureManager.getProceduralTexture(fileName: "particle_spiritual.png")
        guard let tSpirit else { fatalError("[MetalRenderer] Missing spiritual particle texture (no pack, no procedural)") }

        encoder.setRenderPipelineState(pso)
        encoder.setVertexBytes(&u, length: MemoryLayout<PackParticleUniformsMetal>.stride, index: 1)

        if packParticleCountDust > 0 {
            encoder.setVertexBuffer(bufD, offset: 0, index: 0)
            encoder.setFragmentTexture(tDust, index: 0)
            encoder.drawPrimitives(type: .point, vertexStart: 0, vertexCount: packParticleCountDust)
        }
        if packParticleCountLight > 0 {
            encoder.setVertexBuffer(bufL, offset: 0, index: 0)
            encoder.setFragmentTexture(tLight, index: 0)
            encoder.drawPrimitives(type: .point, vertexStart: 0, vertexCount: packParticleCountLight)
        }
        if packParticleCountSpirit > 0 {
            encoder.setVertexBuffer(bufS, offset: 0, index: 0)
            encoder.setFragmentTexture(tSpirit, index: 0)
            encoder.drawPrimitives(type: .point, vertexStart: 0, vertexCount: packParticleCountSpirit)
        }
    }

    /// - Parameter seconds: How far the particles move on: the frame's ambience time.
    @MainActor
    private func encodePackParticleSimulationGPU(commandBuffer: MTLCommandBuffer, renderState: RenderState, seconds: Float) {
        guard let computePSO = packParticleUpdateComputePipelineState else { return }

        ensurePackParticleSimulation(renderState: renderState)
        guard let bufD = packParticleBufferDust,
              let bufL = packParticleBufferLight,
              let bufS = packParticleBufferSpirit else { return }

        struct U {
            var dt: Float
            var windPhase: Float
            var windStrength: Float
            var windDirection: SIMD2<Float>
            var frameIndex: UInt32
            var minLife: Float
            var maxLife: Float
        }

        let windDir = SIMD2<Float>(cos(renderState.currentWindDirection), sin(renderState.currentWindDirection))
        let pd = renderState.particleSimParamsByType[.dust]
        let pl = renderState.particleSimParamsByType[.lightPoint]
        let ps = renderState.particleSimParamsByType[.spiritualEnergy]

        var uDust = U(dt: seconds, windPhase: renderState.windPhase, windStrength: renderState.currentWindStrength, windDirection: windDir, frameIndex: frameIndex, minLife: pd?.minLife ?? 4.0, maxLife: pd?.maxLife ?? 8.0)
        var uLight = U(dt: seconds, windPhase: renderState.windPhase, windStrength: renderState.currentWindStrength, windDirection: windDir, frameIndex: frameIndex &+ 11, minLife: pl?.minLife ?? 3.0, maxLife: pl?.maxLife ?? 6.0)
        var uSpirit = U(dt: seconds, windPhase: renderState.windPhase, windStrength: renderState.currentWindStrength, windDirection: windDir, frameIndex: frameIndex &+ 23, minLife: ps?.minLife ?? 5.0, maxLife: ps?.maxLife ?? 10.0)
        frameIndex &+= 1

        func dispatch(buffer: MTLBuffer, count: Int, uniforms: inout U) {
            guard count > 0 else { return }
            guard let enc = commandBuffer.makeComputeCommandEncoder() else { return }
            enc.setComputePipelineState(computePSO)
            enc.setBuffer(buffer, offset: 0, index: 0)
            enc.setBytes(&uniforms, length: MemoryLayout<U>.stride, index: 1)
            let w = computePSO.threadExecutionWidth
            let threads = MTLSize(width: count, height: 1, depth: 1)
            let tg = MTLSize(width: w, height: 1, depth: 1)
            enc.dispatchThreads(threads, threadsPerThreadgroup: tg)
            enc.endEncoding()
        }

        dispatch(buffer: bufD, count: packParticleCountDust, uniforms: &uDust)
        dispatch(buffer: bufL, count: packParticleCountLight, uniforms: &uLight)
        dispatch(buffer: bufS, count: packParticleCountSpirit, uniforms: &uSpirit)
    }

    @MainActor
    private func ensurePackParticleSimulation(renderState: RenderState) {
        let cfg = renderState.parallaxParticleConfig
        let maxCount = Int(cfg.maxCount)
        let cap = max(128, min(maxCount, 9000))

        // Split counts by spawn rates ratio (stable, deterministic)
        let sum = max(0.0001, Double(cfg.dustSpawnRate + cfg.lightPointSpawnRate + cfg.spiritualEnergySpawnRate))
        let rd = Double(cfg.dustSpawnRate) / sum
        let rl = Double(cfg.lightPointSpawnRate) / sum
        let rs = Double(cfg.spiritualEnergySpawnRate) / sum

        let desiredD = max(64, Int(Double(cap) * rd))
        let desiredL = max(64, Int(Double(cap) * rl))
        let desiredS = max(64, Int(Double(cap) * rs))

        let needsRealloc = packParticleCap != cap
            || packParticleCountDust != desiredD
            || packParticleCountLight != desiredL
            || packParticleCountSpirit != desiredS
            || packParticleBufferDust == nil

        guard needsRealloc else { return }

        packParticleCap = cap
        packParticleCountDust = desiredD
        packParticleCountLight = desiredL
        packParticleCountSpirit = desiredS

        func alloc(count: Int) -> MTLBuffer? {
            let bytes = count * MemoryLayout<PackParticleGPU>.stride
            return device.makeBuffer(length: bytes, options: .storageModeShared)
        }

        packParticleBufferDust = alloc(count: desiredD)
        packParticleBufferLight = alloc(count: desiredL)
        packParticleBufferSpirit = alloc(count: desiredS)

        // Initialize with deterministic distribution (seeded by index)
        func initBuffer(_ buf: MTLBuffer?, count: Int, baseColor: SIMD4<Float>, size: Float, maxLife: Float) {
            guard let buf else { return }
            let ptr = buf.contents().assumingMemoryBound(to: PackParticleGPU.self)
            for i in 0..<count {
                let seed = UInt32(truncatingIfNeeded: (i &* 1664525) &+ 1013904223)
                let fx = Float((seed & 0xFFFF)) / 65535.0
                let fy = Float(((seed >> 16) & 0xFFFF)) / 65535.0
                ptr[i] = PackParticleGPU(
                    position01: SIMD2<Float>(fx, fy),
                    velocity: SIMD2<Float>(0.0, 0.0),
                    color: baseColor,
                    size: size,
                    life: 1.0,
                    maxLife: maxLife,
                    seed: seed
                )
            }
        }

        let pd = renderState.particleSimParamsByType[.dust] ?? .init(minLife: 4, maxLife: 8, size: 3, baseAlpha: 0.35, baseColor: SIMD3<Float>(0.8, 0.8, 0.85))
        let pl = renderState.particleSimParamsByType[.lightPoint] ?? .init(minLife: 3, maxLife: 6, size: 4, baseAlpha: 0.55, baseColor: SIMD3<Float>(1.0, 0.95, 0.8))
        let ps = renderState.particleSimParamsByType[.spiritualEnergy] ?? .init(minLife: 5, maxLife: 10, size: 5, baseAlpha: 0.6, baseColor: SIMD3<Float>(0.7, 0.8, 1.0))

        initBuffer(packParticleBufferDust, count: desiredD, baseColor: SIMD4<Float>(pd.baseColor.x, pd.baseColor.y, pd.baseColor.z, pd.baseAlpha), size: pd.size, maxLife: pd.maxLife)
        initBuffer(packParticleBufferLight, count: desiredL, baseColor: SIMD4<Float>(pl.baseColor.x, pl.baseColor.y, pl.baseColor.z, pl.baseAlpha), size: pl.size, maxLife: pl.maxLife)
        initBuffer(packParticleBufferSpirit, count: desiredS, baseColor: SIMD4<Float>(ps.baseColor.x, ps.baseColor.y, ps.baseColor.z, ps.baseAlpha), size: ps.size, maxLife: ps.maxLife)
    }
    
    @MainActor
    private func characterDraw(in state: RenderState, width: Int, height: Int) throws(DrawFault) -> CharacterDraw {
        guard state.use3DCharacter, let renderer = state.character3DRenderer,
              let pipeline = renderer.usesAuthoredSurfaces ? authoredCharacterPipelineState : skinPipelineState else {
            throw .scenery("人物渲染管线未能建立")
        }
        guard let depth = depthStencilState, let readOnly = depthStencilReadOnlyState else {
            throw .scenery("人物和发丝的深度状态未能建立")
        }
        return CharacterDraw(renderer: renderer, pipeline: pipeline, pass: .color(
            width: width, height: height, depth: depth, readOnlyDepth: readOnly))
    }

    /// The preview inherits the exact pose and shadow map from the main
    /// pass. Omit every live surface while rendering into its own texture.
    @MainActor
    private func encodeLocalView(_ screen: ChapterMirror, view: SceneCapture, frame: WorldFrame,
                                 scene: CangyunRuntimeScene, actor: JourneyActor?,
                                 buffer: MTLCommandBuffer) throws(DrawFault) {
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: screen.pass()) else {
            throw .renderTargets(width: screen.image.width, height: screen.image.height)
        }
        scene.encode(encoder, viewProjection: view.projection, eye: view.eye,
                     time: frame.reduceMotion ? 0 : Float(frame.ambienceTime),
                     event: frame.performance?.phase(reduceMotion: frame.reduceMotion),
                     actor: actor, sampleLiveSurfaces: false)
        encoder.endEncoding()
        try generateLiveMips(screen.image, on: buffer)
    }

    /// Finish the room and its mips on the same command buffer, before the
    /// outdoor pass can sample it. The two locations never share depth.
    @MainActor
    private func encodeMirror(_ mirror: ChapterMirror, frame: WorldFrame, state: RenderState,
                              buffer: MTLCommandBuffer) throws(DrawFault) {
        let image = mirror.image
        let draw = try characterDraw(in: state, width: image.width, height: image.height)
        let projection: simd_float4x4
        do { projection = try frame.viewProjection(aspect: 1) }
        catch { throw .camera(error) }
        let actor: JourneyActor?
        do { actor = try mirror.room?.movingShadow(on: buffer, for: frame) }
        catch { throw .scenery(error.localizedDescription) }
        guard let encoder = buffer.makeRenderCommandEncoder(descriptor: mirror.pass()) else {
            throw .renderTargets(width: image.width, height: image.height)
        }
        let reflectedLight = mirror.room?.encode(encoder, viewProjection: projection, eye: frame.camera.eye,
                           time: frame.reduceMotion ? 0 : Float(frame.ambienceTime),
                           event: frame.performance?.phase(reduceMotion: frame.reduceMotion),
                           actor: actor, character: draw.renderer)
        render3DCharacter(encoder: encoder, character: draw, viewProjection: projection,
                          frame: frame, localLight: reflectedLight ?? .init())
        encoder.endEncoding()
        try generateLiveMips(image, on: buffer)
    }

    private func generateLiveMips(_ image: MTLTexture, on buffer: MTLCommandBuffer) throws(DrawFault) {
        guard let blit = buffer.makeBlitCommandEncoder() else { throw .scenery("实时画面采样准备失败") }
        blit.generateMipmaps(for: image)
        blit.endEncoding()
    }

    /// 渲染 3D 角色
    @MainActor
    private func render3DCharacter(
        encoder: MTLRenderCommandEncoder,
        character: CharacterDraw,
        viewProjection: simd_float4x4,
        frame: WorldFrame,
        localLight: JourneyLighting.Uniforms,
        reflectedEye: SIMD3<Float>? = nil
    ) {
        let renderer3D = character.renderer
        let basePipeline = character.pipeline
        // On a walk the two contact shadows have already been drawn on the sloping terrain.
        if renderer3D.travelGround == nil {
            render3DCharacterShadow(
                encoder: encoder, viewProjection: viewProjection, frame: frame, strength: renderer3D.contactShadow)
        }

        // 设置角色模型矩阵 (屏幕中心)
        let modelMatrix = createCharacterModelMatrix(figure: frame.figure, metreCoordinates: renderer3D.usesMetreCoordinates)
        renderer3D.modelMatrix = modelMatrix
        
        encoder.setRenderPipelineState(basePipeline)
        
        // 渲染 3D 角色（按组切换 pipeline）
        renderer3D.render(
            encoder: encoder,
            viewProjection: viewProjection,
            cameraPosition: reflectedEye ?? frame.camera.eye,
            pass: character.pass,
            localLight: localLight,
            pipelineForGroup: { [self] group in
                if renderer3D.usesAuthoredSurfaces { return basePipeline }
                switch group {
                case .hair:
                    return self.hairPipelineState ?? basePipeline
                case .innerRobe, .outerRobe:
                    return self.clothPipelineState ?? basePipeline
                case .ornaments:
                    return self.ornamentPipelineState ?? basePipeline
                case .body, .face:
                    return basePipeline
                }
            }
        )
    }

    @MainActor
    private func render3DCharacterShadow(
        encoder: MTLRenderCommandEncoder,
        viewProjection: simd_float4x4,
        frame: WorldFrame,
        strength: Float
    ) {
        guard let pso = shadowPipelineState3D,
              let vb = shadowQuadVertexBuffer else { return }

        // Depth read-only so we don't destroy the scene depth that character rendering relies on.
        if let ro = depthStencilReadOnlyState {
            encoder.setDepthStencilState(ro)
        }

        let shadowLift: Float = 0.008
        let p = frame.figure.position

        func translation(_ t: SIMD3<Float>) -> simd_float4x4 {
            simd_float4x4(columns: (
                SIMD4<Float>(1, 0, 0, 0),
                SIMD4<Float>(0, 1, 0, 0),
                SIMD4<Float>(0, 0, 1, 0),
                SIMD4<Float>(t.x, t.y, t.z, 1)
            ))
        }
        func scaleMatrix(_ s: Float) -> simd_float4x4 {
            simd_float4x4(columns: (
                SIMD4<Float>(s, 0, 0, 0),
                SIMD4<Float>(0, s, 0, 0),
                SIMD4<Float>(0, 0, s, 0),
                SIMD4<Float>(0, 0, 0, 1)
            ))
        }

        let s: Float = 0.22
        let model = translation(SIMD3<Float>(p.x, frame.figure.ground + shadowLift, p.z)) * scaleMatrix(s)

        // Must match `struct Uniforms` in `Shaders.metal` (layout/packing).
        struct LegacyUniformsMetal {
            var modelViewProjection: simd_float4x4
            var time: Float
            var resolution: SIMD2<Float>
        }
        var u = LegacyUniformsMetal(
            modelViewProjection: viewProjection * model,
            time: Float(frame.ambienceTime),
            resolution: SIMD2<Float>(Float(renderViewportSize.width), Float(renderViewportSize.height))
        )

        struct ShadowU { var intensity: Float; var softness: Float; var _pad0: Float; var _pad1: Float }
        var su = ShadowU(intensity: strength, softness: 0.9, _pad0: 0, _pad1: 0)

        encoder.setRenderPipelineState(pso)
        encoder.setVertexBuffer(vb, offset: 0, index: 0)
        encoder.setVertexBytes(&u, length: MemoryLayout<LegacyUniformsMetal>.stride, index: 1)
        encoder.setFragmentBytes(&su, length: MemoryLayout<ShadowU>.stride, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)

        // Restore depth state for subsequent 3D draws
        if let depthState = depthStencilState {
            encoder.setDepthStencilState(depthState)
        }
    }

    @MainActor
    private func renderSimple3DWorld(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        viewProjection: simd_float4x4,
        frame: WorldFrame,
        hasGround: Bool,
        hasAuthoredDummy: Bool
    ) {
        guard let pso = simple3DPipelineState else { return }
        let time = Float(frame.ambienceTime)
        if let depthState = depthStencilState {
            encoder.setDepthStencilState(depthState)
        }

        encoder.setRenderPipelineState(pso)

        struct LegacyUniformsMetal {
            var modelViewProjection: simd_float4x4
            var time: Float
            var resolution: SIMD2<Float>
        }
        struct Simple3DMaterial {
            var baseColor: SIMD4<Float>
            var emissive: Float
            var padding: SIMD3<Float> = .zero
        }

        func translation(_ t: SIMD3<Float>) -> simd_float4x4 {
            simd_float4x4(columns: (
                SIMD4<Float>(1, 0, 0, 0),
                SIMD4<Float>(0, 1, 0, 0),
                SIMD4<Float>(0, 0, 1, 0),
                SIMD4<Float>(t.x, t.y, t.z, 1)
            ))
        }

        func scale(_ s: SIMD3<Float>) -> simd_float4x4 {
            simd_float4x4(columns: (
                SIMD4<Float>(s.x, 0, 0, 0),
                SIMD4<Float>(0, s.y, 0, 0),
                SIMD4<Float>(0, 0, s.z, 0),
                SIMD4<Float>(0, 0, 0, 1)
            ))
        }

        func rotationZ(_ r: Float) -> simd_float4x4 {
            let c = cos(r)
            let s = sin(r)
            return simd_float4x4(columns: (
                SIMD4<Float>(c, s, 0, 0),
                SIMD4<Float>(-s, c, 0, 0),
                SIMD4<Float>(0, 0, 1, 0),
                SIMD4<Float>(0, 0, 0, 1)
            ))
        }

        func draw(
            buffer: MTLBuffer?,
            vertexCount: Int,
            model: simd_float4x4,
            color: SIMD4<Float>,
            emissive: Float = 0
        ) {
            guard let buffer, vertexCount > 0 else { return }
            var uniforms = LegacyUniformsMetal(
                modelViewProjection: viewProjection * model,
                time: time,
                resolution: SIMD2<Float>(Float(renderViewportSize.width), Float(renderViewportSize.height))
            )
            var material = Simple3DMaterial(baseColor: color, emissive: emissive)
            encoder.setVertexBuffer(buffer, offset: 0, index: 0)
            encoder.setVertexBytes(&uniforms, length: MemoryLayout<LegacyUniformsMetal>.stride, index: 1)
            encoder.setFragmentBytes(&material, length: MemoryLayout<Simple3DMaterial>.stride, index: 0)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: vertexCount)
        }

        func drawCylinder(_ model: simd_float4x4, _ color: SIMD4<Float>, emissive: Float = 0) {
            draw(buffer: unitCylinderVertexBuffer, vertexCount: unitCylinderVertexCount, model: model, color: color, emissive: emissive)
        }

        // Authored walking scenes supply their own geometry; arena props belong
        // to the combat scene and must not appear beside the traveller.
        guard frame.scene == nil else { return }

        // Broad world-space arena and platform.
        if !hasGround {
            draw(
                buffer: groundPlaneVertexBuffer,
                vertexCount: 6,
                model: translation(SIMD3<Float>(0, -0.04, -2.0)) * scale(SIMD3<Float>(14, 1, 14)),
                color: SIMD4<Float>(0.20, 0.26, 0.28, 1)
            )
        }
        draw(
            buffer: trainingRingVertexBuffer,
            vertexCount: 96 * 6,
            model: translation(SIMD3<Float>(0, 0.005, -2.45)) * scale(SIMD3<Float>(4.2, 1, 3.15)),
            color: SIMD4<Float>(0.44, 0.36, 0.25, 0.82),
            emissive: 0.02
        )
        // World-space props that match combat state.
        let dummy = renderState.combatDummy
        if dummy.isAlive && !hasAuthoredDummy {
            drawCylinder(
                translation(dummy.position + SIMD3<Float>(0, 0.75, 0)) * scale(SIMD3<Float>(0.36, 1.5, 0.36)),
                SIMD4<Float>(0.66, 0.48, 0.28, 1)
            )
            drawCylinder(
                translation(dummy.position + SIMD3<Float>(0, 1.72, 0)) * rotationZ(.pi / 2) * scale(SIMD3<Float>(0.18, 1.64, 0.18)),
                SIMD4<Float>(0.80, 0.66, 0.42, 1)
            )
        }

        let enemy = renderState.combatEnemy
        if enemy.isAlive {
            let pulse = 1.0 + 0.05 * sin(time * 5.0)
            draw(
                buffer: trainingRingVertexBuffer,
                vertexCount: 96 * 6,
                model: translation(enemy.position + SIMD3<Float>(0, 0.018, 0)) * scale(SIMD3<Float>(0.95 * pulse, 1, 0.95 * pulse)),
                color: SIMD4<Float>(0.67, 0.25, 0.17, 0.58),
                emissive: renderState.isCombatEngaged ? 0.14 : 0.04
            )

        }

        // Low world-space markers for playable positions, kept subtle so they read as a field.
        draw(
            buffer: trainingRingVertexBuffer,
            vertexCount: 96 * 6,
            model: translation(frame.figure.position + SIMD3<Float>(0, 0.014, 0)) * scale(SIMD3<Float>(0.62, 1, 0.62)),
            color: SIMD4<Float>(0.32, 0.65, 0.62, 0.65),
            emissive: 0.06
        )
    }

    private func createCharacterModelMatrix(figure: WorldFrame.Figure, metreCoordinates: Bool) -> simd_float4x4 {
        CharacterPlacement.model(at: figure.position, facing: figure.facing, metreCoordinates: metreCoordinates)
    }
    
    /// 渲染 VFX
    /// Requirements: 4.1, 4.4
    @MainActor
    private func renderVFX(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        uniforms: SpriteUniforms
    ) {
        guard let spriteBatch = spriteBatch,
              let pipelineState = spritePipelineState else { return }
        
        // Never use magenta placeholder for VFX (it looks like a bug).
        // Prefer procedural glow sprite; fallback to a solid white tex.
        let fallbackTexture =
            textureManager.getProceduralTexture(fileName: "particle_glow.png")
            ?? textureManager.getProceduralTexture(fileName: "glow_sprite.png")
            ?? textureManager.createSolidColorTexture(r: 255, g: 255, b: 255, a: 255)
        guard let fallbackTexture else { return }

        let vw = Float(renderViewportSize.width)
        let vh = Float(renderViewportSize.height)
        let minDim = min(vw, vh)

        func pulseAlpha(_ p: Float) -> Float {
            // Fade-in (0..0.18), hold (..0.82), fade-out (..1)
            let inEnd: Float = 0.18
            let outStart: Float = 0.82
            if p <= 0 { return 0 }
            if p < inEnd { return max(0, min(1, p / inEnd)) }
            if p > outStart { return max(0, min(1, (1 - p) / (1 - outStart))) }
            return 1
        }

        func colorForElementType(_ t: VFXElementType) -> SIMD3<Float> {
            switch t {
            case .talismanRing: return SIMD3<Float>(0.75, 0.60, 1.00)
            case .smoke: return SIMD3<Float>(0.85, 0.86, 0.90)
            case .starDisk: return SIMD3<Float>(0.70, 0.92, 1.00)
            case .destinyLine: return SIMD3<Float>(1.00, 0.95, 0.72)
            case .barrier: return SIMD3<Float>(0.55, 0.82, 1.00)
            case .ripple: return SIMD3<Float>(0.80, 0.90, 1.00)
            case .crack: return SIMD3<Float>(1.00, 0.62, 0.62)
            case .waterSurface: return SIMD3<Float>(0.60, 0.82, 1.00)
            case .koiFish: return SIMD3<Float>(1.00, 0.70, 0.35)
            case .splash: return SIMD3<Float>(0.90, 0.92, 1.00)
            case .scrollCard: return SIMD3<Float>(1.00, 0.96, 0.84)
            }
        }

        func sizeForElement(_ element: VFXElement) -> Float {
            if let radiusPermille = element.params?["radiusPermille"] {
                let r = (minDim * 0.5) * (Float(radiusPermille) / 1000.0)
                return max(32, min(minDim, r * 2))
            }
            switch element.type {
            case .talismanRing: return minDim * 0.55
            case .starDisk: return minDim * 0.45
            case .destinyLine: return minDim * 0.40
            case .barrier: return minDim * 0.62
            case .smoke: return minDim * 0.50
            default: return minDim * 0.42
            }
        }

        func characterCenter() -> SIMD2<Float> {
            let character = renderState.characterState
            let texture = character.texture ?? textureManager.getPlaceholder()

            // Keep in sync with `renderCharacter` logic.
            let charScale: Float = 0.22
            let charWidth: Float = Float(texture.width) * charScale
            let charHeight: Float = Float(texture.height) * charScale

            var posX: Float = vw - charWidth - 36.0
            var posY: Float = vh - charHeight - 140.0
            posX += Float(character.position.x)
            posY += Float(character.position.y)

            // breathing + wind offsets (same constants as renderCharacter)
            posY += character.breathingOffset * 3.0
            posX += Float(character.windOffset.x) / 1000.0 * 8.0
            posY += Float(character.windOffset.y) / 1000.0 * 4.0

            return SIMD2<Float>(posX + charWidth * 0.5, posY + charHeight * 0.5)
        }

        // Property 5: VFX Phase Sequencing
        // - legacy: `activeVFX` (simple fade)
        // - data-driven: `activeVFXElements` (phase + element + params)
        spriteBatch.begin()

        // Legacy VFX (simple glow)
        for vfx in renderState.activeVFX where vfx.isActive {
            let vfxSize: Float = 200
            let centerX = vw / 2 - vfxSize / 2
            let centerY = vh / 2 - vfxSize / 2
            let alpha = max(0.0, min(1.0, 1.0 - vfx.phaseProgress))
            spriteBatch.draw(
                texture: fallbackTexture,
                position: SIMD2<Float>(centerX, centerY),
                size: SIMD2<Float>(vfxSize, vfxSize),
                color: SIMD4<Float>(1, 1, 1, alpha)
            )
        }

        // Data-driven elements
        let cCenter = characterCenter()
        for e in renderState.activeVFXElements where e.isActive {
            let element = e.element
            let progress = max(0.0, min(1.0, e.progress))
            let alpha = pulseAlpha(progress) * 0.95

            let size = sizeForElement(element)
            let pos: SIMD2<Float>
            switch element.position {
            case .screenCenter:
                pos = SIMD2<Float>(vw / 2 - size / 2, vh / 2 - size / 2)
            case .screenEdge:
                pos = SIMD2<Float>(vw / 2 - size / 2, 40.0)
            case .characterOverlay:
                pos = SIMD2<Float>(cCenter.x - size / 2, cCenter.y - size / 2)
            case .fullScreen:
                pos = SIMD2<Float>(0, 0)
            }

            let drawSize: SIMD2<Float> = (element.position == .fullScreen)
                ? SIMD2<Float>(vw, vh)
                : SIMD2<Float>(size, size)

            let tex: MTLTexture = {
                if element.renderMode == .sprite, let name = element.texture {
                    return textureManager.getProceduralTexture(fileName: name) ?? fallbackTexture
                }
                return fallbackTexture
            }()

            let rgb = colorForElementType(element.type)
            spriteBatch.draw(
                texture: tex,
                position: pos,
                size: drawSize,
                color: SIMD4<Float>(rgb.x, rgb.y, rgb.z, alpha)
            )
        }

        spriteBatch.end(encoder: encoder, pipelineState: pipelineState, uniforms: uniforms)
    }
    
    /// 渲染雾效
    /// Requirements: 3.1, 3.2, 3.3
    /// Property 4: Fog Parameter Application
    @MainActor
    private func renderFog(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        uniforms: SpriteUniforms
    ) {
        let fog = renderState.fogState
        
        // 只有密度 > 0 时才渲染雾
        guard fog.densityPermille > 0 else { return }
        
        guard let pipeline = fogOverlayPipelineState else { return }

        // 优先使用 scene pack 纹理；缺失时程序化生成
        let noiseTexture = renderState.scenePackFogNoiseTexture
            ?? textureManager.getProceduralTexture(fileName: "fog_noise.png")
            ?? textureManager.getPlaceholder()
        let depthMaskTexture = renderState.scenePackFogDepthMaskTexture
            ?? textureManager.getProceduralTexture(fileName: "depth_mask.png")
            ?? textureManager.getPlaceholder()

        struct FogOverlayUniformsSwift {
            var densityPermille: Float
            var fogColor: SIMD3<Float>
            var noiseOffset: SIMD2<Float>
            var depthStart: Float
            var depthEnd: Float
            var noiseScale: Float
            var fogMultiplier: Float
        }

        let fogColor = SIMD3<Float>(
            Float(fog.colorR) / 1000.0,
            Float(fog.colorG) / 1000.0,
            Float(fog.colorB) / 1000.0
        )
        let u = FogOverlayUniformsSwift(
            densityPermille: Float(fog.densityPermille),
            fogColor: fogColor,
            noiseOffset: SIMD2<Float>(
                Float(renderState.fogNoiseOffset.x) / 1000.0,
                Float(renderState.fogNoiseOffset.y) / 1000.0
            ),
            depthStart: fog.depthStart,
            depthEnd: fog.depthEnd,
            noiseScale: renderState.scenePackFogNoiseScale,
            fogMultiplier: max(0.0, min(3.0, renderState.fogPP.multiplier))
        )

        encoder.setRenderPipelineState(pipeline)
        encoder.setFragmentTexture(noiseTexture, index: 0)
        encoder.setFragmentTexture(depthMaskTexture, index: 1)
        encoder.setFragmentBytes([u], length: MemoryLayout<FogOverlayUniformsSwift>.stride, index: 0)
        encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4)
    }
    
    /// 渲染后处理效果
    /// Requirements: 5.1, 5.2, 5.3, 5.4
    /// Property 8: Vignette Intensity Mapping
    @MainActor
    private func renderPostProcess(
        encoder: MTLRenderCommandEncoder,
        renderState: RenderState,
        uniforms: SpriteUniforms
    ) {
        guard let spriteBatch = spriteBatch,
              let pipelineState = spritePipelineState else { return }
        
        let camera = renderState.cameraState
        
        // 渲染暗角效果
        if camera.vignetteIntensityPermille > 0 {
            spriteBatch.begin()
            
            // 创建暗角纹理（从边缘到中心的渐变）
            // 简化实现：使用半透明黑色覆盖边缘
            if let vignetteTexture = textureManager.createSolidColorTexture(r: 0, g: 0, b: 0, a: 255) {
                // Property 8: 暗角强度与 vignetteIntensityPermille 成正比
                let vignetteAlpha = Float(camera.vignetteIntensityPermille) / 1000.0 * 0.3
                
                // 渲染四个边缘条
                let edgeWidth: Float = 100
                let w = Float(renderViewportSize.width)
                let h = Float(renderViewportSize.height)
                
                // 左边缘
                spriteBatch.draw(
                    texture: vignetteTexture,
                    position: SIMD2<Float>(0, 0),
                    size: SIMD2<Float>(edgeWidth, h),
                    color: SIMD4<Float>(0, 0, 0, vignetteAlpha)
                )
                
                // 右边缘
                spriteBatch.draw(
                    texture: vignetteTexture,
                    position: SIMD2<Float>(w - edgeWidth, 0),
                    size: SIMD2<Float>(edgeWidth, h),
                    color: SIMD4<Float>(0, 0, 0, vignetteAlpha)
                )
                
                // 上边缘
                spriteBatch.draw(
                    texture: vignetteTexture,
                    position: SIMD2<Float>(0, 0),
                    size: SIMD2<Float>(w, edgeWidth),
                    color: SIMD4<Float>(0, 0, 0, vignetteAlpha)
                )
                
                // 下边缘
                spriteBatch.draw(
                    texture: vignetteTexture,
                    position: SIMD2<Float>(0, h - edgeWidth),
                    size: SIMD2<Float>(w, edgeWidth),
                    color: SIMD4<Float>(0, 0, 0, vignetteAlpha)
                )
            }
            
            spriteBatch.end(encoder: encoder, pipelineState: pipelineState, uniforms: uniforms)
        }
        
        // 渲染光晕/Bloom 效果
        if camera.glowIntensityPermille > 0 {
            spriteBatch.begin()
            
            if let glowTexture = textureManager.createSolidColorTexture(r: 255, g: 240, b: 200, a: 255) {
                let glowAlpha = Float(camera.glowIntensityPermille) / 1000.0 * 0.2
                let glowSize: Float = 300
                let centerX = Float(renderViewportSize.width) / 2 - glowSize / 2
                let centerY = Float(renderViewportSize.height) / 2 - glowSize / 2
                
                spriteBatch.draw(
                    texture: glowTexture,
                    position: SIMD2<Float>(centerX, centerY),
                    size: SIMD2<Float>(glowSize, glowSize),
                    color: SIMD4<Float>(1, 0.95, 0.8, glowAlpha)
                )
            }
            
            spriteBatch.end(encoder: encoder, pipelineState: pipelineState, uniforms: uniforms)
        }
    }
    
    /// 获取纹理管理器
    var textures: TextureManager {
        textureManager
    }
}
