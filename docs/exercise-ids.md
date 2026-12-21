# 来硬的动作编号与升级

## 固定编号

| 对象 | 规则 | 例子 |
| --- | --- | --- |
| 内置动作 | `lyd_` 后接至少四位十进制数，左侧补零 | 杠铃卧推 `lyd_0060` |
| 新建的自定义动作 | `lyd_c_` 后接 32 位小写十六进制字符 | 手机随机生成，Sites 批量写入使用同一次预览的分配结果 |
| 原自定义动作 | 通过本地转换工具变更编号 | 旧长号保留后缀，短号按原编号稳定转换，名称不参与分配 |

手机、鸿蒙、动图、只读插件和 Sites 共用一份现行动作目录。[编号登记表](../scripts/exercise-ids.json) 的值一律为空，永久保留已分配的键。更名、换图、调整排序或停用都不回收编号。首次分配 1,072 项。内置编号和用户自定义编号分开分配，不能根据名称相似度归并训练历史。

## 现有数据的来源

[逐项核对记录](exercise-sources.csv) 将现行编号、名称与项目交接记录对应。通过迁移前的内部编号精确核对 1,066 项，其余 6 项对照提交 51b5591 前后的活动和历史目录确认。该记录不参与运行或构建。

| 来源 | 数量 | 核对结果 |
| --- | ---: | --- |
| MoveKit | 696 | 有结构化字段来源。交接记录将 399 项说明标为自写，297 项标为净室重写。保留 CC BY 4.0 署名 |
| exercises-dataset | 17 | 交接记录标为改名，说明由原数据集改写。保留 MIT 许可 |
| 项目自制 | 353 | 交接记录标为项目自制 |
| 项目新增 | 4 | 该次提交新增坐地下拉、两项下斜凳动作和 V 字深蹲 |
| 旧库恢复改编 | 2 | 交替高位下拉和奥蒂斯起身从历史目录恢复后修改，保留原数据集署名 |

来源列反映目录的历史来源。部分名称和分类随后改过，说明来源记录不代表逐句鉴权。动图由项目渲染，人体基础资产、器材照片和统计人体图另见[第三方清单](../THIRD_PARTY_NOTICES.md)。

## 新增内置动作

1. 同步主分支。用 `node scripts/exercise-ids.cjs` 查看下一编号，用 `node scripts/exercise-ids.cjs --reserve` 追加一项。同时开发时，合并前核对登记表冲突，已发布编号优先。
2. 在 Android 的 `catalog.js` 用新编号填写动作数据和替代关系，在 `gym-catalog.js` 增加器材路线。新动图按新编号命名。同步登记来源。主版使用 motions/lyd_0060.webp 这样的路径。备选放在 pin 或 plate 子目录，索引及机型清单都使用相同编号。两个平台打包时检查索引。
3. 按下列顺序生成原生计划和插件数据，并跑回归测试。同步提交登记表、动作数据、器材信息及生成的源码。成片和用户备份不进 Git。

```powershell
node scripts/generate-starter-plans.cjs
node plugins/gangji-training/scripts/sync-android-assets.cjs
node scripts/generate-starter-plans.cjs --check
node plugins/gangji-training/scripts/sync-android-assets.cjs --check
node --test android/src/test/js/*.test.mjs plugins/gangji-training/test/*.test.cjs
node plugins/gangji-training-sites/scripts/build.mjs
node --test plugins/gangji-training-sites/test/site.test.mjs
```

## 一次性迁移

保留最新完整原件。历史快照中可能混用多代编号，不能只看版本号。私有转换表留在本地，独立转换工具只使用人工核对过的对应项，未识别的编号、偏好冲突和已存在的输出都会让转换停止。

```powershell
python -I -X utf8 scripts/convert-exercise-backup.py $source $freshCopy $reviewedIds plugins/gangji-training/server/vendor/catalog.json
```

转换表的 ids 字段把来源编号指向现行编号。没有可靠对应项时，分配独立自定义编号，在 custom 数组提供 k、n、p、e。训练和计划中的 key、alternate、名称、备注与动作偏好一起更新。组数据与计重快照保留。确认训练次数、组数、计划、备注和个人资料后再恢复。照片和本地媒体不在 JSON 中，按旧编号保存的本地演示需要重新关联。

手机覆盖安装不会重写设备数据库。已存在的训练按会话去重，直接合并同一批会话无法更新原记录。先在独立的空数据环境验收新版备份，保留原设备数据及原备份。旧快照含旧编号的训练或计划时，必须离线转换后再导入和同步。先处理未完成的云端编辑，再切换两端。新版快照仍用版本 2，app.exerciseIds 为 2。Sites 上传遇到混合旧编号会返回 422 migration_required，原快照保留。

自定义动作的现名、历史名称和编号均可用于查询。同名不同编号按编号区分。按自定义定义统计部位，没有肌群权重时不推断肌群。验证时使用构造数据，覆盖改名、旧名复用、不同计重方式和机型切换。
