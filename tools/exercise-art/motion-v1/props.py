"""Modular commercial-gym equipment builders matching ex_0025's clean studio visual language:
light satin-graphite frames, matte dark-charcoal cushions/weight-stacks, brushed steel shafts,
and taut animated cables.
"""

from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Euler, Vector


def _make_mat(name, rgba, roughness=0.45, metallic=0.0, spec=0.35):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


class PropFactory:
    def __init__(self, scene):
        self.scene = scene
        self.mats = {
            "frame": _make_mat(
                "Gym / light graphite frame", (0.085, 0.128, 0.156, 1.0), roughness=0.38, metallic=0.15
            ),
            "frame_mid": _make_mat(
                "Gym / mid graphite frame", (0.055, 0.084, 0.105, 1.0), roughness=0.42, metallic=0.20
            ),
            "pad": _make_mat(
                "Gym / charcoal upholstery",
                (0.045, 0.048, 0.055, 1.0),
                roughness=0.72,
                metallic=0.0,
                spec=0.22,
            ),
            "plate": _make_mat(
                "Gym / dark plates", (0.055, 0.058, 0.064, 1.0), roughness=0.48, metallic=0.18
            ),
            "rubber": _make_mat(
                "Gym / matte rubber", (0.030, 0.032, 0.036, 1.0), roughness=0.82, metallic=0.0, spec=0.16
            ),
            "steel": _make_mat("Gym / satin steel", (0.29, 0.33, 0.36, 1.0), roughness=0.32, metallic=0.40),
            "grip": _make_mat("Gym / dark grip", (0.035, 0.046, 0.055, 1.0), roughness=0.68, metallic=0.08),
            "cable": _make_mat("Gym / taut cable", (0.06, 0.065, 0.075, 1.0), roughness=0.42, metallic=0.35),
            "accent": _make_mat("Gym / brass", (0.95, 0.42, 0.06, 1), roughness=0.36, metallic=0.3),
            "rope": _make_mat(
                "Gym / braided rope", (0.055, 0.058, 0.065, 1.0), roughness=0.88, metallic=0.0, spec=0.12
            ),
        }

    def _link(self, name, mesh, mat_key, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.004, parent=None):
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj["solid"] = "box" if len(mesh.polygons) == 6 else "cylinder"
        obj["half"] = [max(abs(v.co[k]) for v in mesh.vertices) for k in range(3)]
        obj.rotation_euler = Euler(tuple(radians(a) for a in rot), "XYZ")
        mesh.materials.append(self.mats[mat_key])
        if bevel > 0.0:
            bv = obj.modifiers.new("Bevel", "BEVEL")
            bv.width = bevel
            bv.segments = 4
            bv.harden_normals = True
            bv.limit_method = "ANGLE"
        for p in mesh.polygons:
            p.use_smooth = len(mesh.polygons) > 6 and len(p.vertices) <= 4
        if parent is not None:
            obj.parent = parent
        return obj

    def empty(self, name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None)
        self.scene.collection.objects.link(e)
        e.location = Vector(loc)
        e.rotation_euler = Euler(tuple(radians(a) for a in rot), "XYZ")
        if parent is not None:
            e.parent = parent
        return e

    def box(self, name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat="frame", bevel=0.005, parent=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, mat, loc=loc, rot=rot, bevel=bevel, parent=parent)

    def pad(self, name, size, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        return self.box(name, size, loc=loc, rot=rot, mat="pad", bevel=0.016, parent=parent)

    def cyl(
        self,
        name,
        radius,
        depth,
        loc=(0, 0, 0),
        rot=(0, 0, 0),
        mat="steel",
        segs=24,
        bevel=0.002,
        parent=None,
    ):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth
        )
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = self._link(name, mesh, mat, loc=loc, rot=rot, bevel=bevel, parent=parent)
        obj["solid"] = "cylinder"
        obj["half"] = [radius, radius, depth / 2]
        return obj

    def sphere(self, name, radius, loc=(0, 0, 0), mat="rubber", parent=None):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=radius)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = self._link(name, mesh, mat, loc=loc, bevel=0.0, parent=parent)
        obj["solid"] = "sphere"
        obj["half"] = [radius] * 3
        return obj

    def tube_unit(self, name, radius=0.0035, mat="cable", segs=12):
        """Unit-length Z-aligned cylinder (length=1 centered at origin) that can be stretched between any two points."""
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=1.0
        )
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, mat, bevel=0.0)

    def place_frame_bar(self, name, p0, p1, radius=0.024, mat="frame", parent=None):
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = max(1e-4, d.length)
        obj = self.cyl(name, radius, L, mat=mat, segs=16, bevel=0.003, parent=parent)
        obj.location = (v0 + v1) * 0.5
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(d / L)
        return obj

    def weight_stack_unit(self, name, origin, height=1.78, width=0.52, depth=0.38, num_plates=12):
        """Build a sleek commercial weight-stack tower with guide rods and movable stack block.
        Returns (root_empty, moving_plates_empty, top_center_world).
        """
        root = self.empty(f"{name} / root", loc=origin)
        # Base frame + rubber feet
        self.box(
            f"{name} / base", (width + 0.08, depth + 0.10, 0.045), (0, 0, 0.025), mat="frame", parent=root
        )
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box(
                    f"{name} / foot.{sx}.{sy}",
                    (0.07, 0.08, 0.02),
                    (sx * (width * 0.52), sy * (depth * 0.50), 0.01),
                    mat="rubber",
                    bevel=0.002,
                    parent=root,
                )
            # Side upright columns
            self.box(
                f"{name} / col.{sx}",
                (0.052, 0.065, height),
                (sx * (width * 0.48), 0, height * 0.5),
                mat="frame",
                parent=root,
            )
            # Brushed steel guide rods
            self.cyl(
                f"{name} / rod.{sx}",
                0.010,
                height - 0.045,
                (sx * 0.11, 0, height * 0.5),
                mat="steel",
                segs=12,
                bevel=0.0,
                parent=root,
            )
        # Top crossbar
        self.box(f"{name} / top", (width + 0.06, 0.075, 0.055), (0, 0, height), mat="frame", parent=root)
        # Resting lower stack plates (bottom half stays still)
        plate_h = 0.036
        for i in range(4):
            self.box(
                f"{name} / base_plate.{i}",
                (0.34, 0.14, plate_h - 0.004),
                (0, 0, 0.075 + i * plate_h),
                mat="plate",
                bevel=0.003,
                parent=root,
            )
        # Moving upper weight stack (lifts during rep!)
        mover = self.empty(f"{name} / mover", loc=(0, 0, 0.075 + 4 * plate_h), parent=root)
        for i in range(num_plates - 4):
            self.box(
                f"{name} / plate.{i}",
                (0.34, 0.14, plate_h - 0.004),
                (0, 0, i * plate_h),
                mat="plate",
                bevel=0.003,
                parent=mover,
            )
        # Center selector stem
        self.cyl(
            f"{name} / stem",
            0.012,
            0.09,
            (0, 0, (num_plates - 4) * plate_h + 0.02),
            mat="steel",
            segs=12,
            bevel=0.0,
            parent=mover,
        )
        return root, mover, Vector(origin) + Vector((0, 0, height))


