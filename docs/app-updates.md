# 手机应用更新

## 用户入口与联网范围

安卓开源版的「我的 → 关于来硬的 → 版本更新」可以手动检查、关闭自动检查、稍后提醒或跳过本次版本。自动检查默认开启，回到前台且没有进行中的训练时，每 24 小时最多尝试一次。手动检查不受这个间隔限制。检查失败不会阻断训练。应用不定时唤醒设备，不接收远程推送。

检查使用 GitHub 的公开 Releases API。请求不携带训练内容、反馈、设备标识、账号或令牌。GitHub 及下载服务能看到网络连接所需的 IP 等信息。下载前可选 GitHub 或来硬的官网使用的 CNB 备用线路，只有用户点击才开始。两条线路共享来自 GitHub 的版本元数据，GitHub 不可用时无法发现未缓存的新版本。

系统下载管理器负责排队、后台传输和网络重试。是否可从断点恢复取决于服务器响应与系统实现。非计费网络上发起的任务不会自动切到计费网络，计费网络需要先确认。下载不允许漫游。后台完成后，回到更新页可继续安装。已跳过的版本仍可手动下载。

仅在校验文件大小、SHA-256、包名、版本名、更高的版本码和与已安装应用一致的签名后才能交给系统。用户仍须允许安装来源并在系统中确认。应用在升级后首次启动时清理旧任务和安装包。请勿卸载清数据来解决签名冲突。

## 渠道与构建

- 默认或 `-Pdistribution=open` 使用 `android/src/open`。安装来源权限仅在这个渠道的清单叠加层声明。
- `./gradlew :android:assembleRelease -Pdistribution=store` 使用 `android/src/store` 的空实现，不编译安装器。两渠道沿用相同构建任务及输出路径，归档时按渠道区分。商店版应接入相应市场的官方升级机制。
- 鸿蒙的 `appgallery` 和浏览器的 `preview` 保持无操作。鸿蒙没有新增联网权限。以后可在 `harmony/web/host.js` 的 `appUpdate` 分支连接 AppGallery Kit。
- 页面模块 `updates.js` 只在开源版显示。桥只传 `appUpdate` 操作名，状态通过 `strengthUpdateStatus` 返回。页面不能指定任意安装包地址、签名或文件路径。

## 发布与回归

1. 发布新版本时同时提高安卓 versionCode 和三段式 versionName，保留包名与签名。更新说明写在 GitHub Release 正文前部。
2. 在 `fengx1e/gangji` 建立稳定版本 `vX.Y.Z`，上传 `LaiYingDe-Android-X.Y.Z.apk`，确认 latest 的对应资产具有 GitHub 提供的 sha256 digest。在 CNB `laiyingde/downloads` 镜像相同标签、文件名和相同字节的包。无需维护额外的更新清单。
3. 对两个渠道各运行 `:android:testDebugUnitTest :android:lintRelease :android:assembleRelease`，分别验签并用 aapt 核对权限。仅开源版可声明 REQUEST_INSTALL_PACKAGES。
4. 使用鸿蒙预览构建步骤准备页面后，运行 `node harmony/test/updates.cjs`。测试模拟原生状态和更高版本，不触发真实下载或安装。
5. 真机用两个不同版本码的同签名测试包复核计费网络、断网重试、切出恢复进度、安装来源授权、系统安装确认、数据保留与升级后清理。训练期间和应用在后台时不得自动启动安装器。
