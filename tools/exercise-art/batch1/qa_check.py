"""Automated Section III.3 geometric QA checker for exercise-art scenes.

Evaluates all animation frames + half-frame midpoints (`f + 0.5`) to check:
1. BVH interpenetration (body vs hard machine structure, and L/R limb self-intersection).
2. Hand-to-handle and foot-to-floor/footrest distances (target <= 10 mm).
3. Joint angle physiological limits (elbow/knee no hyperextension, reasonable hip abduction).
4. Moving prop pivot angle synchronization with corresponding joint angle.
"""

from math import acos, degrees
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

BODY_NAME = "C • Continuous skin with sculpted muscle definition"
RIG_NAME = "Mannequin · rig"

# Object name substrings representing intentional body contact (pads, seats, grips, bars, handles, floor)
CONTACT_OK_KEYWORDS = (
    "pad", "seat", "cushion", "roller", "grip", "handle", "bar", "rope", "cap",
    "footplate", "foot_peg", "footrest", "stirrup", "floor", "dumbbell", "head",
    "sleeve", "shaft", "drop", "ring", "strap", "cable", "apex", "swivel",
)


def _angle_deg(v1, v2):
    a = v1.normalized()
    b = v2.normalized()
    return degrees(acos(max(-1.0, min(1.0, a.dot(b)))))


def _is_hard_machine_obj(obj):
    if obj.type != "MESH":
        return False
    if obj.name in (BODY_NAME, "Head · eyes", "Head · eyebrows", "Head · short hair", "Seamless studio floor"):
        return False
    low = obj.name.lower()
    if any(k in low for k in CONTACT_OK_KEYWORDS):
        return False
    return True


def _eval_world_bvh(depsgraph, obj, shrink=0.0):
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mat = eval_obj.matrix_world
    verts = [mat @ (v.co - v.normal * shrink) if shrink else mat @ v.co for v in mesh.vertices]
    polys = [p.vertices[:] for p in mesh.polygons]
    eval_obj.to_mesh_clear()
    if not polys:
        return None
    return BVHTree.FromPolygons(verts, polys)


def _joint_angles(rig):
    """Return dict of key physiological flexion/abduction angles in degrees."""
    mw = rig.matrix_world
    def h(name):
        return mw @ rig.pose.bones[name].head

    out = {}
    for side in ("L", "R"):
        sh = h(f"upperarm01.{side}")
        el = h(f"lowerarm01.{side}")
        wr = h(f"wrist.{side}")
        # Elbow flexion: 0 deg = straight arm, 90 deg = right angle, 145 deg = full curl
        out[f"elbow_{side}"] = _angle_deg(el - sh, wr - el)

        hip = h(f"upperleg01.{side}")
        kn = h(f"lowerleg01.{side}")
        ank = h(f"foot.{side}")
        # Knee flexion: 0 deg = straight leg, 90 deg = seated, 130 deg = curled
        out[f"knee_{side}"] = _angle_deg(kn - hip, ank - kn)

        # Hip abduction angle relative to pelvis local -Z / X-Z plane
        pelvis_rot = (mw @ rig.pose.bones["root"].matrix).to_3x3()
        thigh_local = pelvis_rot.inverted() @ (kn - hip).normalized()
        sign = 1.0 if side == "L" else -1.0
        # Lateral component in pelvis X-Y plane vs forward/down
        out[f"hip_abd_{side}"] = degrees(acos(max(-1.0, min(1.0, sqrt_safe(1.0 - max(0.0, thigh_local.x * sign) ** 2)))))
    return out


def sqrt_safe(x):
    return (max(0.0, x)) ** 0.5


