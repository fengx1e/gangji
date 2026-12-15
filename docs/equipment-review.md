# 我的健身房 · 器材结构复核

95 类器材中有 34 类采用实拍，61 类使用 AI 生成示意图。照片的作者、原始文件、许可版本和处理方式见[实拍清单](../android/src/main/assets/licenses/gear-photos.txt)。下表记录同类器材的结构参照，实拍机型可能与参照品牌不同。图中部件的尺寸、连接方式和运动轨迹未经实机验证，不能用作安装或使用说明。标为「仅类别」的 9 项只检查了大类外观。

## 判断依据

先看使用者所在位置，再看支撑垫、握把、脚踏和活动臂的相对位置。最后单独判断配重。架子上出现杠铃片，有可能只是存放用的挂杆。若无法确认，登记时可以选择「不区分」。

| 重点项目 | 复核与修改 |
| --- | --- |
| 下斜推胸机 | 原图容易被认成带固定腿垫的下斜凳。改用直立座椅和独立推臂示例。座椅角度不能单独证明推举方向，仍需查看机身标牌。见 [Life Fitness 下斜推胸机](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press)。 |
| 三头伸展机、器械划船机 | 前者突出斜放的上臂托垫与转动握把，后者突出座位和握把之间的胸垫。见 [Life Fitness 目录中 SS-TE 和 SS-RW](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)。 |
| 髋内收机、髋外展机 | 静态照片中的挡垫间距不足以判断动作方向。提示区分挡垫接触大腿的哪一侧，能切换的机型可以两项都选。见 [Life Fitness 两用机](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor)。 |
| 后踢腿机、驴式提踵机 | 分开检查膝部支撑、活动脚踏和髋部承重垫，避免将两种前倾支撑的机器混淆。见 [Precor GPL0363](https://static.precor.com/sell-sheet/all/GPL/GPL0363-Kneeling-Glute-Isolator-DEU.pdf#page=1) 和 [Panatta Donkey Calf](https://www.panattasport.com/en/free-weight-special/donkey-calf/)。 |

## 图片与登记

31 类保留挂片、插片、两种都有和不区分四个登记选项。其中 8 类展示实拍，5 类展示两款整机示意，其余 18 类展示一种整机示意。两种配重特写通用，不能据此推断某款设备一定有两个版本。原有场地数据、动作匹配和备份格式保持不变。

实拍按器材代码存入 `gear-photos/`，登记配重不会替换实拍。照片只表示器材类别，不能据图自动决定用户所在场地的配重方式。在 `gear-photos.js` 和 `licenses/gear-photos.txt` 中同时登记来源，并在 `gyms.css` 内声明本地图片。Android 直接读取 WebP，鸿蒙和预览构建时在样式中内嵌图片。

图集与有效格位在 `gear-art.js` 中维护，已停用的格位用短横线占位，以免改变其他图片的位置。54 条识别提示在 `gear-guide.js` 中维护。更换图片后需核对缩略图和放大图，并运行 `node harmony/test/schedule-gym.cjs` 验证选择、保存和窄屏布局。

## 分类索引

「实拍」表示使用现场照片，作者链接指向原始文件。「换图」和「保留」分别表示上一轮结构复核中替换和沿用的示意图。LF / HS 指 Life Fitness 和 Hammer Strength，PDF 页码按文件顺序计。链接仅供查阅，应用离线可用。

### 自由重量

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 哑铃 | 实拍 | [Singlespeedfahrer](https://commons.wikimedia.org/wiki/File:Kurzhanteln_2_x_15_kg_2v2.jpg) | [LF / HS · PDF 100](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=100) |
| 杠铃套装 | 实拍 | [Tomáš Pilík](https://commons.wikimedia.org/wiki/File:Olympic_barbell.jpg) | [LF / HS · PDF 104](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=104) |
| 杠铃片 | 实拍 | [Santeri Viinamäki](https://commons.wikimedia.org/wiki/File:Weight_plates_in_gym_20180112.jpg) | [LF / HS · PDF 102](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=102) |
| 曲杆 | 实拍 | [SAgbley](https://commons.wikimedia.org/wiki/File:Curl_Bar_weight.jpg) | [LF / HS · PDF 101](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=101) |
| 壶铃 | 实拍 | [Knuckles](https://commons.wikimedia.org/wiki/File:Competition_kettlebell_16_kilo.jpg) | [LF / HS · PDF 105](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=105) |
| 六角杠 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Hex_bar.webp) | [Rogue · TB-2](https://www.roguefitness.com/rogue-tb-2-trap-bar) |
| 安全深蹲杠 | 实拍 | [RickyBennison](https://commons.wikimedia.org/wiki/File:A_squat_safety_bar.jpg) | [Rogue · 安全杠](https://www.roguefitness.com/theindex/movement-library/why-every-athlete-can-benefit-from-the-safety-squat-bar) |
| 地雷管 | 保留 | 外观示例 | [Rogue · 地雷管](https://assets.roguefitness.com/instructions/IS0081/IS0081_CUST_INSTR_V1) |

### 训练架与凳

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 平板凳 | 实拍 | [Santeri Viinamäki](https://commons.wikimedia.org/wiki/File:Weight_lifting_bench_20180112.jpg) | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) |
| 可调上斜凳 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Weight_benches.webp) | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) |
| 下斜凳 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Negative_bench.jpg) | [LF / HS · PDF 92](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=92) |
| 深蹲/卧推架 | 实拍 | [Benjamín Núñez González](https://commons.wikimedia.org/wiki/File:Life_Fitness,_Barbell,_Spain,_2016.JPG) | [LF / HS · PDF 86](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=86) |
| 史密斯机 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Smith_machine.webp) | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) |
| 牧师凳 | 保留 | 外观示例 | [Life Fitness · PDF 24](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=24) |
| 单杠 | 保留 | 外观示例 | [Rogue · 单杠](https://www.roguefitness.com/bodyweight-gymnastics/rpg-pullup-system/wall-mounted) |
| 双杠 | 保留 | 外观示例 | [Rogue · 双杠](https://www.roguefitness.com/rogue-rigs-racks/accessories/dip-bars-accessories) |
| 举腿架 | 保留 | 外观示例 | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) |
| 罗马椅 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Back_extension_bench.webp) | [LF / HS · PDF 40](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=40) |
| 跳箱/踏板 | 保留 | 外观示例 | [LF / HS · PDF 106](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=106) |

### 绳索与上肢器械

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 龙门架/绳索站 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Weight_machine.webp) | [LF / HS · PDF 46](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=46) |
| 高位下拉机 | 实拍 | [Aliva Sahoo](https://commons.wikimedia.org/wiki/File:Back_Pull_down.jpg) | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) |
| 坐姿绳索划船机 | 保留 | 外观示例 | [Life Fitness · 低位绳索站](https://shop.lifefitness.com/products/signature-series-multi-colored-multi-jungle-mj4-outlet)、[LF / HS · PDF 36](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=36) |
| 器械划船机 | 实拍 | [Aliva Sahoo](https://commons.wikimedia.org/wiki/File:Back_Machine.jpg) | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)、[LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) |
| T杠划船机 | 换图 | 挂片示例 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74)、[Hammer Strength · T 杠](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-t-bar-row) |
| 平板推胸机 | 保留 | 两款整机 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) |
| 上斜推胸机 | 换图 | 挂片示例 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73) |
| 下斜推胸机 | 换图 | 挂片示例 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72)、[Life Fitness · 下斜推胸](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/life-fitness-decline-chest-press)、[LF / HS · PDF 37](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=37) |
| 蝴蝶机 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Fly_machine.webp) | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) |
| 反向飞鸟机 | 换图 | 插片示例 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 36](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=36) |
| 引体/双杠助力机 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Dip_and_pull-up_machine.jpg) | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80) |
| 推肩机 | 换图 | 两款整机 | [LF / HS · PDF 73](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=73)、[LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 37](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=37) |
| 侧平举机 | 实拍 | [Aliva Sahoo](https://commons.wikimedia.org/wiki/File:Shoulder_Fly_Machine.jpg) | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) |
| 二头弯举机 | 实拍 | [Aliva Sahoo](https://commons.wikimedia.org/wiki/File:Bicep_curl_machine.jpg) | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) |
| 三头伸展机 | 换图 | 插片示例 | [LF / HS · PDF 80](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=80)、[Life Fitness · 三头伸展](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-triceps-extension)、[LF / HS · PDF 36](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=36) |
| 坐姿臂屈伸机 | 换图 | 两款整机 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74)、[Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) |
| 直臂下拉机 | 换图 | 挂片示例 | [LF / HS · PDF 72](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=72) |
| 耸肩机 | 换图 | 挂片示例 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) |

