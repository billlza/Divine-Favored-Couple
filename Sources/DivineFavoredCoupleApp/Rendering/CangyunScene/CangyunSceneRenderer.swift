// CangyunSceneRenderer.swift
// 苍云界程序化场景主渲染器
// Requirements: 1.1, 6.1, 8.1

import Metal
import MetalKit
import simd

/// 苍云界场景统一变量 (与 Metal 着色器对应)
/// 注意: 使用 SIMD4 确保与 Metal float4 对齐匹配
/// Metal float3 只有 12 字节，但 Swift SIMD3<Float> stride 是 16 字节
/// 因此使用 3 个 Float 代替 SIMD3 来匹配 Metal 的 float3
public struct CangyunSceneUniforms {
    var time: Float
    var timeOfDay: Float          // 0=午夜, 0.5=正午, 1=午夜
    var windDirection: SIMD2<Float>
    var windStrength: Float
    var _pad0: Float = 0          // 对齐填充
    var viewportSize: SIMD2<Float>
    var _pad1: SIMD2<Float> = .zero  // 对齐到 16 字节边界
    var sunDirection: SIMD4<Float>   // 使用 float4，w 分量忽略
    var sunColor: SIMD4<Float>       // 使用 float4，w 分量忽略
    var ambientColor: SIMD4<Float>   // 使用 float4，w 分量忽略
    var fogDensity: Float
    var _pad2_0: Float = 0           // 对齐填充 (替代 SIMD3，匹配 Metal float3)
    var _pad2_1: Float = 0           // 对齐填充
    var _pad2_2: Float = 0           // 对齐填充
    var fogColor: SIMD4<Float>       // 使用 float4，w 分量忽略
    var cloudDensity: Float
    var cloudHeight: Float
    var _pad3: SIMD2<Float> = .zero  // 对齐填充
    
    public init() {
        time = 0
        timeOfDay = 0.38  // 清晨偏金
        windDirection = SIMD2<Float>(0.85, 0.2)
        windStrength = 0.35
        viewportSize = SIMD2<Float>(1920, 1080)
        sunDirection = SIMD4<Float>(normalize(SIMD3<Float>(0.35, 0.85, 0.25)), 0)
        sunColor = SIMD4<Float>(1.0, 0.92, 0.78, 0)
        ambientColor = SIMD4<Float>(0.22, 0.26, 0.34, 0)
        fogDensity = 0.28
        fogColor = SIMD4<Float>(0.48, 0.52, 0.62, 0)
        cloudDensity = 0.72
        cloudHeight = 0.5
    }
}

/// 山脉层数据 (与 Metal 着色器对应)
/// 注意: 使用 SIMD4 确保与 Metal float4 对齐匹配
public struct MountainLayerData {
    var depth: Float              // 0=最远, 1=最近
    var heightScale: Float        // 山峰高度
    var noiseFrequency: Float     // 噪声频率
    var noiseLacunarity: Float    // 噪声倍频
    var noisePersistence: Float   // 噪声持续度
    var noiseOctaves: Int32       // 噪声八度
    var _pad0: SIMD2<Float> = .zero  // 对齐到 16 字节边界
    var baseColor: SIMD4<Float>   // xyz = 颜色, w = 忽略
    var atmosphericTint: SIMD4<Float>  // xyz = 颜色, w = 忽略
    var swayAmount: Float         // 风动幅度
    var _pad1: Float = 0          // 对齐填充
    var _pad2: SIMD2<Float> = .zero  // 对齐填充
}

/// 建筑数据 (与 Metal 着色器对应)
/// 注意: 与 Metal BuildingData 结构体对齐匹配
public struct BuildingData {
    var type: Int32               // 建筑类型
    var _pad0: Float = 0          // 对齐填充
    var position: SIMD2<Float>    // 位置 (归一化)
    var scale: Float              // 缩放
    var depth: Float              // 深度
    var rotation: Float           // 旋转
    var _pad1: Float = 0          // 对齐填充
    var _pad2: SIMD4<Float> = .zero  // 对齐到 32 字节
}

/// 建筑类型
public enum BuildingType: Int32, CaseIterable, Sendable {
    case mainHall = 0        // 宗门大殿
    case masterPeak = 1      // 宗主峰
    case alchemyPavilion = 2 // 炼丹房
    case trainingGround = 3  // 演武场
    case scriptureLibrary = 4 // 藏经阁
    case playerHut = 5       // 小破屋
}

/// 水体类型 (Task 7.5)
public enum WaterBodyType: Int32 {
    case lake = 0       // 山间湖泊
    case waterfall = 1  // 悬崖瀑布
    case stream = 2     // 溪流
}

/// 水体数据 (Task 7.5)
public struct WaterBodyData {
    var type: Int32               // 水体类型
    var position: SIMD2<Float>    // 位置 (归一化)
    var size: SIMD2<Float>        // 大小
    var depth: Float              // 深度层级
    var flowDirection: SIMD2<Float>  // 流向 (溪流/瀑布)
    var _padding: SIMD2<Float> = .zero
}

/// 连接结构类型 (Task 6.5)
public enum ConnectionType: Int32 {
    case bridge = 0     // 石桥
    case stairs = 1     // 石阶
    case railing = 2    // 栏杆
}

/// 连接结构数据 (Task 6.5)
public struct ConnectionStructureData {
    var type: Int32
    var start: SIMD2<Float>
    var end: SIMD2<Float>
    var param1: Float   // width/height
    var param2: Float   // archHeight/stepCount/postSpacing
    var _padding: SIMD3<Float> = .zero
}

