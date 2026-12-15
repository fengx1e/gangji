# 来硬的腕上 0.5.0 实验版

本目录独立于正式 Android、Vela 和鸿蒙手机邀请测试版。所有联调请使用模拟记录。新工程默认不含厂商授权、真实应用身份、私钥或发布配置。无真机安装、配对、唤起、后台或耗电验证。

## 先体验

体验包解压后打开 `preview.html`。从源码运行时使用 Node.js 24，在仓库根目录执行 `node wear/prepare.mjs`，再打开 `build/wear/preview.html`。网页内置图标和训练逻辑，单独发送 HTML 即可离线体验。详见 [快速上手](START-HERE.txt)。

默认四块表面显示同一个训练步骤。点「模拟手机联动」后可以用「手机加重 0.5 kg」查看同步效果。每个表面各有一个内存里的模拟手机，切换场景会重置演示。网页没有真实蓝牙连接。

- 独立训练提供 6 个单项动作，每次 3 组。示例初始值只用于验证界面。点重量或次数卡片，再点数字打开键盘，或按加减调整，点完成进入 90 秒休息，可加减 10 秒或跳过。
- 圆表和方表点「取消」进入总览，跑道屏点「总览」。可切换组次、完成或放弃训练，结束前再次确认。腕上保存最近 5 次独立记录，不自动并入手机历史。
- 联动训练由手机发起。沿用 Vela v2 的状态分片、主题、乐观预览和事件格式。以手机会话、版本及休息截止时间为准。表端先本地写入再发送，按队首先后重试，手机持久化后才回执。检测到换会话或冲突会提示未采纳。待同步时请先回到原手机完成确认。
- 本次所有包均为开发样品。训练时申请亮屏，无法保证息屏后继续执行。倒计时由截止时间重算。暂无原厂自动唤起、系统级休息提醒、心率或云端迁移。

## 界面如何保持一致

- 原始界面以 [小米 Vela 页面](../vela/src/pages/index/index.ux) 为准。`layout.mjs` 读取控件尺寸、字号和间距，生成 WebView 的视口样式、ArkUI 的 Layout 数据和轻量表的安全尺寸。控件配色来自 Vela 的 theme.js。
- WebView 和 ArkUI 采用原有 form.js 的四档判定。圆表、宽方表、窄方表的重量和次数卡片并排显示，跑道屏上下排列。Vela 的 wheelRows 生成总览项目，实验版额外提供「切换组次」。腕上独立模式和联动模式共用记组、编辑、键盘、休息和结束确认界面。入口、底部状态与记录去向随模式变化。
- 轻量表 HML、BlueOS 和 Glyphix 默认用能放入圆形安全区的布局，总览可点上下项切换焦点。WebView 休息进度沿屏幕边缘绘制，ArkUI 圆表用进度环，其他原生布局用进度条。字体、表冠滚动和常亮效果要在具体设备上复核。

## 覆盖情况

| 目标 | 产物或代码 | 真机前的缺口 |
| --- | --- | --- |
| 华为 WATCH 5 等全智能表 | `build/wear/watch`，Stage ArkUI，wearable HAP | 需设备支持、表端签名和 Wear Engine 服务。表上不能使用手机侧设备枚举，双向收发还需核实表侧目标标识 |
| 华为 GT 5/6、FIT 4 等轻量表 | `build/wear/lite`，FA JS，liteWearable HAP，包含轻量二进制 | 逐型号核查应用安装、签名和调测助手。联动需官方 JS SDK 和对端身份 |
| 纯血鸿蒙手机 | `build/wear/probe`，独立 Stage 手机 HAP | 只提供一项模拟训练。默认离线，需签名、服务权限和对端身份才能联动。0.1.1 邀请测试版保持原样 |
| OPPO Watch X/X2、小米 Watch 5 等全智能表 | Android 通用腕上 APK，配套安卓手机 APK | 目标系统须允许安装标准 APK，提供可用 WebView 和经典蓝牙 RFCOMM。国行型号和固件均待验证 |
| vivo WATCH 3、WATCH 5 候选 | `build/wear/vivo/src`，BlueOS UX 源码和 BlueXLink 表端接口 | 待 BlueOS Studio 编译和目标表测试，缺授权的手机 SDK。未生成可安装包 |
| OPPO Watch S 等轻量表候选 | `build/wear/glyphix`，Glyphix 通用表型实验包 | 通用目标不代表厂商系统或商店兼容，尚无 OPPO 专用签名、安装和联动依据 |
| 荣耀 Watch 4、GS 3/4 等候选 | 安卓侧 Wear Kit 设备列表、收发和注销代码，已编译 | 需核实表端 SDK、安装入口及授权，没有荣耀表端安装包 |
| 小米 Vela 半智能表与手环 | 继续使用仓库原有 RPK 和 XMS | 沿用原包名和签名，本次未重新打包 |

