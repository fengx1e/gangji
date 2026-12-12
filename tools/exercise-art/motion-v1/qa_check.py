"""Expanded surface QA, based on PR 29 batch1/qa_check.py (cfe81e7)."""

import json
from math import acos, degrees

import bpy
import numpy as np
from hand_grip import _palm_frame_in_wrist_local
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _angle_deg(v1, v2):
    a = v1.normalized()
    b = v2.normalized()
    return degrees(acos(max(-1.0, min(1.0, a.dot(b)))))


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
        out[f"hip_abd_{side}"] = degrees(
            acos(max(-1.0, min(1.0, sqrt_safe(1.0 - max(0.0, thigh_local.x * sign) ** 2))))
        )
    return out


def sqrt_safe(x):
    return (max(0.0, x)) ** 0.5


def geometry(body):
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.data
    pt = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", pt.ravel())
    mat = np.asarray(ev.matrix_world, dtype=np.float32)
    return mesh, pt @ mat[:3, :3].T + mat[:3, 3]


def segmentation(body, mesh):
    # Propagate MPFB skin weights through the mask and Catmull-Clark modifiers.
    regions = {}
    for g in body.vertex_groups:
        n = g.name
        if n.startswith(("upperarm", "lowerarm", "finger", "metacarpal", "wrist")):
            r = ("upper" if n.startswith("upperarm") else "fore" if n.startswith("lowerarm") else "hand") + n[
                -2:
            ]
        elif n.startswith(("head", "jaw", "eye", "nose", "lip", "cheek", "chin", "mouth", "tongue")):
            r = "head"
        elif n.startswith(("spine", "shoulder", "breast", "clavicle", "neck", "root", "pelvis")):
            r = "trunk"
        elif n.startswith(("foot", "toe")):
            r = "foot" + n[-2:]
        elif n.startswith(("upperleg", "lowerleg")):
            r = "leg" + n[-2:]
        else:
            continue
        regions[g.index] = r
    labels = []
    for v in mesh.vertices:
        row = {}
        for g in v.groups:
            r = regions.get(g.group)
            if r:
                row[r] = row.get(r, 0) + g.weight
        labels.append(max(row, key=row.get) if row else "other")
    labels = np.asarray(labels)
    ids = {r: np.flatnonzero(labels == r) for r in np.unique(labels)}
    print("QA skin samples", {r: len(ix) for r, ix in ids.items()}, flush=True)
    triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    # Disjoint triangles, assigned to the majority anatomic region.
    encoded = np.unique(labels, return_inverse=True)[1][triangles]
    keys = np.unique(labels)
    win = np.where(encoded[:, 1] == encoded[:, 2], encoded[:, 1], encoded[:, 0])
    parts = {}
    for k, r in enumerate(keys):
        if r.startswith(("leg", "foot", "other")):
            continue
        triangles_k = triangles[win == k]
        indices, local = np.unique(triangles_k, return_inverse=True)
        parts[r] = (indices, local.reshape((-1, 3)))
    return ids, parts


class Patch:
    """BVH of one area of the continuous skin, keeping original vertex ids."""

    def __init__(self, verts, item):
        self.ids, self.tri = item
        self.xyz = verts[self.ids]
        self.bvh = BVHTree.FromPolygons(self.xyz.tolist(), self.tri.tolist(), all_triangles=True)

    def depth(self, other, seeds):
        # Flood inward from intersecting faces up to the nearest zero crossing.
        # The component border belongs to a shared joint, not a second surface.
        xyz = self.xyz
        marked = set()
        fringe = set(map(int, self.tri[seeds].ravel()))
        deepest = 0.0
        while fringe:
            keep = []
            for i in fringe:
                point = Vector(xyz[i])
                near, normal, _face, d = other.bvh.find_nearest(point)
                if (point - near).dot(normal) < -1e-7 and d > 1e-7:
                    deepest = max(deepest, d)
                    keep.append(i)
            marked.update(fringe)
            if not keep:
                break
            touch = np.zeros(len(xyz), bool)
            touch[keep] = True
            fringe = set(map(int, self.tri[touch[self.tri].any(axis=1)].ravel())) - marked
        return deepest

    def overlap(self, other):
        pairs = self.bvh.overlap(other.bvh)
        if not pairs:
            return 0.0
        a, b = np.asarray(pairs).T
        ia, ib = self.ids[self.tri[a]], other.ids[other.tri[b]]
        mask = ~(ia[:, :, None] == ib[:, None, :]).any(axis=(1, 2))
        if not mask.any():
            return 0.0
        return max(self.depth(other, a[mask]), other.depth(self, b[mask]))


