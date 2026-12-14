"""Pivoting stations with a rigid drive and two mechanical load paths."""

from math import atan2

from assemblies import RADIUS, Grip
from batch_templates import unit
from cable_rig import Run
from lever_resistance import Rocker
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES, palm_rotation
from static_pose import solve_two_bone_ik
from studio import update
from variants import patch


def machine_template(ex):
    if ex.motion in ("弯举", "三头伸展"):
        from lever_elbow import Elbow

        return Elbow
    if ex.motion in ("卧姿推举", "立式推胸", "过头推举", "臂屈伸（双杠/凳）"):
        from lever_press import Press

        return Press
    if ex.motion in ("髋铰链", "耸肩"):
        from lever_stand import Ground

        return Ground
    if ex.motion == "肩部平举":
        from lever_raise import Lateral

        return Lateral
    if ex.motion in ("夹胸/飞鸟", "反向飞鸟"):
        from lever_fly import Butterfly

        return Butterfly
    if ex.motion in ("卷腹", "背伸"):
        from lever_trunk import Roller

        return Roller
    if ex.motion == "躯干旋转":
        from lever_rotate import Turn

        return Turn
    if ex.motion == "直臂下压":
        from lever_pullover import Pullover

        return Pullover
    if ex.motion == "划船":
        from lever_rows import Row, TBar

        return TBar if ex.params["body_setup"] in ("hinge", "prone") else Row
    raise ValueError("No machine path for " + ex.motion)


def side_arc(start, end, offset):
    """Use signed offset from the chord midpoint to locate the pivot in YZ."""
    a = Vector(start)
    b = Vector(end)
    n = unit(0, -(b.z - a.z), b.y - a.y)
    center = (a + b) * 0.5 + offset * n
    a -= center
    b -= center
    return center, atan2(a.cross(b).x, a.dot(b))


class Station(PulleyBody):
    def config(self):
        self.levers = {}
        self.mounts = {}
        self.plate = self.params["resistance"] == "plate_loaded"
        self.layout = self.params.get("machine_layout")
        self.base_z = 0.535
        self.configure()

    def sit(self, u, pitch=0, lift=0, forward=0, flex=0, head=0, yaw=0):
        self.p.set_pelvis((0, 0, self.base_z), pitch_deg=pitch, yaw_deg=yaw)
        self.p.set_spine(flex_x_deg=flex, head_pitch_deg=head)
        for side, _ in SIDES:
            self.p.set_clavicle(side, lift, forward)
        self.feet({side: Vector((s * 0.161, -0.383, 0.067)) for side, s in SIDES}, {})
        update()

    def cushion(self):
        skin = patch(self, "trunk")
        self.seat_at((0, -0.018, float(skin[:, 2].min()) - 0.0012), (0.344, 0.332))
        return skin

    def rest(self, front=False, z=0.834, width=0.214, length=0.236, skin=None):
        if skin is None:
            skin = patch(self, "trunk")
        band = skin[
            (abs(skin[:, 0]) < width * 0.5) & (abs(skin[:, 2] - z) < length * 0.5)
        ]
        s = -1 if front else 1
        y = s * (float((s * band[:, 1]).max()) + 0.035)
        self.chest_pad = self.pf.pad("Torso rest", (width, 0.068, length), (0, y, z))
        post = y + s * 0.059
        self.pf.box("Rest support", (0.068, 0.061, z), (0, post, z * 0.5))
        self.pf.box(
            "Backbone", (0.071, abs(post) + 0.07, 0.054), (0, post * 0.5, 0.031)
        )
        return post

    def seat_handle(self):
        from assemblies import THICKNESS
        from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
        from rigging import wrist_goal

        pf = self.pf
        p = Vector((-0.25, -0.091, 0.535))
        target = pf.empty("Seat grip target", p)
        post = pf.cyl("Seat grip", RADIUS, 0.205, p, (90, 0, 0), "grip")
        pf.box("Seat grip riser", (0.034, 0.036, 0.186), (-0.25, 0.01, 0.449))
        pf.box("Seat grip cleat", (0.257, 0.037, 0.035), (-0.125, 0.01, 0.365))
        self.gear.grips["R"] = Grip(target, post, target)
        self.goals["R"] = wrist_goal(self.p, pf, "R", target)
        apply_anatomical_grip(self.rig, "R", RADIUS, style="pulldown")
        _, v, w, c = _palm_frame_in_wrist_local(self.rig, "R")
        self.brace = ("R", p, unit(0, 1, 0), c + 0.004 * v + w * (RADIUS + THICKNESS))

    def rocker(self, key, pivot, sweep, axis=(1, 0, 0)):
        r = Rocker(self.pf, pivot, axis, sweep, "Rocker." + key)
        self.levers[key] = r
        return r

    def hub(self, pivot):
        self.pf.cyl("Bearing", 0.059, 0.087, pivot, (0, 90, 0), "frame_mid")
        self.pf.cyl("Axle", 0.025, 0.155, pivot, (0, 90, 0), "steel")

    def link(self, r, a, b, radius=0.024, material="frame"):
        return self.pf.place_frame_bar("Drive link", a, b, radius, material, r.root)

    def effort(
        self, key, s, plate, eye, outlet, away, rad=0.152, tower=None, origin=(0, 0, 0)
    ):
        pf = self.pf
        r = self.levers[key]
        end = Vector(plate if self.plate else eye)
        self.link(r, origin, end, 0.03, "frame_mid")
        if self.plate:
            r.plate(end, s, rad)
        else:
            ring = pf.empty("Cable socket", end, parent=r.root)
            pf.sphere("Crank eye", 0.026, end, parent=r.root)
            r.track(ring)
            self.runs[key] = Run(pf, outlet, away, "Selector." + key, ring, tower)

    def handle(self, r, side, s, point, axis=(1, 0, 0), swivel=False):
        """A sleeve at the tip. The stirrup can turn on its lateral trunnion."""
        pf = self.pf
        local = Vector(point) - r.anchor
        joint = pf.empty("Wrist pivot." + side, local, parent=r.root)
        r.track(joint)
        ax = Vector(axis).normalized()
        h = pf.place_frame_bar(
            "Cable grip." + side, -ax * 0.093, ax * 0.093, RADIUS, "grip", joint
        )
        for q in [-1, 1]:
            pf.place_frame_bar(
                "End collar", ax * q * 0.084, ax * q * 0.094, 0.017, "steel", joint
            )
        self.gear.grips[side] = Grip(joint, h, r.root)
        self.mounts[side] = r, local, ax, swivel
        if swivel:
            e = Vector((0.107 * s, 0, 0))
            for q in (-1, 1):
                a = ax * 0.09 * q
                pf.place_frame_bar("Return", a, a + e, 0.012, "steel", joint)
            pf.place_frame_bar(
                "Yoke", e - ax * 0.09, e + ax * 0.09, 0.013, "frame_mid", joint
            )
            return local + e
        return local + ax * 0.085 * (s if ax.x >= 0 else -s)

    def progress(self, key, u):
        return 0.0 if self.one and key == "R" else u

    def path(self, side, s, u):
        r, local, vec, swivel = self.mounts[side]
        point = r.world(u, local)
        sh = self.joint("upperarm01", side)
        pole = self.pole(s, u)
        aim = point - sh
        for _ in range(8):
            if swivel:
                axis = unit(0, -aim.z, aim.y)
            else:
                axis = r.radial(u) @ vec
                if abs(vec.x) > 0.99:
                    axis *= s * (-1 if self.grip == "supinated" else 1)
            turn = palm_rotation(self.rig, side, axis, aim, s)
            wrist = point - turn @ self.offsets[side]
            elbow = solve_two_bone_ik(
                sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
            )
            aim = wrist - elbow
        return point, axis, turn, pole

    def locate(self, u, paths):
        active = [r.move(self.progress(key, u)) for key, r in self.levers.items()]
        for side, (_, axis, _, _) in paths.items():
            r, _, vec, swivel = self.mounts[side]
            if swivel:
                joint = self.gear.grips[side].target
                joint.rotation_mode = "QUATERNION"
                joint.rotation_quaternion = vec.rotation_difference(
                    r.radial(u).transposed() @ axis
                )
                active.append(joint)
        return active

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        self.stroke = u
        for key, r in self.levers.items():
            for plate, _ in r.marks:
                if plate.name.startswith("Bumper"):
                    m = plate.matrix_world
                    pen["bumper / floor." + key] = max(
                        0.0, -1000 * min((m @ v.co).z for v in plate.data.vertices)
                    )

    def correct_fold(self, body, pose, u, delta):
        from cable_fold import elbow_relief

        elbow_relief(self, body, pose, delta)

    def sync_errors(self):
        errors = super().sync_errors()
        errors.update(
            {
                "rocker." + key: r.error(self.progress(key, self.stroke))
                for key, r in self.levers.items()
            }
        )
        return errors


