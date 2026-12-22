"""Extra checks for user-reported problems. All inputs are native Blender observations."""

from math import cos, dist, pi, sin


def ensure(test, msg):
    if not test:
        raise ValueError(msg)


def decline_lock(records):
    """Both knees sit over the upper roller and both insteps hook below the lower one."""
    ensure(len(records) == 90, "Incomplete decline cycle")
    maxima = {}
    for part in ("knee", "instep", "shin"):
        gaps = [f["contact_mm"].get(part + "." + s) for f in records for s in ("L", "R")]
        ensure(all(gap is not None and 0 <= gap <= 5 for gap in gaps), "Decline contact lost: " + part)
        maxima[part + "_mm"] = round(max(gaps), 3)
    for side in ("L", "R"):
        bends = [f["joints"]["knee_" + side] for f in records]
        ensure(
            80 <= min(bends) <= max(bends) <= 125 and max(bends) - min(bends) <= 2,
            "Check the knee bend and upper bolster",
        )
    ensure(all(0 <= f["drift_mm"] < 1 for f in records), "Sliding feet")
    return maxima


def tire_pivot(records):
    pivot = []
    angles = []
    for row in records:
        sample = row["motion_sample"]
        angle = sample["angle"]
        angles.append(angle)
        y, z = sample["center_y"], sample["center_z"]
        depth = 0.552 * abs(sin(angle)) + 0.135 * abs(cos(angle))
        ensure(abs(z - depth) < 0.001, "Tire jumped or sank into the ground")
        if pi / 2 <= angle <= pi and row["travel"] <= 0.785:
            edge = y - 0.552 * cos(angle) - 0.135 * sin(angle)
            ensure(abs(edge - sample["contact_y"]) < 0.0001, "Unexpected rim contact")
            pivot.append(edge)
    ensure(min(angles) < 0.16 and max(angles) > pi and len(pivot) >= 12, "Incomplete tire turnover")
    error = 1000 * (max(pivot) - min(pivot))
    ensure(error < 1, "Sliding far edge")
    return {"pivot_error_mm": round(error, 4)}


def supports(qa):
    records = qa["frames"]
    names = {
        "bow": ("hand / ankle.",),
        "camel": ("hand / waist.", "floor leg.", "floor foot.", "hand / ankle."),
        "baby": ("hand / ankle.",),
        "wall": ("wall palm.",),
        "angel": ("panel.trunk", "panel.head", "panel.fore.", "panel.upper.", "panel.hand."),
        "child": ("mat.hand.", "mat.leg.", "mat.foot.", "mat.head"),
        "hug": ("hand / shin.",),
        "tricep": ("helper / elbow.",),
        "stand": ("elbow support.", "back brace."),
        "touch": ("support foot", "mark 0", "mark 1", "mark 2"),
        "test": ("hand wall.", "knee wall"),
    }
    maximum = 0.0
    for part in names[qa["params"]["action"]]:
        for side in ("L", "R") if part.endswith(".") else ("",):
            k = part + side
            gaps = [f["contact_mm"][k] for f in records if k in f["contact_mm"]]
            ensure(gaps and all(0 <= v <= 10 for v in gaps), "Missing or loose support " + k)
            if (
                part.startswith(("panel.", "mat.hand.", "mat.leg.", "mat.foot."))
                or part in ("support foot", "hand wall.", "elbow support.", "floor leg.", "floor foot.")
                or (part == "hand / ankle." and qa["params"]["action"] == "bow")
            ):
                ensure(len(gaps) == len(records), "Support not tracked throughout the cycle")
            maximum = max(maximum, max(gaps))
    return {"support_peak_mm": round(maximum, 2)}


def tracked_walk(records, overhead_count):
    """Check the moving mesh, including the short events a fixed contact sheet misses."""
    ensure(len(records) == 90, "Incomplete walk")
    data = [f["motion_sample"] for f in records]
    swing = []
    for sample in data:
        soles = sample["sole_mm"]
        ensure(len(soles) == 2 and -5 <= min(soles) <= 5, "Both feet airborne or sunk")
        wrists = sample["wrists_above_head_mm"]
        if overhead_count:
            ensure(len(wrists) == overhead_count and min(wrists) > 200, "Lost overhead lock")
        for j in range(2):
            if soles[j] >= 24 and (not swing or swing[-1] != j):
                swing.append(j)
    ensure(len(swing) == 4, "Expected four alternating steps")
    lifts = []
    for j in range(2):
        lift = [f["sole_mm"][j] for f in data]
        y = [f["foot_y"][j] for f in data]
        ensure(max(lift) > 45 and sum(z > 20 for z in lift) >= 24, "Insufficient swing time")
        ensure(max(y) - min(y) > 0.32, "Short stride")
        lifts.append(round(max(lift), 1))
    return {"steps": len(swing), "peak_sole_mm": lifts}


