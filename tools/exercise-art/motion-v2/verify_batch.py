"""Delivery checks for a production batch. All evidence stays outside the checkout."""

import argparse
import itertools
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inputs import Handoff, read, stem

ROOT = Path(__file__).resolve().parents[3]
FRAMES = list(range(1, 91))
SUFFIXES = ("-720.mp4", "-720.webp", "-360.webp")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def command(*args):
    result = subprocess.run(
        args,
        check=False,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
        timeout=120,
    )
    require(
        result.returncode == 0, (result.stderr or result.stdout or str(args)).strip()
    )
    return result.stdout.strip()


def compare_parameters(data, baseline, decisions, changes):
    drops = read(data.root / "build/work/class_overrides.json")["drop"]
    require(baseline, "Missing previous parameter snapshot")
    for key, entry in baseline.items():
        if key in drops and key not in data.master:
            continue
        require(key in data.entries, f"Missing previous exercise {key}")
        current = data.entries[key]["params"]
        for field, previous in entry["params"].items():
            value = current.get(field)
            if previous is None or value == previous:
                continue
            decision = decisions.get(key, {}).get(field, {})
            steps = data.instructions[key]["steps"]
            step = decision.get("step", 0)
            valid = (
                value is not None
                and value != "?"
                and decision.get("value") == value
                and isinstance(step, int)
                and 1 <= step <= len(steps)
                and decision.get("quote") == steps[step - 1]
                and bool(decision.get("reason", "").strip())
            )
            changes.append(
                {
                    "key": key,
                    "field": field,
                    "before": previous,
                    "after": value,
                    "decision": decision,
                    "verified": valid,
                }
            )
    errors = [f"{d['key']}.{d['field']}" for d in changes if not d["verified"]]
    require(
        not errors, f"Cleared or unsupported parameter changes: {', '.join(errors)}"
    )


def check_parameters(data, keys, review_dir, changes):
    baseline = read(review_dir / "previous.json")
    decisions = read(review_dir / "decisions.json")
    compare_parameters(data, baseline, decisions, changes)
    pending = []
    plan = (data.root / "blender/production-batches.md").read_text(encoding="utf-8-sig")
    for line in plan.splitlines():
        if "=?" in line and any(f"`{key}`" in line for key in keys):
            pending.append(line.split("`")[1])
    for key in keys:
        fields = data.entries[key]["params"]
        required = data.templates[data.entries[key]["motion"]]
        missing = {
            f for f, spec in required.items() if spec["required"] and f not in fields
        }
        missing.update(f for f, v in fields.items() if v is None or v == "?")
        pending.extend(f"{key}.{f}" for f in sorted(missing))
    require(not pending, "Pending parameters: " + ", ".join(pending))


def check_keys(data, batch, out, summary, passed, skipped):
    keys = data.batch(batch)
    drops = read(data.root / "build/work/class_overrides.json")["drop"]
    require(
        summary["batch"] == batch
        and len(passed + skipped) == len(keys)
        and set(passed + skipped) == set(keys),
        "Batch membership mismatch",
    )
    for key in keys:
        require(
            key not in drops and data.master[key]["priority"] == "P1",
            f"Invalid batch key {key}",
        )
        data.exercise(key)
    for item in out.iterdir():
        if item.is_dir():
            require(item.name in keys, f"Unknown exercise folder {item.name}")
    for path in out.rglob("*"):
        name = path.name
        require(
            not re.search(
                r"(^|[^a-zA-Z0-9])(?:rp_|2-to-1-landing|90-90-hip-switches)", name
            ),
            f"Legacy identifier {name}",
        )
        if path.suffix.lower() in (".mp4", ".webp", ".gif"):
            key = path.parent.name
            require(
                key in passed
                and path.parent == out / key
                and name in {key + s for s in SUFFIXES},
                f"Unexpected or stale media {path.relative_to(out)}",
            )


def check_primary_pixels(mask_counts, report):
    """Screen for occlusion separately from material/weight verification.

    The Body V3 coral palette has a much larger red-green difference on
    primary muscles. Use a conservative lower bound after WebP chroma
    subsampling. Only count fully lit frames, excluding alternating fades.
    """
    if not any(weight == 1 for weight in report["weights"].values()):
        return
    active = [
        count
        for count, strength in zip(mask_counts, report["frame_strength"], strict=True)
        if strength > 0.9
    ]
    require(bool(active), "No full-strength highlight samples")
    require(
        max(active) >= 40 and sum(v >= 16 for v in active) * 3 >= len(active),
        f"Primary muscle obscured in 360 px view (peak {max(active)} px, {sum(v >= 16 for v in active)}/{len(active)} readable frames)",
    )


def check_picture_margin(green, frame):
    """Keep visible skin and hardware clear of all edges in the App preview.

    The studio floor shadow is deliberately lighter than the body. Check
    the green channel to catch coral highlights and dark fixtures alike.
    """
    w, h = green.size
    m = max(1, round(w * 8 / 360))
    areas = {
        "left": (0, 0, m, h),
        "right": (w - m, 0, w, h),
        "top": (0, 0, w, m),
        "bottom": (0, h - m, w, h),
    }
    for edge, box in areas.items():
        require(
            green.crop(box).getextrema()[0] >= 196,
            f"Frame {frame}: foreground inside {m} px {edge} margin",
        )


