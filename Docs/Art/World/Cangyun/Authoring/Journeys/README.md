# 行旅场景制作

[章目和原作依据](../../../../../Narrative/CANGYUN_JOURNEY.md) · [行走地面](../../../../../../Sources/GameKernel/World/CangyunWalkRoute.swift) · [游戏图志](../Atlas/README.md)

## 在 Blender 里修改

使用 Blender 5.2 LTS 与自带的 OpenUSD、NumPy。在当前项目目录里打开 `Models/<地区>.blend`。世界单位是米，Z 向上，沿路前进是 +Y。场景中的相机和站点空物体是取景参考。人物、武器和运动构件有独立对象。角色与浮山的 `anchor` 属性指定运行时运动组，勿将其合入地形。

万青山、青云宗、剑阁、月影宗、沧波、幽都和极北的文件保存新增的近景。原图志的山体和建筑由 `packing.original_sections` 从对应 USD 读入，开单个近景源件时看不到这层。需要背景参照时，使用 Blender 的 USD 导入，单独放入参考集合并将参照网格设为不参与渲染。导出时会自动读取权威地景，不要重复导出参考物。其余新地点由同一组网格同时生成旋转图志和行走场景。平西镇使用[原本的制作入口](../Candidates/pingxi-woodland-road/README.md)。

- `book.py` 读取游戏共用的地面站点，配置机位、日光、雾和点灯。改动宽度或坡度后需重贴地，不能只改散列。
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

游戏测试同时检查连续操控、站点、相机净空、读档、互动与加载取消。在 Metal 对照中固定相机、人物、天空和风，先重画相同状态，再单独推进局部事件。可将 `DFC_RECORD_WALKS` 设到新的空目录，额外记录每秒 24 帧的连续画面。每一帧都由游戏模拟并提交给 Metal。SwiftPM 的 native 和 swiftbuild 有不同的资源路径，两种打包方式都在签名前逐文件核对。
