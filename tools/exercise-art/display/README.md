# 杠铃卧推动作库预览

`ex_0025-display.blend` 含卧推场景和全身 17 肌群检查场景。163 根 MPFB 骨骼驱动连续健壮运动体型皮肤网格与独立 3D 紧身短裤，表面通过 Cycles 烘焙并内嵌了 2K 切线空间法线贴图、2K 肌群沟壑/肌纤维/肌腱复合贴图以及 6 张 1K 17 肌群分区蒙版（源自 Diego Luján García 解剖模型），由目录 `catalog.js` 权重自动驱动高亮。

需要 Blender 4.5 LTS、Python 3 和 FFmpeg。在仓库根目录运行下列命令导出 1080 像素推起/下放静帧、360 像素循环 GIF 以及带 `media/0025.gif` 和署名说明的导入 ZIP：

```powershell
python tools/exercise-art/display/render_bench.py --blender "C:\path\blender.exe" --output "D:\exercise-art-preview\ex_0025"
```

如需从头重建体型、3D 紧身短裤并重新烘焙 2K/1K 解剖贴图，运行：

```powershell
blender -b tools/exercise-art/display/ex_0025-display.blend --python-exit-code 1 --python tools/exercise-art/display/build_athletic_body.py -- --diego "C:\path\diego-ecorche-python.glb" --save tools/exercise-art/display/ex_0025-display.blend --preview "D:\exercise-art-preview\rebuild"
```

[旧素材对照](REFERENCE-COMPARISON.md) · [素材来源和署名](THIRD_PARTY.md)
