# 动作库器械修订与本地复核

这套工具把动作主版和同编号的器械备选分开核验。主版选择由原动作总表和器械补查清单决定。发布步骤只生成本地网页、清单和对照图，不修改 App 目录、原动图、打包脚本或人工复核结果。

## 运行环境

- 在仓库根目录运行。使用 Blender 4.5 LTS、Python 3.12 和 Pillow，PATH 中需有 FFmpeg 与 ffprobe。总图使用 Windows 微软雅黑。
- 按 [补充动作说明](../personal-motions/README.md) 设置 `V2`、`BLENDER`、`ART`、`HANDOFF`。本轮使用独立只读工作树 `codex/motion-coverage` 的 `35ad970657f6c9c5384b0ab10990f7ebd38143e5`。V2 指向该树的 `tools/exercise-art/motion-v2`，与 motion-v1 和 body-v3 相邻。
- ART 是仓库外的预览根目录。沿用其中的 `body-v3-v3`、原始动图、`motion-coverage/plan.json`、`review-status.json`、对比反馈 JSON、名称索引、补充动作和器械补查材料。AUDIT 指向器械结构补查 JSON，反馈工作簿位于它的上两级目录。
- 使用默认输出目录 `ART/side-stack` 和 `ART/revision-2`。后者预先放入本轮的三份本地配置。不要把现有数据或生成结果提交到仓库。

| 本地文件 | 用途 |
| --- | --- |
| decisions.json | 针对反馈中每个错配项，记录撤下的编号、替代编号、文字判定或待确认状态及依据 |
| recipes.json | 以现行动作编号为键，配置修订组、模板、器材、关节、机位和展示高亮 |
| other-versions.json | 独立的备选版参数，同编号可对应不同的阻力形式 |

## 生成与检查

先按[侧置插片说明](../side-stack/README.md)完成固定器械，再准备本轮清单。已有成片时可直接重新核验。批次名称只能使用独立的新目录，同一批次下的同一编号禁止覆盖。

```powershell
$r = 'tools/exercise-art/revision'
python -I -B -X utf8 "$r/prepare.py"
python -I -B -X utf8 "$r/run.py" view01 study machine-face-pulls
python -I -B -X utf8 "$r/run.py" test01 check machine-face-pulls
python -I -B -X utf8 "$r/run.py" full01 full machine-face-pulls
python -I -B -X utf8 "$r/run.py" option01 full single-leg-press --alternatives
```

上例是独立命令示例。也可传入一个或多个组名，如 `column`、`crossover`、`rack`、`sled`。要从头重建所有外部参数指定的版本，可在空白批次下运行以下命令。

```powershell
foreach ($file in 'recipes', 'other-versions') {
    $config = Get-Content -Raw -Encoding UTF8 "$env:ART/revision-2/$file.json" | ConvertFrom-Json
    $groups = $config.PSObject.Properties.Value.group | Sort-Object -Unique
    $options = if ($file -eq 'other-versions') { @('--alternatives') } else { @() }
    python -I -B -X utf8 "$r/run.py" "fresh-$file" full @groups @options --jobs 3 --threads 3
    if ($LASTEXITCODE) { throw "一项或多项未完成，请查看各动作的日志和结果文件" }
}
```

每个编号使用独立 Blender 进程。study 仅用于构图，check 仅检查几何。full 走原 90 帧检查，输出三张 1024 像素 PNG、720 像素 MP4、720 和 360 像素循环 WebP 及逐帧证据。重试使用新批次名。修改影响输出的模板代码时，应同步更新本地参数中的修订号，避免沿用旧回执。

```powershell
python -I -B -X utf8 -m unittest discover -s "$r" -p "test_*.py"
python -I -B -X utf8 "$r/release.py" --recheck --require-all
if ($LASTEXITCODE) { throw '成片验证未通过' }
python -I -B -X utf8 "$r/dashboard.py" --require-all
if ($LASTEXITCODE) { throw '总览检查未通过' }
# 额外生成两张四格动图。静态检查网页和版本链接需要 Node.js 24。
python -I -B -X utf8 "$r/reel.py"
python -I -B -X utf8 "$r/validate_preview.py"
```

`release.py` 按当前参数查找已通过的完整版本。深度检查重新解码、验哈希，并按动作类型复算滑轮倍率、摆臂圆弧、滑轨、挂片位移、单侧静止和握持方向等。强制完整检查要求当前主版、备选、器械补查和旧几何问题的清单全部覆盖。机器检查以模型中记录的接触点、碰撞区和采样帧为限，外观和动作含义仍交给人工确认。

## 查看结果

在浏览器打开 `ART/revision-2/总览.html`。可按版本查找动作，打开实机链接、逐帧数据、侧置插片的附加视图，或进入新旧同步播放。对拍页只读取项目自制成片。配对页仅按原反馈、名称、步骤和文件编号建索引，外部对照默认关闭，用户可在本机主动打开。

- `合并核验.csv` 每个主版或备选一行。文件夹路径相对 ART。
- `全库处理记录.csv` 与 `current-media.json` 以当前总表 key 为准，保留未改动的主版地址。
- `实机核对.csv` 记录产品网页和核对位置。器械几何为程序自建，网页仅供查看结构，比例、联动、外壳和画面均有简化。
- `配对清理.csv` 区分文字改配、待人工确认和撤下。历史淘汰编号见 `historical.json`。
- `approved.json` 只供本地预览选择已过机器检查的主版。它不代表人工验收，也不替换正式发布清单。
