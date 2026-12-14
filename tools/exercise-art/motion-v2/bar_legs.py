"""Shared lower body drives, with a rigid bar constrained to the shoulder frame."""

from math import radians

import numpy as np
from assemblies import RADIUS
from balance import Stride
from bar_motion import BarRig, X
from batch_templates import Dumbbells, Lunge, SquatHinge, bent_leg, unit
from mathutils import Vector
from rigging import SIDES, lock
from studio import frame_camera, update
from variants import patch


def humerus(pose, side, angle, fore=False):
    """Distribute external rotation away from the armpit without moving either joint."""
    from mathutils import Matrix

    prefix = "lowerarm" if fore else "upperarm"
    a = pose.pose[prefix + "01." + side]
    b = pose.pose[prefix + "02." + side]
    distal = b.matrix.copy()
    mat = a.matrix.copy()
    roll = Matrix.Rotation(
        radians(angle),
        3,
        (
            pose.pose[("wrist." if fore else "lowerarm01.") + side].head - a.head
        ).normalized(),
    )
    mat = (roll @ mat.to_3x3()).to_4x4()
    mat.translation = a.head.copy()
    a.matrix = mat
    update()
    b.matrix = distal
    update()


class ShoulderLoad(BarRig):
    leg_motion = True
    shared = False
    calibrate_feet = Dumbbells.calibrate_feet

    def setup(self):
        self.foot_anchors = {}
        self.foot_floor = {s: 0.0 for s, _ in SIDES}
        self.fixed = dict.fromkeys(("L", "R"), True)
        self.ankles = {
            side: Vector((s * self.width, -0.034, 0.067)) for side, s in SIDES
        }
        self.load = self.params.get("load_position") or "back_rack"
        self.half = {"front_rack": 0.37, "back_rack": 0.416, "overhead": 0.451}.get(
            self.load, 0.253
        )
        self.leg_setup()
        self.place(0)
        for side, s in SIDES:
            if self.fixed[side]:
                a = lock(self.p, self.pf, "foot." + side)
            else:
                a = self.pf.empty("Moving foot target." + side)
                a.rotation_mode = "QUATERNION"
                a.matrix_world = (
                    self.rig.matrix_world @ self.p.pose["foot." + side].matrix
                )
                if (
                    getattr(self, "direction", None) in ("backward", "walking")
                    or self.alternating
                ):
                    c = self.p.pose["foot." + side].constraints.new("COPY_LOCATION")
                    c.target = a
                    c.owner_space = c.target_space = "WORLD"
            self.foot_anchors[side] = a

    def correct_fold(self, body, pose, u, delta):
        """Separate the deltoid crease from the chest in the clean rack pose."""
        if self.load not in ("front_rack", "neck_press"):
            return
        import bpy
        from corrective import ramp

        graph = bpy.context.evaluated_depsgraph_get()
        verts = body.data.vertices
        if not hasattr(self, "influence"):
            ids = {
                g.index
                for g in body.vertex_groups
                if g.name.startswith(("upperarm", "lowerarm"))
            }
            self.influence = np.array(
                [sum(g.weight for g in v.groups if g.group in ids) for v in verts]
            )
        co = np.empty((len(verts), 3), np.float32)
        body.evaluated_get(graph).data.vertices.foreach_get("co", co.ravel())
        local = pose.rig.matrix_world.inverted() @ body.matrix_world
        xyz = co @ np.array(local.to_3x3()).T + np.array(local.translation)
        hand = np.sign(xyz[:, 0])
        xyz[:, 0] = abs(xyz[:, 0])
        x, y, z = (xyz - np.array(pose.pose["upperarm01.L"].head)).T
        area = (
            ramp(0.075, 0.027, abs(x + 0.020))
            * ramp(0.067, 0.022, abs(y + 0.056))
            * ramp(0.066, 0.024, abs(z + 0.055))
        )
        side = np.tanh((self.influence - 0.43) * 7)
        move = hand * area * side * np.clip(0.007 - side * (x + 0.02), 0, 0.015)
        if hasattr(self, "turnover_weight"):
            t = self.turnover_weight
            area2 = (
                ramp(0.064, 0.022, abs(x + 0.021))
                * ramp(0.081, 0.029, abs(y + 0.015))
                * ramp(0.079, 0.029, abs(z + 0.097))
            )
            crease = hand * area2 * side * np.clip(0.013 - side * (x + 0.021), 0, 0.024)
            move = move * (1 - t) + crease * t
        if self.load == "neck_press":
            area = (
                ramp(0.067, 0.022, abs(x))
                * ramp(0.061, 0.021, abs(y + 0.023))
                * ramp(0.055, 0.014, abs(z + 0.084))
            )
            move = hand * area * side * np.clip(0.011 - side * x, 0, 0.019)
        axis = local.inverted().to_3x3() @ X
        body.crazyspace_eval(graph, bpy.context.scene)
        try:
            for i in np.flatnonzero(abs(move) > 0.00001):
                delta[i] += body.crazyspace_displacement_to_original(
                    vertex_index=int(i), displacement=axis * float(move[i])
                )
        finally:
            body.crazyspace_eval_clear()

    def rack(self, u):
        basis = self.rig.matrix_world.to_3x3().normalized()
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        if self.load == "overhead":
            return self.symmetric(unit(0, 0.075, 1), unit(0, -0.13, 1), 0.55)
        front = self.load == "front_rack"
        self.bar.location = sh + basis @ Vector(
            (
                0,
                -0.082 if front else 0.083,
                0.078 + getattr(self, "rack_offset", 0) if front else 0.054,
            )
        )
        for side, s in SIDES:
            finger = unit(0, -1, 0.228) if front else unit(0, -1.24, 1)
            pole = unit(1.77 * s, -1, 0.32) if front else unit(0.79 * s, -0.10, -0.36)
            self.reach(side, self.axis(side), basis @ finger, basis @ pole)
            humerus(self.p, side, (43 if front else 26) * s)
        return [self.bar, *self.goals.values()]

    def sample(self, u):
        self.place(u)
        objects = self.rack(u)
        for side, a in self.foot_anchors.items():
            if not self.fixed[side]:
                a.location = self.ankle_targets[side]
                objects.append(a)
        update()
        return objects

    def measure(self, u, p, ids, patches, pen, contact):
        if (
            self.load in ("back_rack", "front_rack")
            and self.params["equipment"] != "safety_squat_bar"
        ):
            pts = p[np.concatenate([ids[i] for i in ("trunk", "upper.L", "upper.R")])]
            r = np.linalg.norm(pts[:, 1:] - np.array(self.bar.location)[1:], axis=1)
            contact["shoulder / shaft"] = float(abs(r.min() - RADIUS) * 1000)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.foot_floor[side]

    def camera(self, scene):
        frame_camera(scene, (4.14, -3.26, 1.48), (0, -0.065, 0.849), 4.28, 66)