# --- Specific Prop Builders ---


# Adapted from PR 29 (cfe81e7), batch1/props.py. The athlete faces -Y.
TOWER = -1.07
LINE_Y = -0.127
PULLEY = 2.175
PAD_Y = -0.302
PAD_R = 0.061
BAR_R = 0.0145
BEND = 0.216
SLOPE = 0.205


def make_pro_lat_bar(pf, name="ProLatBar", width=1.2):
    bar = pf.empty(name)
    pf.cyl(name + " / center", 0.014, 2 * BEND, rot=(0, 90, 0), parent=bar)
    pf.cyl(name + " / hub", 0.026, 0.064, rot=(0, 90, 0), mat="frame_mid", parent=bar)
    pf.cyl(name + " / swivel", 0.012, 0.048, (0, 0, 0.041), parent=bar)
    pf.sphere(name + " / stop", 0.022, (0, 0, 0.077), parent=bar)
    for sign in (-1, 1):

        def at(x, sign=sign):
            return Vector((sign * x, 0, -SLOPE * (x - BEND)))

        pf.sphere(f"{name} / elbow.{sign}", 0.014, at(BEND), mat="steel", parent=bar)
        pf.place_frame_bar(f"{name} / shaft.{sign}", at(BEND - 0.002), at(width / 2), 0.013, "steel", bar)
        pf.place_frame_bar(
            f"{name} / grip.{sign}", at(BEND + 0.01), at(width / 2 - 0.015), BAR_R, "grip", bar
        )
        pf.sphere(f"{name} / cap.{sign}", 0.021, at(width / 2), parent=bar)
        for i, x in enumerate((BEND + 0.012, width / 2 - 0.023)):
            pf.place_frame_bar(f"{name} / trim.{sign}.{i}", at(x), at(x + 0.006), 0.0165, "accent", bar)
    return bar


