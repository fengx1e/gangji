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

## 继续处理剩余反馈

在原有完整核验的基础上，将 `REVISION` 设为 ART 下单独的目录。本轮使用 `revision-3`。脚本只读上一版的发布记录。机器通过与人工验收分开记录。

1. `prepare_round.py` 合并文字反馈、旧审核和配对变更。它会重查总表每一项的凳面倾角和支撑类型，找出漏掉的下斜凳，不把脚抬高的俯卧撑、坐姿下推等纳入卡腿组。新发现的同类动作追加到原来编号之后。已修订过的主版只有在清单注明被替换的确切目录时才能更新。旧目录和备选保留。
2. `scope.json` 记录本轮范围。外部 `recipes.json` 决定每项的适配器和机位，`extra-angles.json` 记录可选第二机位的 view 和 tag。输入文件、渲染及复核页都留在 ART 下。首次在空目录初始化用 `prepare_round.py --init`，已有清单时不带参数运行，仅检查是否一致。
3. 各个 `refine_*.py` 在独立 Blender 进程内装配。双滚垫复用 `personal-motions/leg_lock.py`，双侧分别核对膝弯、脚背、胫前接触、膝屈角和脚部漂移。`skin_support.py` 为需要的支撑动作增加末端、停留阶段或全程的接触检查。描述在 `pose_review.py`，接触区和三角网格方法有采样误差。
4. 主版运行方式同上。默认每个 Blender 进程单线程，使用 jobs 并行多个动作。凳上臂屈伸、爆发式俯卧撑测试在多线程重建时出现过单帧骨长误差，参数 serial_pose 固定这两项为单线程。改动适配器后，更新影响范围内的参数修订号，重新出片。按回执归档，失败批次不参与发布。

```powershell
$r = 'tools/exercise-art/revision'
$env:REVISION = Join-Path $env:ART 'revision-3'
python -I -B -X utf8 "$r/prepare_round.py"
# 在新目录重建主版时运行。已有成片时从 release 重新检查即可。
python -I -B -X utf8 "$r/run.py" main01 full geometry path muscles camera --jobs 3
python -I -B -X utf8 "$r/release.py" --recheck --require-all
if ($LASTEXITCODE) { throw '主版核验未通过' }
# 第二机位按外部清单里的批次名生成，已有对应输出时跳过本循环。
$angles = Get-Content -Raw -Encoding UTF8 "$env:REVISION/extra-angles.json" | ConvertFrom-Json
foreach ($tag in ($angles.PSObject.Properties.Value.tag | Sort-Object -Unique)) {
    python -I -B -X utf8 "$r/muscle_views.py" --tag $tag --jobs 3
    if ($LASTEXITCODE) { throw "请检查批次 $tag" }
}
python -I -B -X utf8 "$r/muscle_views.py" --recheck
if ($LASTEXITCODE) { throw '机位配对未通过' }
# 下面是额外的侧视静帧。不产生核验回执，也不覆盖已有的图。
foreach ($key in (Get-Content -Raw -Encoding UTF8 "$env:REVISION/decline-keys.json" | ConvertFrom-Json)) {
    if (Test-Path "$env:REVISION/study/decline01/$key/090-05.png") { continue }
    & $env:BLENDER -b --factory-startup -t 1 --python-exit-code 1 --python "$r/study_views.py" -- decline01 $key "90,5" --frame 19
    if ($LASTEXITCODE) { throw "侧视图未完成 $key" }
}
python -I -B -X utf8 "$r/dashboard.py" --require-all
if ($LASTEXITCODE) { throw '总览核验未通过' }
python -I -B -X utf8 "$r/review_examples.py"
if ($LASTEXITCODE) { throw '对照图生成失败' }
# 把生成的对照图和两组动图链接加入总览。
python -I -B -X utf8 "$r/dashboard.py" --require-all
if ($LASTEXITCODE) { throw '总览刷新失败' }
node --test "$r/dashboard.test.mjs"
if ($LASTEXITCODE) { throw '复核页脚本测试失败' }
python -I -B -X utf8 "$r/validate_preview.py"
if ($LASTEXITCODE) { throw '成片路径或复核链接异常' }
python -I -B -X utf8 "$r/visibility.py"
```

打开本地 `总览.html`，筛选“下斜凳卡腿”或“双机位”。第二机位只改变观察位置，按动作、肌群、90 帧行程和关节角度与主版配对。它不替代主版，不计入插片和挂片等器材备选。两种机位之间切换时保留视频时间。下斜凳分组也包含沿用原片并复查的动作。网页中的实机链接用于说明结构，模型没有嵌入厂商的图片。

`下斜凳核验.csv` 记录双侧最大接触偏差。`本轮器械参照.csv` 按键列出设备结构来源和改动。`visibility.json` 按帧估算主色可见面积，只用于筛选需要再看的角度。姿势本身可能挡住高亮区域，颜色覆盖面积不能代替动作判断。
## R4 动作与器械联合复核

