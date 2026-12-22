# 来硬的项目协作规则

## 项目要求

- 来硬的是离线优先的力量训练记录工具。手机端为 Android APK，手表端为单一通用 Vela RPK（运行时通过 `device.getInfo()` 按屏幕形态自动适配国行 Xiaomi Watch S4/S3/S5 圆表、Redmi Watch 6 宽方表、手环 Pro 窄方表及窄条跑道屏手环）。除另有需求外，范围不扩展到账号、Health Connect 或实时心率。例外：用户要求的「同步到 ChatGPT 插件」（可选、默认关闭，把备份快照上传到用户自己部署的插件服务器），约定见 [docs/cloud-sync.md](docs/cloud-sync.md)。
- 手机端支持模板、动作库、训练组编辑、休息倒计时、日历历史和单条删除，以及身高、体重（基础项）和用户自选的体脂率、骨骼肌等身体记录（可修改、删除），「关于」页及其中有上限的本地诊断日志。训练结束由用户选择保存或放弃。手表支持当前组编辑、完成组、休息调整、总览中的完成或放弃，以及训练前台常亮和离线暂存。
- 手机是训练状态权威端。沿用小米 XMS Wearable 1.4 和 Vela `system.interconnect`，手机与手表的包名都是 `com.laiyingde.training`（两端必须一致才能连接），发布后不再更改，沿用现有签名。跨端事件按训练会话去重并确认，版本和休息截止时间以手机为准。改协议、存储或离线行为时，用同一个 PR 交付相关的双端修改或清晰说明兼容策略。
- 常规手机休息通知和超级岛从同一状态计算。超级岛走 Android 16 原生 Live Update，不接入小米焦点通知私有接口，不申请平台授权。对系统版本、实时动态开关、外显结果分别记录。保护已有绑定，通过原版的小米运动健康联调。
- UI 采用「便当格」排布，只有浅色、深色两套主题（默认跟随系统；浅色从底到底栏、休息条都必须是浅色）。一屏只用三类颜色：中性（底与卡片）、强调色（蓝，现在该做的）、休息色（紫，组间休息）；红橙绿只用于肌群负荷（`--load-*`），「结束」「删除」只用红字。颜色只改 `themes/themes.json` 再跑 `node scripts/sync-themes.mjs`，形状与排布在 `bento.css`。手表为省电只有一套纯黑底深色配色（各主题推送同一套 `watch` 色板，脚本会校验），手表图标为圆形（源文件 `docs/brand/laiyingde-round.svg`）。保留 Android 状态栏安全区和各穿戴设备的屏幕安全区：统一在 `vela/src/pages/index/index.ux`（`designWidth: 466`）通过 `vela/src/common/form.js` 按 `round` / `rect` / `compact` / `pill` 四档自动适配，由 `scripts/build-watch.mjs` 打出单一通用 RPK。缺少动图时仍可操作训练和查看动作文字。新增动作沿用现有字段：`p` 部位、`t` 主练、`m` 肌群权重（有氧可为空）、`al` 手选替代。「换动作」推荐对全库按同主练优先、再按 `m` 重合度排序，`al` 只作加分，所以新动作不必写进别的动作的 `al` 也会被推荐；`catalog-integrity` 测试会检查每个动作都有足够的同主练替代。内置动作只使用当前总表编号对应的 WebP。升级清理旧数字 GIF 图库，保留用户自定义动作媒体和训练记录。

## 独立工作树

| Agent | 本地工作树使用的分支 |
| --- | --- |
| Codex | `codex/workspace` |
| Claude | `claude/workspace` |
| Antigravity | `antigravity/workspace` |

- 开始工作前核对 `git worktree list`、`git branch --show-current` 和 `git status --short`，从分配给你的目录进入。各 Agent 在各自的工作树编辑、构建、测试和提交。
- 三个 `*/workspace` 是长期分支，仓库规则集「保留 AI 工作分支」禁止删除它们。其他分支用完即删：一个改动开一个分支（如 `claude/<主题>`），PR 合并后 GitHub 自动删除；没走 PR 的分支，确认内容已进 `main` 或不再需要后删除。仍在进行中的分支（如动作重新建模）先保留，看情况再定。
- `main` 是集成分支。开始新功能前更新远程引用并同步各自分支。通过 PR 合并功能。预计同时修改协议、Gradle 配置或相同文件时，先写清楚改动边界和合并顺序。工作树隔离本地文件，并行改动仍可能需要解决合并冲突。
- 只提交本任务的文件。保留他人的未提交改动。需要改动别人的分支、现有 Release 或签名方案时先确认。
- Gradle、Node.js 的项目产物留在各自工作树。覆盖用户设备上的版本需要保管原签名。用不同签名的测试包时，注明安装限制。

## 已完成的并行任务：多样主题 × 统计与练后小结（PR #4–#7）

| 任务 | 负责 | 范围 |
| --- | --- | --- |
| 多样主题 | Antigravity（`antigravity/workspace`） | 主题颜色变量、主题切换、原生颜色（WebView 底色、通知强调色），以及手表端主题（如需要） |
| 统计与练后小结 | Claude（`claude/workspace`） | 统计页、个人纪录、单动作页、练后小结与分享图、月报和年中/年度总结、肌肉映射与动作库重新导入 |

