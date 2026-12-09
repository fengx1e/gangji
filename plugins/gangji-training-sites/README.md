# 杠迹训练 · 私有 Sites 版

手机经私有 Sites 网关上传 gzip 备份。插件通过 ChatGPT 身份鉴权从 Sites 的原生 D1 读取最新快照。上传接口和 MCP 工具分别授权。日期和周期使用上海时区。

除了 6 个查询工具，插件还提供 9 个写入工具（含调整计划顺序的 `order_templates`），以及只读的 `list_templates`（按手机上的顺序读取训练计划）、`search_exercises`（按名称搜索动作库，可一次查多个，用于从其他 App 迁移时由 ChatGPT 自己对应动作）和 `list_changes`。补录训练、修改训练和保存计划支持 `dryRun` 先校验，动作库里没有的动作可以用 `custom: true` 记为自定义动作。写入工具只把改动排进 D1 的改动队列，杠迹手机端拉取后写入本机、回报结果，并可撤销。约定见 `docs/cloud-sync.md`。部署需要新的迁移 `drizzle/0001_changes.sql`。

## 配置同步

1. 用自己的 ChatGPT 账号打开私有站点，选择「管理上传密钥」，或访问站点的 `/manage/sync`。
2. 选择「生成上传密钥」。明文只在本次页面中显示，服务器仅保存 SHA-256 哈希。选「更换上传密钥」会生成新密钥，旧密钥立即失效。选「作废上传密钥」会停止上传和远端删除，保留现有快照供查询。
3. 从站点所有者的 Sites 设置获取或生成 Sign in with ChatGPT bypass token。它用于 `OAI-Sites-Authorization`，和上传密钥分别保管。更换 bypass token 会替换 Sites 的旧 token，客户端需要更新。
4. 在支持双凭证的杠迹 Android 版本中填写私有站点的 HTTPS 基地址、上传密钥和 Sites bypass token，然后测试连接。两份凭证应保存在手机的加密存储中。

关闭手机同步会保留服务器上的数据。需要删除快照时，使用带两层凭证的 `DELETE /gangji/v1/backup`。删除后六个查询工具均返回「暂无数据」。

## 源码和部署

接口约定见仓库 `docs/cloud-sync.md`。从本目录用 Node.js 24 运行 `node scripts/build.mjs` 和 `node --test test/site.test.mjs`。测试用构造数据和内存 SQLite 模拟 D1 的原子批处理。

通过 Sites 的 source helper 打开现有 Site 后，从本目录运行 `node scripts/stage.mjs <Sites 工作副本的绝对路径>`，再从该副本构建和打包。脚本只同步授权范围内的源码、动作数据和 D1 迁移，保留原 Site 项目 ID。构建从同仓库的本地插件复用 stats.js、动作目录和六个工具实现。仅在部署确认站点访问范围为所有者本人后启用同步。D1 只保留当前快照的分块和元数据。分块和快照指针在同一批事务中提交。
