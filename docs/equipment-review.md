# 我的健身房 · 器材结构复核

手机目录有 **94 项器材**，其中 3 项为两用机，共 97 个功能代码。25 项可对比挂片和插片款。125 个器械场景和两种配重特写进入客户端。另有 4 个备用场景，共 131 份可编辑的 Blender 文件。每份有两个视角。34 项另附同类器材的许可实拍，照片的作者、原始文件、许可版本和处理方式见[逐图清单](../android/src/main/assets/licenses/gear-photos.txt)。

## 如何对照

在「我的 → 我的健身房 → 编辑」中，点缩略图勾选器材，点图下方的文字进入详情。在详情中点「换个角度」或横扫图片切换机位。点图进入大图，再点局部放大并拖动。两用机默认勾选两个功能，顶部切换示意，下方可选择只登记一项。展开「对应动作」可查看当前档位、配重对应的总表条目及其他所需器材。支持多款的器械可以先切换图片观察，再单独登记「挂片式」「插片式」「两种都有」或「不区分」。只切换图片不会改动场地。点「只看实拍」可按照片筛选，详情中可展开署名。

## 总表对照

- [功能索引](../android/src/main/assets/gym-index.js)将动作编号、组合要求、可选替代和配重限制关联到场地卡片。可调凳按可放平处理，杠铃套装包含杠铃片。带独立拉臂的高位下拉与接长杆或单把的绳索高位下拉分开判断。动作总表要求特定附件时，还需核对现场配置。
- 插片耸肩、插片罗马尼亚硬拉、插片驴式提踵和挂片转体没有对应动作。它们在独立图册的「备用机型」和模型归档中保留，不进入新登记列表。原有单功能、不同配重和旧款记录保留，用户可在详情中确认修改。
- 总表中的器械卧推要求平躺，单独对应「仰卧推胸机」。分动式高位划船与单臂版本对应「高位划船机」，单独登记普通胸托划船机不会放行这两个动作。

先看使用者所在位置，再看支撑垫、握把、脚踏和活动臂的相对位置。最后单独判断配重。只放在固定存片杆上的片不能证明是挂片式。无法确认时可选「不区分」，以现场机型的标牌为准。

