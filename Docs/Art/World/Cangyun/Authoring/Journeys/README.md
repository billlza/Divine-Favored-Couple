# 行旅场景制作

[章目和原作依据](../../../../../Narrative/CANGYUN_JOURNEY.md) · [行走地面](../../../../../../Sources/GameKernel/World/CangyunWalkRoute.swift) · [游戏图志](../Atlas/README.md)

## 在 Blender 里修改

使用 Blender 5.2 LTS 与自带的 OpenUSD、NumPy。在当前项目目录里打开 `Models/<地区>.blend`。世界单位是米，Z 向上，沿路前进是 +Y。场景中的相机和站点空物体是取景参考。人物、武器和运动构件有独立对象。角色与浮山的 `anchor` 属性指定运行时运动组，勿将其合入地形。

万青山、青云宗、剑阁、月影宗、沧波、幽都和极北的文件保存新增的近景。原图志的山体和建筑由 `packing.original_sections` 从对应 USD 读入，开单个近景源件时看不到这层。需要背景参照时，使用 Blender 的 USD 导入，单独放入参考集合并将参照网格设为不参与渲染。导出时会自动读取权威地景，不要重复导出参考物。其余新地点由同一组网格同时生成旋转图志和行走场景。平西镇使用[原本的制作入口](../Candidates/pingxi-woodland-road/README.md)。

- `book.py` 读取游戏共用的地面站点，配置机位、日光、雾和点灯。改动宽度或坡度后需重贴地，不能只改散列。
- `orbit.py` 单独设置图志可旋转视角，采用 Blender 世界坐标和水平视角。没有单独设置的地点沿用源相机。挪动相机后要重新选择最近的六盏灯。两端都无遮挡的视角，中途仍可能被立柱或幡旗挡住。
- `geometry.py`、`stonework.py`、`craft.py`、`garden.py` 等提供建筑与植被构件。地点组合由 `build_journeys.py` 的 ART 表索引。人群的头部和手部复用平西镇的原始拟合数据。
- 普通区域的 UV 保留米制重复，火焰、阵纹、碎石、花瓣等使用 UV 携带各自的运动参数。颜色材质使用相对路径。着色器使用的法线、粗糙度和着色参数以 `surfaces.py` 与游戏材质表为准。编辑顶点、对象变换和 UV 后用 export。要长期修改生成规则、色板、文字笔画或发光强度，改对应的制作脚本。
- 新的板块放在独立目录中构建。运行 all 会重新建模，不要把输出目录指向已有的手工修改。每次运行最好使用单独的临时目录，确认效果后再换入项目。新建源件相对贴图以最终的 Models 目录为基准。

以下示例从仓库根目录执行。

```bash
set -euo pipefail
blender=/Applications/Blender.app/Contents/MacOS/Blender
art=Docs/Art/World/Cangyun/Authoring/Journeys
assets=Sources/DivineFavoredCoupleApp/Resources
out=$(mktemp -d)
site=zhongzhou
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$art/build_journeys.py" -- export "$out" "$site"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$art/inspect_route.py" -- "$site" --directory "$out/CangyunWalk" \
  --output "$out/reports" --spacing 0.073
```

将 export 换成 all 可从脚本重建并导出。build 只建模。加 `--quick` 时不计算接触阴影，输出的 shaded 标记为假，正式应用和 CI 都会拒绝。正式导出会从保存的文件重新打开场景，按材质分组，拆开 UV 和法线接缝，在近景计算 16 条半球射线，压缩前后分别核对顶点和索引。每顶点 40 字节，依次为浮点位置、遮蔽率、UV、八面体法线和四个半精度着色通道。游戏坐标为 (X, Z, −Y)。

核对无误后同步同名的 `CangyunWalk` 三件套和生成的 `CangyunAtlas` 三件套。只同步这次产出的 Surfaces 图案。若运行了 all，还要保留这次产出的同名源件。七处原图志的 USD 和天空不由这个步骤覆盖。旧源件、草稿和唯一导出要保留。

大型场景把部分建筑、山体或人群留在独立的几何层。天泉城考场的候考者较多，静态人物的皮肤、发髻和衣料网格放在 `CangyunAtlas/Layers/tianquan.usdc`，有动作的主角和原有机位仍保留在主图层。可按 `journey_layers.FACADES` 查找地点和分组。例如百年街市的建筑顶点、法线和面索引单独保存为 `CangyunAtlas/Layers/century_avenue.usdc`。主图层定义模型、顺序、材质和子图层散列。更新该地的图志时一并复制 Layers 下的同名文件，保持目录结构。行走数据仍从原网格一次导出。