/// 季节
public enum Season: Int {
    case spring = 0  // 春 - 樱花
    case summer = 1  // 夏 - 萤火
    case autumn = 2  // 秋 - 落叶
    case winter = 3  // 冬 - 雪花
}

/// NPC 活动类型 (Task 10.5)
public enum NPCActivity: Int32 {
    case standing = 0    // 站立
    case meditating = 1  // 打坐
    case practicing = 2  // 练剑
}

/// NPC 数据 (Task 10.5)
public struct NPCData {
    var position: SIMD2<Float>    // 位置 (归一化)
    var activity: Int32           // 活动类型
    var animPhase: Float          // 动画相位 (0-1)
    var direction: Float          // 朝向 (-1=左, 1=右)
    var depth: Float              // 深度层级
    var _padding: SIMD3<Float> = .zero
}

/// 场景质量等级 (Task 12.1)
public enum SceneQualityLevel: Int {
    case low = 0       // 低 - 减少粒子，简化云
    case medium = 1    // 中 - 平衡
    case high = 2      // 高 - 完整效果
    case ultra = 3     // 极高 - 最大粒子数
}

/// 性能监控数据 (Task 12.1)
public struct PerformanceMetrics {
    var frameTime: Float = 0          // 当前帧时间 (ms)
    var averageFrameTime: Float = 0   // 平均帧时间 (ms)
    var fps: Float = 60               // 当前 FPS
    var particleCount: Int = 0        // 活跃粒子数
    var qualityLevel: SceneQualityLevel = .high
}

/// 全屏四边形顶点
private struct FullscreenVertex {
    var position: SIMD2<Float>
    var uv: SIMD2<Float>
}

/// 苍云界程序化场景渲染器
public final class CangyunSceneRenderer {
    
    // MARK: - Properties
    
    private let device: MTLDevice
    private let commandQueue: MTLCommandQueue
    
    // 渲染管线
    private var skyPipelineState: MTLRenderPipelineState?
    private var mountainPipelineState: MTLRenderPipelineState?
    private var cloudPipelineState: MTLRenderPipelineState?
    private var buildingPipelineState: MTLRenderPipelineState?
    private var waterPipelineState: MTLRenderPipelineState?
    private var waterfallPipelineState: MTLRenderPipelineState?
    private var particlePipelineState: MTLRenderPipelineState?
    private var npcPipelineState: MTLRenderPipelineState?
    private var vignettePipelineState: MTLRenderPipelineState?
    
    // 缓冲区
    private var uniformBuffer: MTLBuffer?
    private var fullscreenVertexBuffer: MTLBuffer?
    private var mountainLayerBuffers: [MTLBuffer] = []
    private var buildingBuffers: [MTLBuffer] = []
    
    // 场景状态
    public var uniforms = CangyunSceneUniforms()
    public var season: Season = .spring
    
    // 山脉层配置
    private var mountainLayers: [MountainLayerData] = []
    
    // 建筑配置
    private var buildings: [BuildingData] = []
    
    // 水体配置 (Task 7.5)
    private var waterBodies: [WaterBodyData] = []
    private var waterBodyBuffers: [MTLBuffer] = []
    
    // 连接结构配置 (Task 6.5)
    private var connections: [ConnectionStructureData] = []
    private var connectionBuffers: [MTLBuffer] = []
    
    // NPC 配置 (Task 10.5)
    private var npcs: [NPCData] = []
    private var npcBuffers: [MTLBuffer] = []
    
    // 粒子系统 (Task 9)
    private var particlePool: SceneParticlePool?
    private var particleSpriteTexture: MTLTexture?
    
    // 性能监控 (Task 12)
    private var performanceMetrics = PerformanceMetrics()
    private var frameTimeHistory: [Float] = []
    private let frameTimeHistorySize = 30
    private var lastFrameTime: CFAbsoluteTime = 0
    public var qualityLevel: SceneQualityLevel = .high {
        didSet { applyQualitySettings() }
    }
    
    // 时间
    private var elapsedTime: Float = 0
    
    // MARK: - Debug
    
    enum DebugStage: Int {
        case sky
        case mountains
        case clouds
        case buildings
        case water
        case npcs
        case particles
        case full
    }
    
    var debugStage: DebugStage = .sky
    var disableSkyDraw = true
    
    // MARK: - Initialization
    
    public init(device: MTLDevice) {
        self.device = device
        self.commandQueue = device.makeCommandQueue()!
        
        // Debug: 验证结构体大小与 Metal 对齐
        print("[CangyunScene] CangyunSceneUniforms stride: \(MemoryLayout<CangyunSceneUniforms>.stride) (expected: 144)")
        print("[CangyunScene] MountainLayerData stride: \(MemoryLayout<MountainLayerData>.stride) (expected: 80)")
        print("[CangyunScene] BuildingData stride: \(MemoryLayout<BuildingData>.stride) (expected: 48)")
        
        setupPipelines()
        setupMountainLayers()
        setupBuildings()
        setupWaterBodies()      // Task 7.5
        setupConnections()      // Task 6.5
        setupNPCs()             // Task 10.5
        setupParticlePool()     // Task 9
        setupBuffers()

        // 粒子 sprite（用于 fragment 采样，提高观感且保持 point-sprite 性能）
        particleSpriteTexture = createParticleSpriteTexture(size: 64)
    }

