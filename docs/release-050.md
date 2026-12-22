# 来硬的 0.5.0 测试包

> 本文记录 0.5.0 的行为。0.5.1 起，内置动作只读取新总表对应的 WebP，安卓升级时自动清理旧编号 GIF。

| 设备 | 版本号和构建号 | 本次交付 |
| --- | --- | --- |
| Android 手机 | 0.5.0 (25) | 原签名 APK，默认连接小米 |
| 小米 Vela | 0.5.0 (17) | 同签名通用 RPK，支持独立训练和缓存模板 |
| Android 手表 | 0.5.0 (5) | 同签名实验 APK，需系统 WebView 和经典蓝牙，见[首次连接](../wear/START-HERE.txt) |
| HarmonyOS 手机 | 0.5.0 (4) | 未签名 HAP 和 DevEco 工程，需自行配置签名，手机离线使用 |

请先备份训练数据。华为、vivo、Glyphix 和荣耀原型单独保留，手机包未集成这些厂商的专用服务。手表包保留腕上训练功能，动图库随手机包提供。

## 动作快照

手机全量测试包使用 2026-12-15 的 1,068 个 360 像素动画 WebP。631 项通过本次快照的复核条件，另有 437 项仍需校对，均已包含。请勿将预览中的画面作为动作规范。个人导入的 GIF 和自定义动作媒体继续优先显示。

构建产物与动图快照留在本地。源代码仓库不包含这些预览动图。可用 PowerShell 按如下步骤对本地素材生成快照，或将现有动作快照 ZIP 解压到同一目录，省略第一条命令。

```powershell
node scripts/stage-motions.mjs <动作渲染根目录> build/frozen050
$env:LAIYINGDE_MOTION_ASSETS = (Resolve-Path build/frozen050/assets).Path
./scripts/build.ps1
node wear/prepare.mjs
./gradlew.bat -PandroidWatch :wrist:assembleRelease
./gradlew.bat -p harmony/core webCore
node harmony/prepare.mjs --project
```

使用新输出目录，确认清单中 missing 为空。安卓沿用本机已配置的签名。将生成的 `build/LaiYingDe-DevEco.zip` 解压后用 DevEco Studio 打开工程，按测试设备配置签名。生成的单文件浏览器演示不打入动图。无需动图时在新终端中不设置该环境变量即可构建。

安装本机 Chrome 和 Playwright 后，使用以下命令检查两个手机包的动图哈希并模拟离线打开列表和详情。

```powershell
node scripts/test-motions.cjs build/frozen050/manifest.json <手机APK> <手机HAP>
```