def check_webp(path, size, visibility_report=None):
    with Image.open(path) as image:
        require(
            image.format == "WEBP"
            and image.size == (size, size)
            and image.n_frames == 90
            and image.info["loop"] == 0,
            f"Invalid animation {path.name}",
        )
        counts = []
        first = image.convert("RGB").tobytes()
        elapsed = 0
        for i in range(90):
            image.seek(i)
            image.load()
            elapsed += image.info["duration"]
            if visibility_report is not None:
                rgb = image.convert("RGB")
                green = rgb.getchannel("G")
                check_picture_margin(green, i + 1)
                diff = ImageChops.subtract(rgb.getchannel("R"), green)
                counts.append(sum(diff.histogram()[107:]))
        if visibility_report is not None:
            check_primary_pixels(counts, visibility_report)
        require(
            elapsed == 3000 and first == image.convert("RGB").tobytes(),
            f"Loop error {path.name}",
        )


def lower_contacts(params):
    """Expected probes are dictated by supports, even when the motion is unilateral."""

    def both(label):
        return {label + "." + s for s in "LR"}

    action = params.get("lower_variant")
    support = params.get("support")
    if action == "plantarflexion" or params.get("arm_path") == "scapula_elevate":
        if support == "bench_seat":
            return both("tread") | both("thigh") | {"pelvis / seat"}
        return both("tread") | (
            {"pelvic pad"} if support == "hip_pad" else both("shoulder")
        )
    if action == "hip_thrust":
        return both("footplate") | {"chest_pad", "hip load", "hip crease"}
    if action in ("abduction", "adduction"):
        return both("step") | both("thigh") | {"pelvis / seat", "chest_pad"}
    single = params.get("limb_mode") == "unilateral"
    keys = {"pivot alignment"}
    if single:
        keys.add("passive foot")
    if action == "kickback":
        return keys | both("forearm") | {"sole / step", "support knee"}
    keys.update({"lower leg.L"} if single else both("lower leg"))
    if params.get("body_setup") == "prone":
        return keys | {"chest_pad", "pelvis / cushion"}
    if params.get("body_setup") == "kneeling":
        return keys | {"support knee"}
    return (
        keys
        | {"chest_pad", "pelvis / seat"}
        | both("seat front" if action == "knee_extension" else "upper thigh")
    )


def check_sled(params, rows):
    """Require the relevant skin contacts, motion direction and real load drive."""
    action = params["lower_variant"]
    calf = params.get("foot_pivot") == "forefoot" or action == "plantarflexion"
    single = params.get("limb_mode") == "unilateral"
    active = "L" if single else "LR"
    expected = {
        tag + "." + s
        for tag in ("grip_center", "grip_surface", "forearm length", "shin length")
        for s in "LR"
    }
    drive = set()
    if action == "sissy":
        expected.update(tag + "." + s for tag in ("foot", "shin", "calf") for s in "LR")
    elif action == "belt":
        drive = {"central", "harness"}
        expected.update(("foot.L", "foot.R", "belt.L", "belt.R"))
    else:
        drive = {"rocker.central" if action == "pendulum" else "carriage"}
        if (
            params.get("trajectory") == "linear_horizontal"
            or params["resistance"] == "cable_stack"
        ):
            drive.add("central")
        expected.update(tag + "." + s for tag in ("tread", "forefoot") for s in active)
        if calf:
            expected.update("metatarsal." + s for s in active)
        else:
            expected.update("heel." + s for s in active)
        if single:
            expected.update(("passive foot", "foot.R"))
        expected.add("chest_pad")
        if params["body_setup"] == "seated":
            expected.add("pelvis / seat")
        else:
            expected.update(("shoulder.L", "shoulder.R"))
            if params["support"] != "bench_chest":
                expected.add("hips / support")
    for row in rows:
        frame = row["frame"]
        contacts = row["contact_mm"]
        lines = row.get("lines_mm") or {}
        require(
            expected.issubset(contacts),
            f"Missing contact {expected - set(contacts)} frame {frame}",
        )
        require(
            all(
                0
                <= contacts[k]
                <= (
                    1
                    if k.startswith(
                        ("grip_center", "passive foot", "shin length", "forearm length")
                    )
                    else 10
                )
                for k in expected
            ),
            f"Sled contact frame {frame}",
        )
        if calf:
            for side in active:
                require(
                    contacts["metatarsal." + side] < 4
                    and row["penetration_mm"].get("forefoot outside." + side) == 0
                    and row["penetration_mm"].get("heel over tread." + side) == 0,
                    f"Missing ball of foot support or heel clearance frame {frame}",
                )
        require(
            set(lines) == drive and not row.get("cable_skin_hits"),
            f"Unverified resistance frame {frame}",
        )
        if drive:
            require(
                all(0 <= x < 1 for x in lines.values())
                and row["sync_mm"] == max(lines.values()),
                f"Lost carriage frame {frame}",
            )
    for side in active:
        angles = [r["joints"]["knee_" + side] for r in rows]
        if calf:
            require(
                3 < min(angles) and max(angles) < 23 and max(angles) - min(angles) < 2,
                "Calf press depends on knee extension",
            )
        elif action in ("pendulum", "belt", "hack"):
            require(
                3 < min(angles) < 24
                and 92 < max(angles) < 136
                and angles[0] < angles[37],
                "Incorrect squat range",
            )
        elif action == "leg_press":
            require(
                3 < min(angles) < 23 and 80 < max(angles) < 137,
                "Incomplete press or locked knee",
            )
            outward = params["trajectory"] == "linear_horizontal" and not single
            require((angles[0] > angles[37]) == outward, "Reversed leg press sequence")


