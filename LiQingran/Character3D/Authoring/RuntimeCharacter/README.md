# 李清然 · 角色制作与游戏验证

本目录从一个角色生成行走、雨夜初见、进餐与河畔演奏。主模和两套演出都使用同一份面部修形。改下颌时，检查[面部曲面](wanqing/planes.py)和[唇下明暗](wanqing/dermis.py)。改刘海时，一起检查[发束轨迹](wanqing/forelocks.py)、[覆盖图](wanqing/comb.py)和[表情中的间距](wanqing/contacts.py)。[青绦](wanqing/loom.py)使用沿布边的卷边和针脚，改变配色时光泽与起伏保持不变。

## 从哪个文件开始

| 要处理的内容 | Blender 工程或源代码 | 在游戏里负责什么 |
| --- | --- | --- |
| 脸、头发、全身比例、待机和走路 | [Qingran_Wanqing.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Qingran_Wanqing.blend) | Metal 主角。默认相机为 `Full length`，近景选 `Portrait`、`Front study` 或 `Temple detail` |
| 雨夜蜷缩、床下、桌旁两套手势、盆边洗碗与归屋 | [Qingran_Shelter.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Qingran_Shelter.blend) | `Qingran.usdc`，通过集合切换姿势，`Chopsticks` 相机可检查手指与筷子 |
| 茅屋、饭桌与林外 | [Wanqing.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Wanqing.blend) | 布景和灯位，链接同目录的 `Qingran_Shelter.blend` |
| 屋外柴棚与林坡 | [WoodStore.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/WoodStore.blend) | 独立布景包。与茅屋共用原点，木料端面、树皮与山石分开着色 |
| 笛子、指法与袖口 | [Qingran_Riverside.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Qingran_Riverside.blend) | `QingranFlute.usdc`，`Phrase` 看整体，`Playing portrait` 看上半身，`Fingering` 看整段指法，复核双手在 29 个动作采样中的取景，`Hairpin detail` 看银簪。每秒 24 帧，第 577 帧接回第 1 帧 |
| 溪流与岸边 | [Riverside.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Riverside.blend) | `FluteBank.usdz`，链接同目录的 `Qingran_Riverside.blend` |
| 手机、横竖握姿与出租屋 | [Handheld.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Handheld.blend) | 在场景选择器切换书桌与手持机位。出租屋导出为 `Rental.usdz`，游戏另将茅屋或溪畔实时画面送至屏幕材质 |
| 清晨门口、拆包和护符 | [Threshold.blend](../../../../Docs/Art/Interface/RentalRoom/Blender/Threshold.blend) | `Door` 和 `Charm` 相机对应两个场景。`Landing.usdz` 含 81 帧右手动作，游戏只在首次拆包时播放一次 |

这些工程可直接在 Blender 中打开。移动时请保留相同目录下的场景、角色文件和 `QingranSurfaces` 文件夹。主角、雨夜和溪畔使用相对路径连接四个材质库。肖像与发丝、手部、绸衣、雨衣各有一份嵌入式纹理，个别表演特有的色图仍在本场景内。[材质库导出](wanqing/portrait_library.py)逐项核对图片名、色彩空间、透明通道、尺寸和文件摘要，重开工程复核。只在 Blender 里手动雕刻的形变需要另存，回写制作步骤后才能在重建中保留。

## 游戏里如何复核

行走、溪畔和雨夜共用面部修形。[湖畔面部参数](wanqing/likeness.py)控制眉眼、颧部和口鼻。[发束风场](../../../../Sources/DivineFavoredCoupleApp/Rendering/Character3D/HairLayers.swift)按发束分配阻尼响应。检查发丝颜色时先用相同镜头同时看 `KnotScreen` 和 `Knot`。它们分别以单倍和双倍尺寸渲染，两个尺寸都检查发冠内层高光、外层亮丝和暗隙。`LakeHead`、`LakeFigure` 用于近照与全身对照，`LakeSun`、`LakeReverse` 固定相机改变光向。原画不参与渲染。

两套演出以 `Qingran.usdc`、`QingranFlute.usdc` 和同层的 `textures/` 作为整体分发。[导出程序](wanqing/actor_layers.py)保留 Blender 导出的原始 USDC 与 PNG 字节。同名纹理须逐字节一致。每套表演的文件清单和摘要写入 `PortraitLayers.json`，OpenUSD 逐项校验绑定，SceneKit 在应用包内读取对应的绝对文件路径。更新时应一起替换两份角色场景、纹理目录和清单。旧版角色 USDZ 会触发构建失败，五个独立布景仍使用 USDZ。

