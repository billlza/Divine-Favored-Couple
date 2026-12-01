# 苍云界：青云宗山门与剑阁洞府

两处都可在 Blender 单独打开，山体、建筑、道路和植被按集合组织。万青山溪谷继续使用[原场景](../wanqing-valley-2026-11-12/README.md)。

| 场景 | 可编辑源件 | Cycles 实渲 |
| --- | --- | --- |
| 青云宗 | [Cangyun_Qingyun.blend](Cangyun_Qingyun.blend) | [石阶望山门](Preview/Qingyun_approach.png) · [穿门看院落](Preview/Qingyun_courtyard.png) |
| 剑阁 | [Cangyun_Jiange.blend](Cangyun_Jiange.blend) | [贴崖小径](Preview/Jiange_cliff_path.png) · [远看崖居](Preview/Jiange_overlook.png) · [崖道近景](Preview/Jiange_terrace_trail.png) |

青云宗的山门和侧廊有三层交叠的斗拱、圆形瓦当和有凹凸深度的雕花门楣。阶梯两侧加了有扶手、栏柱和柱帽的石栏，山门翼墙和院落围墙用了花岗岩砌石。剑阁三座洞府都从实体岩壁中凿出，洞门有楔形拱石与内缩木门。最高处的洞府比主路高 11 米，沿崖有 58 级石梯接到洞前回廊。近处补了第二座石屋、错高的花圃和贴岩生长的松树与蕨苔。地点取自原著，布局和尺度属于美术推定。[《上青云宗》](https://fanqienovel.com/reader/7447866946386674238) · [《选洞府》](https://fanqienovel.com/reader/7451809669565121086)

剑阁崖道的压实土与侵蚀岩面沿踩踏带过渡，错缝石板、角砾和短石槛各有实际起伏。崖缘被分成岩肩、断面和坡脚，沿栏杆补种了宽叶草、蕨丛和秋色灌草。灵田的挡墙改为错缝砌筑。剑阁保留两个原机位，并增加一个近景看路面的碎石、石缝和植被。[样图与同机位前后对照](Preview/Cliff_Path_Comparison.png)

五个预览均由 Blender 5.2.1 LTS 的 Cycles Metal 渲染，采样上限为 54。[上轮山门与洞府对照](Preview/Surface_Comparison.png) · [早期远山对照](Preview/Mountain_Comparison.png) · [两联画稿](Reference/Mountain_landmarks_concept.png) · [原始提示词](Reference/Mountain_landmarks_concept.prompt.txt)

八套可重用的图像贴图共 24 张，覆盖岩壁、石阶、木构、瓦面、树皮、花岗岩砌石、林地泥土和侵蚀岩面。每套含色图、粗糙度与 16 位高度图，主岩壁色图为 4K。场景实际使用的图像均已打包进各自的 Blender 源件。[贴图与授权清单](Textures/README.md)

青云宗重开验证覆盖 45 级石阶、三段平台和山门净空。剑阁验证覆盖三座洞府的净空、主路、崖下 110 级和上方回廊 58 级踏面，以及高处松树与岩台的接合。崖下石梯的实测场景加入新岩肩和地形，核对了 330 个踏面宽度采样点。两处都核查了松树落点、远山深度、打包贴图的 SHA-256，以及色图、粗糙度和高度图的实际着色连接。[青云宗核验](Qingyun_verification.json) · [剑阁核验](Jiange_verification.json)

`qingyun.py` 与 `jiange.py` 保存各自的布局、路线和山脊参数。`cliff_trail.py` 构建剑阁崖缘、路面和沿路植被。`joinery.py` 负责斗拱与石栏，`dwellings.py` 负责洞府、石屋和崖台，公共构件由 `architecture.py` 构建。`landscape.py` 构建地形截面，`mountain_light.py` 管理分层云雾和灯光。通过 Blender 的 `-b --python <脚本>` 执行 `build_landmarks.py -- build <qingyun|jiange> --blend <新源件路径>` 或 `build_landmarks.py -- render <qingyun|jiange> --blend <源件> --view <相机名> --image <路径>`。重开检查用 `verify_landmarks.py -- <qingyun|jiange> <源件> <报告路径>`。当前交付范围为独立的 Blender 美术场景。
