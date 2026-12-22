# 来硬的腕上 0.6.3 · 安卓实验版

配套手机端就是本仓库的 Android 应用 `com.laiyingde.training`。小米 XMS 仍是默认连接。手机「我的 → 关于来硬的」可临时选择已配对的安卓表，也可手动切回小米。无需另装联调版手机应用。表端 `com.laiyingde.wrist` 为标准安卓 APK。

[小米 Watch 5 / 6 手机无线安装教程](https://fengx1e.github.io/laiyingde/install.html#android-watch) · [安装与首次连接](START-HERE.txt) · 目标设备须支持 APK 安装、WebView 及经典蓝牙 RFCOMM。无真机适配承诺。其他厂商原生工程独立保留在 `codex/vendors-050`，未纳入此版。

## 免设备体验

从仓库根目录用 Node.js 24 运行 `node wear/prepare.mjs`，打开 `build/wear/preview.html`。选择「模拟手机联动」即可体验手机加重、表端编辑和结束训练。模拟状态保存在页面内存，切换场景即清空。独立网页可离线打开。APK 使用原生蓝牙桥接，不打入模拟手机。

- WebView 布局尺寸取自 [Vela 页面](../vela/src/pages/index/index.ux)，沿用原有表型判定、主题、总览与 v2 训练协议。圆表、宽方表、窄方表采用并排卡片，跑道屏上下排列。
- 联动时由手机发起训练并持久化。手表先写本地队列，再按顺序重发并等待匹配的回执。重复消息、旧会话、冲突及休息截止时间仍由手机处理。手表不再发起独立训练，不再展示本机历史。升级时旧记录在单独的本地偏好文件中备份，后续不载入联动页面。
- `WatchLink` 同一时间只向一个通道发布。安卓表模式暂停 XMS 轮询并忽略其回调。安卓表选择仅保留在当前进程内，旧连接回调在切换后作废。只有收到 v2 hello 才向所选设备发送训练，安卓表渠道只接受 hello 和 event。
- 手机上的入口需要明确确认。两端使用已配对设备的认证 RFCOMM，不扫描或更改配对。蓝牙仅认证设备，对端应用身份缺少额外验证。只在可信设备上使用模拟记录，不使用已有真实训练做联调。当前不支持自动唤起安卓表。

## 构建和验签

按根目录说明配置 JDK 21、Android SDK 36、Build Tools 36.0.0、Node.js 24，沿用已有手机工程的签名与 XMS SDK。新环境先按项目说明执行 `scripts/build.ps1`，已有正式安装的项目请保留与原版本相同的本地签名。不要把密钥放进共享包。

```powershell
.\gradlew.bat -PandroidWatch :android:assembleRelease :wrist:assembleRelease :android:lintRelease :wrist:lintRelease
.\wear\verify-apks.ps1 -ExpectedSha256 <原有手机证书的64位SHA256>
```

`-PandroidWatch` 额外启用表端构建，自动生成页面，表端 release 继承手机签名。普通手机构建不依赖 Node.js。校验脚本要求两个 APK 均通过验签，且证书匹配预期、包名正确、包含入口、蓝牙权限和页面资产。输出路径如下。

- `android/build/outputs/apk/release/android-release.apk`
- `wear/android/watch/build/outputs/apk/release/wrist-release.apk`

## 验证

```powershell
node --test wear/test/*.test.mjs
node wear/test/roundtrip.mjs
node wear/test/screens.cjs
node wear/test/apks.cjs
```

第一项验证控制器、队列、断线恢复和网页联动样例。第二项用 JVM 的 Workout、Wire 和双端长度前缀编解码测试大包分片。第三项在本地 Chrome 点测四种屏幕。第四项从实际 APK 中提取腕上页面，检查手机页面入口及两端编解码器一致性，使用发布构建的 Java 类完成七轮训练交互。需先构建两个 APK。测试依赖安卓单测缓存的 android-json，后两项还需 Playwright 和 Chrome。

桌面测试使用模拟桥接及内存字节流，未测真实系统 WebView、蓝牙权限、设备互选、息屏、蓝牙重连和功耗。请先核对目标设备和备份，再按上述指南验证。
