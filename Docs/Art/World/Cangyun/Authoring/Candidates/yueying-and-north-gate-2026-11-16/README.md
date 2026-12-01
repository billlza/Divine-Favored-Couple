# 苍云界 · 月影宗与极北界门

两处各先制作一张参考画稿，再用独立网格搭建 Blender 场景。每张画稿和实渲都是 1672 × 941。Cycles Metal 的采样上限在月影宗为 44，在极北界门为 72。[画稿与当前实渲对照](Preview/Scene_Comparison.png)

| 场景 | 参考 | 可编辑源件 | 实渲与重开检查 |
| --- | --- | --- | --- |
| 月影宗山门 | [画稿](Reference/Yueying_moonlit_gate.png) · [提示词](Reference/Yueying_moonlit_gate.prompt.txt) | [Cangyun_Yueying.blend](Cangyun_Yueying.blend) | [月下过桥](Preview/Yueying_moonlit_gate.png) · [核验](Yueying_verification.json) |
| 极北界门废墟 | [画稿](Reference/North_gate_ruins.png) · [提示词](Reference/North_gate_ruins.prompt.txt) | [Cangyun_North_Gate.blend](Cangyun_North_Gate.blend) | [雪道望断门](Preview/North_gate_ruins.png) · [同机位前后对照](Preview/North_Gate_Comparison.png) · [核验](North_Gate_verification.json) |

月影宗正文提到气派的宗门大门。首版在山门前架浅拱石桥，两岸布置垂柳、回廊和悬灯，水面能看到暖灯倒影。桥面、桥孔、山门净空和台阶均在重开源件后检查。池边布局、建筑样式和地理位置按美术设定处理。[第 445 章](https://fanqienovel.com/reader/7498734989031244312)

极北界门取修复前的废墟状态。西侧高墩与东侧短墩各有台座、凹刻回纹和错落断口。三道斜撑向残墙后倾，两根倒楣由碎石承托。两侧冰崖雕出了交错的岩层、裂谷和雪槽，冰舌随岩坡弯折，冰潭保留水道和碎冰。门体形制、破损轮廓与冰湖位置属于美术设定。[第 755 章](https://fanqienovel.com/reader/7540676696605721150) · [第 757 章](https://fanqienovel.com/reader/7540995962282443326)

81 块闭合网格石板随路基起伏半埋，薄雪顺风蚀方向从冰碛漫上板缘，露出的缝隙有疏密不同的碎石。门洞后的四层山脉有各自的地形网格，原机位可见表面的采样距离中位数约为 363、688、1252 和 2299 米。不同高度的雾带分隔山脚与雪脊。[原画、上一版、本轮局部对照](Preview/North_Gate_Comparison.png)

源件打包了岩面、碎屑、石板、积雪的扫描贴图及 4K 天空 HDR。重开检查验证了石板入土深度、42 个踏面采样、门台净空、倒楣承托和回纹深度，也按相机射线确认了两侧崖壁及四层山体的可见性，并核对打包贴图的哈希和着色节点连接。[极北材质清单](Textures/README.md) · [核验记录](North_Gate_verification.json)

`north_basin.py` 构建冰碛、崖面和冰舌，`north_ranges.py` 构建分层群山，`north_path.py` 构建石板与碎石，`north_surfaces.py` 管理岩石、冰碛与薄雪层。门体由 `north_ruins.py` 布置，砌石由 `north_masonry.py` 生成，倒梁和路标由 `north_debris.py` 布置。`glacial_surfaces.py` 构建碎冰、冰潭和挂冰，`north_light.py` 管理晨光与云雾。

通过 Blender 的 `-b --python <脚本>` 执行以下命令。地点参数是 `yueying` 或 `north_gate`，预览目录位于源件同级。

```text
build_scenes.py -- build <地点> --blend <新源件路径>
build_scenes.py -- render <地点> --blend <源件> --image <预览路径> --samples <44 或 72>
verify_scenes.py -- <地点> <源件> <报告路径>
```
