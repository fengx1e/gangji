"""Link the original two audits, the final catalog, and the media by immutable exercise ID."""
import argparse
import io
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from assemble import digest, read, require, save, within
from matches import export_matches, supplemental

ROOT = HERE.parents[2]
STUDIO = ROOT / "tools/gear-studio"
BUILD = ROOT / "build/gear-v3"
PHOTOS = "android/src/main/assets/gear-models"
KIND = {"pin": "插片式", "plate": "挂片式"}

# Visible differences that do not change the saved equipment type.
VARIATIONS = {
    "pull": "馆内示例是壁挂多握把架，演示也使用落地直杠。直杠臂屈伸、双力臂需要杠上和前后留空，对握动作还要有平行把手。",
    "rack": "静态图展示全框深蹲架。卧推可使用带托钩的卧推架，弓步或分腿蹲可在取杠后离架完成。固定高度的杠上动作需要可靠支点。",
    "incline": "示意图展示可调凳的其中一个档位。俯卧上斜推举与胸托高位划船的胸垫角度不同，分别按动作的支撑面核对。",
    "belt": "两边都采用站台中央出索、前置滑车、两侧挂片。识别配重要看滑车上的杠铃片，不能单看有没有拉索。",
    "nordic": "普通北欧挺使用踝部固定器。离心辅助版原片中有同伴按稳脚踝，已从这台设备的必需动作中移除。",
    "towel": "器材图显示蓝色棉巾的卷层，动画根据握持、悬挂和折叠状态展开。毛巾与弹力带分开登记。",
    "treadmill": "跑步机跑与坡度走需要跑带。长距离跑和节奏跑保留户外演示，跑步机列为可选器材。",
    "arc": "静态图与动画都由曲柄连杆带动前方阻力轮。同侧踏板和移动握把同向，左右两侧交替。",
    "seatcalf": "对照膝垫、脚尖踏台、摆臂支点与负重端。挂片款的负重片随摆臂上升，插片款由侧方配重塔提供阻力。",
    "upperpress": "实物参考图为高轴推臂。动画用低轴演示同方向推举，单塔与双塔的布局不同。四段演示共用后倾 20° 的靠背和上胸起推轨迹。",
    "pulldown": "固定宽握分动臂和可换长杆的拉索机有不同限制。交替下拉还要求左右独立握把，单根横杆无法交替。",
    "tbar": "图例为带胸托款。普通挂片 T 杠划船演示无垫站姿，胸部支撑 T 杠划船的两种演示都保留胸托。",
    "lateral": "有坐姿与站姿款。按外抬的短臂、承托上臂的护垫和配重类型识别，单臂演示需要分动机构。",
    "back": "核对上背滚垫、座侧固定握把和脚踏。上身从前倾向后回伸时，挂片与插片演示中的负重均上升。",
    "pullover": "按坐姿、肩部转轴和上臂支点归为坐姿器械上拉。旧名可检索，原动作编号与历史记录不变。",
    "highrow": "胸垫、压腿垫和前上方的独立握把用于区分普通平拉。单臂版本只驱动工作侧。",
    "row": "对照胸部支撑、拉臂握把与配重。可用不同握法的机型需另核对横把或平行把手。",
    "seatedpress": "本组为坐姿腿举。踏板、滑架和传动可以不同，斜向腿举架另列。",
    "fly": "蝴蝶机与反向飞鸟共用一张器材卡。夹胸时背靠垫，活动臂从两侧向胸前合拢。",
    "reverse": "与蝴蝶夹胸共用一张器材卡。反向飞鸟时面向靠垫，活动臂向两侧展开。",
    "curl": "与三头伸展共用一张器材卡。核对上臂斜托、肘轴和弯举的起点。",
    "extension": "与二头弯举共用一张器材卡。握把从较高位置向下压，动作方向与弯举相反。",
    "adduct": "与外展共用一张卡。内收使用大腿内侧的挡垫，向内合拢。",
    "abduct": "与内收共用一张卡。外展使用大腿外侧的挡垫，向外打开。",
}


