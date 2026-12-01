# 山河图志的三维场景

图志中的八处地点从各自的 Blender 工程导出。按上下键翻页，空格收起图志文字，拖动或按左右键环视，滚轮调整距离，双击回到作者机位。C 可在材质和素模之间切换。平西镇另有连续步行和街口交谈。

![八处地点的材质与素模，同一机位成对比较](Preview/AtlasGeometry.jpg)

[幽都河街的发布版游戏窗口](Preview/YouduInGame.jpg)

## 模型与表面

源件保存在相邻的 [Candidates 目录](../Candidates/)。石阶、屋架、廊桥、船体、浮石和山脊均有各自的网格。导出器将可见的 Blender 实例和有厚度的曲线转成按材质分组的 OpenUSD 网格。近场保留地形与石板、桥脚相接的高程，远树按原树冠的横截面减面。平西镇近处两株榆树的枝梗与折叶同时用于图志和步行。屋面和木构沿源件的米制 UV 取样，石面使用色图与由扫描高度导出的法线图。万青山的缓坡、裸露岩壁和松皮各取独立的扫描表面，岩土分界沿地形坡度展开。天空取自独立渲染的上半球。月影宗的池面和幽都的河面从当前镜头反射周围建筑。

## 三处近景器物

![同机位的器物灰模和材质渲染](Preview/WorkshopDetails.jpg)

上排为 Blender 灰模，下排为同一机位的材质渲染。平西镇运粮车有分段木轮、轴销、独立车板和束口粮袋。幽都河街的两只鱼篓由交叉柳条、支撑圈和向内收拢的篓口组成。演武场木人桩的横臂穿过立柱，三股麻绳沿立柱缠绕。游戏按战斗状态绘制木桩和它在石坪上的投影。粮袋使用经纬方向的米制 UV。[器物模型脚本](../workshop_props.py) · [麻布扫描来源](../Candidates/pingxi-woodland-road/Textures/README.md)

## 重建

下例在工程根目录运行，使用 macOS 版 Blender 5.2 及其自带的 OpenUSD、NumPy 和 meshoptimizer。先打开第一步产生的灰模检查台阶、树冠和轮廓，确认后再绑定表面。

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
atlas=Docs/Art/World/Cangyun/Authoring/Atlas/export_atlas.py
out=$(mktemp -d)
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$atlas" -- geometry qingyun "$out"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$atlas" -- surfaces qingyun "$out"
```

中间件是 `qingyun.geometry.usdc`。运行资源是 `qingyun.usdc`、机位文件 `qingyun.json`、天空 `qingyun.sky.png` 和机位文件列出的 `Surfaces/` 贴图。游戏从 `Resources/CangyunAtlas` 读取，每次只展示选中的地点。源件哈希保存在 USD 根层中。应用侧的 `AtlasLandscapeTests` 从打包资源创建真实 Metal 渲染，检查多个景深、移镜、材质恢复，以及青云宗十处石阶与原始地形的接触高度。

打包前可以用 Blender 后台运行 `verify_atlas.py -- Sources/DivineFavoredCoupleApp/Resources/CangyunAtlas`，逐个核对三角面面积、顶点法线、贴图引用和 Blender 源件哈希。

## 演武场

石坪顶面和角色脚底同为零高程。石板缝、八角铜钉、远亭的柱础与斗拱、三道山脊和坡上的树都有体积。金属、石材和木纹在几何完成后绑定。远山与亭台随人物水平位置平移，保留绕人物转动镜头时的遮挡。石坪和练武木桩固定在世界坐标。崖面复用了工程里已有的 Dario Barresi 岩体扫描。[Blender 源件](../TrainingCourt/TrainingCourt.blend) · [Rock Face 01](https://polyhaven.com/a/rock_face_01)

```sh
court=Docs/Art/World/Cangyun/Authoring/TrainingCourt/build_court.py
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$court" -- model "$out/CourtClay.blend"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$court" -- dress "$out/CourtClay.blend" "$out/TrainingCourt.blend"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$court" -- export "$out/TrainingCourt.blend" "$out/court-runtime"
```

## 本机验收

2026 年 12 月 1 日，`swift test --build-system native --jobs 6` 在独立检出的 CI 版本上通过 947 项 XCTest 和 39 项 Swift Testing。Blender 回读八处最终 USD 后，没有发现零长度法线或退化三角面。平西镇的 5,960 次身体净空与落地探测通过，地面最大高差为 0.522 毫米。

木人桩另外检查了正常、移位和倒下时的模型与地面投影。Release 试玩包经过本机签名校验。窗口实测覆盖平西镇步行入口、从路上返回图志、幽都环视与素模切换，以及演武场显示。图志的模型、天空和局部贴图合计约 347 MiB。SwiftPM 对此项目采用的 `--build-system native` 参数仍给出弃用提示。
