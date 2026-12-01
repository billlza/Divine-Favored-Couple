# 场景资源包目录结构

## 路径规范

### Bundle 内置资源包
```
Sources/DivineFavoredCoupleApp/Resources/Packs/<packId>/<version>/
├── scene.json          # 场景配置文件
├── layer0_sky.png      # 天空层纹理
├── layer1_*.png        # 远山层纹理
├── layer2_*.png        # 中景层纹理
├── ...
└── particle_*.png      # 粒子纹理
```

### 热更新资源包
```
~/Documents/Packs/<packId>/<version>/
├── scene.json
└── *.png
```

## 当前资源包

| Pack ID | Version | 描述 |
|---------|---------|------|
| hub_cangyun | 1.0.0 | 苍云界主场景 |

## scene.json 格式

参见 `hub_cangyun/1.0.0/scene.json` 示例。

主要字段：
- `sceneId`: 场景 ID
- `version`: 版本号
- `layers`: 8 层视差背景配置
- `fogConfig`: 雾效配置
- `windConfig`: 风场配置
- `particleConfig`: 粒子配置
- `godRayConfig`: God Ray 配置（可选）

## 加载优先级

1. 热更新路径 (`~/Documents/Packs/`)
2. Bundle 内置路径 (`Resources/Packs/`)
