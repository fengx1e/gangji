"""Shared lower body drives, with a rigid bar constrained to the shoulder frame."""

from math import radians

import numpy as np
from assemblies import RADIUS
from balance import Stride
from bar_motion import BarRig
from batch_templates import Dumbbells, Lunge, SquatHinge, unit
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
        self.half = {"front_rack": 0.357, "back_rack": 0.416, "overhead": 0.451}.get(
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
                if getattr(self, "direction", None) == "backward" or self.alternating:
                    c = self.p.pose["foot." + side].constraints.new("COPY_LOCATION")
                    c.target = a
                    c.owner_space = c.target_space = "WORLD"
            self.foot_anchors[side] = a

    def rack(self, u):
        basis = self.rig.matrix_world.to_3x3().normalized()
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        if self.load == "overhead":
            return self.symmetric(unit(0, 0.04, 1), unit(0, -0.10, 1), 0.556)
        front = self.load == "front_rack"
        self.bar.location = sh + basis @ Vector(
            (0, -0.082 if front else 0.083, 0.078 if front else 0.054)
        )
        for side, s in SIDES:
            finger = unit(0, -1, 0.185) if front else unit(0, -1.24, 1)
            pole = unit(1.16 * s, -1, 0.05) if front else unit(0.79 * s, -0.10, -0.36)
            self.reach(side, self.axis(side), basis @ finger, basis @ pole)
            humerus(self.p, side, (57 if front else 26) * s)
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
    place = SquatHinge.place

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
            return SquatHinge.camera(self, scene)
        return super().camera(scene)
