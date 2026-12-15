"""Static geometry checks. Checks approximate contact, not strength or motion under load."""

import math

from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def bounds(points):
    return [V(fn(p[i] for p in points) for i in range(3)) for fn in (min, max)]


def inspect_parts(assets, graph, tolerance=0.0025):
    """Broad-phase AABB plus evaluated triangle contacts, including enclosed ends of fittings."""
    parent = list(range(len(assets)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def connected(a, b):
        if a["tree"].overlap(b["tree"]):
            return True
        for obj, other in ((a, b), (b, a)):
            # End plugs, shafts & flush inlays may lie completely inside their parent.
            for point in obj["probes"]:
                if any(
                    other["lo"][d] - tolerance > point[d] or other["hi"][d] + tolerance < point[d]
                    for d in range(3)
                ):
                    continue
                q, normal, _, dist = other["tree"].find_nearest(point)
                if q is not None and (dist < tolerance or (point - q).dot(normal) < -0.00001):
                    return True
        return False

    geom = []
    points = []
    for i, obj in enumerate(assets):
        ev = obj.evaluated_get(graph)
        data = ev.to_mesh()
        verts = [ev.matrix_world @ v.co for v in data.vertices]
        if not verts or not all(math.isfinite(v) for p in verts for v in p):
            raise ValueError(obj.name)
        polys = [p.vertices[:] for p in data.polygons]
        if not polys:
            raise ValueError(obj.name)
        tree = BVHTree.FromPolygons(verts, polys, epsilon=tolerance * 0.5)
        lo, hi = bounds(verts)
        probes = verts[:: max(1, len(verts) // 12)]
        geom.append({"idx": i, "lo": lo, "hi": hi, "tree": tree, "probes": probes})
        points.extend(verts)
        ev.to_mesh_clear()
    ordered = sorted(geom, key=lambda a: a["lo"].z)
    for j, a in enumerate(ordered):
        for b in ordered[j + 1 :]:
            if b["lo"].z > a["hi"].z + tolerance:
                break
            p, q = root(a["idx"]), root(b["idx"])
            if p == q:
                continue
            if any(
                a["lo"][i] > b["hi"][i] + tolerance or a["hi"][i] + tolerance < b["lo"][i] for i in (0, 1)
            ):
                continue
            if connected(a, b):
                parent[q] = p
    # A strut can be attached at the top and still stop in the air at its other end.
    # Test ends individually, excluding cosmetic washers and fasteners.
    ends = []
    for i, o in enumerate(assets):
        if "check_ends" not in o:
            continue
        half, reach = o["check_ends"]
        for sign in (-1, 1):
            p = o.matrix_world @ V((0, 0, sign * half))
            supported = False
            for item in geom:
                j = item["idx"]
                if j == i or assets[j]["part"] in {
                    "Washer",
                    "Hex fastener",
                    "Adjustment index",
                    "Index hole",
                }:
                    continue
                if any(item["lo"][d] > p[d] + reach or item["hi"][d] + reach < p[d] for d in range(3)):
                    continue
                pt, normal, _, dist = item["tree"].find_nearest(p)
                if pt is not None and (dist <= reach or (p - pt).dot(normal) < 0):
                    supported = True
                    break
            if not supported:
                ends.append([o.name, [round(v, 3) for v in p]])
    groups = {}
    for i, obj in enumerate(assets):
        groups.setdefault(root(i), []).append(i)
    report = []
    for ids in sorted(groups.values(), key=len, reverse=True):
        lo, hi = bounds([geom[i][k] for i in ids for k in ("lo", "hi")])
        report.append(
            {
                "count": len(ids),
                "bottom": round(lo.z, 5),
                "center": [round(v, 4) for v in (lo + hi) * 0.5],
                "parts": [assets[i].name for i in ids[:6]],
            }
        )
    lo, hi = bounds(points)
    return points, {
        "objects": len(assets),
        "vertices": len(points),
        "components": report,
        "ends": ends,
        "size": [round(v, 4) for v in hi - lo],
        "bottom": round(lo.z, 5),
    }