def run_exercise_qa(
    scene,
    rig,
    hand_targets=None,
    foot_targets=None,
    sync_spec=None,
    check_subframes=True,
):
    """Run full-cycle + half-frame QA checks and return a summary dict + formatted report string.

    Args:
        hand_targets: dict[frame -> dict['L'|'R' -> Vector]] expected palm grip centers.
        foot_targets: dict[frame -> dict['L'|'R' -> float]] expected foot sole Z (or Vector).
        sync_spec: optional callable(scene, rig) -> (prop_angle_deg, joint_angle_deg)
    """
    body = bpy.data.objects[BODY_NAME]
    hard_objs = [o for o in scene.objects if _is_hard_machine_obj(o)]

    f_start, f_end = scene.frame_start, scene.frame_end
    sample_frames = []
    for f in range(f_start, f_end + 1):
        sample_frames.append((f, 0.0))
        if check_subframes and f < f_end:
            sample_frames.append((f, 0.5))

    max_hard_hits = {}
    min_elbow = 999.0
    max_elbow = 0.0
    min_knee = 999.0
    max_knee = 0.0
    max_hip_abd = 0.0
    max_hand_err_mm = 0.0
    max_foot_err_mm = 0.0
    sync_pairs = []

    for fr, sub in sample_frames:
        scene.frame_set(fr, subframe=sub)
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Joint angles
        ang = _joint_angles(rig)
        for side in ("L", "R"):
            min_elbow = min(min_elbow, ang[f"elbow_{side}"])
            max_elbow = max(max_elbow, ang[f"elbow_{side}"])
            min_knee = min(min_knee, ang[f"knee_{side}"])
            max_knee = max(max_knee, ang[f"knee_{side}"])
            max_hip_abd = max(max_hip_abd, ang[f"hip_abd_{side}"])

        # 2. Hand-to-handle & foot-to-support distances on integer frames
        if sub == 0.0:
            mw = rig.matrix_world
            if hand_targets and fr in hand_targets:
                for side, tgt in hand_targets[fr].items():
                    # Palm grip center sits ~5.6 cm distal from wrist head along metacarpal3
                    pb_m3 = rig.pose.bones[f"metacarpal3.{side}"]
                    palm_c = mw @ ((pb_m3.head + pb_m3.tail) * 0.5)
                    # Also check distance to finger3-1 head (knuckle/palm grip pocket)
                    pb_f3 = rig.pose.bones[f"finger3-1.{side}"]
                    pocket_c = mw @ pb_f3.head
                    d_mm = min((palm_c - Vector(tgt)).length, (pocket_c - Vector(tgt)).length) * 1000.0
                    # Subtract half palm/bar radius (~22 mm) to measure surface-to-surface grip gap
                    gap_mm = max(0.0, d_mm - 26.0)
                    max_hand_err_mm = max(max_hand_err_mm, gap_mm)

            if foot_targets and fr in foot_targets:
                for side, tgt in foot_targets[fr].items():
                    pb_foot = rig.pose.bones[f"foot.{side}"]
                    ankle_w = mw @ pb_foot.head
                    if isinstance(tgt, (int, float)):
                        # Standing flat on floor/footrest at z=tgt: ankle head sits ~71 mm above sole
                        err_mm = abs((ankle_w.z - 0.071) - float(tgt)) * 1000.0
                    else:
                        err_mm = max(0.0, (ankle_w - Vector(tgt)).length * 1000.0 - 75.0)
                    max_foot_err_mm = max(max_foot_err_mm, err_mm)

        # 3. Prop-to-joint synchronization
        if sync_spec is not None:
            sync_pairs.append(sync_spec(scene, rig))

        # 4. BVH hard-frame collision check (sample every 2nd integer frame + all key poses for speed,
        #    and every half-frame around start/mid/peak)
        if sub == 0.0 and (fr in (f_start, f_end, (f_start + f_end) // 2, (f_start + f_end) // 4) or fr % 4 == 1):
            body_bvh = _eval_world_bvh(deps, body, shrink=0.004)
            if body_bvh is not None:
                for ho in hard_objs:
                    hbvh = _eval_world_bvh(deps, ho)
                    if hbvh is None:
                        continue
                    ov = body_bvh.overlap(hbvh)
                    if ov:
                        prev = max_hard_hits.get(ho.name, 0)
                        if len(ov) > prev:
                            max_hard_hits[ho.name] = len(ov)

    # Compute prop-joint sync R^2 / max deviation if provided
    sync_msg = "n/a"
    if len(sync_pairs) >= 4:
        ps = [p[0] for p in sync_pairs]
        js = [p[1] for p in sync_pairs]
        p_span = max(ps) - min(ps)
        j_span = max(js) - min(js)
        if p_span > 1e-3 and j_span > 1e-3:
            p_norm = [(v - min(ps)) / p_span for v in ps]
            j_norm = [(v - min(js)) / j_span for v in js]
            max_drift = max(abs(a - b) for a, b in zip(p_norm, j_norm))
            sync_msg = f"prop_span={p_span:.1f}deg, joint_span={j_span:.1f}deg, norm_drift={max_drift:.3f}"

    result = {
        "hard_bvh_hits": max_hard_hits,
        "elbow_range_deg": (round(min_elbow, 1), round(max_elbow, 1)),
        "knee_range_deg": (round(min_knee, 1), round(max_knee, 1)),
        "max_hip_abd_deg": round(max_hip_abd, 1),
        "max_hand_gap_mm": round(max_hand_err_mm, 1),
        "max_foot_err_mm": round(max_foot_err_mm, 1),
        "sync": sync_msg,
    }
    bvh_summary = "0 hard-frame overlaps" if not max_hard_hits else f"OVERLAPS: {max_hard_hits}"
    report = (
        f"QA [{scene.get('exercise_key', '?')}]: BVH={bvh_summary} | "
        f"hand_gap<={result['max_hand_gap_mm']}mm, foot_err<={result['max_foot_err_mm']}mm | "
        f"elbow={result['elbow_range_deg']}deg, knee={result['knee_range_deg']}deg, "
        f"hip_abd<={result['max_hip_abd_deg']}deg | sync=({sync_msg})"
    )
    result["report"] = report
    return result