def make_lat_pulldown_machine(pf, seat, pad):
    _root, mover, _ = pf.weight_stack_unit(
        "Station", (0, TOWER, 0), height=2.09, width=0.53, depth=0.265, num_plates=14
    )
    pf.box("Station / base_beam", (0.071, 0.225 - TOWER, 0.05), (0, (TOWER + 0.225) / 2, 0.031))
    pf.box("Station / rear_foot", (0.58, 0.074, 0.054), (0, 0.191, 0.032))
    pf.box("Station / seat_post", (0.075, 0.088, seat - 0.10), (0, 0, seat / 2), mat="frame_mid")
    pf.box("Station / seat_mount", (0.25, 0.305, 0.035), (0, -0.022, seat - 0.079))
    pf.pad("Station / seat_pad", (0.348, 0.37, 0.066), (0, -0.027, seat - 0.033))
    pf.box("Station / thigh_post", (0.034, 0.036, pad - 0.04), (0, PAD_Y, pad / 2 + 0.02), mat="frame_mid")
    pf.cyl("Station / thigh_axle", 0.014, 0.492, (0, PAD_Y, pad), (0, 90, 0))
    for sign in (-1, 1):
        pf.box(f"Station / boot.{sign}", (0.073, 0.093, 0.035), (sign * 0.254, 0.191, 0.018), mat="rubber")
        pf.cyl(
            f"Station / thigh_pad.{sign}",
            PAD_R,
            0.207,
            (sign * 0.133, PAD_Y, pad),
            (0, 90, 0),
            "pad",
            48,
            0.009,
        )
        pf.cyl(f"Station / pad_cap.{sign}", 0.032, 0.009, (sign * 0.24, PAD_Y, pad), (0, 90, 0), "frame_mid")
        pf.cyl(f"Station / cap_bolt.{sign}", 0.012, 0.011, (sign * 0.245, PAD_Y, pad), (0, 90, 0), "steel")
    # Two tangent runs and a level top span. The front block has a 1:1 return.
    r = 0.056
    y0, y1 = TOWER + r, LINE_Y - r
    pf.box("Station / bracket", (0.14, 0.15, 0.102), (0, y0, 2.12), mat="frame_mid")
    for sign in (-1, 1):
        pf.box(
            f"Station / boom.{sign}", (0.027, y1 - y0 + 0.145, 0.067), (sign * 0.04, (y0 + y1) / 2, PULLEY)
        )
    for i, y in enumerate((y0, y1)):
        for j, (radius, depth, mat) in enumerate(
            ((r, 0.040, "rubber"), (0.024, 0.119, "frame_mid"), (0.011, 0.122, "accent"))
        ):
            pf.cyl(f"Station / pulley.{i}.{j}", radius, depth, (0, y, PULLEY), (0, 90, 0), mat, 48)
    pf.place_frame_bar("Cable / overhead", (0, y0, PULLEY + r), (0, y1, PULLEY + r), 0.0045, "cable")
    for i, y in enumerate((y0, y1)):
        angle0 = pi if i == 0 else 0

        def point(j, angle0=angle0, y=y):
            a = angle0 + (pi / 2 - angle0) * j / 10
            return Vector((0, y + r * cos(a), PULLEY + r * sin(a)))

        for k in range(10):
            pf.place_frame_bar(f"Cable / arc.{i}.{k}", point(k), point(k + 1), 0.0045, "cable")
    pf.box(
        "Station / moving trim", (0.343, 0.142, 0.009), (0, 0, 0.333), mat="accent", parent=mover, bevel=0.002
    )
    pf.cyl("Station / pin", 0.014, 0.05, (0, 0.091, 0.074), (90, 0, 0), "accent", parent=mover)
    pf.cyl("Station / ferrule", 0.017, 0.043, (0, 0, 0.421), mat="rubber", parent=mover)
    return mover, pf.tube_unit("Cable / near", 0.0045), pf.tube_unit("Cable / far", 0.0045)
