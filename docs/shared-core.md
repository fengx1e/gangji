# 训练核心和多端兼容

Android 和鸿蒙使用同一套 Workout、PlanSet、Templates、StarterPlans、Wire 及手机页面。修改纯 Java 核心时同时检查 harmony/core/build.gradle 的源码范围。鸿蒙通过 TeaVM 编译核心，系统能力和持久化仍由各自平台提供。应用版本号、手表协议、备份、计划分享分别演进。

## 写入和刷新

- 手机负责提交训练状态。Training 使用副本执行命令。SQLite 事务同时保存状态、手表回执、归档与可选的计划更新，提交成功后再发布给界面和手表。
- Android 每个 WebView 有一个 PhoneFrames。首次加载、回到前台、归档、同步写入和用户资料修改走完整 strengthUpdate。普通勾组或改重量只传当前训练，连接和诊断变化通过 strengthPatch 更新。保持 Workout 提交时替换实例，避免原地修改导致漏发。
- 训练进行中，页面按历史数组引用、会话、名称和开始时间复用 comparisonBase。修改历史后必须发送新的历史数组。首次读取和全量刷新仍读取全部历史。后续按实际设备耗时决定是否增加月份分页或 SQLite 派生索引。
- 鸿蒙预览继续支持全量快照。Android 的部分更新无需鸿蒙端同步切换。浏览器预览不能替代真机锁屏和断连测试。

## 动作、模板与协议

- 原始编号保存在训练和备份里。统计按已知映射查询，未映射的停用动作仍可查。计量口径读当时的快照，禁止套用现在的动作默认值重算旧数据。新预置计划由总表生成，更新不会重写用户已保存的模板。
- 活动组仍为四整数。PlanSet 处理模板行与训练标记的互转。按侧分开的行各贡献 0.5 个肌群折算组，原始行数照实保留。左右数值不同或只有一侧时，不自动合并未完成的组。计划含左右标记时使用新版分享码，旧版应用不能导入此类新码。
- Wire v2 逐组行长度不变。可选 restHints 按行号记录 L、R，后缀 D 表示递减组。下一组是递减组，或同一动作左侧后紧接右侧时跳过休息。新手表遇到旧手机时缺少提示，沿用原来的预览。旧表忽略新字段，离线阶段仍可能提前显示休息，重连由手机纠正。要获得一致的离线体验应同时更新 APK 和 RPK。
- 备份 v1 与 v2 的读写约定见 [cloud-sync](cloud-sync.md)。插件服务端先更新，再向用户分发生成 v2 的手机包。插件源码和托管站点分开部署。旧版 v1 动作目录单独保留，确保 v1 手机收到它认识的动作键。

## 修改后的验证

在仓库根目录执行。动作总表或统计规则更新后，先运行两个生成脚本（去掉 --check）并审阅差异。核心测试仅使用合成数据。`node scripts/test-all.mjs --all` 会依次运行下面全部命令和两条浏览器回归，并汇总失败项；下面保留各条命令，便于单独重跑。

~~~powershell
node scripts/generate-starter-plans.cjs --check
node plugins/laiyingde-training/scripts/sync-android-assets.cjs --check
.\gradlew.bat :android:testDebugUnitTest :android:lintRelease
.\gradlew.bat -p harmony/core webCore
node harmony/prepare.mjs --demo
node plugins/laiyingde-training-sites/scripts/build.mjs
node --test android/src/test/js/*.test.mjs harmony/test/host.test.mjs plugins/laiyingde-training/test/plugin.test.cjs plugins/laiyingde-training-sites/test/site.test.mjs
Push-Location vela
node --test
Pop-Location
~~~

已安装本机 Chrome 且 Node 可以解析 playwright 时，使用以下两条浏览器回归。第一条用 2,000 条模拟历史检查上次表现、键盘保持、过期消息及缓存。第二条覆盖鸿蒙手机页面和五种手表预览。

~~~powershell
node android/src/test/js/phone-bridge.cjs
node harmony/test/demo.cjs
~~~

发版前另测旧安装覆盖、新旧表搭配、离线换侧、锁屏、蓝牙重连、手表结束并在手机更新模板、私有站点 v1/v2 上传与撤销。先保留旧版备份和原签名。未经设备确认不覆盖用户安装。