def observe(qa, recipe):
    key = qa["exercise"]
    records = qa["frames"]
    samples = [r.get("motion_sample", {}) for r in records]
    values = {}
    if recipe.get("adapter") == "station":
        from load_path import transmission

        values["stroke_mm"] = round(transmission(records, qa["params"]["limb_mode"]), 2)
        for side in ("L", "R"):
            path = [row["handle_xyz"][side] for row in samples]
            height = max(p[2] for p in path) - path[0][2]
            forward = path[0][1] - min(p[1] for p in path)
            ensure(0.24 < height < 0.41 and 0.25 < forward < 0.44, "Check upward press stroke")
            ensure(all(14 <= row["back_tilt"] <= 32 for row in samples), "Vertical press back")
            values["rise_mm"] = round(height * 1000, 1)
    if recipe.get("adapter") == "carry":
        overhead = qa["params"].get("action") == "overhead"
        hands = 2 if qa["params"].get("grasp") == "pair" else 1
        values.update(tracked_walk(records, hands if overhead else 0))
    if recipe.get("flip") and key == "ex_2459":
        values.update(tire_pivot(records))
    if recipe.get("support_revision"):
        values.update(supports(qa))
    if recipe.get("adapter") == "decline":
        values.update(decline_lock(records))
    if key == "neutral-grip-pull-up" and recipe.get("adapter") == "racks":
        for sample in samples:
            left, right = (sample["grips"][s] for s in ("L", "R"))
            for pos, axis in (left, right):
                ensure(abs(axis[1]) > 0.999 and abs(axis[2]) < 0.001, "Grip is not fore-aft")
                ensure(min(dist(pos, x[0]) for x in samples[0]["grips"].values()) < 0.001, "Moving handle")
            ensure(0.36 < left[0][0] - right[0][0] < 0.51, "Parallel handle spacing")
        values["grips_mm"] = round(dist(left[0], right[0]) * 1000, 1)
    if recipe.get("tune") in {"width", "wall", "air"} and recipe.get("adapter") in ("floor", "stride"):
        ratios = [s["hands_mm"] / s["shoulders_mm"] for s in samples]
        if key in ("wide-push-up", "wide-push-ups"):
            lo, hi = (1.42, 1.7) if key == "wide-push-up" else (1.78, 2.03)
            ensure(lo <= min(ratios) <= max(ratios) <= hi, "Wrist/shoulder ratio")
            values["width_ratio"] = round(min(ratios), 2)
        if key == "lyd_0024":
            forward = max(x["reach_mm"] for x in samples)
            ensure(forward > 165, "Shoulder does not reach beyond the wrists")
            values["lean_mm"] = round(forward, 1)
        if recipe["tune"] == "air":
            flight = [min(s["hands_z_mm"]) for s in samples]
            ensure(max(flight) > 80 and flight[0] < 3 and flight[-1] < 3, "Takeoff/landing")
            values["clearance_mm"] = round(max(flight), 1)
            values["air_frames"] = sum(z > 5 for z in flight)
    if recipe.get("adapter") == "weights" and recipe.get("tune") in ("curl", "level", "rear_row"):
        parts = tuple(samples[0]["arms"])
        if recipe["tune"] == "curl":
            diffs = [
                dist(sample["arms"][s][1], samples[0]["arms"][s][1]) for sample in samples for s in parts
            ]
            ensure(max(diffs) < 0.010, "Moving elbow in isolated curl")
            values["elbow_drift_mm"] = round(1000 * max(diffs), 2)
        else:
            for s in parts:
                peak = max((sample["arms"][s] for sample in samples), key=lambda a: a[1][2])
                ensure(peak[1][2] > peak[2][2] + 0.025, "Upper arm does not lead the wrist")
            values["elbow_above_wrist_mm"] = round(1000 * (peak[1][2] - peak[2][2]), 1)
    if key in ("lyd_0216", "dumbbell-upright-row") and recipe.get("note"):
        diff = max(abs(f["joints"]["elbow_L"] - f["joints"]["elbow_R"]) for f in records)
        ensure(diff < 2, "Elbows do not bend together")
        values["symmetry_deg"] = round(diff, 2)
    contacts = {
        "lyd_0629": ("hand / ankle", "后手与后脚"),
        "kettlebell-single-arm-row": ("forearm support", "前臂与大腿"),
        "bird-dog": ("diagonal support", "对侧支撑"),
        "lyd_0382": ("hand / thigh", "空手与大腿"),
        "lyd_0371": ("heel.", "指尖与足跟"),
        "lyd_0378": ("elbow support", "肘部支撑"),
        "sissy-squat": ("shin.", "小腿与滚垫"),
        "lyd_0380": ("hand on edge.", "掌缘与凳面"),
        "dumbbell-leg-curl": ("palm.", "掌缘与凳侧"),
    }
    if key in contacts and recipe.get("note"):
        prefix, label = contacts[key]
        series = [v for r in records for k, v in r["contact_mm"].items() if k.startswith(prefix)]
        ensure(series and max(series) < 10.001, "No contact data for " + label)
        values["contact"] = [label, round(max(series), 2)]
    return values


def caption(data):
    output = []
    for name, fmt in [
        ("pivot_error_mm", "轮胎越过竖直至落地前，接地边最大偏移 {:.3f} 毫米"),
        ("support_peak_mm", "指定支撑点最大偏差 {:.2f} 毫米"),
        ("knee_mm", "双侧膝弯最大间隙 {:.2f} 毫米"),
        ("instep_mm", "双侧脚背最大间隙 {:.2f} 毫米"),
        ("grips_mm", "两根纵向握把间距 {:.0f} 毫米"),
        ("width_ratio", "腕距为肩宽的 {:.2f} 倍"),
        ("lean_mm", "肩关节最远超过腕部 {:.0f} 毫米"),
        ("clearance_mm", "两掌同时离地最高 {:.0f} 毫米"),
        ("elbow_drift_mm", "上臂固定时肘部最大位移 {:.2f} 毫米"),
        ("elbow_above_wrist_mm", "顶点肘比腕高 {:.0f} 毫米"),
        ("symmetry_deg", "左右屈肘角最大差值 {:.2f}°"),
    ]:
        if name in data:
            output.append(fmt.format(data[name]))
    if "contact" in data:
        label, mm = data["contact"]
        output.append(f"{label}接触偏差最大 {mm:.2f} 毫米")
    return "".join(s + "。" for s in output)
