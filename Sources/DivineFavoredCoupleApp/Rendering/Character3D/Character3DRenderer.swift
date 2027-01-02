// Character3DRenderer.swift
// 3D 角色渲染器 - 整合所有子系统
// Requirements: 1.1, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1, 8.1, 9.1

import GameKernel
import Metal
import simd

/// 光源类型
public enum LightType: Int, Sendable {
    case directional = 0
    case point = 1
}

/// 光源
public struct Light: Sendable {
    public var type: LightType
    public var position: SIMD3<Float>      // 点光源位置 / 方向光方向
    public var color: SIMD3<Float>
    public var intensity: Float
    public var radius: Float               // 点光源衰减半径
    
    public init(
        type: LightType = .directional,
        position: SIMD3<Float> = SIMD3<Float>(0, 1, 0),
        color: SIMD3<Float> = SIMD3<Float>(1, 1, 1),
        intensity: Float = 1.0,
        radius: Float = 10.0
    ) {
        self.type = type
        self.position = position
        self.color = color
        self.intensity = intensity
        self.radius = radius
    }
}

/// 质量预设
public enum QualityPreset: Int, CaseIterable, Sendable {
    case low = 0
    case medium = 1
    case high = 2
    case ultra = 3
    
    public var hairStrandCount: Int {
        switch self {
        case .low: return 100
        case .medium: return 250
        case .high: return 400
        case .ultra: return 500
        }
    }
    
    public var clothResolution: Int {
        switch self {
        case .low: return 16
        case .medium: return 32
        case .high: return 48
        case .ultra: return 64
        }
    }
    
    public var preferredLOD: Int {
        switch self {
        case .low: return 2
        case .medium: return 1
        case .high: return 0
        case .ultra: return 0
        }
    }
}

/// 角色渲染统一变量
public struct CharacterUniforms: Sendable {
    public var modelMatrix: simd_float4x4
    public var viewProjectionMatrix: simd_float4x4
    public var normalMatrix: simd_float3x3
    public var cameraPosition: SIMD3<Float>
    public var time: Float
    public var groundContact: Float
    var viewportSize = SIMD2<Float>.zero
    var footing = TravelFooting.Fit()
    var forelockRange = SIMD2<UInt32>.zero
    var lidOverride: Float = -1
    var wearingFaceGuard: UInt32 = 0
    var stageWeights = SIMD4<Float>.zero
    var lipPress: Float = 0
    
    public init() {
        self.modelMatrix = matrix_identity_float4x4
        self.viewProjectionMatrix = matrix_identity_float4x4
        self.normalMatrix = simd_float3x3(1)
        self.cameraPosition = .zero
        self.time = 0
        self.groundContact = 0
    }
}

/// 光照统一变量
public struct LightingUniforms: Sendable {
    public var lights: (LightUniforms, LightUniforms, LightUniforms, LightUniforms)
    public var ambientColor: SIMD3<Float>
    public var rimLightDirection: SIMD3<Float>
    public var rimLightIntensity: Float
    public var activeLightCount: Int32
    public var courtLight: Float
    var awakening: Float = 0
    var blush: Float = 0
    var irisTravel = SIMD2<Float>.zero
    
    public init() {
        let defaultLight = LightUniforms(Light())
        self.lights = (defaultLight, defaultLight, defaultLight, defaultLight)
        self.ambientColor = SIMD3<Float>(0.1, 0.1, 0.15)
        self.rimLightDirection = normalize(SIMD3<Float>(-1, 0.5, -1))
        self.rimLightIntensity = 0.3
        self.activeLightCount = 1
        self.courtLight = 0
    }
}

/// 阴影统一变量（Shadow Map）
public struct ShadowUniforms: Sendable {
    public var lightViewProjectionMatrix: simd_float4x4
    public var strength: Float
    public var bias: Float
    public var texelSize: SIMD2<Float>

    public init() {
        self.lightViewProjectionMatrix = matrix_identity_float4x4
        self.strength = 0
        self.bias = 0.0015
        self.texelSize = SIMD2<Float>(1.0 / 1024.0, 1.0 / 1024.0)
    }
}

/// 3D 角色渲染器
public final class Character3DRenderer {
    
    // MARK: - Subsystems
    
