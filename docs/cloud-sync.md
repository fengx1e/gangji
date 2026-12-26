# 同步到 ChatGPT 插件：上传与写入约定（版本 2）

来硬的手机端在数据变化后，把与「导出备份」相同格式的 JSON 自动上传到用户自己部署的「来硬的训练」插件服务器（ChatGPT Sites 托管的 MCP Server）。插件的查询工具读取服务器上最新的一份数据。手机端由 Claude / Antigravity 实现，服务器端由 Codex（`codex/workspace`）实现，双方都以本文为准；改动本文需要两端同时更新。

> **v2 发版顺序依赖**：插件服务器必须**先上线支持 `version <= 2` 与 64 字符动作编号**，手机端再随正式版本发布 `Backup.VERSION = 2`；过渡期内服务器同时兼容 `version = 1` 与 `version = 2` 快照。

**动作编号第 2 版**。备份版本仍为 2，app.exerciseIds 为 2。客户端和插件使用统一内置目录。版本 1、2 的历史文件需要先离线转换旧编号。校验以实际引用为准，覆盖训练和计划的 moves、kept、alternate、notes 键，以及 personal 中的自定义动作、置顶备注和偏好。trainingSettings 与 tools 独立检查，包含收藏、排除、units、muscles 和每个 rack_*.machines 的动作键。上传含旧编号的快照返回 HTTP 422 `migration_required`，保留已有快照及接收时间。读取已存的旧编号快照时，MCP 工具返回 `MIGRATION_REQUIRED`，手机状态接口仍可查询元数据。详见[动作编号约定](exercise-ids.md)。

## 角色与边界

- 手机是数据的唯一来源。服务器只保存手机最近一次上传的完整快照，不合并、不修改快照。
- ChatGPT 的写入工具只把改动排进服务器的改动队列。手机拉取队列、在本机写入并回报结果，再上传新快照；查询工具因此要等手机同步后才看到改动。
- 上传、拉取和回报接口只供来硬的 App 使用，与 ChatGPT 调用插件的鉴权分开。照片墙不参与同步。
- 上传为可选功能，默认关闭。用户在「我的 → 同步到 ChatGPT」填写服务器地址、Sites 网关凭证和上传密钥并开启后才会联网。

## 鉴权

- 上传密钥（下称密钥）由服务器生成：至少 32 个字符的随机串，只含 `A–Z a–z 0–9 - _`。服务器只保存它的哈希，支持更换和作废。
- 上传、状态、删除请求都带 `OAI-Sites-Authorization: Bearer <Sign in with ChatGPT bypass token>`，由私有 Sites 网关验证并消费。缺失或无效时由网关拦截，响应格式由 Sites 决定。
- 请求还带 `Authorization: Bearer <密钥>`，由插件服务器验证。通过网关后，上传密钥缺失、错误或已作废时返回约定的 JSON 401，不透露更多信息。
- MCP 工具要求站点所有者的 ChatGPT 登录身份，持有 bypass token 或上传密钥不能调用 MCP。
- 只接受 HTTPS。手机端拒绝保存 `https://` 以外的地址。
- 手机端用 Android Keystore 加密保存两份凭证，不写入日志，也不回传给界面。

## 健康中枢扩展（可选，v2 不变）

- 手机完成一组后在 `history[].marks[id].at` 保存 Unix 毫秒整数（1 至 8,640,000,000,000,000）。取消时删除，重勾用新时间。旧记录可缺省。四列训练行、手表帧和计划模板不变。训练备注保留键 `_session`。
- 本地备份的 `personal.trainingSettings.schedule` 可携带排程，引用模板的 `ref`。云端仍只在开启「同步训练设置」时上传排程。
- 开启同步后，Android 按需复用两个鉴权头访问 `GET /hub/v1/health/export?from=YYYY-MM-DD&to=YYYY-MM-DD&include_hr=true`。日期按北京时间含首尾两天。训练首页查近 7 天并传 `include_hr=false`，历史详情查训练前 60 秒至结束后 120 秒覆盖的日期。旧站点 404 或断网时隐藏相应内容，不影响原有同步。体重仅经用户点击导入，已有当天记录优先。
- 全程心率以训练起止为横轴，含休息和暂停。只用训练期间有时间戳的读数计算均值与峰值。90、120、150 bpm 等虚线供读图。采样间隔超过中位数的 1.5 倍（阈值限制在 5 至 90 秒）时断线并标注缺失。空心圆表示完成该组时未匹配到心率。成功读取但训练期间无心率时提示检查时间与手表同步。
- 每组取完成前 45 秒（计时组按实际时长）至完成时的平均、峰值心率。峰值减去完成后 45 至 90 秒内最低心率得到回落值。缺样时留空，旧记录仅显示整次训练数据。
- 可先更新手机与插件共享的备份校验，再用同一份插件源码构建二合一 Site。原 44 个工具和上传接口保持不变。