### 腿臀与核心器械

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 倒蹬机 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Leg_press_machine.jpg) | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) |
| 坐姿腿举机 | 保留 | 插片示例 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) |
| 哈克深蹲机 | 保留 | 外观示例 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) |
| 腿屈伸机 | 实拍 | [Aliva Sahoo](https://commons.wikimedia.org/wiki/File:Leg_Extension.jpg) | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81)、[LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) |
| 坐姿腿弯举机 | 换图 | 插片示例 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) |
| 俯卧腿弯举机 | 换图 | 两款整机 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81)、[LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) |
| 跪姿腿弯举机 | 换图 | 挂片示例 | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76)、[LF / HS · PDF 37](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=37) |
| 臀推机 | 换图 | 两款整机 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75)、[Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)、[Hammer Strength · 臀推](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/hammer-strength-plate-loaded-glute-drive) |
| 髋内收机 | 换图 | 插片示例 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)、[Life Fitness · 两用机](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) |
| 髋外展机 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Hip_abductor_machine.jpg) | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17)、[Life Fitness · 两用机](https://www.lifefitness.com/en-us/catalog/strength-training/selectorized/insignia-series-hip-abductor-adductor) |
| 后踢腿机 | 换图 | 挂片示例 | [Precor · PDF 1](https://static.precor.com/sell-sheet/all/GPL/GPL0363-Kneeling-Glute-Isolator-DEU.pdf#page=1) |
| 站姿提踵机 | 保留 | 插片示例 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) |
| 坐姿提踵机 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Seated_calf_machine.jpg) | [LF / HS · PDF 76](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=76) |
| 驴式提踵机 | 换图 | 插片示例 | [Panatta · 支撑点](https://www.panattasport.com/en/free-weight-special/donkey-calf/) |
| 腰带深蹲机 | 换图 | 外观示例 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) |
| 钟摆深蹲机 | 保留 | 外观示例 | [LF / HS · PDF 75](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=75) |
| 西斯深蹲架 | 实拍 | [Teemeah](https://commons.wikimedia.org/wiki/File:Sissy_squat_machine.jpg) | [Titan · 深蹲架](https://titan.fitness/products/scratch-dent-sissy-squat-machine-black) |
| 硬拉机 | 保留 | 挂片示例 | [LF / HS · PDF 78](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=78) |
| 臀腿训练器 | 换图 | 外观示例 | [LF / HS · PDF 74](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=74) |
| 卷腹机 | 换图 | 插片示例 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) |
| 转体机 | 换图 | 插片示例 | [Life Fitness · PDF 17](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=17) |
| 背伸机 | 换图 | 插片示例 | [LF / HS · PDF 81](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=81) |