- 开工前把各自分支同步到最新 `main`。`antigravity/workspace` 还停在初始导入的提交，未包含 PR #1、#2。
- 合并顺序：
  1. 主题先提一个只做「主题地基」的小 PR：在 `phone.css` 的 `:root` 定义语义颜色变量（背景、表面、文字、次要文字、强调、强调上的文字、休息、成功、危险、边框）；把 `phone.css` 和 `phone.js` 里写死的颜色都换成变量；在「我的 → 设置」加主题入口。
  2. 地基合并前，Claude 只做不涉及界面颜色的部分：数据计算、肌肉映射、`scripts/import-exercises.py` 与 `catalog.js` 的重新导入。
  3. 地基合并后，Claude 再做统计页和小结页的界面，新界面和分享图只用颜色变量，不写死颜色。核心语义变量定义在 `android/src/main/assets/phone.css` 的 `:root`（由 `themes.css` 通过 `[data-theme="..."]` 覆写）：`--bg`、`--surface`、`--surface-2`、`--surface-deep`、`--header-bg`、`--sheet-bg`、`--border`、`--border-strong`、`--ink`、`--ink-strong`、`--ink-soft`、`--muted`、`--dim`、`--accent`、`--accent-ink`、`--accent-soft`、`--accent-border`、`--rest`、`--rest-ink`、`--rest-soft`、`--rest-border`、`--success`、`--success-ink`、`--success-soft`、`--danger`、`--danger-soft`、`--danger-border`、`--card-gradient`、`--shadow-card`（旧变量 `--lime`、`--lime-ink`、`--green`、`--amber`、`--red` 作为兼容别名保留）。分享图 Canvas 绘制可通过 `getComputedStyle(document.documentElement)` 读取上述变量。
- 文件边界：
  - 新功能放新文件（如 `stats.js`、`summary.js`、`body-map.js` 及对应 CSS），`phone.js` 只加入口。主题相关改动集中在 `phone.css` 的 `:root` 和独立的主题文件。
  - 双方都会改的位置是「我的 → 设置」、`PersonalData.java`、`MainActivity.java` 的命令分发。设置里主题和「性别（人体图男 / 女）」各占一行，后合并的一方在相邻位置补上。偏好各用独立的键名。
  - Claude 这次基本不改 `vela/`。手表端如要做主题，由主题这边负责。
- 小步合并：每完成一块就开 PR 合进 `main`，另一方在对方合并后立即同步 `main` 再继续。
- 统计与练后小结的文件：计算在 `stats.js`（无 DOM，`node --test` 覆盖），页面与分享图在 `insights.js` / `insights.css`，人体图在 `body-map.js` 与 `body-paths.js`。组类型、RPE、动作备注只存手机（`Workout.json()` 的 `marks` / `notes`），`Workout.wire()` 不下发这两项；计时、距离类动作另带可选的 `metric` 和 `amounts`（行号对应秒数和米数），只供手表显示。

## 当前并行任务：同步到 ChatGPT 插件

| 任务 | 负责 | 范围 |
| --- | --- | --- |
| 手机端自动上传 | Claude（`claude/workspace`） | 「我的 → 同步到 ChatGPT」设置、密钥加密保存、数据变化后的上传任务与重试、同步状态显示 |
| 插件服务器 | Codex（`codex/workspace`） | Sites 托管的「来硬的训练」插件：上传、状态、删除接口，快照存储，只读查询工具读取最新快照 |

- 两端都以 [docs/cloud-sync.md](docs/cloud-sync.md) 为接口约定。要改约定时先改这份文档并在 PR 中说明，另一方同步后再改代码。
- 真实训练数据只在用户开启同步后由手机上传到用户自己的部署；测试和 PR 只用构造的假数据。

## 构建、验证和分发

- 使用 JDK 21、Android SDK 36 / Build Tools 36.0.0、Node.js 24 和项目锁定的工具链。SDK 准备、双端构建与验签从 `scripts/build.ps1` 进入。提 PR 前运行 `node scripts/test-all.mjs`（有 Android SDK 时加 `--gradle`，有 Chrome 和 Playwright 时用 `--all`），它依次跑手机 JS、Vela、安卓表、插件、Python 脚本测试和各项 `--check`，并检查 `phone.js` 的 `WATCH_VERSION` 与手表 manifest、`package.json` 一致。手表各型号的 RPK 由 `node scripts/build-watch.mjs --expect <APK 签名 SHA-256>` 打包并逐个验签。
- 变更通信后依序复测双向编辑、自动唤起、锁屏和蓝牙重连。真机、模拟器、协议测试的证据分别记录。保留用户手表原配对，真机操作前确认目标设备。
- Git 中只提交可共享源码和素材。私钥、签名文件、授权配置、原始日志、本地训练或身体数据及构建产物留在本地。共享包在未导入外部媒体的干净工作树构建。随包分发第三方内容前核对许可并附上必要声明。 [第三方许可](THIRD_PARTY_NOTICES.md)
- Release 写清 Android 与 Vela 各自的版本、签名情况、已验证场景和待验证场景。手机包命名为 `LaiYingDe-Android-X.Y.Z.apk`，不加构建号后缀，重新打包时递增版本号，详见 [官网安装包发布](docs/downloads.md)。历史安装包注明实际版本与重新打包的改动。
