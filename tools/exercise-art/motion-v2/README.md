# 杠迹 Blender motion-v2

使用项目定稿的 Body V3。先对完整动作做 90 帧几何检查，再用 Eevee 输出 3 秒循环。背景采用 `#F9F8F6`，高位下拉额外用同一透明帧合成 `#F2F1EE` 对照。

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