    /// 创建粒子 sprite（径向渐变 alpha）
    private func createParticleSpriteTexture(size: Int) -> MTLTexture? {
        let descriptor = MTLTextureDescriptor.texture2DDescriptor(
            pixelFormat: .rgba8Unorm,
            width: size,
            height: size,
            mipmapped: false
        )
        descriptor.usage = .shaderRead

        guard let texture = device.makeTexture(descriptor: descriptor) else { return nil }

        var pixels = [UInt8](repeating: 0, count: size * size * 4)
        let cx = Float(size) / 2.0
        let cy = Float(size) / 2.0
        let maxR = min(cx, cy)

        for y in 0..<size {
            for x in 0..<size {
                let dx = Float(x) - cx
                let dy = Float(y) - cy
                let d = sqrt(dx * dx + dy * dy) / maxR
                let t = max(0.0, 1.0 - d)
                let a = UInt8(max(0, min(255, Int(t * t * 255))))
                let i = (y * size + x) * 4
                pixels[i] = 255
                pixels[i + 1] = 255
                pixels[i + 2] = 255
                pixels[i + 3] = a
            }
        }

        texture.replace(
            region: MTLRegionMake2D(0, 0, size, size),
            mipmapLevel: 0,
            withBytes: pixels,
            bytesPerRow: size * 4
        )
        return texture
    }
    
    // MARK: - Setup
    