本轮对应 1072 个动作的固定目录。旧版发布目录只读，新增动图、原始意见、批次参数、QA、预览页和快照均留在仓库外。总表改名保留旧编号，并在手机端保留旧名称检索。

### 输入与选片

沿用上文的 Python 3.12、Blender 4.5、FFmpeg、Node 24 和只读 V2 工作树。先配置 ART、HANDOFF、BLENDER、V2、AUDIT。以下命令从仓库根目录运行。

```powershell
$r = 'tools/exercise-art/revision'
$env:REVISION = Join-Path $env:ART 'revision-4'
$u = $env:REVISION
$gear = Join-Path $env:ART 'gear-alignment-r4'
```

| 本地输入 | 用途 |
| --- | --- |
| 旧快照的 manifest.json、sources.json 和 audit-reports | 核对原始文件摘要、报告顺序和需复核的 128 项 |
| revision-4/queue.json、recipes.json | 选择模板和局部参数，模板源与 Body V3 共用，默认不开启新组件 |
| revision-4/decisions.json | 按 key 记录 order、tag、decision、reason。original 沿用旧文件，gear 接收器械侧成片，其他 tag 指向批准采用的渲染批次 |
| revision-4/catalog-updates.json、coordination.json | 更名清单、原始目录、待封存目录和器械侧负责的主版编号 |
| gear-alignment-r4/coordination.json | 主版、备选、阻力类型及每条成片的来源和摘要 |
| revision-4/board-notes.json | 按动作 key 记录关键帧、总图选例、高亮复看理由和报告说明 |

定位动作问题时先用定稿步骤和关节轨迹核对。短暂离地、击掌、换手等事件可能落在常规三帧之间。下例只写新的渲染尝试，不自动改变选片。

```powershell
& $env:BLENDER -b --factory-startup -t 1 --python-exit-code 1 --python "$r/trace_motion.py" -- trace01 lyd_0028 --inspect 51 52
if ($LASTEXITCODE) { throw '轨迹采集失败' }
python -I -B -X utf8 "$r/run.py" fresh01 check lyd_0028 --threads 1
if ($LASTEXITCODE) { throw '几何检查失败' }
python -I -B -X utf8 "$r/run.py" fresh02 full lyd_0028 --threads 1
if ($LASTEXITCODE) { throw '成片检查失败' }
```

渲染过程通过单线程求解骨架，多个动作可用 --jobs 并行。新组件按局部配方启用。行走检查双足接地、交替步数和负重高度。左右换色检查实际材质节点增益和循环接缝。四柱架及卧推组合架按杠铃高度和握点安装，核对托钩、保护臂与杆身。跪姿屈膝范围只在相应的深屈动作进程内调整，接触和穿入限值保持不变。

### 验收与交接

```powershell
python -I -B -X utf8 "$r/review_snapshot.py" "$u" "$gear"
if ($LASTEXITCODE) { throw '清单、原片或渲染回执不匹配' }
python -I -B -X utf8 "$r/review_recheck.py"
if ($LASTEXITCODE) { throw '逐帧证据或成片复检失败' }
python -I -B -X utf8 "$r/review_series.py" "$u"
if ($LASTEXITCODE) { throw '编码检查失败' }
```

核对 review-128.json、review-all.json 和高亮复看提示。主色面积按实际 360 像素的动图测量，整台器械入镜或某些姿势遮挡目标肌群都会改变像素数。选片变动后重跑上面三步。确认采用的配方会写入 selected-recipes.json，含 family 字段。重新渲染时从 queue.json 取 family，recipes.json 不必重复此字段。

已有快照使用 --verify。首次生成时指定全新目录名，改用 --publish。工具先在相邻临时目录构建并完整解码，成功后才将该目录改为正式名称。新成片或更名均不继承原有的人工确认。

```powershell
python -I -B -X utf8 "$r/review_snapshot.py" "$u" "$gear" --verify
if ($LASTEXITCODE) { throw '快照与选片不符' }
python -I -B -X utf8 "$r/review_board.py" "$u"
if ($LASTEXITCODE) { throw '本地对照页生成失败' }
python -I -B -X utf8 -m unittest discover -s "$r" -p 'test_*.py'
if ($LASTEXITCODE) { throw 'Python 回归测试失败' }
node --test "$r/dashboard.test.mjs" "$r/review_ui.test.mjs"
```

双机型目录准备好后，给 review_board.py 追加 --dual 和包含 manifest.json 的目录路径。它会核对所有主版及备选摘要、动作顺序和机型，并为对照页加入器材跳转入口。双机型目录需要客户端已接入机型切换。

直接打开 revision-4/总览.html。页面按同一帧号读取本地无损帧图，使用空格播放、左右方向键逐帧、上下方向键换动作。frames 目录只服务于离线对比。打包时只用通过核验的快照下的 assets 目录，不把预览页、帧图或 QA 数据放进 App。
