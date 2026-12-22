"""Manufacturer references for shape and function only. No imported artwork or parts."""

ROGUE = "https://www.roguefitness.com/"
BENCH = "https://www.lifefitness.com/en-us/catalog/strength-training/benches/"

PRODUCTS = {
    "flat": ROGUE + "rogue-flat-utility-bench-2-0",
    "adjustable": ROGUE + "rogue-adjustable-bench-3-0",
    "preacher": ROGUE + "abmat-preacher-pad",
    "seal": ROGUE + "rogue-seal-row-bench",
    "decline": BENCH.replace("en-us", "en-gb") + "life-fitness-adjustable-decline-bench",
    "roman": BENCH + "hammer-strength-back-extension",
    "ladder": ROGUE + "rogue-monster-stall-bar",
    "rack": ROGUE + "x-43m-multi-grip-crossmember",
    "grips": ROGUE + "rogue-crown-pull-up-bar",
    "dip": ROGUE + "gb/rogue-monster-lite-matador-eu",
    "leg_raise": BENCH + "life-fitness-dip-leg-raise",
    "sissy": "https://mirafit.co.uk/mirafit-sissy-squat-bench.html",
    "bar": ROGUE + "the-ohio-bar-stainless-steel",
    "ez": ROGUE + "rogue-curl-bar",
    "hex": ROGUE + "rogue-tb-2-trap-bar",
    "pivot": ROGUE + "post-landmine",
    "tbar": ROGUE + "rogue-indy-t-bar-row-kit",
    "plate": ROGUE + "rogue-calibrated-kg-steel-plates",
    "db": ROGUE + "rogue-rubber-hex-dumbbell-sets",
    "kb": ROGUE + "rogue-kettlebell-e-coat",
    "steps": ROGUE + "dc-blocks-flat-top",
    "box": ROGUE + "rogue-wood-plyoboxes",
    "ring": ROGUE + "rogue-wood-rings",
    "sling": "https://www.trxtraining.com/products/pro",
    "loop": ROGUE + "rogue-loop-bands",
    "band": ROGUE + "rogue-monster-bands",
    "rope": ROGUE + "climbing-ropes",
    "battle": ROGUE + "rogue-battle-rope",
    "snow": ROGUE + "gb/dog-sled-1-2-eu",
    "tire": "https://escapefitness.com/us/tiyr",
    "bag": ROGUE + "rogue-strongman-sandbags",
    "hammer": ROGUE + "gb/sisu-war-hammer-eu",
    "ruck": ROGUE + "goruck-rucker-5-0",
    "roller": ROGUE + "gb/rogue-wrist-roller-eu",
    "slide": "https://www.performbetter.com/Gliding-Discs/",
    "ball": "https://theraband.com/products/theraband-pro-series-exercise-ball",
    "foam": ROGUE + "rogue-high-density-foam-roller",
    "massage": "https://www.therabody.com/products/wave-solo",
    "parallette": ROGUE + "rogue-formed-paralette-set",
}


def reference(key, scope):
    name, p = scope["name"], scope["params"]
    if scope["asset"] == "bands" and scope["rig"] in ("clam", "sumo", "side", "out"):
        return "loop"
    if key == "spider-curl":
        return "adjustable"
    if key == "lyd_0366":
        return "leg_raise"
    if key == "lyd_0367":
        return "ladder"
    if key == "lyd_0087":
        return "seal"
    if key == "neutral-grip-pull-up":
        return "grips"
    if key in ("ex_0641", "bodyweight-russian-twist"):
        return "plate"
    if key in ("barbell-landmine-row", "single-arm-landmine-row", "meadows-row"):
        return "pivot"
    if key == "landmine-t-bar-rows":
        return "tbar"
    if key == "straight-bar-bench-mid-row":
        return "flat"
    if key in (
        "dumbbell-leg-curl",
        "reverse-hyperextension",
        "bench-dips",
        "seated-lateral-neck-flexion-hold",
        "bulgarian-split-squat",
    ):
        return "flat"
    if key in ("close-grip-incline-push-up", "lyd_0420", "lyd_0381", "lyd_0380"):
        return "flat"
    if key in ("lyd_0050", "bodyweight-elevated-push-up"):
        return "steps"
    if key in ("eccentric-calf-lowers", "lyd_0496", "seated-dumbbell-calf-raise"):
        return "steps"
    for term, tag in [
        ("翻轮胎", "tire"),
        ("战绳", "battle"),
        ("雪橇", "snow"),
        ("卷腕器", "roller"),
        ("吊环", "ring"),
        ("悬挂带", "sling"),
        ("滑盘", "slide"),
        ("弹力带", "band"),
        ("健身球", "ball"),
        ("爬绳", "rope"),
        ("大锤", "hammer"),
        ("沙袋", "bag"),
        ("背包", "ruck"),
        ("筋膜球", "massage"),
        ("泡沫轴", "foam"),
        ("西斯", "sissy"),
        ("山羊挺身", "roman"),
        ("双杠", "dip"),
        ("地雷管", "pivot"),
        ("六角", "hex"),
        ("曲杆", "ez"),
        ("倒握", "kb"),
        ("登阶", "box"),
        ("下斜", "decline"),
        ("牧师凳", "preacher"),
        ("胸托", "adjustable"),
        ("斜凳", "adjustable"),
        ("胸部支撑", "adjustable"),
        ("上斜", "adjustable"),
        ("杠铃片", "plate"),
        ("壶铃", "kb"),
        ("凳上", "flat"),
        ("哑铃", "db"),
        ("杠铃", "bar"),
        ("悬垂", "rack"),
        ("双力臂", "rack"),
    ]:
        if term in name:
            return tag
    if scope["asset"] == "bodyweight_rack":
        return "rack"
    if scope["asset"] == "benches" or p.get("support") in ("bench_back", "bench_chest"):
        return "adjustable" if p.get("bench_angle_deg") else "flat"
    return {
        "barbells": "bar",
        "dumbbells": "db",
        "sling": "sling",
        "bands": "band",
        "bells": "kb",
        "small_props": "plate",
    }.get(scope["asset"])


def description(key, recipe, scope):
    tag = recipe.get("ref", reference(key, scope))
    return (PRODUCTS[tag] if tag else None), recipe["note"]