## 接口

当前路径为 `/laiyingde/v1/*`，v2 标识为 `laiyingde-backup`。服务器同时接受 `/gangji/v1/*`、`gangji-backup` 和 `X-Gangji-Exported-At`，使用相同鉴权、快照和变更队列。手机仅在新同步路径返回 404 时回退到旧路径及其上传信封。健康查询不回退。先升级二合一 Site 与中枢，再升级手机。

用户填写的「服务器地址」为基地址（例如 `https://<插件的部署地址>`，末尾的 `/` 可有可无），下列路径拼在其后。

### `PUT /laiyingde/v1/backup`：上传完整快照

请求头：

| 头 | 值 |
| --- | --- |
| `OAI-Sites-Authorization` | `Bearer <Sites bypass token>` |
| `Authorization` | `Bearer <密钥>` |
| `Content-Type` | `application/json; charset=utf-8` |
| `Content-Encoding` | `gzip` |
| `X-LaiYingDe-Exported-At` | 快照生成时间，毫秒时间戳，与正文 `exportedAt` 相同 |

正文：gzip 压缩的备份 JSON，格式与 `Backup.build()` 导出的文件相同（`format = "laiyingde-backup"`、`version = 2`（兼容 `version = 1`）、`exportedAt`、`app`、`templates`、`history`、`personal`），上传时去掉 `personal.name`（昵称不上传）。开启可选训练设置后另带下文的 `personal.trainingSettings`，不直接上传本地导出的 tools。
- Android 0.4.0 起 `personal.customExercises` 是用户在手机上新建的自定义动作 `[{k, n, p, e, log?, sides?, load?}]`（`k` 为 `lyd_c_` 加 32 位小写十六进制；`p` 为部位，`e` 为器械分组；v2 起可选带 `log`、`sides`、`load`，省略表示默认 `weight_reps` / `both` / `total`），插件把它们并入动作搜索。
- 备份 v2 起：
  - `history[].moves[]`、`history[].kept[]` 与 `templates[].moves[]` 可带动作记录元数据快照 `log`（`weight_reps` / `bw_reps` / `assisted_reps` / `reps` / `time` / `weight_time` / `distance_time` / `weight_distance`）、`sides`（`both` / `single` / `alternating`）、`load`（`total` / `per_hand` / `one` / `added` / `assist` / `none`）；缺失时一律按旧数据默认 `weight_reps` + `both` + `total` 解释，不回溯改写历史容量。
  - 计时类（`time` / `weight_time` / `distance_time`）的每组第 3 列（`row[2]`）存**秒数**（`0..86400`）；距离（整数米，`0..500000`）在训练记录中存于 `marks[id].d`（可选单侧拆组标记存于 `marks[id].side` = `'L' | 'R'`），在模板行中存于可选第 6 列 `[0, col1, col2, 0, typeOrEmpty?, distMeters?, side?]`。
  - 左右分记的模板行第 7 列为 L 或 R。无距离时第 6 列补 0，无组类型时第 5 列补空字符串。训练记录的每行仍是四个整数，左右信息保存在 marks。含左右行的计划分享码使用 LAIYINGDE-PLAN-2，普通计划仍保留 LAIYINGDE-PLAN-1。
  - MCP 的计时组用 `durationSeconds`，距离用 `distanceMeters`，实际次数用 `reps`，单侧用 `side`。传入 v2 计划或训练时，动作可显式携带 `log`、`sides`、`load`。新增记录缺省值从对应动作目录读取，已有快照缺省值仍按旧规则解释。
  - `personal.exercisePrefs` 保存用户的单动作口径覆盖 `{ [key]: { load?, splitSides? } }`。
  - 插件按现行编号解析动作。名称只用于搜索。历史只按同一编号归并，修改时保留原计重方式。显式指定的计量字段优先。新增负重动作使用已同步的计重偏好，新计划可按单侧偏好拆分，补录已完成训练不自动复制组。
  - 同一动作有多种记录口径时，插件按 `log`、`sides`、`load` 分开比较个人纪录。动作历史的 `recordsByMode` 列出各口径，顶层纪录取最近有正式组的口径。逐次容量和总组数仍按手机统计。
  - 内置编号使用 `lyd_` 和至少四位数字。自定义编号使用 `lyd_c_` 和 32 位小写十六进制字符。旧编号在本地转换。新建自定义动作前确认手机已经同步第 2 版编号。
