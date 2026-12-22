"""Product links for human inspection only. Never dereference or import vendor media."""
SITE = "https://www.lifefitness.com/en-us/catalog/strength-training/"
SERIES = SITE + "selectorized/insignia-series-"
SHOP = "https://shop.lifefitness.com/products/"
REFERENCES = {}


def assign(keys, url, detail):
    for key in keys.split():
        if key in REFERENCES:
            raise ValueError(key)
        REFERENCES[key] = (url, detail)


assign("machine-chest-press incline-machine-chest-press decline-machine-chest-press "
       "lever-incline-single-arm-chest-press", SHOP + "insignia-series-chest-press",
       "推胸机的低位支轴和弯管推臂。上斜、下斜和单侧版本按各自的推举方向调整。")
assign("machine-neutral-row machine-underhand-row lyd_0173", SERIES + "row",
       "胸托在前，划臂由低位支轴驱动，横梁绕开双脚。")
assign("lyd_0205 selectorized-overhead-press-machine", SHOP + "insignia-series-shoulder-press",
       "推肩机后置横梁、靠背与左右独立推臂。")
assign("machine-dips", SHOP + "insignia-series-triceps-press",
       "前置转轴和向下运动的双侧握把。")
assign("machine-pec-fly reverse-pec-deck", SERIES + "pectoral-fly-rear-deltoid",
       "双向蝴蝶机的立柱、顶梁和两侧垂直转轴。")
assign("lyd_0308 machine-preacher-curl", SHOP + "insignia-series-biceps-curl",
       "弯举机肘部承托和转轴位置。牧师凳版采用向前倾斜的肘托。")
assign("machine-tricep-extension", SERIES + "triceps-extension", "坐姿肘关节伸展的托臂与转轴。")
assign("machine-lateral-raise", SERIES + "lateral-raise",
       "肘垫和肩部转轴的关系。本动作按站姿配置。")
assign("lever-lateral-wide-pulldown", SERIES + "pulldown", "分动式下拉臂和压腿滚垫。")
assign("ex_0007", SERIES + "dual-axis-pulldown",
       "独立手柄下拉机。自建版本使用一条连续绳和动滑轮，左右共用一组配重。")
assign("lyd_0045 machine-assisted-pull-up", SITE + "selectorized/hammer-strength-select-assist-dip-chin",
       "助力机的膝托、脚踏和反向升降的配重。")
assign("machine-hip-abduction machine-hip-adduction", SERIES + "hip-abduction",
       "髋关节训练器的膝垫和随动脚踏。内收与外展分别使用大腿内外侧的承托。")
assign("lyd_0461 machine-leg-extension", SERIES + "leg-extension", "膝关节轴心、小腿前侧的滚垫和调节座椅。")
assign("cable-single-leg-laying-leg-curl lying-leg-curl ex_0582", SERIES + "leg-curl",
       "膝关节轴心和脚踝后的滚垫。单腿与跪姿按各自支撑位置调整。")
assign("seated-leg-curl", SHOP + "insignia-series-seated-leg-curl", "大腿压垫与脚踝后的旋转负重滚垫。")
assign("machine-horizontal-leg-press single-leg-press horizontal-leg-press-calf-press leg-press-calf-raise",
       SERIES + "seated-leg-press", "腿举机的滑座和踏板。提踵版根据动作调整滑轨角度、前掌位置和行程。")
assign("standing-calf-raise-machine standing-calf-raise-machine-shrug",
       SHOP + "hammer-strength-select-standing-calf", "站立提踵机的肩托、踏台和活动臂。")
assign("calf-raise-seated machine-seated-calf-raises", SITE + "plate-loaded/plate-loaded-seated-calf-raise",
       "参考坐姿提踵的膝垫和前脚掌支点。此处展示插片备选版。")
assign("machine-lat-pullover", SHOP + "hammer-strength-plate-loaded-pullover",
       "参考肘垫、头顶握杆和肩部转轴。自建版本使用插片。")
assign("machine-back-extension", SERIES + "back-extension", "背部滚垫与固定脚踏。")
assign("machine-crunch", SHOP + "insignia-series-abdominal", "卷腹机前侧支撑、固定脚踝和髋部轴心。")
assign("selectorized-torso-rotation-machine", SERIES + "torso-rotation", "旋转坐垫和固定胸托。")
assign("glute-kickback-machine", SHOP + "insignia-series-glute", "单侧蹬板与前臂支撑。")
assign("machine-hip-thrust", SITE + "plate-loaded/hammer-strength-plate-loaded-glute-drive",
       "参考髋部受力、背部支点与踏台。自建版本使用插片。")
assign("belt-squat", SITE + "plate-loaded/hammer-strength-plate-loaded-belt-squat",
       "参考腰带深蹲的踏台和扶手。此处展示绳索连接腰带的插片备选版。")
