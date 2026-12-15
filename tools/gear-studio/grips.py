"""Visual fit check for handholds. The proxy dimensions below are modeling heuristics, not safety limits."""

from math import cos, sin, tau

from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

# Each name is a palm contact, never a selector knob, foot peg or display.
CONTACTS = {
    "Grip",
    "Knurling",
    "Angled knurl",
    "Knurl",
    "Wide grip",
    "D handle",
    "Row handle",
    "Transport grip",
    "Hand grip",
    "Pole grip",
    "Outer grip",
    "Aero grip",
    "Side grip",
    "Ski grip",
    "Fixed side grip",
    "Fixed handgrip",
    "Arc grip",
    "Handle grip",
    "Shrink grip",
    "Side handrail",
    "Inclined handrail",
    "Pulse grip",
    "Kettlebell handle",
    "End handle",
    "Backstroke grip",
    "Bar tape",
    "Palm grip",
    "Handle extension",
    "Wood rung",
    "Offset top rung",
    "Mobility dowel",
    "Step crossbar",
    "Parallel grip",
    "Angular grip",
    "Birch ring",
    "Lifting loop",
    "Top rail",
    "Carry strap",
    "Inner knurl",
}
TRIM = {
    "Grip rib",
    "Grip ring",
    "Grip end",
    "Grip butt",
    "Grip collar",
    "Knurl band",
    "Grip mark",
    "End cap",
    "Index ring",
    "End stripe",
    "Grip sensor",
    "Lamination",
}


def segment(o):
    if "contact_path" in o:
        # Grip on a curved or braided part. Points are in the curve's local frame.
        v = o["contact_path"]
        return o.matrix_world @ V(v[:3]), o.matrix_world @ V(v[3:6]), v[6]
    if o["part"] == "Birch ring":
        # Approximate the usable bottom arc by a chord, clear of the upper suspension strap.
        side = (o.matrix_world.to_3x3() @ V((0, 0, 1))).cross(V((0, 0, 1))).normalized()
        centre = o.matrix_world.translation - V((0, 0, 0.10))
        return centre - 0.051 * side, centre + 0.051 * side, 0.0142
    # On swept bars use the longest straight run. For wrapped cylinders use the local Z axis.
    if o.type == "CURVE":
        points = [o.matrix_world @ p.co.xyz for p in o.data.splines[0].points]
        left, right = max(zip(points, points[1:]), key=lambda pair: (pair[0] - pair[1]).length)
        return left, right, o.data.bevel_depth
    bounds = [V(p) for p in o.bound_box]
    lo = V(min(p[i] for p in bounds) for i in range(3))
    hi = V(max(p[i] for p in bounds) for i in range(3))
    return o.matrix_world @ V((0, 0, lo.z)), o.matrix_world @ V((0, 0, hi.z)), (hi.x - lo.x) / 2


def palm(center, axis, radius, length):
    # Hollow shell excludes steel cores running down the centre of a rubber handle.
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    n = 16
    vertices = []
    for h, r in [
        (-length / 2, radius),
        (length / 2, radius),
        (length / 2, radius + 0.023),
        (-length / 2, radius + 0.023),
    ]:
        for j in range(n):
            a = tau * j / n
            vertices.append(center + h * axis + r * (u * cos(a) + v * sin(a)))
    faces = []
    for k in range(4):
        for i in range(n):
            j = (i + 1) % n
            a, b = k * n, ((k + 1) % 4) * n
            faces.append((a + i, a + j, b + j, b + i))
    return BVHTree.FromPolygons(vertices, faces)


def inspect_grips(parts, graph):
    rods = [o for o in parts if o["part"] in CONTACTS or "contact_path" in o]
    if not rods:
        return []
    meshes = {}
    boxes = {}
    for o in parts:
        item = o.evaluated_get(graph)
        points = [item.matrix_world @ V(q) for q in item.bound_box]
        boxes[o] = [(min(p[j] for p in points), max(p[j] for p in points)) for j in range(3)]

    def tree(obj):
        if obj not in meshes:
            item = obj.evaluated_get(graph)
            mesh = item.to_mesh()
            meshes[obj] = BVHTree.FromPolygons(
                [item.matrix_world @ v.co for v in mesh.vertices], [f.vertices[:] for f in mesh.polygons]
            )
            item.to_mesh_clear()
        return meshes[obj]

    result = []
    for o in rods:
        start, end, radius = segment(o)
        span = (end - start).length
        axis = (end - start).normalized()
        room = 0.09
        middle = (end + start) / 2
        delta = max(0, (span - room) / 2 - 0.004)
        search = radius + 0.032
        candidates = [
            obj
            for obj, box in boxes.items()
            if obj != o
            and obj["part"] not in TRIM
            and all(
                lo < max(start[j], end[j]) + search and hi > min(start[j], end[j]) - search
                for j, (lo, hi) in enumerate(box)
            )
        ]

        def test(pos):
            shape = palm(pos, axis, radius + 0.0018, room)
            return sorted(obj.name for obj in candidates if shape.overlap(tree(obj)))

        pos = middle
        bad = test(pos)
        if bad:
            for t in (0.3, -0.3, 0.6, -0.6, 0.85, -0.85, 1, -1):
                option = middle + axis * (t * delta)
                clashes = test(option)
                if len(clashes) < len(bad):
                    pos, bad = option, clashes
                if not bad:
                    break
        if span < room:
            bad.append("short")
        result.append(
            {
                "name": o.name,
                "part": o["part"],
                "center": [round(q, 4) for q in middle],
                "palm": [round(q, 4) for q in pos],
                "axis": [round(q, 4) for q in axis],
                "length": round(span, 4),
                "diameter": round(radius * 2, 4),
                "obstacles": bad,
            }
        )
    return result