def check_posterior(params, rows):
    """Check each working side and each independent support on the evaluated skin."""

    def pair(*names):
        return {name + "." + side for name in names for side in "LR"}

    variant = params.get("lower_variant", params.get("core_variant"))
    required = pair("forearm length", "shin length")
    if variant == "hip_hinge":
        required.update(pair("hip"))
        required.add("hip axis")
        required.update(("tread.L", "roller.L"))
        if params["limb_mode"] == "unilateral":
            required.add("free ankle")
        else:
            required.update(("tread.R", "roller.R"))
    elif variant == "side_bend":
        required.update(pair("tread", "roller", "palm / occiput"))
        required.add("lateral hip")
    elif variant == "nordic":
        required.update(pair("knee axis", "knee", "kneecap", "instep"))
        partner = params["cycle"] == "eccentric"
        if partner:
            required.update(
                pair(
                    "partner hold",
                    "helper knee",
                    "helper instep",
                    "forearm length.helper",
                )
            )
        else:
            required.update(pair("roller"))
        for side in "LR":
            angles = [r["joints"]["knee_" + side] for r in rows]
            require(
                angles[0] > 80 and angles[58] < 25 and angles[-1] > 80,
                "Incomplete Nordic descent or return",
            )
    elif variant == "ghr":
        required.update(pair("knee axis", "knee", "top", "under", "tread"))
        for side in "LR":
            angles = [r["joints"]["knee_" + side] for r in rows]
            require(
                max(angles[:19]) - min(angles[:19]) < 1
                and angles[37] - angles[18] > 55,
                "GHD must extend hips before flexing the knees",
            )
    else:
        raise ValueError("Unverified posterior support")
    for r in rows:
        f = r["frame"]
        expected = required.copy()
        if variant == "nordic":
            if partner:
                require(
                    {"two actors", "helper / floor", "helper palms"}
                    <= r["penetration_mm"].keys(),
                    f"Missing second actor collision audit at {f}",
                )
            if r["travel"] >= 0.888 or f == 59:
                expected.update(pair("catch", "palm heel"))
        if variant == "hip_hinge" and "fingers / ear.L" in rows[0]["contact_mm"]:
            expected.update(pair("fingers / ear"))
        for label in expected:
            tolerance = (
                1
                if label.startswith(
                    (
                        "hip axis",
                        "free ankle",
                        "knee axis",
                        "forearm length",
                        "shin length",
                    )
                )
                else 10
            )
            require(
                0 <= r["contact_mm"].get(label, math.inf) <= tolerance,
                f"Incomplete {variant} support {label} at {f}",
            )


def check_portable(params, rows):
    """Check ball contacts or unwrapped wheel travel against measured geometry."""
    ball = params["equipment"] == "ball"
    require(ball or params["equipment"] == "wheel", "Unexpected portable prop")
    contacts = (
        ("ball", "palm", "finger pads")
        if ball
        else ("grip_center", "grip_surface", "knee axis", "knee pad", "instep")
    )
    required = {
        name + "." + side
        for name in contacts + ("forearm length", "shin length")
        for side in "LR"
    }
    if ball:
        required.update(("stationary ball", "ball / floor"))
    arc = 0.0
    initial = previous = rows[0]["motion_sample"]
    for r in rows:
        info = r["motion_sample"]
        f = r["frame"]
        for label in required:
            limit = (
                1
                if label.startswith(
                    (
                        "grip_center",
                        "knee axis",
                        "forearm length",
                        "shin length",
                        "ball / floor",
                        "stationary ball",
                    )
                )
                else 10
            )
            require(
                0 <= r["contact_mm"].get(label, math.inf) <= limit,
                f"Invalid support {label} at {f}",
            )
        if ball:
            require(
                info["head_mm"] >= 5 and abs(info["hip_offset_mm"]) < 12,
                f"Head clearance or plank line at {f}",
            )
        else:
            lines = r["lines_mm"]
            require(
                set(lines) == {"wheel arc", "wheel height", "wheel lateral"}
                and all(0 <= v < 1 for v in lines.values()),
                f"Invalid rolling constraint at {f}",
            )
            require(0 < info["radius"] == initial["radius"], "Wheel geometry changed")
            arc += (
                math.remainder(info["roll_rad"] - previous["roll_rad"], 2 * math.pi)
                * info["radius"]
            )
            require(
                abs(initial["axle_y"] - info["axle_y"] - arc) < 0.001,
                f"Slip at frame {f}",
            )
            require(
                (previous["axle_y"] - info["axle_y"]) * (1 if f <= 38 else -1)
                >= -0.0001,
                f"Axle reversed during a stroke at {f}",
            )
            for side in "LR":
                require(2 <= r["joints"]["elbow_" + side] <= 18, f"Arm bent at {f}")
                if f in (1, 90):
                    require(
                        r["contact_mm"]["axle below shoulder." + side] < 1,
                        "Incorrect starting axle position",
                    )
        previous = info
    bottom = rows[37]["motion_sample"]
    if ball:
        require(
            initial["trunk_mm"] - bottom["trunk_mm"] > 210
            and 0 < bottom["trunk_mm"] < 100,
            "Incomplete elevated push-up",
        )
    else:
        require(
            abs(arc) < 0.001
            and initial["axle_y"] - bottom["axle_y"] > 0.7
            and abs(bottom["spine_deg"]) < 10,
            "Incomplete rollout",
        )


