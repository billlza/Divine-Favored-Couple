// ParallaxEngine.swift
// 视差引擎
// Requirements: 1.1, 1.2

import Foundation

/// 视差层状态
public struct ParallaxLayerState: Sendable, Equatable {
    /// 图层 ID
    public let layerId: String
    /// 当前 X 偏移（像素）
    public var offsetX: Float
    /// 当前 Y 偏移（像素）
    public var offsetY: Float
    /// 风动偏移（像素）
    public var windOffsetX: Float
    /// 风动偏移（像素）
    public var windOffsetY: Float
    
    public init(
        layerId: String,
        offsetX: Float = 0,
        offsetY: Float = 0,
        windOffsetX: Float = 0,
        windOffsetY: Float = 0
    ) {
        self.layerId = layerId
        self.offsetX = offsetX
        self.offsetY = offsetY
        self.windOffsetX = windOffsetX
        self.windOffsetY = windOffsetY
    }
    
    /// 总 X 偏移
    public var totalOffsetX: Float { offsetX + windOffsetX }
    /// 总 Y 偏移
    public var totalOffsetY: Float { offsetY + windOffsetY }
}

/// 视差引擎
public final class ParallaxEngine: @unchecked Sendable {
    
    /// 场景资产包
    private var scenePack: SceneAssetPack?
    
    /// 图层状态
    private var layerStates: [ParallaxLayerState] = []
    
    /// 当前视差偏移（用户交互产生）
    private var parallaxOffset: Vec2 = .zero
    
    /// 风场控制器引用（用于获取 windPhase）
    private weak var windController: WindController?
    
    public init() {}
    
    // MARK: - Public Methods
    
    /// 加载场景
    public func loadScene(_ pack: SceneAssetPack) {
        scenePack = pack
        
        // 初始化图层状态
        layerStates = pack.layers.map { layer in
            ParallaxLayerState(layerId: layer.layerId)
        }
    }
    
    /// 设置风场控制器
    public func setWindController(_ controller: WindController) {
        windController = controller
    }
    
    /// 更新视差偏移（用户交互）
    public func setParallaxOffset(_ offset: Vec2) {
        parallaxOffset = offset
    }
    
    /// 更新引擎状态
    /// - Parameter dt: 时间增量（秒）
    public func update(dt: Float) {
        guard let pack = scenePack else { return }
        
        // 更新每个图层
        for i in 0..<layerStates.count {
            let layer = pack.layers[i]
            
            // 计算视差滚动偏移
            let scrollSpeed = Float(layer.scrollSpeedPermille) / 1000.0
            layerStates[i].offsetX = parallaxOffset.floatX * scrollSpeed
            layerStates[i].offsetY = parallaxOffset.floatY * scrollSpeed
            
            // 计算风动偏移
            if layer.windFlags.affected, let wind = windController {
                let windOffset = wind.getOffset(for: layer.windFlags)
                layerStates[i].windOffsetX = windOffset.floatX
                layerStates[i].windOffsetY = windOffset.floatY
            } else {
                layerStates[i].windOffsetX = 0
                layerStates[i].windOffsetY = 0
            }
        }
    }
    
    /// 获取图层状态
    public func getLayerState(for layerId: String) -> ParallaxLayerState? {
        layerStates.first { $0.layerId == layerId }
    }
    
    /// 获取所有图层状态
    public func getAllLayerStates() -> [ParallaxLayerState] {
        layerStates
    }
    
    /// 获取图层数量
    public func getLayerCount() -> Int {
        layerStates.count
    }
    
    /// 验证场景是否有效（至少 6 层）
    public func isValidScene() -> Bool {
        guard let pack = scenePack else { return false }
        return pack.layers.count >= 6
    }
    
    /// 获取按深度排序的图层（远到近）
    public func getLayersSortedByDepth() -> [SceneLayer] {
        guard let pack = scenePack else { return [] }
        return pack.layers.sorted { $0.depthPermille < $1.depthPermille }
    }
    
    /// 重置所有偏移
    public func reset() {
        parallaxOffset = .zero
        for i in 0..<layerStates.count {
            layerStates[i].offsetX = 0
            layerStates[i].offsetY = 0
            layerStates[i].windOffsetX = 0
            layerStates[i].windOffsetY = 0
        }
    }
}