超窄屏只在网页检查过效果。标准轻量表页按 466 设计宽度缩放，不能据此推断普通手环支持第三方应用。所有候选机型仅用于制定测试计划。

## Android 双端

需要 JDK 21、Android SDK 36、Build Tools 36.0.0 和 Node.js 24。项目正式构建仍按根目录说明走 `scripts/build.ps1`。以下命令仅生成独立实验工程，不需要 XMS。

```powershell
node wear/prepare.mjs
.\gradlew.bat -p wear/android :phone:assembleDebug :watch:assembleDebug :phone:lintDebug :watch:lintDebug
```

APK 在 `wear/android/{watch,phone}/build/outputs/apk/debug/`。两端 minSdk 26，使用本机 Android debug 签名。应用 ID 分别为 `com.strengthvela.wrist` 和 `com.strengthvela.gangjilab`。生成器复制安卓手机训练、存储和 UI 源码，替换通信类、入口和 Provider 标识，保留手机的事务与去重逻辑。不会读写已安装正式版的记录。

1. 仅在厂商允许安装开发包的设备上安装。打开表端「来硬的腕上」，可先独立使用。没有目标手表时，可用支持条件的第二部安卓手机扮演表端。
2. 联动时使用系统中已经配对、双方均能看到的测试设备。表端点「连接手机」，授权并选手机。30 秒内打开手机「来硬的联调」，点「连接手表」并选表。只体验手机界面可点「本机试用」。双方须核对所选设备。看不到设备就停止，保留原配对。
3. 在手机开始模拟训练，双向修改，核对重量、次数和倒计时。中断后点表端顶部重新监听，手机运行期间尝试重连。没有待同步事件时可在「总览」点「断开联动」。
4. 测试传输使用已配对设备的认证 RFCOMM，配对只认证设备，无法验证对端应用身份。仅限可信测试设备与模拟记录，不导入用户备份，不启用云同步。正式发布前需完善应用身份校验、授权和后台策略。

## 华为三个独立工程

先运行生成器，在 DevEco Studio 分别打开各工程根目录。生成文件会被覆盖，请将调试签名配置放在独立副本。默认以 SDK 5.0.0 (12) 为编译兼容目标。使用本机 DevEco Studio 26.0.1.450 的 ohpm 和 Hvigor 验证，三个工程均为未签名调试构建。在每个工程内可执行

```powershell
ohpm install
hvigorw --mode module -p product=default -p module=entry@default -p buildMode=debug assembleHap --no-daemon
```

产物位于 `entry/build/default/outputs/default/entry-default-unsigned.hap`。只用于检查和后续签名。取得与设备和各自包名匹配的应用身份及调试权限后再使用官方部署流程。不要使用手机邀请测试版的发布签名覆盖任一工程。