万青山的枫叶和柳叶各有两处来源，一处来自图志的原山体，一处来自行旅中的近景。导出时 `swatches.draw_ranges` 按首次出现的顺序归并同一静态材质的索引段。合并后，各材质内部的三角形仍按绘制顺序排列。顶点缓冲的顺序不变，形变目标也保留原来的起点。不同动作轨道可以共用材质，禁止同一运动物件和同一材质的重复绘制项。

### 魔塔城斗兽场的银面具

面具从 `arena_final.blend` 的头部配件导出。改额前发束或人物网格后，同时运行 `verify_models.py` 和 `Scripts/verify_journeys.py`。`arena_clearance.py` 按三角形连通性重建每束额发的引导点，检查发束与银面之间的空间。检查包含九档闭眼、贴面弧度和风偏的保守范围。游戏里只有戴面具时才会减小压在银面下方的发束位移，额顶和脸颊两端的位移及其斜率连续。若调整 `ForelockWind`、`cheekCurl` 或 `fitUnderSilver`，要一起更新检查中的位移范围。

[反射采样](arena_reflection.py)从斗兽场中心向看台、火盆和沙地发射射线。保存 256 × 128 的线性半精度辐亮度及四级缩小图，包含预乘的几何覆盖率。运行时根据角色位置和镜头方向修正反射，天空来自当前的场景。采样只包含固定布景，移动人物不会出现在倒影里。改变台阶、火把、光位或材质后需要重新导出。用 `CharacterNativeRuntimeTests.testSilverRimsFrameBothEyesInOppositeGusts` 检查左右视角下的眼孔和发束。

## 复核

```bash
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$art/verify_models.py"
python3 -B -W error Scripts/verify_journeys.py
export DFC_WORLD_EVIDENCE=$(mktemp -d)
export DFC_ATLAS_EVIDENCE="$DFC_WORLD_EVIDENCE"
swift test --build-system swiftbuild --jobs 3 \
  --filter 'ChapterWalkTests|ChapterTraversalTests|ChapterEncounterTests|AtlasLandscapeTests'
python3 -B -W error Scripts/verify_journey_frames.py "$DFC_WORLD_EVIDENCE"
```

独立 Python 校验使用 CI 固定的 OpenUSD 和 NumPy 版本。对已安装的所有路线逐条验地，可以将 `inspect_route.py` 的目录改为 `"$assets/CangyunWalk"`，地区参数支持多个名称。该检查读取解压后的真实顶点、支撑面和身体净空，剑阁另测载人飞剑的足下支撑，婚礼另测红毯露石。采样只能排除受检位置的异常。还应实走转角和门槛，检查随行者、发梢、袖口、裙摆与地形的关系。

即使探针都能通过，窄扶手和伸到路中的袖口仍可能藏在两排采样点之间。`Scripts/verify_journeys.py` 解压行走网格，按各段地面的坡度和边界裁剪三角形。脚心按角色半径 34 厘米和最陡路沿向内收。中心从离地 19 厘米检查到 1.87 米高。离地 53.5 至 160.4 厘米的部分再向外检查 24 厘米，包括每段的端部。斜坡与转角采用保守的外包范围。飘落物和植被沿用 `inspect_route.py` 的排除表，带关节的物体另按变换后的网格复核。这一项找侵入通道的物体，地面支撑仍要单独查。

游戏测试同时检查连续操控、站点、相机净空、读档、互动与加载取消。在 Metal 对照中固定相机、人物、天空和风，先重画相同状态，再单独推进局部事件。可将 `DFC_RECORD_WALKS` 设到新的空目录，额外记录每秒 24 帧的连续画面。每一帧都由游戏模拟并提交给 Metal。SwiftPM 的 native 和 swiftbuild 有不同的资源路径，两种打包方式都在签名前逐文件核对。

### 控制录制体积

默认仍按顺序输出 JPEG。macOS 26 及以上还可用系统 H.264 编码器，把每次 Metal 呈现直接写进一条无声的 1600 × 1000、24 帧/秒 MP4。命名截图和影片使用同一次绘制。以下命令只录两处，输出目录每次新建。

