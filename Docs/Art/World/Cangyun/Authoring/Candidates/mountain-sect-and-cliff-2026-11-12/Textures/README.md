# 苍云界场景贴图

八套平铺贴图已接入 Blender 材质，每套包含色图、粗糙度和 16 位高度图。色图使用 sRGB，粗糙度与高度图使用 Non-Color。高度图连接到 Bump 节点，崖壁断层、洞门楔石、斗拱、石阶及屋瓦轮廓使用独立网格。

| 用途 | 贴图目录 | 色图 / 粗糙度 / 高度图 | 来源 |
| --- | --- | --- | --- |
| 青云宗山崖与剑阁破碎岩壁 | `marble_cliff_04/` | 4096² / 1024² / 2048² | [Marble Cliff 04](https://polyhaven.com/a/marble_cliff_04) |
| 石阶、铺路石、栏座及青灰瓦的底层颗粒 | `rock_01/` | 2048² / 1024² / 1024² | [Rock 01](https://polyhaven.com/a/rock_01) |
| 朱漆梁柱、门板及风化木栏 | `rough_wood/` | 2048² / 1024² / 1024² | [Rough Wood](https://polyhaven.com/a/rough_wood) |
| 剑阁石屋和崖下小亭的层叠瓦面 | `roof_slates_03/` | 2048² / 1024² / 1024² | [Roof Slates 03](https://polyhaven.com/a/roof_slates_03) |
| 近景及远景松树的栓皮纹理 | `chinese_cedar_bark/` | 2048² / 1024² / 1024² | [Chinese Cedar Bark](https://polyhaven.com/a/chinese_cedar_bark) |
| 青云宗翼墙、院落围墙及剑阁石屋和洞府内壁 | `granite_wall/` | 2048² / 1024² / 1024² | [Granite Wall](https://polyhaven.com/a/granite_wall) |
| 廊外林地、崖居土路和花圃泥土 | `brown_mud_leaves_01/` | 2048² / 1024² / 1024² | [Brown Mud Leaves 01](https://polyhaven.com/a/brown_mud_leaves_01) |
| 崖下岩坎与较陡地表的侵蚀岩面 | `rock_wall_02/` | 2048² / 1024² / 1024² | [Rock Wall 02](https://polyhaven.com/a/rock_wall_02) |

可以直接从[青云宗源件](../Cangyun_Qingyun.blend)或[剑阁源件](../Cangyun_Jiange.blend)的 Material 项下追加材质。岩石使用以米为单位的三向投影，木纹沿梁柱的 `Timber grain` UV，石屋瓦片沿 `Slate courses` UV。地表材质按网格上的 `Exposed rock` 坡度属性，在泥土和裸岩之间同时过渡色泽、粗糙度和凹凸。材质参数写在 [mountain_materials.py](../mountain_materials.py)，图片加载、打包和采样方式写在 [surface_scans.py](../surface_scans.py)。

贴图来自 Poly Haven，采用 CC0 1.0。岩壁色图保持原尺寸并重新编码 JPEG，其余文件保留下载时的字节。[授权说明](https://polyhaven.com/license) · [来源、尺寸与 SHA-256 清单](manifest.json)
