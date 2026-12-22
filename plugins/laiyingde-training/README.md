# 来硬的训练 `laiyingde-training`

在 Windows 上的 Codex 本地会话里查询来硬的训练。插件启动一个使用标准输入输出的本地 MCP 进程，运行时只需要 Node.js 24 和导出的备份。

手机同步和 ChatGPT 云端调用见[来硬的训练的私有 Sites 版](../laiyingde-training-sites/README.md)。

## 导出并配置备份

1. 在来硬的 Android App 打开 **我的 → 数据备份 → 导出备份**，保存 JSON。
2. 把文件复制到运行 Codex 的电脑，放在仓库之外的本地目录。可以配置一个文件，也可以配置一个文件夹。文件夹模式在该层目录内查找格式为 `laiyingde-backup` 的 JSON，按备份的 `exportedAt` 选最新一份。同一导出时间以文件修改时间为准。
3. 用下方任一方式配置绝对路径。文件更新后，下一次调用会重新读取。

在 Windows 用户目录中创建 `%USERPROFILE%\.laiyingde-training.json`。把例子里的路径替换为你自己的备份文件或文件夹。

```json
{
  "backupPath": "D:/Private/LaiYingDe/Backups"
}
```

也可以给启动 Codex 的进程设置 `LAIYINGDE_BACKUP`。它优先于配置文件。PowerShell 当前进程的配置示例如下。

```powershell
$env:LAIYINGDE_BACKUP = 'D:\Private\LaiYingDe\Backups'
```

## 安装并启用

从含本插件的来硬的仓库根目录运行以下命令。请确保 `node --version` 显示 Node.js 24，且 Codex 能从 `PATH` 启动 `node`。

```powershell
codex plugin marketplace add .
codex plugin add laiyingde-training@laiyingde
codex plugin list --marketplace laiyingde
```

在同一台电脑的 Codex 中打开一个本地会话，选择或在输入框中 @ 提及 **来硬的训练**。如果安装前已打开 Codex，重启 Codex 后再打开会话。先用「我最近一次训练是什么时候」确认能读取备份。

本地 MCP 进程不联网、不写回备份、不上传文件，也不记录训练明细日志。工具只向发起调用的 Codex 会话返回所需字段。使用云端模型时，返回的字段会进入该会话的模型上下文。个人昵称不返回。身体记录仅通过 `get_body_records` 返回，动作置顶备注仅随 `get_exercise_history` 返回。

这个包依赖本机文件和本地 MCP 进程，适用入口是 Codex 本地会话。

## 编号和计重

使用统一内置目录。含旧编号的备份需要[先在本地转换](../../docs/exercise-ids.md)。单动作查询的 `recordsByMode` 按记录方式、左右侧和计重方式分开列出纪录。顶层为最近有正式组的口径。同一次训练有多个口径时可查 `workouts.items[].modes`。重量为录入值，单手和单侧的倍率由手机统计逻辑在容量中计算。

## 工具

| 工具 | 用途 |
| --- | --- |
| `get_overview` | 备份导出时间、训练日期范围、训练总数、最近训练及本周、本月概况 |
| `list_workouts(from?, to?, limit?)` | 最新记录优先，返回计划名、日期、时长、容量、动作和 `session` |
| `get_workout(session, offset?)` | 单次逐组详情，含完成状态、组类型和 RPE。可用 `nextOffset` 继续查 |
| `get_exercise_history(name 或 key, from?, to?, limit?)` | 逐次训练、最大重量、估算 1RM、最佳单组容量、1–12RM 和置顶备注。名称匹配多项时返回动作键供选择 |
| `get_period_stats(period?)` | 周、月、年、全部，默认周。返回各部位组数，以及上一完整周期 `previous` 和上一周期同期 `sameSpan`。全部历史的比较字段为空 |
| `get_body_records(from?, to?, limit?)` | 明确请求时返回身高、体重及已有的其他测量。 |

日期参数使用本地 `YYYY-MM-DD`，含起止当天。查询列表默认最多 50 条，超出时会提示缩小日期范围。动作纪录按查询日期范围计算，`limit` 只控制返回的训练条数。

重量以 kg 返回，精确到一位小数。JSON 数字会省略末尾的零。容量为 kg × 次数，周期与单次训练的容量按手机端规则取整。统计使用电脑本地时区和周一开周的规则，纳入已完成的正式、递减和力竭组。已完成的热身组只计入容量，不计入工作组数和个人纪录。估算 1RM 沿用手机端 Epley 计算，限 1–12 次。1–12RM 表里，第 n 项是至少完成 n 次的组中的最大重量。

## 示例提问

- 我最近一个月卧推进步了吗？比较最大重量和估算 1RM。
- 这周练了哪些部位？和上周同期相比呢？
- 上次腿部训练做了哪些组？标注热身组和 RPE。
- 查一下我最近三次体重记录。

## 开发验证

从仓库根目录运行。测试只使用 `test/fixtures` 下的模拟备份和测试生成的临时文件。

```powershell
node --test plugins/laiyingde-training/test/plugin.test.cjs
node plugins/laiyingde-training/scripts/sync-android-assets.cjs --check
```

安装后的插件从 `server/vendor/stats.js` 直接调用 Android 的 `module.exports`。该文件、精简动作目录和目录许可来自 Android 资产，以便安装缓存独立运行。Android 上游这些资产更新后，运行 `node plugins/laiyingde-training/scripts/sync-android-assets.cjs` 同步。支持已使用现行编号的 v1、v2 备份。目录许可见 `server/vendor/exercises-dataset.txt` 和 `server/vendor/movekit.txt`。

### 可选的本地只读 API

设置原有的 LAIYINGDE_BACKUP 文件或目录，另设至少 32 位的随机 LAIYINGDE_LOCAL_TOKEN。手动运行 node server/local-api.cjs，仅监听 127.0.0.1:48673。GET /v1/summary、/v1/plans 或 /v1/history 需要 Authorization Bearer 令牌。不返回身体资料与训练备注，动作和训练名称仍可能包含个人信息。勿公开端口。

仅当另设 LAIYINGDE_WEBHOOK 为受信任的 HTTPS 地址时，每分钟检查导出变化。事件 backup.changed 只带导出时间、训练数、计划数和稳定 ID。接收方按 Idempotency-Key 去重，失败在下轮重试当前最新快照，成功 ID 存在用户目录。中间多个快照可能合并。这些扩展不影响现有 MCP 进程。
