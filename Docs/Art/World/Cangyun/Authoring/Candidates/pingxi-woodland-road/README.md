# 苍云界 · 平西镇外树林、街巷与山岭

街口右侧停放运粮车，轮箍、榫接轮辐、车轴和驻车撑脚可单独编辑。车轮和撑脚与坡面的接触，在重开源件时逐点核验。[素模与材质近景](../../Atlas/Preview/WorkshopDetails.jpg)

原著在《民女刘翠娥》中写到飞剑落在镇外树林，陈怀安随后带李清然步行进镇。镜头、坡度、房屋形制与距离是本场景的改编设计。官方目录中有两条显示为第 583 章的条目，本场景使用《民女刘翠娥》的稳定链接。[原著正文](https://fanqienovel.com/reader/7516192458456171070)

[参考画稿](Reference/Pingxi_woodland_road.png) · [提示词](Reference/Pingxi_woodland_road.prompt.txt) · [同机位对照](Preview/Pingxi_Comparison.png) · [全尺寸实渲](Preview/Pingxi_woodland_road.png) · [可编辑源件](Cangyun_Pingxi.blend)

## 场景与移动

在“苍云界行旅”选择平西镇，可以从林间出发，也可以恢复存档里的路线检查点。用 W 或上箭头前进。转动镜头能看见身后的林坡。打开暂停菜单后选择“返回剧情”可回到进入行旅前的剧情选择。打开覆盖层、失焦或暂停时会清除移动输入。

出街口后继续走，穿过两间粮屋，沿田边石道上岭。在望山亭前靠左或靠右均可绕到亭后。下山时，村口、树林和身后的群山在同一片地形中。原著[《中州南朝》](https://fanqienovel.com/reader/7515832300521669182)描写了从高空看山川、云雾和仙鹤。望山亭、田埂的位置和飞行队形为游戏改编。

进入行旅和恢复位置时会重置移动速度及跟随镜头。存档沿用 v7。读档会核验路线、朝向、边界与地面高度。

## 望山亭秋色

迎山一侧的[朱漆格栅和两盏六角灯](pingxi_pavilion.py)固定在亭架上，隔着石栏可见[两种树形的秋枫](pingxi_maple.py)。四股泉水在山口分流。水流越接近潭面，水帘边缘越零散。水雾的中心由水面网格的米制 UV 反算，视线到前景石块为止。零时刻可复现相同水流。山亭、秋色与水景是游戏对沿途环境的美术拓展。

导出时，少量重复的静态陈设按材质合并，大片树林继续共用网格。顶点与索引文件采用 zlib 无损压缩。载入时先检查文件摘要，再按顶点数、步幅和索引数限制解压长度，校验原始数据摘要与完整的输入消耗量。早期未声明压缩格式的网格仍按原始字节读取。请同时替换同批次的清单、顶点、索引和反射贴图。

原场景保存在 `Cangyun_Pingxi.blend`，可单独打开 `Pingxi_Harvest.blend` 编辑新增物件。后者以色样标明木材、岩石与麻布，导出行旅时关联基础场景中已打包的实物扫描。更改基础场景、屋舍轮廓或路线时，需按下方步骤在新目录重建附加场景。已有手工修改时，先保存并在新一版核对迁移结果。山河图志与旧版 Cycles 预览仍取自基础场景。

## 制作和导出

平西镇步行场景有 2,780,156 个顶点、3,323,559 个三角面、11,628 个实例、127 个材质分段和 37 张贴图。

从仓库根目录执行。以下命令在独立目录重建附加场景，保留可编辑的原件。

```sh
set -eu
blender=/Applications/Blender.app/Contents/MacOS/Blender
town=Docs/Art/World/Cangyun/Authoring/Candidates/pingxi-woodland-road
mkdir -p .build
out=$(mktemp -d "$PWD/.build/pingxi.XXXXXX")
cp "$town/Cangyun_Pingxi.blend" "$out/"
"$blender" -b --factory-startup --disable-autoexec "$out/Cangyun_Pingxi.blend" --python-exit-code 1 \
    -P "$town/build_harvest.py" -- "$out/Pingxi_Harvest.blend" Sources/GameKernel/Config/cangyun_walk_pingxi.json
"$blender" -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P "$town/export_pingxi.py" -- "$out/Cangyun_Pingxi.blend" "$out/runtime"
```

## 核对游戏资源

在装有 NumPy 的 Python 3.12 环境中检查仓库内的资源。用 Xcode 27.3 或兼容的 Xcode 26.3 在支持 Metal 的 Mac 生成实机画面。CI 会检查八个山岭与山泉画面是否随测试生成。

```sh
python3 -B -W error Scripts/verify_walk_assets.py
mkdir -p .build
export DFC_WORLD_EVIDENCE=$(mktemp -d "$PWD/.build/valley.XXXXXX")
swift test --jobs 3 --filter 'CangyunRuntimeTests|PingxiRidgeTests|WalkMeshBufferTests'
```
