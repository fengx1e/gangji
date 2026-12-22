# 来硬的 · 原生鸿蒙手机工程与联动预览

目标为 HarmonyOS 5.0（API 12）起的手机。采用 Stage、ArkTS、ArkWeb 和应用私有文件，直接加载打包的本地页面，不运行 APK。演示只使用模拟数据，请勿把它当作真实训练的唯一副本。

## 在手机上试用

用 DevEco Studio 打开解压后的 `LaiYingDe-DevEco.zip` 根目录，里面已包含手机资源，无需再准备 Android 工程。只连接目标手机并开启 USB 调试，在 File → Project Structure → Project → Signing Configs 中使用自己的华为开发者账号[自动签名](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/ide-signing-auto/)，然后选中 entry 和目标手机运行。未签名的 HAP 不能直接安装。鸿蒙手机应用在开发者中心登记的包名为 `com.strengthvela.laiyingde`。Android 和 Vela 继续使用 `com.strengthvela.training`。此前沿用旧包名的鸿蒙本地构建与新包使用独立数据目录，无法直接覆盖迁移。请保留原应用与数据。

建议先用测试数据验证以下流程。

1. 在「训练」选择预设模板，或从安卓版复制计划，在「粘贴导入」手动粘贴整段计划码。检查预览后确认，导入生成新模板。已有同编号的自定义动作保留本地版本。
2. 点重量改成 52.5 kg、次数改成 8，完成第一组。在休息中返回桌面再进应用，核对已完成组和剩余秒数。跳过休息，结束并保存，检查小结和历史。
3. 新开空白训练后放弃，历史应无新增。试用「我的」里的体重记录、主题和「关于来硬的」里的本次读写状态。日志只在内存里保留最近 20 条。
4. 关闭应用后重进，确认模板、历史、主题、身体记录仍在。不要卸载或清除数据来模拟重启。

## 定向邀请测试

使用独立工程和对应包名的发布证书、发布 Profile 构建 release APP。调试签名的 HAP 仅供调试。签名配置、私钥及证书均留在本机，上传前检查 `pack.info`、签名和版本号。更新沿用已登记的应用，按后台规则递增版本号。选择指定外部测试群组，核对名单后再提交。勿启用可转发的公开链接。

## 训练通知（0.1.1）

首次主动开始训练时，若系统尚未允许通知，应用会请求授权。拒绝授权不影响训练和保存。允许后，可下拉通知中心核对「来硬的 · 训练中」的组数。休息时显示手机记录的截止时刻，调整或跳过后更新同一条通知。点开通知返回应用，通知保留。保存或放弃后撤销。手动划掉后，本次运行中同一场训练的进度更新不再重新发出通知。重新启动应用会根据本地训练记录恢复或清理通知。