    private let characterAsset: CharacterAsset
    private let boneSystem: BoneAnimationSystem
    private let blendShapes: BlendShapeSystem
    private let physics: VerletPhysicsEngine
    private let materials: PBRMaterialSystem
    /// The light her casts shine on her this frame, as the frame's sword packet gathers it; none without a cast.
    var swordLamps = SwordLamps()
    /// Every cast moment the picture shows, oldest first: what it still holds of casts cut short, then the cast under
    /// way. Each poses her over the ones before it, and as much of it as the picture still holds.
    var swordMoments: [SwordMoment] = []
    /// How much of her the cloud has taken, from 0 to 1: as much as the cast that takes most of her. Her surface, the
    /// shadow she casts from the key light and the soft shadow at her feet all read this one value.
    var cloudDissolve: Float { swordMoments.map(\.bodyDissolve).max() ?? 0 }
    /// How dark the soft shadow at her feet is: it goes into cloud with her.
    var contactShadow: Float { 0.35 * (1 - cloudDissolve) }
    /// How long ago she was struck down, while she lies defeated; nil while she stands.
    var defeatSeconds: Float?
    /// Poses the authored rig, when the asset has one; the procedural rig is posed by the subsystems otherwise.
    let authoredRigPlayer: CharacterRigPlayer?
    private let surfaceSampler: MTLSamplerState?
    private let whiteTexture: MTLTexture?
    var usesAuthoredSurfaces: Bool { !characterAsset.authoredMaterials.isEmpty }
    var usesMetreCoordinates: Bool { characterAsset.usesMetreCoordinates }
    
    /// 光照特效管理器
    public let lightingEffects: LightingEffectsManager
    
    // MARK: - Mesh Data
    
    private var characterMesh: CharacterMeshCollection?
    private var lodMeshes: [Int: CharacterMeshCollection] = [:]
    
    // MARK: - Render State
    
    private let device: MTLDevice
    private var lightingBuffer: MTLBuffer?
    
    // MARK: - Lighting
    
    /// 光源 (最多 4 个)
    public var lights: [Light] = [] {
        didSet {
            updateLightingBuffer()
        }
    }
    
    /// 边缘光强度
    public var rimLightIntensity: Float = 0.3
    
    /// 环境光颜色
    public var ambientColor: SIMD3<Float> = SIMD3<Float>(0.1, 0.1, 0.15)

    private var faceGuard: ArenaFaceGuard?
    private var walkway: CangyunWalkRoute?
    var inPlainClothes: Bool {
        switch walkway?.id {
        case .pingxiFlight, .pingxi, .hunterHouse: true
        default: false
        }
    }

    var travelGround: (feet: TravelFooting, grade: CangyunWalkRoute.Grade)? {
        guard let walkway, walkDaylight?.seatedVertices == nil, let feet = authoredRigPlayer?.footing else { return nil }
        return (feet, walkway.grade(near: -modelMatrix.columns.3.z))
    }

    /// Pingxi is visited in ordinary travelling clothes. The light pass and colour pass must
    /// draw the same silhouette, including when returning to the court in the next frame.
    func setScenery(_ scene: CangyunRuntimeScene?) {
        faceGuard = scene?.faceGuard
        walkway = scene?.walkway
        walkDaylight = scene?.daylight
    }

    private var walkDaylight: WalkDaylight? {
        didSet { if oldValue !== walkDaylight { updateLightingBuffer() } }
    }
    var keyDirection: SIMD3<Float>? { walkDaylight?.direction ?? lights.first?.position }
    public var shadowMapTexture: MTLTexture?

    /// Shadow uniforms
    public var shadowUniforms: ShadowUniforms = ShadowUniforms()
    
    // MARK: - Quality
    
    /// 质量预设
    public var qualityPreset: QualityPreset = .high {
        didSet {
            if oldValue != qualityPreset {
                selectLOD(preferredLOD: qualityPreset.preferredLOD)
            }
        }
    }
    
    /// 当前 LOD 级别
    public private(set) var currentLOD: Int = 0
    
    // MARK: - Transform
    
    /// 模型变换矩阵
    public var modelMatrix: simd_float4x4 = matrix_identity_float4x4

    /// Her middle in the world, 0.9 model units above her feet: where her key light's shadow is centred and where the
    /// cloud's lines of sight are read.
    var middle: SIMD3<Float> {
        let point = modelMatrix * SIMD4<Float>(0, 0.90, 0, 1)
        return SIMD3(point.x, point.y, point.z)
    }

