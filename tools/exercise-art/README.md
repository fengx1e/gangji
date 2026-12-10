# 杠迹动作动图原型

本目录包含杠铃卧推 `ex_0025` 的可编辑 Blender 工程、场景生成脚本和导出脚本。工程沿用原型的 163 根 MPFB 骨骼和卧推循环，保留原创器械、相机和灯光可编辑。第二版增加了胸、肩、上臂和大腿的轮廓体积，把 Z-Anatomy 双侧表层肌肉逐区配准后投影到 MPFB 的静止姿态，用 Cycles 烘焙出内嵌的 2048×2048 切线空间法线贴图。

17 个肌群分区沿插值后的边界切入网格，并保留 UV 与蒙皮权重。导出从 Android 的 `catalog.js` 读取肌群权重，再按面赋色。卧推以深珊瑚色显示胸大肌，以浅珊瑚色显示肱三头肌和三角肌。缺失权重显示底色，0.75 使用中间色。Freestyle 沿裸露人体的标记分区边缘画细线。

## 导出

需要 Python 3.10+、Blender 4.5 LTS 和 FFmpeg。以下从仓库根目录运行。若程序未加入 PATH，可用 `--blender` 或 `--ffmpeg` 指定可执行文件的绝对路径。

```powershell
python tools/exercise-art/render.py ex_0025 --out ..\exercise-art-preview
```

脚本生成循环 GIF、两张 1080×1080 PNG，以及可通过「我的 → 关于杠迹 → 导入动图 ZIP」使用的 `0025-import.zip`。ZIP 内只有 `media/0025.gif`。现有打包参数 `-PexerciseMediaZip=<ZIP 路径>` 可将它随 APK 内置。`--previews-only` 仅导出两张单帧，`--gif-only` 导出 GIF 和 ZIP。无可用 GPU 时可试用 `--engine CYCLES`。App 会保留已导入的同名 GIF，预览使用没有导入过这个编号的测试环境。

直接打开 `ex_0025.blend` 或运行渲染脚本时，网格、骨骼、贴图、分区和关键帧都在工程内，Blender 无需安装额外插件。

要从头重建场景，在 Blender 4.5 LTS 的 **User Default** 扩展库安装 MPFB 2.0.18。下载 [Z-Anatomy 官方图谱归档](https://raw.githubusercontent.com/Z-Anatomy/Models-of-human-anatomy/master/Z-Anatomy.zip)，只解压其中的 `Z-Anatomy/Startup.blend`。制作时使用的 ZIP SHA-256 为 `e029688545627bd0214b269e1063143abb580aad72b2c2445d6d8a9a0d9da736`。构建脚本只读取指定的图谱网格，渲染工程内含烘焙结果。以下命令会覆盖本目录的工程文件，保留手工编辑时请先复制工程。

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python tools/exercise-art/build_bench.py -- "D:\art-sources\Z-Anatomy\Startup.blend"
```

后续动作需要各自的场景或可复用的动作模板。本原型脚本的场景参数和时间轴只定义了一个动作。需重新调整卧推时，可以改 `build_bench.py` 里的握距、轨迹和机位再重建，或在 Blender 里编辑已有的动作曲线。

## 原型记录

- 环境准备约 5 分钟。本机已有 FFmpeg，用便携版 Blender 4.5.4 LTS 与独立的 MPFB 2.0.18 扩展配置。
- 从编写到产出卧推 GIF 约 12 分钟墙钟时间，部分准备与环境部署并行。包括 17 区划分、骨架与道具、机位对比和压缩，另做了文件校验与验收记录。
- 同器械、同动作模板的变式先按 20–60 分钟／个估算。需要新器械或新动作模板先按 1–3 小时／个估算。两档都含检查姿势、碰撞和小尺寸可读性，待新动作验证。
- 1324 个动作中，器械分类有 1002 个属于自重、杠铃、哑铃和绳索。常用器械和动作模板补齐后，暂估 700–950 个（约 53%–72%）能沿用这一流程。估算基于目录的器械分布与名称抽样。跳跃、交替、多阶段动作和独立固定器械会影响复用率。
- 第二版锁定点位于肩线向胸口约 7.1 厘米处。检查了全部 36 帧及帧间中点，共 71 个时刻，头部与杠铃杆、铃片均无网格相交。
- 交付 GIF 为 360×360，36 帧，2.4 秒无限循环。两张关键帧均为 1080×1080。未连接设备实测 App 界面导入。

第三方素材和工具出处见 [THIRD_PARTY.md](THIRD_PARTY.md)。
