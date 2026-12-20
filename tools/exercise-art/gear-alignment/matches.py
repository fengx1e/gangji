"""Preserve the original 01 denominator even when a mandatory link was removed."""
import csv

from assemble import digest, read, require, within


def supplemental(art, path, key, sha):
    """Checks for original examples outside 02 and the weighted-station tests."""
    media = within(art.resolve(), path)
    require(digest(media.read_bytes()) == sha, "Wrong clip for " + key)
    record = read(media.parent / "qa-report.json")
    require(record["passed"] and not record["violations"] and record["exercise"] == key
            and len(record["frames"]) == 90, "Missing support checks " + key)
    params = record["params"]
    if key == "incline-treadmill-walk":
        require(params["pattern"] == "treadmill" and params["action"] == "incline", key)
        return "使用带坡度的跑台，前后脚交替接触跑带。源模型的跑带坡度为 9.8%。"
    if key == "kettlebell-incline-bench-press":
        require(params["pattern"] == "recline" and params["action"] == "incline" and
                params["grasp"] == "pair", key)
        return "双手各持一只壶铃，背部沿上斜靠垫支撑。保留原片。"
    require(params["bench_incline"] == "incline" and 30 <= params["bench_angle_deg"] <= 45, key)
    position = {"supine": "仰卧靠背", "prone": "俯卧胸托", "seated": "坐姿靠背",
                "side_lying": "侧卧支撑", "standing": "站姿上臂支撑"}[params["body_setup"]]
    field = "elbow pad" if params["support"] == "elbow_pad" else "chest_pad"
    contact = [frame["contact_mm"][field] for frame in record["frames"]]
    require(all(0 <= x < 10 for x in contact), "Check bench contact " + key)
    return (f'{position}，斜垫 {params["bench_angle_deg"]}°。'
            f'90 帧记录的支撑接触偏差最大 {max(contact):.2f} 毫米。')


def export_matches(folder, scenes, rows, media):
    """One line per original pairing, with the post-revision route and actual file."""
    labels = {"pin": "插片", "plate": "挂片"}
    result = []
    for old, scene in zip(scenes, rows):
        if not scene["match"]:
            continue
        kind, code = scene["kind"], scene["key"]
        for key in old["all_mapped_keys"]:
            item = media[key]
            matched = key in scene["media"]
            alternate = bool(kind) and kind == item.get("other")
            note = item.get("finding", "")
            status = "场地备选" if alternate else "主版"
            route = "可选" if item.get("optional") else "保留关联"
            path = f"{kind}/{key}.webp" if alternate else f"{key}.webp"
            if not matched:
                require(key == "eccentric-nordic-assisted" and code == "nordic", key)
                route = "取消必需关联"
            if kind:
                require(kind in item["traces"], key)
                values = item["traces"][kind]["stroke_mm"]
                travel = max(values.values()) if isinstance(values, dict) else values
                note = f"{labels[kind]}演示，负重行程 {travel:.2f} 毫米。" + note
            why = item.get("optional") or scene.get("note") or scene["guide"]
            require(bool(note) and (folder.parent / "assets/motions" / path).is_file(), key)
            result.append((scene["num"], scene["title"], code, key, item["name"], route, status,
                           note, why, "是" if item["flagged"] else "", "assets/motions/" + path))
    require(len(result) == 158 and len({row[3] for row in result}) == 146, "Incomplete 01 relations")
    with (folder / "01-器材动作匹配明细.csv").open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.writer(out)
        writer.writerow(("01 序号", "场景", "场景代码", "动作编号", "当前名称", "当前关联",
                         "显示版本", "核查依据", "机型说明", "同时涉及 02", "演示路径"))
        writer.writerows(result)
