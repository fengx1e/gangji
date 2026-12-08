# 杠迹 Gangji

离线力量训练记录，适配 Android 手机和国行小米 Watch S4。两端可同步重量、次数、完成组和休息时间。

| 当前版本 | 功能 |
| --- | --- |
| Android 0.2.3 | 模板、中文动作库、训练历史、身体数据、组间休息通知 |
| Watch 0.2.2 | 当前组与总览、完成和放弃训练、组间倒计时、训练常亮、离线补传 |

## 下载和安装

在 [GitHub Releases](https://github.com/fengx1e/gangji/releases) 下载 APK 与 RPK。手机通过文件管理器安装 APK，也可以用 ADB 执行 `adb install -r <APK>`。手表沿用之前成功的表盘自定义工具安装 RPK，保留小米运动健康中的原绑定。最新版 Android 0.2.3 配 Watch 0.2.2。0.1.x 是早期协议的历史包，使用它时请在两端选对应版本。

动作库随附中文动作名、分类和训练说明。Release 安装包里的动图需要单独取得分发授权，本仓库版本暂使用无动图的动作列表。 [第三方素材许可](THIRD_PARTY_NOTICES.md)

## 本地编译

准备 JDK 21、Android SDK 36 / Build Tools 36.0.0、Node.js 24、npm 和 OpenSSL。项目脚本获取小米官方 SDK、编译双包并校验它们使用同一个签名。

~~~powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
.\scripts\build.ps1
.\gradlew.bat :android:testDebugUnitTest :android:lintRelease
Push-Location vela
try { node --test } finally { Pop-Location }
~~~

本地新签名可用于一组新装的双包。覆盖现有安装包时使用与原包一致的测试证书。签名私钥留在本地。

## 小组件与协作

默认 APK 的组间倒计时在通知栏可用。小米超级岛真机联调需要小米平台分配的 App ID、对应证书和调试白名单或正式权限。配置构建时，向 Gradle 提供 `xiaomiIslandAppId`，调试构建设置 `xiaomiIslandDebug=true`。 [小米接入流程](https://dev.mi.com/xiaomihyperos/documentation/detail?pId=2132)

Codex、Claude 和 Antigravity 各用独立工作树。项目要求、分支和发布规则见 [AGENTS.md](AGENTS.md)。各版本验证范围见 [测试记录](TEST-RESULTS.md)。