def frame_station(scene, eye, target, lens=70):
    """Project the full machine envelope and the animated body with gutter."""
    from itertools import product

    from mathutils import Vector
    from studio import frame_camera

    cam = scene.camera
    fr = scene.frame_current
    frame_camera(scene, eye, target, 5, lens)
    inv = cam.matrix_world.to_3x3().transposed()
    half = cam.data.sensor_width / (2 * lens) * 0.936
    mats = []
    for f in (1, 10, 19, 25, 32, 38, 45, 63, 79, 90):
        scene.frame_set(f)
        for o in scene.objects:
            if o.type != "MESH" or o.name == "StudioFloor" or o.hide_render:
                continue
            mat = inv @ o.matrix_world.to_3x3()
            offset = inv @ (o.matrix_world.translation - Vector(target))
            if o.get("solid"):
                pts = [
                    mat @ Vector([a * b for a, b in zip(s, o["half"])]) + offset
                    for s in product((-1, 1), repeat=3)
                ]
            else:
                # Expanded rig bounds exaggerate reach. Use actual posed vertices.
                import bpy
                import numpy as np

                mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                co = np.empty((len(mesh.vertices), 3), np.float32)
                mesh.vertices.foreach_get("co", co.ravel())
                verts = co @ np.array(mat).T + np.array(offset)
                pts = []
                for axis in [0, 1]:
                    for s in [-1, 1]:
                        pts.append(
                            verts[(s * verts[:, axis] + half * verts[:, 2]).argmax()]
                        )
            mats.extend(pts)
    bounds = [
        max(sign * v[k] + half * v[2] for v in mats) for k in (0, 1) for sign in (-1, 1)
    ]
    a, b, c, d = bounds
    center = Vector(target) + inv.transposed() @ Vector(
        ((b - a) * 0.5, (d - c) * 0.5, 0)
    )
    scene.frame_set(fr)
    frame_camera(scene, eye, center, max(a + b, c + d) * 0.5 / half, lens)


def grip_center(rig, side, wrist, turn):
    from assemblies import THICKNESS
    from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip

    apply_anatomical_grip(rig, side, RADIUS, style="pulldown")
    _, v, w, c = _palm_frame_in_wrist_local(rig, side)
    return wrist + turn @ (c + 0.004 * v + w * (RADIUS + THICKNESS))
