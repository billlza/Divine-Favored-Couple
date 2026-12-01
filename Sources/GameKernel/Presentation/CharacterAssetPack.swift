// CharacterAssetPack.swift
// 角色资产包数据模型
// Requirements: 2.6

import Foundation

/// 角色图层
public struct CharacterLayer: Codable, Sendable, Equatable {
    /// 图层 ID（如 "eyes", "mouth", "hair", "sleeves", "halo"）
    public let layerId: String
    /// 纹理文件名
    public let textureFile: String
    /// 锚点（permille）
    public let anchor: Vec2
    /// Z 顺序
    public let zOrder: Int32
    
    public init(
        layerId: String,
        textureFile: String,
        anchor: Vec2,
        zOrder: Int32
    ) {
        self.layerId = layerId
        self.textureFile = textureFile
        self.anchor = anchor
        self.zOrder = zOrder
    }
}

/// 角色资产包
public struct CharacterAssetPack: Codable, Sendable, Equatable {
    /// 版本号
    public let version: String
    /// 角色 ID（如 "li_qingran"）
    public let characterId: String
    /// 动画实现版本：1 = 分层立绘, 2 = Spine, 3 = Live2D
    public let rigVersion: Int32
    /// 图层列表
    public let layers: [CharacterLayer]
    /// 动画配置
    public let rig: CharacterRig
    
    public init(
        version: String,
        characterId: String,
        rigVersion: Int32,
        layers: [CharacterLayer],
        rig: CharacterRig
    ) {
        self.version = version
        self.characterId = characterId
        self.rigVersion = rigVersion
        self.layers = layers
        self.rig = rig
    }
}