def check_diagonal_curl(rows):
    """Verify the loaded end, the forearm and the elbow separately."""
    depth = [r["motion_sample"]["elbow_y_mm"] for r in rows]
    require(max(depth) - min(depth) < 1, "Curl elbow moves in depth")
    pause = [r for r in rows if abs(1 - r["travel"]) < 1e-6]
    require(
        len(pause) >= 30 and len(pause) == pause[-1]["frame"] - pause[0]["frame"] + 1,
        "Missing continuous one-second hold",
    )
    for r in pause:
        motion = r["motion_sample"]
        require(0 <= motion["forearm_deg"] < 25, "Forearm inclination at peak")
        require(
            motion["inner_cap_mm"][0] < motion["handle_x_mm"] < 0
            and motion["wrist_x_mm"] < 0,
            "Wrist and grip must cross the sternum",
        )
    require(
        rows[0]["joints"]["elbow_L"] < 18 and pause[0]["joints"]["elbow_L"] > 110,
        "Incomplete cross-body curl",
    )


def check_held_bell(rows):
    """Both heels on the upper face, fingertips reaching the lower cap."""
    for r in rows:
        c = r["contact_mm"]
        require(0 <= c.get("hand spacing", math.inf) <= 10, "Hands not together")
        for side in "LR":
            for tag in (
                "palm_heel",
                "top face",
                "hand_platform",
                "tip / lower rim",
                "lower rim",
            ):
                value = c.get(tag + "." + side, math.inf)
                require(0 <= value <= 5, f"Missing {tag} on {side}, frame {r['frame']}")
            require(
                c.get("forearm length." + side, math.inf) < 1,
                "Unreachable palm contact",
            )
    for side in "LR":
        angles = [r["joints"]["elbow_" + side] for r in rows]
        require(
            angles[0] < 18 and max(angles) > 95 and angles[-1] < 18,
            "Incomplete close-grip push-up",
        )


def check_dumbbell_support(report):
    config = report["params"]
    rows = report["frames"]
    if config.get("lower_variant") == "good_morning":
        require(
            all(
                0 <= r["contact_mm"].get("shoulder shelf", math.inf) <= 2 for r in rows
            ),
            "Dumbbell off shoulder",
        )
    if (
        config.get("stance") == "kickstand"
        and config.get("load_count") == 1
        and report["motion"] == "髋铰链"
    ):
        for r in rows:
            m = r["motion_sample"]
            require(
                m["loaded_side"] == "R"
                and m["stride_mm"] > 100
                and m["rear_heel_rise_mm"] > 20
                and r["contact_mm"]["foot.L"] < 5,
                "Expected right-hand load and planted left lead foot",
            )
        require(set(report["frame_sides"]) == {"L"}, "Highlight the lead leg")
    if report["motion"] == "反向飞鸟" and config["body_setup"] == "seated":
        top = [r for r in rows if r["travel"] >= 0.99999]
        require(
            top
            and all(
                abs(r["motion_sample"]["handle_minus_shoulder_mm." + side]) < 20
                for r in top
                for side in "LR"
            ),
            "Top of seated fly not level with shoulders",
        )


