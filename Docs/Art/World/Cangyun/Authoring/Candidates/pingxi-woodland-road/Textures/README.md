# 平西镇表面资源

源件复用已有苍云界照片材质，包含色图、粗糙度和高度图。米制 UV 在建筑旋转之前写入网格，避免建筑朝向变化后出现错误的条状投影。所有用于 Blender 实渲的图像已打包并通过重开核对。

| 用途 | 资源 | 来源 |
| --- | --- | --- |
| 泥路与落叶 | Brown Mud Leaves 01 | [Poly Haven](https://polyhaven.com/a/brown_mud_leaves_01) |
| 风化木构 | Rough Wood | [Poly Haven](https://polyhaven.com/a/rough_wood) |
| 树皮 | Chinese Cedar Bark | [Poly Haven](https://polyhaven.com/a/chinese_cedar_bark) |
| 石基与低墙 | Granite Wall | [Poly Haven](https://polyhaven.com/a/granite_wall) |
| 瓦面细部 | Rock 01 | [Poly Haven](https://polyhaven.com/a/rock_01) |
| 旧抹面与夯土 | Worn Plaster Wall | [Poly Haven](https://polyhaven.com/a/worn_plaster_wall) |
| 粮袋经纬织纹 | Hessian 380，摄影 colormass，处理 Rico Cilliers | [Poly Haven](https://polyhaven.com/a/hessian_380) |
| 4K 天空 | Approaching Storm | [Poly Haven](https://polyhaven.com/a/approaching_storm) |

## 叶面、石板、人物与陶器

下列七套材质各有一张 sRGB 颜色图和两张线性数据图。泥路和石板的颜色图是 2048 × 2048，其他图是 1024 × 1024。每套三张图共用一组坐标。[文件名、色彩空间和 SHA-256](manifest.json)

| 用途 | 映射与质感 | 源文件 |
| --- | --- | --- |
| [草木与落叶](pingxi_verge/pingxi_verge_diff_1k.jpg) | 4 × 4 个独立区域，前两行是草，第三行是阔叶，末行是地面落叶。叶脉对应表面起伏，失水处的颜色和光泽一起变化。 | [pingxi_herb_maps.py](../pingxi_herb_maps.py) |
| [车辙与碎石](pingxi_cartway/pingxi_cartway_diff_2k.jpg) | 每 4.87 × 6.94 米平铺一次。两道车辙沿路心摆动。轮下的泥土更紧实，碎石主要留在路边。 | [pingxi_cartway.py](../pingxi_cartway.py) |
| [湿石板](pingxi_paving/pingxi_paving_diff_2k.jpg) | 每 3.73 × 4.17 米平铺一次。9 列、14 行错缝铺砌，磨平的石面、磕掉的边角和积苔的灰缝各有不同的粗糙度。 | [pingxi_paving.py](../pingxi_paving.py) |
| [三位居民](pingxi_portraits/pingxi_portraits_diff_1k.jpg) | 每人占一列，以双眼为基准在头部局部坐标定位。唇沿、眼下和面颊分别处理，转头时纹理随脸一起转动。 | [pingxi_skin.py](../pingxi_skin.py) |
| [手掌与指节](pingxi_palms/pingxi_palms_diff_1k.jpg) | 沿用开篇近景手的掌纹、甲床和 UV 排列。六只手共用一套纹理，分别调整肤色。掌纹处有凹陷，粗糙度比室内略高。 | [pingxi_palms.py](../pingxi_palms.py)、[手掌展开](../townsfolk/palms.py) |
| [补过的粗麻衣](pingxi_flax/pingxi_flax_diff_1k.jpg) | 36.2 × 40.7 厘米的平纹布，216 根经纱与 204 道纬纱交织。背带下方和衣袖保留摩擦褪色、折痕和尘渍。衣身与袖子按各自的裁片展开。 | [pingxi_flax.py](../pingxi_flax.py)、[布纹展开](../townsfolk/weave.py) |
| [铁褐釉陶罐](pingxi_iron_glaze/pingxi_iron_glaze_diff_1k.jpg) | 沿罐肚的弧长展开，绕过卷口一直延伸到内壁。每只罐子错开釉面的起点，釉裂、积釉和露胎处的高度与光泽随之变化。 | [pingxi_kiln.py](../pingxi_kiln.py) |
| [柳篾与苇秆](pingxi_wicker/pingxi_wicker_diff_1k.jpg) | 1,024 像素方图，周向 6.5 厘米、纵向 81.7 厘米。V 沿秆长，切口延续外壁的纹路。用 0.76 毫米的高度尺度换算细纹的法线，磨亮的地方保留局部光泽。 | [纹理](../pingxi_wicker.py)、[展开](../pingxi_stems.py) |

两株近景古榆逐片建模。林缘和坡上的部分榆树复用项目的 [1536 × 1024 枝叶图](pingxi_elm_bough.png)。图中的枝梗偏左，弯折网格按图中枝梗起点定位，避免枝条连在透明区域。根端不动，叶尖随风摆动。山河图志把同一组定位点[展开为细枝和叶片](../elm_boughs.py)。

游戏的[材质导出](../walk_surfaces.py)根据每块表面的米制重复长度换算高度坡度，将切线空间法线的两个分量和粗糙度存入线性图，另导出 2048 × 1024 天空全景。[水面倒影](../pingxi_reflections.py)在四个陶罐和四处积水中心分别向上取景。每格 256 × 256，视角 200°，按四列两行合并。改树冠或房檐后需重新导出场景，游戏里的流动水纹只改变采样位置。

泥路和石板在两倍边长的网格上一起生成颜色、粗糙度和高度。先在线性空间对 2 × 2 个样本求平均，再把高度差换算为坡度。[Metal 着色器](../../../../../../../../Sources/DivineFavoredCoupleApp/Rendering/WalkLighting.metal)分别求出两个 UV 方向，保留非正方形纹理的坡度和镜像方向。只有标记为 `silt` 的地面材质把泥层遮挡同时用于颜色、法线和粗糙度。[GPU 对照测试](../../../../../../../../Tests/DivineFavoredCoupleTests/WalkReliefTests.swift)比较显式网格法线和贴图法线，并核对五档泥层覆盖。

## 重做贴图

在此目录执行。每次使用新目录，生成器会打印清单条目。替换贴图时同步记录文件摘要，重建 Blender 工程和两个游戏场景包。

```sh
set -eu
blender=/Applications/Blender.app/Contents/MacOS/Blender
output=$(mktemp -d)
for script in pingxi_herb_maps pingxi_paving pingxi_cartway pingxi_skin pingxi_palms pingxi_kiln pingxi_flax pingxi_wicker
do
  "$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P "../$script.py" -- "$output"
done
```

Poly Haven 资源采用 CC0。[许可](https://polyhaven.com/license) · [共用材质记录](../../mountain-sect-and-cliff-2026-11-12/Textures/README.md) · [抹面记录](../../youdu-lantern-quay-2026-11-17/Textures/README.md) · [天空记录](../../cangbo-gorge-2026-11-17/Textures/manifest.json)
