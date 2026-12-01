# 苍云界 · 沧波山脉

第 501 章写到沧波山脉的云雾、深峡、悬在半空的山石和瀑布。画稿采用近崖俯瞰的取景，把三块石头分到不同深度，让悬瀑与峡底之间留出可见的空隙。浮石数量、岩层走向和近景松树的具体布置是本场景的美术设计。[《沧波山脉》](https://fanqienovel.com/reader/7505765123571597886)

[参考画稿](Reference/Cangbo_hanging_falls.png) · [画稿提示词](Reference/Cangbo_hanging_falls.prompt.txt) · [同取景对照](Preview/Cangbo_Comparison.png) · [全尺寸实渲](Preview/Cangbo_hanging_falls.png)

[Cangyun_Cangbo.blend](Cangyun_Cangbo.blend) 包含三块有闭合体积的板岩、两侧刻有纵裂和断层的崖壁、附着在岩面的松林、一棵露根古松和有碎屑及雨湿浅洼的近崖平台。带法线图的岩石扫描嵌入崖面。悬瀑由分离的折射水帘和悬空水滴构成，峡底的雾是体积介质，远景有四级独立的山体网格。[贴图与来源](Textures/README.md)

## 回读与实渲

Blender 以 35 mm 的对照机位渲染 1672 × 941 静帧。渲染使用 Cycles Metal，采样上限 72。重开检查核对浮石闭合体积、松根入岩、60 个平台采样点、水流入岩的位置、瀑尾下方的净空和打包贴图。浮石轮廓以手描自画稿的轮廓作交并比，衡量该机位能看见的外形。[核验记录](Cangbo_verification.json)

三块浮石的轮廓交并比依次为 99.941%、99.938% 和 100%。整帧 RGB SSIM 为 0.252261，整图距 95% 的还原目标仍有明显差距。画稿中两侧崖壁的明暗、苔痕与岩层分布、古松的枝皮，以及瀑尾飞丝和峡底雾的形状仍有可见差异。

`cangbo_layout.py` 集中管理相机和参考画稿上的构图锚点。`cangbo_rocks.py`、`cangbo_pines.py`、`cangbo_water.py` 和 `cangbo_distance.py` 分别负责岩体、植被、水帘和远山。`cangbo_materials.py` 与 `cangbo_light.py` 负责贴图和光雾，`cangbo.py` 负责装配。生成与重开核验沿用苍云界共有的材质加载、网格和渲染模块。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python build_cangbo.py -- build cangbo --blend /path/to/new/Cangyun_Cangbo.blend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python build_cangbo.py -- render cangbo --blend Cangyun_Cangbo.blend --image Preview/Cangbo_hanging_falls.png --samples 72
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python verify_cangbo.py -- Cangyun_Cangbo.blend Preview/Cangbo_hanging_falls.png Cangbo_verification.json
ffmpeg -i Reference/Cangbo_hanging_falls.png -i Preview/Cangbo_hanging_falls.png -lavfi '[0:v]format=gbrp[ref];[1:v]format=gbrp[view];[ref][view]ssim' -f null -
```