## 眼角与表情

[内眼角](wanqing/portrait.py)的褶皱会改变面部法线。改形后先重算法线，再拆分 UV、烘焙和导出。用 [眼睑检查](wanqing/face_check.py)比对两侧的最终法线与网格、闭眼时的眼睑与眼球间隙。行走角色的 [表情导出](wanqing/stage_face.py)按最终顶点顺序写入三套位移与旋转，位移单位为微米，旋转向量单位为万分之一弧度。改变拆点或顶点顺序后需要连同表情重建。

[闭眼接触面](wanqing/lid_contact.py)在绑定空间先卷合两侧睑缘，再沿鼻侧、中央和颞侧各自的深度压合。睫毛绕毛囊转动。检查时用 Blender 形状与游戏微米量化后的形状分别取样。中性表情及量化轨迹各检查 161 个闭合程度的非相邻三角形相交，另外用 5 组表情、41 个闭合程度检查眼球间距。全闭时每只眼睛从 36 个方向检查遮挡。离散方向不保证从任意角度都无缝。

两块皮肤图表的 `closure` 分别保存半闭与全闭时的切线框架旋转和局部遮蔽改变量。每个顶点另用两个有符号 16 位四元组，单独核对摘要，原三种表情仍保留各自的 48 字节记录。渲染前合成步幅为 64 字节的记录。改动闭眼目标后要同时重建两张图表、睫毛、雨衣和溪畔资源，并重导出使用角色顶点的静室。

[泪膜](wanqing/dermis.py)沿下眼睑与内眼角取样。[皮肤贴图导出](wanqing/surfaces.py)在 `SkinResponse.png` 的透明通道写入干燥程度，白色表示干燥。[行走材质](../../../../Sources/DivineFavoredCoupleApp/Rendering/Shaders.metal)和[雨夜、溪畔材质](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RainLights.swift)都用 `1 - alpha` 控制反射。保留四个独立通道，禁止预乘或丢弃透明通道。复拍时对照顺光、逆光和闭眼帧，分别检查反光的位置与眼角的色泽。

## 眉间发束、鼻翼与河畔宽袖

- [额发](wanqing/forelocks.py)在同一条发冠弧线下分成 28 束。根部按深度分层，短发在接近眉线时才从长束分离。[散发](wanqing/fringe.py)随发束末段转弯，转头和皱眉时要重新检查睫毛与发梢的距离。
- [眉间留隙](wanqing/contacts.py)在重开模型后检查眉毛、发束与内衬，并沿两种对角线检查表面相交。[行走风场检查](../../../../Docs/Art/World/Cangyun/Authoring/Journeys/arena_clearance.py)读取实际导出的三角形和发梢权重，按风场位移范围检查内衬与额发。它只覆盖指定表面，发束之间的交叠和转头时的亮度变化还需查看游戏回放。
- [鼻翼](wanqing/planes.py)在头部局部坐标中修形，单位为毫米。鼻孔两角下垂，中央成拱。下缘沿表面法线平滑，各种口型共用同一份位移。[皮肤贴图](wanqing/dermis.py)在原始烘焙坐标中采样。鼻翼背光面的颜色和粗糙度连续变化，鼻孔开口保留几何深度。
- 河畔演出的右袖由 [Trailing silk R 和 Silk corner R](wanqing/breeze.py) 依次带动。后一个关节只接收相对前一个关节的旋转差。两者的蒙皮权重之和等于这块布原有的受风权重，单个顶点最多受四个关节影响。腰绦沿用前一个关节。行走角色的 60 个关节和原绑定保持不变。
- [动作曲线](wanqing/silk_motion.py)在 24 秒内闭合，外角比肘下晚四分之一秒转向。修改衣褶后，先在定型的袖片上重新计算权重，再运行 `verify_wanqing.py` 检查 577 帧中的接触、翻面、法线与 USD 回读位置。`WanqingRenderingTests.testTheBrocadeTurnsWithTheBreezeAndClosesTheLoop` 通过游戏内的 SceneKit 骨架确认袖角有相对运动，两节都能回到循环起点。

## 饭后示警与归屋

