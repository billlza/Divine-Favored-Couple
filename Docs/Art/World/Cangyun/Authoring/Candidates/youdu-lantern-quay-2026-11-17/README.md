# 苍云界 · 幽都国皇城元初节河街

第 595 章写到北洲幽都国皇城的元初节。长街挂花灯，街边江上有点灯的楼船。画稿把镜头放在黄昏雨后的河埠，取街道照明与建筑都可辨认的时刻。茶楼、摊棚、石拱桥的构造和相对位置属于美术设计。[《华灯初上》](https://fanqienovel.com/reader/7517633813137080894)

[参考画稿](Reference/Youdu_lantern_quay.png) · [画稿提示词](Reference/Youdu_lantern_quay.prompt.txt) · [同取景对照](Preview/Youdu_Comparison.png) · [全尺寸实渲](Preview/Youdu_lantern_quay.png)

[Cangyun_Youdu.blend](Cangyun_Youdu.blend) 是米制、可编辑的 Blender 场景。近景码头的木滑架上摆有两只开口柳编鱼篓，篓身与收口各有独立柳条。街上有雨湿石板、入水石阶、绕绳系船柱、设有陶器架的开放茶楼和芦棚摊桌。灯船有闭合侧板、木板甲面、瓦顶船舱及两根系缆。远岸的街屋、石拱桥和低山分开建模。街上与船上挂有带实体灯骨的丝灯，窗纸、雨水洼和河面共同呈现暖色反射。

Blender 重开验证检查岸街及茶楼入口、桥面与拱孔、船体水线和系缆接触，并核对 PBR 贴图的打包哈希和材质连接。渲染为 1672 × 941，使用 Cycles Metal，采样上限 42。[核验记录](Youdu_verification.json) · [材质、来源与授权](Textures/README.md)

布置由 `youdu_layout.py` 给出。岸街与拱桥、房屋、楼船、道具、材质和暮色光线分别在 `youdu_quay.py`、`youdu_buildings.py`、`youdu_boat.py`、`youdu_props.py`、`youdu_materials.py` 和 `youdu_light.py` 中。镜头和装配在 `youdu.py`。基础屋面、斗拱、贴图加载和渲染沿用已有苍云界模块。

```text
blender -b --python build_youdu.py -- build youdu --blend /path/to/new/Cangyun_Youdu.blend
blender -b --python build_youdu.py -- render youdu --blend Cangyun_Youdu.blend --image Preview/Youdu_lantern_quay.png --samples 72
blender -b --python verify_youdu.py -- Cangyun_Youdu.blend Preview/Youdu_lantern_quay.png Youdu_verification.json
```