```bash
take=$(mktemp -d "${TMPDIR:-/tmp}/chapter-film.XXXXXXXX")
DFC_RECORD_FORMAT=h264 DFC_RECORD_WALKS="$take/Walk" DFC_RECORD_REPLAYS="$take/Replay" \
  swift test --build-system swiftbuild --jobs 3 --filter 'ChapterWalkTests.test(DanRuins|LingxiStorm)'
```

录制逐帧计时，编码器忙时等待同一帧，单帧等待上限十秒，封装上限三十秒。已有的同名影片、错误的画幅、编码不可用或帧数不符都会使测试失败。只有封装完成后才发布文件名。写入失败时保留下来的隐藏文件以 `.partial.mp4` 结尾，不能用作实机证据。macOS 15 使用默认的 JPEG 路径。录制不包含游戏界面或音轨。

## 从 Blender 动作到游戏时间

在独立场景中先用 `movement.clip` 设置时长、投影中心、范围和图志取景时刻，再用 `joint` 定义支点和关键帧。每帧按世界空间取得实际变换。父子关系可让眼睛跟随头、持物跟随腕。用 `bind` 给每个有运动的网格指定唯一控制对象。单位是米、秒和弧度。每秒 24 个采样，时长最多 20 秒，每处最多 64 条轨道。通常只含刚体位移和旋转。营中起身时，单独导出的下摆用 `hemScale` 以足底为支点沿竖直方向收放。不能嵌套父节点，角度和支点必须固定。参考姿态为图志取景时刻。

游戏端的 `JourneyMotion` 按同一支点在相邻时刻做球面插值。投影与可见网格共用姿态、出场权重和裁剪面。斗兽场的两场对手各自带有出场区间，子骨骼继承同一时段。初战打完后停在 8.5 秒，走到北看台再继续。存档只记行走位置和已收录内容。从后段读档时从后一场开始，不会发奖励。降低动态效果时按所在场次取固定姿态。

同一条轨道在相邻采样点的转角必须小于 90 度。凤轩掀帘时应检查掌心翻转的中间姿态，避免只看两端都会通过的握持动作。正负相反的四元数表示同一朝向。

收容所食堂的 `Kitchen | ` 轨道组成独立循环。首尾的位姿必须相合。不要把临别、步行或出场权重放在循环里。行医路和凤轩允许口型与衣摆同时变化，两组形变分别指向不同的关节、顶点范围和权重曲线。用 `ChapterPoseTests.swift` 里的固定镜头核对颜色与深度。

光照覆盖整片场地。宽景投影每个像素对应的宽度超过 5 厘米时，`JourneyShadowDetail` 会增加一张 1024 × 1024 的局部阴影图，覆盖镜头前方 12 米宽的范围。两张图共用光向和深度区间，局部图的平移按光空间像素取整。观察诊棚里手掌与袖口的投影时，也要缓慢绕到人物背后，检查近远交界。

远处雕像与近处灯具共用八个灯位。制作用 `light(..., landmark=True)` 给远处的重要局部光留位，最多四盏。其余灯按距相机的距离排序、逐渐衰减，并始终携带各自的色温。没有独立颜色和固定灯位的旧场景仍使用原有的区域灯色。

## 近景与连贯动作

`inspections.examine` 为手记指定场景内的观察相机，镜位和视点都必须在互动半径外六米以内。进入手记保留玩家站位，关掉手记回到原镜头。手记会暂停演出，所以飞升长桌在铜铃敲击和手镜显像后才分别提示。铃声从第九个帧间隔开始。恢复在长桌旁的进度不会重新触发铃声。

