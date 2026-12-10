"""Modular commercial-gym equipment builders matching ex_0025's clean studio visual language:
light satin-graphite frames, matte dark-charcoal cushions/weight-stacks, brushed steel shafts,
and taut animated cables.
"""

from math import cos, pi, radians, sin
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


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
            "frame": _make_mat("Gym / light graphite frame", (0.68, 0.70, 0.73, 1.0), roughness=0.38, metallic=0.15),
            "frame_mid": _make_mat("Gym / mid graphite frame", (0.28, 0.30, 0.33, 1.0), roughness=0.42, metallic=0.20),
            "pad": _make_mat("Gym / charcoal upholstery", (0.045, 0.048, 0.055, 1.0), roughness=0.72, metallic=0.0, spec=0.22),
            "plate": _make_mat("Gym / dark plates", (0.055, 0.058, 0.064, 1.0), roughness=0.48, metallic=0.18),
            "rubber": _make_mat("Gym / matte rubber", (0.030, 0.032, 0.036, 1.0), roughness=0.82, metallic=0.0, spec=0.16),
            "steel": _make_mat("Gym / satin steel", (0.58, 0.60, 0.64, 1.0), roughness=0.26, metallic=0.88),
            "grip": _make_mat("Gym / dark grip", (0.12, 0.13, 0.15, 1.0), roughness=0.68, metallic=0.08),
            "cable": _make_mat("Gym / taut cable", (0.06, 0.065, 0.075, 1.0), roughness=0.42, metallic=0.35),
            "rope": _make_mat("Gym / braided rope", (0.055, 0.058, 0.065, 1.0), roughness=0.88, metallic=0.0, spec=0.12),
        }

    def _link(self, name, mesh, mat_key, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.004, parent=None):
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        obj.location = Vector(loc)
        obj.rotation_euler = Euler(tuple(radians(a) for a in rot), "XYZ")
        mesh.materials.append(self.mats[mat_key])
        if bevel > 0.0:
            bv = obj.modifiers.new("Bevel", "BEVEL")
            bv.width = bevel
            bv.segments = 2
            bv.limit_method = "ANGLE"
        for p in mesh.polygons:
            p.use_smooth = True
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

    def cyl(self, name, radius, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat="steel", segs=24, bevel=0.002, parent=None):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, mat, loc=loc, rot=rot, bevel=bevel, parent=parent)

    def sphere(self, name, radius, loc=(0, 0, 0), mat="rubber", parent=None):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=radius)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, mat, loc=loc, bevel=0.0, parent=parent)

    def tube_unit(self, name, radius=0.0035, mat="cable", segs=12):
        """Unit-length Z-aligned cylinder (length=1 centered at origin) that can be stretched between any two points."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=1.0)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        return self._link(name, mesh, mat, bevel=0.0)

    def place_tube(self, tube_obj, p0, p1, frame=None):
        """Stretch & orient a `tube_unit` cleanly between world points `p0` and `p1`."""
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        L = max(1e-4, d.length)
        tube_obj.location = (v0 + v1) * 0.5
        tube_obj.rotation_mode = "QUATERNION"
        tube_obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(d / L)
        tube_obj.scale = (1.0, 1.0, L)
        if frame is not None:
            tube_obj.keyframe_insert("location", frame=frame)
            tube_obj.keyframe_insert("rotation_quaternion", frame=frame)
            tube_obj.keyframe_insert("scale", frame=frame)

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
        self.box(f"{name} / base", (width + 0.08, depth + 0.10, 0.045), (0, 0, 0.025), mat="frame", parent=root)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box(f"{name} / foot.{sx}.{sy}", (0.07, 0.08, 0.02), (sx * (width * 0.52), sy * (depth * 0.50), 0.01), mat="rubber", bevel=0.002, parent=root)
            # Side upright columns
            self.box(f"{name} / col.{sx}", (0.052, 0.065, height), (sx * (width * 0.48), 0, height * 0.5), mat="frame", parent=root)
            # Brushed steel guide rods
            self.cyl(f"{name} / rod.{sx}", 0.010, height - 0.10, (sx * 0.11, 0, height * 0.5), mat="steel", segs=12, bevel=0.0, parent=root)
        # Top crossbar
        self.box(f"{name} / top", (width + 0.06, 0.075, 0.055), (0, 0, height), mat="frame", parent=root)
        # Resting lower stack plates (bottom half stays still)
        plate_h = 0.036
        for i in range(4):
            self.box(f"{name} / base_plate.{i}", (0.34, 0.14, plate_h - 0.004), (0, 0, 0.075 + i * plate_h), mat="plate", bevel=0.003, parent=root)
        # Moving upper weight stack (lifts during rep!)
        mover = self.empty(f"{name} / mover", loc=(0, 0, 0.075 + 4 * plate_h), parent=root)
        for i in range(num_plates - 4):
            self.box(f"{name} / plate.{i}", (0.34, 0.14, plate_h - 0.004), (0, 0, i * plate_h), mat="plate", bevel=0.003, parent=mover)
        # Center selector stem
        self.cyl(f"{name} / stem", 0.012, 0.45, (0, 0, (num_plates - 4) * plate_h + 0.18), mat="steel", segs=12, bevel=0.0, parent=mover)
        return root, mover, Vector(origin) + Vector((0, 0, height))


# --- Specific Prop Builders ---

def make_dumbbell(pf, name="Dumbbell"):
    """Sleek studio dumbbell aligned along local X axis (handle centered at origin)."""
    root = pf.empty(name)
    # Knurled steel handle along X (length 14 cm, radius 15.5 mm)
    pf.cyl(f"{name} / handle", 0.0155, 0.145, (0, 0, 0), rot=(0, 90, 0), mat="steel", segs=20, bevel=0.001, parent=root)
    pf.cyl(f"{name} / grip", 0.0160, 0.115, (0, 0, 0), rot=(0, 90, 0), mat="grip", segs=20, bevel=0.001, parent=root)
    # Two matte dark-charcoal rubberized weight heads (radius 7.8 cm, width 7.2 cm)
    for sx in (-1, 1):
        pf.cyl(f"{name} / head.{sx}", 0.078, 0.072, (sx * 0.105, 0, 0), rot=(0, 90, 0), mat="plate", segs=24, bevel=0.008, parent=root)
        pf.cyl(f"{name} / cap.{sx}", 0.042, 0.076, (sx * 0.105, 0, 0), rot=(0, 90, 0), mat="frame_mid", segs=20, bevel=0.004, parent=root)
    return root


def orient_prop_to_handle(obj, center_world, axis_world, up_hint=Vector((0, 0, 1)), frame=None):
    """Place a prop whose handle runs along local +X at `center_world` with local +X along `axis_world`."""
    ax = Vector(axis_world).normalized()
    up = Vector(up_hint)
    up = (up - ax * up.dot(ax))
    if up.length < 1e-5:
        up = ax.orthogonal()
    up.normalize()
    y_ax = up.cross(ax).normalized()
    rot_m = Matrix((ax, y_ax, up)).transposed()
    obj.location = Vector(center_world)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot_m.to_quaternion()
    if frame is not None:
        obj.keyframe_insert("location", frame=frame)
        obj.keyframe_insert("rotation_quaternion", frame=frame)


def make_incline_bench(pf, seat_z=0.45, backrest_deg=44.0):
    """Adjustable 45-degree incline bench centered at X=0, facing -Y (head toward +Y)."""
    root = pf.empty("InclineBench")
    # Floor spine & crossbars
    pf.box("InclineBench / base_rail", (0.06, 1.18, 0.05), (0, 0.10, 0.035), mat="frame_mid", parent=root)
    pf.box("InclineBench / front_foot", (0.48, 0.06, 0.045), (0, -0.46, 0.03), mat="frame_mid", parent=root)
    pf.box("InclineBench / rear_foot", (0.52, 0.06, 0.045), (0, 0.66, 0.03), mat="frame_mid", parent=root)
    # Front upright & rear angled support
    pf.box("InclineBench / front_post", (0.055, 0.055, seat_z - 0.06), (0, -0.26, (seat_z - 0.06) * 0.5 + 0.04), mat="frame_mid", parent=root)
    pf.place_frame_bar("InclineBench / rear_strut", (0, 0.56, 0.05), (0, 0.34, 0.66), radius=0.022, mat="frame", parent=root)
    # Seat pad (tilted slightly back 12 deg so hips stay seated cleanly)
    pf.pad("InclineBench / seat_pad", (0.28, 0.34, 0.065), (0, -0.14, seat_z - 0.03), rot=(-12, 0, 0), parent=root)
    # Angled backrest pad rising toward +Y / +Z
    rad = radians(backrest_deg)
    back_len = 0.84
    pivot = Vector((0.0, 0.03, seat_z - 0.02))
    back_center = pivot + Vector((0.0, cos(rad) * back_len * 0.5, sin(rad) * back_len * 0.5))
    pf.pad("InclineBench / back_pad", (0.28, back_len, 0.068), back_center, rot=(backrest_deg, 0, 0), parent=root)
    return root


def make_cable_tower(pf, loc=(0.0, -1.35, 0.0), pulley_z=1.72, height=2.04):
    """P2 Single-column commercial cable station with full enclosed top header frame,
    shrouded adjustable pulley carriage (ZERO floating pulley block!), and animated weight stack.
    """
    root, mover, _ = pf.weight_stack_unit("CableTower", origin=loc, height=height, width=0.50, depth=0.38, num_plates=12)
    # Front upright rail + full enclosed top header frame connecting stack columns to front rail
    rail_y = 0.28
    pf.box("CableTower / front_rail", (0.056, 0.056, height), (0, rail_y, height * 0.5), mat="frame", parent=root)
    pf.box("CableTower / top_arm", (0.068, 0.38, 0.058), (0, 0.14, height), mat="frame", parent=root)
    for sx in (-1, 1):
        pf.box(f"CableTower / top_brace.{sx}", (0.048, 0.34, 0.050), (sx * 0.24, 0.14, height), mat="frame", parent=root)
    pf.box("CableTower / top_front_cap", (0.54, 0.068, 0.056), (0, rail_y, height), mat="frame", parent=root)
    pf.box("CableTower / base_ext", (0.58, 0.55, 0.042), (0, 0.16, 0.022), mat="frame", parent=root)
    # Enclosed sliding pulley carriage sleeve + twin pulley shroud cheeks + wheel (never floating!)
    pf.box("CableTower / carriage_sleeve", (0.092, 0.105, 0.16), (0, rail_y, pulley_z), mat="frame_mid", parent=root)
    for sx in (-1, 1):
        pf.box(f"CableTower / shroud.{sx}", (0.012, 0.12, 0.115), (sx * 0.024, rail_y + 0.075, pulley_z), mat="frame_mid", parent=root)
    pf.cyl("CableTower / pulley", 0.046, 0.022, (0, rail_y + 0.090, pulley_z), rot=(0, 90, 0), mat="rubber", segs=20, parent=root)
    pf.cyl("CableTower / pulley_pin", 0.010, 0.062, (0, rail_y + 0.090, pulley_z), rot=(0, 90, 0), mat="steel", segs=12, parent=root)
    pulley_world = Vector(loc) + Vector((0.0, rail_y + 0.105, pulley_z))
    return root, mover, pulley_world


def make_lat_pulldown_machine(pf, tower_y=-0.95):
    """Commercial lat pulldown station: rear cable tower + cantilevered overhead pulley + seat & thigh pads."""
    height = 2.18
    root, mover, _ = pf.weight_stack_unit("LatStation", origin=(0.0, tower_y, 0.0), height=height, width=0.54, depth=0.40, num_plates=14)
    # Long base beam extending forward under seat (toward +Y)
    pf.box("LatStation / base_beam", (0.075, 1.38, 0.05), (0, 0.52, 0.03), mat="frame", parent=root)
    pf.box("LatStation / rear_foot", (0.64, 0.065, 0.045), (0, 1.15, 0.025), mat="frame", parent=root)
    # Overhead boom extending directly above athlete's chest/shoulders (world y ≈ -0.05)
    boom_len = abs(tower_y) + 0.04
    pf.box("LatStation / overhead_boom", (0.07, boom_len, 0.065), (0, boom_len * 0.5, height), mat="frame", parent=root)
    # Top pulley directly above athlete (world y ≈ 0.0)
    pf.cyl("LatStation / top_pulley", 0.052, 0.024, (0, boom_len - 0.06, height - 0.055), rot=(0, 90, 0), mat="rubber", segs=20, parent=root)
    # Seat post + seat pad (world y ≈ 0.08, z ≈ 0.46)
    seat_local_y = 0.08 - tower_y
    pf.box("LatStation / seat_post", (0.06, 0.06, 0.42), (0, seat_local_y, 0.23), mat="frame_mid", parent=root)
    pf.pad("LatStation / seat_pad", (0.30, 0.36, 0.068), (0, seat_local_y, 0.45), parent=root)
    # Thigh hold-down roller pads (world y ≈ -0.22, z ≈ 0.61)
    pad_local_y = -0.24 - tower_y
    pf.box("LatStation / thigh_post", (0.05, 0.05, 0.58), (0, pad_local_y, 0.32), mat="frame_mid", parent=root)
    for sx in (-1, 1):
        pf.cyl(f"LatStation / thigh_pad.{sx}", 0.052, 0.20, (sx * 0.14, pad_local_y, 0.62), rot=(0, 90, 0), mat="pad", segs=20, bevel=0.012, parent=root)
    pulley_world = Vector((0.0, tower_y + boom_len - 0.06, height - 0.095))
    return root, mover, pulley_world


def make_seated_row_machine(pf, tower_y=-1.45):
    """Commercial seated cable row bench + angled footplates + low pulley tower."""
    height = 2.02
    root, mover, _ = pf.weight_stack_unit("RowStation", origin=(0.0, tower_y, 0.0), height=height, width=0.52, depth=0.40, num_plates=14)
    # Long base rail extending to seat (+Y)
    pf.box("RowStation / rail", (0.075, 1.85, 0.05), (0, 0.85, 0.03), mat="frame", parent=root)
    pf.box("RowStation / back_foot", (0.58, 0.065, 0.045), (0, 1.72, 0.025), mat="frame", parent=root)
    # Low pulley housing + sturdy support bracket mounted to tower & floor rail
    pf.box("RowStation / pulley_post", (0.06, 0.06, 0.54), (0, 0.25, 0.28), mat="frame", parent=root)
    pf.box("RowStation / pulley_brace", (0.06, 0.28, 0.055), (0, 0.12, 0.52), mat="frame", parent=root)
    pf.box("RowStation / pulley_clevis", (0.075, 0.09, 0.11), (0, 0.28, 0.52), mat="frame_mid", parent=root)
    pf.cyl("RowStation / low_pulley", 0.048, 0.022, (0, 0.31, 0.52), rot=(0, 90, 0), mat="rubber", segs=20, parent=root)
    # Angled steel footplates (world y ≈ -0.88, z ≈ 0.34)
    fp_y = -0.88 - tower_y
    pf.box("RowStation / foot_support", (0.06, 0.06, 0.34), (0, fp_y, 0.19), mat="frame_mid", parent=root)
    for sx in (-1, 1):
        pf.box(f"RowStation / footplate.{sx}", (0.14, 0.022, 0.30), (sx * 0.14, fp_y + 0.04, 0.34), rot=(28, 0, 0), mat="frame_mid", bevel=0.004, parent=root)
    # Long row bench pad (world y ≈ 0.05, z ≈ 0.45)
    bench_y = 0.05 - tower_y
    pf.box("RowStation / seat_post", (0.06, 0.06, 0.40), (0, bench_y, 0.22), mat="frame_mid", parent=root)
    pf.pad("RowStation / bench_pad", (0.30, 0.84, 0.068), (0, bench_y, 0.44), parent=root)
    pulley_world = Vector((0.0, tower_y + 0.34, 0.52))
    return root, mover, pulley_world


def make_rope_attachment(pf, name="Rope"):
    """Two-legged braided tricep/facepull rope with rubber end stoppers (returns apex_empty, legL, legR, ballL, ballR)."""
    leg_l = pf.tube_unit(f"{name} / leg.L", radius=0.0155, mat="rope", segs=14)
    leg_r = pf.tube_unit(f"{name} / leg.R", radius=0.0155, mat="rope", segs=14)
    ball_l = pf.cyl(f"{name} / cap.L", 0.028, 0.036, mat="rubber", segs=16, bevel=0.006)
    ball_r = pf.cyl(f"{name} / cap.R", 0.028, 0.036, mat="rubber", segs=16, bevel=0.006)
    ring = pf.sphere(f"{name} / apex", 0.020, mat="steel")
    return ring, leg_l, leg_r, ball_l, ball_r


def update_rope_attachment(pf, rope_parts, apex_w, hand_l_w, hand_r_w, frame=None):
    ring, leg_l, leg_r, ball_l, ball_r = rope_parts
    ap = Vector(apex_w)
    hl, hr = Vector(hand_l_w), Vector(hand_r_w)
    ring.location = ap
    if frame is not None:
        ring.keyframe_insert("location", frame=frame)
    # Extend rope slightly past hand centers to rubber ball stoppers
    dl = (hl - ap).normalized()
    dr = (hr - ap).normalized()
    end_l = hl + dl * 0.055
    end_r = hr + dr * 0.055
    pf.place_tube(leg_l, ap, end_l, frame=frame)
    pf.place_tube(leg_r, ap, end_r, frame=frame)
    for ball, end_p, dvec in ((ball_l, end_l, dl), (ball_r, end_r, dr)):
        ball.location = end_p
        ball.rotation_mode = "QUATERNION"
        ball.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference(dvec)
        if frame is not None:
            ball.keyframe_insert("location", frame=frame)
            ball.keyframe_insert("rotation_quaternion", frame=frame)


def make_d_handle(pf, name="DHandle"):
    """Single-hand cable stirrup D-handle aligned along local X."""
    root = pf.empty(name)
    pf.cyl(f"{name} / grip", 0.0155, 0.125, (0, 0, 0), rot=(0, 90, 0), mat="grip", segs=18, parent=root)
    pf.place_frame_bar(f"{name} / strap.L", (-0.062, 0, 0), (0, 0, 0.11), radius=0.006, mat="frame_mid", parent=root)
    pf.place_frame_bar(f"{name} / strap.R", (0.062, 0, 0), (0, 0, 0.11), radius=0.006, mat="frame_mid", parent=root)
    pf.sphere(f"{name} / ring", 0.012, (0, 0, 0.115), mat="steel", parent=root)
    return root


def make_straight_bar(pf, name="StraightBar", width=0.56):
    root = pf.empty(name)
    pf.cyl(f"{name} / shaft", 0.015, width, (0, 0, 0), rot=(0, 90, 0), mat="steel", segs=20, parent=root)
    for sx in (-1, 1):
        pf.cyl(f"{name} / grip.{sx}", 0.016, 0.14, (sx * (width * 0.34), 0, 0), rot=(0, 90, 0), mat="grip", segs=20, parent=root)
        pf.cyl(f"{name} / cap.{sx}", 0.020, 0.018, (sx * (width * 0.50), 0, 0), rot=(0, 90, 0), mat="rubber", segs=16, parent=root)
    pf.sphere(f"{name} / swivel", 0.016, (0, 0, 0.022), mat="steel", parent=root)
    return root


def make_pro_lat_bar(pf, name="ProLatBar", width=0.96):
    """Wide lat pulldown bar with angled outer grip drops (aligned along local X)."""
    root = pf.empty(name)
    mid_w = width * 0.54
    pf.cyl(f"{name} / center", 0.015, mid_w, (0, 0, 0), rot=(0, 90, 0), mat="steel", segs=20, parent=root)
    pf.sphere(f"{name} / swivel", 0.018, (0, 0, 0.024), mat="steel", parent=root)
    for sx in (-1, 1):
        p0 = Vector((sx * mid_w * 0.5, 0.0, 0.0))
        p1 = Vector((sx * width * 0.5, 0.0, -0.075))
        pf.place_frame_bar(f"{name} / drop.{sx}", p0, p1, radius=0.016, mat="grip", parent=root)
        pf.sphere(f"{name} / cap.{sx}", 0.020, p1, mat="rubber", parent=root)
    return root


# --- Modular Selectorized Commercial Machines ---

def make_seated_machine_base(pf, name, stack_loc=(0.0, 0.85, 0.0), seat_loc=(0.0, 0.0, 0.45), back_loc=(0.0, 0.22, 0.84), back_rot=(82, 0, 0), has_back=True):
    """Shared selectorized machine frame + weight stack + seat & contoured backrest."""
    root, mover, _ = pf.weight_stack_unit(f"{name}Stack", origin=stack_loc, height=1.74, width=0.50, depth=0.38, num_plates=12)
    # Main floor chassis linking seat to weight stack
    mid_y = (seat_loc[1] + stack_loc[1]) * 0.5
    span_y = abs(stack_loc[1] - seat_loc[1]) + 0.55
    pf.box(f"{name} / chassis", (0.58, span_y, 0.045), (0, mid_y, 0.025), mat="frame")
    # Seat column & pad
    pf.box(f"{name} / seat_post", (0.065, 0.065, seat_loc[2] - 0.04), (seat_loc[0], seat_loc[1], (seat_loc[2] - 0.04) * 0.5 + 0.03), mat="frame_mid")
    pf.pad(f"{name} / seat_pad", (0.34, 0.36, 0.070), seat_loc)
    if has_back:
        if back_loc[1] < seat_loc[1]:
            # Chest-facing pad (e.g. reverse fly): support post rises cleanly in FRONT of chest pad
            pf.place_frame_bar(f"{name} / back_spine", (back_loc[0], back_loc[1] - 0.05, 0.04), (back_loc[0], back_loc[1] - 0.04, back_loc[2] + 0.16), radius=0.026, mat="frame")
        else:
            pf.place_frame_bar(f"{name} / back_spine", (seat_loc[0], seat_loc[1] + 0.24, 0.04), (back_loc[0], back_loc[1] + 0.05, back_loc[2] + 0.28), radius=0.028, mat="frame")
        pf.pad(f"{name} / back_pad", (0.30, 0.62, 0.070), back_loc, rot=back_rot)
    return root, mover


def make_pec_deck_frame(pf, name="PecDeck", stack_loc=(0.0, 0.84, 0.0), seat_z=0.46, facing_pad=False):
    """P2 Pec-deck / reverse-fly dual overhead-pivot machine (shared by ex_0596 & ex_0602).
    Two rigid swing arms rotate purely around vertical axes directly above the left & right shoulders!
    Returns (root, mover, pivots) where pivots['L'/'R'] = (pivot_empty, handle_local_pos).
    """
    back_y = -0.22 if facing_pad else 0.22
    back_rot = (86, 0, 0) if facing_pad else (82, 0, 0)
    if facing_pad:
        # Narrow central spine between feet (matches reference!) so feet plant cleanly on floor with 0 BVH overlaps
        root, mover, _ = pf.weight_stack_unit(f"{name}Stack", origin=stack_loc, height=1.74, width=0.50, depth=0.38, num_plates=12)
        pf.box(f"{name} / chassis_spine", (0.14, abs(stack_loc[1]) + 0.36, 0.045), (0, stack_loc[1] * 0.45, 0.025), mat="frame")
        pf.box(f"{name} / chassis_rear", (0.54, 0.10, 0.045), (0, 0.18, 0.025), mat="frame")
        pf.box(f"{name} / seat_post", (0.065, 0.065, seat_z - 0.04), (0.0, 0.0, (seat_z - 0.04) * 0.5 + 0.03), mat="frame_mid")
        pf.pad(f"{name} / seat_pad", (0.34, 0.36, 0.070), (0.0, 0.0, seat_z))
        pf.place_frame_bar(f"{name} / back_spine", (0.0, back_y - 0.05, 0.04), (0.0, back_y - 0.04, seat_z + 0.58), radius=0.026, mat="frame")
        pf.pad(f"{name} / back_pad", (0.30, 0.62, 0.070), (0.0, back_y, seat_z + 0.42), rot=back_rot)
    else:
        root, mover = make_seated_machine_base(
            pf, name,
            stack_loc=stack_loc,
            seat_loc=(0.0, 0.0, seat_z),
            back_loc=(0.0, back_y, seat_z + 0.42),
            back_rot=back_rot,
            has_back=True,
        )
    # Overhead structural boom from weight stack tower to shoulder-aligned cam bridge (z = 1.72)
    cam_y = -0.02
    beam_mid_y = (stack_loc[1] + cam_y) * 0.5
    beam_len = abs(stack_loc[1] - cam_y) + 0.14
    pf.box(f"{name} / overhead_beam", (0.075, beam_len, 0.065), (0, beam_mid_y, 1.74), mat="frame")
    pf.box(f"{name} / cam_bridge", (0.58, 0.10, 0.055), (0, cam_y, 1.72), mat="frame")

    # Twin rigid vertical-axis overhead pivot Empties directly above left & right shoulders (±0.20, -0.02, 1.68)
    arm_r = 0.49 if facing_pad else 0.45
    drop_z = -0.56  # handle center at world z = 1.68 - 0.56 = 1.12 (exact mid-chest/shoulder height!)
    pivots = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        piv_w = Vector((sx * 0.20, cam_y, 1.68))
        pf.cyl(f"{name} / cam_housing.{side}", 0.068, 0.045, piv_w + Vector((0, 0, 0.015)), mat="frame_mid", segs=22)
        piv = pf.empty(f"{name} / pivot.{side}", loc=piv_w)
        # Rigid swing arm parented to `piv` (at rot_z = 0, boom points straight outward along sx * +X!)
        # Rotating around Z by (-sx * ang): for L (sx=+1), -ang rotates (+R, 0) -> (+R cos(ang), -R sin(ang)) [FORWARD -Y!];
        # for R (sx=-1), +ang rotates (-R, 0) -> (-R cos(ang), -R sin(ang)) [FORWARD -Y!]!
        pf.cyl(f"{name} / cam_hub.{side}", 0.042, 0.06, (0, 0, -0.02), mat="steel", segs=18, parent=piv)
        pf.box(f"{name} / upper_boom.{side}", (arm_r, 0.042, 0.042), (sx * arm_r * 0.5, 0.0, -0.04), mat="frame", parent=piv)
        pf.cyl(f"{name} / corner_cap.{side}", 0.026, 0.05, (sx * arm_r, 0.0, -0.04), mat="frame_mid", segs=16, parent=piv)
        pf.cyl(f"{name} / drop_arm.{side}", 0.019, abs(drop_z) - 0.10, (sx * arm_r, 0.0, -0.04 + (drop_z + 0.10) * 0.5), mat="frame", segs=16, parent=piv)
        pf.cyl(f"{name} / handle.{side}", 0.016, 0.22, (sx * arm_r, 0.0, drop_z), mat="grip", segs=18, parent=piv)
        pf.cyl(f"{name} / handle_cap_top.{side}", 0.022, 0.016, (sx * arm_r, 0.0, drop_z + 0.11), mat="rubber", segs=16, parent=piv)
        pf.cyl(f"{name} / handle_cap_bot.{side}", 0.022, 0.016, (sx * arm_r, 0.0, drop_z - 0.11), mat="rubber", segs=16, parent=piv)
        pivots[side] = (piv, Vector((sx * arm_r, 0.0, drop_z)))
    return root, mover, pivots


def update_pec_deck_arms(pf, arms, hand_l, hand_r, frame=None):
    """Legacy no-op kept for compatibility; P2 pec-deck uses rigid overhead pivots."""
    return None


def make_lever_press_frame(pf, name="LeverPress", stack_loc=(0.0, 0.92, 0.0), pivot_loc=(0.0, 0.42, 1.28), seat_z=0.45, back_rot=(78, 0, 0)):
    """Selectorized chest/shoulder press machine with twin pivoting lever arms."""
    root, mover = make_seated_machine_base(
        pf, name,
        stack_loc=stack_loc,
        seat_loc=(0.0, 0.0, seat_z),
        back_loc=(0.0, 0.20, seat_z + 0.40),
        back_rot=back_rot,
        has_back=True,
    )
    # Side upright A-frames holding main pivot axle
    for sx in (-1, 1):
        pf.place_frame_bar(f"{name} / upright.{sx}", (sx * 0.34, pivot_loc[1] + 0.14, 0.04), (sx * 0.34, pivot_loc[1], pivot_loc[2]), radius=0.028, mat="frame")
    pf.cyl(f"{name} / axle", 0.032, 0.76, pivot_loc, rot=(0, 90, 0), mat="frame_mid", segs=20)
    arms = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        piv = Vector((sx * 0.34, pivot_loc[1], pivot_loc[2]))
        arm_bar = pf.tube_unit(f"{name} / lever.{side}", radius=0.022, mat="frame", segs=16)
        grip_bar = pf.tube_unit(f"{name} / handle.{side}", radius=0.016, mat="grip", segs=18)
        arms[side] = (piv, arm_bar, grip_bar)
    return root, mover, arms


def update_lever_press_arms(pf, arms, hand_l, hand_r, axis_l, axis_r, frame=None):
    for side, hpos, hax in (("L", Vector(hand_l), Vector(axis_l)), ("R", Vector(hand_r), Vector(axis_r))):
        piv, arm_bar, grip_bar = arms[side]
        ax = hax.normalized()
        outer_end = hpos + ax * 0.085
        inner_end = hpos - ax * 0.085
        pf.place_tube(arm_bar, piv, outer_end, frame=frame)
        pf.place_tube(grip_bar, inner_end, outer_end, frame=frame)


def make_plate_loaded_shoulder_press(pf, name="ShoulderPress", seat_z=0.45):
    """P2 Plate-loaded Hammer-Strength-style lever shoulder press (NO weight stack tower!).
    Two independent rear-pivoting overhead lever arms with Olympic weight plates on side horns
    and ergonomic handles starting cleanly IN FRONT OF the shoulders (slightly wider than shoulders).
    Returns (root, pivots) where pivots['L'/'R'] = (pivot_empty, handle_local_pos, handle_local_axis).
    """
    root = pf.empty(f"{name} / root")
    # Angled commercial A-frame floor chassis (open front for feet -> 0 BVH overlaps!)
    pf.box(f"{name} / base_spine", (0.14, 1.05, 0.045), (0.0, 0.24, 0.025), mat="frame", parent=root)
    pf.box(f"{name} / base_rear", (0.86, 0.10, 0.045), (0.0, 0.72, 0.025), mat="frame", parent=root)
    pf.box(f"{name} / base_front", (0.68, 0.08, 0.045), (0.0, -0.26, 0.025), mat="frame", parent=root)
    for sx in (-1, 1):
        pf.box(f"{name} / side_rail.{sx}", (0.065, 1.00, 0.045), (sx * 0.40, 0.24, 0.025), mat="frame", parent=root)
        # Rear A-frame uprights carrying independent shoulder-press lever pivots at (±0.40, 0.44, 1.04)
        pf.place_frame_bar(f"{name} / upright_r.{sx}", (sx * 0.40, 0.68, 0.04), (sx * 0.40, 0.44, 1.06), radius=0.028, mat="frame", parent=root)
        pf.place_frame_bar(f"{name} / upright_f.{sx}", (sx * 0.40, 0.16, 0.04), (sx * 0.40, 0.44, 1.06), radius=0.026, mat="frame", parent=root)
        pf.cyl(f"{name} / hub.{sx}", 0.044, 0.09, (sx * 0.40, 0.44, 1.04), rot=(0, 90, 0), mat="frame_mid", segs=20, parent=root)
    # Cross-brace between rear uprights (well behind backrest)
    pf.box(f"{name} / rear_cross", (0.82, 0.06, 0.06), (0.0, 0.56, 0.52), mat="frame", parent=root)
    # Seat & contoured reclined backrest
    pf.box(f"{name} / seat_post", (0.065, 0.065, seat_z - 0.04), (0.0, 0.0, (seat_z - 0.04) * 0.5 + 0.03), mat="frame_mid", parent=root)
    pf.pad(f"{name} / seat_pad", (0.34, 0.36, 0.070), (0.0, 0.0, seat_z), parent=root)
    pf.place_frame_bar(f"{name} / back_spine", (0.0, 0.24, 0.04), (0.0, 0.26, seat_z + 0.68), radius=0.028, mat="frame", parent=root)
    pf.pad(f"{name} / back_pad", (0.30, 0.62, 0.070), (0.0, 0.20, seat_z + 0.40), rot=(80, 0, 0), parent=root)

    # Twin INDEPENDENT pivoting plate-loaded lever arms!
    # Pivot center = (±0.40, 0.44, 1.04). Slightly toed-in by ±8 deg around Z so handles converge smoothly as they press UP!
    pivots = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        piv_w = Vector((sx * 0.40, 0.44, 1.04))
        # Parent carrier rotated slightly around Z for natural converging press path
        carrier = pf.empty(f"{name} / carrier.{side}", loc=piv_w, rot=(0.0, 0.0, -sx * 8.0), parent=root)
        piv = pf.empty(f"{name} / pivot.{side}", loc=(0, 0, 0), parent=carrier)
        # Forward press boom extending cleanly along local -Y (outside shoulder!) then inward to handle in FRONT of shoulder!
        boom_len = 0.58
        pf.box(f"{name} / boom.{side}", (0.046, boom_len, 0.050), (0.0, -boom_len * 0.5, 0.0), mat="frame", parent=piv)
        # Inward grip stub & ergonomic horizontal grip handle (starts IN FRONT of shoulders & slightly wider than shoulders: x≈±0.32!)
        pf.box(f"{name} / grip_arm.{side}", (0.09, 0.038, 0.038), (-sx * 0.045, -boom_len, 0.0), mat="frame_mid", parent=piv)
        pf.cyl(f"{name} / handle.{side}", 0.016, 0.16, (-sx * 0.09, -boom_len, 0.0), rot=(0, 90, 0), mat="grip", segs=18, parent=piv)
        pf.cyl(f"{name} / handle_cap.{side}", 0.022, 0.016, (-sx * 0.17, -boom_len, 0.0), rot=(0, 90, 0), mat="rubber", segs=16, parent=piv)
        # Rear counterweight arm + brushed steel Olympic plate sleeve + TWO 20kg Olympic plates!
        pf.box(f"{name} / rear_arm.{side}", (0.044, 0.30, 0.046), (0.0, 0.15, -0.10), rot=(-22, 0, 0), mat="frame", parent=piv)
        pf.cyl(f"{name} / plate_horn.{side}", 0.024, 0.26, (sx * 0.13, 0.26, -0.15), rot=(0, 90, 0), mat="steel", segs=18, parent=piv)
        for pi_idx, off_x in enumerate((0.06, 0.115)):
            pf.cyl(f"{name} / plate.{side}.{pi_idx}", 0.185, 0.040, (sx * off_x, 0.26, -0.15), rot=(0, 90, 0), mat="plate", segs=28, bevel=0.008, parent=piv)
            pf.cyl(f"{name} / plate_hub.{side}.{pi_idx}", 0.055, 0.044, (sx * off_x, 0.26, -0.15), rot=(0, 90, 0), mat="frame_mid", segs=20, parent=piv)
        h_local = Vector((-sx * 0.09, -boom_len, 0.0))
        pivots[side] = (piv, h_local)
    return root, pivots


def make_chest_press_frame(pf, name="ChestPress", stack_loc=(0.0, 0.96, 0.0), seat_z=0.45):
    """P2 Selectorized converging chest press with TWO INDEPENDENT side-rear pivoting converging lever arms.
    Each lever arm rotates rigidly around an inward-angled side pivot axis well outside the hips/torso —
    ZERO cross-bars in front of chest, sweeping smoothly forward & converging inward!
    Returns (root, mover, pivots) where pivots['L'/'R'] = (pivot_empty, handle_local_pos).
    """
    root, mover = make_seated_machine_base(
        pf, name,
        stack_loc=stack_loc,
        seat_loc=(0.0, 0.0, seat_z),
        back_loc=(0.0, 0.20, seat_z + 0.40),
        back_rot=(80, 0, 0),
        has_back=True,
    )
    # Twin side pivot mounts cleanly beside/behind seat well outside the hips/thighs!
    piv_y, piv_z = -0.22, 0.36
    pf.box(f"{name} / side_cross", (0.86, 0.10, 0.045), (0.0, piv_y, 0.025), mat="frame")
    pivots = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        piv_w = Vector((sx * 0.38, piv_y, piv_z))
        pf.box(f"{name} / pivot_post.{side}", (0.056, 0.062, piv_z), (sx * 0.38, piv_y, piv_z * 0.5 + 0.02), mat="frame")
        pf.cyl(f"{name} / pivot_hub.{side}", 0.042, 0.09, piv_w, rot=(0, 90, 0), mat="frame_mid", segs=20)
        # Inward-angled carrier (-sx * 23 deg around Z): rotating `piv` around local +X sweeps the top of the lever
        # smoothly FORWARD (-Y) AND CONVERGING INWARD (-sx * X) simultaneously along a true rigid arc!
        carrier = pf.empty(f"{name} / carrier.{side}", loc=piv_w, rot=(0.0, 0.0, -sx * 23.0))
        piv = pf.empty(f"{name} / pivot.{side}", loc=(0, 0, 0), parent=carrier)
        # Rigid side upright lever rising cleanly OUTSIDE the torso up to chest height (local z = 0.62)
        arm_h = 0.62
        pf.box(f"{name} / lever_arm.{side}", (0.044, 0.048, arm_h), (0.0, 0.0, arm_h * 0.5), mat="frame", parent=piv)
        # Short inward stub + ergonomic vertical-angled independent grip handle at top of lever!
        pf.box(f"{name} / grip_stub.{side}", (0.11, 0.036, 0.036), (-sx * 0.055, 0.0, arm_h), mat="frame_mid", parent=piv)
        pf.cyl(f"{name} / handle.{side}", 0.016, 0.19, (-sx * 0.10, 0.0, arm_h), mat="grip", segs=18, parent=piv)
        pf.cyl(f"{name} / cap_top.{side}", 0.022, 0.016, (-sx * 0.10, 0.0, arm_h + 0.095), mat="rubber", segs=16, parent=piv)
        pf.cyl(f"{name} / cap_bot.{side}", 0.022, 0.016, (-sx * 0.10, 0.0, arm_h - 0.095), mat="rubber", segs=16, parent=piv)
        pivots[side] = (piv, Vector((-sx * 0.10, 0.0, arm_h)))
    return root, mover, pivots


def update_chest_press_arms(pf, arms, hand_l, hand_r, frame=None):
    """Legacy no-op kept for compatibility; P2 converging chest press uses rigid side pivots."""
    return None


def make_preacher_curl_machine(pf, seat_z=0.48):
    """P2 Selectorized seated preacher curl machine with thick sloped arm pad & TRUE elbow-aligned rigid pivot cam!
    Returns (root, mover, (pivot_empty, handle_l_local, handle_r_local)).
    """
    # Narrow floor spine between feet so feet rest cleanly on floor with 0 BVH overlaps!
    root, mover, _ = pf.weight_stack_unit("PreacherCurlStack", origin=(0.0, -0.96, 0.0), height=1.52, width=0.46, depth=0.34, num_plates=10)
    pf.box("PreacherCurl / chassis_spine", (0.14, 1.32, 0.045), (0.0, -0.36, 0.025), mat="frame")
    pf.box("PreacherCurl / chassis_rear", (0.52, 0.10, 0.045), (0.0, 0.26, 0.025), mat="frame")
    pf.box("PreacherCurl / seat_post", (0.065, 0.065, seat_z - 0.04), (0.0, 0.14, (seat_z - 0.04) * 0.5 + 0.03), mat="frame_mid")
    pf.pad("PreacherCurl / seat_pad", (0.34, 0.36, 0.070), (0.0, 0.14, seat_z))
    # Thick commercial angled preacher cushion (upper arms rest cleanly ON TOP without sinking!)
    pf.place_frame_bar("PreacherCurl / pad_post", (0, -0.28, 0.04), (0, -0.24, 0.76), radius=0.032, mat="frame")
    pf.pad("PreacherCurl / arm_pad", (0.50, 0.36, 0.105), (0.0, -0.22, 0.805), rot=(-40, 0, 0))

    # True rigid elbow-aligned pivot hub at (0.0, -0.28, 0.86) — floor crossbar placed forward at y=-0.58 (ZERO toe overlap!)
    piv_w = Vector((0.0, -0.28, 0.86))
    pf.place_frame_bar("PreacherCurl / piv_post.L", (0.31, -0.58, 0.04), (0.31, -0.28, 0.86), radius=0.024, mat="frame")
    pf.place_frame_bar("PreacherCurl / piv_post.R", (-0.31, -0.58, 0.04), (-0.31, -0.28, 0.86), radius=0.024, mat="frame")
    pf.box("PreacherCurl / piv_cross", (0.68, 0.08, 0.045), (0.0, -0.58, 0.025), mat="frame")

    piv = pf.empty("PreacherCurl / pivot", loc=piv_w)
    pf.cyl("PreacherCurl / cam", 0.09, 0.04, (-0.31, 0.0, 0.0), rot=(0, 90, 0), mat="frame_mid", segs=22, parent=piv)
    arm_r = 0.27  # exact forearm length from elbow pivot to curl grip!
    for sx in (-1, 1):
        pf.box(f"PreacherCurl / swing_arm.{sx}", (0.034, arm_r, 0.034), (sx * 0.30, -arm_r * 0.5, 0.0), mat="frame", parent=piv)
        pf.box(f"PreacherCurl / grip_stub.{sx}", (0.12, 0.030, 0.030), (sx * 0.24, -arm_r, 0.0), mat="frame_mid", parent=piv)
        pf.cyl(f"PreacherCurl / handle.{sx}", 0.016, 0.14, (sx * 0.18, -arm_r, 0.0), rot=(0, 90, 0), mat="grip", segs=18, parent=piv)
    pf.cyl("PreacherCurl / bar_center", 0.015, 0.22, (0.0, -arm_r, 0.0), rot=(0, 90, 0), mat="steel", segs=16, parent=piv)
    return root, mover, (piv, Vector((0.18, -arm_r, 0.0)), Vector((-0.18, -arm_r, 0.0)))


def make_leg_extension_machine(pf, seat_z=0.56):
    """P2 Selectorized seated leg extension machine with cantilevered knee-aligned pivot arm & rigidly mounted shin roller."""
    root, mover, _ = pf.weight_stack_unit("LegExtStack", origin=(-0.62, 0.25, 0.0), height=1.46, width=0.46, depth=0.34, num_plates=10)
    pf.box("LegExt / chassis", (0.52, 0.78, 0.045), (0.0, 0.08, 0.025), mat="frame")
    pf.box("LegExt / stack_bridge", (0.72, 0.22, 0.045), (-0.32, 0.25, 0.025), mat="frame")
    pf.box("LegExt / seat_post", (0.065, 0.065, seat_z - 0.04), (0.0, 0.05, (seat_z - 0.04) * 0.5 + 0.03), mat="frame_mid")
    pf.pad("LegExt / seat_pad", (0.34, 0.42, 0.070), (0.0, -0.02, seat_z))
    pf.place_frame_bar("LegExt / back_spine", (0.0, 0.29, 0.04), (0.0, 0.35, seat_z + 0.66), radius=0.028, mat="frame")
    pf.pad("LegExt / back_pad", (0.30, 0.62, 0.070), (0.0, 0.30, seat_z + 0.38), rot=(76, 0, 0))
    # Side stability grab handles alongside seat
    for sx in (-1, 1):
        pf.cyl(f"LegExt / side_grip.{sx}", 0.0155, 0.24, (sx * 0.25, -0.02, seat_z - 0.03), rot=(90, 0, 0), mat="grip", segs=18)
        pf.place_frame_bar(f"LegExt / grip_mount.{sx}", (sx * 0.25, 0.10, seat_z - 0.03), (sx * 0.18, 0.10, seat_z - 0.12), radius=0.016, mat="frame_mid")

    # Cantilevered knee-aligned pivot hub on -X side (y = -0.35, z = 0.61 -> aligns 1:1 with knee joint, ZERO through-knee bar!)
    piv_w = Vector((0.0, -0.35, 0.61))
    pf.box("LegExt / pivot_post", (0.06, 0.06, 0.58), (-0.26, -0.35, 0.31), mat="frame")
    pf.box("LegExt / pivot_foot", (0.60, 0.14, 0.045), (-0.06, -0.35, 0.025), mat="frame")
    pf.cyl("LegExt / hub", 0.042, 0.10, (-0.26, -0.35, 0.61), rot=(0, 90, 0), mat="steel", segs=20)

    piv = pf.empty("LegExt / pivot", loc=piv_w)
    pf.cyl("LegExt / cam", 0.10, 0.04, (-0.26, 0.0, 0.0), rot=(0, 90, 0), mat="frame_mid", segs=24, parent=piv)
    arm_len = 0.36
    roller_off = 0.095
    pf.box("LegExt / lever_arm", (0.044, arm_len, 0.044), (-0.26, -arm_len * 0.5, 0.0), mat="frame", parent=piv)
    pf.box("LegExt / roller_bracket", (0.040, 0.040, roller_off + 0.02), (-0.26, -arm_len, roller_off * 0.5), mat="frame_mid", parent=piv)
    pf.cyl("LegExt / shin_roller", 0.056, 0.54, (0.0, -arm_len, roller_off), rot=(0, 90, 0), mat="pad", segs=24, bevel=0.014, parent=piv)
    return root, mover, piv


def make_prone_leg_curl_machine(pf):
    """P2 Selectorized prone lying leg curl bench with angled hip-flexion peak pads,
    far-side compact weight stack (100% inside frame, never blocking calves!), and cantilevered knee-aligned pivot arm.
    """
    root, mover, _ = pf.weight_stack_unit("LegCurlStack", origin=(-0.66, -0.32, 0.0), height=1.38, width=0.46, depth=0.34, num_plates=10)
    pf.box("LegCurl / chassis_main", (0.46, 1.56, 0.045), (0.0, -0.02, 0.025), mat="frame")
    pf.box("LegCurl / chassis_bridge", (0.70, 0.24, 0.045), (-0.33, -0.32, 0.025), mat="frame")
    pf.box("LegCurl / post_front", (0.065, 0.065, 0.48), (0.0, -0.44, 0.26), mat="frame_mid")
    pf.box("LegCurl / post_apex", (0.065, 0.065, 0.58), (0.0, 0.14, 0.31), mat="frame_mid")
    pf.box("LegCurl / post_rear", (0.065, 0.065, 0.48), (0.0, 0.50, 0.26), mat="frame_mid")
    pf.pad("LegCurl / torso_pad", (0.36, 0.68, 0.080), (0.0, -0.20, 0.56), rot=(15, 0, 0))
    pf.pad("LegCurl / thigh_pad", (0.36, 0.46, 0.080), (0.0, 0.33, 0.58), rot=(-16, 0, 0))
    for sx in (-1, 1):
        pf.cyl(f"LegCurl / grip.{sx}", 0.0155, 0.20, (sx * 0.22, -0.58, 0.36), rot=(22, 0, 0), mat="grip", segs=18)
        pf.place_frame_bar(f"LegCurl / grip_arm.{sx}", (sx * 0.14, -0.44, 0.44), (sx * 0.22, -0.58, 0.36), radius=0.018, mat="frame")

    # Cantilevered knee-aligned pivot hub on -X side (y = 0.53, z = 0.53 -> exact knee axis, ZERO through-knee bar!)
    piv_w = Vector((0.0, 0.53, 0.53))
    pf.box("LegCurl / pivot_post", (0.06, 0.06, 0.50), (-0.26, 0.53, 0.27), mat="frame")
    pf.cyl("LegCurl / hub", 0.042, 0.10, (-0.26, 0.53, 0.53), rot=(0, 90, 0), mat="steel", segs=20)

    piv = pf.empty("LegCurl / pivot", loc=piv_w)
    pf.cyl("LegCurl / cam", 0.10, 0.04, (-0.26, 0.0, 0.0), rot=(0, 90, 0), mat="frame_mid", segs=24, parent=piv)
    arm_len = 0.365
    roller_off = 0.095
    pf.box("LegCurl / lever_arm", (0.044, arm_len, 0.044), (-0.26, arm_len * 0.5, 0.0), mat="frame", parent=piv)
    pf.box("LegCurl / roller_bracket", (0.040, 0.040, roller_off + 0.02), (-0.26, arm_len, roller_off * 0.5), mat="frame_mid", parent=piv)
    pf.cyl("LegCurl / ankle_roller", 0.056, 0.54, (0.0, arm_len, roller_off), rot=(0, 90, 0), mat="pad", segs=24, bevel=0.014, parent=piv)
    return root, mover, piv


def make_hip_machine(pf, name="HipMachine", seat_z=0.52, abduction=False):
    """P2 Selectorized seated hip adduction / abduction machine with TRUE vertical-axis pivoting swing arms,
    rigidly mounted thigh pads (inner for adduction, outer for abduction), and integrated swinging footrests.
    Returns (root, mover, pivots) where pivots['L'/'R'] = (pivot_empty, footrest_local_top, pad_local_pos).
    """
    # Place weight stack neatly at rear-right (-X, +Y) so front & front-3/4 views of legs/pads/muscles are 100% clear!
    stack_loc = (-0.52, 0.72, 0.0)
    root, mover, _ = pf.weight_stack_unit(f"{name}Stack", origin=stack_loc, height=1.52, width=0.46, depth=0.34, num_plates=10)
    # Main L-chassis linking rear stack cleanly to seat column & front pivot cross-bar
    pf.box(f"{name} / chassis_rear", (0.82, 0.24, 0.045), (-0.22, 0.62, 0.025), mat="frame")
    pf.box(f"{name} / chassis_spine", (0.20, 0.92, 0.045), (0.0, 0.18, 0.025), mat="frame")
    pf.box(f"{name} / chassis_front", (0.52, 0.14, 0.045), (0.0, -0.22, 0.025), mat="frame")
    # Seat column & backrest
    pf.box(f"{name} / seat_post", (0.068, 0.068, seat_z - 0.04), (0.0, 0.08, (seat_z - 0.04) * 0.5 + 0.03), mat="frame_mid")
    pf.pad(f"{name} / seat_pad", (0.34, 0.36, 0.070), (0.0, 0.08, seat_z))
    pf.place_frame_bar(f"{name} / back_spine", (0.0, 0.32, 0.04), (0.0, 0.38, seat_z + 0.64), radius=0.028, mat="frame")
    pf.pad(f"{name} / back_pad", (0.30, 0.60, 0.070), (0.0, 0.32, seat_z + 0.36), rot=(74, 0, 0))
    # Side stability grab handles
    for sx in (-1, 1):
        pf.cyl(f"{name} / side_grip.{sx}", 0.0155, 0.24, (sx * 0.26, 0.02, seat_z - 0.02), rot=(90, 0, 0), mat="grip", segs=18)
        pf.place_frame_bar(f"{name} / grip_post.{sx}", (sx * 0.26, 0.14, seat_z - 0.02), (sx * 0.18, 0.14, seat_z - 0.14), radius=0.016, mat="frame_mid")

    # Twin vertical pivot hubs mounted directly beneath each hip joint (±0.11, 0.08, seat_z - 0.22 = 0.30)
    piv_z = seat_z - 0.22
    pf.box(f"{name} / pivot_bar", (0.38, 0.08, 0.05), (0.0, 0.08, piv_z - 0.05), mat="frame_mid")
    pivots = {}
    for side, sx in (("L", 1.0), ("R", -1.0)):
        piv_w = Vector((sx * 0.11, 0.08, piv_z))
        pf.cyl(f"{name} / pivot_hub.{side}", 0.040, 0.10, piv_w, mat="frame_mid", segs=20)
        piv = pf.empty(f"{name} / pivot.{side}", loc=piv_w)
        # Rigid swing arm parented to `piv` (rotates purely around local Z, well clear below calves!)
        # 1. Lower swing boom extending forward along local -Y (z=0.30 -> clears calves completely!)
        pf.box(f"{name} / swing_boom.{side}", (0.042, 0.36, 0.042), (0.0, -0.18, 0.0), mat="frame", parent=piv)
        # 2. Vertical thigh-pad stem + contoured cushion (inner thigh for adduction, outer thigh for abduction)
        pad_x = sx * (0.102 if abduction else -0.100)
        pf.box(f"{name} / pad_branch.{side}", (abs(pad_x) + 0.02, 0.036, 0.036), (pad_x * 0.5, -0.32, 0.0), mat="frame_mid", parent=piv)
        pf.box(f"{name} / pad_stem.{side}", (0.036, 0.036, 0.30), (pad_x, -0.32, 0.15), mat="frame_mid", parent=piv)
        pf.pad(f"{name} / thigh_pad.{side}", (0.068, 0.20, 0.16), (pad_x, -0.32, 0.32), parent=piv)
        # 3. Rigid footrest drop arm (offset behind heel at y=-0.36 then forward footplate!) -> ZERO calf overlap!
        pf.box(f"{name} / foot_drop.{side}", (0.038, 0.038, 0.18), (0.0, -0.35, -0.075), mat="frame", parent=piv)
        pf.box(f"{name} / foot_bar.{side}", (0.038, 0.12, 0.032), (0.0, -0.40, -0.15), mat="frame", parent=piv)
        pf.box(f"{name} / footrest.{side}", (0.14, 0.22, 0.026), (0.0, -0.43, -0.15), mat="rubber", bevel=0.004, parent=piv)
        footrest_local_top = Vector((0.0, -0.43, -0.137))
        pivots[side] = (piv, footrest_local_top)
    return root, mover, pivots
