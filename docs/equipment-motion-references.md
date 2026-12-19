# 动作和器材的实机参照

基于 `release-1072-20261219-r3` 的 1,072 个动作主版，按动作编号回查 `revision-3` 的《修订核验》《本轮器械参照》《实机核对》《合并核验》和快照的 `sources.json`，再用 [器材索引](equipment-review.md) 核对动作允许的器材和配重。第二机位与备选机型未参与判定。

最新一批有 387 个主版，284 个记录了厂商链接，涉及 38 个产品页。余下 103 个没有该批次记录的实机来源。此前的修订再提供 189 个带链接的独立主版。合并时按动作编号去重，下斜史密斯卧推在两份表中都有记录，计一次。累计 669 个改过的主版里有 473 个带链接，涉及 93 个产品页，另有 403 个主版沿用旧片。

**每个来源只约束它实际说明的部件。** 动作生成脚本会按名称、器材组等匹配产品页。链接能追溯参照选择，不能直接证明建模时按该产品逐件还原。先核对总表、成片与产品的受力方式、支点、握把、支撑面和配重。没有直接依据时，沿用原有模型和文献。对照以结构识别为目的，尺寸和档位不作为用户训练参数。

## 这次改动的六张器材图

| 器材 | 来源和判定 | 最新批次 / 此前修订 |
| --- | --- | --- |
| 下斜凳 | [Life Fitness Adjustable Decline Bench](https://shop.lifefitness.com/products/life-fitness-adjustable-decline-bench) 的膝、踝滚垫分开，中间留起身扶手，弧形调节板置于凳下。 | 8 / 0 |
| 可调上斜凳 | [Rogue Adjustable Bench 3.0](https://www.roguefitness.com/rogue-adjustable-bench-3-0) 的靠背十档、座垫三档、后轮和提把。示意采用 45° 靠背、15° 座垫。 | 9 / 1 |
| 弹力带 | [Rogue Monster Bands](https://www.roguefitness.com/rogue-monster-bands) 与 [Loop Bands](https://www.roguefitness.com/rogue-loop-bands) 同图展示，区分长环与短环。 | 15 / 0 |
| 泡沫轴 | [Rogue High Density Foam Roller](https://www.roguefitness.com/rogue-high-density-foam-roller) 的短款，平滑实心端面和细颗粒发泡表面。 | 2 / 0 |
| 沙袋 | [Rogue Strongman Sandbags](https://www.roguefitness.com/rogue-strongman-sandbags) 与当前唯一的沙袋搬运动作对应。保留袋口缝边及拉链盖，取消六个额外提把。 | 1 / 0 |
| 坐姿平推机 · 插片式 | [Life Fitness Insignia Chest Press](https://shop.lifefitness.com/products/insignia-series-chest-press) 的底部双转轴、胸前横握把、侧塔和独立头枕。仅匹配水平推胸。 | 0 / 1 |

以上按动作主版直接指向实机的记录计，共 37 个。图为器材目录共享资源，同项下的其他动作也会看到新图。未改动动作文件、匹配要求、配重限制、登记项与训练记录。

## 排除与保留

- 最新批次中 35 个主版直接参照了这次重建的机型，10 个与原图引用相同产品页，230 个保留原图。另有 9 个产品引用不采用，103 个没有可用的主版引用。
- 直臂支撑、悬垂高翻、膝下悬垂高翻都记录了 [X-43M 引体横杆](https://www.roguefitness.com/x-43m-multi-grip-crossmember)，对应器材分别为双杠、杠铃、杠铃。凳上背伸保持的登记项为山羊凳。三项坐姿拉伸或侧屈不强制平凳，哑铃提踵和哑铃杰斐逊卷曲不强制垫块。这九项仍以总表为准。
- 此前修订中的器械直臂下拉、普通器械臀推主画面有插片塔，产品页分别指向 [挂片上拉机](https://shop.lifefitness.com/products/hammer-strength-plate-loaded-pullover) 与 [挂片臀推机](https://www.lifefitness.com/en-us/catalog/strength-training/plate-loaded/hammer-strength-plate-loaded-glute-drive)。不把配重形式互换。另一个明确标为挂片式的臀推动作单独处理。
- 上斜、下斜推胸不能共用水平机的摆臂。跪姿腿弯举不能采用俯卧机的支撑垫。单柱拉索不能确定划船机的脚踏与座位。内收外展、弯举伸展、夹胸反向飞鸟仍保留三张两用卡及各自的功能视图。
- 壶铃、六角哑铃、悬挂带等原图已能体现主要握持和支撑特征。即使简化动作画面有所不同，也继续沿用原图。

## 最新一批的 38 条来源

下表的数量按原始记录统计，含上面排除的 9 项。产品名指向记录中的链接。各地区产品页可用性会变化，并非所有链接都能独立证明具体型号。

| 记录的产品 | 动作数 | 处理依据 |
| --- | ---: | --- |
| [Rogue Rubber Hex Dumbbells](https://www.roguefitness.com/rogue-rubber-hex-dumbbell-sets) | 65 | 六角端头与短直握把已具备。动作中简化的圆形配重头不反推实物。 |
| [Rogue Kettlebell E-Coat](https://www.roguefitness.com/rogue-kettlebell-e-coat) | 49 | 保留平底配重体和一体式环柄。 |
| [TRX Pro](https://www.trxtraining.com/products/pro) | 25 | 吊点、调节带、手握环和脚环已具备。 |
| [Rogue Flat Utility Bench 2.0](https://www.roguefitness.com/rogue-flat-utility-bench-2-0) | 18 | 只参考平面支撑。平凳不能替代山羊凳，也不为徒手动作增加必需器材。 |
| [Rogue Ohio Bar Stainless Steel](https://www.roguefitness.com/the-ohio-bar-stainless-steel) | 14 | 仅能对照长直杆和套筒，杠铃片、卡箍按原图。 |
| [Rogue X-43M Multi-Grip Crossmember](https://www.roguefitness.com/x-43m-multi-grip-crossmember) | 12 | 横杆只用于悬挂类支撑，不据此修改杠铃或双杠。 |
| [Rogue Monster Bands](https://www.roguefitness.com/rogue-monster-bands) | 11 | 外圈示意长阻力带，内圈并列短环带供区分。 |
| [Rogue Adjustable Bench 3.0](https://www.roguefitness.com/rogue-adjustable-bench-3-0) | 9 | 靠背十档、座垫三档，补调节支架与滚轮，保留前提把。 |
| [Rogue Curl Bar](https://www.roguefitness.com/rogue-curl-bar) | 8 | 曲杆两侧斜握区和直套筒已具备。 |
| [Life Fitness Adjustable Decline Bench](https://www.lifefitness.com/en-gb/catalog/strength-training/benches/life-fitness-adjustable-decline-bench) | 8 | 分体膝、踝滚垫和中间扶手，补弧形档板、插销与滚轮。 |
| [DC Blocks Flat Top](https://www.roguefitness.com/dc-blocks-flat-top) | 8 | 小垫块和跳箱高度、用途有差别，保留原跳箱。 |
| [Rogue Calibrated KG Steel Plates](https://www.roguefitness.com/rogue-calibrated-kg-steel-plates) | 6 | 钢制薄片和原有配重片有差别，保留通用圆片。 |
| [Rogue Wood Rings](https://www.roguefitness.com/rogue-wood-rings) | 5 | 两边同源，保留木环与独立吊带。 |
| [Rogue Monster Lite Matador](https://www.roguefitness.com/gb/rogue-monster-lite-matador-eu) | 4 | 架上双杠附件不能替代独立双杠的支撑架。 |
| [Rogue Post Landmine](https://www.roguefitness.com/post-landmine) | 4 | 对照万向节及插筒，保留原底座。 |
| [TheraBand Pro Series Exercise Ball](https://theraband.com/products/theraband-pro-series-exercise-ball) | 4 | 保留大直径充气球，不照搬动作示意的表面配色。 |
| [Rogue Loop Bands](https://www.roguefitness.com/rogue-loop-bands) | 4 | 内圈示意短环带，区别于踩住或固定的长带。 |
| [Rogue Wood Plyoboxes](https://www.roguefitness.com/rogue-wood-plyoboxes) | 3 | 木箱与软包跳箱都能说明登阶，保留原软包款。 |
| [Rogue Dog Sled 1.2](https://www.roguefitness.com/gb/dog-sled-1-2-eu) | 3 | 推杆、挂片柱与牵引端已有对应，绳带为可拆附件。 |
| [Rogue TB-2 Trap Bar](https://www.roguefitness.com/rogue-tb-2-trap-bar) | 2 | 原图与动作同源，保留闭合六角框架和两档中立握把。 |
| [GORUCK Rucker 5.0](https://www.roguefitness.com/goruck-rucker-5-0) | 2 | 只对照包顶提把，保留原背包和肩带。 |
| [Gliding Discs](https://www.performbetter.com/Gliding-Discs/) | 2 | 保留一对圆盘和双面材质。 |
| [Rogue Battle Rope](https://www.roguefitness.com/rogue-battle-rope) | 2 | 保留双绳、末端包胶和中段绕挂结构。 |
| [Rogue High Density Foam Roller](https://www.roguefitness.com/rogue-high-density-foam-roller) | 2 | 对照 18 英寸实心泡沫轴，改为封闭端面和细颗粒表面。 |
| [Hammer Strength Back Extension](https://www.lifefitness.com/en-us/catalog/strength-training/benches/hammer-strength-back-extension) | 1 | 髋垫与踝部支撑已具备。 |
| [Rogue Seal Row Bench](https://www.roguefitness.com/rogue-seal-row-bench) | 1 | 高脚俯卧划船凳与通用平凳不同，保留原平凳。 |
| [Rogue Indy T-Bar Row Kit](https://www.roguefitness.com/rogue-indy-t-bar-row-kit) | 1 | 套件含额外握把，不能代替独立地雷管。 |
| [Rogue Crown Pull-Up Bar](https://www.roguefitness.com/rogue-crown-pull-up-bar) | 1 | 多握把附件仅作握姿参考，保留原单杠架。 |
| [AbMat Preacher Pad](https://www.roguefitness.com/abmat-preacher-pad) | 1 | 独立斜托垫与带座椅的牧师凳不同，保留整凳。 |
| [Life Fitness Dip / Leg Raise](https://www.lifefitness.com/en-us/catalog/strength-training/benches/life-fitness-dip-leg-raise) | 1 | 前臂垫、靠背及握把都在原图中。 |
| [Rogue Monster Stall Bar](https://www.roguefitness.com/rogue-monster-stall-bar) | 1 | 只参照梯档。墙面固定与独立支架不能互换。 |
| [Mirafit Sissy Squat Bench](https://mirafit.co.uk/mirafit-sissy-squat-bench.html) | 1 | 踝前滚垫、小腿后靠垫和踏板已具备。 |
| [Rogue Climbing Ropes](https://www.roguefitness.com/climbing-ropes) | 1 | 两边同源，保留长绳与上端固定结构。 |
| [Rogue Wrist Roller](https://www.roguefitness.com/gb/rogue-wrist-roller-eu) | 1 | 两边同源，保留横握杆、卷带和末端挂点。 |
| [SISU War Hammer](https://www.roguefitness.com/gb/sisu-war-hammer-eu) | 1 | 两边同源，保留长柄和锤头。轮胎另作对照。 |
| [Rogue Strongman Sandbags](https://www.roguefitness.com/rogue-strongman-sandbags) | 1 | 动作仅需抱持。换为无握把的圆筒袋，保留缝边和贴合式填充口盖。 |
| [Escape TIYR](https://escapefitness.com/us/tiyr) | 1 | 专用翻举器和轮胎有所不同，保留带胎纹的原图。 |
| [Therabody Wave Solo](https://www.therabody.com/products/wave-solo) | 1 | 振动按摩球和普通筋膜球功能有别，保留软木球。 |