| 重点项目 | 复核与修改 |
| --- | --- |
| 蝴蝶夹胸与反向飞鸟 | 共用顶置转盘和靠垫，夹胸握把向两侧打开，反向飞鸟握把在胸前。 |
| 二头弯举与三头伸展 | 共用斜托、肘轴和握柄，切换起始角。坐姿臂屈伸机保留独立入口，去掉压腿垫，换用两侧前伸握把。 |
| 耸肩机 | 挂片款站在踏台上提拉。插片备用款为坐姿，握把放在髋部两侧，靠外侧连杆支撑。 |
| 下斜推胸机 | 原图容易被认成带固定腿垫的下斜凳。改用直立座椅和独立推臂示例。座椅角度不能单独证明推举方向，仍需查看机身标牌。见 [Life Fitness 下斜推胸机](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press)。 |
| 三头伸展机、器械划船机 | 前者突出斜放的上臂托垫与转动握把，后者突出座位和握把之间的胸垫。见 [Life Fitness 目录中 SS-TE 和 SS-RW](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)。 |
| 髋内收机、髋外展机 | 静态照片中的挡垫间距不足以判断动作方向。提示区分挡垫接触大腿的哪一侧，能切换的机型可以两项都选。见 [Life Fitness 两用机](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor)。 |
| 后踢腿机、驴式提踵机 | 分开检查膝部支撑、活动脚踏和髋部承重垫，避免将两种前倾支撑的机器混淆。见 [Precor GPL0363](https://static.precor.com/sell-sheet/all/GPL/GPL0363-Kneeling-Glute-Isolator-DEU.pdf#page=1) 和 [Panatta Donkey Calf](https://www.panattasport.com/en/free-weight-special/donkey-calf/)。 |

## 动作实机参照

[第三轮对照表](equipment-motion-references.md)按动作主版的实际出处核对器材。下斜凳新增起身扶手和搬运提把，水平插片推胸机改用两根横向握把，抱持沙袋去掉六个提把。三组两用机继续共用各自的机身。动作里未注明的器材沿用独立建模资料。

## 器材和动作联动复核

第 4 轮对照了 131 份场景和动作总表。保留三组两用卡片。坐姿腿弯举的前撑、横轴和压腿支架退出滚垫行程，腰带深蹲改用带挂架的滑车，坐姿背伸将固定腰垫与活动背滚分开。挂片跪姿腿弯举原有的两只滚垫等高，挂片驴式提踵的换片路径也能通过。这两款只调整观察角度。具体复核方法见[建模和行程检查](../tools/gear-studio/README.md)。

- 以总表的动作姿势、支撑点、发力方向和配重要求判断是否匹配。不同厂商的机架和塔位可能有差异。未找到可靠实机依据时，保留已有器材参照。
- 在带完整素材的版本中，41 个动作可切换挂片和插片演示。优先匹配当前场地已登记的单一配重，临时切换演示不会修改场地。另有 22 个动作保留特定机型限制。详情见[动画生成和双机型验收](../tools/exercise-art/gear-alignment/README.md)。
- 长跑和节奏跑可以在户外完成。跑步机为可选器材。伙伴按踝的离心北欧挺不要求固定器，使用器械的北欧挺单独匹配。
- 弧形训练机采用同侧握把与踏板同向的结构，参见 [Life Fitness 的机型区分](https://support.lifefitness.com/hc/en-us/articles/360036927034-Life-Fitness-Cybex-Arc-Trainer-Handle-and-pedal-movement)。腰带深蹲采用[前置滑车结构](https://www.roguefitness.com/monster-rhino-belt-squat-stand-alone-mg-black)，负重腰带参照[可解开的挂链](https://www.roguefitness.com/rogue-dip-belt)。

## 复核范围与资源维护

建模参考为公开的实物照片、产品目录和安装图。按器材类别概括典型结构，在 Blender 中单独创建几何、材质和灯光。模型没有复用厂商网格、照片贴图或标识。同一类别的不同机型可以有不同的外形、姿势和传动方式。静态模型用于辅助识别，未测量真机，不能据此判断承重、制造尺寸、安装方法或完整运动轨迹。

- 每个视角都检查器材轮廓、支点、接触垫、握把、踏板与配重的可见性。[修订记录](../tools/gear-studio/review.json)列出具体调整。111 个场景共检查 315 段握持区，含备用款的 8 段。按模型对接触位置、握持段长、周围间隙和两个机位的可见性复查，未将调节插销计为训练手柄。
- [建模脚本](../tools/gear-studio/README.md)按类别拆分。装配检查比较预期独立件数、支撑、关键部件、长梁端点与外露配重的网格相交情况。单独进程重新打开每个场景，检查模型、材质、相机取景和渲染文件。检查只涵盖约定的静态项目。
- [场景清单](../tools/gear-studio/models.json)记录稳定代码、参考链接、复核要点和两个机位。表格的「场景」列对应同名的 `.blend` 和主图。第二视角追加 `-side`，列表缩略图追加 `-thumb`。
- Android 读取 `gear-models/` 和 `gear-photos/` 本地 WebP。鸿蒙和单文件预览把图片内嵌到样式中。照片仅表示器材类别，保留原始许可。新增实拍需要同步 `gear-photos.js`、`licenses/gear-photos.txt` 和 `gyms.css`。
- `gear-art.js` 负责图片映射，`gear-guide.js` 提供识别要点，`gear-viewer.js` 处理预览与放大，`gyms.js` 管理登记。保留既有场地代码和备份格式，动作匹配逻辑统一在 `gym-index.js`。

## 分类索引

按手机目录列出场景。动作数量包含组合要求和可选替代项，同一动作可在多行出现。握段指单独检查的握持位置，空白以长横线表示。LF / HS 指 Life Fitness 和 Hammer Strength，PDF 页码按文件顺序计算。实拍链接指向原始文件，照片中的品牌、款式和配重可与模型不同。

### 自由重量

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 哑铃 | `db` | 174 | 2 | 两只独立六角哑铃，短握把居中。 | [roguefitness.com](https://www.roguefitness.com/gb/rogue-kg-dumbbells) | [原图](https://commons.wikimedia.org/wiki/File:Kurzhanteln_2_x_15_kg_2v2.jpg) |
| 杠铃套装 | `bb` | 105 | 2 | 长直杆两端有套筒、对称杠铃片和卡箍。 | [LF / HS · PDF 104](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=104) | [原图](https://commons.wikimedia.org/wiki/File:Olympic_barbell.jpg) |
| 杠铃片 | `plate` | 22 | — | 两片分离的圆盘，钢质衬套中心贯通。 | [LF / HS · PDF 102](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=102) | [原图](https://commons.wikimedia.org/wiki/File:Weight_plates_in_gym_20180112.jpg) |
| 曲杆 | `ez` | 22 | 4 | 曲杆有成对倾斜的握持区与两端直套筒。 | [LF / HS · PDF 101](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=101) | [原图](https://commons.wikimedia.org/wiki/File:Curl_Bar_weight.jpg) |
| 壶铃 | `kb` | 90 | 1 | 扁平底座、铸铁壶体和弧形一体手柄。 | [LF / HS · PDF 105](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=105) | [原图](https://commons.wikimedia.org/wiki/File:Competition_kettlebell_16_kilo.jpg) |
| 六角杠 | `trap` | 3 | 4 | 杠身闭合成六边形，两侧有高低中立握把。 | [roguefitness.com](https://www.roguefitness.com/rogue-tb-2-trap-bar) | [原图](https://commons.wikimedia.org/wiki/File:Hex_bar.webp) |
| 安全深蹲杠 | `safety` | 1 | 2 | 中部有肩颈软垫和两把前伸握柄，两侧套筒下沉。 | [roguefitness.com](https://www.roguefitness.com/theindex/movement-library/why-every-athlete-can-benefit-from-the-safety-squat-bar) | [原图](https://commons.wikimedia.org/wiki/File:A_squat_safety_bar.jpg) |
| 地雷管 | `landmine` | 8 | — | 底座能转向，活动铰链连着开口套筒。 | [assets.roguefitness.com](https://assets.roguefitness.com/instructions/IS0081/IS0081_CUST_INSTR_V1) | — |

### 训练架与凳

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 平板凳 | `bench` | 109 | — | 长平垫与横向稳定脚，整张凳无调角机构。 | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Weight_lifting_bench_20180112.jpg) |
| 可调上斜凳 | `incline` | 30 | 1 | 座垫与靠背分别调节，双侧梯架各有十档，前有提把，后有滚轮。 | [roguefitness.com](https://www.roguefitness.com/rogue-adjustable-bench-3-0) · [补图](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Weight_benches.webp) |
| 下斜凳 | `decline` | 12 | 2 | 脚端双组分体滚垫，中间有起身扶手，弧形调节板与锁销位于凳面下方。 | [lifefitness.com](https://www.lifefitness.com/en-gb/catalog/strength-training/benches/life-fitness-adjustable-decline-bench) · [补图](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Negative_bench.jpg) |
| 深蹲/卧推架 | `rack` | 40 | 3 | 四根立柱带密排档孔，杠铃放在独立托钩上，保护杆跨接前后立柱。 | [LF / HS · PDF 86](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=86) | [原图](https://commons.wikimedia.org/wiki/File:Life_Fitness,_Barbell,_Spain,_2016.JPG) |
| 史密斯机 | `smith` | 23 | 2 | 两端滑套套住导杆，杠杆和滑座一起运动，后方设储片杆。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Smith_machine.webp) |
| 牧师凳 | `preacher` | 7 | — | 斜托垫在座位与放杠托钩之间，不带配重臂。 | [Life Fitness · PDF 24](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=24) | — |
| 单杠 | `pull` | 27 | 6 | 壁挂支撑连接外侧主杠和内框，直杠外留宽握，内侧另有两组对握杆和斜把。 | [valorfitness.com](https://valorfitness.com/products/chn-up-multi-grip-chin-up-pull-up-bar) | — |
| 双杠 | `dip` | 8 | 2 | 两组平行支架各有底脚、立柱和下横杆，上方是同高握杆。 | [k-sport-de.de](https://www.k-sport-de.de/es/barras-paralelas-fondos) | — |
| 举腿架 | `captain` | 2 | 6 | 肘垫、竖向握把与靠背，身体下方悬空。 | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) | — |
| 罗马椅 | `roman` | 6 | 2 | 低端有两脚踏板和脚踝滚垫，高处是分开的髋垫和握把。 | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) | [原图](https://commons.wikimedia.org/wiki/File:Back_extension_bench.webp) |
| 跳箱/踏板 | `box` | 40 | 2 | 包覆软体跳箱，平整落脚面及搬运带。 | [LF / HS · PDF 106](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=106) | — |

### 绳索与上肢器械

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 龙门架/绳索站 | `cable` | 74 | 4 | 双侧可调滑轮、两根独立拉索与开放站位。 | [LF / HS · PDF 46](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=46) | [原图](https://commons.wikimedia.org/wiki/File:Weight_machine.webp) |
| 高位下拉机 · 挂片式 | `pulldown-plate` | 2 | 4 | 左右独立高位拉臂、反侧配重片与座前压腿垫。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | [原图](https://commons.wikimedia.org/wiki/File:Back_Pull_down.jpg) |
| 高位下拉机 · 插片式 | `pulldown-pin` | 9 | 4 | 横向长杆悬在座位上方，前侧有压腿滚垫，拉索连向配重塔。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Back_Pull_down.jpg) |
| 坐姿绳索划船机 | `lowrow` | 3 | 2 | 坐垫是长凳，两脚踏之间穿出低位拉索和对握把手。 | [medicsport.dk](https://medicsport.dk/life-fitness-pwr-play-dual-cable-row) | — |
| 胸托划船机 · 挂片式 | `row-plate` | 5 | 4 | 两支独立拉臂在胸垫两侧，握把和挂片杆分处不同支臂。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | [原图](https://commons.wikimedia.org/wiki/File:Back_Machine.jpg) |
| 胸托划船机 · 插片式 | `row-pin` | 5 | 4 | 胸垫在座位和连杆握把之间，转轴与配重塔联动。 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) | [原图](https://commons.wikimedia.org/wiki/File:Back_Machine.jpg) |
| 高位划船机 · 挂片式 | `highrow-plate` | 2 | 2 | 分动式手柄在头部前上方，胸垫在前，滚垫固定大腿。双侧拉臂独立下拉。 | [au.matrixfitness.com](https://au.matrixfitness.com/eng/strength/plate-loaded/mg-pl37-high-row) | — |
| 高位划船机 · 插片式 | `highrow-pin` | 2 | 2 | 分动式手柄在头部前上方，胸垫在前，滚垫固定大腿。双侧拉臂独立下拉。 | [fitnesssuperstore.com](https://www.fitnesssuperstore.com/products/french-fitness-ffb-black-dual-stack-high-row-new) | — |
| T杠划船机 · 挂片式 | `tbar-plate` | 2 | 4 | 斜垫承胸，踏板分列长杆两侧，对握从前端伸向身体，宽握手柄延伸出横杆。 | [gymleco.com](https://gymleco.com/products/116-incline-t-bar-row) · [补图](https://www.msffit.com/products/t-bar-rowing-with-chest-support-plate-loaded) | — |
| T杠划船机 · 插片式 | `tbar-pin` | 1 | 4 | 斜垫承胸，踏板分列长杆两侧，对握从前端伸向身体，宽握手柄延伸出横杆。 | [strangestrength.com](https://strangestrength.com/products/6-1) · [补图](https://www.msffit.com/products/t-bar-rowing-with-chest-support-plate-loaded) | — |
| 坐姿平推机 · 挂片式 | `press-plate` | 2 | 4 | 胸前握把，左右独立的推臂各有挂片套筒。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 坐姿平推机 · 插片式 | `press-pin` | 1 | 2 | 推臂从底部转轴向上伸。横握把位于坐垫前缘上方，起始位靠近胸口。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/insignia-series-chest-press) · [补图](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
| 仰卧推胸机 · 挂片式 | `lyingpress-plate` | 1 | 2 | 长凳平放，握把在仰卧者胸部上方两侧，左右独立摆臂外端挂片，前方可落脚。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-iso-lateral-horizontal-bench-press) | — |
| 上斜推胸机 · 挂片式 | `upperpress-plate` | 2 | 4 | 靠背后倾，转轴高于握把并在握把后方，初始轨迹斜向上。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | — |
| 上斜推胸机 · 插片式 | `upperpress-pin` | 2 | 4 | 双塔分别带动两侧推臂，侧面能看到凸轮和向下走的钢索。靠背后倾，握把从上胸向前上方推出。 | [lifefitness.com](https://www.lifefitness.com/en-eu/catalog/strength-training/selectorized/hammer-strength-mts-iso-lateral-incline-press) | — |
| 下斜推胸机 · 挂片式 | `lowerpress-plate` | 1 | 4 | 座位较直立，转轴高于握把并在握把前方，初始轨迹向前下方。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press) | — |
| 下斜推胸机 · 插片式 | `lowerpress-pin` | 1 | 4 | 双侧插片塔经侧方传动机构连接上端转轴，握把轨迹向前下方。 | [Life Fitness · MTSDP](https://s3-us-west-2.amazonaws.com/files-hydra/Life%20Fitness/Diagrams/Manuals/MTSDP.PDF#page=3) | — |
| 两用 · 蝴蝶夹胸 · 挂片式 | `fly-plate` | 1 | 4 | 背靠中间靠垫，左右握把张开至肩外侧，顶置双转盘锁定起点。 | [goimufitness.com](https://goimufitness.com/es/products/dual-function-pec-deck-rear-delt-machine-cf01) · [补图](https://goimufitness.com/es/collections/all-products/products/dual-function-pec-deck-rear-delt-machine-cf01?variant=44895283675206) | [原图](https://commons.wikimedia.org/wiki/File:Fly_machine.webp) |
| 两用 · 蝴蝶夹胸 · 插片式 | `fly-pin` | 1 | 4 | 背靠中间靠垫，左右握把张开至肩外侧，顶置双转盘锁定起点。 | [treadmilloutlet.com](https://treadmilloutlet.com/life-fitness-axiom-series-pectoral-fly-rear-deltoid-outlet/) · [补图](https://bestgymequipment.co.uk/products/life-fitness-insignia-series-pectoral-fly-rear-deltoid) | [原图](https://commons.wikimedia.org/wiki/File:Fly_machine.webp) |
| 两用 · 反向飞鸟 · 挂片式 | `reverse-plate` | 1 | 4 | 面朝同一块垫，左右握把转到胸前，竖握和横握都留有掌宽。 | [goimufitness.com](https://goimufitness.com/es/products/dual-function-pec-deck-rear-delt-machine-cf01) · [补图](https://goimufitness.com/es/collections/all-products/products/dual-function-pec-deck-rear-delt-machine-cf01?variant=44895283675206) | — |
| 两用 · 反向飞鸟 · 插片式 | `reverse-pin` | 1 | 4 | 面朝同一块垫，左右握把转到胸前，竖握和横握都留有掌宽。 | [treadmilloutlet.com](https://treadmilloutlet.com/life-fitness-axiom-series-pectoral-fly-rear-deltoid-outlet/) · [补图](https://bestgymequipment.co.uk/products/life-fitness-insignia-series-pectoral-fly-rear-deltoid) | — |
| 引体/双杠助力机 | `assisted` | 2 | 6 | 高横杆、双杠把手、上下台阶，中间有独立升降的助力跪垫。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Dip_and_pull-up_machine.jpg) |
| 推肩机 · 挂片式 | `shoulder-plate` | 2 | 4 | 靠背后侧为主转轴，握把在肩部两侧，向上推的力臂上有挂杆。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | — |
| 推肩机 · 插片式 | `shoulder-pin` | 2 | 4 | 靠背两侧的握把向上推，臂轴连接插销配重机构。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
| 侧平举机 · 挂片式 | `lateral-plate` | 3 | 2 | 上背贴紧靠垫，肩轴前后贯穿，前端短把在上臂滚垫之前，挂片位于座位后侧。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/plate-loaded-lateral-raise) | [原图](https://commons.wikimedia.org/wiki/File:Shoulder_Fly_Machine.jpg) |
| 侧平举机 · 插片式 | `lateral-pin` | 1 | 2 | 坐姿面朝胸垫，肩高双转轴下方有向外运动的肘垫。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Shoulder_Fly_Machine.jpg) |
| 两用 · 二头弯举 · 挂片式 | `curl-plate` | 2 | 2 | 弯举档双握把低于肘轴，斜垫托住上臂，两手从下向上提。 | [fitnesskoerier.nl](https://www.fitnesskoerier.nl/pl2600-biceps-curl-and-tricepss-extension-machine.html) · [补图](https://www.walmart.com/ip/Preacher-Curl-Bench-Plate-Loaded-Bicep-Curl-Machine-Bicep-and-Tricep-Workout-Equipment-2-in-1-Preacher-Curl-Machine-for-Home-Gym/7951273534) | [原图](https://commons.wikimedia.org/wiki/File:Bicep_curl_machine.jpg) |
| 两用 · 二头弯举 · 插片式 | `curl-pin` | 2 | 2 | 弯举档双握把低于肘轴，斜垫托住上臂，两手从下向上提。 | [strengthwarehouseusa.com](https://strengthwarehouseusa.com/products/bodykore-gr634-isolation-bicep-tricep) | [原图](https://commons.wikimedia.org/wiki/File:Bicep_curl_machine.jpg) |
| 两用 · 三头伸展 · 挂片式 | `extension-plate` | 1 | 2 | 伸展档握把高于肘轴，双手从上向下压，两侧转接头在握把外端。 | [fitnesskoerier.nl](https://www.fitnesskoerier.nl/pl2600-biceps-curl-and-tricepss-extension-machine.html) · [补图](https://www.walmart.com/ip/Preacher-Curl-Bench-Plate-Loaded-Bicep-Curl-Machine-Bicep-and-Tricep-Workout-Equipment-2-in-1-Preacher-Curl-Machine-for-Home-Gym/7951273534) | — |
| 两用 · 三头伸展 · 插片式 | `extension-pin` | 1 | 2 | 伸展档握把高于肘轴，双手从上向下压，两侧转接头在握把外端。 | [strengthwarehouseusa.com](https://strengthwarehouseusa.com/products/bodykore-gr634-isolation-bicep-tricep) | — |
| 坐姿臂屈伸机 · 挂片式 | `dips-plate` | 1 | 2 | 座垫上方保持开放。两侧的平行握把向前伸出，后端挂片与握把分处横轴两边。 | [doerfitness.com](https://www.doerfitness.com/products/plate-loaded-iso-seated-dip-doer-black-series) | — |
| 坐姿臂屈伸机 · 插片式 | `dips-pin` | 1 | 2 | 靠背两侧的连杆从后下方升起，握把向前伸出，座位前方没有压腿垫。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/insignia-series-triceps-press) | — |
| 直臂下拉机 · 挂片式 | `pullover-plate` | 1 | 2 | 肩部两侧是转轴，肘垫和横握杆高于肩，挂片杆位于靠背两侧。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 直臂下拉机 · 插片式 | `pullover-pin` | 1 | 2 | 弧形活动臂与肘垫连接上方横握杆，两侧转轴联动。 | [mdifitness.com](https://www.mdifitness.com/product/inspiration-pull-over/) | — |
| 耸肩机 · 挂片式 | `shrug-plate` | 1 | 4 | 站台位于左右提拉臂之间，髋部两侧有对握把，挂片杆在外侧。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-seated-standing-shrug) | — |

### 腿臀与核心器械

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 倒蹬机 | `legpress` | 6 | 4 | 踏板在斜轨滑架上，靠背固定在下端，挂片在滑架左右两侧。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | [原图](https://commons.wikimedia.org/wiki/File:Leg_press_machine.jpg) |
| 坐姿腿举机 · 挂片式 | `seatedpress-plate` | 3 | 2 | 两侧悬臂上端有支点，分体脚踏与配重套筒一起运动，背垫固定。 | [lifefitness.com](https://www.lifefitness.com/en-eu/catalog/strength-training/plate-loaded/plate-loaded-leg-press) | — |
| 坐姿腿举机 · 插片式 | `seatedpress-pin` | 3 | 2 | 座椅在两根水平导轨上，前方有固定大踏板，配重塔在侧方。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 哈克深蹲机 | `hack` | 3 | 4 | 踏板固定在底座上，双肩垫和靠背固定在同一个斜轨滑架。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | — |
| 腿屈伸机 · 挂片式 | `quad-plate` | 3 | 2 | 左右腿有独立小腿滚垫，挂片点在滚垫前方。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Leg_Extension.jpg) |
| 腿屈伸机 · 插片式 | `quad-pin` | 2 | 2 | 小腿前有一根低位横滚垫，摆臂从座位前沿向下延伸。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | [原图](https://commons.wikimedia.org/wiki/File:Leg_Extension.jpg) |
| 坐姿腿弯举机 · 挂片式 | `seatedcurl-plate` | 1 | 4 | 左右脚踝滚垫独立，沿座椅前方下摆。外置挂片臂与两侧握把分开。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/plate-loaded-seated-leg-curl) | — |
| 坐姿腿弯举机 · 插片式 | `seatedcurl-pin` | 1 | 4 | 转轴由坐垫下方的悬臂支撑。大腿压垫和脚踝滚垫分离，滚垫可摆入座下。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 俯卧腿弯举机 · 挂片式 | `lyingcurl-plate` | 2 | 2 | 分体后踝滚垫和外侧片架绕膝轴联动，前端为俯卧垫和握把。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | — |
| 俯卧腿弯举机 · 插片式 | `lyingcurl-pin` | 2 | 2 | 俯卧垫在髋部略高，踝滚筒高于末端。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 跪姿腿弯举机 · 挂片式 | `kneelcurl-plate` | 1 | 2 | 膝部支撑垫低于肘垫，左右两只侧分滚垫处于同一高度，弯举臂带独立挂片杆。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | — |
| 跪姿腿弯举机 · 插片式 | `kneelcurl-pin` | 1 | 2 | 前部托住前臂，中间有单膝支撑，后部为弯举滚垫。 | [atlantisstrength.com](https://atlantisstrength.com/gym-equipment/c118) | — |
| 臀推机 · 挂片式 | `hip-plate` | 2 | 2 | 肩部横凳与脚踏相对，软腰带跨在髋部，挂片位于两侧活动臂。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/hammer-strength-plate-loaded-glute-drive) | — |
| 臀推机 · 插片式 | `hip-pin` | 1 | 2 | 短靠垫托住肩胛，两臂前端的滚垫横跨髋部。钢索沿转轴靠近踏板的一侧向下。 | [bodykore.com](https://www.bodykore.com/product/gr624-selectorized-hip-thrust) | — |
| 两用 · 髋内收 · 挂片式 | `adduct-plate` | 1 | 2 | 内收设置下两腿外展，底座传动到座位后方的挂片臂。 | [skelcore.com](https://www.skelcore.com/products/pro-plus-2-0-plate-loaded-abductor-adductor) · [补图](https://www.traningsmaskiner.com/sv/articles/2.453.199607/skelcore-pro-plate-v2-abductoradductor-benmaskin) | — |
| 两用 · 髋内收 · 插片式 | `adduct-pin` | 1 | 2 | 双腿打开时两侧挡垫在大腿内侧，脚踏向两侧分开。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) · [补图](https://www.lifefitness.com/nl-nl/producten/kracht-training/met-steekgewichten/insignia-series-hip-abductor-adductor) | — |
| 两用 · 髋外展 · 挂片式 | `abduct-plate` | 1 | 2 | 外展设置下两脚踏平行接近，后方有挂片式配重机构。 | [skelcore.com](https://www.skelcore.com/products/pro-plus-2-0-plate-loaded-abductor-adductor) · [补图](https://www.traningsmaskiner.com/sv/articles/2.453.199607/skelcore-pro-plate-v2-abductoradductor-benmaskin) | [原图](https://commons.wikimedia.org/wiki/File:Hip_abductor_machine.jpg) |
| 两用 · 髋外展 · 插片式 | `abduct-pin` | 1 | 2 | 初始双腿靠近，挡垫在大腿外侧，背垫后倾。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) · [补图](https://www.lifefitness.com/nl-nl/producten/kracht-training/met-steekgewichten/insignia-series-hip-abductor-adductor) | [原图](https://commons.wikimedia.org/wiki/File:Hip_abductor_machine.jpg) |
| 跪姿后踢腿机 · 挂片式 | `kickback-plate` | 1 | 2 | 单腿跪在垫上，工作腿屈膝踩住斜踏板。外侧悬臂承载杠铃片。 | [protrainingequipmentusa.com](https://www.protrainingequipmentusa.com/strength-machines/ecp-series-plate-loaded/ecp625-kneel-glute-kickback.htm) · [补图](https://www.realleader.co.uk/products/glute-machine-hspro-2007) | — |
| 跪姿后踢腿机 · 插片式 | `kickback-pin` | 1 | 2 | 单膝跪垫，前臂搁在左右托垫，竖握把位于手掌前方。另一只脚后蹬，髋部上方留空。 | [precor.com](https://www.precor.com/en-US/products/GSL0360) · [补图](https://www.realleader.co.uk/products/glute-machine-hspro-2007) | — |
| 站姿提踵机 · 挂片式 | `calf-plate` | 2 | 2 | 踏台位于肩垫下，肩顶支架分叉，头颈上方留空，两侧握把向身前斜下方伸出。 | [realleader.co.uk](https://www.realleader.co.uk/products/standing-calf-raise-rs-1019) | — |
| 站姿提踵机 · 插片式 | `calf-pin` | 2 | 2 | 踏台位于肩垫下，肩顶支架分叉，头颈上方留空，两侧握把向身前斜下方伸出。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 坐姿提踵机 · 挂片式 | `seatcalf-plate` | 2 | 3 | 核对膝垫、提踵踏台、前端挂片和座下枢轴。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Seated_calf_machine.jpg) |
| 坐姿提踵机 · 插片式 | `seatcalf-pin` | 2 | 2 | 座垫、双压膝垫和窄脚踏上下相对，前方为插片塔。 | [gymleco.com](https://gymleco.com/products/345-seated-calf-press) | [原图](https://commons.wikimedia.org/wiki/File:Seated_calf_machine.jpg) |
| 驴式提踵机 · 挂片式 | `donkey-plate` | 1 | 2 | 前方分体肘托与后侧活动压髋垫分离，负重片在摆臂上。 | [panattasport.com](https://www.panattasport.com/en/free-weight-special/donkey-calf/) | — |
| 腰带深蹲机 | `belt` | 1 | 2 | 腰带下方的拉索穿过分体站台，连接前方升降滑车。杠铃片从滑车两侧装卸。 | [roguefitness.com](https://www.roguefitness.com/monster-rhino-belt-squat-stand-alone-mg-black) | — |
| 钟摆深蹲机 / V字深蹲机 | `pendulum` | 2 | 3 | 高位铰点、长摆臂与肩背组件相连，下方为固定踏板。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | — |
| 西斯深蹲架 | `sissy` | 2 | — | 双踝前有滚筒，小腿后有立垫，底部有防滑站台。 | [titan.fitness](https://titan.fitness/products/scratch-dent-sissy-squat-machine-black) | [原图](https://commons.wikimedia.org/wiki/File:Sissy_squat_machine.jpg) |
| 罗马尼亚硬拉机 · 挂片式 | `hinge-plate` | 1 | 4 | 活动臂绕后方高轴转动，前端高低两组握把与挂片杆相连。后侧另设存片杆。 | [strengthwarehouseusa.com](https://strengthwarehouseusa.com/products/muscle-d-plv2-deadlift-shrug) | — |
| 臀腿训练器 | `ghd` | 1 | 2 | 分体拱形髋垫、两层四个踝部滚垫、可调滑座和竖直足挡板。 | [roguefitness.com](https://www.roguefitness.com/rogue-abram-glute-ham-developer-2-0) | — |
| 卷腹机 · 挂片式 | `crunch-plate` | 1 | 2 | 靠背分为腰垫与活动背垫，手柄位于肩上方，两侧短摆臂装杠铃片。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-abdominal-oblique-crunch-1) | — |
| 卷腹机 · 插片式 | `crunch-pin` | 1 | 2 | 坐姿，肩前双滚垫留出颈部空间，胸前双握把，脚踝钩住下方滚垫。 | [bestsuppliers.com](https://www.bestsuppliers.com/products/jqit5s8ijbyv/professional-new-design-gym-machines-seated-abdominal-crunch-machine-fitness-adjustable-ab-abdominal) · [补图](https://shop.lifefitness.com/products/axiom-series-abdominal) | — |
| 转体机 · 插片式 | `twist-pin` | 1 | 2 | 胸前有护垫和两根竖握把。座位两侧有夹垫，转座下方延伸出护腿和双脚踏。 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) · [补图](https://bestgymequipment.co.uk/products/spirit-rotary-torso) | — |
| 背伸机 · 挂片式 | `back-plate` | 1 | 2 | 上背大滚垫和低位腰托分开，摆臂另一端为外伸挂片杆。 | [primefitnessusa.com](https://www.primefitnessusa.com/products/plate-loaded-low-back-extension) | — |
| 背伸机 · 插片式 | `back-pin` | 1 | 2 | 座垫前侧为脚踏，背后下层腰托固定，上层滚垫跟随阻力臂转动。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |

### 小器械与功能训练

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 弹力带 | `band` | 42 | — | 长环带配两条短环带，按长度和用途区分。 | [roguefitness.com](https://www.roguefitness.com/rogue-monster-bands) · [补图](https://www.roguefitness.com/rogue-loop-bands) | — |
| 健腹轮 | `wheel` | 1 | 2 | 单个宽轮、三根轮辐和贯穿轮芯的双侧防滑手柄。 | [roguefitness.com](https://www.roguefitness.com/ab-wheel) | [原图](https://commons.wikimedia.org/wiki/File:Ab_roller.webp) |
| 健身球 | `ball` | 9 | — | 大号充气球，表面有环形压纹，顶部留气塞。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 药球 | `med` | 7 | — | 小直径实心训练球，外层分区防滑，弧形接缝沿球面延伸。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 悬挂带 | `trx` | 51 | 2 | 上端单锚点分出两条可调织带，三角手柄下方各有一条脚环。 | [trxtraining.com](https://www.trxtraining.com/products/home-gym) | — |
| 吊环 | `rings` | 9 | 2 | 两只木环等高悬挂，织带分别绕过环顶。上方能看到两条折返带和各自的调节扣。 | [roguefitness.com](https://www.roguefitness.com/rogue-wood-rings) | — |
| 泡沫轴 | `roller` | 9 | — | 实心高密度泡沫轴，外表平滑，端面封闭。 | [roguefitness.com](https://www.roguefitness.com/rogue-high-density-foam-roller) · [补图](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 筋膜球 | `massage` | 1 | — | 单颗软木筋膜球，颗粒纹理，放大展示。与药球和大型健身球大小不同。 | [sunayoga.co.uk](https://sunayoga.co.uk/products/cork-massage-balls-10cm) | — |
| 训练棍 | `stick` | 1 | 1 | 长直木杆两端圆滑，无杠铃挂片套筒。 | [decathlon.mt](https://www.decathlon.mt/p/304999-227329-wooden-gym-mobility-bar.html) | — |
| 滑盘 | `slide` | 3 | — | 成对薄圆盘，一片朝上展示防滑面，另一片翻转展示光滑底。 | [decathlon.co.uk](https://www.decathlon.co.uk/p/mp/dual-sided-gliding-discs/fc2c4ad0-f800-48a7-bfd7-678675204ef3/c1) | — |
| 卷腕器 | `wrist` | 1 | 2 | 两侧握把共用中心卷筒，扁带末端有挂重扣。 | [roguefitness.com](https://www.roguefitness.com/gb/rogue-wrist-roller-eu) | — |
| 负重腰带 | `weight` | 2 | — | 链条两端用带锁门的快挂扣，连接到腰垫两端的金属环。 | [roguefitness.com](https://www.roguefitness.com/rogue-dip-belt) | — |
| 北欧挺固定器 | `nordic` | 1 | — | 低平台上有整块跪垫，末端用可调高度的横滚垫固定脚踝。 | [thetibbros.co.uk](https://thetibbros.co.uk/products/nordic-hamstring-bench) | — |
| 毛巾 | `towel` | 5 | — | 棉质毛巾部分卷起，侧边露出卷层和缝边。 | [decathlon.hr](https://www.decathlon.hr/p/170251-1736-rucnik-za-fitnes-90-x-50-cm-pamucni-crni.html) | — |
| 背包 | `bag` | 2 | 3 | 前侧为多层拉链口袋，背侧可见两根肩带和提手。 | [quadrabags.com](https://quadrabags.com/products/qx520-slxr-20-litre-daypack) | — |
| 跳绳 | `rope` | 2 | 2 | 细绳连接两端可转动的独立手柄，收纳时盘在一起。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 战绳 | `battle` | 2 | 2 | 大直径三股绳盘绕叠放，两端有独立包胶握段。 | [roguefitness.com](https://www.roguefitness.com/bodyweight-gymnastics/ropes/conditioning-ropes) | — |
| 攀爬绳 | `climb` | 1 | 1 | 自然纤维绳顶端编接成挂眼，下方余绳盘落地面。 | [roguefitness.com](https://www.roguefitness.com/climbing-ropes) | — |
| 雪橇 | `sled` | 3 | 2 | 两条低滑橇、中央竖向挂片柱、成对推杆和前方拖曳环。 | [roguefitness.com](https://www.roguefitness.com/es/dog-sled-1-2-eu) | [原图](https://commons.wikimedia.org/wiki/File:Tank_sled.webp) |
| 沙袋 | `sand` | 1 | — | 抱持式沙袋，袋身粗短，两端有缝边，拉链盖贴合袋身。 | [roguefitness.com](https://www.roguefitness.com/rogue-strongman-sandbags) · [补图](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 轮胎 | `tire` | 2 | — | 大尺寸翻胎用轮胎，中心贯穿、两排交错人字越野胎纹。 | [kulturistika.com](https://www.kulturistika.com/de/magazin/training/training-von-strongman-jirka-vytiska-tire-flip-3) | — |
| 大锤 | `hammer` | 1 | 1 | 体能训练用长柄锤，钝头横置，长直握把带防滑段。 | [roguefitness.com](https://www.roguefitness.com/gb/sisu-war-hammer-eu) | — |
| 敏捷梯 | `ladder` | 1 | — | 柔性双边带平铺地面，横向扁平踏档均匀排列。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 肋木架 | `wallbars` | 1 | 13 | 靠墙立柱、水平木档、固定耳板和向外伸出的顶端横杆。 | [assets.roguefitness.com](https://assets.roguefitness.com/instructions/IS0240/IS0240_CUST_INSTR_V1) | [原图](https://commons.wikimedia.org/wiki/File:Wall_bars.webp) |
| 小栏架 | `hurdle` | 1 | — | 每个矮栏由一根弯管形成，回折底脚横放在地面上。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | [原图](https://commons.wikimedia.org/wiki/File:Agility_hurdles.webp) |

### 有氧与场地

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 跑步机 | `treadmill` | 4 | 4 | 连续跑带、两侧固定踩边和位于前端的电机罩。横向扶手下方带急停夹。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Treadmills.webp) |
| 健身单车 | `bike` | 7 | 4 | 后置飞轮和皮带罩、可调车把与坐垫、带脚套的相对曲柄。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/cardio/indoor-cycling/ic6-indoor-cycle) | [原图](https://commons.wikimedia.org/wiki/File:Stationary_bicycle.jpg) |
| 自行车 | `bicycle` | 1 | 4 | 双辐条轮、公路弯把和菱形车架，曲柄通过牙盘、链条、后飞轮与后轮相连。 | [static.giant-bicycles.com](https://static.giant-bicycles.com/pdf/giant-tcr-advanced-sl-1-en-in-4174.pdf#page=1) | — |
| 风阻单车 | `air` | 1 | 2 | 前置大叶片风扇外有防护网，两侧活动手柄通过下连杆连接脚踏。 | [roguefitness.com](https://www.roguefitness.com/rogue-echo-bike) | — |
| 划船机 | `rower` | 3 | 2 | 一条长滑轨配移动座位。拉柄、脚踏带和风阻轮集中在前端。 | [concept2.com](https://www.concept2.com/ergs/rowerg) | [原图](https://commons.wikimedia.org/wiki/File:Life_Fitness,_waterrower,_Spain,_2016.JPG) |
| 椭圆机 | `elliptical` | 1 | 4 | 后部飞轮的曲柄连接脚下长杆，另一端连到前方摇臂，左右脚踏前后错开。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Gold%27s_Gym_Stride_Trainer_300_Elliptical.JPG) |
| 垂直攀爬机 | `climber` | 1 | 4 | 倾斜窄立柱上有左右滑动把手和脚踏，腰部另设一对固定扶手。 | [versaclimber.com](https://versaclimber.com/wp-content/uploads/2024/09/TSM_Manual_Sept_2024.pdf) | — |
| 爬楼机 | `stairs` | 1 | 3 | 多级踏步沿斜面连续排列，两侧是随台阶上扬的固定栏杆。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Stair_stepper.webp) |
| 弧线滑步机 | `arc` | 1 | 2 | 踏板由平行摆杆悬挂，前端通过连杆与曲柄带动阻力轮。同侧手柄和踏板一起前移。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/cybex/cybex-products/cybex-r-series-total-body-arc-trainer) | — |
| 滑雪机 | `ski` | 1 | 2 | 站立板前部有短斜撑和风阻轮，后部是完整站立区。顶部双绳分别连接左右握柄。 | [blkboxfitness.com](https://www.blkboxfitness.com/products/ski-erg-with-floor-stand) | — |
| 泳池 | `pool` | 7 | 10 | 六条泳道、五根分隔浮线，池底有方向标记，起点有出发台，长边设扶梯。 | [archiexpo.com](https://www.archiexpo.com/prod/myrtha-pools/product-52604-2420382.html) | — |

### 备用机型

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 罗马尼亚硬拉机 · 插片式 | `hinge-pin` | 0 | 2 | 双侧低位提拉臂围绕站台，后方配重塔与主转轴相连。 | [precor.com](https://www.precor.com/en-US/products/GSL0551) | — |
| 驴式提踵机 · 插片式 | `donkey-pin` | 0 | 2 | 上方调节杆连压髋垫，前脚掌踏台与前臂托形成俯身姿态。 | [myarsenalstrength.com](https://www.myarsenalstrength.com/strength-equipment/m-1/featured-m-1/m1-donkey-calf/) | — |
| 转体机 · 挂片式 | `twist-plate` | 0 | 2 | 站姿双臂转体款，两侧独立挂片、握柄朝内。与坐姿插片转体的支撑姿势不同。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-combo-twist) | — |
| 耸肩机 · 插片式 | `shrug-pin` | 0 | 2 | 坐姿插片款，两只握把位于座垫外侧的低位提拉臂上。总表暂未收录此款。 | [futuregymequipment.com](https://futuregymequipment.com/products/elite-series-commercial-seated-shrug-pull-up) | — |

### 配重特写

| 器材与功能 | 场景 | 动作数 | 握段 | 识别与核对要点 | 参考 | 实拍 |
| --- | --- | ---: | ---: | --- | --- | --- |
| 配重特写 · 挂片式 | `detail-plate` | — | — | 活动臂的挂杆上套有独立配重片。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 配重特写 · 插片式 | `detail-pin` | — | — | 配重块沿双导杆滑动，选重插销横向插入配重片。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
