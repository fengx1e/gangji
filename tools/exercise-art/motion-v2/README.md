# 来硬的 Blender motion-v2

使用项目定稿的 Body V3。先对完整动作做 90 帧几何检查，再用 Eevee 输出 3 秒循环。背景采用 `#F9F8F6`，高位下拉额外用同一透明帧合成 `#F2F1EE` 对照。

## 与现行动作库对接

这组工具保留分阶段制作流程。历史示例中的英文键供复现对应版本的制图计划。当前 App 的内置动作使用 `lyd_` 加数字，新批次的交接表、动作步骤、肌群文件、制图计划和验收账本需要统一使用该编号。变更编号后须重新核对源数据和指纹，不能只改成片文件名。自定义动作不参与内置动图打包。

整库核验会逐项检查 App 与外部交接表的编号和名称。旧版 1,068 项交接表与当前 1,072 项目录不同，不可混用。已验收的换号动图包可直接通过 LAIYINGDE_MOTION_ASSETS 引入，详见[动作编号说明](../../../docs/exercise-ids.md)。本目录的工具不参与 App 或插件构建。

## 运行

需 PowerShell 7、Blender 4.5 LTS、Python 3.12、Pillow、FFmpeg 和 ffprobe。Blender 的参数可用绝对路径指定。BodyDir 应包含 Body V3 的打包工程 `body_v3_study.blend`。DataDir 指交接包根目录。

```powershell
./tools/exercise-art/motion-v2/build.ps1 -Key machine-pulldown -DataDir $DataDir -BodyDir $BodyDir -OutDir $OutDir -Blender $Blender
./tools/exercise-art/motion-v2/build.ps1 -Batch $Batch -DataDir $DataDir -BodyDir $BodyDir -OutDir $OutDir -Blender $Blender -ReviewDir $ReviewDir -Base $Base
```

输出目录应在仓库外。批次号以交接包 `production-batches.md` 为准。当前批次可能包含尚未实现的装配，入口继续检查其他成员，汇总失败和通过的 key，并在批次有失败时返回非零。用 `-CheckOnly` 时仍跑满 90 帧，可把输出指向独立的诊断目录。

每个动作写入名为 key 的子目录。文件名与 App 总表 key 完全一致。视频和动图遵循同一命名方式，分别输出 720 px H.264、720 px WebP 和 360 px WebP。关键帧为 1024 px PNG，报告包括默认参数、逐帧数据、超限、检查和耗时。阶段总图可用 `review.py --data <交接包> --out <输出目录> --pulldown <key> --keys <各模板候选 key>` 生成。

## 场景装配、模板、参数

- `inputs.py` 从交接包读取动作、模板字段定义、场景组、批次、定稿步骤及新版肌群权重，并核对总表。模式和场景按 key 连接。显式字段使用交接包模板默认值，模板默认仍为空时，记录实际装配所需的留空项或拍摄设置。
- `assemblies.py` 组装下拉机、杠铃、哑铃、绳索塔、训练凳和踏台。组件提供握点、承重面、器械轴和解析包络。共享组件使用项目原型的造型工厂。
- `lat.py` 调用 v1 已验证的高位下拉曲线及专项检查。`upper.py` 分别注册划船、弯举、俯卧撑入口。动作的唯一时间信号是行程，交替动作使用带正负号的行程。握点先随器械或固定支撑生成，解析 IK 解上臂和前臂，腕部跟随 Child Of 目标。脚部以世界约束固定，局部关节限制和肘折叠矫正作用在当前动作副本。
- `checks.py` 使用渲染级细分，检查皮肤与器械包络、非相邻皮肤面、自身接触固定、关节角、配重行程及首尾全部骨骼。相同行程的帧可复用同一几何求值。超过 5 mm 的穿入、10 mm 的接触偏差、1 mm 的脚漂移或配重误差阻止出片。高位下拉另检验最小头部净距。
- `studio.py` 和 `run_blender.py` 在几何通过后生成 Eevee 材质及成片。单侧默认人物左侧。交替动作先左后右，在伸直处切换肌群，收尾恢复首帧材质。
- 新增模板时定义器械与接触目标接口、按行程生成姿势及器械轨迹的函数、镜头、适用参数以及专项检查。然后用交接包中的几种代表动作验证各自的接触和循环。