- 手机联调包名 `com.strengthvela.gangjiprobe`。默认演示卧推，可从手机加重或另开样例。选表时枚举已连接设备，检查 P2P 能力，手动选择后注册监听。模拟训练和最后一条回执写同一个文件，页面隐藏即注销。仅支持一台测试表。手机联调项目使用 `GANGJI_WATCH_APP_ID` 和 `GANGJI_WATCH_BUNDLE`（默认 `com.strengthvela.gangjiwatch`）作为对端信息。
- 全智能表包名 `com.strengthvela.gangjiwatch`。对端信息由 `GANGJI_PHONE_BUNDLE`、`GANGJI_HARMONY_APP_ID` 和 `GANGJI_WEAR_PEER_ID` 提供。联调手机需明确指定上面的 probe 包名。表侧目标设备标识的来源与有效期仍须在厂商测试环境确认。未配置时关闭连接入口。
- 轻量表包名 `com.strengthvela.gangjilite`。设置 `GANGJI_WEAR_JS` 指向有权使用的官方 wearengine.js，并提供 `GANGJI_PHONE_BUNDLE` 与 64 位十六进制 `GANGJI_PHONE_SHA256` 才会生成 JS 联动版。默认 HAP 不含此 SDK。需单独验证不同系统的对端身份格式与载荷。
- 这些环境变量仅供本地构建实验，生成器会将对端标识写入对应工程。使用干净的生成目录隔离不同身份。请勿提交或共享带有真实配置、第三方 SDK 或设备标识的生成工程。

参考 [Wear Engine ArkTS API](https://developer.huawei.com/consumer/cn/doc/harmonyos-references/wearengine_api/) 和 [轻量表 SDK](https://developer.huawei.com/consumer/cn/doc/connectivity-Guides/integrating-fitnesstwatch-sdk-0000001052859174)。

## 其余厂商

- [BlueOS Studio 起步](https://developers-watch.vivo.com.cn/reference/quickstart/quick-start)中创建空白手表项目，在副本中使用生成的 `vivo/src`，保留 IDE 提供的构建依赖。按 [manifest](https://developers-watch.vivo.com.cn/reference/configuration/manifest) 声明功能。配置手机包名及证书指纹后生成 [BlueXLink](https://developers-watch.vivo.com.cn/api/connect/interconnect/) 适配器。未取得手机 SDK 及授权前以独立训练为测试范围。
- [Glyphix CLI](https://docs.xfaith-tech.com/glyphix/docs/tutorials/glyphix.js/) 0.11.0 可在生成的 glyphix 目录执行 `gx build -d generic-watch-466x466 -f`。另测了 360x360 和 368x448。产物只代表通用目标编译通过，未经 [OPPO](https://open.oppomobile.com/new/introduction?page_name=wearabledevice) 机型认证。
- 设置 ANDROID_HOME，运行 `./wear/check-vendors.ps1`，脚本从官方 Maven 仓库获取并验证 SHA-256，使用华为 Wear Engine 5.0.2.306 和 [荣耀 Wear Kit](https://developer.honor.com/cn/docs/11006/guides/code-guide/p2p) 1.0.0.304 编译两套安卓侧适配器。它们在 `build/vendors`，未装入蓝牙 APK。实际接入仍需授权流程、完整运行依赖与对端应用。当前 BlueOS 与荣耀没有纯血鸿蒙手机桥接实现。

## 验证边界

```powershell
node wear/prepare.mjs
node --test wear/test/*.test.mjs
node wear/test/roundtrip.mjs
node wear/test/screens.cjs
```

第二项测试控制器、存储故障、回执、乱序分片、重启、换会话、厂商接口模拟和鸿蒙手机样例。第三项需要 Gradle 缓存中的 android-json，由原安卓单测获取，通过本地 JVM 调用原版 Workout 和 Wire，未接入蓝牙或手机数据库。最后一项需要本机 Chrome 以及可被 Node 找到的 Playwright，生成 `build/wear/preview.png`。以上均不代表真机或厂商模拟器通过。

真机验收顺序为双向编辑、自动唤起能力、锁屏及亮屏恢复、蓝牙重连、重复确认与结束保存。需先确认目标设备，避免改动原配对和真实记录。
