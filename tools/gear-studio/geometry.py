"""Blender 4.5 primitives for the LaiYingDe equipment library. Coordinates in metres."""

import itertools
from contextlib import contextmanager
from math import cos, pi, sin

import bpy
from mathutils import Matrix, Quaternion
from mathutils import Vector as V

sides = (-1, 1)
tau = 2 * pi
_created = []
_group = None
_families = {}
_parts = {}


def material(name, rgb, metal=0, rough=0.44, grain=0, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    t = m.node_tree
    s = t.nodes.get("Principled BSDF")
    for k, v in [("Base Color", (*rgb, 1)), ("Metallic", metal), ("Roughness", rough)]:
        s.inputs[k].default_value = v
    if grain:
        uv = t.nodes.new("ShaderNodeTexCoord")
        no = t.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = grain
        no.inputs["Detail"].default_value = 2
        bump = t.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.09 / grain
        t.links.new(uv.outputs["Object"], no.inputs["Vector"])
        t.links.new(no.outputs["Fac"], bump.inputs["Height"])
        t.links.new(bump.outputs["Normal"], s.inputs["Normal"])
    if glow:
        s.inputs["Emission Color"].default_value = (*rgb, 1)
        s.inputs["Emission Strength"].default_value = glow
    return m


steel = material("Carbon | powder coated", (0.053, 0.063, 0.079), 0.72, 0.32, 620)
satin = material("Titanium", (0.225, 0.25, 0.28), 0.71, 0.31)
black = material("Rubber", (0.006, 0.008, 0.011), 0.03, 0.54, 880)
leather = material("Upholstery", (0.011, 0.017, 0.026), 0, 0.43, 790)
chrome = material("Polished steel", (0.56, 0.61, 0.66), 0.94, 0.19)
lime = material("Release | citrus", (0.56, 0.83, 0.009), 0.12, 0.375)
edge = material("Piping", (0.055, 0.064, 0.085), 0.08, 0.41)
dark = material("Graphite rubber", (0.021, 0.026, 0.031), 0.17, 0.43)
gun = material("Milled alloy", (0.106, 0.125, 0.158), 0.82, 0.28)
ceramic = material("Inlay", (0.62, 0.68, 0.71), 0.04, 0.4)
glass = material("Console", (0.006, 0.012, 0.018), 0.32, 0.19)
red = material("Stop", (0.64, 0.036, 0.015), 0.04, 0.38)
blue = material("Ocean", (0.024, 0.15, 0.34), 0.18, 0.35)
fabric = material("Canvas", (0.058, 0.076, 0.107), 0, 0.62, 920)
amber = material("Amber", (0.87, 0.292, 0.012), 0.13, 0.4)
wood = material("Birch", (0.61, 0.355, 0.163), 0, 0.49, 195)


@contextmanager
def group(name):
    global _group
    prior = _group
    if name not in _families:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        _families[name] = collection
    _group = _families[name]
    try:
        yield
    finally:
        _group = prior


@contextmanager
def turn(center, axis, angle, delta=(0, 0, 0)):
    """Apply a common rigid transform to an assembly, preserving editable components."""
    start = len(_created)
    yield
    rot = Quaternion(axis, angle)
    origin = V(center)
    for o in _created[start:]:
        o.location = origin + rot @ (o.location - origin) + V(delta)
        o.rotation_euler = (rot @ o.rotation_euler.to_quaternion()).to_euler()


def unit(delta):
    u = V(delta)
    if u.length < 1e-7:
        raise ValueError("Zero length direction")
    return u.normalized()


def part(name, mesh, center, m, bevel=0):
    obj = bpy.data.objects.new(name, mesh)
    (_group or bpy.context.scene.collection).objects.link(obj)
    obj.location = center
    mesh.materials.append(m)
    if bevel:
        mod = obj.modifiers.new("Radiused edges", "BEVEL")
        mod.width = bevel
        mod.segments = 4
        mod.harden_normals = True
        obj.modifiers.new("Face weights", "WEIGHTED_NORMAL")
    obj["part"] = name
    _created.append(obj)
    _parts.setdefault(name, []).append(obj)
    return obj


def meshpart(n, verts, faces, m, be=0, pos=(0, 0, 0), smooth=False):
    mesh = bpy.data.meshes.new(n)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if smooth:
        for poly in mesh.polygons:
            poly.use_smooth = True
    return part(n, mesh, pos, m, be)


def box(pos, d, m=steel, r=0.006, ry=0, n="Frame"):
    if min(d) <= 0:
        raise ValueError((n, d))
    x, y, z = (v * 0.5 for v in d)
    v = [
        (-x, -y, -z),
        (x, -y, -z),
        (x, y, -z),
        (-x, y, -z),
        (-x, -y, z),
        (x, -y, z),
        (x, y, z),
        (-x, y, z),
    ]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = meshpart(n, v, f, m, min(r, 0.48 * min(d)), pos)
    o.rotation_euler[1] = ry
    return o


def beam(a, z, w=0.075, h=0.085, m=steel, r=0.008, n="Beam"):
    v = V(z) - V(a)
    o = box((V(a) + V(z)) * 0.5, (w, h, v.length), m, r, n=n)
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    if v.length > max(0.14, 1.55 * max(w, h)):
        o["check_ends"] = (v.length * 0.5, max(w, h) * 0.54 + 0.006)
    return o


def path(points, w=0.075, h=0.08, m=steel, r=0.007, n="Frame", over=0.012):
    for a, b in itertools.pairwise(points):
        pad = unit(V(b) - V(a)) * over
        beam(V(a) - pad, V(b) + pad, w, h, m, r, n)


def lathe(center, axis, profile, m, n="Turned part", s=64, be=0):
    """Closed radial profile (radius, axial position). Allows actual bores in sleeves and plates."""
    vs = []
    fs = []
    for radius, z in profile:
        vs.extend((radius * cos(tau * j / s), radius * sin(tau * j / s), z) for j in range(s))
    for i in range(len(profile)):
        k = (i + 1) % len(profile)
        for j in range(s):
            l = (j + 1) % s
            fs.append((i * s + j, i * s + l, k * s + l, k * s + j))
    o = meshpart(n, vs, fs, m, be, center)
    for p in o.data.polygons:
        if abs(p.normal.z) < 0.999:
            p.use_smooth = True
    o.rotation_euler = unit(axis).to_track_quat("Z", "Y").to_euler()
    return o


def tube(a, b, ro, ri, m=chrome, n="Tube", s=48, be=0.001):
    v = V(b) - V(a)
    h = v.length * 0.5
    assert ro > ri > 0
    return lathe(
        (V(a) + V(b)) * 0.5,
        v,
        [(ro, -h), (ro, h), (ri, h), (ri, -h)],
        m,
        n,
        s,
        min(be, 0.4 * (ro - ri), 0.6 * h),
    )


def rod(a, z, r, m=chrome, be=0.002, n="Axle", s=48):
    v = V(z) - V(a)
    h = v.length / 2
    if h <= 0 or r <= 0:
        raise ValueError((n, a, z, r))
    vs = [(r * cos(tau * j / s), r * sin(tau * j / s), k * h) for k in sides for j in range(s)]
    fs = [(j, (j + 1) % s, (j + 1) % s + s, j + s) for j in range(s)] + [
        tuple(reversed(range(s))),
        tuple(range(s, 2 * s)),
    ]
    o = meshpart(n, vs, fs, m, min(h * 0.95, r * 0.92, be), (V(a) + V(z)) * 0.5)
    o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
    if s > 8:
        for p in o.data.polygons:
            if p.index < s:
                p.use_smooth = True
    return o


def spindle(pos, direction, l, r, m=chrome, be=0.002, n="Axle", s=48):
    v = unit(direction) * (l / 2)
    return rod(V(pos) - v, V(pos) + v, r, m, be, n, s)


def cross(x, y, z, l, r, m=chrome, n="Axle", s=48, be=0.002):
    return rod((x, y - l / 2, z), (x, y + l / 2, z), r, m, be, n, s)


def vertical(x, y, z, l, r, m=chrome, n="Shaft", s=48, be=0.002):
    return rod((x, y, z - l / 2), (x, y, z + l / 2), r, m, be, n, s)


def circle(center, axis, r, wire, m, n="Rim", s=64):
    return lathe(
        center,
        axis,
        [(r + wire * cos(tau * i / 12), wire * sin(tau * i / 12)) for i in range(12)],
        m,
        n,
        s,
    )


def sphere(pos, r, m=black, n="Ball", s=40):
    import bmesh

    data = bpy.data.meshes.new(n)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=s, v_segments=s // 2, radius=1)
    bm.to_mesh(data)
    bm.free()
    dim = (r, r, r) if isinstance(r, (int, float)) else r
    data.transform(Matrix.Diagonal((*dim, 1)))
    for p in data.polygons:
        p.use_smooth = True
    return part(n, data, pos, m)


def cord(points, r=0.006, m=black, n="Cable", loop=False, rounding=0, steps=6):
    """Swept circular section with a controlled radius at each bend."""
    pts = list(map(V, points))
    if rounding:
        out = []
        for i, p in enumerate(pts):
            if not loop and i in (0, len(pts) - 1):
                out.append(p)
                continue
            u = pts[i - 1] - p
            v = pts[(i + 1) % len(pts)] - p
            radius = min(rounding, 0.48 * u.length, 0.48 * v.length)
            a = p + radius * unit(u)
            b = p + radius * unit(v)
            for j in range(steps + 1):
                t = j / steps
                out.append(a * (1 - t) ** 2 + 2 * p * t * (1 - t) + b * t * t)
        pts = out
    data = bpy.data.curves.new(n, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 3
    data.bevel_depth = r
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(len(pts) - 1)
    for p, v in zip(spline.points, pts):
        p.co = (*v, 1)
    spline.use_cyclic_u = loop
    return part(n, data, (0, 0, 0), m)


def ribbon(points, width=0.048, thick=0.005, m=fabric, vec=(0, 1, 0), n="Webbing", loop=False):
    pts = list(map(V, points))
    vs = []
    fs = []
    for i, p in enumerate(pts):
        v = unit(
            (pts[(i + 1) % len(pts)] if loop or i < len(pts) - 1 else p)
            - (pts[i - 1] if loop or i > 0 else p)
        )
        normal = unit(v.cross(V(vec)))
        u = unit(normal.cross(v))
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            vs.append(p + u * (width / 2 * a) + normal * (thick / 2 * b))
        if i or loop:
            for j in range(4):
                k = (j + 1) % 4
                i0 = ((i - 1) % len(pts)) * 4
                fs.append((i0 + j, i0 + k, 4 * i + k, 4 * i + j))
    if not loop:
        fs.extend([(3, 2, 1, 0), tuple(range(len(vs) - 4, len(vs)))])
    return meshpart(n, vs, fs, m, min(0.002, 0.35 * thick))
