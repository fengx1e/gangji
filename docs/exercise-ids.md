# 来硬的动作编号与升级

## 固定编号

| 对象 | 规则 | 例子 |
| --- | --- | --- |
| 内置动作 | `lyd_` 后接至少四位十进制数，左侧补零 | 杠铃卧推 `lyd_0060` |
| 新建的自定义动作 | `cx_` 后接 32 位小写十六进制字符 | 手机随机生成，Sites 批量写入使用同一次预览的分配结果 |
| 原自定义动作 | 保留 `cx_` 加 8 位十六进制字符 | 旧备份、旧分享计划和自定义媒体继续使用原号 |
| 历史动作 | 原编号、名称及记录元数据保留 | 无可靠对应时只在历史中解析 |

首次迁移冻结 1,072 个编号。对应表在 [exercise-ids.json](../scripts/exercise-ids.json)，键是永久编号，值是上一版总表编号。旧的 700 个英文名、353 个 `gj_` 和 19 个 `ex_` 编号均有直接映射。旧版 1,324 个动作中，318 个有已确认的映射，1,006 个保留在历史表。旧编号全部直接解析，避免跨多代映射取错动作。比如 `ex_0025` 和 `barbell-bench-press` 都指向 `lyd_0060`。

动作更名、换图、改文案、调整排序都保留编号。新动作按下列流程分配。停用时保留登记，不回收空号。不要从排序、动作名、翻译、图片文件名或第三方编号重算。只将明确等价的动作纳入兼容表，禁止根据名称相似度自动合并训练历史。

## 新增内置动作

1. 同步主分支。用 `node scripts/exercise-ids.cjs` 查看下一编号，用 `node scripts/exercise-ids.cjs --reserve` 追加一项。新项的旧编号为 `null`。同时开发时，合并前核对登记表冲突，已发布编号优先。
2. 在 Android 的 `catalog.js` 用新编号填写动作数据和替代关系，在 `gym-catalog.js` 增加器材路线。新动图按新编号命名。已有 R4 包仍按旧文件名装载，双机型使用同一份别名表。若同时有新旧文件优先使用新文件。
3. 按下列顺序生成原生别名表和插件数据，并跑回归测试。同步提交登记表、动作数据、器材信息及生成的源码。成片和用户备份不进 Git。

```powershell
node scripts/generate-starter-plans.cjs
node plugins/gangji-training/scripts/sync-android-assets.cjs
node scripts/generate-starter-plans.cjs --check
node plugins/gangji-training/scripts/sync-android-assets.cjs --check
node --test android/src/test/js/*.test.mjs plugins/gangji-training/test/*.test.cjs
node plugins/gangji-training-sites/scripts/build.mjs
node --test plugins/gangji-training-sites/test/site.test.mjs
```

## 升级顺序和验证

先部署 Sites，再升级手机。备份仍为版本 2，新增 `app.exerciseIds = 1`。通过 Sites 的 `get_sync_status` 核对。未声明时，v1 和旧 v2 手机分别使用自身能识别的动作目录和短自定义编号。旧版客户端不应导入新版专用的自定义动作和分享计划。

手机读取历史时按编号归并，原有重量、次数、计量方式、左右侧、备注和设备媒体不批量改写。Sites 根据每份快照单独合入 `personal.customExercises`，用当前名称、历史名称或编号查找。重用旧名时当前名称优先，同名不同编号需用编号消歧。编辑必须提供已有编号，创建时由目标端分配。自定义动作有部位时按部位统计，无明细肌群权重时不推断肌群。

复验时在模拟备份中创建动作、记一组、改名，再以旧名创建第二项。两项编号应不同。分别按编号查询历史，检查部位组数。检查旧版卧推三种键的历史、置顶备注、模板、收藏和演示。验证未开启训练设置同步的快照时，基础搜索和统计仍可用，设置写入保持关闭。