CAMERA_ONLY = {"kneelcurl-plate", "donkey-plate"}
SWEEPS = {
    "ankle": "踝垫与支架", "lever": "摆臂与支架", "plate": "负重端与机架",
    "loading": "沿轴卸片", "working": "提踵时的挂片端", "tower": "活动件与配重塔",
    "chest": "活动臂与支撑", "storage_clearance": "负重臂与储片架", "cable": "传动带与横撑",
    "support": "活动件与支撑", "hip": "髋部摆臂", "plates": "负重端", "carriage": "滑车上行",
    "turn45": "转座及脚踏左转", "turn-45": "转座及脚踏右转", "legs": "踝垫与跪台",
}


def measurements(key, record):
    """Describe the measured part pair, keeping static clearances separate from load travel."""
    result = []
    if "pair" in record:
        left, right = record["pair"]["tops_mm"]
        noun = "织带" if key == "rings" else "滚垫"
        result.append(f"两侧{noun}顶端高差 {abs(right-left):g} mm")
    if "start" in record:
        result.append(f'起点握把距靠背 {record["start"]["back_to_palm_mm"]:g} mm')
    if "mat" in record:
        result.append(f'短撑后方的站垫长度 {record["mat"]["clear_length_mm"]:g} mm')
    if "hardware" in record:
        result.append(f'带锁扣门 {record["hardware"]["openable_clips"]} 处')
    if "linkage" in record:
        result.append(f'连杆两端接合 {record["linkage"]["connected_pairs"]} 组，同侧把手与踏板同向')
    if "storage" in record:
        x = record["storage"]
        result.append(f'按直径 {x["diameter_mm"]} mm 核对，储片边缘最小间距 {x["edge_gap_mm"]:g} mm')
    for name, x in record.items():
        if "samples" not in x:
            continue
        require(not x["intersections"] and x["samples"] >= 1, key + "/" + name)
        amount = str(abs(x["end"])) + ("°" if x["unit"] == "deg" else " mm") if x["end"] else "静止位"
        gap = x["axis_clearance_mm"]
        outcome = f"间隙下界 {gap:g} mm" if gap is not None else "网格无相交"
        result.append(f'{SWEEPS[name]} {amount}，{x["samples"]} 个采样点，{outcome}')
    if "transmission" in record:
        dx = record["transmission"]["tangent_x_mm"]
        result.append(f'{len(dx)} 处凸轮提供反向阻力，传动带未穿过支架')
    if record:
        require(bool(result), "Unreported test " + key)
    return result


def old_scene(before, keys):
    paths = [f"{PHOTOS}/{key}.webp" for key in keys]
    archive = subprocess.check_output(["git", "archive", "--format=zip", before, "--", *paths], cwd=ROOT)
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        return {key: files.read(path) for key, path in zip(keys, paths)}


def corrected(items):
    if isinstance(items, dict):
        items = items.get("entries", items.get("results", items))
    if isinstance(items, list):
        items = {item["key"]: item for item in items}
    return items


def validate_player(folder, catalog, prior, loading, all_review):
    """Only link the sibling player when all of its displayed pairs are the final selections."""
    source = (folder / "总览.html").read_text(encoding="utf-8-sig")
    payload = source.split('<script type="application/json" id="payload">', 1)[1].split("</script>", 1)[0]
    rows = json.loads(payload)["rows"]
    expected = {(k, False) for k in all_review} | {(k, True) for k in loading}
    seen = set()
    sheets = read(folder / "frame-index.json")
    for row in rows:
        key, pair = row["key"], row["decision"] == "机型"
        require((key, pair) in expected and row["name"] == catalog[key]["name"], "Unexpected player action " + key)
        expected.remove((key, pair))
        current = catalog[key]["sha256"]
        hashes = (current, loading[key]["sha256"]) if pair else (prior[key]["sha256"], current)
        for side, sha in zip("ab", hashes):
            path = "frames/" + sha + ".webp"
            require(row[side]["sheet"] == path, "Mismatched review frames " + key)
            if sha not in seen:
                require(digest(within(folder, path).read_bytes()) == sheets[sha], "Damaged review frames " + key)
                seen.add(sha)
    require(not expected, "Incomplete frame player")