    private func setupPipelines() {
        guard let library = MetalLibraryLoader.loadLibrary(device: device) else {
            print("[CangyunScene] Failed to create Metal library")
            return
        }

        let vertexDescriptor = MTLVertexDescriptor()
        vertexDescriptor.attributes[0].format = .float2
        vertexDescriptor.attributes[0].offset = 0
        vertexDescriptor.attributes[0].bufferIndex = 0
        vertexDescriptor.attributes[1].format = .float2
        vertexDescriptor.attributes[1].offset = MemoryLayout<SIMD2<Float>>.stride
        vertexDescriptor.attributes[1].bufferIndex = 0
        vertexDescriptor.layouts[0].stride = MemoryLayout<FullscreenVertex>.stride
        vertexDescriptor.layouts[0].stepFunction = .perVertex
        vertexDescriptor.layouts[0].stepRate = 1
        
        // 检查着色器是否存在
        let skyVertex = library.makeFunction(name: "cangyunFullscreenVertex")
        let skyFragment = library.makeFunction(name: "cangyunSkyFragmentShader")
        print("[CangyunScene] skyVertex: \(skyVertex != nil ? "found" : "NOT FOUND")")
        print("[CangyunScene] skyFragment: \(skyFragment != nil ? "found" : "NOT FOUND")")
        
        guard skyVertex != nil && skyFragment != nil else {
            print("[CangyunScene] Required shaders not found!")
            return
        }
        
        // 天空管线
        do {
            let descriptor = MTLRenderPipelineDescriptor()
            descriptor.vertexFunction = skyVertex
            descriptor.fragmentFunction = skyFragment
            descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
            descriptor.depthAttachmentPixelFormat = .invalid
            descriptor.rasterSampleCount = 1
            descriptor.vertexDescriptor = vertexDescriptor
            
            skyPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
        } catch {
            print("[CangyunScene] Failed to create sky pipeline: \(error)")
        }
        
        // 山脉管线
        if let mountainFragment = library.makeFunction(name: "cangyunMountainFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = mountainFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                mountainPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create mountain pipeline: \(error)")
            }
        }
        
        // 云海管线
        if let cloudFragment = library.makeFunction(name: "cangyunCloudFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = cloudFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                cloudPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create cloud pipeline: \(error)")
            }
        }
        
        // 建筑管线
        if let buildingFragment = library.makeFunction(name: "cangyunBuildingFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = buildingFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                buildingPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create building pipeline: \(error)")
            }
        }
        
        // 水面管线
        if let waterFragment = library.makeFunction(name: "cangyunWaterFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = waterFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                waterPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create water pipeline: \(error)")
            }
        }
        
        // 瀑布管线
        if let waterfallFragment = library.makeFunction(name: "cangyunWaterfallFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = waterfallFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                waterfallPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create waterfall pipeline: \(error)")
            }
        }
        
        // NPC 管线 (Task 10.5)
        if let npcFragment = library.makeFunction(name: "cangyunNPCFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = skyVertex
                descriptor.fragmentFunction = npcFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .oneMinusSourceAlpha
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                descriptor.vertexDescriptor = vertexDescriptor
                
                npcPipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create NPC pipeline: \(error)")
            }
        }
        
        // 粒子管线 (Task 9)
        if let particleVertex = library.makeFunction(name: "cangyunParticleVertexShader"),
           let particleFragment = library.makeFunction(name: "cangyunParticleFragmentShader") {
            do {
                let descriptor = MTLRenderPipelineDescriptor()
                descriptor.vertexFunction = particleVertex
                descriptor.fragmentFunction = particleFragment
                descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
                descriptor.colorAttachments[0].isBlendingEnabled = true
                descriptor.colorAttachments[0].sourceRGBBlendFactor = .sourceAlpha
                descriptor.colorAttachments[0].destinationRGBBlendFactor = .one  // 加法混合
                descriptor.depthAttachmentPixelFormat = .invalid
                descriptor.rasterSampleCount = 1
                
                // 粒子顶点描述符
                let vertexDescriptor = MTLVertexDescriptor()
                vertexDescriptor.attributes[0].format = .float2  // position
                vertexDescriptor.attributes[0].offset = 0
                vertexDescriptor.attributes[0].bufferIndex = 0
                vertexDescriptor.attributes[1].format = .float2  // velocity
                vertexDescriptor.attributes[1].offset = MemoryLayout<SIMD2<Float>>.stride
                vertexDescriptor.attributes[1].bufferIndex = 0
                vertexDescriptor.attributes[2].format = .float4  // color
                vertexDescriptor.attributes[2].offset = MemoryLayout<SIMD2<Float>>.stride * 2
                vertexDescriptor.attributes[2].bufferIndex = 0
                vertexDescriptor.attributes[3].format = .float   // size
                vertexDescriptor.attributes[3].offset = MemoryLayout<SIMD2<Float>>.stride * 2 + MemoryLayout<SIMD4<Float>>.stride
                vertexDescriptor.attributes[3].bufferIndex = 0
                vertexDescriptor.attributes[4].format = .float   // life
                vertexDescriptor.attributes[4].offset = MemoryLayout<SIMD2<Float>>.stride * 2 + MemoryLayout<SIMD4<Float>>.stride + MemoryLayout<Float>.stride
                vertexDescriptor.attributes[4].bufferIndex = 0
                vertexDescriptor.attributes[5].format = .int     // type
                vertexDescriptor.attributes[5].offset = MemoryLayout<SIMD2<Float>>.stride * 2 + MemoryLayout<SIMD4<Float>>.stride + MemoryLayout<Float>.stride * 2
                vertexDescriptor.attributes[5].bufferIndex = 0
                vertexDescriptor.layouts[0].stride = MemoryLayout<SceneParticle>.stride
                vertexDescriptor.layouts[0].stepFunction = .perVertex
                
                descriptor.vertexDescriptor = vertexDescriptor
                
                particlePipelineState = try device.makeRenderPipelineState(descriptor: descriptor)
            } catch {
                print("[CangyunScene] Failed to create particle pipeline: \(error)")
            }
        }
        
        print("[CangyunScene] Pipelines setup complete")
    }

    
    /// 配置 8 层山脉
    private func setupMountainLayers() {
        mountainLayers = [
            // L0: 极远天际线 - 最淡最蓝
            MountainLayerData(
                depth: 0.0,
                heightScale: 0.18,
                noiseFrequency: 0.8,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 3,
                baseColor: SIMD4<Float>(0.2, 0.26, 0.38, 0),
                atmosphericTint: SIMD4<Float>(0.55, 0.6, 0.78, 0),
                swayAmount: 0.0
            ),
            // L1: 远山剪影
            MountainLayerData(
                depth: 0.15,
                heightScale: 0.26,
                noiseFrequency: 1.0,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 4,
                baseColor: SIMD4<Float>(0.16, 0.22, 0.34, 0),
                atmosphericTint: SIMD4<Float>(0.42, 0.5, 0.66, 0),
                swayAmount: 0.01
            ),
            // L2: 中远山脊
            MountainLayerData(
                depth: 0.3,
                heightScale: 0.32,
                noiseFrequency: 1.2,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 4,
                baseColor: SIMD4<Float>(0.12, 0.18, 0.28, 0),
                atmosphericTint: SIMD4<Float>(0.36, 0.44, 0.56, 0),
                swayAmount: 0.02
            ),
            // L3: 宗门所在山脉 (主山)
            MountainLayerData(
                depth: 0.45,
                heightScale: 0.42,
                noiseFrequency: 1.5,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 5,
                baseColor: SIMD4<Float>(0.1, 0.14, 0.2, 0),
                atmosphericTint: SIMD4<Float>(0.32, 0.38, 0.48, 0),
                swayAmount: 0.03
            ),
            // L4: 近景山峰
            MountainLayerData(
                depth: 0.6,
                heightScale: 0.3,
                noiseFrequency: 1.8,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 5,
                baseColor: SIMD4<Float>(0.1, 0.12, 0.15, 0),
                atmosphericTint: SIMD4<Float>(0.3, 0.35, 0.4, 0),
                swayAmount: 0.04
            ),
            // L5: 前景山石
            MountainLayerData(
                depth: 0.75,
                heightScale: 0.2,
                noiseFrequency: 2.0,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 4,
                baseColor: SIMD4<Float>(0.08, 0.1, 0.12, 0),
                atmosphericTint: SIMD4<Float>(0.25, 0.28, 0.32, 0),
                swayAmount: 0.05
            ),
            // L6: 最近遮挡
            MountainLayerData(
                depth: 0.9,
                heightScale: 0.12,
                noiseFrequency: 2.5,
                noiseLacunarity: 2.0,
                noisePersistence: 0.5,
                noiseOctaves: 3,
                baseColor: SIMD4<Float>(0.05, 0.06, 0.08, 0),
                atmosphericTint: SIMD4<Float>(0.15, 0.18, 0.22, 0),
                swayAmount: 0.06
            ),
            // L7: 前景植被/树木轮廓
            MountainLayerData(
                depth: 1.0,
                heightScale: 0.08,
                noiseFrequency: 4.0,
                noiseLacunarity: 2.0,
                noisePersistence: 0.6,
                noiseOctaves: 3,
                baseColor: SIMD4<Float>(0.03, 0.04, 0.05, 0),
                atmosphericTint: SIMD4<Float>(0.1, 0.12, 0.15, 0),
                swayAmount: 0.08
            )
        ]
    }
    
    /// 配置苍云界建筑布局
    private func setupBuildings() {
        buildings = CangyunFacilityLayout.buildingFacilities.compactMap { item in
            guard let buildingType = item.buildingType else { return nil }
            return BuildingData(
                type: buildingType.rawValue,
                position: item.shaderAnchor,
                scale: item.scale,
                depth: item.depth,
                rotation: 0
            )
        }
    }
    
    /// 配置苍云界水体 (Task 7.5)
    private func setupWaterBodies() {
        waterBodies = [
            // 山间湖泊 - 宗门大殿前方
            WaterBodyData(
                type: WaterBodyType.lake.rawValue,
                position: SIMD2<Float>(0.45, 0.18),
                size: SIMD2<Float>(0.25, 0.08),
                depth: 0.55,
                flowDirection: SIMD2<Float>(0, 0)  // 湖泊无流向
            ),
            // 悬崖瀑布 - 宗主峰侧面
            WaterBodyData(
                type: WaterBodyType.waterfall.rawValue,
                position: SIMD2<Float>(0.28, 0.45),
                size: SIMD2<Float>(0.04, 0.15),
                depth: 0.42,
                flowDirection: SIMD2<Float>(0, -1)  // 向下流
            ),
            // 溪流 - 从瀑布流向湖泊
            WaterBodyData(
                type: WaterBodyType.stream.rawValue,
                position: SIMD2<Float>(0.32, 0.25),
                size: SIMD2<Float>(0.15, 0.03),
                depth: 0.52,
                flowDirection: SIMD2<Float>(1, -0.3)  // 向右下流
            ),
            // 小瀑布 - 藏经阁附近
            WaterBodyData(
                type: WaterBodyType.waterfall.rawValue,
                position: SIMD2<Float>(0.72, 0.38),
                size: SIMD2<Float>(0.025, 0.08),
                depth: 0.48,
                flowDirection: SIMD2<Float>(0, -1)
            )
        ]
    }
    
    /// 配置连接结构 (Task 6.5)
    private func setupConnections() {
        connections = [
            // 石桥 - 连接大殿和演武场
            ConnectionStructureData(
                type: ConnectionType.bridge.rawValue,
                start: SIMD2<Float>(0.58, 0.28),
                end: SIMD2<Float>(0.68, 0.28),
                param1: 0.03,   // 宽度
                param2: 0.02    // 拱高
            ),
            // 石阶 - 通往宗主峰
            ConnectionStructureData(
                type: ConnectionType.stairs.rawValue,
                start: SIMD2<Float>(0.38, 0.38),
                end: SIMD2<Float>(0.35, 0.52),
                param1: 0.025,  // 宽度
                param2: 12      // 台阶数
            ),
            // 石阶 - 通往藏经阁
            ConnectionStructureData(
                type: ConnectionType.stairs.rawValue,
                start: SIMD2<Float>(0.62, 0.35),
                end: SIMD2<Float>(0.65, 0.45),
                param1: 0.02,
                param2: 10
            ),
            // 栏杆 - 演武场边缘
            ConnectionStructureData(
                type: ConnectionType.railing.rawValue,
                start: SIMD2<Float>(0.62, 0.26),
                end: SIMD2<Float>(0.82, 0.26),
                param1: 0.015,  // 高度
                param2: 0.03    // 立柱间距
            ),
            // 石桥 - 跨越溪流
            ConnectionStructureData(
                type: ConnectionType.bridge.rawValue,
                start: SIMD2<Float>(0.38, 0.24),
                end: SIMD2<Float>(0.42, 0.24),
                param1: 0.02,
                param2: 0.015
            )
        ]
    }
    
    /// 配置苍云界 NPC 分布 (Task 10.5)
    private func setupNPCs() {
        npcs = [
            // 演武场练剑弟子 (3人)
            NPCData(
                position: SIMD2<Float>(0.68, 0.26),
                activity: NPCActivity.practicing.rawValue,
                animPhase: 0.0,
                direction: -1.0,
                depth: 0.55
            ),
            NPCData(
                position: SIMD2<Float>(0.74, 0.27),
                activity: NPCActivity.practicing.rawValue,
                animPhase: 0.3,
                direction: 1.0,
                depth: 0.56
            ),
            NPCData(
                position: SIMD2<Float>(0.71, 0.25),
                activity: NPCActivity.practicing.rawValue,
                animPhase: 0.6,
                direction: -1.0,
                depth: 0.57
            ),
            // 大殿前站岗 (2人)
            NPCData(
                position: SIMD2<Float>(0.44, 0.32),
                activity: NPCActivity.standing.rawValue,
                animPhase: 0.0,
                direction: 1.0,
                depth: 0.48
            ),
            NPCData(
                position: SIMD2<Float>(0.56, 0.32),
                activity: NPCActivity.standing.rawValue,
                animPhase: 0.0,
                direction: -1.0,
                depth: 0.48
            ),
            // 山路行走散修 (2人)
            NPCData(
                position: SIMD2<Float>(0.35, 0.28),
                activity: NPCActivity.standing.rawValue,
                animPhase: 0.2,
                direction: 1.0,
                depth: 0.52
            ),
            NPCData(
                position: SIMD2<Float>(0.62, 0.38),
                activity: NPCActivity.standing.rawValue,
                animPhase: 0.5,
                direction: -1.0,
                depth: 0.50
            ),
            // 藏经阁前打坐 (1人)
            NPCData(
                position: SIMD2<Float>(0.63, 0.45),
                activity: NPCActivity.meditating.rawValue,
                animPhase: 0.0,
                direction: 1.0,
                depth: 0.44
            ),
            // 宗主峰附近打坐 (1人)
            NPCData(
                position: SIMD2<Float>(0.32, 0.50),
                activity: NPCActivity.meditating.rawValue,
                animPhase: 0.4,
                direction: -1.0,
                depth: 0.42
            )
        ]
    }
    
    /// 初始化粒子系统 (Task 9)
    private func setupParticlePool() {
        let maxParticles = getMaxParticlesForQuality()
        particlePool = SceneParticlePool(device: device, maxParticles: maxParticles)
    }
    
    /// 根据质量等级获取最大粒子数 (Task 12.2)
    private func getMaxParticlesForQuality() -> Int {
        switch qualityLevel {
        case .low: return 1000
        case .medium: return 2500
        case .high: return 5000
        case .ultra: return 8000
        }
    }
    
    /// 应用质量设置 (Task 12.1)
    private func applyQualitySettings() {
        // 重建粒子池
        let maxParticles = getMaxParticlesForQuality()
        particlePool = SceneParticlePool(device: device, maxParticles: maxParticles)
        
        // 调整云密度
        switch qualityLevel {
        case .low:
            uniforms.cloudDensity = 0.3
        case .medium:
            uniforms.cloudDensity = 0.5
        case .high, .ultra:
            uniforms.cloudDensity = 0.6
        }
    }
    
    /// 创建缓冲区
    private func setupBuffers() {
        // 全屏四边形顶点缓冲区
        let quadVertices: [FullscreenVertex] = [
            FullscreenVertex(position: SIMD2<Float>(-1, -1), uv: SIMD2<Float>(0, 1)),
            FullscreenVertex(position: SIMD2<Float>( 1, -1), uv: SIMD2<Float>(1, 1)),
            FullscreenVertex(position: SIMD2<Float>(-1,  1), uv: SIMD2<Float>(0, 0)),
            FullscreenVertex(position: SIMD2<Float>(-1,  1), uv: SIMD2<Float>(0, 0)),
            FullscreenVertex(position: SIMD2<Float>( 1, -1), uv: SIMD2<Float>(1, 1)),
            FullscreenVertex(position: SIMD2<Float>( 1,  1), uv: SIMD2<Float>(1, 0))
        ]
        fullscreenVertexBuffer = device.makeBuffer(
            bytes: quadVertices,
            length: MemoryLayout<FullscreenVertex>.stride * quadVertices.count,
            options: .storageModeShared
        )

        // 统一变量缓冲区
        uniformBuffer = device.makeBuffer(
            length: MemoryLayout<CangyunSceneUniforms>.stride,
            options: .storageModeShared
        )
        
        // 山脉层缓冲区
        for layer in mountainLayers {
            var layerData = layer
            if let buffer = device.makeBuffer(
                bytes: &layerData,
                length: MemoryLayout<MountainLayerData>.stride,
                options: .storageModeShared
            ) {
                mountainLayerBuffers.append(buffer)
            }
        }
        
        // 建筑缓冲区
        for building in buildings {
            var buildingData = building
            if let buffer = device.makeBuffer(
                bytes: &buildingData,
                length: MemoryLayout<BuildingData>.stride,
                options: .storageModeShared
            ) {
                buildingBuffers.append(buffer)
            }
        }
        
        // 水体缓冲区 (Task 7.5)
        for waterBody in waterBodies {
            var waterData = waterBody
            if let buffer = device.makeBuffer(
                bytes: &waterData,
                length: MemoryLayout<WaterBodyData>.stride,
                options: .storageModeShared
            ) {
                waterBodyBuffers.append(buffer)
            }
        }
        
        // 连接结构缓冲区 (Task 6.5)
        for connection in connections {
            var connData = connection
            if let buffer = device.makeBuffer(
                bytes: &connData,
                length: MemoryLayout<ConnectionStructureData>.stride,
                options: .storageModeShared
            ) {
                connectionBuffers.append(buffer)
            }
        }
        
        // NPC 缓冲区 (Task 10.5)
        for npc in npcs {
            var npcData = npc
            if let buffer = device.makeBuffer(
                bytes: &npcData,
                length: MemoryLayout<NPCData>.stride,
                options: .storageModeShared
            ) {
                npcBuffers.append(buffer)
            }
        }
    }
    
    // MARK: - Update
    
    /// 更新场景状态
    public func update(dt: Float) {
        // Task 12.1: 性能监控
        let currentTime = CFAbsoluteTimeGetCurrent()
        if lastFrameTime > 0 {
            let frameTime = Float((currentTime - lastFrameTime) * 1000.0)
            updatePerformanceMetrics(frameTime: frameTime)
        }
        lastFrameTime = currentTime
        
        elapsedTime += dt
        uniforms.time = elapsedTime
        
        // 更新太阳方向 (基于时间)
        let sunAngle = (uniforms.timeOfDay - 0.25) * 2.0 * Float.pi
        let sunDir = normalize(SIMD3<Float>(
            cos(sunAngle) * 0.5,
            max(0.1, sin(sunAngle)),
            0.3
        ))
        uniforms.sunDirection = SIMD4<Float>(sunDir.x, sunDir.y, sunDir.z, 0)
        
        // 更新太阳颜色 (日出/日落偏暖)
        let dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay)
        let dawnDuskFactor = smoothstep(0.15, 0.25, uniforms.timeOfDay) - smoothstep(0.25, 0.35, uniforms.timeOfDay)
                           + smoothstep(0.65, 0.75, uniforms.timeOfDay) - smoothstep(0.75, 0.85, uniforms.timeOfDay)
        
        let sunCol = mix(
            SIMD3<Float>(0.3, 0.35, 0.5),  // 夜间
            mix(
                SIMD3<Float>(1.0, 0.95, 0.85),  // 日间
                SIMD3<Float>(1.0, 0.6, 0.3),    // 日出/日落
                dawnDuskFactor
            ),
            dayFactor
        )
        uniforms.sunColor = SIMD4<Float>(sunCol.x, sunCol.y, sunCol.z, 0)
        
        // 更新环境光
        let ambCol = mix(
            SIMD3<Float>(0.1, 0.12, 0.18),  // 夜间
            SIMD3<Float>(0.4, 0.45, 0.55),  // 日间
            dayFactor
        )
        uniforms.ambientColor = SIMD4<Float>(ambCol.x, ambCol.y, ambCol.z, 0)
        
        // 更新雾颜色
        let fogCol = mix(
            SIMD3<Float>(0.15, 0.18, 0.25),  // 夜间
            mix(
                SIMD3<Float>(0.6, 0.65, 0.75),  // 日间
                SIMD3<Float>(0.8, 0.6, 0.5),    // 日出/日落
                dawnDuskFactor * 0.5
            ),
            dayFactor
        )
        uniforms.fogColor = SIMD4<Float>(fogCol.x, fogCol.y, fogCol.z, 0)
        
        // 风向缓慢变化
        let windAngle = elapsedTime * 0.05
        uniforms.windDirection = SIMD2<Float>(cos(windAngle), sin(windAngle) * 0.3)
        
        // 更新统一变量缓冲区
        if let buffer = uniformBuffer {
            memcpy(buffer.contents(), &uniforms, MemoryLayout<CangyunSceneUniforms>.stride)
        }
        
        // Task 10.5: 更新 NPC 动画
        updateNPCs(dt: dt)
        
        // Task 9: 更新粒子系统
        updateParticles(dt: dt)
    }
    
    /// 更新 NPC 动画 (Task 10.5)
    private func updateNPCs(dt: Float) {
        for i in 0..<npcs.count {
            // 更新动画相位
            npcs[i].animPhase += dt * 0.5
            if npcs[i].animPhase > 1.0 {
                npcs[i].animPhase -= 1.0
            }
            
            // 更新缓冲区
            if i < npcBuffers.count {
                var npcData = npcs[i]
                memcpy(npcBuffers[i].contents(), &npcData, MemoryLayout<NPCData>.stride)
            }
        }
    }
    
    /// 更新粒子系统 (Task 9)
    private func updateParticles(dt: Float) {
        guard let pool = particlePool else { return }
        
        // 同步场景状态
        pool.timeOfDay = uniforms.timeOfDay
        pool.windDirection = uniforms.windDirection
        pool.windStrength = uniforms.windStrength
        pool.season = season.rawValue
        
        // 更新粒子
        pool.update(dt: dt)
        
        // 更新性能指标
        performanceMetrics.particleCount = pool.getActiveCount()
    }
    
    /// 更新性能指标 (Task 12.1)
    private func updatePerformanceMetrics(frameTime: Float) {
        performanceMetrics.frameTime = frameTime
        
        // 更新历史记录
        frameTimeHistory.append(frameTime)
        if frameTimeHistory.count > frameTimeHistorySize {
            frameTimeHistory.removeFirst()
        }
        
        // 计算平均帧时间
        let sum = frameTimeHistory.reduce(0, +)
        performanceMetrics.averageFrameTime = sum / Float(frameTimeHistory.count)
        performanceMetrics.fps = 1000.0 / performanceMetrics.averageFrameTime
        
        // Task 12.1: 自适应质量调整
        adaptQualityIfNeeded()
    }
    
    /// 自适应质量调整 (Task 12.1)
    private func adaptQualityIfNeeded() {
        // 只在有足够历史数据时调整
        guard frameTimeHistory.count >= frameTimeHistorySize else { return }
        
        let avgFrameTime = performanceMetrics.averageFrameTime
        
        // 帧时间超过 20ms (< 50 FPS) 降级
        if avgFrameTime > 20.0 && qualityLevel.rawValue > SceneQualityLevel.low.rawValue {
            qualityLevel = SceneQualityLevel(rawValue: qualityLevel.rawValue - 1) ?? .low
            frameTimeHistory.removeAll()
            print("[CangyunScene] Quality degraded to \(qualityLevel)")
        }
        // 帧时间低于 12ms (> 83 FPS) 升级
        else if avgFrameTime < 12.0 && qualityLevel.rawValue < SceneQualityLevel.ultra.rawValue {
            qualityLevel = SceneQualityLevel(rawValue: qualityLevel.rawValue + 1) ?? .ultra
            frameTimeHistory.removeAll()
            print("[CangyunScene] Quality upgraded to \(qualityLevel)")
        }
        
        performanceMetrics.qualityLevel = qualityLevel
    }
    
    // MARK: - Render
    
    /// 渲染完整场景
    public func render(encoder: MTLRenderCommandEncoder, viewportSize: CGSize) {
        uniforms.viewportSize = SIMD2<Float>(Float(viewportSize.width), Float(viewportSize.height))
        
        // 更新统一变量
        if let buffer = uniformBuffer {
            memcpy(buffer.contents(), &uniforms, MemoryLayout<CangyunSceneUniforms>.stride)
        }
        
        // 渲染顺序: 天空 → 远山 → 云海 → 建筑 → 水体 → NPC → 粒子
        renderSky(encoder: encoder)
        if debugStage == .sky { return }
        
        renderMountains(encoder: encoder)
        if debugStage == .mountains { return }
        
        renderClouds(encoder: encoder)
        if debugStage == .clouds { return }
        
        renderBuildings(encoder: encoder)
        if debugStage == .buildings { return }
        
        renderWaterBodies(encoder: encoder)
        if debugStage == .water { return }
        
        renderNPCs(encoder: encoder)
        if debugStage == .npcs { return }
        
        renderParticles(encoder: encoder)
    }
    
    /// 渲染天空
    private func renderSky(encoder: MTLRenderCommandEncoder) {
        if disableSkyDraw {
            return
        }
        guard let pipeline = skyPipelineState,
              let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
        encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
    }
    
    /// 渲染山脉
    private func renderMountains(encoder: MTLRenderCommandEncoder) {
        guard let pipeline = mountainPipelineState,
              let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
        encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
        
        // 从远到近渲染每层山脉
        for layerBuffer in mountainLayerBuffers {
            encoder.setFragmentBuffer(layerBuffer, offset: 0, index: 1)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        }
    }
    
    /// 渲染云海
    private func renderClouds(encoder: MTLRenderCommandEncoder) {
        guard let pipeline = cloudPipelineState,
              let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
        encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
    }
    
    /// 渲染建筑
    private func renderBuildings(encoder: MTLRenderCommandEncoder) {
        guard let pipeline = buildingPipelineState,
              let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
        encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
        
        // 按深度排序渲染建筑 (远到近)
        let sortedIndices = buildings.indices.sorted { buildings[$0].depth < buildings[$1].depth }
        
        for index in sortedIndices {
            guard index < buildingBuffers.count else { continue }
            encoder.setFragmentBuffer(buildingBuffers[index], offset: 0, index: 1)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        }
    }
    
    /// 渲染水体 (Task 7.5)
    private func renderWaterBodies(encoder: MTLRenderCommandEncoder) {
        guard let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        // 按深度排序 (远到近)
        let sortedIndices = waterBodies.indices.sorted { waterBodies[$0].depth < waterBodies[$1].depth }
        
        for index in sortedIndices {
            guard index < waterBodyBuffers.count else { continue }
            let waterBody = waterBodies[index]
            
            // 根据水体类型选择管线
            let pipeline: MTLRenderPipelineState?
            switch WaterBodyType(rawValue: waterBody.type) {
            case .lake, .stream:
                pipeline = waterPipelineState
            case .waterfall:
                pipeline = waterfallPipelineState
            default:
                pipeline = waterPipelineState
            }
            
            guard let activePipeline = pipeline else { continue }
            
            encoder.setRenderPipelineState(activePipeline)
            encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
            encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
            encoder.setFragmentBuffer(waterBodyBuffers[index], offset: 0, index: 1)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        }
    }
    
    /// 渲染 NPC (Task 10.5)
    private func renderNPCs(encoder: MTLRenderCommandEncoder) {
        guard let pipeline = npcPipelineState,
              let vertexBuffer = fullscreenVertexBuffer,
              let uniformBuffer = uniformBuffer else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(vertexBuffer, offset: 0, index: 0)
        encoder.setFragmentBuffer(uniformBuffer, offset: 0, index: 0)
        
        // 按深度排序 (远到近)
        let sortedIndices = npcs.indices.sorted { npcs[$0].depth < npcs[$1].depth }
        
        for index in sortedIndices {
            guard index < npcBuffers.count else { continue }
            
            // NPC 数据打包为 float4: x=posX, y=posY, z=activity, w=animPhase
            var npcFloat4 = SIMD4<Float>(
                npcs[index].position.x,
                npcs[index].position.y,
                Float(npcs[index].activity),
                npcs[index].animPhase
            )
            
            encoder.setFragmentBytes(&npcFloat4, length: MemoryLayout<SIMD4<Float>>.stride, index: 1)
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        }
    }
    
    /// 渲染粒子 (Task 9)
    private func renderParticles(encoder: MTLRenderCommandEncoder) {
        guard let pipeline = particlePipelineState,
              let uniformBuffer = uniformBuffer,
              let pool = particlePool,
              let particleBuffer = pool.getParticleBuffer() else { return }
        
        let activeCount = pool.getActiveCount()
        guard activeCount > 0 else { return }
        
        encoder.setRenderPipelineState(pipeline)
        encoder.setVertexBuffer(particleBuffer, offset: 0, index: 0)
        encoder.setVertexBuffer(uniformBuffer, offset: 0, index: 1)
        if let sprite = particleSpriteTexture {
            encoder.setFragmentTexture(sprite, index: 0)
        }
        encoder.drawPrimitives(type: .point, vertexStart: 0, vertexCount: activeCount)
    }
    
    // MARK: - Public API
    
    /// 设置时间 (0-1, 0=午夜, 0.5=正午)
    public func setTimeOfDay(_ time: Float) {
        uniforms.timeOfDay = max(0, min(1, time))
    }
    
    /// 设置风力
    public func setWind(direction: SIMD2<Float>, strength: Float) {
        uniforms.windDirection = normalize(direction)
        uniforms.windStrength = strength
    }
    
    /// 设置云密度
    public func setCloudDensity(_ density: Float) {
        uniforms.cloudDensity = max(0, min(1, density))
    }
    
    /// 设置雾密度
    public func setFogDensity(_ density: Float) {
        uniforms.fogDensity = max(0, min(1, density))
    }
    
    /// 设置季节
    public func setSeason(_ season: Season) {
        self.season = season
    }
    
    /// 获取性能指标 (Task 12.1)
    public func getPerformanceMetrics() -> PerformanceMetrics {
        return performanceMetrics
    }
    
    /// 手动设置质量等级 (Task 12.1)
    public func setQualityLevel(_ level: SceneQualityLevel) {
        qualityLevel = level
    }
    
    /// 发射粒子 (Task 9)
    public func emitParticles(type: SceneParticleType, position: SIMD2<Float>, count: Int) {
        particlePool?.emit(type: type, position: position, count: count)
    }
    
    // MARK: - Helpers
    
    private func smoothstep(_ edge0: Float, _ edge1: Float, _ x: Float) -> Float {
        let t = max(0, min(1, (x - edge0) / (edge1 - edge0)))
        return t * t * (3 - 2 * t)
    }
    
    private func mix(_ a: SIMD3<Float>, _ b: SIMD3<Float>, _ t: Float) -> SIMD3<Float> {
        return a * (1 - t) + b * t
    }
}