def check_support_contacts(params, rows, toe_hold=False):
    """Check fingertip contact, head support and the full set of posture-specific braces."""
    reclined = (
        params.get("body_setup") == "supine"
        and params.get("arm_path")
        and params.get("support") in {"bench_back", "floor_mat"}
    )
    expected = {}
    if params.get("upper_variant") == "concentration":
        expected.update(
            {"elbow / inner thigh": 2, "brace / free hand": 2, "brace / fingers": 4}
        )
    if params.get("equipment") == "dumbbell":
        if params.get("leg_shape") == "figure_four":
            expected["figure four / ankle"] = 2
        if params.get("load_position") == "thigh":
            expected.update({"thigh.L": 2, "thigh.R": 2})
    if (
        params.get("upper_variant") == "preacher"
        and params.get("body_setup") == "standing"
    ):
        label = (
            "elbow pad"
            if params.get("equipment") == "dumbbell"
            else "upper arm / preacher"
        )
        expected.update({label: 4, "distal arm / preacher": 4})
    seated_ankle = (
        params.get("equipment") == "dumbbell"
        and params.get("lower_variant") == "dorsiflexion"
        and params.get("body_setup") == "seated"
        and params.get("leg_shape") == "straight"
    )
    straight_cuff = (
        params.get("equipment") == "cable"
        and params.get("attachment") == "ankle_cuff"
        and params.get("leg_shape") == "straight"
    )
    if seated_ankle or straight_cuff:
        # A kneeling or standing brace can be flexed independently of
        # the cuffed leg. The two feet move together for a shared bell.
        for side in "LR" if seated_ankle else "L":
            require(
                all(
                    0
                    <= r["joints"].get("knee_" + side, math.inf)
                    <= (15 if seated_ankle else 21)
                    for r in rows
                ),
                f"Straight leg bent on side {side}",
            )
            if seated_ankle:
                expected.update(
                    {
                        "chest_pad": 3,
                        "foot." + side: 1,
                        side + " bell": 2,
                        "palm / thigh." + side: 2,
                    }
                )
                heights = [r["motion_sample"]["toe_z_mm." + side] for r in rows]
                require(
                    all(math.isfinite(h) for h in heights)
                    and max(heights) - min(heights) >= 80
                    and min(h for h, r in zip(heights, rows) if r["travel"] > 0.99)
                    >= heights[0] + 80,
                    f"Incomplete toe lift on side {side}",
                )
    if params.get("equipment") == "dumbbell" and params.get("load_position") == "hips":
        expected.update({"hip / weight": 3, "grip_surface.L": 3, "grip_surface.R": 3})
        for row in rows:
            m = row["motion_sample"]
            # Compare the actual carrier with the two hip joints. For
            # figure four the left (supporting) hip is the load centre.
            require(
                abs(
                    m["bell_x_mm"]
                    - (
                        m["support_hip_x_mm"]
                        if params["leg_shape"] == "figure_four"
                        else 0
                    )
                )
                < 12
                and abs(m["bell_minus_hip_y_mm"]) <= 75,
                f"Load off the pelvic crease at frame {row['frame']}",
            )
    if not (toe_hold or reclined or expected):
        return
    if toe_hold:
        require(any(r["travel"] > 0.999 for r in rows), "Incomplete toe squat")
    for r in rows:
        contacts = r["contact_mm"]
        frame = r["frame"]
        for label, limit in expected.items():
            require(
                0 <= contacts.get(label, math.inf) <= limit,
                f"Missing support {label} frame {frame}",
            )
        if reclined:
            require(
                0 <= contacts.get("occiput / support", math.inf) <= 2,
                f"Unsupported head frame {frame}",
            )
            grade = params.get("bench_incline")
            if grade in ("incline", "steep_incline", "decline"):
                count = 10 if grade == "decline" else 6
                require(
                    all(
                        contacts.get(f"bench joint {i}", math.inf) == 0
                        for i in range(count)
                    ),
                    f"Disconnected bench frame {frame}",
                )
                labels = ["pelvis / bench seat"]
                if grade == "decline":
                    labels += ["roller.L", "roller.R"]
                require(
                    all(0 <= contacts.get(label, math.inf) <= 2 for label in labels),
                    f"Missing bench support frame {frame}",
                )
        if toe_hold:
            for side in "LR":
                for label in ("toe grip", "toe thumb", "toe index", "toe middle"):
                    require(
                        0 <= contacts.get(label + "." + side, math.inf) <= 2,
                        f"Incomplete toe hold {label}.{side} frame {frame}",
                    )
                if r["travel"] > 0.999:
                    require(
                        0 <= contacts.get("elbow guide." + side, math.inf) <= 2,
                        f"Missing inner knee support {side} frame {frame}",
                    )


def check_pose_landmarks(report):
    """Check support and reversal landmarks that disappear between summary frames."""
    params, rows = report["params"], report["frames"]
    if (
        report.get("asset_group") == "dumbbells"
        and report.get("motion") == "踝部屈伸"
        and params.get("body_setup") == "standing"
    ):
        one = params["load_count"] == 1
        single = params["limb_mode"] == "unilateral"
        expected = {"grip_center.L", "grip_surface.L"}
        if one:
            expected.update({"brace", "step.L"})
        else:
            expected.update({"grip_center.R", "grip_surface.R", "foot.L"})
            expected.add("ankle brace" if single else "foot.R")
        for row in rows:
            contacts = row["contact_mm"]
            require(
                all(0 <= contacts.get(label, math.inf) <= 10 for label in expected)
                and ("brace" in contacts) == one
                and ("grip_center.R" in contacts) != one,
                "Calf raise load count or support mismatch",
            )
            if single and not one:
                require(
                    contacts["ankle brace"] <= 2
                    and all(
                        0 <= row["penetration_mm"].get(label, math.inf) <= 5
                        for label in (
                            "free foot / stance leg",
                            "free foot / stance foot",
                            "crossed legs",
                        )
                    ),
                    "Unverified contact between the free foot and the stance ankle",
                )
    if (
        report.get("motion") == "悬垂/撑架举腿"
        and params.get("load_position") == "suspended"
        and params.get("equipment") == "parallel_bars"
    ):
        for row in rows:
            require(
                all(
                    0 <= row["contact_mm"].get(f"instep / shaft.{side}", math.inf) <= 2
                    for side in "LR"
                )
                and all(
                    0
                    <= row["penetration_mm"].get(f"loaded {region} pair", math.inf)
                    <= 5
                    for region in ("leg", "foot")
                ),
                "Missing foot clamp or leg clearance",
            )
    if report.get("motion") == "举重提拉" and params.get("start_height") == "hang":
        middle = rows[report["poses"][1] - 1]
        require(
            all(
                0 <= middle["contact_mm"].get(label, math.inf) <= 10
                for label in (
                    "bar / mid thigh height",
                    "shaft / thigh.L",
                    "shaft / thigh.R",
                )
            ),
            "Missing mid-thigh hang position",
        )
    if (
        params.get("core_variant") == "russian_twist"
        and params.get("equipment") == "bodyweight"
    ):
        require(
            all(any(s * row["travel"] > 0.995 for row in rows) for s in (-1, 1)),
            "Incomplete twist",
        )
        for row in rows:
            labels = [f"clasp tip {j}" for j in range(1, 6)] + ["palms"]
            if abs(row["travel"]) > 0.995:
                labels.append("floor tap")
            require(
                all(
                    0 <= row["contact_mm"].get(label, math.inf) <= 2 for label in labels
                ),
                f"Missing hand clasp or floor touch frame {row['frame']}",
            )
    if params.get("core_variant") == "bird_dog":
        require(any(r["travel"] > 0.999 for r in rows), "No contralateral reach")
        for row in rows:
            labels = ["diagonal support", "ground / hand.L", "ground / leg.R"]
            if row["travel"] > 0.999:
                labels += ["wrist / shoulder level.R", "ankle / hip level.L"]
            require(
                all(
                    0 <= row["contact_mm"].get(label, math.inf) <= 10
                    for label in labels
                ),
                f"Invalid diagonal support or reach frame {row['frame']}",
            )
    if (
        params.get("arm_path") == "lateral_lift"
        and params.get("pulley_position") == "chest"
        and params.get("limb_mode") == "unilateral"
        and report.get("asset_group") == "cables"
    ):
        require(
            all(
                0 <= r["contact_mm"].get("hand / waist.R", math.inf) <= 2 for r in rows
            ),
            "Free hand lifted off waist",
        )


