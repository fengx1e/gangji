# 同步到 ChatGPT 插件：上传约定（版本 1）

杠迹手机端在数据变化后，把与「导出备份」相同格式的 JSON 自动上传到用户自己部署的「杠迹训练」插件服务器（ChatGPT Sites 托管的 MCP Server）。插件的查询工具读取服务器上最新的一份数据。手机端由 Claude（`claude/workspace`）实现，服务器端由 Codex（`codex/workspace`）实现，双方都以本文为准；改动本文需要两端同时更新。

## 角色与边界

- 手机是数据的唯一来源。服务器只保存手机最近一次上传的完整快照，不合并、不修改，也不向手机回写。
- 插件提供给 ChatGPT 的工具保持只读。上传接口只供杠迹 App 使用，与 ChatGPT 调用插件的鉴权分开。
- 上传为可选功能，默认关闭。用户在「我的 → 同步到 ChatGPT」填写服务器地址、Sites 网关凭证和上传密钥并开启后才会联网。

## 鉴权

- 上传密钥（下称密钥）由服务器生成：至少 32 个字符的随机串，只含 `A–Z a–z 0–9 - _`。服务器只保存它的哈希，支持更换和作废。
- 上传、状态、删除请求都带 `OAI-Sites-Authorization: Bearer <Sign in with ChatGPT bypass token>`，由私有 Sites 网关验证并消费。缺失或无效时由网关拦截，响应格式由 Sites 决定。
- 请求还带 `Authorization: Bearer <密钥>`，由插件服务器验证。通过网关后，上传密钥缺失、错误或已作废时返回约定的 JSON 401，不透露更多信息。
- MCP 工具要求站点所有者的 ChatGPT 登录身份，持有 bypass token 或上传密钥不能调用 MCP。
- 只接受 HTTPS。手机端拒绝保存 `https://` 以外的地址。
- 手机端用 Android Keystore 加密保存两份凭证，不写入日志，也不回传给界面。

## 接口

用户填写的「服务器地址」为基地址（例如 `https://<插件的部署地址>`，末尾的 `/` 可有可无），下列路径拼在其后。

### `PUT /gangji/v1/backup`：上传完整快照

请求头：

| 头 | 值 |
| --- | --- |
| `OAI-Sites-Authorization` | `Bearer <Sites bypass token>` |
| `Authorization` | `Bearer <密钥>` |
| `Content-Type` | `application/json; charset=utf-8` |
| `Content-Encoding` | `gzip` |
| `X-Gangji-Exported-At` | 快照生成时间，毫秒时间戳，与正文 `exportedAt` 相同 |

正文：gzip 压缩的备份 JSON，格式与 `Backup.build()` 导出的文件相同（`format = "gangji-backup"`、`version = 1`、`exportedAt`、`app`、`templates`、`history`、`personal`），唯一区别是上传时去掉 `personal.name`（昵称不上传）。字段含义见 `Backup.java`、`Workout.java`；统计口径以 `android/src/main/assets/stats.js` 为准。

大小上限：压缩后 8 MiB，解压后 32 MiB。

服务器处理：

1. 校验鉴权、`Content-Encoding`、大小、`format` 与 `version`（大于 1 时拒绝）。
2. 如果已保存快照的 `exportedAt` 比这次的更新，返回 409，不覆盖（手机端的旧任务晚到时不会回退数据）。
3. 否则原子地替换为这份快照，记录接收时间。

### `GET /gangji/v1/status`：查询同步状态

供 App 的「测试连接」使用。不返回任何训练内容。

```json
{ "ok": true, "exportedAt": 1765190400000, "receivedAt": 1765190405123, "workouts": 152 }
```

尚未上传过时返回 `{ "ok": true, "exportedAt": null, "receivedAt": null, "workouts": 0 }`。

### `DELETE /gangji/v1/backup`：删除服务器上的数据

删除已保存的快照，返回 `{ "ok": true }`。之后插件工具返回「暂无数据」，直到下一次上传。

## 响应

通过 Sites 网关后的接口响应为 JSON：成功时 `{ "ok": true, ... }`，失败时 `{ "ok": false, "error": "<代码>", "message": "<给人看的中文说明>" }`。`message` 不得包含训练内容。

| 状态码 | `error` | 含义 | 手机端处理 |
| --- | --- | --- | --- |
| 200 | — | 已保存（PUT 时附 `exportedAt`、`workouts`） | 记为同步成功 |
| 400 | `invalid_backup` | 不是杠迹备份或 JSON 损坏 | 不重试，提示错误 |
| 401 | `unauthorized` | 密钥错误或已作废 | 不重试，提示检查密钥 |
| 409 | `stale` | 服务器已有更新的快照 | 视为成功，不重试 |
| 413 | `too_large` | 超过大小上限 | 不重试，提示数据过大 |
| 415 | `unsupported_encoding` | 未使用 gzip 或类型不对 | 不重试，提示更新 App |
| 422 | `unsupported_version` | 备份版本高于服务器支持的版本 | 不重试，提示更新插件 |
| 429 / 5xx | — | 限流或服务器故障 | 稍后指数退避重试 |

网络错误和超时与 5xx 一样处理。

## 手机端行为

- 触发：保存训练结束、修改或删除历史训练、保存或删除计划、身体记录和个人信息变化、置顶备注变化、从备份恢复之后。触发后等待约 15 秒再上传，期间的多次变化合并成一次。
- 每次上传都是完整快照，没有增量；服务器保留最新一份即可。
- 通过系统 JobScheduler 在有网络时执行，失败按上表退避重试。App 再次启动时补上未完成的上传。
- 「我的 → 同步到 ChatGPT」显示上次成功时间、上传的训练次数和最近一次失败原因，提供「立即同步」「测试连接」和「关闭并清除密钥」。关闭只清除手机上的设置和两份凭证；删除服务器上的数据由插件侧提供的方式完成。
- 诊断日志只记录时间、状态码和训练次数，不记录密钥、地址路径或训练内容。

## 服务器端要求

- 上传的快照只保存在服务器的私有存储中，不进入 Git、日志或 PR。
- 插件查询工具读取最新快照；`get_overview` 返回快照的 `exportedAt` 和服务器接收时间，便于判断数据新旧。
- 无 Sites 网关凭证的请求由网关拦截。只通过网关、上传密钥缺失或错误的请求在三个接口上均返回 JSON 401。
- 部署后验证两层鉴权、拒绝无所有者身份的 MCP 请求、上传后工具读取、409 防回退及删除后的「暂无数据」。
