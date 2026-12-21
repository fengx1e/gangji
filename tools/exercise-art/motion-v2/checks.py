"""Full evaluated-skin checks for reusable motion templates."""

import hashlib
import json

import numpy as np
from assemblies import RADIUS, THICKNESS
from hand_grip import _palm_frame_in_wrist_local
from qa_check import (
    Patch,
    _joint_angles,
    geometry,
    machine_distances,
    segmentation,
    signed,
)
from rigging import SIDES, signal


class SkinPatches(dict):
    """Construct a region BVH only when a probe needs its triangles."""

    def __init__(self, points, parts, memo):
        super().__init__()
        self.points = points
        self.parts = parts
        self.memo = memo
        self.bounds = {}

    def __missing__(self, name):
        value = Patch(self.points, self.parts[name])
        self[name] = value
        return value

    def extent(self, name):
        if name not in self.bounds:
            vertices = self.points[self.parts[name][0]]
            self.bounds[name] = (vertices.min(axis=0), vertices.max(axis=0))
        return self.bounds[name]

    def overlap(self, a, b):
        if (a, b) not in self.memo:
            lo, hi = self.extent(a)
            low, high = self.extent(b)
            separated = (hi + 1e-6 < low).any() or (high + 1e-6 < lo).any()
            self.memo[a, b] = 0.0 if separated else self[a].overlap(self[b])
        return self.memo[a, b]


