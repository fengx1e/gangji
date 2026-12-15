"""Score unobstructed gripping surfaces at the two orthographic camera angles.

Visibility samples help choose between views. They complement visual review of silhouettes,
resistance interfaces and pose, which is recorded in the review documents.
"""

from math import cos, radians, sin, sqrt

from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def visible(parts, graph, grips, views):
    if not grips:
        return [[] for _ in views]
    verts = []
    faces = []
    for o in parts:
        obj = o.evaluated_get(graph)
        data = obj.to_mesh()
        off = len(verts)
        m = obj.matrix_world
        verts.extend(m @ v.co for v in data.vertices)
        faces.extend(tuple(off + j for j in poly.vertices) for poly in data.polygons)
        obj.to_mesh_clear()
    tree = BVHTree.FromPolygons(verts, faces)
    results = []
    tests = []
    for g in grips:
        direction = V(g["axis"])
        span = direction * min(0.26, g["length"])
        samples = [V(g["palm"]) + span * t for t in (-0.29, -0.145, 0, 0.145, 0.29)]
        tests.append((direction, samples, g["diameter"] * 0.5))
    for view in views:
        camera = V(view).normalized()
        values = []
        for axis, samples, r in tests:
            # A rod seen end-on offers less useful information, even if the end cap is visible.
            span = sqrt(max(0, 1 - camera.dot(axis) ** 2))
            score = 0
            if span > 0.18:
                for p in samples:
                    _, _, _, dist = tree.ray_cast(p + camera * 40, -camera, 40.1)
                    if dist is not None and 40 - dist < r / span + 0.012:
                        score += 1
            values.append(round(score * min(1, span / 0.793) / len(samples), 3))
        results.append(values)
    return results


def candidates():
    return [
        [round(cos(radians(a)), 4), round(sin(radians(a)), 4), z]
        for a in range(-175, 181, 10)
        for z in (0.26, 0.378, 0.489, 0.611, 0.726, 0.891, 1.08)
    ]