[原著第三章](https://fanqienovel.com/reader/7442185102727053886)交代屋内用饭。[第四章](https://fanqienovel.com/reader/7442238996136067646)写到雨中洗碗和五只黑狼，前三只、后两只。归屋后她试图拖桌抵门，来不及堵住门又退到窗边。门窗上的雷火符先后挡住四只狼，最后一只转向林间，第三道符在半空中追上它。雷火留在雨中。李清然望向窗外，摇头，向天跪拜。檐下的灯、木盆、柴棚和落闩位置是为交代退路所作的场景设计。游戏将原著中购买并投放第三张符的操作合并为一次施符，不涉及付费。

| 游戏状态 | 机位和站位 | 检查重点 |
| --- | --- | --- |
| `wolves` | 林边全景，`WashMark` | 近处三狼，林中两狼。手分别贴近木盆边和盘沿，桌边的手与筷子已隐藏 |
| `warning` | 檐下 `WashMark` 拉至全景，开门时切进屋 | 回头、侧滚避扑、右手掷盘、起身绕过木盆、左手推门、跨槛、转身关门、落闩。开启减少动态效果时保留抬头后转场 |
| `warning` 室内 | 拖桌近景转窗边 | 两次用力，桌腿与双手同向，受惊后松手绕行。桌子只挪动一段，仍没能挡住门 |
| `warning` 屋外 | 正门、窗棂、林间 | 门前两只，窗边两只。最后一只转身时等待玩家点击按钮、按空格或回车，第三张符从空中落下 |
| `warning` 窗内 | 从窗边连续后移至床与桌之间 | 望向余火、摇头、抬眼、闭目伏拜、撑起上身。检查两手、额发和膝前衣褶，窗纸上的反光应缓慢消退 |
| `warning` 回门 | 从床边绕桌角跟拍到门闩 | 先后收脚，撑起后沿过道回门，左掌扶闩，撤手后慢慢坐下。双脚轮流支撑，桌缘和床脚不穿过衣裙 |
| `safe` | 门内 `RefugeMark` | 坐回门后，护符余光已退，手收回膝前。保留最后一帧的站位、衣裙和手臂约束。开启减少动态效果时直接使用静态避险姿势 |

[旧衫骨架](wanqing/flight_rig.py)给盆边手臂添加独立的肩肘控制。裙身在腰头固定，下摆跟随膝和踝。[窗前叩谢](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/WindowSalute.swift)用 20.25 至 25.15 秒之间的稳定跪姿解算伏拜。镜头在 16.66 秒回到室内时，`Kneeling_folds` 已沿腰线展开。同一张裙网从站姿延续到门后对白。`Kneel_lap` 为屈膝留出布量，`Kneel_hem` 控制衣摆与地板的距离。鞋面和袜筒在踝上方按同一圈顶点分开，长裙收拢时只隐藏上段。左右 `Fan_L` 与 `Fan_R` 控制裙侧余摆，贴地的一圈始终跟随 `Kneel_hem`。Drape_L 和 Drape_R 在前臂下方牵动肘袋，沿布面行号给补丁与底布分配相同的权重。新增控制骨均采用单位缩放，避免将原裙骨的缩放舍入到 USD 的半精度后产生位置误差。改骨架时同时检查 [USD 绑定](wanqing/packages.py) 与 [游戏中的关节位置](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RetreatRig.swift)。

伏拜时，肩部随重心略向前送。膝上的布由 `Kneel_lap` 收回，膝前的浮褶由 `Kneel_hem` 下的 `Kneel_tuck` 向内压，两者共用伏拜深度。蒙皮只从原有下摆权重中分配，单点至多受四根骨骼影响。两侧宽袖的袖山仍缝在肩上。调整[裙褶分配](wanqing/folds.py)后，用 [RetreatTests](../../../../Tests/DivineFavoredCoupleTests/RetreatTests.swift) 回读第 549、556 帧。沿俯身方向，把两边袖根前九圈顶点投向膝前衣褶，每个四边面分别取两条对角线，前后距离须超过 2 毫米。

[布料运动](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RefugeCloth.swift)按示警时钟和脚步相位求值，左右两片错开跟随。她先以左掌承重，让受伤的右腕晚落、先收。起身时先踩实右脚，把腰抬出跪姿后再跨步。扶闩时，前臂经过向内下垂的中间方向，避免朝向与绑定姿势相反时突然翻转。左手离开门闩后，右手在桌角门侧收回。落座后余摆在对白开始前消失。重复采样、暂停和切换到手中手机都应得到同一时刻的姿态。

[步点与时间](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RetreatPath.swift)使用场景缩放前的米制坐标，Y 轴向上。场景与手机共用[示警时钟](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/WarningClock.swift)。正常演出长 33.5 秒，不含暂停和 14.42 秒处等待施符的时间。迟到的回调也不会越过等待点。漏帧时用离手时刻计算盘子初始位置。[门扇与机位](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RetreatShot.swift)使用同一根门轴带动木板、铜环与雷火符。[拖桌与运镜](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/ShelterDefence.swift)将桌缘位置转入角色局部坐标，再由手臂约束解算。[窗前到门后](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/RefugePath.swift)在同一个镜头内完成下跪、伏拜、起身、行走、转身和坐下。相机先拉开再下移，跨过桌角时沿过道转向，最后对齐 ShelterEye 和 ShelterAim。桌子留在移动后的地方，重播时回到原位。

[雷火符](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/ThunderSeal.swift)把金色电光分成细芯与雨雾散光。火焰先附在湿地上，水汽随后升起，底部染上火色，顶部转冷。火星、蒸汽与室内反光均按同一示警时间采样，跳帧和重播时回到对应位置。水汽与运镜属于场景演出。

[窗纸透光](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/HutWindow.swift)把雨线和枝影画在两扇油纸的现有材质上。两扇共享世界坐标与时间，雷火余光和室内补光同相变化，冷雨在回到门边后才渐隐。白模检查替换原物体材质时，这层效果会一起卸下。

[狼群](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/WolfAssault.swift)的起跑与落点使用场景坐标。室内两盏竹灯按各自吊绳的长度摆动。关门、撞门和雷击提供依次衰减的冲量。跟拍时会看到柴棚朝屋内的板墙，`SouthBoards` 与柴棚一起导出到 WoodStore。[雷火](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/ThunderSeal.swift)按命中时间逐段展开。修改门窗或地面时同时检查符纸起点、狼的落脚点和照在窗棂上的反光。屋后柴棚和两侧岩坡由[场景脚本](../../../../Docs/Art/Interface/RentalRoom/Blender/wanqing_store.py)生成，与茅屋和角色统一换算为米。镜头反打可见的 29 棵杉树和林间树木共用[树干和针叶的制作方法](../../../../Docs/Art/Interface/RentalRoom/Blender/wanqing_woodland.py)，各自的根系沿对应坡面铺开。

[屋檐和门闩](../../../../Docs/Art/Interface/RentalRoom/Blender/wanqing_eaves.py)定义两处站位。调整盆、盘或门板时，在[动作校验](wanqing/wash_check.py)里复核双手在 97 帧中是否漂移、两侧接触间距及衣摆与地面的关系。[抬头与行礼](../../../../Sources/DivineFavoredCoupleApp/Rendering/RainStage/HutGesture.swift)共用呼吸骨架，换场时先清除上个动作的约束权重。宽袖随河畔演出的骨架运动，盆边用单独的旧衫袖片。

在支持 Metal 的 Mac 上从仓库根目录复拍。`Woods`、`Warning`、`Afterward` 对应三个机位，`PhoneWarning` 和 `PhoneRefuge` 用来核对手持手机里的二次渲染。检查途中五帧时，按 Dodge、Platter、Run、Sill、Lock 的顺序查看。再打开 WideDoor 检查 13∶6 的手机画幅右边缘。镜头会根据俯仰和视角向床侧转，避免拍到木墙外。拖桌与退让看 PushTable、ToWindow 和 AtLattice。宽画幅下另看 WideWindow 和 WidePursuit，确认屋角和林道后方都有山坡与杉树。扑门和门窗两次触发看 DoorRush、DoorFire、WindowFire。依次检查 LastWolf、SkyFire 和 AfterStorm，核对施符前后及雨中余烬。下跪、抬头、俯身和回升对应 Lower、Salute、Kowtow、RiseAgain。按 Plant、Aisle、AtBar、SitDown、DoorRest 检查起身到对白的衔接。用 WideWatch、WideLower、WideSalute、WideStand、WideAisle 和 WideSit 检查手机画幅的头顶、指尖、木墙和坐姿。

```sh
set -eu
mkdir -p .build
frames=$(mktemp -d "$PWD/.build/eaves.XXXXXX")
DFC_CHARACTER_EVIDENCE="$frames" swift test --build-system swiftbuild --jobs 3 \
  --filter 'RetreatTests|WanqingRenderingTests.testChapterShots|WanqingRenderingTests.testHandsetReceivesFreshDrawsAcrossChapterAndFluteSwitches|PortraitExpressionTests.testTheWarningTurnsHerHeadAndResetsWhenSheLeavesTheBasin'
printf '%s\n' "$frames"
```

## 游戏资源与 CI

开发分支、主分支与合并请求均在两组 macOS 环境中验证。Xcode 27.3 使用 Swift Build，macOS 15 上的 Xcode 26.3 使用 SwiftPM 原生构建。两组作业各自完成游戏签名、渲染和完整测试后，再分别上传应用与实机画面。同一开发分支的新推送会取代未结束的同类作业。排队时查看 runner_id、runner_name 与正在执行的步骤。

[资源检查](../../../../Scripts/verify_character_assets.py)可直接从仓库根目录运行，依赖项和版本见 [CI 工作流](../../../../.github/workflows/ci.yml)。它读取随游戏分发的网格、纹理和法线，核对主模摘要，逐一打开两份角色 USDC 和五份布景 USDZ。Blender 复核与它共用[同一组文件检查](wanqing/packages.py)，之后再检查源工程、动作和接触关系。

```sh
set -eu
python3 -B -W error Scripts/verify_character_assets.py
(cd LiQingran/Character3D/Authoring/RuntimeCharacter && python3 -B -W error -m unittest discover -s tests)
(cd Docs/Art/Interface/RentalRoom/Blender && python3 -B -W error -m unittest discover -s tests)
```

macOS 任务在 `scene-render-evidence/character` 中保留原始游戏画面。`ReferenceFace`、`Eye`、`Blink3` 和 `Knot` 便于查看额发、眼睑与发冠。`Tie`、`Sash`、`Standing` 和 `PingxiDay` 分别展示腰结、垂带、全身与进镇素衣。`StageRainClose` 和 `StageFluteClose` 使用开篇和河畔的演出相机。工作流会检查这些原帧是否存在。下载 `Divine-Favored-Couple-macOS` 后先展开外层归档，再解压内层 ZIP 才能取得完整的应用包。

## 复拍和检查

在支持 Metal 的 macOS 上执行，原始 PNG 会写到新建的目录。拍摄时加载游戏包，保留角色蒙皮、材质、灯光和游戏相机。演出场景通过点选李清然切到近景。

```sh
set -eu
mkdir -p .build
camera=$(mktemp -d "$PWD/.build/qingran.XXXXXX")
DFC_CHARACTER_EVIDENCE="$camera" DFC_PORTRAIT_DETAILS=1 swift test --build-system swiftbuild --jobs 3 \
  --filter 'CharacterNativeRuntimeTests.testIllustrationCameras|PortraitStageTests.testStoryAndRiversidePortraits'
printf '%s\n' "$camera"
```

[手部测试所用的基础网格](../Character/SourceAssets/body/data/3dobjs/base.obj)保留 MakeHuman 的 [CC0 声明](../Character/SourceAssets/BODY_LICENSE.ASSETS.md)。[上游来源](https://github.com/makehumancommunity/mpfb2/blob/80919fa4682335c41847f761a4d79dcad4124732/src/mpfb/data/3dobjs/base.obj)的文件摘要为 `8e761e6624b8f54536409135d1636da63b32486a90d4897f84e121d144f6fb4c`。头部和身体的许可随游戏网格及工程分发。

## 从头生成

[上游制作阶段](../Hero/lib/paths.py)依赖单独准备的 ICT 数据、MPFB 2.0.17 隔离配置和 H 方案的中间产品。[生成工具](../Hero/tools/produce.py)按阶段核验输入和摘要。输入文件和版本见 [ICT](../Hero/sources/asset_sources.json) 和 [MPFB](../Hero/sources/generator_sources.json)。仓库不包含 `.build/hero`、`.build/tooling` 缓存或私人参考画。游玩、复拍、CI 以及重开已发布的 Blender 工程都可以直接使用仓库里的成品。

完整重建需先准备 `s12_hero_body`、`s13_hero_figure`、`s40_bake`、`s60_outfit`、`s70_rig`、`s71_skin` 及其输入。制作题签需要 macOS 中文字体。核对成品时，可直接运行下面的 `verify_wanqing.py` 并去掉 `-- --stage "$stage"`。

## 构建与复核

从仓库顶层执行，下例使用本轮验证过的 macOS Blender 5.2.1 LTS。每次创建独立目录，先查看生成结果再替换项目资产。保留输出中引用的许可文件。

```sh
set -eu
blender=/Applications/Blender.app/Contents/MacOS/Blender
python=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
author=LiQingran/Character3D/Authoring/RuntimeCharacter
workshop=Docs/Art/Interface/RentalRoom/Blender
mkdir -p .build
stage=$(mktemp -d "$PWD/.build/wanqing.XXXXXX")
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$author/build_wanqing.py" -- --output "$stage"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$author/verify_wanqing.py" -- --stage "$stage"
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P "$author/tests/blender_ground.py" -- --stage "$stage"
(cd "$author" && "$python" -B -W error -m unittest discover -s tests -v)
(cd "$workshop" && "$python" -B -W error -m unittest discover -s tests -v)
```
