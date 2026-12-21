# 杠迹训练 · 私有 Sites 版

手机经私有 Sites 网关上传 gzip 备份。插件通过 ChatGPT 身份鉴权从 Sites 的原生 D1 读取最新快照。上传接口和 MCP 工具分别授权。日期和周期使用上海时区。

0.6.0 共 44 个工具，23 个只读、21 个写入。原有训练、身体记录、计划和备注工具保留。写入先进入 D1 等待队列，手机拉取并执行，再同步快照。只有重新同步后才能从查询中看到新值。部署需包含 0000_sync.sql、0001_changes.sql、0002_delivery.sql，旧站升级只执行未应用的迁移。

## 动作编号和计重

先更新原 Sites 站点，再升级手机。用 `get_sync_status` 查看 `exerciseIds`。值为 1 时内置动作使用 `lyd_` 编号，旧 v2 继续使用原总表，v1 使用冻结目录。历史只按已确认的编号映射归并。新版按名称搜「面拉」优先返回绳索面拉，按旧编号 `ex_0203` 仍能查到原后束划船。停用动作可以用于查找替代，推荐候选来自当前目录与自定义动作。

编辑计划或训练时，保留工具返回的 `storedKey`、记录方式和逐组左右标记。新动作采用目录默认值和已同步的个人计重偏好。新计划按单侧拆分偏好复制正式组及其目标，补录已完成的训练只记录提交的组。

动作历史的 `recordsByMode` 按计时、计次等记录方式、左右侧和计重方式分开计算。混合口径的同一次训练在 `workouts` 中只出现一次，明细在该项的 `modes` 中。辅助动作比较最小辅助重量，配速单位为秒/公里。

## 配置同步

1. 用自己的 ChatGPT 账号打开私有站点，选择「管理上传密钥」，或访问站点的 `/manage/sync`。
2. 选择「生成上传密钥」。明文只在本次页面中显示，服务器仅保存 SHA-256 哈希。选「更换上传密钥」会生成新密钥，旧密钥立即失效。选「作废上传密钥」会停止上传和远端删除，保留现有快照供查询。
3. 从站点所有者的 Sites 设置获取或生成 Sign in with ChatGPT bypass token。它用于 `OAI-Sites-Authorization`，和上传密钥分别保管。更换 bypass token 会替换 Sites 的旧 token，客户端需要更新。
4. 在支持双凭证的杠迹 Android 版本中填写私有站点的 HTTPS 基地址、上传密钥和 Sites bypass token，然后测试连接。两份凭证应保存在手机的加密存储中。

关闭手机同步会保留服务器上的数据。需要删除快照时，使用带两层凭证的 `DELETE /gangji/v1/backup`。删除后六个查询工具均返回「暂无数据」。

## 源码和部署

接口约定见仓库 `docs/cloud-sync.md`。从本目录用 Node.js 24 运行 `node scripts/build.mjs` 和 `node --test test/site.test.mjs`。测试用构造数据和内存 SQLite 模拟 D1 的原子批处理。

通过 Sites 的 source helper 打开现有 Site 后，从本目录运行 `node scripts/stage.mjs <Sites 工作副本的绝对路径>`，再从该副本构建和打包。脚本只同步授权范围内的源码、动作数据和 D1 迁移，保留原 Site 项目 ID。构建从同仓库的本地插件复用 stats.js、动作目录和六个工具实现。仅在部署确认站点访问范围为所有者本人后启用同步。D1 只保留最新快照，另存密钥哈希、所有者标识哈希和改动队列。分块和快照指针在同一批事务中提交。

## 0.4.0 计划与队列

发布前打包 0000、0001 和 0002_delivery.sql。新迁移给改动增加领取标记。同步 app.planRevision ≥ 2 的 v2 快照后，可以编辑周期、减量周、进阶规则、组目标及休息。list_templates 返回 cycle、rule 和 target。save_template 省略字段会沿用原有设置，清周期用 clearCycle。例问「把推拉腿拆成三天计划，每四周减量一次，先让我确认」。

用 get_sync_status 检查版本，再用 preview_changes 校验一到十二项操作。向用户展示改动并获得确认后，commit_changes 带原 changes、previewId 和 confirmed。请求不得超过 32 KiB。队列有变化请重新核对，不要直接重试。list_changes 中 canCancel 为真时可以 cancel_pending_change。已写入的用 undo_change 请求手机核对并撤销，两者均需明确确认。手机逐条处理，未领取的旧队列保守地视为已领取。

## 0.5.0 训练分析

按上海时间、本周从周一开始。用 get_training_trends 查 4/8/12 周，get_muscle_load 查肌群加权组数与间隔，get_personal_records 看新纪录，get_workout_comparison 对比两次训练，get_training_report 看周、月、年与上期同期。重量和容量用 kg，时间类动作按秒，汇总 duration 用毫秒。get_body_trends 只在用户明确询问时读取单一指标。

get_progression 复用 Android coach.js，仅对计划内不重复的重量次数动作给建议。get_plateaus 列出同动作、同负荷方式最近 3–10 次有效估算 1RM 连续未提高的情况，不能据此判断疲劳或诊断伤病。get_training_adherence 用**当前**计划作对照，未同步排程时不推算缺勤。例问「近八周卧推有没有停滞」「这个月比上个月同期多练了哪些部位」。

## 0.6.0 可选训练设置

升级手机后在「我的 → 同步到 ChatGPT」选择「同步训练设置」，保存并同步。在 ChatGPT 私有应用中刷新工具，调用 get_sync_status，确认 planRevision ≥ 2、settingsEnabled 为 true。开关默认关闭。关闭时请保持自动上传开启，完成一次同步替换原快照。关闭总同步不清除已有快照和队列。旧版 App 仍能使用基本工具。

| 场景 | 工具和行为 |
| --- | --- |
| 单项查询 | get_training_settings 选择 gyms、rack、customExercises、exercisePrefs、favorites、excluded、schedule、reminder 或 folders |
| 场地和器械 | list_equipment 查编号，save_gym 修改场地、器械与当前选择，save_equipment 设置杠重、片重与对数、步进和档位 |
| 动作 | save_custom_exercise 新建或按原键改名，set_exercise_preferences 设置计重和左右拆分，set_exercise_list 设置收藏或排除，recommend_replacements 按器械和肌群推荐 |
| 排程 | set_schedule 固定星期或轮换，reschedule_training 覆盖一天或延后轮换，set_training_reminder 设置手机本地提醒，save_template_folder 按计划 ref 整理文件夹 |

候选替代动作会过滤排除项。未同步场地时不限制器械。进阶建议按共享场地配重或手机默认值估算，不读取场地打卡轨迹和本地单机覆盖参数。手机通知权限仍需在系统中开启。

例问「我在家只有哑铃，给我三个能代替杠铃卧推的动作」「把周四的训练移到周五，先给我看排程变化」。固定排程调日需把原日设为休息，再设置目标日，先检查目标日是否已安排训练。以下请求只用于 preview_changes，示意每项一个操作，实际编号从 list_templates 取得。

```json
{"changes":[{"set_schedule":{"method":"fixed","week":[0,7,0,8,0,7,0]}},{"set_training_reminder":{"enabled":true,"at":"19:30","gap":2}}]}
```

发布前用站点所有者账号打开原项目，保留私有访问，不重建项目或更换凭证。发布后检查 tools/list、get_sync_status 和所有者鉴权。在线验证写入只用预览或 dryRun，不提交测试数据。