- 字段含义见 `Backup.java`、`Workout.java` 与 `docs/exercise-logging-design.md`；统计口径（含单双边 `loadFactor × sideFactor` 容量公式、8 种计分专属 PR、`recovery` 不计入热力图与抗阻组数）以 `android/src/main/assets/stats.js` 为准。

大小上限：压缩后 8 MiB，解压后 32 MiB。

服务器处理：

1. 校验鉴权、`Content-Encoding`、大小、`format` 与 `version`（支持 `1` 和 `2`，大于 `2` 时返回 422 拒绝）。
2. 如果已保存快照的 `exportedAt` 比这次的更新，返回 409，不覆盖（手机端的旧任务晚到时不会回退数据）。
3. 否则原子地替换为这份快照，记录接收时间。

### `GET /laiyingde/v1/status`：查询同步状态

供 App 的「测试连接」使用。不返回任何训练内容。

```json
{ "ok": true, "exportedAt": 1765190400000, "receivedAt": 1765190405123, "workouts": 152 }
```

尚未上传过时返回 `{ "ok": true, "exportedAt": null, "receivedAt": null, "workouts": 0 }`。

### `DELETE /laiyingde/v1/backup`：删除服务器上的数据

删除已保存的快照，返回 `{ "ok": true }`。之后插件工具返回「暂无数据」，直到下一次上传。

### `GET /laiyingde/v1/changes`：拉取 ChatGPT 的改动

鉴权与上传相同。返回最多 100 条等待写入的改动（Sites 0.4.0 起每批 60 条），按提交顺序：

```json
{ "ok": true, "changes": [ { "id": "<uuid>", "createdAt": 1767240000000, "type": "addWorkout", "workout": { ... } } ] }
```

每条改动都有 `id`、`createdAt` 和 `type`，其余字段按类型：

| `type` | 字段 | 手机端处理 |
| --- | --- | --- |
| `addWorkout` | `workout`：完整的已结束训练，格式同备份中的 `history` 项，`session` 以 `gpt-` 开头 | 同一 session 已存在时视为已写入 |
| `editWorkout` | `session`，可选 `name`、`startedAt` + `endedAt`、`moves` + `marks` | 给 `moves` 时整体替换动作和组 |
| `deleteWorkout` | `session` | 已不存在时视为已写入 |
| `saveBody` | `day`（`YYYY-MM-DD`），`values`：`height`、`weight`、`bodyFat`、`skeletalMuscle`、`chest`、`waist`（Android 0.4.0 起）、`hip`、`arm`、`thigh` 中的若干项；旧版手机忽略不认识的项 | 合并到当天记录，值为 0 表示清除该项 |
| `deleteBody` | `day` | 删除当天整条记录 |
| `saveTemplate` | `name`，`restSeconds`（`null` 表示新计划用 90、已有计划保持原值），`moves`（模板格式，组项可带 `log`/`sides`/`load`，组的第 5 列可为组类型、第 6 列可为距离米数；`null` 表示保持原动作），可选 `newName` | 按名称匹配，同名则替换并保留 id 和列表位置；`newName` 改名，与其他计划重名时失败；`moves` 为 `null` 或给 `newName` 时计划必须已存在 |
| `orderTemplates` | `names`：计划名称，按新顺序 | 列出的计划按此顺序排在最前，其余保持原先后；手机上已没有的名称跳过 |
| `deleteTemplate` | `name` | 按名称删除 |
| `pinNote` | `key`、`name`、`text` | 空文本清除置顶备注 |

重量以 0.1 kg 为单位的整数表示，与备份相同。按快照能力选择可回写的动作编号，详见[动作编号约定](exercise-ids.md)。自定义动作按上传定义的部位统计。仅有历史记录、没有定义的自定义动作才归入「其他」。手机端按备份恢复的规则再次校验每条改动，不认识的类型记为失败。`moves` 为 `null`、`newName` 和 `orderTemplates` 需要 Android versionCode 18（0.3.6）及以上，服务器按备份里的 `app.code` 判断，旧版本时这些工具返回 `PHONE_UPDATE_REQUIRED`。

