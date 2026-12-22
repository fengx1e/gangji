# 来硬的人体研究 · 第三轮 V3

本目录在项目 `antigravity/exercise-art` 的 `d768458` 静态人体基础上迭代。代码和预览输出彼此独立。只做站立 A 姿势，动作编号只用于选择肌群权重。

## 复现

使用 Blender 4.5.14、已安装 MPFB 2.0.18 的 Blender 配置目录，以及装有 Pillow 的 Python 3。Blender 自带 NumPy。以下为本机 PowerShell 命令，在仓库根目录运行。初次运行需要等 2K 贴图烘焙完成。输出请放在独立目录，重跑会覆盖同名文件。

```powershell
$env:BLENDER_USER_RESOURCES = "D:\Documents\ChatGPT\.codex\exercise-art-toolchain\profile"
$blender = "D:\Applications\Blender\blender-4.5.14-windows-x64\blender.exe"
$src = (Resolve-Path "tools/exercise-art/body-v3").Path
$dst = "D:\Documents\ChatGPT\exercise-art-preview\body-v3-v3"
& $blender -b --factory-startup --python-exit-code 1 --python "$src/build_body_v3.py" -- --out $dst --size 1024 --samples 96
if ($LASTEXITCODE) { throw "人体生成失败" }
& $blender -b --factory-startup --python-exit-code 1 --python "$src/verify_body.py" -- --out $dst
if ($LASTEXITCODE) { throw "工程验证失败" }
python "$src/stitch_sheets.py" --dir $dst
```

- 首轮看体型可在构建命令末尾加 `--shape-only`。只看分区和线条可加 `--proof`。两者都是局部输出，完整验收前需重新运行全流程。
- 传入 `--regions-json <muscle-regions.json>` 可以读取 `exercises.ex_0025.mf` 与 `exercises.ex_0192.mf`。默认样例分别为胸大肌 1、三角肌前束与肱三头肌各 0.5，以及三角肌中束 1、斜方肌 0.5。下拉配色按本轮要求固定为背阔肌 1、肱二头肌 0.5。
- 拼图命令可追加 `--previous "D:\Documents\ChatGPT\exercise-art-preview\body-v3-v2"`，按相同像素范围并排排放两个版本的正背面。中文标注在本机使用微软雅黑。

## 查看工程

- `body_v3_study.blend` 为 Cycles 灰模带线版，`body_v3_eevee.blend` 为 Eevee 三阶明暗版。材质下拉菜单里可以切换同一引擎的高亮方案。每个工程都内嵌 11 张 2K 贴图。渲染脚本在透明结果上合成米白底，直接按 F12 得到透明背景。
- `body-v3-lines.png` 为无高亮三视图，`body-v3-region-id-atlas.png` 标注 23 区，`body-v3-comparison-sheet.png` 为完整七行对比，`body-v3-single-side.png` 为左右单侧检查，`body-v3-360.png` 为两种风格的 360 像素预览。27 张原图均为静态 PNG。
- `verify_body.py` 重新打开两个工程，检查贴图是否打包、参数预设、细分、手腕朝向、静态状态、各侧遮罩覆盖以及 27 张图的尺寸。按红通道同时超出绿、蓝通道 23 以上统计 0192 正背面的两侧像素。结果保存在 `verification.json`。斜侧存在遮挡，不按屏幕中线判断。UV 像素数只用于检查覆盖，不能换算成肌肉表面积。

## 建模与分区

- `build_body_v3.py` 显式加载 MPFB 原生局部形态并逐项检查权重，再应用混合形态和建立骨架。原有 22 项之外增加了上臂围度。参数保存在人体对象的自定义属性中，修改体型时请改脚本重新构建。头部保留 V2 的眼口内腔收拢和平滑处理。躯干和四肢只用原生体型目标，无肌纤维贴图、法线贴图或手工鼓包。
- `static_pose.py` 从项目的 `batch1/rig_core.py` 提取静态姿势所需部分，用腕骨和指根的局部坐标计算手掌方向。本目录可单独运行，无需历史动作工程。
- `region_map.py` 中的 `FINE_23` 决定八张 RGB 遮罩的通道顺序。按人体自身方向划分左右，左侧为 +X。分区边界与内部线在细分后、已排除 MPFB 辅助网格的表面上计算。三向交界处连接到共同中心。侧别贴图蓝通道控制后侧轮廓对比度。一级线对应高亮边界，二级线仅提供细节。
- 分区为当前体型的训练示意。部分躯干位置仍使用此模型的固定高度，其他体型需要重烘和检查。本轮未验证运动时的变形或接触。

## 来源

- 基础人体、形态目标、骨骼与权重来自 [MakeHuman 社区的 MPFB](https://static.makehumancommunity.org/mpfb/)，沿用项目记录的 CC0 1.0 核心资产。构建时调用本机 Blender 和 MPFB，不打包插件。
- 人体分区、灯光与姿势基于来硬的项目已有代码。上一版分区布局参考 [Jsplice / MuscleMap](https://github.com/Jsplice/MuscleMap)（MIT），未复制 SVG 路径。本次重烘只使用 MPFB 人体和项目生成的分区。
