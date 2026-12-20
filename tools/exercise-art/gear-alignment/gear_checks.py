"""Verify world-space samples from both the native and the added drives."""
from math import dist, isfinite


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_activity(limb, stroke, peaks):
    # One arm can carry multiple plates. Never count plates as moving arms.
    active = {k for k, span in stroke.items() if span >= 8}
    require(active and max(stroke.values()) >= 32, "No working load")
    require(limb in {"unilateral", "bilateral", "alternating"}, "Unsupported limb mode")
    if limb == "unilateral":
        sides = {k.split("/")[0] for k in active}
        require(len(sides) == 1, "Idle arm moving")
        working = {k for k in stroke if k.split("/")[0] in sides}
        require(active == working and all(stroke[k] < 1 for k in set(stroke) - working), "Idle arm moving")
    else:
        require(active == set(stroke), "A load is idle")
    if len(active) > 1:
        require(max(stroke[k] for k in active)-min(stroke[k] for k in active) < 2, "Asymmetric travel")
    if limb == "alternating":
        require({k.split("/")[0] for k in active} == {"L", "R"} and
                max(peaks.values())-min(peaks.values()) >= 18, "Not alternating")


def loads(qa):
    wanted = {"cable_stack": "pin", "plate_loaded": "plate"}[qa["params"]["resistance"]]
    rows = [r["motion_sample"]["gear"] for r in qa["frames"]]
    ids = set(rows[0])
    require(ids and all(set(r) == ids for r in rows), "Missing load")
    stroke, peaks, errors = {}, {}, []
    for k in sorted(ids):
        start = rows[0][k]
        p = start["load"]
        z = []
        for r in rows:
            s = r[k]
            require(s["kind"] == wanted and s["mesh"] == start["mesh"], "Load changed")
            require(all(isfinite(v) for v in s["load"]), "Invalid position")
            delta = s["load"][2] - p[2]
            z.append(delta)
            if "pivot" in start:
                axis = start["pivot"]
                errors.extend((dist(axis, s["pivot"]), dist(s["load"], s["expected"]),
                               abs(dist(axis, p) - dist(axis, s["load"]))))
            else:
                guide = start["guide"]
                errors.extend((dist(guide, s["guide"]), dist(p[:2], s["load"][:2]), abs(s["error_mm"])*0.001,
                               abs(dist(guide, s["eye"]) - dist(guide, start["eye"]) - delta)))
        errors.append(dist(p, rows[-1][k]["load"]))
        stroke[k] = round(1000*(max(z)-min(z)), 2)
        peaks[k] = z.index(max(z)) + 1
    require(all(isfinite(e) and e < 0.001 for e in errors), "Drive drift or open loop")
    validate_activity(qa["params"]["limb_mode"], stroke, peaks)
    return {"kind": wanted, "stroke_mm": stroke, "peak_frame": peaks, "error_mm": round(max(errors)*1000, 5)}


def measure(qa, recipe):
    mode = recipe.get("gear")
    if not mode or mode == "incline":
        return {}
    require(len(qa["frames"]) == 90 and qa["passed"], "Invalid source")
    if mode == "arc":
        return arc(qa)
    if mode in ("back_plate", "back_pin"):
        return extension(qa)
    if mode == "incline_press":
        return incline(qa)
    return loads(qa)


def extension(qa):
    """Both demonstrations must lift against extension, never against flexion."""
    frames = qa["frames"]
    rows = [f["motion_sample"] for f in frames]
    if qa["params"]["resistance"] == "plate_loaded":
        result = loads(qa)
        z = [next(iter(item["gear"].values()))["load"][2] * 1000 for item in rows]
    else:
        from load_path import transmission
        result = {"kind": "pin", "stroke_mm": round(transmission(frames, qa["params"]["limb_mode"]), 2)}
        z = [item["lift_mm"] for item in rows]
    pitches = [item["torso_pitch"] for item in rows]
    roller = [item["roller"][1] for item in rows]
    require(35 < max(pitches)-min(pitches) < 41 and max(z)-min(z) >= 150, "Incomplete back extension")
    require(max(roller) - min(roller) > 0.15, "No moving back roller")
    for i in range(1, len(z)):
        d = z[i] - z[i-1]
        if abs(d) > 0.01:
            require(d * (pitches[i]-pitches[i-1]) < 0 and d * (roller[i]-roller[i-1]) > 0,
                    "Weight must rise as the torso extends")
    result["torso_travel_deg"] = round(max(pitches)-min(pitches), 2)
    result["lift_on_extension"] = True
    return result


