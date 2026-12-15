# 我的健身房 · 器材结构复核

手机目录有 **95 类器材**。其中 64 类各建一个场景，31 类分别建挂片和插片两个场景，加上两种配重特写，共 128 个可编辑的 Blender 场景。每个场景有两个视角。34 类另附同类器材的许可实拍，照片的作者、原始文件、许可版本和处理方式见[逐图清单](../android/src/main/assets/licenses/gear-photos.txt)。

## 如何对照

在「我的 → 我的健身房 → 编辑」中，点缩略图勾选器材，点图下方的文字进入详情。在详情中点「换个角度」或横扫图片切换机位。点图进入大图，再点局部放大并拖动。支持多款的器械可以先切换图片观察，再单独登记「挂片式」「插片式」「两种都有」或「不区分」。只切换图片不会改动场地。点「只看实拍」可按照片筛选，详情中可展开署名。

先看使用者所在位置，再看支撑垫、握把、脚踏和活动臂的相对位置。最后单独判断配重。只放在固定存片杆上的片不能证明是挂片式。无法确认时可选「不区分」，以现场机型的标牌为准。

| 重点项目 | 复核与修改 |
| --- | --- |
| 下斜推胸机 | 原图容易被认成带固定腿垫的下斜凳。改用直立座椅和独立推臂示例。座椅角度不能单独证明推举方向，仍需查看机身标牌。见 [Life Fitness 下斜推胸机](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press)。 |
| 三头伸展机、器械划船机 | 前者突出斜放的上臂托垫与转动握把，后者突出座位和握把之间的胸垫。见 [Life Fitness 目录中 SS-TE 和 SS-RW](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)。 |
| 髋内收机、髋外展机 | 静态照片中的挡垫间距不足以判断动作方向。提示区分挡垫接触大腿的哪一侧，能切换的机型可以两项都选。见 [Life Fitness 两用机](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor)。 |
| 后踢腿机、驴式提踵机 | 分开检查膝部支撑、活动脚踏和髋部承重垫，避免将两种前倾支撑的机器混淆。见 [Precor GPL0363](https://static.precor.com/sell-sheet/all/GPL/GPL0363-Kneeling-Glute-Isolator-DEU.pdf#page=1) 和 [Panatta Donkey Calf](https://www.panattasport.com/en/free-weight-special/donkey-calf/)。 |

## 复核范围与资源维护

建模参考为公开的实物照片、产品目录和安装图。按器材类别概括典型结构，在 Blender 中单独创建几何、材质和灯光。模型没有复用厂商网格、照片贴图或标识。同一类别的不同机型可以有不同的外形、姿势和传动方式。静态模型用于辅助识别，未测量真机，不能据此判断承重、制造尺寸、安装方法或完整运动轨迹。

- 每个视角都检查器材轮廓、支点、接触垫、握把、踏板与配重的可见性。[修订记录](../tools/gear-studio/review.json)列出具体调整。另有 35 个带配重塔的场景统一调整了护板和配重片的间隙。
- [建模脚本](../tools/gear-studio/README.md)按类别拆分。装配检查比较预期独立件数、支撑、关键部件、长梁端点与外露配重的网格相交情况。单独进程重新打开每个场景，检查模型、材质、相机取景和渲染文件。检查只涵盖约定的静态项目。
- [场景清单](../tools/gear-studio/models.json)记录稳定代码、参考链接、复核要点和两个机位。表格的「场景」列对应同名的 `.blend` 和主图。第二视角追加 `-side`，列表缩略图追加 `-thumb`。
- Android 读取 `gear-models/` 和 `gear-photos/` 本地 WebP。鸿蒙和单文件预览把图片内嵌到样式中。照片仅表示器材类别，保留原始许可。新增实拍需要同步 `gear-photos.js`、`licenses/gear-photos.txt` 和 `gyms.css`。
- `gear-art.js` 负责图片映射，`gear-guide.js` 提供识别要点，`gear-viewer.js` 处理预览与放大，`gyms.js` 管理登记。场地代码、动作匹配和备份格式不变。

## 分类索引

下表按手机目录列出每个场景。LF / HS 指 Life Fitness 和 Hammer Strength，PDF 页码按文件顺序计算。实拍链接指向原始文件，照片中的品牌、款式和配重可与模型不同。

### 自由重量

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 哑铃 | `db` | 两只独立六角哑铃，短握把居中。 | [roguefitness.com](https://www.roguefitness.com/gb/rogue-kg-dumbbells) | [原图](https://commons.wikimedia.org/wiki/File:Kurzhanteln_2_x_15_kg_2v2.jpg) |
| 杠铃套装 | `bb` | 长直杆两端有套筒、对称杠铃片和卡箍。 | [LF / HS · PDF 104](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=104) | [原图](https://commons.wikimedia.org/wiki/File:Olympic_barbell.jpg) |
| 杠铃片 | `plate` | 两片分离的圆盘，钢质衬套中心贯通。 | [LF / HS · PDF 102](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=102) | [原图](https://commons.wikimedia.org/wiki/File:Weight_plates_in_gym_20180112.jpg) |
| 曲杆 | `ez` | 曲杆有成对倾斜的握持区与两端直套筒。 | [LF / HS · PDF 101](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=101) | [原图](https://commons.wikimedia.org/wiki/File:Curl_Bar_weight.jpg) |
| 壶铃 | `kb` | 扁平底座、铸铁壶体和弧形一体手柄。 | [LF / HS · PDF 105](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=105) | [原图](https://commons.wikimedia.org/wiki/File:Competition_kettlebell_16_kilo.jpg) |
| 六角杠 | `trap` | 杠身闭合成六边形，两侧有高低中立握把。 | [roguefitness.com](https://www.roguefitness.com/rogue-tb-2-trap-bar) | [原图](https://commons.wikimedia.org/wiki/File:Hex_bar.webp) |
| 安全深蹲杠 | `safety` | 中部有肩颈软垫和两把前伸握柄，两侧套筒下沉。 | [roguefitness.com](https://www.roguefitness.com/theindex/movement-library/why-every-athlete-can-benefit-from-the-safety-squat-bar) | [原图](https://commons.wikimedia.org/wiki/File:A_squat_safety_bar.jpg) |
| 地雷管 | `landmine` | 底座能转向，活动铰链连着开口套筒。 | [assets.roguefitness.com](https://assets.roguefitness.com/instructions/IS0081/IS0081_CUST_INSTR_V1) | — |

### 训练架与凳

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 平板凳 | `bench` | 长平垫与横向稳定脚，整张凳无调角机构。 | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Weight_lifting_bench_20180112.jpg) |
| 可调上斜凳 | `incline` | 坐垫与背垫分离，背架可落在底部不同档位上。 | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Weight_benches.webp) |
| 下斜凳 | `decline` | 脚端高于头端，膝部和踝部有两组滚垫。 | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) | [原图](https://commons.wikimedia.org/wiki/File:Negative_bench.jpg) |
| 深蹲/卧推架 | `rack` | 四根立柱带密排档孔，杠铃放在独立托钩上，保护杆跨接前后立柱。 | [LF / HS · PDF 86](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=86) | [原图](https://commons.wikimedia.org/wiki/File:Life_Fitness,_Barbell,_Spain,_2016.JPG) |
| 史密斯机 | `smith` | 两端滑套套住导杆，杠杆和滑座一起运动，后方设储片杆。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Smith_machine.webp) |
| 牧师凳 | `preacher` | 斜托垫在座位与放杠托钩之间，不带配重臂。 | [Life Fitness · PDF 24](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=24) | — |
| 单杠 | `pull` | 两端墙装支撑和横向主杠。 | [roguefitness.com](https://www.roguefitness.com/p4-pullup-system) | — |
| 双杠 | `dip` | 两组平行支架各有底脚、立柱和下横杆，上方是同高握杆。 | [k-sport-de.de](https://www.k-sport-de.de/es/barras-paralelas-fondos) | — |
| 举腿架 | `captain` | 肘垫、竖向握把与靠背，身体下方悬空。 | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) | — |
| 罗马椅 | `roman` | 低端有两脚踏板和脚踝滚垫，高处是分开的髋垫和握把。 | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) | [原图](https://commons.wikimedia.org/wiki/File:Back_extension_bench.webp) |
| 跳箱/踏板 | `box` | 包覆软体跳箱，平整落脚面及搬运带。 | [LF / HS · PDF 106](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=106) | — |

### 绳索与上肢器械

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 龙门架/绳索站 | `cable` | 双侧可调滑轮、两根独立拉索与开放站位。 | [LF / HS · PDF 46](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=46) | [原图](https://commons.wikimedia.org/wiki/File:Weight_machine.webp) |
| 高位下拉机 · 挂片式 | `pulldown-plate` | 左右独立高位拉臂、反侧配重片与座前压腿垫。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | [原图](https://commons.wikimedia.org/wiki/File:Back_Pull_down.jpg) |
| 高位下拉机 · 插片式 | `pulldown-pin` | 横向长杆悬在座位上方，前侧有压腿滚垫，拉索连向配重塔。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Back_Pull_down.jpg) |
| 坐姿绳索划船机 | `lowrow` | 坐垫是长凳，两脚踏之间穿出低位拉索和对握把手。 | [medicsport.dk](https://medicsport.dk/life-fitness-pwr-play-dual-cable-row) | — |
| 器械划船机 · 挂片式 | `row-plate` | 两支独立拉臂在胸垫两侧，握把和挂片杆分处不同支臂。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | [原图](https://commons.wikimedia.org/wiki/File:Back_Machine.jpg) |
| 器械划船机 · 插片式 | `row-pin` | 胸垫在座位和连杆握把之间，转轴与配重塔联动。 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) | [原图](https://commons.wikimedia.org/wiki/File:Back_Machine.jpg) |
| T杠划船机 · 挂片式 | `tbar-plate` | 长杆后端固定，双踏板分列杆身两侧，前端为 T 形拉把和挂片杆。 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) | — |
| T杠划船机 · 插片式 | `tbar-pin` | 两块脚踏分列 T 形拉杆两侧，阻力通过前端滑轮传往插片塔。 | [strangestrength.com](https://strangestrength.com/products/6-1) | — |
| 平板推胸机 · 挂片式 | `press-plate` | 胸前握把，左右独立的推臂各有挂片套筒。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 平板推胸机 · 插片式 | `press-pin` | 把手位于胸前，摆臂近竖直，初始轨迹向前。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
| 上斜推胸机 · 挂片式 | `upperpress-plate` | 靠背后倾，转轴高于握把并在握把后方，初始轨迹斜向上。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | — |
| 上斜推胸机 · 插片式 | `upperpress-pin` | 双侧独立配重塔、倾斜靠背和向前上方摆动的握把。 | [lifefitness.com](https://www.lifefitness.com/en-eu/catalog/strength-training/selectorized/hammer-strength-mts-iso-lateral-incline-press) | — |
| 下斜推胸机 · 挂片式 | `lowerpress-plate` | 座位较直立，转轴高于握把并在握把前方，初始轨迹向前下方。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press) | — |
| 下斜推胸机 · 插片式 | `lowerpress-pin` | 双侧插片塔经侧方传动机构连接上端转轴，握把轨迹向前下方。 | [Life Fitness · MTSDP](https://s3-us-west-2.amazonaws.com/files-hydra/Life%20Fitness/Diagrams/Manuals/MTSDP.PDF#page=3) | — |
| 蝴蝶机 · 挂片式 | `fly-plate` | 后倾分体背垫、两侧夹胸长臂和多角度握把，下方连杆牵引挂片臂。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-super-fly) | [原图](https://commons.wikimedia.org/wiki/File:Fly_machine.webp) |
| 蝴蝶机 · 插片式 | `fly-pin` | 双侧前臂垫向外张开，身后有靠背，转轴位于两肩上方。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Fly_machine.webp) |
| 反向飞鸟机 · 挂片式 | `reverse-plate` | 座位朝向胸垫，上方双转轴悬挂肘垫和握把，外侧摆臂挂片。 | [showmeweights.com](https://showmeweights.com/products/panatta-freeweight-special-super-peck-back) | — |
| 反向飞鸟机 · 插片式 | `reverse-pin` | 面对胸托坐下，两组起始握把靠近正前方，摆臂能向后打开。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
| 引体/双杠助力机 | `assisted` | 高横杆、双杠把手、上下台阶，中间有独立升降的助力跪垫。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Dip_and_pull-up_machine.jpg) |
| 推肩机 · 挂片式 | `shoulder-plate` | 靠背后侧为主转轴，握把在肩部两侧，向上推的力臂上有挂杆。 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) | — |
| 推肩机 · 插片式 | `shoulder-pin` | 靠背两侧的握把向上推，臂轴连接插销配重机构。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
| 侧平举机 · 挂片式 | `lateral-plate` | 靠近胸垫的双侧上臂滚垫，前侧摆臂上有挂片套筒。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | [原图](https://commons.wikimedia.org/wiki/File:Shoulder_Fly_Machine.jpg) |
| 侧平举机 · 插片式 | `lateral-pin` | 坐姿面朝胸垫，肩高双转轴下方有向外运动的肘垫。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Shoulder_Fly_Machine.jpg) |
| 二头弯举机 · 挂片式 | `curl-plate` | 肘轴在上臂垫低端，起始握把较低，配重杆与把手在轴的同侧。 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) | [原图](https://commons.wikimedia.org/wiki/File:Bicep_curl_machine.jpg) |
| 二头弯举机 · 插片式 | `curl-pin` | 上臂斜垫、低位的弯举握把与侧方配重塔。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | [原图](https://commons.wikimedia.org/wiki/File:Bicep_curl_machine.jpg) |
| 三头伸展机 · 挂片式 | `extension-plate` | 较高握把绕肘轴向下，配重片在轴的另一端。 | [truefitness.com](https://truefitness.com/products/pls-0900-triceps-extension/) | — |
| 三头伸展机 · 插片式 | `extension-pin` | 托垫支撑上臂，握把初始位置在前上方，伸肘向下。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-triceps-extension) | — |
| 坐姿臂屈伸机 · 挂片式 | `dips-plate` | 坐垫前有压腿垫，两侧下压握把和后侧挂片杆绕同一横轴转动。 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) | — |
| 坐姿臂屈伸机 · 插片式 | `dips-pin` | 平行握把在座位两侧，向下压，通过靠背后侧的轴带动配重。 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) | — |
| 直臂下拉机 · 挂片式 | `pullover-plate` | 肩部两侧是转轴，肘垫和横握杆高于肩，挂片杆位于靠背两侧。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 直臂下拉机 · 插片式 | `pullover-pin` | 弧形活动臂与肘垫连接上方横握杆，两侧转轴联动。 | [mdifitness.com](https://www.mdifitness.com/product/inspiration-pull-over/) | — |
| 耸肩机 · 挂片式 | `shrug-plate` | 两支带挂片套筒的抬升臂围出站位，平行握把在髋部两侧。 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) | — |
| 耸肩机 · 插片式 | `shrug-pin` | 坐姿款有双前臂托、肩垫和胸前支撑，配重在前方的塔内。 | [corefitsupply.com](https://corefitsupply.com/product/shrug-machine/) | — |

### 腿臀与核心器械

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 倒蹬机 | `legpress` | 踏板在斜轨滑架上，靠背固定在下端，挂片在滑架左右两侧。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | [原图](https://commons.wikimedia.org/wiki/File:Leg_press_machine.jpg) |
| 坐姿腿举机 · 挂片式 | `seatedpress-plate` | 两侧悬臂上端有支点，分体脚踏与配重套筒一起运动，背垫固定。 | [lifefitness.com](https://www.lifefitness.com/en-eu/catalog/strength-training/plate-loaded/plate-loaded-leg-press) | — |
| 坐姿腿举机 · 插片式 | `seatedpress-pin` | 座椅在两根水平导轨上，前方有固定大踏板，配重塔在侧方。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 哈克深蹲机 | `hack` | 踏板固定在底座上，双肩垫和靠背固定在同一个斜轨滑架。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | — |
| 腿屈伸机 · 挂片式 | `quad-plate` | 左右腿有独立小腿滚垫，挂片点在滚垫前方。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Leg_Extension.jpg) |
| 腿屈伸机 · 插片式 | `quad-pin` | 小腿前有一根低位横滚垫，摆臂从座位前沿向下延伸。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | [原图](https://commons.wikimedia.org/wiki/File:Leg_Extension.jpg) |
| 坐姿腿弯举机 · 挂片式 | `seatedcurl-plate` | 压腿垫在座位前缘，脚踝垫在伸出的摆臂端，片架在转轴的另一侧。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/plate-loaded-seated-leg-curl) | — |
| 坐姿腿弯举机 · 插片式 | `seatedcurl-pin` | 上方的大腿固定垫与向前伸的脚踝滚垫相互独立。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 俯卧腿弯举机 · 挂片式 | `lyingcurl-plate` | 分体后踝滚垫和外侧片架绕膝轴联动，前端为俯卧垫和握把。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | — |
| 俯卧腿弯举机 · 插片式 | `lyingcurl-pin` | 俯卧垫在髋部略高，踝滚筒高于末端。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 跪姿腿弯举机 · 挂片式 | `kneelcurl-plate` | 膝部支撑垫低于肘垫，弯举臂带独立挂片杆。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | — |
| 跪姿腿弯举机 · 插片式 | `kneelcurl-pin` | 前部托住前臂，中间有单膝支撑，后部为弯举滚垫。 | [atlantisstrength.com](https://atlantisstrength.com/gym-equipment/c118) | — |
| 臀推机 · 挂片式 | `hip-plate` | 肩部横凳与脚踏相对，软腰带跨在髋部，挂片位于两侧活动臂。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/hammer-strength-plate-loaded-glute-drive) | — |
| 臀推机 · 插片式 | `hip-pin` | 斜背垫靠近起始坐垫，髋部滚垫横跨两条侧臂。 | [bodykore.com](https://www.bodykore.com/product/gr624-selectorized-hip-thrust) | — |
| 髋内收机 · 挂片式 | `adduct-plate` | 内收设置下两腿外展，底座传动到座位后方的挂片臂。 | [skelcore.com](https://www.skelcore.com/products/pro-plus-2-0-plate-loaded-abductor-adductor) | — |
| 髋内收机 · 插片式 | `adduct-pin` | 双腿打开时两侧挡垫在大腿内侧，脚踏向两侧分开。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) | — |
| 髋外展机 · 挂片式 | `abduct-plate` | 外展设置下两脚踏平行接近，后方有挂片式配重机构。 | [skelcore.com](https://www.skelcore.com/products/pro-plus-2-0-plate-loaded-abductor-adductor) | [原图](https://commons.wikimedia.org/wiki/File:Hip_abductor_machine.jpg) |
| 髋外展机 · 插片式 | `abduct-pin` | 初始双腿靠近，挡垫在大腿外侧，背垫后倾。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) | [原图](https://commons.wikimedia.org/wiki/File:Hip_abductor_machine.jpg) |
| 后踢腿机 · 挂片式 | `kickback-plate` | 独立跪垫、托肘垫和单侧脚踏，挂片在另一侧摆臂。 | [static.precor.com](https://static.precor.com/sell-sheet/all/GPL/GPL0363-Kneeling-Glute-Isolator-DEU.pdf#page=1) | — |
| 后踢腿机 · 插片式 | `kickback-pin` | 胸垫前方有握把，脚踏沿低位导轨后移，支撑腿站立。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-glute) | — |
| 站姿提踵机 · 挂片式 | `calf-plate` | 双侧活动连杆下端挂片，前脚掌踩窄踏台，肩部承重。 | [realleader.co.uk](https://www.realleader.co.uk/products/standing-calf-raise-rs-1019) | — |
| 站姿提踵机 · 插片式 | `calf-pin` | 窄踏台保留脚跟下落空间，双肩垫在踏台上方，背后是配重塔。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |
| 坐姿提踵机 · 挂片式 | `seatcalf-plate` | 核对膝垫、提踵踏台、前端挂片和座下枢轴。 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) | [原图](https://commons.wikimedia.org/wiki/File:Seated_calf_machine.jpg) |
| 坐姿提踵机 · 插片式 | `seatcalf-pin` | 座垫、双压膝垫和窄脚踏上下相对，前方为插片塔。 | [gymleco.com](https://gymleco.com/products/345-seated-calf-press) | [原图](https://commons.wikimedia.org/wiki/File:Seated_calf_machine.jpg) |
| 驴式提踵机 · 挂片式 | `donkey-plate` | 前方分体肘托与后侧活动压髋垫分离，负重片在摆臂上。 | [panattasport.com](https://www.panattasport.com/en/free-weight-special/donkey-calf/) | — |
| 驴式提踵机 · 插片式 | `donkey-pin` | 上方调节杆连压髋垫，前脚掌踏台与前臂托形成俯身姿态。 | [myarsenalstrength.com](https://www.myarsenalstrength.com/strength-equipment/m-1/featured-m-1/m1-donkey-calf/) | — |
| 腰带深蹲机 | `belt` | 平台中缝的链条连接腰带和下方杠杆，扶手位于前方。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | — |
| 钟摆深蹲机 | `pendulum` | 高位铰点、长摆臂与肩背组件相连，下方为固定踏板。 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) | — |
| 西斯深蹲架 | `sissy` | 双踝前有滚筒，小腿后有立垫，底部有防滑站台。 | [titan.fitness](https://titan.fitness/products/scratch-dent-sissy-squat-machine-black) | [原图](https://commons.wikimedia.org/wiki/File:Sissy_squat_machine.jpg) |
| 硬拉机 · 挂片式 | `hinge-plate` | 活动臂绕后方高轴转动，前端高低两组握把与挂片杆相连。后侧另设存片杆。 | [strengthwarehouseusa.com](https://strengthwarehouseusa.com/products/muscle-d-plv2-deadlift-shrug) | — |
| 硬拉机 · 插片式 | `hinge-pin` | 双侧低位提拉臂围绕站台，后方配重塔与主转轴相连。 | [precor.com](https://www.precor.com/en-US/products/GSL0551) | — |
| 臀腿训练器 | `ghd` | 分体拱形髋垫、两层四个踝部滚垫、可调滑座和竖直足挡板。 | [roguefitness.com](https://www.roguefitness.com/rogue-abram-glute-ham-developer-2-0) | — |
| 卷腹机 · 挂片式 | `crunch-plate` | 靠背分为腰垫与活动背垫，手柄位于肩上方，两侧短摆臂装杠铃片。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-abdominal-oblique-crunch-1) | — |
| 卷腹机 · 插片式 | `crunch-pin` | 半躺式卷腹机以斜垫托腿，头侧双柄与踝部滚垫从两端向中间收拢。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-select-abdominal-crunch) | — |
| 转体机 · 挂片式 | `twist-plate` | 站姿双臂转体款，两侧独立挂片、握柄朝内。与坐姿插片转体的支撑姿势不同。 | [shop.lifefitness.com](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-combo-twist) | — |
| 转体机 · 插片式 | `twist-pin` | 坐姿款有左右大腿挡垫和上身限位架，握柄与座盘沿同一竖轴布置。 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) | — |
| 背伸机 · 挂片式 | `back-plate` | 上背大滚垫和低位腰托分开，摆臂另一端为外伸挂片杆。 | [primefitnessusa.com](https://www.primefitnessusa.com/products/plate-loaded-low-back-extension) | — |
| 背伸机 · 插片式 | `back-pin` | 座垫前侧为脚踏，背后下层腰托固定，上层滚垫跟随阻力臂转动。 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) | — |

### 小器械与功能训练

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 弹力带 | `band` | 闭合扁带，三圈展示不同宽度和阻力级别。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 健腹轮 | `wheel` | 单个宽轮、三根轮辐和贯穿轮芯的双侧防滑手柄。 | [roguefitness.com](https://www.roguefitness.com/ab-wheel) | [原图](https://commons.wikimedia.org/wiki/File:Ab_roller.webp) |
| 健身球 | `ball` | 大号充气球，表面有环形压纹，顶部留气塞。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 药球 | `med` | 小直径实心训练球，外层分区防滑，弧形接缝沿球面延伸。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 悬挂带 | `trx` | 上端单锚点分出两条可调织带，三角手柄下方各有一条脚环。 | [trxtraining.com](https://www.trxtraining.com/products/home-gym) | — |
| 吊环 | `rings` | 两只木质圆环分开悬挂，独立扁带绕过环顶并配调节扣。 | [roguefitness.com](https://www.roguefitness.com/rogue-wood-rings) | — |
| 泡沫轴 | `roller` | 两端可见硬质空心管，外侧是带凸纹的泡棉套。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 筋膜球 | `massage` | 单颗软木筋膜球，颗粒纹理，放大展示。与药球和大型健身球大小不同。 | [sunayoga.co.uk](https://sunayoga.co.uk/products/cork-massage-balls-10cm) | — |
| 训练棍 | `stick` | 长直木杆两端圆滑，无杠铃挂片套筒。 | [decathlon.mt](https://www.decathlon.mt/p/304999-227329-wooden-gym-mobility-bar.html) | — |
| 滑盘 | `slide` | 成对薄圆盘，一片朝上展示防滑面，另一片翻转展示光滑底。 | [decathlon.co.uk](https://www.decathlon.co.uk/p/mp/dual-sided-gliding-discs/fc2c4ad0-f800-48a7-bfd7-678675204ef3/c1) | — |
| 卷腕器 | `wrist` | 两侧握把共用中心卷筒，扁带末端有挂重扣。 | [roguefitness.com](https://www.roguefitness.com/gb/rogue-wrist-roller-eu) | — |
| 负重腰带 | `weight` | 承托腰垫两端各装金属环，负重链由交错的椭圆链节连接。 | [roguefitness.com](https://www.roguefitness.com/rogue-dip-belt) | — |
| 北欧挺固定器 | `nordic` | 低平台上有整块跪垫，末端用可调高度的横滚垫固定脚踝。 | [thetibbros.co.uk](https://thetibbros.co.uk/products/nordic-hamstring-bench) | — |
| 毛巾 | `towel` | 棉质毛巾部分卷起，侧边露出卷层和缝边。 | [decathlon.hr](https://www.decathlon.hr/p/170251-1736-rucnik-za-fitnes-90-x-50-cm-pamucni-crni.html) | — |
| 背包 | `bag` | 前侧为多层拉链口袋，背侧可见两根肩带和提手。 | [quadrabags.com](https://quadrabags.com/products/qx520-slxr-20-litre-daypack) | — |
| 跳绳 | `rope` | 细绳连接两端可转动的独立手柄，收纳时盘在一起。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 战绳 | `battle` | 大直径三股绳盘绕叠放，两端有独立包胶握段。 | [roguefitness.com](https://www.roguefitness.com/bodyweight-gymnastics/ropes/conditioning-ropes) | — |
| 攀爬绳 | `climb` | 自然纤维绳顶端编接成挂眼，下方余绳盘落地面。 | [roguefitness.com](https://www.roguefitness.com/climbing-ropes) | — |
| 雪橇 | `sled` | 两条低滑橇、中央竖向挂片柱、成对推杆和前方拖曳环。 | [roguefitness.com](https://www.roguefitness.com/es/dog-sled-1-2-eu) | [原图](https://commons.wikimedia.org/wiki/File:Tank_sled.webp) |
| 沙袋 | `sand` | 训练沙袋的加固织带绕包体一周，顶部和侧面配有多个提把。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 轮胎 | `tire` | 大尺寸翻胎用轮胎，中心贯穿、两排交错人字越野胎纹。 | [kulturistika.com](https://www.kulturistika.com/de/magazin/training/training-von-strongman-jirka-vytiska-tire-flip-3) | — |
| 大锤 | `hammer` | 体能训练用长柄锤，钝头横置，长直握把带防滑段。 | [roguefitness.com](https://www.roguefitness.com/gb/sisu-war-hammer-eu) | — |
| 敏捷梯 | `ladder` | 柔性双边带平铺地面，横向扁平踏档均匀排列。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | — |
| 肋木架 | `wallbars` | 靠墙立柱、水平木档、固定耳板和向外伸出的顶端横杆。 | [assets.roguefitness.com](https://assets.roguefitness.com/instructions/IS0240/IS0240_CUST_INSTR_V1) | [原图](https://commons.wikimedia.org/wiki/File:Wall_bars.webp) |
| 小栏架 | `hurdle` | 每个矮栏由一根弯管形成，回折底脚横放在地面上。 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) | [原图](https://commons.wikimedia.org/wiki/File:Agility_hurdles.webp) |

### 有氧与场地

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 跑步机 | `treadmill` | 连续跑带、两侧固定踩边和位于前端的电机罩。横向扶手下方带急停夹。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Treadmills.webp) |
| 健身单车 | `bike` | 后置飞轮和皮带罩、可调车把与坐垫、带脚套的相对曲柄。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/cardio/indoor-cycling/ic6-indoor-cycle) | [原图](https://commons.wikimedia.org/wiki/File:Stationary_bicycle.jpg) |
| 自行车 | `bicycle` | 双辐条轮、公路弯把和菱形车架，曲柄通过牙盘、链条、后飞轮与后轮相连。 | [static.giant-bicycles.com](https://static.giant-bicycles.com/pdf/giant-tcr-advanced-sl-1-en-in-4174.pdf#page=1) | — |
| 风阻单车 | `air` | 前置大叶片风扇外有防护网，两侧活动手柄通过下连杆连接脚踏。 | [roguefitness.com](https://www.roguefitness.com/rogue-echo-bike) | — |
| 划船机 | `rower` | 一条长滑轨配移动座位。拉柄、脚踏带和风阻轮集中在前端。 | [concept2.com](https://www.concept2.com/ergs/rowerg) | [原图](https://commons.wikimedia.org/wiki/File:Life_Fitness,_waterrower,_Spain,_2016.JPG) |
| 椭圆机 | `elliptical` | 后部飞轮的曲柄连接脚下长杆，另一端连到前方摇臂，左右脚踏前后错开。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Gold%27s_Gym_Stride_Trainer_300_Elliptical.JPG) |
| 垂直攀爬机 | `climber` | 倾斜窄立柱上有左右滑动把手和脚踏，腰部另设一对固定扶手。 | [versaclimber.com](https://versaclimber.com/wp-content/uploads/2024/09/TSM_Manual_Sept_2024.pdf) | — |
| 爬楼机 | `stairs` | 多级踏步沿斜面连续排列，两侧是随台阶上扬的固定栏杆。 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) | [原图](https://commons.wikimedia.org/wiki/File:Stair_stepper.webp) |
| 弧线滑步机 | `arc` | 前置阻力轮、外拱机架，每块踏板由两根平行摆杆从上部悬挂。 | [lifefitness.com](https://www.lifefitness.com/en-us/catalog/cybex/cybex-products/cybex-r-series-total-body-arc-trainer) | — |
| 滑雪机 | `ski` | 立柱上端分叉，左右各有一根拉绳和握柄，底部是风阻轮与站立板。 | [blkboxfitness.com](https://www.blkboxfitness.com/products/ski-erg-with-floor-stand) | — |
| 泳池 | `pool` | 六条泳道、五根分隔浮线，池底有方向标记，起点有出发台，长边设扶梯。 | [archiexpo.com](https://www.archiexpo.com/prod/myrtha-pools/product-52604-2420382.html) | — |

### 配重特写

| 器材 | 场景 | 识别与核对要点 | 结构参考 | 实拍 |
| --- | --- | --- | --- | --- |
| 配重特写 · 挂片式 | `detail-plate` | 活动臂的挂杆上套有独立配重片。 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) | — |
| 配重特写 · 插片式 | `detail-pin` | 配重块沿双导杆滑动，选重插销横向插入配重片。 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) | — |