    /// 动画时间: the seconds of ambience her shaders follow, as of the latest update.
    private var time: Float = 0
    private(set) var eyelids: Float?
    private(set) var stageWeights = SIMD3<Float>.zero
    private(set) var lipPress: Float = 0
    private(set) var awakening: Float = 0
    private(set) var blush: Float = 0
    private(set) var irisTravel = SIMD2<Float>.zero
    private(set) var forelockWind: ForelockWind?
    
    // MARK: - Initialization
    
    public init(device: MTLDevice, asset: CharacterAsset) throws {
        self.device = device
        self.characterAsset = asset
        self.authoredRigPlayer = try asset.authoredRig.map { try CharacterRigPlayer(rig: $0, device: device, soles: asset.soles) }
        let sampler = MTLSamplerDescriptor()
        sampler.minFilter = .linear; sampler.magFilter = .linear; sampler.mipFilter = .linear
        sampler.sAddressMode = .repeat; sampler.tAddressMode = .repeat
        sampler.maxAnisotropy = 4
        self.surfaceSampler = device.makeSamplerState(descriptor: sampler)
        let whiteDescriptor = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm,
            width: 1, height: 1, mipmapped: false)
        self.whiteTexture = device.makeTexture(descriptor: whiteDescriptor)
        if let whiteTexture {
            let pixel: [UInt8] = [255,255,255,255]
            pixel.withUnsafeBytes { bytes in
                whiteTexture.replace(region: MTLRegionMake2D(0,0,1,1), mipmapLevel: 0,
                                     withBytes: bytes.baseAddress!, bytesPerRow: 4)
            }
        }
        if !asset.authoredMaterials.isEmpty && (surfaceSampler == nil || whiteTexture == nil) {
            throw CharacterNativePackage.PackageError.invalid("surface GPU allocation")
        }
        
        // 初始化子系统
        self.boneSystem = BoneAnimationSystem(device: device)
        self.blendShapes = BlendShapeSystem(device: device)
        self.physics = VerletPhysicsEngine(device: device)
        self.materials = PBRMaterialSystem(device: device)
        self.lightingEffects = LightingEffectsManager(device: device)
        
        // 创建缓冲区
        createBuffers()
        
        // 设置默认光源
        setupDefaultLighting()
        updateLightingBuffer()
        
        // 加载已验证资产包中的 authored LOD0；生产路径不生成程序化角色模型。
        self.characterMesh = asset.mesh(forLOD: 0)
        self.lodMeshes = Dictionary(
            uniqueKeysWithValues: asset.availableLODLevels.compactMap { lodLevel in
                asset.mesh(forLOD: lodLevel).map { (lodLevel, $0) }
            }
        )
        guard characterMesh != nil else {
            throw CharacterAssetError.missingBaseLOD
        }
        
