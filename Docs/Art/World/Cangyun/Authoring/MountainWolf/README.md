# 苍云演武场 · 山中狂兽

游戏使用灰狼的立体网格、毛色、法线及表面粗糙度贴图。源模型为 Mint 发布的 Gray Wolf，采用 CC0 1.0，原模型含 19,450 个三角面。保留原始 GLB，用 Blender 统一到足底为零、耳尖高 1.07 米的演武场坐标。行走时两组对角足交替受力，警戒时胸背、尾巴和头部有轻微动作。扑击、贴地投影与战斗时钟同步。[原模型与许可](https://mint.gg/free-3d-models/gray-wolf) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

[打开可编辑的 Blender 工程](MountainWolf.blend) · [查看原始灰狼模型](grey-wolf.glb)

在仓库根目录调用 Blender 可重建模型或导出游戏资源。执行 `model` 会从原 GLB 重建 .blend，`bake` 读取已保存的模型、形态键和贴图。

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 1 \
  -P Docs/Art/World/Cangyun/Authoring/MountainWolf/build_wolf.py -- bake
```
