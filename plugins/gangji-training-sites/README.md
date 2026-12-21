# 杠迹训练 · 私有 Sites 版

手机经私有 Sites 网关上传 gzip 备份。插件通过 ChatGPT 身份鉴权从 Sites 的原生 D1 读取最新快照。上传接口和 MCP 工具分别授权。日期和周期使用上海时区。

初版除了 6 个查询工具，插件还提供 9 个写入工具（含调整计划顺序的 `order_templates`），以及只读的 `list_templates`（按手机上的顺序读取训练计划）、`search_exercises`（按名称搜索动作库，可一次查多个，用于从其他 App 迁移时由 ChatGPT 自己对应动作）和 `list_changes`。补录训练、修改训练和保存计划支持 `dryRun` 先校验，动作库里没有的动作可以用 `custom: true` 记为自定义动作。写入工具只把改动排进 D1 的改动队列，杠迹手机端拉取后写入本机、回报结果，并可撤销。约定见 `docs/cloud-sync.md`。部署需要新的迁移 `drizzle/0001_changes.sql`。

## 配置同步

1. 用自己的 ChatGPT 账号打开私有站点，选择「管理上传密钥」，或访问站点的 `/manage/sync`。
2. 选择「生成上传密钥」。明文只在本次页面中显示，服务器仅保存 SHA-256 哈希。选「更换上传密钥」会生成新密钥，旧密钥立即失效。选「作废上传密钥」会停止上传和远端删除，保留现有快照供查询。
3. 从站点所有者的 Sites 设置获取或生成 Sign in with ChatGPT bypass token。它用于 `OAI-Sites-Authorization`，和上传密钥分别保管。更换 bypass token 会替换 Sites 的旧 token，客户端需要更新。
4. 在支持双凭证的杠迹 Android 版本中填写私有站点的 HTTPS 基地址、上传密钥和 Sites bypass token，然后测试连接。两份凭证应保存在手机的加密存储中。

关闭手机同步会保留服务器上的数据。需要删除快照时，使用带两层凭证的 `DELETE /gangji/v1/backup`。删除后六个查询工具均返回「暂无数据」。

## 源码和部署

接口约定见仓库 `docs/cloud-sync.md`。从本目录用 Node.js 24 运行 `node scripts/build.mjs` 和 `node --test test/site.test.mjs`。测试用构造数据和内存 SQLite 模拟 D1 的原子批处理。

通过 Sites 的 source helper 打开现有 Site 后，从本目录运行 `node scripts/stage.mjs <Sites 工作副本的绝对路径>`，再从该副本构建和打包。脚本只同步授权范围内的源码、动作数据和 D1 迁移，保留原 Site 项目 ID。构建从同仓库的本地插件复用 stats.js、动作目录和六个工具实现。仅在部署确认站点访问范围为所有者本人后启用同步。D1 只保留当前快照的分块和元数据。分块和快照指针在同一批事务中提交。

## 0.4.0 计划与队列

发布前打包 0000、0001 和 0002_delivery.sql。新迁移给改动增加领取标记。同步 app.planRevision ≥ 2 的 v2 快照后，可以编辑周期、减量周、进阶规则、组目标及休息。list_templates 返回 cycle、rule 和 target。save_template 省略字段会沿用原有设置，清周期用 clearCycle。例问「把推拉腿拆成三天计划，每四周减量一次，先让我确认」。

用 get_sync_status 检查版本，再用 preview_changes 校验一到十二项操作。向用户展示改动并获得确认后，commit_changes 带原 changes、previewId 和 confirmed。请求不得超过 32 KiB。队列有变化请重新核对，不要直接重试。list_changes 中 canCancel 为真时可以 cancel_pending_change。已写入的用 undo_change 请求手机核对并撤销，两者均需明确确认。手机逐条处理，未领取的旧队列保守地视为已领取。

## 0.5.0 训练分析

按上海时间、本周从周一开始。用 get_training_trends 查 4/8/12 周，get_muscle_load 查肌群加权组数与间隔，get_personal_records 看新纪录，get_workout_comparison 对比两次训练，get_training_report 看周、月、年与上期同期。重量和容量用 kg，时间类动作按秒，汇总 duration 用毫秒。get_body_trends 只在用户明确询问时读取单一指标。

get_progression 复用 Android coach.js，仅对计划内不重复的重量次数动作给建议。get_plateaus 列出同动作、同负荷方式最近 3–10 次有效估算 1RM 连续未提高的情况，不能据此判断疲劳或诊断伤病。get_training_adherence 用**当前**计划作对照，未同步排程时不推算缺勤。例问「近八周卧推有没有停滞」「这个月比上个月同期多练了哪些部位」。