def check_media(out, key, report, steps=()):
    require(
        report["exercise"] == key
        and report.get("mode") == "full"
        and report["passed"] is True
        and report["violations"] == []
        and report["summary"]["frames"] == 90
        and [row["frame"] for row in report["frames"]] == FRAMES,
        "Incomplete full QA",
    )
    require(report["summary"]["loop_matrix_delta"] <= 1e-6, "Bone loop mismatch")
    toe_hold = (
        report.get("motion") == "深蹲"
        and steps
        and "脚尖" in steps[0]
        and "抓" in steps[0]
    )
    check_pose_landmarks(report)
    check_support_contacts(
        report["params"],
        report["frames"],
        bool(toe_hold or "toe grip.L" in report["frames"][0]["contact_mm"]),
    )
    if report.get("asset_group") == "dumbbells":
        check_dumbbell_support(report)
        params = report["params"]
        if (
            params.get("arm_path") == "elbow_flexion"
            and params.get("upper_variant") == "cross_body"
        ):
            check_diagonal_curl(report["frames"])
        if (
            report.get("motion") == "俯卧撑"
            and params.get("grip_width") == "narrow"
            and params.get("load_count") == 1
        ):
            check_held_bell(report["frames"])
    if report.get("asset_group") == "small_props":
        check_portable(report["params"], report["frames"])
    if report.get("asset_group") == "posterior_support":
        check_posterior(report["params"], report["frames"])
    if report.get("asset_group") == "sled_station":
        check_sled(report["params"], report["frames"])
    for row in report["frames"]:
        if report.get("asset_group") == "lower_lever":
            for label in lower_contacts(report["params"]):
                limit = 1 if label in ("pivot alignment", "passive foot") else 10
                require(
                    0 <= row.get("contact_mm", {}).get(label, math.inf) <= limit,
                    f"Missing or out of range {label} at frame {row['frame']}",
                )
        if report.get("asset_group") == "smith_rack":
            lines = row.get("lines_mm", {})
            require(
                set(lines) == {"guide.L", "guide.R", "level", "stops"}
                and all(0 <= v < 1 for v in lines.values())
                and row["sync_mm"] == max(lines.values()),
                f"Unverified Smith carriage frame {row['frame']}",
            )
        if report.get("asset_group") in {
            "cables",
            "lever_station",
            "lower_lever",
        } and report["params"].get("equipment") in {"cable", "lever"}:
            lines = row.get("lines_mm", {})
            if report["params"].get("equipment") == "lever":
                common = report.get("asset_group") == "lever_station" and (
                    report["params"].get("body_setup") in ("prone", "hinge")
                    or report["params"].get("core_variant")
                    in ("spinal_flexion", "rotation")
                    or report["params"].get("lower_variant") == "hip_hinge"
                    or report["params"].get("arm_path") == "shoulder_extension"
                )
                common = common or report.get("asset_group") == "lower_lever"
                measured = {"rocker.central"} if common else {"rocker.L", "rocker.R"}
                if report.get("asset_group") == "lower_lever" and report["params"].get(
                    "lower_variant"
                ) in ("abduction", "adduction"):
                    measured.update(("rocker.L", "rocker.R"))
                if report["params"]["resistance"] == "cable_stack":
                    measured.update(("central",) if common else ("L", "R"))
                require(
                    set(lines) == measured,
                    f"Missing lever or suspended weight measurement frame {row['frame']}",
                )
            require(
                not row.get("cable_skin_hits"),
                f"Cable through skin frame {row['frame']}",
            )
            require(
                bool(lines)
                and all(0 <= x < 1 for x in lines.values())
                and row["sync_mm"] == max(lines.values()),
                f"Unverified cable stroke frame {row['frame']}",
            )
        if (
            report.get("asset_group") == "lever_station"
            and report["params"].get("target") == "upper_chest"
        ):
            require(
                all(row["contact_mm"].get("knee." + s, math.inf) <= 3 for s in "LR"),
                f"High-row thigh roller gap frame {row['frame']}",
            )
        if report.get("asset_group") == "dumbbells" and row["frame"] > 1:
            rotations = row["rotation_step_deg"]
            require(
                all(
                    part + "." + side in rotations
                    for part in ("upperarm01", "lowerarm01", "wrist")
                    for side in ("L", "R")
                )
                and all(0 <= v <= 22 for v in rotations.values()),
                f"Arm rotation discontinuity frame {row['frame']}",
            )
        for name, limit in (("contact_mm", 10), ("penetration_mm", 5)):
            values = row[name].values()
            require(
                values and all(math.isfinite(v) and v <= limit for v in values),
                f"{name} frame {row['frame']}",
            )
        require(
            row["drift_mm"] <= 1
            and (row.get("sync_mm") is None or row["sync_mm"] <= 1)
            and row.get("face_mm", 30) >= 30,
            f"Contact or clearance frame {row['frame']}",
        )
    paths = [out / key / (key + s) for s in SUFFIXES]
    video = json.loads(
        command(
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-of",
            "json",
            "-show_streams",
            "-select_streams",
            "v:0",
            str(paths[0]),
        )
    )["streams"][0]
    require(
        (
            video["width"],
            video["height"],
            video["codec_name"],
            video["avg_frame_rate"],
            int(video["nb_read_frames"]),
            float(video["duration"]),
        )
        == (720, 720, "h264", "30/1", 90, 3),
        "Invalid video",
    )
    check_webp(paths[1], 720)
    check_webp(paths[2], 360, report)


