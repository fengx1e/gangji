# 杠铃卧推动作库预览

`ex_0025-display.blend` 是已经绑定和设好镜头的卧推工程。骨骼驱动连成一体的覆皮，工程内保留 Diego 解剖层，便于检查起伏和肌群定位。胸、肩、肱三头肌由目录里的动作权重驱动颜色。本轮只制作杠铃卧推的分区和动作。

需要 Blender 4.5 LTS、Python 3 和 FFmpeg。在仓库根目录运行下列命令。Blender 在 PATH 上时可省略 `--blender`。渲染会输出 1080 像素的推起和下放静帧、360 像素的循环 GIF，以及带有 `media/0025.gif` 和署名说明的导入 ZIP。

```powershell
python tools/exercise-art/display/render_bench.py --blender "C:\path\blender.exe" --output "D:\exercise-art-preview\ex_0025"
```

[素材来源和署名](THIRD_PARTY.md)