| 位置 | 编辑入口 | 改动后应回看 |
| --- | --- | --- |
| 地星同行与临别 | `visitation.py`、`visiting_pair.py`、`preparation.py`、`shelter_checks.py` | 两人走停与回望、食堂循环、手离开食架时托盘的支点 |
| 剑阁旧味与会众 | `hearth_memory.py`、`remembered_meal.py`、`assembly.py`、`assembly_checks.py` | 食物和手的位置、苏祈年的下颌与胡须、听众足下位置、陈怀安负手 |
| 行医、寻味与送材料 | `herb_gatherers.py`、`clasp.py`、`private_inquiry.py`、`unusual_gift.py` | 两只背篓随转身而动、拱手左右顺序、行人避让通道、抬袋时手指与袋口 |
| 谷中追问与山台察觉气息 | `recollection.py`、`divination.py`、`sky_watch.py` | 追问时的视线，随后两次风势、竹叶、云影和转头的次序 |
| 凤轩 | `phoenix_exit.py`、`silk_screen.py`、`augury.py`、`phoenix_checks.py` | 推演时镜面反光、坐垫与裙褶、帘片接缝和握持，从起身到松手连续观察 |
| 灵犀谷风口 | `peach_storm.py`、`piper.py`、`jade_flute.py`、`wind_cut.py`、`spectral_host.py` | 吹孔贴唇、指尖抬落、握剑与托剑、剑尖发波、血云和阴兵从同一斜面分开 |
| 丹宗遗址 | `dan_ruins.py`、`gratitude.py`、`bow_study.py` | 袖口、靴筒、膝褶，额头三次贴地、两次回正和最后一次起身 |
| 庭中议事 | `council.py`、`council_cast.py`、`jade_bottle.py`、`council_checks.py` | 托瓶时的手腕和瓶内丹药。议事与突破共用一个时钟，清然的睁眼和周围人的反应在回看时也要同步 |
| 瑶池上山与雾中客舍 | `yaochi_heights.py`、`hill_path.py`、`pilgrim.py`、`guest_room.py`、`BronzeMirror.swift` | 相向走过斜坡与平台的接缝。移动视点看铜镜里的窗棂、椅背和门口，检查边缘外没有重影 |
| 瑶池献丹 | `spring_bath.py`、`long_gallery.py`、`offering.py`、`court_dress.py`、`bronze_stove.py` | 领路女修与丹云收步，托炉、揭盖、辨认药香，检查耳坠、后裙、袖口、炉耳、提梁和盖沿 |
| 平西林间、猎户家 | `forest_landing.py`、`kitchen.py` | 同剑下降、着地转步、朴素衣饰、锅和勺的相对位置 |
| 雪地界门和炎豚家 | `looking_glass.py`、`ChapterMirror.swift` | 室内只载入一次。走动会改变视差，雪地的身影和环的时间不随镜中人切换 |
| 斗兽场最后一战 | `finale.py`、`silver_mask.py` | 银面随头部转动，双闸净空、相向行走、对手倒下、欢呼停止 |
| 斩仙台、夜营、莲台 | `siege.py`、`encampment.py` | 持剑接触、阵剑响应、奔向营帐、退至莲心、花瓣按层展开 |
| 飞升长桌 | `registry.py`、`seated_portrait.py` | 手镜和手共用刚体，单独绘制清然。睁眼、抬腕、桌沿接触与铃声同步 |
| 百年街市 | `avenue.py`、`motorcars.py`、`gate_lions.py` | 两条车道和三道飞剑、轮轴滚动、循环衔接、招牌可读性 |

相机渲染到私有的带多级纹理的颜色缓冲和独立深度缓冲，再通过镜片的圆形 UV 采样。界门镜面固定，源场景为斗魂城房间。手镜按实际手腕变换计算可见性，只绘制角色，不加载另一座房间。静态图志保留镜框和底色。镜内画面对比以行走模式为准。固定雪地、手腕、场景时间与曝光后，单独改变镜中人物朝向，在 `ChapterWalkTests` 中分别检查镜内和镜外像素。

客房的铜镜直接反射当前空间。`BronzeMirror` 将观察点映到镜面另一侧，从孔径四边算出非对称视锥，裁掉镜后物体。反射通道不绘制镜面自身。测试另取去掉镜面、恢复原位和换侧观察三个对照，分别检查镜缘泄漏、复现和视差。

献丹有两条移动镜头。`sightlines.py` 分别插值眼位、目标和视场角，再把中央 15 条视线变换到随行者的刚体坐标。对焦距离的前七成内，中心线必须畅通，至多容许四条边缘视线被挡。切换手记的共享时刻按两个机位各查一次。该检查不覆盖其他路线的所有配角，也不能取代成片审看。

## 从水晶球到静室

`crystal_crossing` 共用一条二十秒时间线。游戏在第 228 个帧间隔处等玩家通过长廊。书桌与静室各有一条连续的回看轨迹。水晶球缩到屏幕后先退场，取出时用同一套球壳和内部结构。不要用不可见的零缩放替代离场，也不要让其他物体继承球壳的缩放。