[普通通知](https://developer.huawei.com/consumer/cn/doc/HarmonyOS-references/js-apis-inner-notification-notificationrequest/)不能强制禁止移除，也没有系统秒级倒计时。系统暂停进程期间，到点后的文字刷新可能推迟。通知中的绝对时刻仍可供参考。最后一次更新 24 小时后自动清理。没有使用虚假长时任务、实况窗权益或云推送。需真机验证首次授权、手动清除、锁屏刷新、回到应用、拒绝授权和训练结束撤销。

## 从源码构建与体验

在仓库根目录使用 JDK 21、Gradle Wrapper 和 Node.js 24。首次构建需从 Maven Central 取得 TeaVM 和 android-json。此独立构建不依赖 Android SDK、小米 SDK 或签名。

~~~powershell
.\gradlew.bat -p harmony/core webCore
node harmony/prepare.mjs --project --demo
node --test harmony/test/host.test.mjs
~~~

用 Chrome 或 Edge 可打开独立手机版预览 `build/LaiYingDe-Phone.html`，或打开生成的 `build/LaiYingDe-Demo.html`。点击手机模板中的「开始」或表上的「开始体验」。在表上点重量、次数进行调整，点「完成组」进入休息。切换表款不会丢失当前组。在手机点「结束」保存，或滚到训练页底部放弃。数据保存在当前浏览器本地，移动文件或清除存储可能影响恢复。演示文件内含许可文本，无需服务器。

在「我的 → 关于 → 帮助与反馈」或内置动作详情中检查[反馈入口](../docs/feedback.md)。ArkWeb 继续阻止网络访问，确认后通过系统打开指定链接。

可选的页面回归需要 Playwright 和 Chrome，分别执行 `node harmony/test/demo.cjs` 和 `node harmony/test/feedback.cjs`。它用临时浏览器环境在 `build/` 输出圆表和方表截图，另以模拟文件桥测试手机资源的加载和刷新恢复。

`--project` 按清单打包独立工程到 `build/LaiYingDe-DevEco.zip`，从未配置个人签名的源码生成。只准备手机工程时省略 `--demo`。运行前两条命令后在 DevEco Studio 中打开本目录，配置 HarmonyOS SDK 和个人调试签名，选择手机目标。更新 Android 前端、Java 规则或图标后重新生成。不要提交 IDE 写入的签名信息。原有 Android、Vela 签名与绑定不变。

已用 Windows Command Line Tools 6.1.1.280（SDK 6.1.1.125，Hvigor 6.24.2）从解压的独立工程编译 debug HAP。配置好[命令行工具](https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/ide-commandline-get/)后，在解压目录执行以下命令。未配置本地调试签名时会提示缺少 signingConfig，生成 `entry/build/default/outputs/default/entry-default-unsigned.hap`。

~~~powershell
ohpm.bat install
hvigorw.bat --mode module -p product=default -p module=entry@default -p buildMode=debug assembleHap --no-daemon
~~~

可在仓库根目录用 `node harmony/test/demo.cjs <HAP路径>` 核对内置的包名、设备类型、最低 API、权限和 ArkTS 字节码，并在 Chrome 中从包内直接读取页面资源执行用例。需要系统 tar、上面生成的两份浏览器演示文件和 Playwright。文件接口由测试模拟。**未完成签名、鸿蒙模拟器或真机验收**。还需核验 ArkWeb 本地资源与 JS 代理、输入法和安全区、返回手势、熄屏恢复、覆盖安装和进程回收后的文件恢复。

## 复用边界

| 层次 | 共用源码 | 鸿蒙新增部分 |
|---|---|---|
| 手机界面 | 从 [phone.html](../android/src/main/assets/phone.html) 枚举 13 个 JS、CSS 文件。训练编辑、动作库、统计、历史、小结、人体图和主题沿用原页面 | [prepare.mjs](prepare.mjs) 生成本地资源并注入适配器。只带代码、图标和许可，排除用户文件、外部动图 |
| 训练与校验 | [Android Java 包](../android/src/main/java/com/strengthvela/training) 内的 Workout、Templates、Wire、BodyRecords、CustomExercises、StarterPlans | [独立构建](core/build.gradle) 将这六个不依赖安卓系统的类通过 TeaVM 0.14.1 编译为 JS。[PhoneCore](core/src/com/strengthvela/training/PhoneCore.java) 提供 JSON 入口 |
| 状态与存储 | 沿用 Strength.ready、send、strengthUpdate 和 strengthBack。手机持有权威状态，重量单位 0.1 kg，休息使用毫秒截止时间 | [host.js](web/host.js) 在副本上处理命令，提交成功后才发布。[Index.ets](entry/src/main/ets/pages/Index.ets) 暴露固定路径的读取与提交，写临时文件并核对完整内容后替换。桌面演示使用独立 localStorage |
| 表型实验 | [Vela 分类函数、事件生成与主题](../vela/src/common) 和 Workout.wire() | [watch.js](preview/watch.js) 按屏幕比例切换圆形与矩形。浏览器内直接传递事件，手机工程拒绝演示事件，不打入表型面板 |

Android 将三套预设抽到 StarterPlans，共享页面为鸿蒙和演示隐藏特定系统入口，增加手动粘贴计划的分支。Android 数据库、备份格式和 v2 通信不变。鸿蒙测试版使用独立 schema 1 快照，不能直接覆盖 Android 备份。

## 当前限制

- 当前整份序列化快照并同步写文件。正式版应先测试千次训练的负载，按会话分行存储历史，将保存与结束训练置于同一事务。后台通知不能依赖网页持续运行。
- 未接入后台到点响铃、实况窗、媒体与照片、备份迁移、系统分享、自动读取剪贴板、云同步或实际手表通信。原生层将来需处理消息回执、重复投递和离线恢复。
- 五个选项对应两种几何形态，按比例缩放。圆形 466 × 466 参考 [华为 WATCH 5](https://consumer.huawei.com/cn/wearables/watch-5/specs/)、[GT 5](https://consumer.huawei.com/sg/wearables/watch-gt5/specs/)、[vivo WATCH 3](https://www.vivo.com.cn/vivo/param/vivowatch3) 和 [WATCH 5](https://www.vivo.com.cn/vivo/param/vivowatch5)。竖向矩形 408 × 480 参考 [FIT 4](https://consumer.huawei.com/cn/wearables/watch-fit4/specs/)。演示不验证原生安装、蓝牙、锁屏、振动、功耗或 vivo 与鸿蒙的连接能力。
- 官方参考包括 [Web 组件](https://developer.huawei.com/consumer/cn/doc/harmonyOS-references/arkts-basic-components-web/)、[JS 代理](https://developer.huawei.com/consumer/cn/doc/harmonyos-references/arkts-basic-components-web-attributes/) 和 [文件接口](https://developer.huawei.com/consumer/cn/doc/HarmonyOS-references/js-apis-file-fs/)。
- 核心依赖 TeaVM 与 Android Open Source Project 的 android-json，按 [Apache 2.0](web/Apache-2.0.txt) 附带许可。其他资料见[项目声明](../THIRD_PARTY_NOTICES.md)与 [assets/licenses](../android/src/main/assets/licenses)。
