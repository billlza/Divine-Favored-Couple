// SceneAssetLoader.swift
// 场景资产加载器
// Requirements: 8.2

import Foundation

/// 场景加载结果
public struct SceneLoadResult: Sendable {
    /// 加载的场景资产包
    public let pack: SceneAssetPack
    /// 加载来源
    public let source: AssetPackPathFinder.SearchLocation
    /// 加载耗时（毫秒）
    public let loadTimeMillis: Int64
    /// 是否使用了回退
    public let usedFallback: Bool
    /// 错误信息（如果有）
    public let warnings: [String]
    
    public init(
        pack: SceneAssetPack,
        source: AssetPackPathFinder.SearchLocation,
        loadTimeMillis: Int64,
        usedFallback: Bool = false,
        warnings: [String] = []
    ) {
        self.pack = pack
        self.source = source
        self.loadTimeMillis = loadTimeMillis
        self.usedFallback = usedFallback
        self.warnings = warnings
    }
}

/// 场景资产加载器
public actor SceneAssetLoader {
    
    /// 加载超时（毫秒）- 目标 2 秒
    public static let loadTimeoutMillis: Int64 = 2000
    
    /// 占位符场景 ID
    public static let placeholderSceneId = "placeholder"
    
    /// 已加载的场景缓存
    private var loadedScenes: [String: SceneAssetPack] = [:]
    
    public init() {}
    
    // MARK: - Public Methods
    
    /// 加载场景资产包
    /// - Parameters:
    ///   - packId: 资产包 ID
    ///   - version: 版本号
    /// - Returns: 加载结果
    public func loadScene(packId: String, version: String) async throws -> SceneLoadResult {
        let startTime = Date()
        var warnings: [String] = []
        let usedFallback = false
        
        // 检查缓存
        let cacheKey = "\(packId)@\(version)"
        if let cached = loadedScenes[cacheKey] {
            let loadTime = Int64(Date().timeIntervalSince(startTime) * 1000)
            return SceneLoadResult(
                pack: cached,
                source: .bundle,
                loadTimeMillis: loadTime,
                usedFallback: false
            )
        }
        
        // 查找资产包路径（严格模式：找不到就直接报错，不做粉色/placeholder 回退）
        guard let (packPath, source) = AssetPackPathFinder.findPackPath(packId: packId, version: version) else {
            throw AssetLoadError.packNotFound(packId: packId, version: version)
        }
        
        // 加载 scene.json
        let sceneJsonPath = packPath.appendingPathComponent("scene.json")
        
        do {
            let data = try Data(contentsOf: sceneJsonPath)
            let pack = try JSONDecoder().decode(SceneAssetPack.self, from: data)
            
            // 验证资产包
            let validationErrors = pack.validate()
            if !validationErrors.isEmpty {
                warnings.append(contentsOf: validationErrors)
            }
            
            // 缓存
            loadedScenes[cacheKey] = pack
            
            let loadTime = Int64(Date().timeIntervalSince(startTime) * 1000)
            
            return SceneLoadResult(
                pack: pack,
                source: source,
                loadTimeMillis: loadTime,
                usedFallback: usedFallback,
                warnings: warnings
            )
            
        } catch {
            // 解码失败：严格模式直接报错（不回退）
            throw AssetLoadError.decodeError(
                path: sceneJsonPath.path,
                packVersion: version,
                reason: error.localizedDescription
            )
        }
    }
    
    /// 预加载场景
    public func preloadScene(packId: String, version: String) async {
        _ = try? await loadScene(packId: packId, version: version)
    }
    
    /// 卸载场景
    public func unloadScene(packId: String, version: String) {
        let cacheKey = "\(packId)@\(version)"
        loadedScenes.removeValue(forKey: cacheKey)
    }
    
    /// 清除所有缓存
    public func clearCache() {
        loadedScenes.removeAll()
    }
    
    /// 获取已加载的场景数量
    public func getLoadedCount() -> Int {
        loadedScenes.count
    }
    
    // MARK: - Private Methods
    
    /// 创建占位符场景
    private func createPlaceholderPack(sceneId: String) -> SceneAssetPack {
        // 创建 6 层占位符
        let layers = (0..<6).map { i in
            SceneLayer(
                layerId: "L\(i)",
                textureFile: "placeholder_\(i).png",
                depthPermille: Int32(i * 200),
                scrollSpeedPermille: Int32(100 + i * 150),
                windFlags: .notAffected,
                blendMode: .normal,
                opacityPermille: 1000
            )
        }
        
        return SceneAssetPack(
            version: "0.0.0",
            sceneId: sceneId,
            layers: layers,
            fogConfig: .default,
            windConfig: .default,
            particleConfig: .default,
            godRayConfig: nil
        )
    }
}