本轮装配覆盖宽正握高位下拉、指定握法的自由重量或单握把划船、站姿标准弯举，以及地面和垫高的双臂俯卧撑。需要不同支点或动作阶段的变式先补齐装配和模板入口，再扩大批次。检查针对输出的 90 帧。

## 交付核验

每批使用独立的外部输出目录。生产模式自动调用 `verify_batch.py`，写入 `machine-batch-<批次>.json`，包含成片目录、逐字段依据、五项检查结果和出错对象。仅当 `passed` 为真时，已出片动作可以交复核。清单另列跳过项。批次中有跳过时构建入口仍返回非零，方便调用方安排补做。单动作和仅检查模式供调试。

重建前将上一版参数表保存为外部核验目录下的 `previous.json`。同目录的 `decisions.json` 以动作 key 和参数名两级索引，逐项记录 `value`、从 1 开始的 `step`、对应步骤全文 `quote` 与 `reason`。无变更时可用空对象。比对所有上一版非空值，阻止字段丢失和无依据的替换。参数定值写入交接包的覆盖表后重建。保留核验基线供复查，下一轮使用新快照。

核验还需 Git、已登录的 GitHub CLI 和 Ruff。目标分支默认 main，叠加 PR 时通过 Base 指明直接目标。核验会读取线上 PR、刷新远程引用、模拟合并并检查改动范围。旧片缺少逐帧材质记录时，需重新渲染才能通过新版核验。

仅重新核验已有生产批次时运行

```powershell
python -I ./tools/exercise-art/motion-v2/verify_batch.py --batch $Batch --data $DataDir --out $OutDir --review-dir $ReviewDir --base $Base
```

## 素材

Body V3 和骨骼沿用项目 PR #28，MPFB 核心人体资产为 CC0 1.0。原型器械、握姿与检查沿用 PR #31；新增器械由本目录用几何组件生成。颜色、肌群权重及姿势独立计算，成片和交接包内容保存在本地输出路径。


## 哑铃验证批次

本轮增加弓步与分腿蹲、髋铰链、卧姿推举、深蹲、三头伸展、过头推举和肩部平举的哑铃入口。可换装配包括单握把、双哑铃、合持哑铃、扶凳、靠背凳和脚踏台。固定支撑与迈步由同一个行程控制，鞋底接触仍按实际支撑面检查。哑铃新增模板使用对称往返行程，复用往返相同姿势的渲染。

各批次先做代表动作再继续。未实现的装配、姿势或经完整检查超限的动作放进跳过汇总，其余动作继续。生产批次从交接包读取，工程中只包含可复用实现。

## 机位复查与主色可见度

同一动作使用固定机位。加上 `--camera-plan <JSON>` 可以按总表 key 读入审核过的机位，支持单个动作和整批出片。没有配置的动作沿用模板。机位在几何核验通过后应用于全部帧和三张大图，参数记录在 `qa-report.json` 的 `camera_override`。JSON 留在本地，和成片一起归档。

```json
{
  "<key>": {
    "direction": [0.8, 0.6, 0],
    "target": [0, 0, 0.9],
    "distance": 4.2,
    "lens": 68
  }
}
```

`direction` 是从目标点指向相机的世界坐标单位向量，`target` 和 `distance` 用米，`lens` 用毫米。调整前后保留同一组骨骼、器械轨迹和肌群权重。髋铰链优先试斜后方，俯撑试近地侧视，屈体收腹试斜上方。逐项确认手脚、握把、支点和负重依然可辨。

批次核验读取 360 像素 WebP 的所有帧。对有主肌群的动作，统计高亮强度大于 0.9 时红通道比绿通道高出 106 以上的像素。峰值至少 40 个像素，至少三分之一的有效帧达到 16 个像素。这个阈值针对 Body V3 的 Eevee 珊瑚色，用来发现角度遮挡。肌群归属、权重、左右侧仍由材质检查确认。改配色或分辨率时需要重新标定。色块被遮挡时先调机位，再检查相应的手脚接触与运动方向。

在本目录运行 `python -B -m unittest test_framing` 可以单独验证配置校验与遮挡判定。

## 躯干转动和真实节奏