备份里的计划按用户排好的顺序排列，每个计划可带 `position`（从 0 开始，越小越靠前；没有的排在最后、按创建先后）。只读工具 `list_templates` 按这个顺序返回计划和每组的重量、次数、组类型。

### `POST /laiyingde/v1/changes`：回报改动结果

请求头同上，另加 `Content-Type: application/json; charset=utf-8`（不压缩）。正文：

```json
{ "results": [ { "id": "<uuid>", "status": "applied" }, { "id": "<uuid>", "status": "failed", "message": "找不到这次训练，可能已在手机上删除" } ] }
```

`status` 为 `applied`（已写入）、`failed`（未写入，`message` 是手机端固定的中文说明）或 `undone`（用户在手机上撤销了一条已写入的改动）。一次最多 200 条。服务器只把等待中的改动改为 `applied`/`failed`，把等待中或已写入的改动改为 `undone`；已结束的改动保留最近 200 条，供 `list_changes` 查看。

## 响应

通过 Sites 网关后的接口响应为 JSON：成功时 `{ "ok": true, ... }`，失败时 `{ "ok": false, "error": "<代码>", "message": "<给人看的中文说明>" }`。`message` 不得包含训练内容。

| 状态码 | `error` | 含义 | 手机端处理 |
| --- | --- | --- | --- |
| 200 | — | 已保存（PUT 时附 `exportedAt`、`workouts`） | 记为同步成功 |
| 400 | `invalid_backup` | 不是来硬的备份或 JSON 损坏 | 不重试，提示错误 |
| 401 | `unauthorized` | 密钥错误或已作废 | 不重试，提示检查密钥 |
| 409 | `stale` | 服务器已有更新的快照 | 视为成功，不重试 |
| 413 | `too_large` | 超过大小上限 | 不重试，提示数据过大 |
| 415 | `unsupported_encoding` | 未使用 gzip 或类型不对 | 不重试，提示更新 App |
| 422 | `migration_required` | 快照仍有旧动作编号，服务器保留已有快照 | 先离线转换并核对，再从新版手机重新同步 |
| 422 | `unsupported_version` | 备份版本高于服务器支持的版本 | 不重试，提示更新插件 |
| 429 / 5xx | — | 限流或服务器故障 | 稍后指数退避重试 |

网络错误和超时与 5xx 一样处理。

## 手机端行为

- 触发：保存训练结束、修改或删除历史训练、保存或删除计划、身体记录和个人信息变化、置顶备注变化、从备份恢复之后。触发后等待约 15 秒再上传，期间的多次变化合并成一次。
- 每次上传都是完整快照，没有增量；服务器保留最新一份即可。
- 通过系统 JobScheduler 在有网络时执行，失败按上表退避重试。App 再次启动时补上未完成的上传。
- 「我的 → 同步到 ChatGPT」显示上次成功时间、上传的训练次数和最近一次失败原因，提供「立即同步」「测试连接」和「关闭并清除密钥」。关闭只清除手机上的设置和两份凭证；删除服务器上的数据由插件侧提供的方式完成。
- 诊断日志只记录时间、状态码和训练次数，不记录密钥、地址路径或训练内容。
- ChatGPT 的改动：每次同步先拉取改动并在主线程依次写入，再回报结果，最后在有变化时上传快照。打开 App 时立即同步一次，后台每 15 分钟检查一次。手机按改动 id 合并未送达的重复回报，保留最新状态，每批最多 60 项。只有服务器确认后才移除对应状态。
- 每条写入的改动都保存改动前的数据（最近 80 条），「同步到 ChatGPT」里列出这些改动，已写入的可以撤销；撤销会恢复改动前的数据，并回报 `undone`。撤销较早的改动会覆盖之后对同一条记录的修改。
- 服务器返回 404 表示插件版本不支持写入，手机端静默跳过拉取。

## 服务器端要求