- [拉门的手](door_hand.py)以门把为局部坐标。三种握姿共用拓扑和掌根截面。抬手和松手时，腕部随肘部转向。接触期间保持五个掌垫采样点。改动碰撞半径、袖口后退量或步时后，须重跑 [半帧检查](pull_checks.py)，同时检查近景中的腕部折角。该检查用四边形两条对角线的叉积取面法线。
- [静坐服装](meditation.py)依赖主角的实发顶点。替换角色资源后，即使只改了眼睑，也要重导出这处场景，检查绑定摘要。静坐时不把双脚重新吸附到行走地面。
- [竹林与拱桥](threshold_grove.py)用真实地形留出圆窗后的视野。复验时从门前采样 66 条视线，检查近竹、桥身、楼阁、远山和天空是否仍分层。沿回看轨迹看竹叶相对远山移动，同时检查人物头顶有没有与屋檐切线重合。
- 场景渲染返回当前机位和表演时刻的灯光。主角合成、镜面取景各自读取对应的灯光，避免上个机位的灯照进当前画面。取景回归比较冷光、暖光和撤灯后同一姿势的颜色。

`four_patients` 的四副面部共用一组按时间复用的表情通道，每副面部有独立的顶点范围。检查药勺、丹丸和嘴唇的相对位置时保留半帧样本。把两位伤员的反应重叠到同一时段会违反该通道的约束。

## 溙山前后的演出

从 `soul_bloom` 到 `osaka_height` 共 15 条路线。分镜与章目顺序列在[原著对应表](../../../../../Narrative/CANGYUN_JOURNEY.md)。`LakeWalkTests.swift` 按真实入口触发手记和回看。改动时间或镜头后，应同时检查行走中首次出现提示的位置、从存档返回时的姿势、减少动态效果和回看结束后的玩家位置。

| 场景 | 修改入口 | 必须保留的关系 |
| --- | --- | --- |
| 灵兰和山顶 | `soul_bloom`、`hunt_briefing`、`summit_post` 的站点和动作模块 | 叶片包住根须，教鞭跟手，降落后双脚离开机舱再进入空屋 |
| 水榭、草阵和月下 | `native_performance.py` 和原生人物的动作数据 | 身体、手腕和手指随同一段时间变化。站点等待与读档不能让两组人物同时出现 |
| 密报与逆转术式 | `intercept`、`reversed_rite` 和 `rite_checks.py` | 报信与举刀是同一人物的两次出场。双手托刀时检查掌面距离，叩拜时复核衣摆的两个形态目标 |
| 湖、退礼和推演 | `golden_lake`、`returned_gift`、`star_chart` | 湖面反射与湖底分开，湖心漩涡不能越到岸上。瓷瓶跟随持有者，阵盘与山川投影共用演出时间 |
| 竞价与天眼 | `auction`、`spirit_sight` | 两篇第 294 章使用不同阅读地址。核对手指、鼻侧和袖口，保持三人的灵光分开 |
| 化身与本体 | `oni_company.py`、`ember_arm.py`、`osaka_height.py` | 共用面甲、鬃发、甲片和指节。化身跪地、再生、消散。本体站立，衣甲上的分支裂纹单独制作 |

### 图志与路上的提示

[溙山图志](orbit.py)从西岸看过一条近链，保留水面、松木和远峰。用 [旋转检查](verify_orbits.py) 拦截两种问题。默认视角用 20 条视线检查可见物体与前后景深度，再把相机沿交互范围移到 525 个位置，检查近处遮挡。默认视角只测原始场景，避免倒影平面被算成一层实景。游戏里的 [图志水面](../../../../../../Sources/DivineFavoredCoupleApp/Rendering/Atlas/AtlasWater.swift) 使用世界坐标生成波纹，在白模模式下隐藏倒影。图志呈现凝固的一刻，行走中的水面另由金锁的动作驱动。

在 [表演计时](../../../../../../Sources/DivineFavoredCoupleApp/Play/ChapterPerformance.swift) 里，停顿帧、沿路的继续位置和提示可读时刻分别标定。返回手记时仍应接着原动作。改动后，在正常步速下检查手记出现的顺序和可操作时长，再从停顿点附近读档复看。瓷瓶、点名与托刀等关键手记在每秒 24 帧和 60 帧下都需连续显示至少 1.25 秒。机位与目标点都必须落在该手记的观察范围内。将交互点往后挪时，还要复核机位和下一个提示的距离。

