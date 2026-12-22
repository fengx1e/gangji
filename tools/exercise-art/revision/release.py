"""Revalidate the exact revisions available for local review; never edit the source catalog."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, REV, catalog, csv_out, read, write
import os
from compare import build
from drive_check import check
from publish import page, picture
from run import audit
from series_verify import artifacts, frames, require

LIFE = "https://www.lifefitness.com/en-us/catalog/strength-training/"
PULL = "https://www.lifefitness.com/en-eu/catalog/strength-training/selectorized/hammer-strength-select-lat-pulldown"
RAISE = "https://www.panattasport.com/en/freeweight-one/lateral-deltoids/"
SMITH = LIFE + "benches/smith-machine"
LABELS = {
    "rack": "史密斯机", "sled": "斜轨腿举与哈克机", "loaded": "挂片与支撑",
    "column": "单路绳索", "crossover": "双滑轮龙门架",
    "pivot": "深蹲机", "plate": "挂片划船", "pulldown": "固定下拉", "alternative": "插片备选",
    "smith": "史密斯划船", "lateral": "侧平举机", "sissy": "西斯深蹲架", "pullover": "高位绳索",
    "elastic": "弹力带", "rower": "划船机", "ski": "滑雪机", "stride": "步幅与踏板", "aerobic": "有氧",
    "jump": "开合跳", "rope": "跳绳", "muscles": "肌群与姿势", "camera": "视角",
    "plate_option": "挂片备选", "geometry": "姿势与支撑", "roller": "泡沫轴", "path": "握姿与轨迹",
}


def annotate(key, recipe, metrics):
    group = recipe["group"]
    fix = recipe.get("fix")
    if key in ("long-run", "tempo-run"):
        return None, "定稿步骤为自由跑，按步频区分，保留无器械版本。"
    if key in ("incline-treadmill-walk", "treadmill-run"):
        return ("https://www.lifefitness.com/en-eu/catalog/cardio/treadmills/activate-series-treadmill",
                "跑台、立柱和扶手的位置。步幅和着地高度随跑台坡度调整。")
    if key == "elliptical":
        return ("https://www.lifefitness.com/en-us/catalog/cardio/ellipticals/activate-series-elliptical-cross-trainer",
                "站姿使用两侧踏板与活动扶手，按动作说明保留站姿。")
    if key == "indoor-cycling-spin":
        return ("https://spinning.com/products/spinner-nxt", "车座、前方飞轮、把位和脚踏的相对位置。")
    if key == "smith-machine-standing-shrugs":
        return SMITH, "调整机位以露出身前的握杆和双肩，保留双侧滑轨。"
    if recipe.get("columns"):
        if recipe["columns"] == 2:
            return ("https://www.lifefitness.com/en-eu/catalog/strength-training/cable-machines-functional-trainers/adjustable-cable-crossover",
                    "顶梁连接两侧立柱。两组动滑轮独立工作，绳端移动两倍距离，插片移动一倍。" + recipe.get("note", ""))
        return ("https://www.lifefitness.com/en-gb/catalog/strength-training/cable-machines-functional-trainers/signature-series-cable-column",
                "单立柱、可调滑轮和带护罩的单组插片。" + recipe.get("note", ""))
    if fix == "row_pair":
        angle = recipe.get("params", {}).get("bench_angle_deg")
        ref = "https://www.roguefitness.com/rogue-adjustable-bench-3-0" if angle else None
        support = f"可调斜凳 {angle}°，胸部贴垫。" if angle else "固定髋部俯身。"
        return ref, support + f"对握，顶点肘部高于肩关节 {metrics['elbow_above_mm']/10:.1f} cm。"
    if fix == "horizontal":
        if key == "single-leg-press":
            url = "https://watsongym.co.uk/product/animal-horizontal-leg-press/"
            note = "单腿版本使用上悬双连杆，另一块踏板保持静止。"
        else:
            url = "https://strengthwarehouseusa.com/products/tds-horizontal-leg-press"
            note = "固定踏板与移动座椅，前方一组钢索挂片随座车提升。"
        return url, note + f"行程 {metrics['stroke_mm']/10:.1f} cm，挂片升高 {metrics['height_mm']/10:.1f} cm。"
    if fix == "roller":
        return None, (f"按实际半径滚动，滚动距离 {metrics['stroke_mm']/10:.1f} cm，"
                      f"目标区和轴面的最大距离偏差 {metrics['roller_gap_mm']:.2f} mm。")
    if group == "geometry":
        return None, "复用已校准的动作模板，重检支撑点、肢体自碰撞及着地情况。" + recipe.get("note", "")
    if fix == "platform":
        return (("https://versaclimber.com/cross-crawl/", "异侧手脚同向移动，踏板和握把沿各自导轨往返。")
                if key == "versaclimber" else
                ("https://shop.lifefitness.com/products/lower-body-arc-trainer",
                 "固定扶手，双连杆悬挂踏板沿弧线滑步。"))
    if fix == "loaded":
        if recipe["design"] == "ghd":
            return ("https://www.roguefitness.com/rogue-abram-glute-ham-developer-2-0",
                    "独立膝垫、双滚垫固定踝部，后架可调。采用总表从俯身起的完整行程。")
        page = {
            "wide": "plate-loaded-iso-lateral-wide-pulldown",
            "high": "plate-loaded-iso-lateral-high-row",
            "row": "plate-loaded-iso-lateral-row",
            "legs": "plate-loaded-seated-calf-raise",
            "press": "plate-loaded-iso-lateral-bench-press",
        }.get(recipe["design"])
        url = {
            "lyd_0521": "https://www.panattasport.com/en/free-weight-special/donkey-calf/",
            "machine-plate-loaded-leg-extension": "https://www.panattasport.com/en/freeweight-one/leg-extension/",
            "lyd_0519": "https://www.corehandf.com/products/nautilus-plate-loaded-glute-drive",
            "machine-front-military-press": LIFE + "plate-loaded/plate-loaded-iso-lateral-shoulder-press",
            "lever-incline-single-arm-chest-press": LIFE + "plate-loaded/plate-loaded-iso-lateral-incline-press",
            "lever-lying-chest-press-plate-loaded": LIFE + "plate-loaded/plate-loaded-iso-lateral-horizontal-bench-press",
            "belt-squat": "https://www.roguefitness.com/monster-rhino-belt-squat-stand-alone-mg-black",
            "chest-supported-t-bar-row": "https://www.panattasport.com/en/free-weight-special/t-bar-row/",
        }.get(key, LIFE+"plate-loaded/"+page if page else None)
        if recipe["design"] == "elbow":
            url = LIFE+"plate-loaded/plate-loaded-seated-biceps" if key != "machine-tricep-extension" else None
        if recipe["design"] == "over_row":
            url = LIFE+"plate-loaded/plate-loaded-iso-lateral-row"
        if key == "machine-dips":
            url = LIFE+"plate-loaded/plate-loaded-seated-dip"
        # These links document the load and support type, not an exact replica.
        if recipe.get("alternative"):
            leg_curl = LIFE + "plate-loaded/plate-loaded-iso-lateral-leg-curl"
            calf = "https://www.opti-fit.com/products/matrix-magnum-standing-calf-pl"
            url = {
                "cable-single-leg-laying-leg-curl": leg_curl,
                "lying-leg-curl": leg_curl,
                "decline-machine-chest-press": LIFE + "plate-loaded/iso-lateral-decline-chest-press",
                "incline-machine-chest-press": LIFE + "plate-loaded/plate-loaded-iso-lateral-incline-press",
                "lyd_0205": LIFE + "plate-loaded/plate-loaded-iso-lateral-shoulder-press",
                "lyd_0461": "https://www.panattasport.com/en/freeweight-one/leg-extension/",
                "ex_0582": LIFE + "plate-loaded/plate-loaded-iso-lateral-kneeling-leg-curl",
                "seated-leg-curl": "https://www.panattasport.com/en/freeweight-one/seated-leg-curling/",
                "machine-tricep-extension": "https://truefitness.com/products/pls-0900-triceps-extension/",
                "machine-lat-pullover": "https://www.panattasport.com/en/freeweight-one/pullover-machine/",
                "glute-kickback-machine": ("https://www.impulsefitness.asia/showproducts/productid/6611056/"
                                           "cid/592459/ecp625-kneeling-glute-kickback/"),
                "standing-calf-raise-machine": calf,
                "standing-calf-raise-machine-shrug": calf,
            }.get(key, url)
        if recipe["design"] == "dead":
            url = "https://www.lifefitness.com/en-gb/catalog/strength-training/plate-loaded/ground-base-multi-squat"
        text = "左右独立挂片。" if metrics["independent"] == 2 else "挂片式负载。"
        if "R/" in "".join(metrics["by_load"]) and min(metrics["by_load"].values()) < 0.1:
            text += "工作侧举起，非工作侧停在起始位置。"
        return url, text + f"负重片中心相对起点的最大位移为 {metrics['stroke_mm']/10:.1f} cm。"
    if fix in ("rack", "sled"):
        ref = SMITH if fix == "rack" else LIFE + "plate-loaded/" + (
            "hack-squat" if key in ("machine-hack-squat", "reverse-hack-squat", "lyd_0484")
            else "plate-loaded-linear-leg-press")
        note = f"双导轨倾角 {metrics['guide_deg']}°，滑套行程 {metrics['stroke_mm']/10:.1f} cm。"
        if "elbow_forward_mm" in metrics:
            note += f"前架时双肘始终比肩关节靠前至少 {metrics['elbow_forward_mm']/10:.1f} cm。"
        return ref, note + recipe.get("note", "")
    if fix == "pendulum":
        low = key == "hammer-strength-v-squat"
        reference = (LIFE + "plate-loaded/plate-loaded-v-squat" if low else
                     "https://www.panattasport.com/en/freeweight-one/pendulum-squat/")
        name = "低轴 V 字深蹲" if low else "高轴钟摆深蹲"
        return (reference, f"{name}。实测转轴高 {metrics['pivot_mm']} mm，摆臂转过 {metrics['arc_deg']}°，"
                f"髋部沿弧线下降 {metrics['drop_mm']/10:.1f} cm。")
    if fix == "lat":
        return (PULL, f"侧置单组插片、压腿滚垫和头顶回绳。配重按钢索放出量 1∶1 升高，"
                f"行程 {metrics['stroke_mm']/10:.1f} cm。")
    if fix == "press_variation":
        return ("https://shop.lifefitness.com/products/insignia-series-shoulder-press",
                "中立握、侧方单组插片，保留原挂片主版。")
    if fix == "raise_seat":
        return RAISE, "挂片式侧平举。肘托跟随肩轴旋转，单臂动作的空手扶稳座椅。"
    if fix == "t_row":
        return "https://www.panattasport.com/en/free-weight-special/t-bar-row/", "双手靠拢，肘部留出通过胸廓的空间。脚踏和挂片保留。"
    if fix == "iso_row":
        return LIFE + "plate-loaded/plate-loaded-iso-lateral-row", "胸托前置，左右各有独立挂盘，非工作侧扶住中柱。"
    if fix == "sissy":
        return "https://mirafit.co.uk/mirafit-sissy-squat-bench.html", "脚踝滚垫与小腿靠垫固定，胸前抱哑铃，增加屈膝幅度。"
    if fix == "smith":
        if key == "lyd_0171":
            return "https://www.roguefitness.com/rogue-adjustable-bench-3-0", "可调斜凳、胸托、角度锁和支撑立柱，给横杆保留竖直路径。"
        return SMITH, "保留文字规定的俯身角度。双侧滑套限位，加固立柱，调整机位。"
    if key == "stair-climber":
        return ("https://corefitnessgb.co.uk/products/stairmaster-8gx-series-gauntlet-including-installation",
                "连续循环台阶，增加踢面、入口护罩和扶手立柱。")
    if key == "assault-bike":
        return "https://assaultfitness.com/bikes/assault-bike-pro-x/", "风扇、护圈和联动手柄按踏板相位驱动。"
    if group == "rower":
        return "https://www.concept2.com/rowerg-start", "腿部蹬伸、躯干后倾、手柄回拉分段衔接。"
    if group == "ski":
        return "https://www.concept2.com/product/602", "双手分别牵引两条绳索，核对脚部锚点和背部可见度。"
    if group == "camera":
        return None, "保持原姿势和肌群，兼顾握点、关节路径与主肌群可见度。"
    if fix == "elastic":
        return None, ("前臂绕肘内旋，工作侧单独高亮。" if recipe.get("side") else "直接握住弹力带，保留高位锚点。")
    if fix == "sweep":
        return None, "保持小幅前倾，让背阔肌和手臂轨迹同时可见。"
    if group == "muscles":
        return None, "根据姿势和动作说明复核承重侧与高亮范围。"
    if group in ("stride", "aerobic", "jump", "rope"):
        return None, "复核步幅、节奏与工作肌群。新增肌群只用于预览。"
    return None, recipe.get("note", "核对姿势、接触和活动范围。")


def checked(folder, k, r, deep):
    if deep:
        fresh = audit(k, folder, r["recipe"])
        require(fresh["sha256"] == r["sha256"], f"Stale receipt for {k}")
        return fresh
    files = artifacts(folder, k)
    require({f.name: sha256(f.read_bytes()).hexdigest() for f in files} == r["sha256"], f"Changed output {k}")
    qa = read(folder / "qa-report.json")
    require(qa["exercise"] == k and qa["name"] == r["name"], k)
    frames(qa)
    return {**r, "mechanism": check(qa, r["recipe"])}


def collect(queue, recipes, deep):
    finished, pending, stale = {}, {}, set()
    for path in sorted((REV / "passes").glob("*/*.result.json"), key=lambda p: p.stat().st_mtime_ns):
        r = read(path)
        k = r["key"]
        if r["mode"] != "full" or k not in recipes or r.get("recipe",{}).get("secondary"):
            continue
        require(path.name == k + ".result.json" and path.parent.name == r["tag"], k)
        desired = dict(family=queue[k]["family"], **recipes[k])
        plan_path = path.parent / f"{k}.recipe.json"
        if not plan_path.is_file() and not r["passed"]:
            pending[k] = r["error"]
            continue
        input_plan = read(plan_path)
        if desired != input_plan:
            stale.add(k)
            continue
        if not r["passed"]:
            pending[k] = str(r.get("violations") or r["error"])[:250]
            continue
        folder = (ART / r["folder"]).resolve()
        require(folder == (path.parent / k).resolve() and folder.is_relative_to(REV), k)
        require(r["recipe"] == input_plan, k)
        finished[k] = r
    order = sorted(recipes, key=lambda k: (list(LABELS).index(recipes[k]["group"]), k))
    results = {}
    missing = {k: pending.get(k, "参数有更新，等待重出" if k in stale else "待出片")
               for k in order if k not in finished}

    def validate(k):
        r = finished[k]
        return k, checked(ART / r["folder"], k, r, deep)

    # Distinct media directories, one isolated decoder per file. Keep release order stable.
    with ThreadPoolExecutor(max_workers=3 if deep else 1) as workers:
        for k, report in workers.map(validate, (k for k in order if k in finished)):
            results[k] = report
            print("checked", k, flush=True)
    return results, missing


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--recheck", action="store_true", help="Reopen and recheck all encoded media")
    cli.add_argument("--require-all", action="store_true")
    args = cli.parse_args()
    queue = read(REV / "queue.json")
    if set(queue) != set(catalog()):
        raise ValueError("Prepare against the current action catalog before packaging.")
    recipes = read(REV / "recipes.json")
    if not set(recipes) <= set(queue):
        raise ValueError("Unrecognized exercise key")
    scoped = (REV/"scope.json").exists()
    scope = read(REV/"scope.json") if scoped else {}
    if scoped:
        if not set(recipes) <= set(scope):
            raise ValueError("Unrelated action in the selected revision")
        if args.require_all and set(scope) != set(recipes):
            raise ValueError(f"Missing recipes for {len(set(scope)-set(recipes))} exercises")
    results, pending = collect(queue, recipes, args.recheck)
    extras = REV / "other-versions.json"
    options = read(extras) if extras.exists() else {}
    if any(not opt.get("alternative") for opt in options.values()):
        raise ValueError("Independent options must be marked alternative")
    variants_ok, missing = collect(queue, options, args.recheck)
    pending.update({"alt/" + k: v for k, v in missing.items()})
    if args.require_all and pending:
        raise ValueError(pending)
    if not results:
        raise ValueError("No deliverable")
    primary, variants, items, table = {}, {}, [], []
    released = [*results.items(), *variants_ok.items()]
    alternatives = {r["key"]: Path(r["source"]).as_posix() for r in read(os.environ["AUDIT"])["entries"]
                    if r["version"] == "备选"}
    for k, r in released:
        config = r["recipe"]
        require(queue[k]["name"] == r["name"], k)
        group = config["group"]
        version = "备选" if config.get("alternative") else "主版"
        if version == "主版":
            primary[k] = r["folder"]
        else:
            variants[k] = r["folder"]
        if scoped:
            from equipment_refs import description
            from pose_review import caption as measured
            reference, caption = description(k, config, scope[k])
            caption += measured(r["mechanism"])
        else:
            reference, caption = annotate(k, config, r["mechanism"])
        folder = ART / r["folder"]
        qa = read(folder / "qa-report.json")
        screen = folder / f"{k}-360.webp"
        az = config.get("view")
        angle = f" · 机位 {az[0]}° / {az[1]}°" if az else ""
        old = queue[k]["source" if scoped else "old"]
        if version == "备选":
            if k in alternatives:
                old = alternatives[k]
            else:
                caption += " 原清单没有此备选，左栏展示当时的主版。"
        items.append(dict(key=k, name=r["name"], version=version, explanation=caption, reference=reference,
                          info=f"{LABELS[group]} · {k}{angle} · {screen.stat().st_size/1024:.0f} KB",
                          details=f"90 帧机器核验通过　最大穿入 {r['penetration_mm']:.2f} mm　"
                                  f"接触偏差 {r['contact_mm']:.2f} mm　足部偏差 {qa['summary']['max_drift_mm']:.2f} mm",
                          old=old, new=r["folder"]))
        table.append([k, r["name"], version, LABELS[group], queue[k]["batch"], caption, "通过", 90,
                      round(r["penetration_mm"], 3), round(r["contact_mm"], 3),
                      round(qa["summary"]["max_drift_mm"], 3), r["peak"], screen.stat().st_size, r["folder"]])
    for k, reason in pending.items():
        key = k.removeprefix("alt/")
        alt = k.startswith("alt/")
        config = (options if alt else recipes)[key]
        table.append([key, queue[key]["name"], "备选" if alt else "主版",
                      LABELS[config["group"]], queue[key]["batch"], reason, "未纳入"])
    csv_out("修订核验.csv", [["动作编号", "动作", "版本", "组别", "反馈批次", "依据或待修项",
                            "机器核验", "帧数", "最大穿入 mm", "接触偏差 mm", "脚部偏差 mm",
                            "主高亮峰值 px", "360 字节", "成片目录"]] + table)
    if scoped:
        for key in set(scope) - set(recipes):
            pending[key] = "待重制"
    summary = f"{len(primary)} 个主版 · {len(variants)} 个备选 · 每个 90 帧 · 待人工确认"
    page(REV, "来硬的 · 动作修订复核", summary, items, "修订预览")
    for i in range(0, len(items), 6):
        picture(items[i:i+6], REV / f"review-{i//6+1:02d}.jpg", "来硬的   /   动作复核",
                "左边为旧版，右边为本轮修订。两边均为自制成片，按各自关键姿势展示。",
                start=i+1, label="修订预览")
    seen = {x["key"]: x for x in items if x["version"] == "主版"}
    for filename, title, keys in (
        ("machines", "支点、靠垫与传动", "hammer-strength-v-squat pendulum-squat-v-squat machine-front-military-press lyd_0204"),
        ("grip", "握法与支撑", "neutral-grip-lat-pulldown machine-pulldown lyd_0171 machine-plate-loaded-t-bar-row"),
        ("guides", "滑轨、脚位和前架", "machine-leg-press machine-hack-squat smith-machine-front-squat smith-machine-bench-press"),
        ("cables", "单柱、龙门架与绳路", "cable-pec-fly machine-face-pulls machine-seated-cable-row cable-single-arm-high-row-bench-supported"),
        ("bench", "支撑与握持", "dumbbell-incline-row chest-supported-dumbbell-row dumbbell-row-bilateral dumbbell-neutral-grip-bent-over-row"),
        ("conditioning", "有氧器械", "stair-climber assault-bike rowing-sprint ski-erg"),
    ):
        if all(k in seen for k in keys.split()):
            samples = [dict(seen[k], sample=("middle" if k in ("lyd_0171","lyd_0204","stair-climber","assault-bike") else "end"))
                       for k in keys.split()]
            picture(samples, REV / (filename + ".jpg"), "来硬的   /   " + title,
                    "左边为旧版，右边为本轮修订。两边均为自制成片。", w=298, label="修订预览")
    write(REV / "approved.json", primary)
    write(REV / "released.json", {"primary": primary, "alternatives": variants, "pending": pending,
                                 "machine_checked": len(released), "rechecked": args.recheck,
                                 "manual": "unreviewed", "by_group": Counter(r["recipe"]["group"] for k, r in released)})
    build()
    print(summary, f" · 未纳入 {len(pending)} 个")


if __name__ == "__main__":
    main()
