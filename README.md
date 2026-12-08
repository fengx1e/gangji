# 杠迹 Gangji

离线力量训练记录，适配 Android 手机和国行小米手表 S4、Redmi Watch 6。两端可同步重量、次数、完成组和休息时间。

| 当前版本 | 功能 |
| --- | --- |
| Android 0.3.0 | 模板、中文动作库与本机 ZIP 动图、训练历史与编辑、训练统计（周/月/年/全部及同期对比）、个人纪录与单动作曲线、练后小结（男女人体肌肉图）与分享图、月报和年中/年度总结、热身/递减/力竭组与 RPE、置顶动作备注、数据备份与恢复、6 套界面主题、身体数据、休息通知与超级岛 |
| Watch 0.3.0 | 当前组与大字号计划总览、完成和放弃训练、组间倒计时、跟随手机主题的强调色、训练常亮、离线补传；S4、Redmi Watch 6 各一个安装包 |

## 下载和安装

在 [GitHub Releases](https://github.com/fengx1e/gangji/releases) 查看已发布的 APK 与 RPK。手机通过文件管理器安装 APK，也可以用 ADB 执行 `adb install -r <APK>`。手表沿用之前成功的表盘自定义工具安装 RPK，保留小米运动健康中的原绑定。手表按型号安装对应的 RPK：`StrengthVela-<版本>-s4.rpk` 或 `-redmi-watch-6.rpk`，两者包名和签名相同，功能一致。小米手环 9 Pro 已暂停开发，仅 v0.2.8 附带过 Watch 0.2.3 的手环包。Android 0.3.0 配 Watch 0.3.0。组类型、RPE 和备注只保存在手机，跨端协议未变。0.1.x 是早期协议的历史包，使用它时请在两端选对应版本。

动作库随附中文动作名、分类和训练说明。在「我的 → 导入动图 ZIP」选择本地资源包即可补充动图，无需解压。ZIP 里的 GIF 使用稳定动作编号命名，例如 `media/0025.gif`。动图存在 App 持久目录，同包名、同签名覆盖更新后继续可用。卸载、清除应用数据或更换手机后重新导入 ZIP。分发素材包前需确认许可覆盖相应用途。 [第三方素材许可](THIRD_PARTY_NOTICES.md)

## 本地编译

准备 JDK 21、Android SDK 36 / Build Tools 36.0.0、Node.js 24、npm 和 OpenSSL。项目脚本获取小米官方 SDK、编译双包并校验它们使用同一个签名。

~~~powershell
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
.\scripts\build.ps1
.\gradlew.bat :android:testDebugUnitTest :android:lintRelease
Push-Location vela
try { node --test } finally { Pop-Location }
node --test android/src/test/js/stats.test.mjs
~~~

只打手表包时运行 `node scripts/build-watch.mjs [s4|redmi-watch-6]`，产物在 `vela/dist`。S4 页面 `vela/src/pages/index/index.ux` 提供共用脚本，方屏的模板与尺寸在 `vela/targets`：Redmi Watch 6 为 432×514，以屏幕宽度为 `designWidth`。

本地新签名可用于一组新装的双包。覆盖现有安装包时使用与原包一致的测试证书。签名私钥留在本地。

## 小组件与协作

组间倒计时在所有 Android 版本的通知栏可用。Android 16 起，休息通知按原生「实时更新」（Live Update）发出，澎湃 OS 3 会把它显示在超级岛上，无需小米焦点通知授权。收起时左侧为计时图标，右侧为剩余时间（训练进行时每秒刷新），展开后显示「下一组 · 动作全名」、组号重量次数、橙色休息进度条以及 −10 秒、+10 秒、跳过。岛的布局和配色由系统绘制，App 只提供文字、单色图标和强调色。用户可在系统设置关闭杠迹的实时动态，「我的 → 关于杠迹 → 诊断日志」显示当前状态并可直达该设置。 [Android Live Update](https://developer.android.com/develop/ui/views/notifications/live-update)

Codex、Claude 和 Antigravity 各用独立工作树。项目要求、分支和发布规则见 [AGENTS.md](AGENTS.md)。各版本验证范围见 [测试记录](TEST-RESULTS.md)。