def incline(qa):
    frames = qa["frames"]
    mode = qa["params"]["limb_mode"]
    first = frames[0]["motion_sample"]
    if qa["params"]["resistance"] == "plate_loaded":
        result = loads(qa)
    else:
        from load_path import transmission
        result = {"kind": "pin", "stroke_mm": round(transmission(frames, mode), 2)}
    for side in ("L", "R"):
        base = first["handle_xyz"][side]
        depth, rise = [], []
        for frame in frames:
            sample = frame["motion_sample"]
            require(abs(sample["back_tilt"] - 20) < 0.01, "Wrong back angle")
            p = sample["handle_xyz"][side]
            require(abs(p[0] - base[0]) < 0.001, "Lateral drift")
            depth.append(base[1] - p[1])
            rise.append(p[2] - base[2])
        require(min(depth) > -0.001 and min(rise) > -0.001, "Bad starting position")
        require(max(abs(depth[-1]), abs(rise[-1])) < 0.001, "Handle did not return")
        if mode == "unilateral" and side == "R":
            require(max(depth + rise) < 0.001, "Idle grip in motion")
        else:
            require(abs(max(depth) - 0.274) < 0.002 and abs(max(rise) - 0.297) < 0.002,
                    "Expected forward and upward travel")
            require(all((b - a) * (d - c) >= -1e-9 for a, b, c, d in
                        zip(depth, depth[1:], rise, rise[1:])), "Grip path reversed")
        result[side + "_forward_up_mm"] = [round(max(a)*1000, 2) for a in (depth, rise)]
    return result


def arc(qa):
    """Measure travel, plane, phase, radii and both ends of each rigid coupler."""
    from math import asin, sin, cos

    traces = [f["motion_sample"] for f in qa["frames"]]
    errors = []
    lengths, swings = [], []
    for k, sign in (("L", 1), ("R", -1)):
        feet, hands = [], []
        for r in traces:
            foot, hand = r[k]
            u = foot[1] + 0.127
            angle = asin(u / 0.783)
            feet.append(u)
            hands.append(hand[1] + 0.52)
            errors.extend((abs(foot[0]-sign*0.161), abs(dist((foot[1], foot[2]-0.034), (-0.127, 0.936))-0.783),
                           abs(foot[1] + r["L" if k == "R" else "R"][0][1] + 0.254)))
            desired = (sign*0.248, -0.52 + 0.508*sin(0.645*angle), 0.904 + 0.508*cos(0.645*angle))
            errors.append(dist(hand, desired))
            a, b, start, end = r["rod." + k]
            ea = (sign*0.269, -0.815 + 0.218*sin(angle), 0.613 - 0.218*cos(angle))
            eb = (sign*0.273, -0.269 + 0.218*sin(angle), 0.936 - 0.218*cos(angle))
            errors.extend((dist(a, ea), dist(b, eb), dist(a, start), dist(b, end),
                           abs(dist(a, b) - dist(*traces[0]["rod." + k][:2]))))
            require(u * hands[-1] >= -1e-6, "Incorrect handle direction")
        errors.extend((dist(traces[0][k][0], traces[-1][k][0]), dist(traces[0][k][1], traces[-1][k][1])))
        lengths.append(max(feet)-min(feet))
        swings.append(max(hands)-min(hands))
    require(min(lengths) > 0.47 and min(swings) > 0.20, "Short travel")
    require(all(isfinite(e) and e < 0.001 for e in errors), "Drifting link or handle")
    return {"foot_mm": round(1000*min(lengths), 2), "hand_mm": round(1000*min(swings), 2),
            "same_side": True, "error_mm": round(1000*max(errors), 5)}
