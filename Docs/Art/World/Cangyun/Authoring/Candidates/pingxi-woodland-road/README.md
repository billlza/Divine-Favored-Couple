# 苍云界 · 平西镇外树林与街口

街口右侧停放运粮车，轮箍、榫接轮辐、车轴和驻车撑脚可单独编辑。车轮和撑脚与坡面的接触，在重开源件时逐点核验。[素模与材质近景](../../Atlas/Preview/WorkshopDetails.jpg)

原著在《民女刘翠娥》中写到飞剑落在镇外树林，陈怀安随后带李清然步行进镇。镜头、坡度、房屋形制与距离是本场景的改编设计。官方目录中有两条显示为第 583 章的条目，本场景使用《民女刘翠娥》的稳定链接。[原著正文](https://fanqienovel.com/reader/7516192458456171070)

[参考画稿](Reference/Pingxi_woodland_road.png) · [提示词](Reference/Pingxi_woodland_road.prompt.txt) · [同机位对照](Preview/Pingxi_Comparison.png) · [全尺寸实渲](Preview/Pingxi_woodland_road.png) · [可编辑源件](Cangyun_Pingxi.blend)

## 场景与移动

场景包括两株露根古树、连续的林间地面与进镇路、十二间有真实门洞和窗构的民居、石基、交叠瓦面、编篱窗、陶罐、草丛和落叶。林地、民居、植被、远丘、材质和灯光分别由模块负责。照片贴图采用米制 UV。对应的颜色、粗糙度与高度图已打包到 Blender 源件。[贴图来源](Textures/README.md)

运行时从同一份地形配置读取路面高度和两侧边界。Blender 使用 Z 向上、Y 沿路，Metal 使用 Y 向上、负 Z 沿路，导出器转换顶点和模型矩阵。静态物件按材质合并，树林共享网格。近处两株榆树用独立枝梗与折叶形成树冠，远处林带按距离简化，转身后可看到林地升起的缓坡。四个陶罐按各自落点的地面高度安放。两株近树各有 4,536 片带中脊的榆叶。

角色移动使用半径 0.34 米的身体边界，扫掠整段位移并沿路边滑动。原地停止、暂停、失焦和打开覆盖层会清理已按下的移动键。W 与上箭头可同时按住，松开其中一个键仍保留另一个键的输入。进入场景和恢复位置会重置速度与相机跟随状态。

场景首次身体探测实际发现草簇、街口夯土屋的底座和后街屋的门槛侵入路面。修正后重开源件，通过 5,960 个支撑和身体净空探测，最大地面高度差约 0.52 毫米。源件为 1672 × 941 的 38 mm 机位 Cycles Metal 实渲，采样上限 48。[重开记录](Pingxi_verification.json)

游戏内从“苍云界行旅”选择平西镇，可从树林起步，也可从已有位置继续。位置通过现有 SaveService 保存，v6 存档增加可选的路线检查点，旧版存档保留开篇进度并进入原有场景。存档会核验路线、边界、朝向和地面高度。

行旅浏览期间保留正在进行的剧情选择。点击“返回剧情”会恢复进入浏览前的位置与镜头，再显示原来的选择。

## 当前评审范围

Metal 使用源件的顶点法线、坡地颜色、天空和八张由扫描高度与粗糙度打包的材质图。屋檐与枝叶的阴影进入场景时绘制一次，角色阴影按当前蒙皮姿态更新。交谈使用实际道路、人物和相机，字幕与普通话朗读按玩家节奏推进。远坡的树种、路面车辙和人物口型仍有差距。[街口实机对照](../../../../../Interface/RainChapter/PingxiStreetComparison.jpg) · [行走与交谈实录](../../../../../Interface/RainChapter/PingxiConversation.mp4)

八处场景已按章节点列入行旅浏览入口。平西镇外树林到街口已接入连续步行，八处地点现都可以在图志中实时环视、查看素模，其余七处的步行路线与角色接入仍待制作。各洲之间的里程和通行关系仍需补读正文后设计。[原著连接与待建场景](../../../../../../Narrative/CANGYUN_JOURNEY.md)

## 复现

本轮执行 `swift test --build-system native --scratch-path .build/pingxi-check --jobs 6`，通过 382 项 XCTest 与 42 项 Swift Testing，共 424 项。检查覆盖实际场景网格的 Metal 渲染、连续行走与落点恢复、真实存档读写、别名按键、暂停清键、无效输入、旧版迁移和迟到的旧场景包加载。

执行 `swift build --build-system native --scratch-path .build/pingxi-release --configuration release --jobs 6`，Release 构建通过。本机默认构建实际报缺少 Metal Toolchain，native 构建方式带有工具链弃用提示，代码编译没有新增 warning。实际 Metal 渲染在本机 GPU 上通过。正式应用在隔离的 macOS 用户目录启动，内置主场景包可独立加载。使用已有街口检查点，实走疾行、近景交谈和返回移动，并录下连续画面。

生成的 macOS 应用位于 `.build/app/cangyun/Divine Favored Couple.app`，采用本机 ad-hoc 签名。场景菜单可独立于开篇选择打开，浏览后可返回原来的剧情。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python build_pingxi.py -- build pingxi --blend /path/to/new/Cangyun_Pingxi.blend
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python build_pingxi.py -- render pingxi --blend Cangyun_Pingxi.blend --image Preview/Pingxi_woodland_road.png --samples 80
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python verify_pingxi.py -- Cangyun_Pingxi.blend Preview/Pingxi_woodland_road.png Pingxi_verification.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python export_pingxi.py -- Cangyun_Pingxi.blend /path/to/new/Runtime
```
