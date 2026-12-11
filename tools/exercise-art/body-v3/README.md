# Body V3 — 静态全身解剖人偶（第三轮第二版：23 区 + 两级线条）

本目录包含第三轮第二版静态全身解剖人偶的完整无界面复现脚本与审阅图。全程采用 **100% 原生 CC0 MPFB 人体与内置局部肌肉修改器**（彻底移除按坐标推顶点与所有法线贴图/旧投影遮罩），在新人体上从零构建严格对齐 `muscle-regions.json` 的 **23 个 L/R 独立可高亮分区**与**一级/二级两级 3D 无接缝线条**，并同步输出 Cycles 柔光立体棚拍版与提亮版 Eevee 3 阶平面矢量卡通版供选型。

## 目录内容

- `build_body_v3.py`：主无界面 Blender 4.5 构建与渲染脚本（输出 7 行 × 3 视角 1024×1024 PNG，等效 95 mm 长焦，精确 `#F2F1EE` 米白背景；支持通过 `--regions-json` 直接读取 `muscle-regions.json` 中的 `mf` 23 区权重）。
- `region_map.py`：在新健硕 MPFB 人体 3D 流形细分网格上直接基于骨骼解剖地标构建严格左右对称的 23 区 3D 肌场，提取**一级线（23 区高亮边界）**与**二级线（纯解剖细节）**，并用 Cycles GPU 重心插值烘焙 2K 无接缝贴图与 23 区独立配色 ID 图。
- `stitch_sheets.py`：自动拼接 7 行对比总图与带中英文引线标注的 23 区正/背面分区 ID 图，并输出轻量化审阅图。
- `body-v3-comparison-preview.png`：7 行对比总图压缩审阅版（新体型、23 区 ID 图、两级线条、Cycles 卧推/下拉、Eevee 卡通卧推/下拉）。
- `body-v3-region-id-preview.png`：23 区正/背面中英文标注 ID 图压缩审阅版。

## 23 个标准分区（与 `muscle-regions.json` 完全一致，均支持 L / R 分侧）

`chest`、`deltoid-anterior`、`deltoid-lateral`、`deltoid-posterior`、`biceps`、`triceps`、`forearm`、`neck`、`abs`、`obliques`、`serratus-anterior`（新增）、`trapezius`、`rhomboids`、`lats`、`lower-back`、`gluteal`、`glute-medius`、`hip-flexors`（新增）、`quadriceps`、`adductors`、`hamstring`、`calves`、`tibialis`。

## 两级线条

- **一级线（23 区可高亮边界）**：1024 px 渲染下约 1.8 px，深一档中性灰（不透明度 0.68），正面/背面/3/4 粗细与深浅完全统一，与 23 区高亮遮罩亚像素锁死（零溢色、UV 接缝不断线）。
- **二级线（纯装饰解剖细节，不受高亮影响）**：线宽约为一级线一半、浓度更浅（不透明度 0.36），涵盖股四头（股外侧/股直/股内侧泪滴）、小腿（腓肠肌内外侧头与比目鱼肌）、肱三头（长头/外侧头）、胸大肌锁骨部/胸骨部分界、前锯肌锯齿、腹直肌横隔线与腹斜肌斜向轮廓。

## 无界面复现

```powershell
$env:BLENDER_USER_RESOURCES = "D:\Documents\ChatGPT\.codex\exercise-art-toolchain\profile"
& "D:\Applications\Blender\blender-4.5.14-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 `
  --python "tools\exercise-art\body-v3\build_body_v3.py" -- `
  --out "D:\Documents\ChatGPT\exercise-art-preview\body-v3-v2" --size 1024 --samples 96 `
  --regions-json "<path-to>\muscle-regions.json"

python "tools\exercise-art\body-v3\stitch_sheets.py" `
  --dir "D:\Documents\ChatGPT\exercise-art-preview\body-v3-v2" `
  --repo-sheet "tools\exercise-art\body-v3\body-v3-comparison-preview.png" `
  --repo-atlas "tools\exercise-art\body-v3\body-v3-region-id-preview.png"
```

## 许可与署名

- **基础人体网格、局部肌肉形态目标与骨骼**：MPFB 2.0.18（MakeHuman / MPFB 资产），许可 **CC0 1.0**。
- **23 区 3D 分割、两级线条与材质管线**：本目录 100% 原创代码生成，已彻底移除法线贴图与历史外部投影遮罩依赖；分区视觉布局参考 MuscleMap（MIT）正背面思路，未拷贝其 SVG 路径数据。