### 小器械与功能训练

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 弹力带 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 健腹轮 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Ab_roller.webp) | [Rogue · 健腹轮](https://www.roguefitness.com/ab-wheel) |
| 健身球 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 药球 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 悬挂带 | 保留 | 外观示例 | [TRX · 悬挂带](https://www.trxtraining.com/pages/product-safety) |
| 吊环 | 保留 | 外观示例 | [Rogue · 吊环](https://www.roguefitness.com/rogue-wood-rings) |
| 泡沫轴 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 筋膜球 | 保留 | 仅类别 | [Decathlon · 同类产品](https://www.decathlon.co.uk/sports/fitness-gym/recovery-massage-equipment) |
| 训练棍 | 保留 | 仅类别 | [Decathlon · 同类产品](https://www.decathlon.co.uk/p/wooden-gym-and-mobility-bar/304999/c414m8526538) |
| 滑盘 | 保留 | 仅类别 | [Decathlon · 同类产品](https://www.decathlon.co.uk/p/mp/dual-sided-gliding-discs/fc2c4ad0-f800-48a7-bfd7-678675204ef3/c1) |
| 卷腕器 | 保留 | 外观示例 | [Rogue · 卷腕器](https://www.roguefitness.com/gb/rogue-wrist-roller-eu) |
| 负重腰带 | 保留 | 外观示例 | [Rogue · 负重腰带](https://www.roguefitness.com/rogue-dip-belt) |
| 北欧挺固定器 | 保留 | 仅类别 | [Titan · 固定滚垫](https://titan.fitness/products/t-2-series-rack-mounted-leg-roller)、[Hammer Strength · 同类支撑](https://www.lifefitness.com/en-eu/catalog/strength-training/plate-loaded/plate-loaded-assisted-nordic-ham) |
| 毛巾 | 保留 | 仅类别 | [Decathlon · 同类产品](https://www.decathlon.co.uk/sports/fitness-gym/gym-towels) |
| 背包 | 保留 | 仅类别 | [Decathlon · 同类产品](https://www.decathlon.co.uk/p/mp/slx-20l-backpack-black/d435dea6-9838-4ad0-8108-216c798bee22/c1) |
| 跳绳 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 战绳 | 保留 | 外观示例 | [Rogue · 战绳](https://www.roguefitness.com/bodyweight-gymnastics/ropes/conditioning-ropes) |
| 攀爬绳 | 保留 | 外观示例 | [Rogue · 攀爬绳](https://www.roguefitness.com/climbing-ropes) |
| 雪橇 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Tank_sled.webp) | [Rogue · 雪橇](https://assets.roguefitness.com/instructions/IS0112/IS0112_CUST_INSTR_V1) |
| 沙袋 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 轮胎 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 大锤 | 保留 | 仅类别 | [Rogue · 训练锤](https://www.roguefitness.com/gb/sisu-war-hammer-eu) |
| 敏捷梯 | 保留 | 外观示例 | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |
| 肋木架 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Wall_bars.webp) | [Rogue · 肋木架](https://assets.roguefitness.com/instructions/IS0240/IS0240_CUST_INSTR_V1) |
| 小栏架 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Agility_hurdles.webp) | [Life Fitness · PDF 34](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=34) |

### 有氧与场地

| 器材 | 图片 | 展示方式 | 参照 |
| --- | --- | --- | --- |
| 跑步机 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Treadmills.webp) | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) |
| 健身单车 | 实拍 | [Kirk](https://commons.wikimedia.org/wiki/File:Stationary_bicycle.jpg) | [Life Fitness · PDF 13](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=13) |
| 自行车 | 保留 | 仅类别 | [Giant · 公路车](https://static.giant-bicycles.com/pdf/giant-tcr-advanced-sl-1-en-in-4174.pdf#page=1) |
| 风阻单车 | 保留 | 外观示例 | [LF / HS · PDF 98](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=98) |
| 划船机 | 实拍 | [Benjamín Núñez González](https://commons.wikimedia.org/wiki/File:Life_Fitness,_waterrower,_Spain,_2016.JPG) | [LF / HS · PDF 30](https://www.fitnessbrands.com/wp-content/uploads/2026/04/katalog-lf-hs_en_dub_sd_commercialcatalog_2026_low-res.pdf#page=30) |
| 椭圆机 | 实拍 | [Dwight Burdette](https://commons.wikimedia.org/wiki/File:Gold%27s_Gym_Stride_Trainer_300_Elliptical.JPG) | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) |
| 垂直攀爬机 | 保留 | 外观示例 | [VersaClimber · TSM](https://versaclimber.com/wp-content/uploads/2024/09/TSM_Manual_Sept_2024.pdf) |
| 爬楼机 | 实拍 | [Wikideas1](https://commons.wikimedia.org/wiki/File:Stair_stepper.webp) | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) |
| 弧线滑步机 | 换图 | 外观示例 | [Life Fitness · PDF 8](https://www.lifefitness.com.au/sb-assets/292045577297161/x/cfb4d56763/life-fitness-catalogue-2024-web.pdf#page=8) |
| 滑雪机 | 保留 | 外观示例 | [Concept2 · SkiErg](https://www.concept2.com/support/skierg/skierg/manuals-and-schematics) |
| 泳池 | 保留 | 仅类别 | [Myrtha · 泳池](https://www.myrthapools.com/eu-en/projects/complexe-aquatique-desjardins/) |
