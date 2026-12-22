# 官网安装包发布

在 [GitHub Releases](https://github.com/fengx1e/laiyingde/releases) 创建草稿，上传文件并发布为最新正式版。标签使用 vX.Y.Z，每个包的文件名包含该端的真实版本号。

- 手机包用 LaiYingDe-Android-X.Y.Z.apk
- 小米手表通用包用 LaiYingDe-Vela-X.Y.Z.rpk
- 安卓智能表包（可选）用 LaiYingDe-Android-Watch-X.Y.Z.apk

手机包不要加 `-b<构建号>` 之类的后缀。应用内更新只认 `LaiYingDe-Android-X.Y.Z.apk`，同步工作流遇到带后缀的手机包会直接报错。同一版本需要重新打包时，递增版本号发新版本。0.6.1 的 `-b33.apk` 是唯一保留的例外。

手机和 Vela 包必传，各端版本号可以不同。每种只上传一个，保留其他平台附件不影响同步。发版前仍需完成签名及兼容性检查。流程校验的是 GitHub 提供的文件 SHA-256，不负责构建和签名。

如果本次没有安卓智能表 APK，官网会保留上次验证通过的智能表版本、下载主备链接、大小和 SHA-256。之后在最新正式版补传该包，等定时任务运行或手动运行同步工作流即可更新。

[同步工作流](https://github.com/fengx1e/laiyingde/actions/workflows/sync-downloads.yml) 读取最新正式版，忽略草稿和预发布。它在 [CNB](https://cnb.cool/laiyingde/downloads/-/releases) 创建同名版本，补齐缺失的附件，匿名回读本次同步的文件并逐个核对大小与 SHA-256。已有同名附件不会被覆盖。校验成功后，它只修改 gh-pages 分支 index.html 的下载链接、各端版本、大小和校验值，重新构建并核对[线上页面](https://fengx1e.github.io/laiyingde/)。旧版迁移说明与功能文案仍由维护者编辑。

## 排查

- 若上传较晚或使用 GitHub Actions 内置令牌发版，工作流可能没有立即运行。每天北京时间 08:23、20:23 定时补查最新正式版。也可在 Actions 里选择 Run workflow，在 main 上立即重试。
- 文件缺失或有多个候选时，检查最新正式版的文件名。若同名附件内容不同，请发新版本。CNB 上传中断后重试会跳过已存在的附件，并再次核验。
- 若鉴权失败，在 CNB 新建仅限 laiyingde/downloads 仓库、仅有 repo-release:rw 权限的访问令牌，替换 GitHub 仓库 Actions Secret CNB_RELEASE_TOKEN。不要将令牌提交到 Git。
- 若官网布局调整，请保留 data-file、data-fallback、data-version、data-size 和 data-sha256 标记。每个字段的出现次数会在上传前校验。Pages 继续使用 gh-pages 分支根目录。
- 测试命令为 python3 scripts/test_sync_release.py，测试不会上传或修改线上文件。
