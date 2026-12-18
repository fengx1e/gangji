# 补充动作与动图

## 使用已渲染的素材打包

需要本地动图根目录，其中包含 `motion-coverage/`、原始批次和 `personal-six/`。后者沿用初次预览的目录名，实际交付数量按其 `manifest.json` 读取。只复制清单列出的 360 px WebP，避免混入旧试片。

```powershell
# 先将 ART 设置为本地动图根目录，快照输出路径必须尚不存在
node scripts/stage-motions.mjs $env:ART build/frozen-personal
if ($LASTEXITCODE) { throw "动图快照生成失败" }
$env:LAIYINGDE_MOTION_ASSETS = (Resolve-Path build/frozen-personal/assets).Path
```

已有完整快照时，直接把 `LAIYINGDE_MOTION_ASSETS` 设为其 `assets` 子目录，再执行项目的手机打包命令。生成 APK 后可运行 `node scripts/test-motions.cjs build/frozen-personal/manifest.json <APK路径>` 核验每个文件和离线界面。未设置环境变量时仍可构建纯文字版本。

本批补充 6 个动作，另更新平地卷腹、平地俄罗斯转体、下斜卷腹和绳索面拉的动图。后四项由打包脚本明确列出，避免误覆盖其他批次。新增和替换素材均单独验哈希，保留待复核状态。旧台账和原始成片不变。

## 动作规则

平地和下斜凳各有卷腹、俄罗斯转体和奥蒂斯起身。默认自重，重量栏记录附加重量，持片动图展示可选负重。下斜凳的三个动作只要求有下斜凳。带特殊支撑或改变持重位置的动作仍单列，例如靠墙卷腹、颈后持哑铃的下斜卷腹。兼容旧编号，无需改写训练备份。

## 重新渲染

使用 Blender 4.5、带 Pillow 的 Python 和 PATH 中的 ffmpeg、ffprobe。设置以下环境变量后从仓库根目录运行。

- `V2` 指向单独检出的 `codex/motion-coverage`（提交 `35ad970657f6c9c5384b0ab10990f7ebd38143e5`）中的 `tools/exercise-art/motion-v2`，与 motion-v1、body-v3 相邻。
- `BLENDER` 指向 blender.exe，`HANDOFF` 指向交接包根目录，`ART` 指向含 body-v3-v3 的动图根目录。数据、模型、渲染产物均留在仓库外。

```powershell
$tool = 'tools/exercise-art/personal-motions'
$keys = @(
  'floor-seated-underhand-single-arm-pulldown', 'decline-russian-twist', 'decline-otis-up',
  'hammer-strength-v-squat', 'machine-face-pulls', 'bodyweight-russian-twist',
  'decline-crunch', 'ex_0007', 'ex_0641', 'crunches'
)
python -I -B -X utf8 "$tool/render_personal.py" @keys
if ($LASTEXITCODE) { throw "渲染失败" }
python -I -B -X utf8 "$tool/deliver_personal.py"
```

单项试调可使用 `render_personal.py decline-otis-up --tag trial`，交付时使用 `deliver_personal.py decline-otis-up=trial` 选择版本。未指定版本时使用 render。试算加 `--check` 或 `--proof` 时请单独命名目录。

交付脚本逐帧检查接触、穿模、绳索同步、上肢角度变化及循环，另核对肌群高亮、留白、三张 1024 px 静帧、两档 WebP 和 MP4。下斜凳逐侧检查膝弯、胫骨前侧与脚背贴合，奥蒂斯起身检查底部贴胸和顶部伸肘。成功后在 `ART/personal-six/` 生成 outputs、manifest.json、index.html 和 personal-webp.zip。该 ZIP 仅含本批动图，不是完整打包快照。
