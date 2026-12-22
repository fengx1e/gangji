# 器材与动作联动复核

本轮把 01 的 131 个静态场景、02 提出的 128 个动作和手机动作总表按稳定编号关联。客户端继续使用 1,072 条主版。另有 41 个动作各有一段对应另一种配重的备选。22 个限定机型动作只保留主版。同一个动作在历史记录、计划、收藏和统计中仍使用同一编号。

## 使用现有双机型包

将已校验的成套目录解压，设置进程内环境变量 `LAIYINGDE_MOTION_ASSETS` 为其中 `assets` 的绝对路径。直接使用同一目录构建 Android 和鸿蒙，保留子目录结构。早期的 `scripts/stage-motions.mjs` 从旧版候选库重新挑选主版，不能用于复现本次快照。

- `motions/index.json` 保存主版编号，`motions/<key>.webp` 保存默认演示。
- `motions/variants.json` 保存可切换的两种配重、场地器材代码和两个文件的 SHA-256。只有备选放到 `motions/plate/` 或 `motions/pin/`。
- 场地登记一种配重时，列表和详情自动选用匹配的演示。两种都有、不区分、未登记或没有备选时默认显示主版。详情中的切换只影响本次查看。老包没有清单时也能使用原主版。
- 带清单的构建不应混用其他版本的素材。原有人工确认只继承动作编号、中文名和成片均相同的条目。程序检查与人工投票分开保存。

## 复现 Blender 复核

在仓库根目录运行。环境沿用[动作修订说明](../revision/README.md)，需要 Blender 4.5 LTS、Python 3.12、Pillow、FFmpeg、Node.js 和 Playwright。外部的 `ART` 是本机素材目录，需保留原始交接数据、`revision-2`、`revision-3`、`revision-4`、机型配对目录及相应快照。设置 `V2`、`BLENDER`、`ART`、`HANDOFF`、`AUDIT`。器材场景、映射和行程检查从[器材工作室](../../gear-studio/README.md)生成。

`recipes.json` 只包含入选的 11 条主版、17 条重制备选。另有 24 条备选沿用已核验的成片。下面的命令在全新目录生成可复算的配置，并打印全部批次的参数。选择新的批次名重试，不能覆盖已有结果。

```powershell
$g = 'tools/exercise-art/gear-alignment'
$env:REVISION = Join-Path $env:ART 'gear-r4-replay'
python -I -B -X utf8 "$g/stage_recipes.py" $env:ART $env:REVISION
python -I -B -X utf8 "$g/produce.py" probe check arc-trainer machine-back-extension --jobs 2
python -I -B -X utf8 "$g/produce.py" main06 full arc-trainer
python -I -B -X utf8 "$g/produce.py" alt08 full machine-back-extension --alternatives
python -I -B -X utf8 "$g/test_checks.py"
```

`check` 检查动作，`study` 出样，`full` 才会生成带验收记录的成片。默认每个 Blender 进程使用一个线程，通过 `--jobs` 在不同动作间并行。弧形训练机和背伸机固定使用单线程，避免骨骼求值顺序造成误差。四个旧动作额外做测量回放，只有 90 帧的表面摘要和动作进度与旧版一致才采用补录的负重数据。

## 组合快照与对照页

`gear-alignment-r4/coordination.json` 来自两份报告的联动核查，包含本地成片路径、配重类型、主版及备选的交接记录。它与 `revision-4/snapshot-receipt.json`、逐项复核结论及原始 QA 文件一起作为本次装配输入。重新渲染后须先核查结果并更新相应交接文件，不能仅按最新时间挑选。下面的输出目录须未使用过。

```powershell
$g = 'tools/exercise-art/gear-alignment'
$art = $env:ART
$primary = Join-Path $art 'release-1072-20261220-r4'
$paired = Join-Path $art 'release-1072-20261220-r4-dual'
$gear = Join-Path $art 'gear-alignment-r4'
python -I -B -X utf8 "$g/assemble.py" $primary $gear $paired
python -I -B -X utf8 "$g/decode_check.py" $paired --jobs 2
python -I -B -X utf8 "$g/review_data.py" "$art/release-1072-20261219-r3" $paired $gear --before dc24dce --review "$art/revision-4/review-128.json" --player
node "$g/check_review.cjs" $paired
$env:LAIYINGDE_MOTION_ASSETS = Join-Path $paired 'assets'
```

`--player` 将对照页连接到同级 `revision-4/总览.html`。先按成片和逐帧图摘要验证全部链接。需要独立携带对照页时省略该参数，保留 `audit`、`assets` 和根目录的页面与清单。临时试包参数 `--rehearsal` 会标注预演状态，不能作为正式组合输入。

`routes.mjs` 从手机目录读取当前有效机型。`assemble.py` 校验封存摘要、机型映射、完整帧时序和配重类型。`directions.py` 区分先下降、单侧、双侧和交替发力，检查配重峰值、方向和回程。有相应关节通道时再对照关节角度。负重行程是模型中的运动距离，静态扫掠间隙只代表已检查部件，二者均未实测商用机器。

完成 Android 和鸿蒙构建后，对实际包执行 `node scripts/test-motions.cjs "$paired/manifest.json" <APK 路径> <HAP 路径>`。脚本校验包内摘要，在 Chromium 中模拟原生桥接并操作离线页面。可用 `LAIYINGDE_MOTION_SCREENSHOTS` 指定截图目录。真机安装、系统 WebView 和发行签名需要另行验证。
