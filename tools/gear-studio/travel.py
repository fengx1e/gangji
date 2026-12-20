"""Reopen the asset, sweep named assemblies, and check cable and storage geometry.

Run with Blender, as for verify.py. These are sampled checks of the identified
interfaces, not a mechanical certification or a simulated range for all users.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


class Part:
    def __init__(self, raw, graph):
        self.name, self.part = raw.name, raw["part"]
        obj = raw.evaluated_get(graph)
        mesh = obj.to_mesh()
        self.v = np.array([obj.matrix_world @ v.co for v in mesh.vertices])
        self.faces = [p.vertices[:] for p in mesh.polygons]
        obj.to_mesh_clear()
        self.lo, self.hi = self.v.min(axis=0), self.v.max(axis=0)
        self.center = (self.lo + self.hi) * 0.5
        self._tree = None

    def tree(self):
        if self._tree is None:
            self._tree = BVHTree.FromPolygons(self.v.tolist(), self.faces)
        return self._tree


def named(parts, labels):
    ids = set(labels.split(";"))
    return [p for p in parts if p.part in ids]


def motion(key, parts, report, tag, moving, fixed, pivot, amount, step=0.25, axis="Y"):
    """Rotate around a world pivot, load a horn outwards, or lift a carriage (mm)."""
    mobile, obstacles = named(parts, moving), named(parts, fixed)
    if not mobile or not obstacles or set(mobile) & set(obstacles):
        raise ValueError((key, tag, "Empty or ambiguous assembly"))
    origin = np.array(pivot)
    checks = round(abs(amount) / step) + 1
    first = {}
    clearance = float("inf")
    for value in np.linspace(0, amount, checks):
        c, s = math.cos(math.radians(value)), math.sin(math.radians(value))
        if axis == "Y":
            transform = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        if axis == "Z":
            transform = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        for part in mobile:
            if axis == "outward":
                vs = part.v + [0, math.copysign(value/1000, part.center[1]), 0]
            elif axis == "lift":
                vs = part.v + [0, 0, value/1000]
            else:
                vs = (part.v - origin) @ transform.T + origin
            lo, hi = vs.min(axis=0), vs.max(axis=0)
            tree = None
            for obstacle in obstacles:
                gap = max(*(lo - obstacle.hi), *(obstacle.lo - hi))
                clearance = min(clearance, gap)
                if gap > 1e-7:
                    continue
                if tree is None:
                    tree = BVHTree.FromPolygons(vs.tolist(), part.faces)
                pair = part.name + " / " + obstacle.name
                if pair not in first and tree.overlap(obstacle.tree()):
                    first[pair] = float(value)
    report[tag] = {
        "axis": axis, "pivot_m": pivot, "end": amount, "step": step, "samples": checks,
        "unit": "mm" if axis in ("outward", "lift") else "deg",
        "moving": [p.name for p in mobile], "fixed": [p.name for p in obstacles],
        # A positive gap between axis-aligned boxes bounds the true separation
        # from below. If boxes overlap, only report a triangle intersection result.
        "axis_clearance_mm": round(clearance * 1000, 2) if clearance > 0 else None,
        "intersections": first,
    }
    print(key, tag, checks, report[tag]["axis_clearance_mm"], first, flush=True)


TOWER = ("Tower base;Tower post;Tower foot;Head shroud;Stack plate;Head plate;Rear guard;"
         "Stack guide;Post trim;Selector grip;Pin tether;Return guard;Return cable;Lift cable")
# Direction in which the *user* drives each cam. A vertical downward
# transmission must be on the opposite tangent. Low encased pivots are excluded.
EFFORT = {
    "row-pin": 1, "upperpress-pin": 1, "lowerpress-pin": 1, "shoulder-pin": 1,
    "highrow-pin": 1, "curl-pin": 1, "extension-pin": -1, "dips-pin": -1,
    "pullover-pin": -1, "quad-pin": 1, "seatedcurl-pin": -1, "kneelcurl-pin": -1,
    "lyingcurl-pin": -1, "hip-pin": 1, "kickback-pin": -1, "calf-pin": 1,
    "donkey-pin": 1, "shrug-pin": 1, "seatcalf-pin": 1, "crunch-pin": -1, "back-pin": 1,
}


def mechanics(key, parts):
    result = {}
    if key in EFFORT:
        cables = named(parts, "Transmission")
        cams = named(parts, "Drive cam")
        count = 2 if key in ("upperpress-pin", "lowerpress-pin", "highrow-pin") else 1
        if len(cams) != count or len(cables) != count:
            raise ValueError((key, "Incomplete drive"))
        offsets = []
        for cam in cams:
            x, y, z = cam.center
            cord = min(cables, key=lambda p: abs(p.center[1]-y))
            upper = cord.v[cord.v[:, 2] > z-0.041]
            if not len(upper) or abs(cord.center[1] - y) > 0.002 or cord.lo[2] > 0.11:
                raise ValueError((key, "Disconnected drive"))
            allowed = {"Drive cam", "Sheave", "Pulley rim", "Belt cover", "Lower housing", "Cable housing"}
            for obstacle in parts:
                if obstacle is cord or obstacle.part in allowed:
                    continue
                if max(*(cord.lo - obstacle.hi), *(obstacle.lo - cord.hi)) > 0:
                    continue
                if cord.tree().overlap(obstacle.tree()):
                    raise ValueError((key, "Belt crosses a structural member", obstacle.name))
            offsets.append(round(float(upper[:, 0].mean() - x) * 1000, 2))
        if any(dx * EFFORT[key] > -50 for dx in offsets):
            raise ValueError((key, "Assisting torque", offsets))
        result["transmission"] = {"effort_about_y": EFFORT[key], "tangent_x_mm": offsets}
    if key == "highrow-plate":
        storage, loads = named(parts, "Storage"), named(parts, "Bumper")
        if len(storage) != 4 or len(loads) != 2:
            raise ValueError("Missing horns")
        # Check room for full 450 mm discs on both pegs of each side.
        gaps = []
        for sign in (-1, 1):
            a, b = [p.center[::2] for p in storage if sign*p.center[1] > 0]
            gaps.append(math.dist(a, b) - 0.45)
            start, = [p.center[::2] for p in loads if sign*p.center[1] > 0]
            for angle in np.linspace(0, math.radians(56), 225):
                c, s = math.cos(angle), math.sin(angle)
                m = np.array([[c, s], [-s, c]])
                origin = np.array([-0.836, 1.468])
                point = origin + m @ (start - origin)
                gaps.append(min(math.dist(a, point), math.dist(b, point)) - 0.45)
        if min(gaps) <= 0:
            raise ValueError(("Full plates overlap", min(gaps)))
        result["storage"] = {"diameter_mm": 450, "edge_gap_mm": round(min(gaps)*1000, 2)}
    if key in ("kneelcurl-plate", "rings"):
        pair = named(parts, "Curl roller" if key == "kneelcurl-plate" else "Suspension strap")
        if len(pair) != 2 or abs(pair[0].hi[2] - pair[1].hi[2]) > 0.0005:
            raise ValueError((key, "Height difference"))
        result["pair"] = {"tops_mm": [round(float(p.hi[2])*1000, 2) for p in pair]}
    if key == "weight":
        for name in ("Gate", "Belt clip", "Gate lock", "D ring"):
            if len(named(parts, name)) != 2:
                raise ValueError((key, name))
        result["hardware"] = {"openable_clips": 2}
    return result


def inspect(key, parts):
    result = mechanics(key, parts)

    def test(tag, moving, fixed, pivot, degrees, step=0.25, axis="Y"):
        if pivot and len(pivot) == 2:
            pivot = (pivot[0], 0, pivot[1])
        motion(key, parts, result, tag, moving, fixed, pivot or (0, 0, 0), degrees, step, axis)

    if key.startswith("seatedcurl-"):
        knee = (-0.222, 0.714)
        fixed = ("Stabilizer;Spine;Frame;Beam;Seat;Backrest;Seat brace;Cantilever base;"
                 "Cantilever;Restraint column;Thigh restraint;Grip;Grip riser;Grip ring;"
                 "Handle mount;Handle socket;Lower housing;Belt cover;Transmission;Drive cam;"
                 "Cam flange;Cam inset;Axle;" + TOWER)
        test("ankle", "Ankle pad;Roller spindle;Split spindle", fixed, knee, -90)
        test("lever", "Knee lever", fixed, knee, -90)
        if key.endswith("plate"):
            test("plate", "Curl load arm;Loading sleeve;Bumper;Shoulder", fixed, knee, -90)
            test("loading", "Bumper", fixed, None, 380, 5, "outward")
    if key.startswith("highrow-"):
        pivot = (-0.836, 1.468)
        arms = "High row arm;Handle drop;Handle head;Grip;Pivot socket"
        test("chest", arms, "Chest support;Chest bracket;Thigh pad;Pad shaft;Pad support;Rear tie;Seat", pivot, 56)
        if key.endswith("pin"):
            test("tower", arms + ";Drive cam;Cam flange;Cam inset;Camshaft", TOWER, pivot, 56)
            test("cable", "Transmission", "Beam;Upper tie;Rear tie;Chest support;Seat", None, 0)
        else:
            test("storage_clearance", "Resistance lever;Loading sleeve;Bumper", "Storage;Collar;Beam;Frame", pivot, 56)
    if key == "belt":
        fixed = ("Column stay;Deck support;Split deck;Handle column;Belt hanger;Belt hanger support;"
                 "Tower column;Rail head;Spine;Side runner;Seat;Stabilizer;Sheave")
        test("carriage", "Sliding hub;Trolley;Loading sleeve;Bumper;Trolley spindle", fixed, None, 530, 2, "lift")
        test("loading", "Bumper", fixed, None, 460, 5, "outward")
        belt = named(parts, "Belt")[0]
        hanger = named(parts, "Belt hanger")[0]
        if not belt.tree().overlap(hanger.tree()):
            raise ValueError("Belt hanger does not support the belt")
        result["support"] = {"belt_on_hanger": True}
    if key == "donkey-plate":
        fixed = "Frame;Brace;Storage peg;Beam;Toe block"
        test("loading", "Bumper", fixed, None, 385, 5, "outward")
        test("working", "Bumper;Loading sleeve", "Frame;Brace;Storage peg;Toe block", (0.443, 1.443), 15)
    if key == "row-pin":
        arms = "Row lever;Top socket;Grip"
        test("tower", arms, TOWER, (-0.491, 0.65), 43)
        test("chest", arms, "Seat;Chest support;Footplate", (-0.491, 0.65), 43)
    if key == "back-pin":
        test("tower", "Moving back roller;Back lever;Roller spindle", TOWER, (0.118, 0.823), 42)
        test("support", "Moving back roller;Roller spindle", "Brace;Frame;Lumbar bolster;Grip;Seat", (0.118, 0.823), 42)
    if key.startswith("kickback-"):
        pivot = (0.031, 1.049)
        test("support", "Kick lever;Kick plate", "Knee pad;Frame;Step;Beam", pivot, -54)
        if key.endswith("pin"):
            test("tower", "Kick lever;Kick plate", TOWER, pivot, -54)
        else:
            test("plates", "Bumper;Loading sleeve", "Knee pad;Frame;Step;Beam;Grip", pivot, -54)
    if key == "kneelcurl-plate":
        test("legs", "Curl roller;Bumper;Loading sleeve", "Knee rest;Frame;Forearm bench", (0.282, 0.684), -90)
    if key == "hip-pin":
        test("hip", "Hip restraint;Hip arm;Grip", TOWER + ";Shoulder cradle;Start pad;Cradle frame", (0.607, 0.709), 28)
    if key == "press-pin":
        test("chest", "Grip;Press arm;Handle spindle", TOWER + ";Backrest;Seat;Headrest", (-0.102, 0.139), -27)
        palm = named(parts, "Grip")[0].center
        # Intersect the actual front face, taking account of the pad's slope.
        hits = [p.tree().ray_cast((-1., 0., float(palm[2])), (1., 0., 0.))[0]
                for p in named(parts, "Backrest")]
        front = min(hit.x for hit in hits if hit is not None)
        gap = round((front - palm[0])*1000, 1)
        if not 220 < gap < 350:
            raise ValueError(("Handle reach", gap))
        result["start"] = {"back_to_palm_mm": gap}
    if key == "twist-pin":
        seat = "Foot rest;Foot outrigger;Foot tie;Heel cup;Shin stay;Leg restraint;Hip restraint;Seat crosshead"
        for degrees in (45, -45):
            test("turn" + str(degrees), seat, TOWER + ";Spine;Stabilizer;Lower gearbox;Lower housing;Chest stop;Brace",
                 (0.052, 0, 0), degrees, 0.5, "Z")
    if key == "arc":
        for s in (-1, 1):
            link = next(p for p in named(parts, "Connecting link") if p.center[1] * s > 0)
            for name in ("Crank axle", "Bearing"):
                if not any(link.tree().overlap(p.tree()) for p in named(parts, name)):
                    raise ValueError(("Missing rod connection", name, s))
            dx = next(p for p in named(parts, "Foot link") if p.center[1] * s > 0).center[0] - 0.436
            xh = next(p for p in named(parts, "Arc grip") if p.center[1] * s > 0).lo[0] + 0.019 + 0.019
            if dx * (xh - (-0.471)) <= 0:
                raise ValueError("Handle and pedal must point the same way")
        result["linkage"] = {"same_side": True, "connected_pairs": 2}
    if key == "ski":
        edge = max(p.hi[0] for p in named(parts, "Outrigger;Brace foot"))
        if edge > 0.15:
            raise ValueError(("Braces in standing area", edge))
        result["mat"] = {"clear_length_mm": round((named(parts, "Standing mat")[0].hi[0]-edge)*1000, 1)}
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "build/gear-v3")
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    root = args.out.resolve()
    keys = set(EFFORT) | {"arc", "belt", "donkey-plate", "highrow-plate", "kickback-plate",
                          "kneelcurl-plate", "press-pin", "rings", "seatedcurl-plate", "ski", "twist-pin", "weight"}
    results, errors, sources = {}, {}, {}
    for key in args.keys or sorted(keys):
        if key not in keys:
            raise ValueError(key)
        try:
            path = root / "models" / (key + ".blend")
            sources[key] = hashlib.sha256(path.read_bytes()).hexdigest()
            bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
            graph = bpy.context.evaluated_depsgraph_get()
            parts = [Part(obj, graph) for obj in bpy.context.scene.objects if "part" in obj]
            result = inspect(key, parts)
            results[key] = result
            if any(r.get("intersections") for r in result.values()):
                errors[key] = "Swept intersection"
        except (ValueError, IndexError, StopIteration) as error:
            errors[key] = repr(error)
    report = {"assets": results, "failures": errors, "source_sha256": sources}
    if not args.keys:
        (root / "travel.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    if errors:
        raise ValueError(errors)
    print(f"Motion and assembly checks passed for {len(results)} machines and accessories.")


if __name__ == "__main__":
    main()