### 火焰与拳势

`movement.rig` 导出从肩到中指的六个关节索引。`ArmRegrowth.swift` 校验顺序和时间窗，并用当前姿势移动灯光。复原期间，附加颜色的第一通道记录到关节的相对距离，透明度为零。保留原始 UV 给布纹与金属。可见几何和投影以相同的距离裁切。三个闭合发光面沿各自的关节运动，填住推进中的截面。Blender 写出的 V 在打包时会翻转，导出后须在游戏顶点上核对每个截面的起止时间。

`officer_fist.py` 在原始手形上逐节屈指。`oni_checks.py` 每秒取 48 个姿态，检查指尖与掌甲、拇指和膝甲。出拳窗口另测指节到胸甲剑痕的距离，检查整只手与护甲的三角形是否相交。一次接触发生在第 394 个整帧间隔后。改变攻击方向时，须连同测距射线和人物落脚点一起调整。半帧取样没有覆盖任意两次取样之间的全部时刻。

### 天台与河道

`skywalk_roof.py` 从路线边界取得连廊收口和风机平台位置。`canal_city.py` 和 `city_crowns.py` 分别控制街区与楼顶变化。风机叶片的局部坐标绕各自轴心旋转，每辆车所有三角形共用车道方向和纵向起点。移动后不可沿用静止包围盒剔除。停用动态效果时，风机、车流、水面与信号灯保留静态状态。

`verify_roof` 在打包文件里核对轴心、车灯、车道和水面坐标。`JourneyLightingTests` 直接调用 Metal，检查车辆循环前后的尺寸和停止时的位移。摄影机从检修道上行，观察角色低头和转身后，走过塔架，从连廊向下看河面。

## 三更至云舟的动作复验

| 地点 | 重开源件后检查 | 游戏中检查 |
| --- | --- | --- |
| `needle_light`、`stitched_turtle` | 李清然使用原生骨架。观察手指、布角和轻抬手肘时的袖根 | 近看与回看分别验证低头、抬眼和解释前的停顿 |
| `roof_watch`、`black_saber` | 枪尖和蛛腿的间距、酒盏与唇缘、抽刀前后刀尖与甲壳的位置 | 从天台沿坡步行，保持楼顶和工地的视线相通 |
| `rain_stag`、`sword_praise` | 逐个核对落脚、倒地后衣缘和鞋底、清然换脚时的鞋尖和衣摆 | 同机位绘制完整水膜、关闭反射、反射中仅保留环境、同帧重绘四张图。检查湿石面上的人物倒影和雨幕的破口 |
| `grey_omen`、`sky_barge` | 两场共用 `voyage.flying_deck`。重新打开两份工程，检查左舷支索、灯座、王守一、王德彪和陈怀安的衣着 | 前者以旁观视角看相遇。后者随清然走过同一艘船，保留舷边山峰和索具的位置 |

飞舟相遇用第 432 帧衔接两段回看，时刻从零计。王德彪八步上前，收足也有声音。`DeckApproach` 和 `deck_checks.py` 分别对照打包轨道与 Blender 鞋底。任小昭起跳后有单独的整体位移，眼球、手和腿继续相对身体运动。灰气只继承位移。检查腿与裙摆时包括半帧，越舷期间还要核对肩、袖口和帆索。

从人物近景切换到绣面或药盘时，先在桌外留出两者同框的角度。镜头以每秒 24 帧记录。`conversation_frame.camera_path` 在两段回看之间只保留一次共同帧，再补入游戏线性插值的半帧。`require_exchange` 按 16∶10 画面检查主体，边缘各留 5%。对话人物使用眼睑转轴，拾取动作跟踪手腕，静物使用近看标记。刺绣和评剑还要重开 Blender 工程，用蒙皮后的双眼中心复核清然，绣桌前另查两个手腕。转动镜头时应同时检查手、物件和脸有没有被遮住。投影通过只说明目标落在画幅内。

`windward_ridges.summit` 把山肩连到山顶，`windward_pines` 从各组岩壁上方向下求交后再落树。两条路线共用云层高度。雾从标高 −12.71 米开始变薄，在甲板下方的 3.27 米处消退。复测时同时打开两条路线的近景和船尾视图，并运行 `JourneyLightingTests.testBargeBelowDeckFogSurvivesTheChapterChange`，确认沿甲板的视线保持清晰，越过船舷向下看时，远处山脚比近处衰减更多。

