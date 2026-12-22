# 手机应用更新

## 用户入口与联网范围

安卓开源版的「我的 → 检查更新」可以手动检查、关闭自动检查、稍后提醒或跳过本次版本。自动检查默认开启，回到前台且没有进行中的训练时，每 24 小时最多尝试一次。手动检查不受这个间隔限制。检查失败不会阻断训练。应用不定时唤醒设备，不接收远程推送。

检查使用 GitHub 的公开 Releases API。请求不携带训练内容、反馈、设备标识、账号或令牌。GitHub 及下载服务能看到网络连接所需的 IP 等信息。下载前可选 GitHub 或来硬的官网使用的 CNB 备用线路，只有用户点击才开始。两条线路共享来自 GitHub 的版本元数据，GitHub 不可用时无法发现未缓存的新版本。

系统下载管理器负责排队、后台传输和网络重试。是否可从断点恢复取决于服务器响应与系统实现。非计费网络上发起的任务不会自动切到计费网络，计费网络需要先确认。下载不允许漫游。后台完成后，回到更新页可继续安装。已跳过的版本仍可手动下载。

仅在校验文件大小、SHA-256、包名、版本名、更高的版本码和与已安装应用一致的签名后才能交给系统。用户仍须允许安装来源并在系统中确认。应用在升级后首次启动时清理旧任务和安装包。请勿卸载清数据来解决签名冲突。

## 增量更新

安卓开源版从 0.6.1 构建 33 起支持应用内增量。原版 0.6.1（32）只比较版本名，也没有解码器。请从官网下载文件名以 `-b33.apk` 结尾的完整包覆盖安装一次。原标签、构建 32 的文件和校验清单保留，新增构建对应 `SHA256SUMS-b33.txt`。官网始终提供完整 APK。补丁仅供应用内部使用。

构建 32 和 33 在 Android 9、10 和早期的 Android 13 上读不到安装包签名，应用内更新会提示校验未通过。这些系统升级到下一个版本时，需从官网下载完整包手动覆盖安装一次。

- 检查到更高的版本且存在增量候选时，本地计算已安装 APK 的 SHA-256，匹配文件名 `LaiYingDe-Android-X.Y.Z-from-<旧包SHA256>.lyd`。不发送本地摘要。仅使用 GitHub 发布元数据中下载地址、摘要和大小均符合规则且小于完整包的补丁。无匹配项时展示完整包。
- 更新页显示实际下载量、节省流量及完整包切换入口。补丁下载后核验大小和 SHA-256，按 LYD1 格式流式复用旧 APK 中的字节，在私有缓存中重建完整签名包。预留完整包所需空间。重建不修改原包、动作库或训练数据。失败时清除临时文件，完整包另行确认。
- GitHub Actions 先完成完整包的镜像和官网发布。随后 `scripts/publish_deltas.py` 使用最近三个兼容正式版本的签名 APK 生成补丁，从 0.6.1 只选构建 33。用 `scripts/VerifyDelta.java` 调用客户端解码器逐字节对比，通过后才追加至 GitHub 并镜像到 CNB。失败可重跑 Sync downloads 工作流。仅从 main 取脚本，保留现有文件。首次发布构建 33 时没有支持增量的旧版本，不提供公开补丁。
- 本地复测用 Python 3.11+ 运行 `python scripts/apk_delta.py <新版APK> <旧版APK> --out <空目录>`。编译 `ApkDelta.java` 与 `scripts/VerifyDelta.java`，运行 `com.strengthvela.training.VerifyDelta <旧版APK> <新版APK> <补丁文件> <不存在的临时输出文件>`。

## 渠道与构建

- 默认或 `-Pdistribution=open` 使用 `android/src/open`。安装来源权限仅在这个渠道的清单叠加层声明。
- `./gradlew :android:assembleRelease -Pdistribution=store` 使用 `android/src/store` 的空实现，不编译安装器。两渠道沿用相同构建任务及输出路径，归档时按渠道区分。商店版应接入相应市场的官方升级机制。
- 鸿蒙的 `appgallery` 和浏览器的 `preview` 保持无操作。鸿蒙没有新增联网权限。以后可在 `harmony/web/host.js` 的 `appUpdate` 分支连接 AppGallery Kit。
- 页面模块 `updates.js` 只在开源版显示。桥只传 `appUpdate` 操作名，状态通过 `strengthUpdateStatus` 返回。页面不能指定任意安装包地址、签名或文件路径。

## 发布与回归

1. 发布新版本时同时提高安卓 versionCode 和三段式 versionName，保留包名与签名。更新说明写在 GitHub Release 正文前部。
2. 在 `fengx1e/laiyingde` 建立稳定版本 `vX.Y.Z`，上传 `LaiYingDe-Android-X.Y.Z.apk`，确认 latest 的对应资产具有 GitHub 提供的 sha256 digest。在 CNB `laiyingde/downloads` 镜像相同标签、文件名和相同字节的包。无需维护额外的更新清单。
3. 对两个渠道各运行 `:android:testDebugUnitTest :android:lintRelease :android:assembleRelease`，分别验签并用 aapt 核对权限。仅开源版可声明 REQUEST_INSTALL_PACKAGES。
4. 使用鸿蒙预览构建步骤准备页面后，运行 `node harmony/test/updates.cjs`。测试模拟原生状态和更高版本，不触发真实下载或安装。
5. 真机用两个不同版本码的同签名测试包复核计费网络、断网重试、切出恢复进度、安装来源授权、系统安装确认、数据保留与升级后清理。训练期间和应用在后台时不得自动启动安装器。

## 项目改名

0.6.3 发布前，项目的代码名、仓库和官网都改成了 laiyingde（仓库 `fengx1e/laiyingde`，官网 `https://fengx1e.github.io/laiyingde/`）。GitHub 的网页、git 和下载地址会从旧仓库名跳转过来，但 GitHub 接口对旧名返回 301，旧官网地址也不会跳转。

- 0.6.1 构建 33 只查旧仓库名的接口，不接受跳转，所以查不到 0.6.3，需要从官网手动覆盖安装一次。
- 0.6.3 起检查更新先查新仓库名，查不到再查旧名，两个名字下的下载地址都认。保存的待安装记录带仓库名，没有仓库名的旧记录按旧名读取。
- 增量补丁改名为 `LaiYingDe-Android-X.Y.Z-from-<旧包SHA256>.lyd`，文件头为 `LYD1`。
- 改名前的名字只在读取旧数据时用到：旧备份、旧分享码、旧 AI 回复、旧 WebDAV 快照（新快照扩展名为 `.lyv`）、保存在 Keystore 的旧密钥、旧云同步路径和 Health Connect 记录编号。手机原生代码集中在 `Legacy.java`，网页集中在 `assets/legacy.js`，Sites 插件在 `worker/legacy.js` 和已执行过的 `drizzle/0000`–`0002`，本地插件在 `server/legacy.cjs`。
