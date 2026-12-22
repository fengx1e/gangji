"""Check the sign of the actual load travel, not just its amplitude.

The source signed phase is symmetrical except for the alternating pulldown.
Two templates start with the weight raised. Their first movement is a descent.
"""
import json
import math
from pathlib import Path

from gear_checks import require, extension

LOWER_FIRST = {"single-leg-press", "lever-romanian-deadlift-plate-loaded"}
REPLAYED = {"machine-plate-loaded-t-bar-row", "hammer-strength-single-arm-iso-lateral-row",
            "lyd_0204", "lyd_0220"}


def coordinates(record):
    sample = record["motion_sample"]
    if "gear" in sample:
        return {k: 1000 * item["load"][2] for k, item in sample["gear"].items()}
    if "loads" in sample:
        return {k: 1000 * item[1][2] for k, item in sample["loads"].items()}
    if "disc" in sample:
        return {"disc": 1000 * sample["disc"][2]}
    if "discs" in sample:
        return {str(j): 1000 * p[2] for j, p in enumerate(sample["discs"])}
    return {"stack": sample["lift_mm"]}


def replay(source, directory):
    """Accept added measurement channels only if the original evaluated surfaces match."""
    key = source["exercise"]
    require(key in REPLAYED, "Unexpected need for a replay: " + key)
    path = Path(directory) / "passes/measure01" / key / "qa-report.json"
    measured = json.loads(path.read_text(encoding="utf-8-sig"))
    require(measured["exercise"] == key and measured["passed"] and not measured["violations"] and
            measured["params"] == source["params"] and len(measured["frames"]) == 90, key)
    for a, b in zip(source["frames"], measured["frames"]):
        require(a["frame"] == b["frame"] and a["surface_sha256"] == b["surface_sha256"] and
                a["travel"] == b["travel"], "Replay drift " + key)
    return measured


def joint_check(station, frames, high, low):
    # Independent direction tests when the template exports an elbow/knee/hip angle.
    if station in {"pulldown", "row", "highrow", "tbar", "curl"}:
        field, sign = "elbow_L", 1
    elif station in {"press", "upperpress", "lowerpress", "lyingpress", "shoulder", "dips", "extension"}:
        field, sign = "elbow_L", -1
    elif station in {"seatedcurl", "lyingcurl", "kneelcurl"}:
        field, sign = "knee_L", 1
    elif station in {"seatedpress", "quad"}:
        field, sign = "knee_L", -1
    elif station in {"adduct", "abduct"}:
        field, sign = "hip_abd_L", 1 if station == "abduct" else -1
    else:
        return {}
    a, b = (frames[j]["joints"][field] for j in (low, high))
    require((b - a) * sign >= 15, f"Joint action mismatch on {station}: {field} {a} / {b}")
    return {"joint": field, "from_deg": round(a, 1), "to_deg": round(b, 1)}


def channels(key, mode, samples, phase):
    """A rising sum can conceal a reversed lever or motion of the resting arm."""
    origin = samples[0]
    require(mode in ("unilateral", "bilateral", "alternating"), "Unknown limb mode " + key)
    if len(origin) == 1:
        return {}
    if mode != "bilateral":
        require({name.split("/")[0] for name in origin} == {"L", "R"}, key)
    deviation = 0.
    for sample, pos in zip(samples, phase):
        offsets = {k: value-origin[k] for k, value in sample.items()}
        if mode == "bilateral":
            deviation = max(deviation, max(offsets.values())-min(offsets.values()))
        else:
            # Current unilateral demonstrations use the left limb. A signed
            # negative phase switches to the right only on the alternating rig.
            side = "R" if mode == "alternating" and pos < 0 else "L"
            moving = [d for k, d in offsets.items() if k.split("/")[0] == side]
            idle = [abs(d) for k, d in offsets.items() if k.split("/")[0] != side]
            deviation = max(deviation, max(idle), max(moving)-min(moving))
            if abs(pos) > 0.99:
                require(min(moving) > 15, "Wrong working arm " + key)
    require(deviation < 0.5, "Independent load mismatch " + key)
    return {"channels": len(origin), "limb_mode": mode, "max_channel_error_mm": round(deviation, 5)}


def direction(qa, station, alignment):
    key = qa["exercise"]
    replayed = not qa["frames"][0].get("motion_sample")
    if replayed:
        qa = replay(qa, alignment)
    frames = qa["frames"]
    require(len(frames) == 90, "Expected 90 frames " + key)
    phase = [f["travel"] for f in frames]
    active = [abs(u) for u in phase]
    if key in LOWER_FIRST:
        active = [1 - u for u in active]
    require(min(active) < 0.005 and max(active) > 0.99 and abs(active[-1] - active[0]) < 0.001, key)
    samples = [coordinates(f) for f in frames]
    require(samples[0] and all(s.keys() == samples[0].keys() for s in samples), key)
    values = {}
    for name in samples[0]:
        z = [s[name] for s in samples]
        require(all(math.isfinite(v) for v in z) and abs(z[-1] - z[0]) < 0.1, "Incomplete loop " + key)
        values[name] = round(max(z) - min(z), 2)
    require(max(values.values()) >= 15, "Insufficient load travel " + key)
    # Sum the active masses. The same test works for shared stacks, twin horns,
    # single-arm machines with an idle lever, and a differential.
    lift = [sum(sample.values()) for sample in samples]
    for i in range(1, len(lift)):
        d = lift[i] - lift[i-1]
        du = active[i] - active[i-1]
        if abs(d) > 0.1 and abs(du) > 1e-6:
            require(d*du > 0, f"Load moves the wrong way at {key} frame {i+1}")
    mini, maxi = (func(range(len(lift)), key=lift.__getitem__) for func in (min, max))
    require(active[mini] < 0.01 and active[maxi] > 0.99, "Peak mismatch " + key)
    result = {"stroke_mm": values, "starts_loaded": key in LOWER_FIRST, "replayed": replayed,
              "peak_frame": maxi + 1, "frames": len(frames)}
    result.update(channels(key, qa["params"]["limb_mode"], samples, phase))
    if key == "machine-back-extension":
        result.update(extension(qa))
    elif key == "ex_0007":
        for side, sign in (("L", 1), ("R", -1)):
            top = max(range(len(frames)), key=lambda i: sign*phase[i])
            joints = frames[top]["joints"]
            idle = "R" if side == "L" else "L"
            require(lift[top] - min(lift) > 0.97*(max(lift) - min(lift)) and
                    joints["elbow_" + side] - joints["elbow_" + idle] > 40, "Alternation " + key)
            result[side + "_peak"] = top + 1
    elif key != "horizontal-leg-press-calf-press":
        result.update(joint_check(station, frames, maxi, mini))
    return result