- 上传的快照只保存在服务器的私有存储中，不进入 Git、日志或 PR。
- 插件查询工具读取最新快照；`get_overview` 返回快照的 `exportedAt` 和服务器接收时间，便于判断数据新旧。
- 无 Sites 网关凭证的请求由网关拦截。只通过网关、上传密钥缺失或错误的请求在三个接口上均返回 JSON 401。
- 部署后验证两层鉴权、拒绝无所有者身份的 MCP 请求、上传后工具读取、409 防回退及删除后的「暂无数据」。
- 写入工具（`add_workout`、`update_workout`、`delete_workout`、`save_body_record`、`delete_body_record`、`save_template`、`delete_template`、`set_exercise_note`）要求所有者身份，只校验参数、解析动作名称并把手机格式的改动写入队列，不改快照。动作名称有歧义或不在动作库时返回相近动作及其 key，不猜测；只有去掉括号、分隔符后与动作库名称相同时才直接采用。`exercises[].custom: true` 用于动作库里确实没有的动作。`add_workout`、`update_workout`、`save_template` 支持 `dryRun: true`，只校验并返回动作对应结果，不入队。只读的 `search_exercises` 在动作库和用户练过的动作里按名称模糊搜索（含常见别称，如「面拉」「蝴蝶机」），可用 `queries` 一次查多个名称；ChatGPT 根据动作本身自己挑选最贴近的 key 写入，写入后告知用户对应关系，只在候选明显是不同动作时询问。服务器本身不做模糊替换。等待中的改动最多 200 条。`list_changes` 只读，显示最近改动的状态；`get_overview` 附带 `pendingChanges`。

### 计划兼容性（Sites 0.3.4）

手机在 app.planRevision 写 1 或更高值，表示修改计划保留原有周期和动作扩展字段。旧快照仍可查询和编辑普通计划。
对于有周期、进阶、组目标、动作休息、备选或循环组的计划，旧手机先升级同步，再通过 ChatGPT 修改。
整体替换动作时，同 key 按出现次序匹配，原组按位置保留目标。删除动作或组会移除对应目标。
v1/v2 快照沿用原格式。与手机统计一致，已完成热身组计入容量，不计入正式组数和个人纪录。

### Sites 0.4.0 计划与改动管理

- app.planRevision ≥ 2 且备份为 v2 时支持 saveTemplate.cycle（同备份，null 清除），moves[].rule、rest、alternate、circuit 和 sets[][7] 的目标。省略保留，空字符串清规则，空目标对象清组目标。周期负荷是百分数，sets 是相对基础计划增减的组数。多天计划按天提交多个 save_template。
- preview_changes 和 commit_changes 使用同一组 1–12 项操作。预览不落库，指纹绑定参数、快照与队列。确认后一次入队，过期或重复请求需重新核对。手机依序逐条执行和回报，某项失败不回滚其他项。
- 迁移 0002_delivery.sql 标记首次领取，旧队列视为已领取。GET 仍可重复领取等待项。只有从未领取的项可取消，取消后从队列移除。手机每次最多领 60 项，避免超出本地撤销日志。
- undoChange.targetId 指向已成功改动，需新版手机。手机检查本地撤销记录和写入后的状态，拒绝过期或已被修改的目标；成功则原项回报 undone，撤销请求回报 applied。撤销请求本身不能再撤销。旧版手机和服务端继续使用原有改动与回报。

### Sites 0.6.0 可选训练设置

手机「同步到 ChatGPT」新增默认关闭的「同步训练设置」。开启后才允许设置类写入，手机执行时再次检查。关闭后保持自动同步开启并完成一次上传以替换旧快照，关闭总同步不会删除服务器数据，已排队的改动需另行取消。普通训练查询与原有写入不依赖此开关。

- personal.trainingSettings.revision = 1。白名单为 gyms（含场地名称、器械和装载方式）、对应 rack_<场地编号或 default>（杠重、杠铃片库存、步进、哑铃和插销档位）、favorites、excluded（插件替代推荐排除项）、schedule、reminder、folders。排程和文件夹引用 templates[].ref。固定排程 week 从周日开始，0 休息，exceptions 按日期覆盖。轮换 order 按完成进度推进，defer 延后生效。不同步场地打卡轨迹、照片、计时器、凭证或整份偏好设置。手机也检查设置内部字段，跳过含未声明字段或格式无效的设置。customExercises 和 exercisePrefs 仍走已有字段。
- 手机领取 trainingSetting 时按 field 和可选 key 定位单个设置，expected 为生成改动时的原值（不存在为 null），value 为新值。旧值不符、未授权、引用失效或范围错误均拒绝。只在本地保留撤销所需旧值，撤销和其他改动一样走回报接口。改名保留自定义动作键和已记录历史的名称。提醒只配置已有通知机制，系统通知权限仍由用户控制。
- 设置工具建议通过 preview_changes → commit_changes 确认，直接调用需 dryRun 或 confirmed。多项操作顺序处理。先等新计划写入并重新同步，取得 ref 后再安排排程或文件夹。
