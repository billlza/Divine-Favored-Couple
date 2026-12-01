// AssetConfig.swift
// 资源配置
// Requirements: 8.1 - 从 bundle 或 Documents 加载 PNG

import Foundation

/// 资源配置
/// 定义角色立绘和背景资源的路径
public struct AssetConfig {
    
    // MARK: - Character Assets
    
    /// 角色立绘资源路径
    public struct Character {
        /// 主角色立绘 - 李清然
        public static let mainCharacter = "li_qingran_portrait_1"
        
        /// 李清然立绘变体
        public static let liQingranPortrait1 = "li_qingran_portrait_1"
        public static let liQingranPortrait2 = "li_qingran_portrait_2"
        
        /// 角色眼睛纹理（用于眨眼动画）
        public static let eyesOpen = "character_eyes_open"
        public static let eyesHalf = "character_eyes_half"
        public static let eyesClosed = "character_eyes_closed"
        
        /// 角色光晕纹理
        public static let halo = "character_halo"
    }
    
    // MARK: - Parallax Background Assets
    
    /// 视差背景层资源路径
    public struct Parallax {
        /// 6 层视差背景（从远到近）
        public static let layers: [String] = [
            "parallax_layer0_sky",      // L0: 最远背景（天空）
            "parallax_layer1_mountain", // L1: 远山
            "parallax_layer2_trees",    // L2: 中景树
            "parallax_layer3_forest",   // L3: 近景树
            "parallax_layer4_ground",   // L4: 前景地面
            "parallax_layer5_mist"      // L5: 最近层（薄雾）
        ]
        
        /// 获取指定层的资源名称
        public static func layer(_ index: Int) -> String {
            guard index >= 0 && index < layers.count else {
                return layers[0]
            }
            return layers[index]
        }
    }

    // MARK: - Scene Pack

    /// 场景资产包配置（scene.json + 纹理文件）
    public struct ScenePack {
        /// 默认场景包 ID
        public static let packId = "hub_cangyun"
        /// 默认场景包版本
        public static let version = "1.0.0"
        /// 是否允许在找不到资源包时回退到程序化场景
        public static let allowProceduralFallback = true
        /// 是否优先使用程序化苍云界场景
        public static let preferProceduralScene = false
    }
    
    // MARK: - VFX Assets
    
    /// VFX 特效资源路径
    public struct VFX {
        /// 遮掩天机特效
        public static let concealment = "vfx_concealment"
        
        /// 天机推演特效
        public static let augury = "vfx_augury"
        
        /// 护道特效
        public static let defense = "vfx_defense"
        
        /// 锦鲤池特效
        public static let gacha = "vfx_gacha"
        
        /// 粒子纹理
        public static let particle = "vfx_particle"
    }
    
    // MARK: - UI Assets
    
    /// UI 资源路径
    public struct UI {
        /// 暗角遮罩
        public static let vignette = "ui_vignette"
        
        /// 光晕效果
        public static let glow = "ui_glow"
    }
    
    // MARK: - Asset Paths
    
    /// 获取 bundle 中的资源 URL
    public static func bundleURL(for name: String, extension ext: String = "png") -> URL? {
        Bundle.main.url(forResource: name, withExtension: ext)
    }
    
    /// 获取 Documents 目录中的资源 URL
    public static func documentsURL(for name: String, extension ext: String = "png") -> URL {
        let documentsPath = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first!
        return documentsPath.appendingPathComponent("Assets/\(name).\(ext)")
    }
    
    /// 检查资源是否存在于 bundle
    public static func existsInBundle(_ name: String, extension ext: String = "png") -> Bool {
        bundleURL(for: name, extension: ext) != nil
    }
    
    /// 检查资源是否存在于 Documents
    public static func existsInDocuments(_ name: String, extension ext: String = "png") -> Bool {
        let url = documentsURL(for: name, extension: ext)
        return FileManager.default.fileExists(atPath: url.path)
    }
}