def check_highlights(exercise, report):
    require(report["weights"] == exercise.weights, "Weights differ from mf")
    single = exercise.unilateral or exercise.params["limb_mode"] == "unilateral"
    alternating = exercise.params["limb_mode"] == "alternating"
    expected = ["L" if single else "both"] * 90
    twisting = exercise.params.get("core_variant") == "russian_twist"
    if alternating:
        expected = ["L" if f <= 45 or f == 90 else "R" for f in FRAMES]
        if twisting or exercise.params.get("core_variant") == "heel_touch":
            expected = ["L" if side == "R" else "R" for side in expected]
        sweeps = exercise.params.get(
            "core_variant"
        ) == "straight_leg_raise" and exercise.params.get("foot_contact") in (
            "airborne",
            "scissor",
        )
        if sweeps:
            import math

            cycles = 2 if exercise.params["foot_contact"] == "scissor" else 3
            travel = [
                math.sin(2 * cycles * math.pi * (f - 1) / 89) if f < 90 else 0.0
                for f in FRAMES
            ]
            expected = ["L" if t >= 0 else "R" for t in travel]
            require(
                all(
                    abs(t - r["travel"]) < 1.0e-5
                    for t, r in zip(travel, report["frames"], strict=True)
                ),
                "Kicking phase differs from leg signal",
            )
        values = report["frame_strength"]
        require(len(values) == 90, "Missing handover samples")
        if twisting:
            other = report.get("opposite_strength", [])
            require(
                all(v == 1.0 for v in values)
                and len(other) == 90
                and all(0 <= v <= 1 for v in other),
                "Missing core brace or contralateral emphasis",
            )
            values = [1.0 - v for v in other]
        for value, row in zip(values, report["frames"], strict=True):
            x = min(1.0, abs(row["travel"]) / (0.42 if twisting else 0.21))
            if (
                exercise.params.get("step_direction") == "walking"
                or (
                    exercise.motion == "踝部屈伸"
                    and exercise.params.get("cycle") == "eccentric"
                )
                or exercise.params.get("phase_variant") == "bound"
                or (
                    exercise.motion == "卷腹"
                    and exercise.params.get("upper_variant") == "cross_body"
                )
            ):
                x = min(
                    1.0, min(abs(row["travel"] - t) for t in (0.0, 0.5, 1.0)) / 0.082
                )
            if sweeps:
                x = abs(row["travel"])
            require(
                abs(value - x * x * (3 - 2 * x)) < 1e-5, "Incorrect highlight easing"
            )
        require(
            values[0] == values[-1] == 0
            and max(abs(a - b) for a, b in itertools.pairwise(values)) < 0.36
            and max(values[44:46]) < 0.36
            and values[-2] < 0.36,
            "Highlight handover discontinuity",
        )
    require(
        report["frame_sides"] == expected and set(report["materials"]) == set(expected),
        "Incorrect active side or timing",
    )
    for side, masks in report["materials"].items():
        target = {
            arm: exercise.weights if side in ("both", arm) else {} for arm in ("L", "R")
        }
        if twisting:
            target["R" if side == "L" else "L"] = {"abs": exercise.weights["abs"]}
        require(masks == target, f"Incorrect material masks or colors for {side}")