坐姿左右转体时，浅红色腹直肌在两侧持续显示，深色腹外斜肌按对侧转动方向交替强调。身体经过中线时两侧平滑交接。检查器核对材质图、90 帧的主侧和另一侧强度。徒手抱拳还要逐帧测量五个指尖到另一手的间隙，转到两端时同时检查触垫。腹外斜肌方向的依据见 [Kenhub 的腹侧壁肌群说明](https://www.kenhub.com/en/library/anatomy/the-lateral-abdominal-muscles)。

App 循环始终是 30 fps、90 帧。遇到明确写出秒数的停顿或慢放，`teaching.py` 从已通过的行程中找出停顿和运动段，按实际屈肘角区分卧推先推还是先放。停顿按逐帧采样，允许起止各占一帧。交替动作分别核对两次停顿，旋腕弯举把翻腕和下放分开。

原片时间不足时，`build.py` 另写 `teaching/<key>-teaching.mp4` 和动作目录下的 `teaching-timing.json`。教学版只重复已核验的源帧，原来的 90 帧全部按顺序保留。`source_frames` 给出每一帧的来源，`segments` 给出定稿要求、源片和输出范围，`cycles` 按每侧列出动作、停留、回程和复位帧数。需要单独收集教学片时，给 `teaching_clip` 传入 `destination`，计时记录会在目标目录保存为 `<key>-timing.json`。

在本目录执行 `python -B -m unittest discover` 可验证机位、高亮、触点和定时规则。

## P2 和 P3 的整库出片

此入口将出片和交付验收分开。普通运行保留有几何超限的初版，供整库预览和定位问题。它不会修改 P1 生产入口、交接包、应用数据或人体工程。每个动作均在独立 Blender 进程里装配。素材源文件、渲染计划、进度账本和全部生成物分别保存在仓库外。

```powershell
$Tool = "./tools/exercise-art/motion-v2"
$Common = @("--data", $DataDir, "--body", $BodyDir, "--plan", $Plan,
            "--out", $OutDir, "--blender", $Blender, "--threads", "2")
python -I "$Tool/series_build.py" @Common --sample --representatives $Batch
python -I "$Tool/series_build.py" @Common --sample $Batch
python -I "$Tool/series_build.py" @Common --jobs 2 $Batch
python -I "$Tool/series_build.py" @Common --check-only --redo $Key
python -I "$Tool/series_build.py" @Common --require-clean --redo $Key
python -I "$Tool/series_verify.py" --data $DataDir --plan $Plan --ledger $Ledger --out $ReviewDir $Batch
```

- 外部计划以 `motions` 索引动作。每条记录含 `batch`、`sample`、`source` 和 `design`。批次格式为优先级加两位序号。`sample` 指定代表动作。按 `series_input.source` 从交接包取总表记录、步骤和精细肌群权重，调用 `series_input.digest` 计算 `source`。源数据变化时需复核后再更新指纹。
- `design` 指定 `family` 装配、`rig` 动作、`view` 水平角与仰角。用 `params` 传入模板选项。可选的 `inherit` 只借用既有装配参数。可指定三张图的帧号 `poses`。静态动作可用 `hold` 设进入和退出姿势的帧数。循环动作由单个相位控制足部、握点和器械。
- `test/` 仅存 360 px 试渲帧，`checks/` 仅存逐帧检查，`outputs/` 存整段初版，`clean/` 仅在逐帧几何检查通过后出片。各目录再按批次和 key 分开。所有成片含三张 1024 px 关键帧、720 px 视频和两种尺寸的 WebP。试渲和检查不会覆盖已出的片。
- `receipt.json` 记录计划指纹、文件大小和问题峰值。缺项目或指纹不一致时重出。修改模板、人体文件或光照后须对受影响的动作传 `--redo`。在输出根目录放 `PAUSE` 文件可阻止新任务启动。已有进程继续到当前动作结束。
- `series_verify.py` 从外部账本 `media` 的相对路径定位视频，同目录按 key 找其余文件。不传批号或动作 key 时检查整库。核对 App 编号、交接包、计划、三种媒体、逐帧证据、肌群权重、可见度和边距。报告列出每个文件的 SHA-256 和相同视频，分开统计可播放数与机器检查通过数。检查未通过或存在完全相同的视频时返回非零。独立看图复核另行执行。

新增器械、绳索、泳道和接触工具均由本项目脚本生成。所有运动路径均基于动作步骤和运动学关系计算。
