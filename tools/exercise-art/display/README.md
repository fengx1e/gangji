# 杠铃卧推动作库预览

`ex_0025-display.blend` 含卧推场景和全身分区检查场景。163 根骨骼驱动连续覆皮，工程保留 Diego 解剖层。全身 17 区使用同一套分区材质，对应目录中的权重。侧面和斜后方用于检查肩背、臀腿前后侧和小腿。卧推场景含主机位、侧视机位和握杠近景。

需要 Blender 4.5 LTS、Python 3 和 FFmpeg。在仓库根目录运行下列命令。Blender 在 PATH 上时可省略 `--blender`。渲染会输出 1080 像素的推起和下放静帧、360 像素的循环 GIF，以及带有 `media/0025.gif` 和署名说明的导入 ZIP。

```powershell
python tools/exercise-art/display/render_bench.py --blender "C:\path\blender.exe" --output "D:\exercise-art-preview\ex_0025"
```

[旧素材对照](REFERENCE-COMPARISON.md) · [素材来源和署名](THIRD_PARTY.md)