def build(old, output, alignment, before, review=None, player=False):
    original = old / "audit-reports"
    scenes = read(original / "gear-audit-131.json")
    claims = read(original / "packaged-actions-audit-1072.json")
    entries = read(output / "manifest.json")
    draft = entries["rehearsal"]
    statuses = corrected(read(review)) if review else {}
    require(statuses or draft, "Supply the 02 decisions for the final review")
    sources = read(output / "sources.json")
    all_review = corrected(read(review.with_name("review-all.json"))) if review else {}
    catalog = {row["key"]: row for row in entries["files"]}
    prior = {row["key"]: row for row in read(old / "manifest.json")["files"]}
    loading = read(output / "assets/motions/variants.json")["items"]
    status = read(alignment / "coordination.json")
    traces = read(output / "drive-traces.json")
    models = {v["key"]: v for v in read(STUDIO / "models.json")}
    fixes = read(STUDIO / "review.json")
    mapping = read(BUILD / "mapping.json")
    checks = read(BUILD / "travel.json")
    require(not checks["failures"] and len(checks["assets"]) == 33, "Run travel.py")
    results = checks["assets"]
    verified = {r["key"]: r["sha256"] for r in read(BUILD / "verified.json")}
    require(checks["source_sha256"] == {k: verified[k] for k in results}, "Mismatched model revision")
    require(len(scenes) == len(mapping) == len(models) == 131, "Scene count")
    require(len(claims) == len(catalog) == 1072 and set(prior) == set(catalog), "Catalog mismatch")
    affected = [i for i in scenes if i["match_status"] == "明显对不上"]
    flagged = [v for v in claims if v["severity"] in ("轻微", "中等", "严重")]
    require(len(flagged) == 128 and len(affected) == 35, "Unexpected review scope")
    changed = {k for k, row in catalog.items() if row["sha256"] != prior[k]["sha256"]}
    if player:
        require(review and review.parent.resolve() == output.resolve().parent / "revision-4", "Use a sibling player")
        validate_player(review.parent.resolve(), catalog, prior, loading, all_review)
    corrected_keys = {r["key"] for r in flagged}
    require(draft or set(statuses) == corrected_keys, "Missing motion decisions")
    require(draft or all(all_review.get(k) == item for k, item in statuses.items()),
            "02 decision set differs from the complete review")
    require(draft or changed <= set(all_review) <= set(catalog), "Missing or invalid selection record")
    reviewed_keys = {k for row in affected for k in row["all_mapped_keys"]}
    require(len(reviewed_keys) == 146, "01 links changed")
    covered = [k for k in results if not models[k].get("parked")]
    old_webp = old_scene(before, [name for k in covered for name in (k, k+"-side")])
    folder = output / "audit"
    folder.mkdir(exist_ok=True)
    for sub in ("models", "before", "previous"):
        (folder / sub).mkdir(exist_ok=True)
    for key in changed:
        data = within(old, prior[key]["path"]).read_bytes()
        require(digest(data) == prior[key]["sha256"], key)
        (folder / "previous" / (key + ".webp")).write_bytes(data)
    media = {}
    for k, row in catalog.items():
        item = {"name": row["name"], "oldName": prior[k]["name"], "changed": k in changed,
                "flagged": k in corrected_keys, "gear": []}
        item["in01"] = k in reviewed_keys
        if k in all_review:
            note = all_review[k]
            require(draft or (note["source"] == sources[k] and note["changed"] == item["changed"] and
                    note["name"] == item["name"]), "Stale decision: " + k)
            item["finding"] = note["reason"]
            item["decision"] = note["decision"]
        if k in status["pairs"]:
            pair = status["pairs"][k]
            item.update(primary=pair["primaryType"], other=pair["pendingAlternative"], traces=traces[k])
            require((k in loading) == bool(item["other"]), k)
        if k in status["optional"]:
            item["optional"] = status["optional"][k]
        if not draft and item["in01"] and k not in all_review and k not in traces:
            item["finding"] = supplemental(alignment.parent, sources[k], k, row["sha256"])
        media[k] = item

    rows = []
    for issue in scenes:
        key = issue["key"]
        model, link = models[key], mapping[key]
        extension = ".png" if model.get("parked") else ".webp"
        for suffix in ("", "-side"):
            name = key + suffix + extension
            path = BUILD / "renders" / name if extension == ".png" else ROOT / PHOTOS / name
            shutil.copyfile(path, folder / "models" / name)
        if key in old_webp:
            for suffix in ("", "-side"):
                (folder / "before" / (key + suffix + ".webp")).write_bytes(old_webp[key + suffix])
        active = [r["k"] for r in link["actions"]]
        priority = [x["key"] for x in issue["rep_actions"] if x["key"] in active]
        actions = list(dict.fromkeys(priority + active))
        for k in actions:
            media[k]["gear"].append(key)
            if model["type"] in KIND:
                require(model["type"] in traces[k], f"Missing {key} demonstration for {k}")
        row = {"key": key, "title": model["title"], "id": model["id"], "num": issue["idx"],
               "kind": model["type"], "state": link["status"], "ext": extension, "media": actions,
               "prior": key in old_webp, "issue": issue["gear_self_issues"] if not issue["gear_self_ok"] else "", "level": issue["gear_self_severity"],
               "match": issue["match_status"] == "明显对不上", "updated": key in results,
               "reason": issue["comparison_notes"], "guide": model["check"], "link": model["reference"],
               "fix": fixes[key] if key in results else "", "note": VARIATIONS.get(model["id"], ""),
               "tests": measurements(key, results.get(key, {})), "camera": key in CAMERA_ONLY,
               "removed": [k for k in issue["all_mapped_keys"] if k not in actions]}
        rows.append(row)
    require(not {row["key"] for row in rows if row["issue"] and not row["tests"]}, "Missing structure test")
    require(sum(len(v["traces"]) for v in media.values() if "traces" in v) == 104, "Incomplete evidence")
    motions = []
    for issue in flagged:
        k = issue["key"]
        decision = statuses.get(k) or {}
        require(draft or decision and decision["severity"] == issue["severity"] and decision["number"] == issue["idx"] and
                decision["qa"]["frames"] == 90, "Wrong review record: " + k)
        motions.append({"key": k, "num": issue["idx"], "problem": issue["notes"],
                        "level": issue["severity"], "tags": issue["issue_types"], "decision": decision})
    meta = {"player": player, "draft": draft, "approved": entries["approved"], "replaced": len(changed),
            "coverage": len(reviewed_keys), "overlap": len(reviewed_keys & corrected_keys),
            "new": sum(r["source"] == "r4" for r in status["alternativeDelivery"].values()),
            "linked": sum(bool(r["gear"]) for r in media.values()),
            "pairs": sum(len(r["media"]) for r in rows)}
    require(meta["overlap"] == 16 and meta["linked"] == 835 and meta["pairs"] == 1114, "Reconcile inventory changes")
    data = {"scenes": rows, "media": media, "motions": motions, "meta": meta}
    if not draft:
        export_matches(folder, scenes, rows, media)
    save(folder / "relations.json", data)
    save(folder / "travel.json", checks)
    template = (HERE / "review.html").read_text(encoding="utf8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (output / "核查对照.html").write_text(template.replace("/*DATABASE*/null", payload), encoding="utf8")
    print("01", len(rows), "02", len(motions), meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for positional in ("old", "output", "alignment"):
        p.add_argument(positional, type=Path)
    p.add_argument("--before", required=True, help="Local baseline commit with original model previews")
    p.add_argument("--review", type=Path, help="Individually reviewed decisions for the flagged 02 actions")
    p.add_argument("--player", action="store_true", help="Link the local revision-4 player after checking its frames")
    args = p.parse_args()
    build(args.old, args.output, args.alignment, args.before, args.review, args.player)