class BarLunge(ShoulderLoad, Lunge):
    def leg_setup(self):
        if "low_box" in self.params.get("modifiers", []):
            self.rear_lift = True
            self.front_lift = False
            self.direction = self.params.get("step_direction")
            self.ankles = {
                "L": Vector((0.112, -0.305, 0.069)),
                "R": Vector((-0.112, 0.44, 0.317)),
            }
            self.place(0)
            z = float(patch(self, "foot.R")[:, 2].min())
            self.foot_floor["R"] = z
            top = self.pf.box("Split box", (0.54, 0.385, z), (0, 0.44, z / 2))
            self.extra_contacts = {"rear support": ("foot.R", top)}
        elif (
            self.params.get("foot_contact") == "rear_on_bench"
            or self.params.get("step_direction") == "walking"
        ):
            Stride.setup(self)
        else:
            Lunge.setup(self)

    def place(self, u):
        if self.rear_lift or self.direction == "walking":
            return Stride.place(self, u)
        return Lunge.place(self, u)

    stride = Stride.stride

    def foot_measurements(self, u, side):
        if self.rear_lift or self.direction == "walking":
            return Stride.foot_measurements(self, u, side)
        return Lunge.foot_measurements(self, u, side)

    def camera(self, scene):
        frame_camera(
            scene,
            (5.15, -1.51, 1.1),
            (
                0,
                0.258
                if self.direction == "backward"
                else -0.272
                if self.direction == "forward"
                else 0.01,
                0.85,
            ),
            4.32,
            65,
        )


class BarSquat(ShoulderLoad):
    def place(self, u):
        if self.load != "overhead":
            return SquatHinge.place(self, u)
        self.p.set_pelvis((0, 0.03 + 0.181 * u, 0.856 - 0.456 * u), pitch_deg=17 * u)
        self.p.set_spine(flex_x_deg=12 * u, head_pitch_deg=-16 * u)
        for side, s in SIDES:
            bent_leg(self.p, side, self.ankles[side], unit(0.67 * s, -1, 0), 0, 0.38)

    def leg_setup(self):
        self.action = "squat" if self.ex.motion != "髋铰链" else "rdl"
        self.kickstand = False
        self.root_z = 0.866
        self.heel = self.params.get("foot_contact") == "heel_block"
        if self.heel:
            for side, s in SIDES:
                a = self.ankles[side]
                self.pf.cyl(
                    "Heel plate." + side,
                    0.106,
                    0.033,
                    (a.x, a.y + 0.06, 0.0165),
                    mat="plate",
                )
        self.calibrate_feet(lambda: self.place(0))
        if self.action == "squat":
            for a in self.ankles.values():
                a.z += 0.005

    def camera(self, scene):
        if self.load == "overhead":
            return frame_camera(scene, (5.33, -2.24, 0.51), (0, 0, 1.04), 4.93, 67)
        return super().camera(scene)
