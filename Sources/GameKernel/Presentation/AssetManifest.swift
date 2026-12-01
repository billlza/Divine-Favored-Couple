// AssetManifest.swift
// 资产清单数据模型
// Requirements: 8.1, 8.4

import Foundation

/// 资产文件信息
public struct AssetFileInfo: Codable, Sendable, Equatable {
    /// 相对路径
    public let path: String
    /// SHA256 哈希
    public let sha256: String
    /// 文件大小（字节）
    public let sizeBytes: Int64
    
    public init(path: String, sha256: String, sizeBytes: Int64) {
        self.path = path
        self.sha256 = sha256
        self.sizeBytes = sizeBytes
    }
}

/// 资产包清单
public struct AssetManifest: Codable, Sendable, Equatable {
    /// 资产包 ID（如 "hub_cangyun", "hub_cangyun@night", "indoor_cave"）
    public let packId: String
    /// 版本号
    public let version: String
    /// 文件列表
    public let files: [AssetFileInfo]
    /// 总大小（字节）
    public let totalSizeBytes: Int64
    /// 预估内存占用（MB）
    public let estimatedMemoryMB: Int32
    
    public init(
        packId: String,
        version: String,
        files: [AssetFileInfo],
        totalSizeBytes: Int64,
        estimatedMemoryMB: Int32
    ) {
        self.packId = packId
        self.version = version
        self.files = files
        self.totalSizeBytes = totalSizeBytes
        self.estimatedMemoryMB = estimatedMemoryMB
    }
}

/// 资产包路径查找器
public struct AssetPackPathFinder: Sendable {
    
    // MARK: - Extra Bundle Search Roots (for SwiftPM resource bundles)
    //
    // In SwiftPM executables, processed resources are often stored in a separate bundle (Bundle.module)
    // rather than Bundle.main.resourceURL. The kernel can't directly reference the app target’s Bundle.module,
    // so the app registers additional resource roots at runtime.
    
    // Swift 6 concurrency: mutable roots are guarded by `extraRootsLock`.
    private static let extraRootsLock = NSLock()
    nonisolated(unsafe) private static var extraBundleResourceRoots: [URL] = []
    
    /// Register an additional bundle resource root (e.g. `Bundle.module.resourceURL`) to search for `Packs/...`.
    public static func registerAdditionalBundleResourceRoot(_ url: URL) {
        extraRootsLock.lock()
        defer { extraRootsLock.unlock() }
        if !extraBundleResourceRoots.contains(url) {
            extraBundleResourceRoots.append(url)
        }
    }
    
    /// 资产包搜索路径优先级
    public enum SearchLocation: Sendable {
        case documents  // 热更新路径：Documents/Packs/<packId>/<version>/
        case bundle     // 内置路径：Bundle/Packs/<packId>/<version>/
    }
    
    /// 查找资产包路径
    /// - Parameters:
    ///   - packId: 资产包 ID
    ///   - version: 版本号
    /// - Returns: 找到的路径和位置，如果未找到则返回 nil
    public static func findPackPath(
        packId: String,
        version: String
    ) -> (path: URL, location: SearchLocation)? {
        // 1. 先查找 Documents 目录（热更新优先）
        if let documentsPath = documentsPackPath(packId: packId, version: version) {
            return (documentsPath, .documents)
        }
        
        // 2. 再查找 Bundle 目录（内置）
        if let bundlePath = bundlePackPath(packId: packId, version: version) {
            return (bundlePath, .bundle)
        }
        
        return nil
    }
    
    /// Documents 目录下的资产包路径
    private static func documentsPackPath(packId: String, version: String) -> URL? {
        guard let documentsURL = FileManager.default.urls(
            for: .documentDirectory,
            in: .userDomainMask
        ).first else {
            return nil
        }
        
        let packURL = documentsURL
            .appendingPathComponent("Packs")
            .appendingPathComponent(packId)
            .appendingPathComponent(version)
        
        var isDirectory: ObjCBool = false
        if FileManager.default.fileExists(atPath: packURL.path, isDirectory: &isDirectory),
           isDirectory.boolValue {
            return packURL
        }
        
        return nil
    }
    
    /// Bundle 目录下的资产包路径
    private static func bundlePackPath(packId: String, version: String) -> URL? {
        var roots: [URL] = []
        if let main = Bundle.main.resourceURL { roots.append(main) }
        extraRootsLock.lock()
        roots.append(contentsOf: extraBundleResourceRoots)
        extraRootsLock.unlock()
        
        for root in roots {
            let packURL = root
                .appendingPathComponent("Packs")
                .appendingPathComponent(packId)
                .appendingPathComponent(version)
            
            var isDirectory: ObjCBool = false
            if FileManager.default.fileExists(atPath: packURL.path, isDirectory: &isDirectory),
               isDirectory.boolValue {
                return packURL
            }
        }
        
        return nil
    }
    
    /// 构建资产包的完整路径
    public static func buildPackPath(
        baseURL: URL,
        packId: String,
        version: String
    ) -> URL {
        baseURL
            .appendingPathComponent("Packs")
            .appendingPathComponent(packId)
            .appendingPathComponent(version)
    }
}

/// 资产加载错误
public enum AssetLoadError: Error, Sendable, Equatable {
    case missingFile(path: String, packVersion: String)
    case invalidFormat(path: String, packVersion: String, reason: String)
    case decodeError(path: String, packVersion: String, reason: String)
    case memoryBudgetExceeded(required: Int32, available: Int32)
    case packNotFound(packId: String, version: String)
}