def check(scene, pose, body, control, template, out, *, memoize_skin=False):
    rig = pose.rig
    sub = body.modifiers["Subdivision"]
    level, sub.levels = sub.levels, sub.render_levels
    helper = getattr(template, "partner", None)
    solids = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and o != body
        and o.name != "StudioFloor"
        and (helper is None or o != helper.body)
    ]
    if any("solid" not in o for o in solids):
        raise ValueError("Unchecked equipment mesh")
    rows, violations = [], []
    push = template.kind == "bodyweight"
    grips = template.gear.grips
    previous = {}
    peaks = {}
    skin_contacts = {}

    def h(b):
        return rig.matrix_world @ rig.pose.bones[b].head

    def matrices():
        return np.array(
            [list(map(list, rig.matrix_world @ b.matrix)) for b in rig.pose.bones]
        )

    def err(frame, test, pair, value):
        violations.append(
            {"frame": frame, "test": test, "pair": pair, "value": float(value)}
        )

    for f in range(1, 91):
        scene.frame_set(f)
        rotations = {}
        for side, _ in SIDES:
            for part in (
                "clavicle",
                "upperarm01",
                "upperarm02",
                "lowerarm01",
                "lowerarm02",
                "wrist",
            ):
                key = part + "." + side
                bone = rig.pose.bones.get(key)
                if bone is None:
                    continue
                quat = (rig.matrix_world @ bone.matrix).to_quaternion()
                if key in previous:
                    delta = abs(quat.dot(previous[key]))
                    angle = float(np.degrees(2 * np.arccos(min(1.0, delta))))
                    rotations[key] = round(angle, 3)
                    if angle > peaks.get(key, {}).get("degrees", -1):
                        peaks[key] = {"degrees": round(angle, 3), "frame": f}
                previous[key] = quat
        travel = float(control["travel"])
        if (
            abs(
                travel
                - signal(f, template.alternating, getattr(template, "balanced", False))
            )
            > 1e-6
        ):
            err(f, "driver", "scalar", travel)
        if f == 1:
            mesh, p = geometry(body)
            ids, parts = segmentation(body, mesh)
            for surface in getattr(template, "skin_patches", ()):
                triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
                mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
                mask = np.zeros(len(p), dtype=bool)
                mask[ids[surface]] = True
                region = triangles[np.sum(mask[triangles], axis=1) >= 2]
                verts, local = np.unique(region, return_inverse=True)
                parts[surface] = (verts, local.reshape((-1, 3)))
            if helper is not None:
                helper.prepare(mesh, solids)
            initial = matrices()
            feet = {s: h("foot." + s) for s, _ in SIDES}
        # A repeated scalar can still produce a different evaluated pose on
        # the return stroke. Check the actual skin and solids on every frame.
        _, p = geometry(body)
        pen = machine_distances(p, solids)
        pen["skin / floor"] = float(max(0.0, -p[:, 2].min()) * 1000)
        surface = hashlib.sha256(np.ascontiguousarray(p))
        if memoize_skin:
            # Store only scalar results. Equipment, drift, motion, angular limits
            # and other contact probes are still evaluated on every frame.
            patches = SkinPatches(
                p, parts, skin_contacts.setdefault(surface.digest(), {})
            )
        else:
            patches = {k: Patch(p, v) for k, v in parts.items()}
        contact = {}
        drift = 0.0
        if (
            getattr(template, "sequence", []) == ["front_raise", "pullover"]
            and abs(travel) < 1e-6
        ):
            for side in grips:
                thigh = p[ids["leg." + side]]
                weights = [o for o in solids if o.parent == grips[side].carrier]
                contact["bell / thigh." + side] = (
                    abs(min(float(signed(thigh, o).min()) for o in weights)) * 1000
                )
        if hasattr(template, "pivot") and hasattr(template, "bell"):
            load = [obj for obj in solids if obj.parent == template.bell]
            zones = (
                ("trunk", "leg.L") if template.single else ("trunk", "leg.L", "leg.R")
            )
            hip = p[np.concatenate([ids[key] for key in zones])]
            contact["hip / weight"] = (
                abs(min(float(signed(hip, obj).min()) for obj in load)) * 1000
            )
        for side, _ in SIDES:
            if getattr(template, "thigh_support", False) and side in grips:
                # Query the actual forearm surface, not the wrist joint.
                from mathutils import Vector

                fore = patches["fore." + side]
                leg = p[ids["leg." + side]]
                distances = []
                for sample in leg[leg[:, 2] > 0.42]:
                    near, normal, _, distance = fore.bvh.find_nearest(sample)
                    if distance < 0.08:
                        distances.append(
                            distance
                            if (Vector(sample) - near).dot(normal) >= 0
                            else -distance
                        )
                gap = min(distances, default=0.08) * 1000
                pen["forearm / thigh." + side] = max(0, -gap)
                contact["forearm / thigh." + side] = abs(gap)
            for a, b in [
                ("upper." + side, "trunk"),
                ("upper." + side, "fore." + side),
                ("hand." + side, "head"),
                ("hand." + side, "trunk"),
            ]:
                distance = (
                    patches.overlap(a, b)
                    if memoize_skin
                    else patches[a].overlap(patches[b])
                )
                pen[a + " / " + b] = distance * 1000
            foot = p[ids["foot." + side]]
            z = template.high_foot if push else 0
            expected = feet[side]
            if hasattr(template, "foot_measurements"):
                target, z = template.foot_measurements(travel, side)
                expected = target.matrix_world.translation
            if z is not None:
                contact["foot." + side] = float(abs(foot[:, 2].min() - z) * 1000)
            if push and template.high_foot:
                contact["foot_platform." + side] = float(
                    abs(signed(foot, template.pad).min()) * 1000
                )
            drift = max(drift, (h("foot." + side) - expected).length * 1000)
            if getattr(template, "check_lengths", False):
                span = (h("wrist." + side) - h("lowerarm01." + side)).length
                contact["forearm length." + side] = (
                    abs(span - pose.lower_arm_len) * 1000
                )
            if template.kind == "barbell" or getattr(template, "check_lengths", False):
                shin = (h("foot." + side) - h("lowerleg01." + side)).length
                contact["shin length." + side] = abs(shin - pose.lower_leg_len) * 1000
            hand = p[ids["hand." + side]]
            if (
                side == "R"
                and hasattr(template, "supporting")
                and template.supporting(travel)
            ):
                contact["support palm"] = abs(float(hand[:, 2].min())) * 1000
            if side in grips:
                g = grips[side]
                if template.kind == "barbell":
                    # A copied hand transform alone can mask an unreachable target.
                    span = (h("wrist." + side) - h("lowerarm01." + side)).length
                    contact["forearm length." + side] = (
                        abs(span - pose.lower_arm_len) * 1000
                    )
                _, v, w, c = _palm_frame_in_wrist_local(rig, side)
                offset = getattr(template, "grip_offsets", {}).get(
                    side, c + v * 0.004 + w * (RADIUS + THICKNESS)
                )
                anchor = (
                    rig.matrix_world @ rig.pose.bones["wrist." + side].matrix @ offset
                )
                contact["grip_center." + side] = (
                    anchor - g.target.matrix_world.translation
                ).length * 1000
                contact["grip_surface." + side] = float(
                    abs(signed(hand, g.surface).min()) * 1000
                )
            if push:
                if template.on_dumbbell:
                    pen["hand.L / hand.R"] = 1000 * patches["hand.L"].overlap(
                        patches["hand.R"]
                    )
                else:
                    contact["palm." + side] = float(
                        abs(hand[:, 2].min() - template.high_hand) * 1000
                    )
                if template.on_dumbbell:
                    # Test the base of the palm separately from the fingertips.
                    delta = hand - np.array(h("wrist." + side))
                    heel = hand[
                        (abs(delta[:, 0]) < 0.033)
                        & (delta[:, 1] < -0.015)
                        & (delta[:, 1] > -0.065)
                    ]
                    contact["palm_heel." + side] = float(
                        np.min(np.abs(signed(heel, template.pad))) * 1000
                    )
                if template.high_hand:
                    contact["hand_platform." + side] = float(
                        abs(signed(hand, template.pad).min()) * 1000
                    )
        if getattr(template, "waist_contact", None):
            working = template.waist_contact
            support = "R" if working == "L" else "L"
            for patch in ("hand." + support, "fore." + support):
                pen["head / " + patch] = 1000 * patches["head"].overlap(patches[patch])
            contact["head_to_forearm"] = 1000 * min(
                patches["head"].bvh.find_nearest(v)[3]
                for v in p[ids["fore." + support]]
            )
            elbow = np.array(h("lowerarm01." + working))
            arm = p[ids["upper." + working]]
            distal = arm[np.linalg.norm(arm - elbow, axis=1) < 0.071]
            contact["elbow_to_waist." + working] = 1000 * min(
                patches["trunk"].bvh.find_nearest(v)[3] for v in distal
            )
        for label, (patch, support) in getattr(template, "extra_contacts", {}).items():
            contact[label] = float(abs(signed(p[ids[patch]], support).min()) * 1000)
        for region in getattr(template, "ground_contacts", []):
            contact["ground / " + region] = float(abs(p[ids[region], 2].min()) * 1000)
        if getattr(template, "floor_back", False):
            contact["back / floor"] = float(abs(p[ids["trunk"], 2].min()) * 1000)
        if template.chest_pad is not None:
            contact["chest_pad"] = float(
                abs(signed(p[ids["trunk"]], template.chest_pad).min()) * 1000
            )
        if hasattr(template, "hip_cushion"):
            # Check an interior witness point for every pair of joined
            # solids. Merely positioning a post below a pad is insufficient.
            for index, (a, b, point) in enumerate(template.bench_joints):
                contact[f"bench joint {index}"] = 1000 * max(
                    0.0,
                    max(float(signed(np.array([point]), obj)[0]) for obj in (a, b)),
                )
            contact["pelvis / bench seat"] = 1000 * abs(
                float(signed(p[ids["trunk"]], template.hip_cushion).min())
            )
        if hasattr(template, "ankle_roller"):
            for side, _ in SIDES:
                contact["roller." + side] = 1000 * abs(
                    float(signed(p[ids["foot." + side]], template.ankle_roller).min())
                )
        if getattr(template, "head_supported", False):
            head = p[ids["head"]]
            gap = (
                head[:, 2].min()
                if template.floor_back
                else signed(head, template.chest_pad).min()
            )
            contact["occiput / support"] = 1000 * abs(float(gap))
            pen["occiput / support"] = max(0.0, -1000 * float(gap))
        prop_floor = {}
        for obj in solids:
            if obj.name.startswith(
                (
                    "Bar plate",
                    "Bar collar",
                    "Bar shaft",
                    "Dumbbell",
                    "Goblet",
                    "Cable grip",
                    "Handle bail",
                )
            ):
                mat = np.asarray(obj.matrix_world)
                local = np.asarray([tuple(v.co) for v in obj.data.vertices])
                prop_floor[obj.name] = float(
                    max(0.0, -(local @ mat[2, :3] + mat[2, 3]).min()) * 1000
                )
        if helper is not None:
            helper.test(p, patches, pen, contact)
        if hasattr(template, "measure"):
            template.measure(travel, p, ids, patches, pen, contact)
        pen.update({key + " / floor": depth for key, depth in prop_floor.items()})
        joints = _joint_angles(rig)
        sync = None
        if template.gear.cord:
            pulley, tip, _, _, stack, _, base = template.gear.cord
            span = (tip.matrix_world.translation - pulley).length
            sync = abs(stack.location.z - base - (span - template.rest_cord)) * 1000
        lines = template.sync_errors() if hasattr(template, "sync_errors") else {}
        if lines:
            sync = max(lines.values())
        crossings = None
        if hasattr(template, "runs") and template.runs:
            from cable_rig import skin_crossings

            crossings = skin_crossings(body, template)
        # Safe reuse for exact holds only. A partner has a separate mesh,
        # so paired exercises always render each frame independently.
        for item in solids:
            surface.update(np.asarray(item.matrix_world, dtype=np.float32).tobytes())
        row = {
            "frame": f,
            "surface_sha256": surface.hexdigest() if helper is None else None,
            "lines_mm": lines,
            "cable_skin_hits": crossings,
            "travel": travel,
            "penetration_mm": pen,
            "contact_mm": contact,
            "joints": joints,
            "sync_mm": sync,
            "drift_mm": drift,
        }
        if hasattr(template, "sample_metrics"):
            row["motion_sample"] = template.sample_metrics(p, ids)
        rows.append(dict(row, rotation_step_deg=rotations))
        for test, limit in (("penetration_mm", 5), ("contact_mm", 10)):
            for part, depth in row[test].items():
                if depth > (
                    1.0
                    if part.startswith(("forearm length.", "shin length."))
                    else limit
                ):
                    err(f, test, part, depth)
        for label in row.get("cable_skin_hits") or {}:
            err(f, "cable_crossing", label, 1)
        if row["drift_mm"] > 1:
            err(f, "drift_mm", "feet", row["drift_mm"])
        if row["sync_mm"] is not None and row["sync_mm"] > 1:
            err(f, "sync_mm", "cable / stack", row["sync_mm"])
        for side, _ in SIDES:
            angle = row["joints"]["elbow_" + side]
            if not 2 <= angle <= 147:
                err(f, "angle_deg", "elbow." + side, angle)
        if f in (1, 16, 31, 60, 90):
            print(
                "QA",
                f,
                "depth",
                max(row["penetration_mm"].items(), key=lambda x: x[1]),
                "contact",
                max(row["contact_mm"].items(), key=lambda x: x[1]),
                flush=True,
            )
    if len(rows) == 90:
        for name, item in peaks.items():
            if item["degrees"] > 22:
                err(item["frame"], "rotation_step_deg", name, item["degrees"])
    diff = np.abs(matrices() - initial).max(axis=(1, 2))
    loop = float(diff.max())
    if loop > 0:
        print("Loop peak", rig.pose.bones[int(np.argmax(diff))].name, loop, flush=True)
    if loop > 1e-6:
        err(90, "loop_matrix", "skeleton", loop)
    summary = {
        "frames": len(rows),
        "peak_rotation_step": peaks,
        "distinct_samples": len({round(row["travel"], 7) for row in rows}),
        "evaluated_skin_frames": len(rows),
        "loop_matrix_delta": loop,
        "equipment_parts": len(solids),
        "max_contact_mm": max(max(r["contact_mm"].values()) for r in rows),
        "max_penetration_mm": max(max(r["penetration_mm"].values()) for r in rows),
        "max_drift_mm": max(r["drift_mm"] for r in rows),
    }
    print("SUMMARY", summary, "violations", len(violations), violations[:8], flush=True)
    result = {
        "passed": not violations,
        "method": (
            "Full render subdivision. Analytic solid envelopes and skin-patch BVH depth, "
            "cylinder/palm/foot contacts, planted feet, angle envelopes, synchronized cable stroke and loop. "
            "Identical driver poses reuse measurements. Checks cover discrete frames."
        ),
        "summary": summary,
        "frames": rows,
        "violations": violations,
    }
    (out / "qa-report.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    sub.levels = level
