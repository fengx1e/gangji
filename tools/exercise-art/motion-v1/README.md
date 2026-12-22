# 来硬的 · 高位下拉 ex_0197

单动作验证。以 PR #28 的 Body V3 为输入，输出两套三秒循环和主视角、侧视角的关键姿势图。所有输出写入指定目录，源码目录不包含成片。

## 一条命令构建

在仓库根目录使用 PowerShell 7。需要 Blender 4.5.14、Python 3.12 与支持 WebP 的 Pillow、FFmpeg 和 ffprobe。对比图使用系统中文字体。先准备 [Body V3](../body-v3/README.md) 生成的 `body_v3_study.blend`，贴图已打包。此阶段不再加载 MPFB 插件。

```powershell
./tools/exercise-art/motion-v1/build.ps1 `
  -BodyDir 'D:/Documents/ChatGPT/exercise-art-preview/body-v3-v3' `
  -OutDir 'D:/Documents/ChatGPT/exercise-art-preview/motion-v1-0197/final' `
  -Blender 'D:/Applications/Blender/blender-4.5.14-windows-x64/blender.exe'
```

可追加 `-Regions <muscle-regions.json 的路径>`，从交接包读取 `exercises.ex_0197.mf` 并验证。省略时使用同一份权重，背阔肌 1，肱二头肌、前臂、菱形肌各 0.5。两侧同时着色。重跑将覆盖输出目录中的同名文件。

## 工程与控制方式

- `pulldown.py` 从已打包的 V3 灰模重置站姿。锁定骨盆、双侧大腿及双脚，座面和压腿垫按网格实测确定。人物朝向 −Y，主视角约 141°，减少远手和头部的投影重合。胸高 1.08 m，87 mm 长焦。正侧相机只用于检查。
- 在 Blender 中播放 1–90 帧。唯一的时间曲线是空物体 `0197 · Stroke` 的 `travel` 属性。下拉 1 秒、停 0.25 秒、还原 1.5 秒、停 0.25 秒。30 fps 下两处停顿边界位于半帧。杠垂直移动，配重反向等距移动，钢索端点随同一属性变化。
- `Grip.L/R` 固定在专业杠的斜握段，握距 0.63 m。腕部目标通过 Child Of 跟随握点。以项目的解析两段 IK 和手掌局部坐标求解腕位与肘部极向，按行程采样成驱动曲线，手腕再复制受约束目标的世界变换。编辑时间曲线即可变速。变更握距、路径或骨架时，需要重新构建并复检。
- 肩、肘、腕、髋、膝、踝有局部坐标 Limit Rotation。采用 Preserve Volume。仅在动作副本上增加十个屈肘矫正形态键，按行程插值，缓解肘窝两侧软组织重叠。原始人体、分区贴图、两级线条都不变。
- `qa_check.py` 在渲染级细分网格上逐帧检查。皮肤顶点与器械解析包络计算有符号距离，使用未倒角尺寸，接触可能略有高估。上臂与躯干、前臂与上臂、手与头通过蒙皮权重分区，在不共享顶点的三角面间做 BVH 相交，并从交界面向内搜索，估计穿入深度。检查握点中心与握把表面、双侧座面和挡垫、双脚趾跟、头部净距、配重行程、固定骨骼漂移、肘角与首尾全部骨骼。限值按 5、10、30、1 mm 分别检验穿入、接触、头部净距和配重误差。逐帧估计不能保证任意子帧或任意新体型均无碰撞。
- `--mode quick` 仅作四帧诊断，不能用于出片。完整检查写出 `qa-report.json`，超限时以非零状态退出。通过后保存 `ex_0197.blend` 和其 SHA-256。渲染前再次核对报告和文件哈希。Eevee 从已检查工程切换材质、灯光与地面阴影，复用所有几何和驱动。
- `render_motion.py` 输出两种画风，`--stage stills` 可单独出静帧。每种风格目录有 6 张 1024×1024 PNG，以及中间序列 `frames/`。相同行程重用图像，停顿没有随机闪烁。`deliver.py` 导出 720×720 H.264、720 和 360 的循环 WebP。每个 WebP 包含 90 帧，帧时长采用 33/34 ms 分配，共 3000 ms。MP4 的重复播放由播放器控制。
- `comparison.png` 为主机位总图，`side-check.png` 为内部检查图。第 1、16、31 帧对应起点、下拉行程中点、底部。文本检查摘要在 `qa-summary.txt`。

## 来源

- 基础人体和骨骼沿用项目 [PR #28](https://github.com/fengx1e/laiyingde/pull/28) 和 Body V3 的来源记录。MakeHuman 社区的 MPFB 核心人体资产采用 CC0 1.0。
- 器械、握姿和几何检查改编自项目 [PR #29](https://github.com/fengx1e/laiyingde/pull/29) 的 `cfe81e7`，分别来自 `batch1/props.py`、`display/hand_grip.py` 和 `batch1/qa_check.py`。没有引入外部动作、器械网格或贴图。