def signed(points, obj):
    # Oriented solid distance, in metres. Use un-bevelled extents (conservative).
    mat = np.asarray(obj.matrix_world, dtype=np.float32)
    scale = np.linalg.norm(mat[:3, :3], axis=0)
    q = (points - mat[:3, 3]) @ (mat[:3, :3] / scale)
    half = np.asarray(obj["half"]) * scale
    if obj["solid"] == "sphere":
        return np.linalg.norm(q, axis=1) - half[0]
    if obj["solid"] == "cylinder":
        delta = np.column_stack((np.linalg.norm(q[:, :2], axis=1) - half[0], abs(q[:, 2]) - half[2]))
    else:
        delta = abs(q) - half
    return np.linalg.norm(np.maximum(delta, 0), axis=1) + np.minimum(delta.max(axis=1), 0)


def machine_distances(points, objects):
    depths = {}
    # Batched AABB rejection before analytic tests of every nearby solid.
    lo, hi = points.min(axis=0), points.max(axis=0)
    for obj in objects:
        mat = np.asarray(obj.matrix_world, dtype=np.float32)
        extent = abs(mat[:3, :3]) @ np.asarray(obj["half"])
        low, high = mat[:3, 3] - extent, mat[:3, 3] + extent
        if (hi < low).any() or (lo > high).any():
            continue
        x, y, z = points.T
        mask = (
            (z >= low[2]) & (z <= high[2]) & (y >= low[1]) & (y <= high[1]) & (x >= low[0]) & (x <= high[0])
        )
        if mask.any():
            d = signed(points[mask], obj).min()
            if d < 0:
                depths["skin / " + obj.name] = -float(d) * 1000
    return depths


