# 杠铃卧推动作库预览

`ex_0025-display.blend` 含卧推场景和全身 17 肌群检查场景。163 根 MPFB 骨骼驱动连续健壮运动体型单一皮肤网格（短裤区域通过 2K UV 遮罩直接在人体表面着色，无独立短裤网格），表面内嵌 Cycles 烘焙的 2K 切线空间法线贴图、2K 肌群沟壑/肌纤维/肌腱复合贴图、2K 短裤区域遮罩以及 6 张 1K 17 肌群分区蒙版（源自 Diego Luján García 解剖模型），由目录 `catalog.js` 权重自动驱动高亮。

握持动作抽离为可复用模块 [`hand_grip.py`](hand_grip.py)（`wrist_transform_for_handle` + `apply_anatomical_grip`），采用纯骨骼局部解剖关节角（指节零位移、单自由度屈伸、自然掌骨弧度与拇指对掌），按把手半径 `bar_radius` 自动缩放卷曲度，后续所有杠铃、哑铃、绳索拉杆与引体类握持动作均可直接复用。

需要 Blender 4.5 LTS、Python 3 和 FFmpeg。在仓库根目录运行下列命令导出 1080 像素推起/下放静帧、360 像素循环 GIF 以及带 `media/0025.gif` 和署名说明的导入 ZIP：

```powershell
python tools/exercise-art/display/render_bench.py --blender "C:\path\blender.exe" --output "D:\exercise-art-preview\ex_0025"
```

如需从头重建体型、闭合握杠并重新烘焙 2K/1K 贴图，运行：

```powershell
blender -b tools/exercise-art/display/ex_0025-display.blend --python-exit-code 1 --python tools/exercise-art/display/build_athletic_body.py -- --diego "C:\path\diego-ecorche-python.glb" --save tools/exercise-art/display/ex_0025-display.blend --preview "D:\exercise-art-preview\rebuild"
```

[旧素材对照](REFERENCE-COMPARISON.md) · [素材来源和署名](THIRD_PARTY.md)