`deck_checks.framing` 将五人的眼位和灰气中心投回 16∶10 画面，要求每帧至少有一个投影落在中央九成范围内。这项检查发现空转镜头，遮挡和人物朝向还要查看游戏画面。验证提示时，游戏使用上一帧呈现的时间判定能否阅读。调整手记位置后要重跑连续步行、近看和回看。

## 复验图志视角

```bash
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$art/verify_orbits.py"
swift test --build-system swiftbuild --filter AtlasLandscapeTests
```

Blender 按每处 15 个水平角、5 个俯仰角和 7 档缩放，在 USD 可见三角面上检查镜头中央的九条视线。沿观察轴前 22% 的距离里，最多容许一条遇到近景。可在脚本后加 `-- --shots 目录 地点名` 试验新取景。macOS 另用 SceneKit 实际加载网格、取景、旋转及缩放，再检查画面、材质和深度。采样不能覆盖所有连续角度，也不能判定画面构图好坏，仍需查看实机帧。

## 复验关键动作

- `procession.py` 以实际鞋底拟合坡度，按两条腿共同可达的高度确定骨盆，再算膝盖和脚踝。上山取前后两个地面高度重建鞋底倾角。献丹在第 180 帧等候玩家，四位行走者分别收步后再出发。重开工程时，`procession_checks.py` 按每秒 48 个时刻检查支撑脚、裙面、手指、袖口与丹炉。检查时使用真实步道和形变后的裙片。
- `bronze_stove.py` 的炉身和丹药同动。炉盖在握住提梁后使用另一条轨道。检验持续追踪同一掌面顶点，换手指贴近不能代替稳定的抓握。宫灯和格窗反光随观察位置变化，丹药自身不发光。
- 纱帘的 `silk` 和旗帜的 `flags` 用横向纹理坐标表示受风幅度。服装上的 `fittedSilk` 保留掠射光泽，衣褶由步态控制。不要让衣裙的平铺接缝继承帘布位移。导出、载入和资源复验都会拦截这种混用，`JourneyLightingTests` 另用相同位置和不同纹理坐标对比两种材质在 Metal 中的位移。

- `packing.py` 与 `Scripts/verify_journeys.py` 都逐面检查飘动物。花瓣、火星、雪片每个三角形的三个角共用一对 0 至 1 的速度和相位值。静止余火使用独立的发光材质。投影纹理坐标混进粒子会使三角形撕裂。
- `storm_checks.py` 在重开工程后核对口唇、指孔、托剑、剑尖轨迹和阴兵阵列。破口法线由第 201 帧的剑尖运动方向和斩击去向求出，血云和阵列共用第 207 帧的破境时刻。这里的帧号从零起算。Metal 测试从不同距离采样，检查前景遮挡和开口。
- `bow_study.py` 在导出后复核下摆形态、落掌和额头停留。下摆从石面向腰带累积正的高度增量，避免压低腰带时反折。动作验证保留关键帧之间的半帧。

- 运行上面的 Blender 复验命令时会禁用内嵌脚本，`verify_models.py` 重新打开工程，核对参考帧、父子轨道、相对贴图、棋子和棋盘的接触、标枪与船首的命中、三十六雷将、枪落台阶以及林灵零两次伸手。修改人物或物件位置时应一起复验。
- `action_contact.py` 对受控物件和人体做逐面接触检查。`traffic_checks.py` 检查车辆和飞剑运动覆盖的空间，按各自几何测量车轮半径和轴心位移，再比较一圈前后的车辆外壳及材质。
- `Scripts/verify_journeys.py` 在打包后的三角网上按每秒 48 个时刻检查刚体运动是否进入可走空间。保留采样点间的四元数短弧插值。风吹衣摆、毛发、浪花等顶点着色器位移仍须从游戏录像检查。
- `Scripts/test_journeys.py` 用反例检查两帧之间穿过通道、三角形顶点都在通道外而面穿过、父材质被局部染色覆盖、重号章节错位和出场区间非法等情况。

```bash
python -B -W error -m unittest discover -s Scripts -p test_journeys.py
python -B -W error Scripts/verify_journeys.py
```
