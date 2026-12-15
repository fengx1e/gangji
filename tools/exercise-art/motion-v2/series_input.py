"""Read a production plan outside the repository and bind it to current catalog data."""

import hashlib
import json
import math
import re
from pathlib import Path

from inputs import Exercise, read, stem

ROOT = Path(__file__).resolve().parents[3]


def external(path):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT):
        raise ValueError("Keep the handoff, plan, reports and renders outside Git")
    return path


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()


def source(data, key):
    stem(key)
    row = data.master[key]
    cues = data.instructions[key]
    if any(
        row[field] != cues[field] for field in ("name", "motion", "scene", "unilateral")
    ):
        raise ValueError(f"Refresh the instructions for {key}")
    return (row, cues["steps"], data.muscles[key]["mf"])


def valid_design(design):
    view = design.get("view")
    if (
        not isinstance(view, list)
        or len(view) != 2
        or not all(type(x) in (int, float) and math.isfinite(x) for x in view)
    ):
        raise ValueError("Expected a finite azimuth and elevation")
    if abs(view[1]) >= 90 or not 0 <= design.get("margin", 21) < 180:
        raise ValueError("Invalid camera framing")
    if not isinstance(design.get("rig"), str) or not design["rig"]:
        raise ValueError("Missing rig name")
    if design.get("side", "both") not in ("L", "R", "both"):
        raise ValueError("Unknown muscle side")
    if "hold" in design and (
        type(design["hold"]) is not int or not 7 <= design["hold"] <= 37
    ):
        raise ValueError("Hold timing outside the loop")
    if "poses" in design:
        poses = design["poses"]
        if not (
            isinstance(poses, list)
            and len(poses) == 3
            and all(type(f) is int and 1 <= f <= 90 for f in poses)
            and poses[0] < poses[1] < poses[2]
        ):
            raise ValueError("Expected three different sample frames in playback order")
    for name, v in design.get("params", {}).items():
        if v is None or v == "?":
            raise ValueError(f"Unresolved parameter {name}")


def exercise(data, key, item):
    row, steps, mf = source(data, key)
    batch = item["batch"]
    if not re.fullmatch(r"P[23]-[0-9]{2}", batch) or batch[:2] != row["priority"]:
        raise ValueError(f"Unexpected batch for {key}")
    if not isinstance(mf, dict) or any(
        type(w) not in (int, float) or not 0 <= w <= 1 for w in mf.values()
    ):
        raise ValueError(f"Invalid weights for {key}")
    if data.muscles[key].get("unilateral", row["unilateral"]) != row["unilateral"]:
        raise ValueError(f"Inconsistent laterality for {key}")
    if not steps or item.get("source") != digest((row, steps, mf)):
        raise ValueError(f"Source changed for {key}. Review the plan before rendering.")
    design = item["design"]
    valid_design(design)
    params = {}
    if "inherit" in design:
        base = data.exercise(design["inherit"])
        params.update(base.params)
    params.update(design.get("params", {}))
    params.setdefault("limb_mode", "unilateral" if row["unilateral"] else "bilateral")
    params.setdefault("cycle", "reps")
    params.setdefault("modifiers", [])
    return Exercise(
        key,
        row["name"],
        row["motion"],
        row["scene"],
        design["family"],
        params,
        mf,
        bool(data.muscles[key].get("unilateral", row["unilateral"])),
        steps,
        {},
        (),
    )


def load_item(path, key):
    entry = read(external(path))["motions"][stem(key)]
    if not entry.get("design"):
        raise ValueError(f"No approved trajectory for {key}")
    return entry