        // 初始化物理系统
        if authoredRigPlayer == nil {
            setupPhysics()
        } else if let hair = characterMesh?.getMesh(.hair) {
            forelockWind = try ForelockWind(hair: hair, device: device)
        }
    }
    
    /// 创建 GPU 缓冲区
    private func createBuffers() {
        lightingBuffer = device.makeBuffer(
            length: MemoryLayout<LightingUniforms>.stride,
            options: .storageModeShared
        )
    }
    
    private func setupDefaultLighting() {
        func directional(_ direction: SIMD3<Float>, color: SIMD3<Float>, intensity: Float) -> Light {
            Light(type: .directional, position: normalize(direction), color: color, intensity: intensity)
        }

        if usesAuthoredSurfaces {
            // Keep the shadow key first. A low side light picks out the silk
            // ridges, and a broad cool return separates the knot from the back.
            // Walking uses the sun and sky in updateLightingBuffer instead.
            lights = [
                directional([-0.28, 0.56, -1], color: [1, 0.95, 0.92], intensity: 1.51),
                directional([0.74, 0.25, -0.68], color: [0.79, 0.83, 0.96], intensity: 0.63),
                directional([-1, 0.42, 0.44], color: [1, 0.95, 0.92], intensity: 4.96),
                directional([0.16, 0.9, 1], color: [0.79, 0.83, 0.96], intensity: 1.19)
            ]
        } else {
            lights = [
                directional([0.5, 1, 0.3], color: [1, 0.95, 0.9], intensity: 1.2),
                directional([-0.3, 0.5, -0.5], color: [0.6, 0.7, 0.9], intensity: 0.4)
            ]
        }
    }

    private func selectLOD(preferredLOD: Int) {
        guard let mesh = lodMeshes[preferredLOD] else { return }
        characterMesh = mesh
        currentLOD = preferredLOD
    }
    
    /// 设置物理系统
    private func setupPhysics() {
        physics.setupHairSystem(
            strandCount: qualityPreset.hairStrandCount,
            segmentsPerStrand: 8
        )
        physics.setupClothSystem(resolution: qualityPreset.clothResolution, layer: 0)
        physics.setupClothSystem(resolution: qualityPreset.clothResolution, layer: 1)
    }

    
    // MARK: - Update
    
    /// 更新角色
    ///
    /// Shows her `time` seconds into the ambience, `seconds` after the previous frame, travelling as `traveller`
    /// travels and turned to look as `gaze` turns her. The authored rig's pose follows from the time, the traveller
    /// and the gaze alone. What moves by steps of time, the procedural rig with its physics and the effects, moves on
    /// only by `seconds` that are a duration: a Verlet step of no time would still carry its particles on. `time` is a
    /// finite number of seconds, as the ambience's clock keeps it.
    public func update(time: Double, seconds: Float, traveller: TravellerPose, gaze: GazePose) {
        update(time: time, seconds: seconds, traveller: traveller, gaze: gaze, drape: .openAir)
    }

    func update(time: Double, seconds: Float, traveller: TravellerPose, gaze: GazePose, drape: ChapterDrape) {
        precondition(time.isFinite, "the ambience's time is a number of seconds")
        self.time = Float(time)
        eyelids = drape.eyelids
        stageWeights = drape.stageWeights
        lipPress = drape.lipPress
        if awakening != drape.awakening || blush != drape.blush || irisTravel != drape.irisTravel {
            awakening = drape.awakening
            blush = drape.blush
            irisTravel = drape.irisTravel
            updateLightingBuffer()
        }
        authoredRigPlayer?.show(time: time, traveller: traveller, gaze: gaze, swords: swordMoments,
                                defeatSeconds: defeatSeconds, drape: drape)
        guard seconds.isFinite, seconds > 0 else { return }

        if authoredRigPlayer == nil {
            // 更新骨骼动画、面部表情、物理模拟
            boneSystem.update(dt: seconds)
            blendShapes.update(dt: seconds)
            physics.update(dt: seconds)
            // 更新碰撞体位置
            if let boneMatrices = boneSystem.getBoneMatrices() {
                let matrices = extractMatrices(from: boneMatrices, count: boneSystem.bones.count)
                physics.updateCollisionSpheres(with: matrices)
            }
        }

        forelockWind?.advance(force: physics.windForce, turbulence: physics.windTurbulence, seconds: seconds)

        // 更新光照特效
        lightingEffects.update(dt: seconds)
        lightingEffects.setCharacterPosition(SIMD3<Float>(
            modelMatrix[3][0],
            modelMatrix[3][1],
            modelMatrix[3][2]
        ))
    }
    
    /// 从缓冲区提取矩阵
    private func extractMatrices(from buffer: MTLBuffer, count: Int) -> [simd_float4x4] {
        let pointer = buffer.contents().bindMemory(to: simd_float4x4.self, capacity: count)
        return Array(UnsafeBufferPointer(start: pointer, count: count))
    }
    
    /// 更新光照缓冲区
    private func updateLightingBuffer() {
        guard let buffer = lightingBuffer else { return }
        
        var lighting = LightingUniforms()
        lighting.ambientColor = ambientColor
        lighting.awakening = awakening
        lighting.blush = blush
        lighting.irisTravel = irisTravel
        lighting.rimLightIntensity = rimLightIntensity
        lighting.activeLightCount = Int32(min(lights.count, 4))
        
        // 填充光源
        if lights.count > 0 { lighting.lights.0 = LightUniforms(lights[0]) }
        if lights.count > 1 { lighting.lights.1 = LightUniforms(lights[1]) }
        if lights.count > 2 { lighting.lights.2 = LightUniforms(lights[2]) }
        if lights.count > 3 { lighting.lights.3 = LightUniforms(lights[3]) }
        
        if let daylight = walkDaylight {
            let court = daylight.isTrainingCourt
            lighting.courtLight = court ? 1 : 0
            lighting.lights.0 = LightUniforms(Light(type: .directional, position: daylight.direction,
                color: court ? SIMD3(1, 0.74, 0.47) : SIMD3(1, 0.84, 0.69), intensity: court ? 3.8 : 2.6))
            lighting.lights.1 = LightUniforms(Light(type: .directional, position: normalize(SIMD3<Float>(0.35, 0.9, -0.45)),
                color: court ? SIMD3(0.55, 0.78, 1) : SIMD3(0.71, 0.82, 1), intensity: court ? 0.61 : 0.48))
            if let layer = daylight.region {
                lighting.lights.0 = LightUniforms(Light(type: .directional, position: layer.sun,
                    color: layer.light, intensity: 1.12))
                lighting.lights.1 = LightUniforms(Light(type: .directional,
                    position: normalize(SIMD3<Float>(-0.25, 0.85, 0.35)), color: layer.fill, intensity: 0.68))
                lighting.ambientColor *= simd_min(layer.fill * 1.4, SIMD3<Float>(repeating: 1))
            }
            lighting.activeLightCount = 2
        }
        buffer.contents().copyMemory(
            from: &lighting,
            byteCount: MemoryLayout<LightingUniforms>.stride
        )
    }
    
    // MARK: - Render
    
    /// The camera filters fine strands at its actual raster size. The light
    /// always sees the original geometry and writes the whole shadow map.
    public enum RenderPass {
        case shadow
        case color(width: Int, height: Int, depth: MTLDepthStencilState, readOnlyDepth: MTLDepthStencilState)
    }

    /// 渲染角色
    /// - Parameters:
    ///   - encoder: 渲染命令编码器
    ///   - viewProjection: 视图投影矩阵
    ///   - cameraPosition: The main camera's eye, even when drawing her from her key light: her surfaces are lit
    ///     toward it, and Cloud Without Form erodes her along its lines of sight in every pass.
    ///   - pipelineForGroup: 可选的网格组渲染管线选择器（用于皮肤/头发/衣物等不同 shader）
    public func render(
        encoder: MTLRenderCommandEncoder,
        viewProjection: simd_float4x4,
        cameraPosition: SIMD3<Float>,
        pass: RenderPass,
        pipelineForGroup: ((MeshGroup) -> MTLRenderPipelineState?)? = nil
    ) {
        // Standalone draws have no animated scenery pass.
        render(encoder: encoder, viewProjection: viewProjection, cameraPosition: cameraPosition,
               pass: pass, localLight: walkDaylight?.region?.uniforms(eye: cameraPosition) ?? .init(),
               pipelineForGroup: pipelineForGroup)
    }

    func render(
        encoder: MTLRenderCommandEncoder,
        viewProjection: simd_float4x4,
        cameraPosition: SIMD3<Float>,
        pass: RenderPass,
        localLight: JourneyLighting.Uniforms,
        pipelineForGroup: ((MeshGroup) -> MTLRenderPipelineState?)? = nil
    ) {
        guard let mesh = characterMesh else { return }
        
        // 更新视图投影矩阵
        var uniforms = CharacterUniforms()
        uniforms.modelMatrix = modelMatrix
        uniforms.viewProjectionMatrix = viewProjection
        uniforms.normalMatrix = Self.normalMatrix(from: modelMatrix)
        uniforms.cameraPosition = cameraPosition
        uniforms.time = time
        uniforms.lidOverride = eyelids ?? -1
        uniforms.wearingFaceGuard = faceGuard == nil ? 0 : 1
        if let face = characterAsset.stageFace {
            uniforms.stageWeights = SIMD4(stageWeights, 1)
            uniforms.lipPress = lipPress
            encoder.setVertexBuffer(face.slots, offset: 0, index: 7)
            encoder.setVertexBuffer(face.targets, offset: 0, index: 8)
        } else {
            // Non-performing legacy previews have no face stream.
            var neutral = SIMD16<UInt32>.zero
            encoder.setVertexBytes(&neutral, length: MemoryLayout<UInt16>.stride, index: 7)
            encoder.setVertexBytes(&neutral, length: MemoryLayout<SIMD16<UInt32>>.stride, index: 8)
        }
        uniforms.groundContact = defeatSeconds == nil ? 0 : 1
        if case let .color(width, height, depth, _) = pass {
            precondition(width > 0 && height > 0)
            uniforms.viewportSize = SIMD2(Float(width), Float(height))
            encoder.setDepthStencilState(depth)
        }
        if let (feet, grade) = travelGround {
            uniforms.footing = feet.fit(grade, model: modelMatrix)
        }
        
        // Bind the same snapshot for the colour and shadow passes. Copy
        // the tips inline so the next frame can safely advance the springs.
        if currentLOD == 0, let wind = forelockWind {
            uniforms.forelockRange = wind.range
            encoder.setVertexBuffer(wind.slots, offset: 0, index: 4)
            wind.tips.withUnsafeBytes { data in
                if let base = data.baseAddress {
                    encoder.setVertexBytes(base, length: data.count, index: 5)
                }
            }
        } else {
            // The empty range makes both bindings inert on older outfits.
            var empty = SIMD4<Float>.zero
            encoder.setVertexBytes(&empty, length: MemoryLayout<SIMD4<Float>>.stride, index: 4)
            encoder.setVertexBytes(&empty, length: MemoryLayout<SIMD4<Float>>.stride, index: 5)
        }

        // 绑定通用缓冲区
        encoder.setVertexBytes(&uniforms, length: MemoryLayout<CharacterUniforms>.stride, index: 1)
        if let lightingBuffer {
            encoder.setFragmentBytes(lightingBuffer.contents(), length: lightingBuffer.length, index: 0)
        }
        encoder.setFragmentBuffer(materials.getMaterialBuffer(), offset: 0, index: 1)

        var region = localLight
        encoder.setFragmentBytes(&region, length: MemoryLayout<JourneyLighting.Uniforms>.stride, index: 8)
        var lamps = swordLamps
        encoder.setFragmentBytes(&lamps,length:MemoryLayout<SwordLamps>.stride,index:7)
        var shadow = shadowUniforms
        if let texture = shadowMapTexture {
            shadow.texelSize = SIMD2(1 / Float(texture.width), 1 / Float(texture.height))
        } else {
            shadow.strength = 0
        }
        encoder.setFragmentBytes(&shadow, length: MemoryLayout<ShadowUniforms>.stride, index: 3)
        encoder.setFragmentTexture(shadowMapTexture, index: 5)
        var scenery = walkDaylight?.sunShadow ?? ShadowUniforms()
        encoder.setFragmentBytes(&scenery, length: MemoryLayout<ShadowUniforms>.stride, index: 5)
        encoder.setFragmentTexture(walkDaylight?.shadow ?? shadowMapTexture, index: 6)
        encoder.setFragmentTexture(walkDaylight?.sky ?? whiteTexture, index: 7)

        // 绑定骨骼矩阵
        if let player = authoredRigPlayer {
            if let faceGuard {
                if let p = pipelineForGroup?(.ornaments) { encoder.setRenderPipelineState(p) }
                // A single transform drives the head attachment, so the
                // exported fitting need not assume a particular bone index.
                // The guard has a local index range, independent of the hair mesh.
                var attachment = uniforms
                attachment.forelockRange = .zero
                attachment.stageWeights = .zero
                attachment.lipPress = 0
                encoder.setVertexBytes(&attachment, length: MemoryLayout<CharacterUniforms>.stride, index: 1)
                var head = player.headSkin
                var collar = ChapterDrape.Draw()
                var finish = CharacterSurfaceUniforms(silverMask: faceGuard)
                var slot = Int32(materials.getMaterialIndex(for: .ornaments))
                encoder.setVertexBuffer(faceGuard.vertices, offset: 0, index: 0)
                encoder.setVertexBytes(&head, length: MemoryLayout<simd_float4x4>.stride, index: 2)
                encoder.setVertexBytes(&collar, length: MemoryLayout<ChapterDrape.Draw>.stride, index: 6)
                encoder.setFragmentBytes(&finish, length: MemoryLayout<CharacterSurfaceUniforms>.stride, index: 4)
                encoder.setFragmentBytes(&slot, length: MemoryLayout<Int32>.stride, index: 2)
                for index in 0...1 { encoder.setFragmentTexture(whiteTexture, index: index) }
                encoder.setFragmentTexture(faceGuard.gallery, index: 2)
                encoder.setFragmentSamplerState(surfaceSampler, index: 0)
                encoder.drawIndexedPrimitives(type: .triangle, indexCount: faceGuard.indexCount, indexType: .uint32,
                                              indexBuffer: faceGuard.triangles, indexBufferOffset: 0)
                encoder.setVertexBytes(&uniforms, length: MemoryLayout<CharacterUniforms>.stride, index: 1)
            }
            // Sixty matrices fit Metal's 4 KiB inline limit. Copy a frame's
            // pose so CPU animation cannot overwrite an in-flight GPU draw.
            encoder.setVertexBytes(player.buffer.contents(), length: player.buffer.length, index: 2)
        } else if let boneBuffer = boneSystem.getBoneMatrices() {
            encoder.setVertexBuffer(boneBuffer, offset: 0, index: 2)
        }
        
        // 绑定混合变形
        if let blendBuffer = blendShapes.getBlendShapeBuffer() {
            encoder.setVertexBuffer(blendBuffer, offset: 0, index: 3)
        }
        
        func draw(_ group: MeshGroup, tassels: Bool = false) {
            if let p = pipelineForGroup?(group) { encoder.setRenderPipelineState(p) }
            renderMeshGroup(encoder: encoder, mesh: mesh, group: group, lens: cameraPosition, pass: pass, tassels: tassels)
        }
        for group: MeshGroup in [.body, .face, .innerRobe, .outerRobe] { draw(group) }
        // Neither silk filaments nor loose lengths write depth. The dense
        // lengths sit behind the drops in head space, so blend the far layer
        // first. Opaque jewellery and the cap keep their normal depth tests.
        if !inPlainClothes { draw(.ornaments) }
        guard !inPlainClothes, let player = authoredRigPlayer else {
            draw(.hair)
            return
        }
        if case .color = pass, player.seesNape(from: cameraPosition, model: modelMatrix) {
            draw(.ornaments, tassels: true)
            draw(.hair)
        } else {
            draw(.hair)
            draw(.ornaments, tassels: true)
        }
    }

    /// 渲染单个网格组
    private func renderMeshGroup(encoder: MTLRenderCommandEncoder, mesh: CharacterMeshCollection, group: MeshGroup,
                                 lens: SIMD3<Float>, pass: RenderPass, tassels: Bool) {
        guard let meshData = mesh.getMesh(group) else { return }
        precondition(!meshData.submeshes.isEmpty, "Verified character runtime meshes must carry submesh draw ranges")
        
        // 绑定顶点缓冲区
        let binding = walkDaylight?.seatedVertices ?? meshData.vertices
        encoder.setVertexBuffer(binding, offset: 0, index: 0)
        
        var boundDrape: ChapterDrape.Draw?
        var readingDepth = false
        for submesh in meshData.submeshes {
            if let player = authoredRigPlayer {
                let follows = group == .hair && player.nape.z > 0 && HairLayers.followsCollar(submesh.id)
                var drape = ChapterDrape.Draw(shape: follows ? player.nape : .zero)
                if player.skirt.w > 0, ChapterDrape.lowerLayers.contains(submesh.id) { drape.shape = player.skirt }
                if player.sleeve.wrist.w > 0, ChapterDrape.rightSleeve.contains(submesh.id) { drape = player.sleeve }
                if player.leftSleeve.wrist.w > 0, ChapterDrape.leftSleeve.contains(submesh.id) {
                    drape = player.leftSleeve
                }
                if drape != boundDrape {
                    encoder.setVertexBytes(&drape, length: MemoryLayout<ChapterDrape.Draw>.stride, index: 6)
                    boundDrape = drape
                }
            }
            let authored = characterAsset.authoredMaterials[submesh.materialId]
            if group == .ornaments, (authored?.coverage == .tassel) != tassels { continue }
            if let original = authored {
                let material = inPlainClothes ? original.dressedForTravel() : original
                if group == .hair || tassels, case let .color(_, _, depth, readOnly) = pass {
                    // Transparent lengths alternate with solid cards. Restore
                    // depth writes at each boundary, including before the bangs.
                    let layered = tassels || HairLayers.readsDepthOnly(part: submesh.id, material: material)
                    if readingDepth != layered {
                        encoder.setDepthStencilState(layered ? readOnly : depth)
                        readingDepth = layered
                    }
                }
                var surface = CharacterSurfaceUniforms(material)
                if walkway?.id == .wedding { surface.dressForCeremony(material) }
                if faceGuard != nil { surface.dressForArena(material) }
                if group == .hair {
                    surface.fibreVariance = HairLayers.fibreVariance(part: submesh.id)
                    surface.isForelock = submesh.id == HairLayers.forelocks ? 1 : 0
                }
                surface.cloudDissolve = cloudDissolve
                surface.cloudLens = lens
                surface.cloudCentre = middle
                encoder.setFragmentBytes(&surface, length: MemoryLayout<CharacterSurfaceUniforms>.stride, index: 4)
                encoder.setFragmentTexture(material.albedo ?? whiteTexture, index: 0)
                encoder.setFragmentTexture(material.detail ?? whiteTexture, index: 1)
                encoder.setFragmentTexture(material.skinResponse ?? whiteTexture, index: 2)
                encoder.setFragmentSamplerState(surfaceSampler, index: 0)
            }
            guard let materialGroup = characterAsset.materialGroup(
                for: submesh.materialId,
                defaultGroup: group
            ) else {
                preconditionFailure("Verified character runtime mesh references an unknown material id: \(submesh.materialId)")
            }
            var materialIndex = Int32(materials.getMaterialIndex(for: materialGroup))
            encoder.setFragmentBytes(&materialIndex, length: MemoryLayout<Int32>.stride, index: 2)

            encoder.drawIndexedPrimitives(
                type: .triangle,
                indexCount: submesh.indexCount,
                indexType: .uint32,
                indexBuffer: meshData.indices,
                indexBufferOffset: submesh.indexStart * MemoryLayout<UInt32>.stride
            )
        }
        if readingDepth, case let .color(_, _, depth, _) = pass {
            encoder.setDepthStencilState(depth)
        }
    }

    private static func normalMatrix(from model: simd_float4x4) -> simd_float3x3 {
        let m3 = simd_float3x3(columns: (
            SIMD3<Float>(model.columns.0.x, model.columns.0.y, model.columns.0.z),
            SIMD3<Float>(model.columns.1.x, model.columns.1.y, model.columns.1.z),
            SIMD3<Float>(model.columns.2.x, model.columns.2.y, model.columns.2.z)
        ))
        return simd_transpose(simd_inverse(m3))
    }
    
    // MARK: - Animation Control
    
    /// 设置动画状态
    /// The procedural rig's state. The authored rig has no states: it is posed from the traveller in `update`.
    public func setAnimationState(_ state: BoneAnimationSystem.AnimationState) {
        boneSystem.transitionTo(state)
    }
    
    /// 设置表情
    public func setExpression(_ expression: BlendShapeSystem.Expression, weight: Float = 1.0) {
        blendShapes.setExpression(expression, weight: weight)
    }
    
    /// 触发眨眼
    public func triggerBlink() {
        blendShapes.triggerBlink()
    }
    
    // MARK: - Physics Control
    
    /// 设置风力
    public func setWind(direction: SIMD3<Float>, strength: Float) {
        physics.setWind(direction: direction, strength: strength)
    }
    
    /// 设置风力湍流
    public func setWindTurbulence(_ turbulence: Float) {
        physics.setWindTurbulence(turbulence)
    }
    
    // MARK: - Material Control
    
    /// 设置材质
    public func setMaterial(_ material: PBRMaterial, for group: MeshGroup) {
        materials.setMaterial(material, for: group)
    }
    
    // MARK: - Lighting Control
    
    /// 添加光源
    public func addLight(_ light: Light) {
        if lights.count < 4 {
            lights.append(light)
        }
    }
    
    /// 移除所有光源
    public func clearLights() {
        lights.removeAll()
    }
    
    // MARK: - Spiritual Energy Control
    
    /// 设置灵力强度 (影响灵气粒子效果)
    public func setSpiritualEnergy(_ energy: Float) {
        lightingEffects.setSpiritualEnergy(energy)
    }
    
    /// 获取灵气粒子数
    public var spiritualParticleCount: Int {
        return lightingEffects.particleSystem.activeParticleCount
    }
    
    // MARK: - Post-Processing Control
    
    /// 启用/禁用 Bloom
    public func setBloomEnabled(_ enabled: Bool) {
        lightingEffects.setBloomEnabled(enabled)
    }
    
    /// 设置 Bloom 强度
    public func setBloomIntensity(_ intensity: Float) {
        lightingEffects.setBloomIntensity(intensity)
    }
    
    /// 启用/禁用阴影
    public func setShadowEnabled(_ enabled: Bool) {
        lightingEffects.setShadowEnabled(enabled)
    }
    
    // MARK: - Debug Info
    
    /// 获取当前顶点数
    public var totalVertexCount: Int {
        return characterMesh?.totalVertexCount ?? 0
    }
    
    /// 获取当前骨骼数
    public var boneCount: Int {
        return authoredRigPlayer?.rig.bones.count ?? boneSystem.bones.count
    }
    
    /// 获取当前表情数
    public var expressionCount: Int {
        return authoredRigPlayer == nil ? BlendShapeSystem.Expression.allCases.count : 0
    }
    
    /// 获取头发粒子数
    public var hairParticleCount: Int {
        return physics.hairParticleCount
    }
    
    /// 获取衣物粒子数
    public var clothParticleCount: Int {
        return physics.clothParticleCount
    }
}
