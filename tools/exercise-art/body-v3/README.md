# Body V3 — 静态全身解剖人偶研究（第三轮）

本目录包含第三轮静态全身解剖人偶的可无界面复现脚本与对比总览图。本轮仅验证人体造型、表面材质、3D 无接缝肌肉分区线、细化肌群分区、灯光风格（Cycles 柔光棚拍 vs Eevee 3 阶卡通）以及头部方案（简洁人偶头 vs 现有详细头），不含动作、器械与 GIF 导出。

## 目录内容

- `build_body_v3.py`：主无界面 Blender 4.5 构建与渲染脚本（输出 1024×1024 正面 / 背面 / 3/4 三视角 PNG，等效 95 mm 长焦）。
- `region_map.py`：在 3D 流形细分网格上执行左右镜像对称化、3D 拉普拉斯平滑、21 区细化拆分、子边等值线提取与 Cycles GPU 重心插值 2K 烘焙（生成 3D 等宽无接缝分区线、肌块内部柔光渐变与零溢色 21 区 × L/R 遮罩）。
- `stitch_sheets.py`：自动拼接总对比图、法线开关对比图、头部对比图与轻量化仓库审阅图。
- `body-v3-comparison-preview.png`：压缩后的全步骤对比总览图（供审阅）。

## 细化 21 区（均支持 L / R 独立分侧高亮）

- 胸与上肢：`chest`、`deltoid-anterior`（三角肌前束）、`deltoid-lateral`（三角肌中束）、`deltoid-posterior`（三角肌后束）、`biceps`、`triceps`、`forearm`、`neck`
- 躯干与背部：`abs`、`obliques`、`trapezius`（斜方肌）、`rhomboids`（菱形肌）、`lats`（背阔肌）、`lower-back`
- 髋与下肢：`gluteal`（臀大肌）、`glute-medius`（臀中肌/髋外展肌）、`quadriceps`、`adductors`、`hamstring`、`calves`、`tibialis`

## 无界面复现

在 Windows PowerShell 5.1 下执行（需 Blender 4.5 LTS 与 MPFB 2.0.18 扩展）：

```powershell
$env:BLENDER_USER_RESOURCES = "D:\Documents\ChatGPT\.codex\exercise-art-toolchain\profile"
& "D:\Applications\Blender\blender-4.5.14-windows-x64\blender.exe" -b --factory-startup --python-exit-code 1 `
  --python "tools\exercise-art\body-v3\build_body_v3.py" -- `
  --out "D:\Documents\ChatGPT\exercise-art-preview\body-v3" --size 1024 --samples 96 --steps all

python "tools\exercise-art\body-v3\stitch_sheets.py" `
  --dir "D:\Documents\ChatGPT\exercise-art-preview\body-v3" `
  --repo-sheet "tools\exercise-art\body-v3\body-v3-comparison-preview.png"
```

## 许可与署名

- **基础人体网格与骨骼**：MPFB 2.0.18（MakeHuman / MPFB 资产），许可 **CC0 1.0**。
- **原始 17 肌群 UV 遮罩与可选柔和法线源**：沿用仓库 `display/ex_0025-display.blend` 内由 Diego Lujan Garcia 的《Ecorche - Anatomy study》烘焙的贴图，许可 **CC BY 4.0**。
- **分区视觉风格参考**：仅参考了 MuscleMap（MIT）正面与背面图的分区视觉思路，未拷贝任何 SVG 路径或外部矢量数据；所有 3D 边界线与肌群细分均为本目录原创 3D 流形算法生成。
