# 杠迹 Blender motion-v2

使用项目定稿的 Body V3。先对完整动作做 90 帧几何检查，再用 Eevee 输出 3 秒循环。背景采用 `#F9F8F6`，高位下拉额外用同一透明帧合成 `#F2F1EE` 对照。

## 运行

需 PowerShell 7、Blender 4.5 LTS、Python 3.12、Pillow、FFmpeg 和 ffprobe。Blender 的参数可用绝对路径指定。BodyDir 应包含 Body V3 的打包工程 `body_v3_study.blend`。DataDir 指交接包根目录。

```powershell
./tools/exercise-art/motion-v2/build.ps1 -Key machine-pulldown -DataDir $DataDir -BodyDir $BodyDir -OutDir $OutDir -Blender $Blender
./tools/exercise-art/motion-v2/build.ps1 -Batch 106 -DataDir $DataDir -BodyDir $BodyDir -OutDir $OutDir -Blender $Blender
```

输出目录应在仓库外。批次号以交接包 `production-batches.md` 为准。当前批次可能包含尚未实现的装配，入口继续检查其他成员，汇总失败和通过的 key，并在批次有失败时返回非零。用 `-CheckOnly` 时仍跑满 90 帧，可把输出指向独立的诊断目录。

每个动作写入名为 key 的子目录。key 中的冒号换成下划线。视频和动图遵循同一命名方式，分别输出 720 px H.264、720 px WebP 和 360 px WebP。关键帧为 1024 px PNG，报告包括默认参数、逐帧数据、超限、检查和耗时。阶段总图可用 `review.py --data <交接包> --out <输出目录> --pulldown <key> --keys <各模板候选 key>` 生成。

## 场景装配、模板、参数

- `inputs.py` 从交接包读取动作、模板字段定义、场景组、批次、定稿步骤及新版肌群权重，并核对总表。模式和场景按 key 连接。显式字段使用交接包模板默认值，模板默认仍为空时，记录实际装配所需的留空项或拍摄设置。
- `assemblies.py` 组装下拉机、杠铃、哑铃、绳索塔、训练凳和踏台。组件提供握点、承重面、器械轴和解析包络。共享组件使用项目原型的造型工厂。
- `lat.py` 调用 v1 已验证的高位下拉曲线及专项检查。`upper.py` 分别注册划船、弯举、俯卧撑入口。动作的唯一时间信号是行程，交替动作使用带正负号的行程。握点先随器械或固定支撑生成，解析 IK 解上臂和前臂，腕部跟随 Child Of 目标。脚部以世界约束固定，局部关节限制和肘折叠矫正作用在当前动作副本。
- `checks.py` 使用渲染级细分，检查皮肤与器械包络、非相邻皮肤面、自身接触固定、关节角、配重行程及首尾全部骨骼。相同行程的帧可复用同一几何求值。超过 5 mm 的穿入、10 mm 的接触偏差、1 mm 的脚漂移或配重误差阻止出片。高位下拉另检验最小头部净距。
- `studio.py` 和 `run_blender.py` 在几何通过后生成 Eevee 材质及成片。单侧默认人物左侧。交替动作先左后右，在伸直处切换肌群，收尾恢复首帧材质。
- 新增模板时定义器械与接触目标接口、按行程生成姿势及器械轨迹的函数、镜头、适用参数以及专项检查。然后用交接包中的几种代表动作验证各自的接触和循环。

本轮装配覆盖宽正握高位下拉、指定握法的自由重量或单握把划船、站姿标准弯举，以及地面和垫高的双臂俯卧撑。需要不同支点或动作阶段的变式先补齐装配和模板入口，再扩大批次。检查针对输出的 90 帧。

## 素材

Body V3 和骨骼沿用项目 PR #28，MPFB 核心人体资产为 CC0 1.0。原型器械、握姿与检查沿用 PR #31；新增器械由本目录用几何组件生成。颜色、肌群权重及姿势独立计算，成片和交接包内容保存在本地输出路径。