def check_repository(data, base):
    branch = command("git", "branch", "--show-current")
    require(branch.startswith("codex/") and branch != base, "Unexpected PR head")
    require(not command("git", "status", "--porcelain"), "Uncommitted changes")
    pr = json.loads(
        command(
            "gh",
            "pr",
            "view",
            branch,
            "--json",
            "state,baseRefName,baseRefOid,headRefName,headRefOid,mergeable,url",
        )
    )
    require(
        pr["headRefName"] == branch
        and pr["baseRefName"] == base
        and pr["state"] == "OPEN"
        and pr["headRefOid"] == command("git", "rev-parse", "HEAD")
        and pr["mergeable"] == "MERGEABLE",
        "Check PR target, pushed commit and mergeability",
    )
    main = command("gh", "api", "repos/{owner}/{repo}/commits/main", "--jq", ".sha")
    if main != command("git", "rev-parse", "origin/main") or pr[
        "baseRefOid"
    ] != command("git", "rev-parse", f"origin/{base}"):
        command("git", "fetch", "origin", "main", *([] if base == "main" else [base]))
    require(main == command("git", "rev-parse", "origin/main"), "Stale main")
    require(
        pr["baseRefOid"] == command("git", "rev-parse", f"origin/{base}"),
        "Stale PR base",
    )
    command("git", "merge-tree", "--write-tree", "origin/main", "HEAD")
    check_diff(data, f"origin/{base}...HEAD")
    return pr["url"]


def check_diff(data, revision):
    files = command("git", "diff", "--no-renames", "--name-only", revision).splitlines()
    paths = []
    for path in files:
        require(
            path.startswith("tools/exercise-art/")
            and Path(path).suffix in {".py", ".ps1", ".md"},
            f"Unexpected PR file {path}",
        )
        if (ROOT / path).exists() and path.endswith(".py"):
            paths.append(path)
    diff = command("git", "diff", "--no-renames", "--unified=0", revision)
    added = "\n".join(
        s[1:]
        for s in diff.splitlines()
        if s.startswith("+") and not s.startswith("+++")
    )
    require(
        not re.search(r"^(?:GIT binary patch|Binary files )", diff, re.MULTILINE),
        "Binary content",
    )
    require(
        not re.search(
            r"(?i)\b[a-z]:[\\/]|/(?:users|home)/[^/\s]+/|\\\\[^\\\s]+\\users\\", added
        ),
        "Local path found",
    )
    require(
        not re.search(r"""["'](?:steps|tips|movekit|old_ids|mf)["']\s*:""", added),
        "Possible private data",
    )
    names = {row["name"] for row in data.master.values()}
    literals = set(re.findall(r"""['"\x60]([^'"\x60\n]+?)['"\x60]""", added))
    for key, row in data.instructions.items():
        require(
            not any(step in added for step in row["steps"] if len(step) >= 10),
            "Instruction text in PR",
        )
        require(
            key not in literals or "-" not in key and "_" not in key,
            "Catalog key in PR",
        )
        if row["name"] not in data.templates:
            require(row["name"] not in literals, "Exercise name in PR")
    for line in added.splitlines():
        if line.startswith(("|", "- ", "* ")):
            require(
                not any(
                    name in data.master or name in names
                    for name in (s.strip() for s in line.lstrip("-* ").split("|"))
                ),
                "Catalog list in PR",
            )
    command("ruff", "check", *(paths or ["tools/exercise-art/motion-v2"]))


def verify(data, batch, out, summary, review_dir, base):
    result = {
        "batch": batch,
        "passed": False,
        "directory": str(out),
        "changes": [],
        "checks": {},
    }
    path = out / f"machine-batch-{batch:03}.json"
    passed = [stem(key) for key in summary["passed"]]
    skipped = [row["key"] for row in summary["failures"]]
    result.update(rendered=passed, skipped=skipped)

    def check(name, target, function, *args):
        group = result["checks"].setdefault(name, {"passed": 0, "errors": []})
        try:
            value = function(*args)
            if value:
                result["pr"] = value
            group["passed"] += 1
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            subprocess.SubprocessError,
        ) as exc:
            group["errors"].append({"target": target, "error": str(exc)})

    check(
        "parameters",
        "plan",
        check_parameters,
        data,
        passed,
        review_dir,
        result["changes"],
    )
    check("keys", "batch", check_keys, data, batch, out, summary, passed, skipped)
    for key in passed:

        def media(key=key):
            qa = read(out / key / "qa-report.json")
            require(
                qa["params"] == data.exercise(key).params, "Render parameters are stale"
            )
            check_media(out, key, qa, data.exercise(key).steps)

        def highlights(key=key):
            check_highlights(data.exercise(key), read(out / key / "qa-report.json"))

        check("media", key, media)
        check("highlights", key, highlights)
    check("repository", "PR", check_repository, data, base)
    result["passed"] = bool(passed) and all(
        not v["errors"] for v in result["checks"].values()
    )
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    temporary.replace(path)
    print(f"Machine verification: {result['passed']}  {path}")
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--review-dir", type=Path, required=True)
    parser.add_argument("--base", default="main")
    args = parser.parse_args()
    args.out = args.out.resolve()
    if args.out.is_relative_to(ROOT):
        parser.error("Output must be outside the checkout")
    (args.out / f"machine-batch-{args.batch:03}.json").unlink(missing_ok=True)
    summary = read(args.out / f"batch-{args.batch:03}.json")
    if not verify(
        Handoff(args.data), args.batch, args.out, summary, args.review_dir, args.base
    ):
        sys.exit(1)