def run_exercise_qa(scene, rig, body, control, out, quick=False):
    from pulldown import BAR_R, CREASE, SIDES, THICK, travel

    objects = bpy.data.objects
    solids = [
        o
        for o in scene.objects
        if o.type == "MESH" and o != body and o.name not in ("StudioFloor", "EeveeContactShadow")
    ]
    assert all("solid" in o for o in solids)
    known = [o for o in solids if o.name.startswith("ProLatBar")]
    # On final QA use the same subdivision as rendering.
    sub = body.modifiers["Subdivision"]
    old = sub.levels
    sub.levels = 1 if quick else sub.render_levels
    rows = []
    errors = []

    def pose():
        return np.array([list(map(list, rig.matrix_world @ b.matrix)) for b in rig.pose.bones])

    def h(bone):
        return rig.matrix_world @ rig.pose.bones[bone].head

    locked = ["root"] + [name + "." + s for s, _ in SIDES for name in ("upperleg01", "lowerleg01", "foot")]
    for f in [1, 16, 31, 90] if quick else range(1, 91):
        scene.frame_set(f)
        mesh, xyz = geometry(body)
        if f == 1:
            ids, parts = segmentation(body, mesh)
            initial = pose()
            rest = {b: h(b) for b in locked}
            bar0 = objects["ProLatBar"].matrix_world.translation.z
            stack0 = objects["Station / plate.0"].matrix_world.translation.z
        pen = machine_distances(xyz, solids)
        pen["skin / floor"] = max(0.0, float(-xyz[:, 2].min()) * 1000)
        patches = {key: Patch(xyz, part) for key, part in parts.items()}
        # Include face, nose and chin by checking the entire head skin.
        head = xyz[ids["head"]]
        face = min(float(np.min(signed(head, o))) for o in known) * 1000
        contact = {}
        joints = _joint_angles(rig)
        joints["lean_deg"] = _angle_deg(h("neck01") - h("spine05"), Vector((0, 0, 1)))
        for side, s in SIDES:
            for a, b in [
                ("upper." + side, "trunk"),
                ("upper." + side, "fore." + side),
                ("hand." + side, "head"),
            ]:
                pen[a + " / " + b] = patches[a].overlap(patches[b]) * 1000
            foot = xyz[ids["foot." + side]]
            contact["sole." + side] = abs(float(foot[:, 2].min())) * 1000
            ankle_y = h("foot." + side).y
            contact["heel." + side] = abs(float(foot[foot[:, 1] > ankle_y, 2].min())) * 1000
            contact["toes." + side] = abs(float(foot[foot[:, 1] < ankle_y - 0.115, 2].min())) * 1000
            # Check each half of the seat separately, including glute and proximal thigh.
            seat = objects["Station / seat_pad"]
            contact["seat." + side] = (
                abs(
                    float(
                        signed(
                            xyz[(xyz[:, 0] * s > 0) & (xyz[:, 2] < 0.69) & (xyz[:, 1] > -0.22)], seat
                        ).min()
                    )
                )
                * 1000
            )
            contact["pad." + side] = (
                abs(float(signed(xyz[ids["leg." + side]], objects[f"Station / thigh_pad.{s}"]).min())) * 1000
            )
            contact["grip_surface." + side] = (
                abs(float(signed(xyz[ids["hand." + side]], objects[f"ProLatBar / grip.{s}"]).min())) * 1000
            )
            _, v, w, c = _palm_frame_in_wrist_local(rig, side)
            center = (
                rig.matrix_world
                @ rig.pose.bones["wrist." + side].matrix
                @ (c + v * CREASE + w * (THICK + BAR_R))
            )
            target = objects["Grip." + side].matrix_world.translation
            contact["grip_center." + side] = (center - target).length * 1000
            joints["elbow_behind_mm_" + side] = (h("lowerarm01." + side).y - h("upperarm01." + side).y) * 1000
        drift = max((h(b) - rest[b]).length for b in locked) * 1000
        bar = bar0 - objects["ProLatBar"].matrix_world.translation.z
        weight = objects["Station / plate.0"].matrix_world.translation.z - stack0
        sync = abs(bar - weight) * 1000
        row = {
            "frame": f,
            "travel": float(control["travel"]),
            "bar_mm": bar * 1000,
            "weight_mm": weight * 1000,
            "penetration_mm": pen,
            "contact_mm": contact,
            "drift_mm": drift,
            "face_mm": face,
            "sync_mm": sync,
            "joints": joints,
        }
        rows.append(row)

        def error(test, pair, value, f=f):
            errors.append({"frame": f, "test": test, "pair": pair, "value": float(value)})

        for k, val in pen.items():
            if val > 5:
                error("penetration_mm", k, val)
        for k, val in contact.items():
            if val > 10:
                error("contact_mm", k, val)
        if abs(bar - (control["top"] - control["bottom"]) * travel(f)) > 1e-5:
            error("stroke", "drive / bar", bar)
        for side, s in SIDES:
            if not 4 <= joints["elbow_" + side] <= 148:
                error("angle_deg", "elbow." + side, joints["elbow_" + side])
            if 31 <= f <= 38 and joints["elbow_behind_mm_" + side] <= 0:
                error("elbow_not_behind_mm", side, joints["elbow_behind_mm_" + side])
            if 31 <= f <= 38 and h("lowerarm01." + side).z >= h("upperarm01." + side).z:
                error("elbow_not_lower", side, h("lowerarm01." + side).z)
        if face < 30:
            error("clearance_mm", "bar / head", face)
        if drift > 1:
            error("drift_mm", "lower body / anchors", drift)
        if sync >= 1:
            error("sync_mm", "bar / plate", sync)
        if f in (1, 16, 31, 90) or f % 10 == 0:
            print(
                "QA",
                f,
                "penetration",
                max(pen.items(), key=lambda x: x[1]),
                "contact",
                max(contact.items(), key=lambda x: x[1]),
                "face",
                round(face, 2),
                "elbow",
                round(joints["elbow_L"], 1),
                flush=True,
            )
    loop = float(np.abs(pose() - initial).max())
    if loop > 1e-6:
        error("loop_matrix", "skeleton", loop)
    summary = {
        "frames": len(rows),
        "max_penetration_mm": max(max(r["penetration_mm"].values()) for r in rows),
        "max_contact_mm": max(max(r["contact_mm"].values()) for r in rows),
        "min_face_mm": min(r["face_mm"] for r in rows),
        "max_sync_mm": max(r["sync_mm"] for r in rows),
        "max_drift_mm": max(r["drift_mm"] for r in rows),
        "loop_matrix_delta": loop,
        "stroke_mm": max(r["bar_mm"] for r in rows),
        "bones": len(initial),
        "machine_parts": len(solids),
    }
    summary["elbow_top_deg"] = rows[0]["joints"]["elbow_L"]
    summary["elbow_bottom_deg"] = next(row["joints"]["elbow_L"] for row in rows if row["frame"] == 31)
    summary["elbow_behind_bottom_mm"] = next(
        row["joints"]["elbow_behind_mm_L"] for row in rows if row["frame"] == 31
    )
    summary["max_grip_error_mm"] = max(
        row["contact_mm"]["grip_center." + s] for row in rows for s, _ in SIDES
    )
    summary["peak_by_contact_mm"] = {k: max(r["contact_mm"][k] for r in rows) for k in rows[0]["contact_mm"]}
    summary["peak_by_penetrating_pair_mm"] = {
        k: max(r["penetration_mm"].get(k, 0.0) for r in rows)
        for k in sorted(set().union(*(r["penetration_mm"] for r in rows)))
    }
    summary["lean_deg"] = rows[0]["joints"]["lean_deg"]
    summary["frame_min_face"] = min(rows, key=lambda r: r["face_mm"])["frame"]
    print("SUMMARY", summary, "errors", len(errors), errors[:5], flush=True)
    result = {
        "exercise": "ex_0197",
        "passed": not errors and not quick,
        "summary": summary,
        "method": "Evaluated skin samples vs analytic solid envelopes; nonadjacent triangle BVH with signed nearest-surface depth. Distances in mm.",
        "violations": errors,
        "frames": rows,
    }
    (out / ("diagnostic.json" if quick else "qa-report.json")).write_text(
        json.dumps(result, indent=2), encoding="utf8"
    )
    sub.levels = old
    return not errors
