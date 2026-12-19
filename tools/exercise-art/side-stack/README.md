# 单组插片与固定器械

从器械补查清单筛选原双插片固定器械、交替下拉、单组与助力三类。普通座椅的正面指向负 Y，配重舱长边沿 Y 布置，插销朝向座位。固定器械的左右工作臂可共用一个配重组。助力膝垫与配重反向运动，交替下拉使用动滑轮。龙门架和挂片器械走[其他模板](../revision/README.md)。

从仓库根目录执行，用法和所需的外部目录见[运行环境](../revision/README.md)。从零渲染时使用空的 integrated 与 views 目录。已有完整成片时直接运行最后两个命令，保留原始输出。开发时可用新标签，单独运行 `--study` 或 `--check`。视图与正式成片分开放置。

```powershell
$s = 'tools/exercise-art/side-stack'
python -I -B -X utf8 "$s/batch.py" --tag pilot --study machine-chest-press
python -I -B -X utf8 "$s/batch.py" --tag views --views --jobs 3 all
python -I -B -X utf8 "$s/batch.py" --tag integrated --jobs 3 all
python -I -B -X utf8 "$s/verify.py" --tag integrated --group all
if ($LASTEXITCODE) { throw '固定器械检查失败' }
python -I -B -X utf8 "$s/publish.py" --group all
```

核验用每帧的世界坐标重算负载行程，检查舱体数量、朝向及源动作参数。正式输出位于 `ART/side-stack`。网页支持同步播放、逐帧、App 尺寸、前一版与原版切换，附加视图和产品链接用于人工检查。只建模器械的主要承力、连接和外观部件，封闭外壳内的传动按等效行程处理。
