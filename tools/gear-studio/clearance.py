"""Check exposed weight interfaces for intersections with unrelated machine geometry."""

from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Intentional interfaces of the assembled hardware.
permitted = {
    "Bumper": {"Plate bushing", "Hub bead", "Outer bead", "Bumper rib", "Size band"},
    "Selector grip": {"Selector pin", "Pin tether"},
    "Head plate": {"Stack guide", "Stack clevis", "Pin tether"},
    "Stack plate": {
        "Pin hole",
        "Stack index",
        "Major tick",
        "Selector pin",
        "Stack guide",
        "Pin tether",
        "Rubber stop",
    },
}


def clearance(objects, graph):
    cache = {}

    def getmesh(obj):
        if obj not in cache:
            ev = obj.evaluated_get(graph)
            data = ev.to_mesh()
            tree = BVHTree.FromPolygons(
                [ev.matrix_world @ v.co for v in data.vertices],
                [p.vertices[:] for p in data.polygons],
                epsilon=0,
            )
            ev.to_mesh_clear()
            cache[obj] = tree
        return cache[obj]

    boxes = {}
    for obj in objects:
        ev = obj.evaluated_get(graph)
        points = [ev.matrix_world @ Vector(co) for co in ev.bound_box]
        boxes[obj] = [(min(v[a] for v in points), max(v[a] for v in points)) for a in range(3)]
    result = []
    for o in objects:
        if o["part"] not in permitted:
            continue
        limits = boxes[o]
        for b, bounds in boxes.items():
            if b == o or b["part"] in permitted[o["part"]]:
                continue
            if any(a[0] >= z[1] or z[0] >= a[1] for a, z in zip(limits, bounds)):
                continue
            if getmesh(o).overlap(getmesh(b)):
                result.append(f"{o.name} / {b.name}")
    return result
