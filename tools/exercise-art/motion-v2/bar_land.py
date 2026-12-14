"""Ground swivel. The same arc constrains single-arm, double-arm and squat grips."""

from math import asin, radians

from assemblies import RADIUS, Grip
from bar_motion import BarRig, Z
from batch_templates import bent_leg, unit
from mathutils import Matrix, Vector
from rigging import SIDES, lock
from studio import frame_camera


class Landmine(BarRig):
    length = 1.96

    def setup(self):
        self.press = self.ex.motion == "过头推举"
        self.both = self.params["limb_mode"] != "unilateral"
        self.place(0)
        self.cup = self.both and self.press
        self.anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }
        self.pivot = Vector(
            (
                0 if self.both else 0.226,
                (-1.938 if not self.both else -2.019) if self.press else -2.046,
                0.084,
            )
        )
        if not self.both:
            sh = self.joint("upperarm01", "R")
            self.p.pose_arm_relaxed(
                "R", sh + Vector((-0.123, 0.036, -0.447)), (-0.31, 0.94, 0.04)
            )

    def equipment(self):
        pf = self.pf
        pf.box("Swivel base", (0.269, 0.241, 0.06), self.pivot - Z * 0.054)
        pf.sphere("Ball joint", 0.059, self.pivot, mat="steel")
        self.bar = b = pf.empty("Landmine", self.pivot)
        b.rotation_mode = "QUATERNION"
        pf.cyl("Bar shaft", RADIUS, 1.837, (0, 0, 0.9185), parent=b)
        pf.cyl("Bar plate", 0.131, 0.051, (0, 0, 1.716), parent=b, mat="plate", segs=40)
        pf.cyl("Bar collar", 0.036, 0.033, (0, 0, 1.766), parent=b, mat="accent")
        grip = pf.cyl(
            "Bar end",
            RADIUS,
            0.227 if self.cup else 0.248,
            (0, 0, 1.935 if self.cup else 1.947),
            parent=b,
            mat="grip",
            bevel=0,
        )
        for side, s in SIDES:
            if not self.both and side == "R":
                continue
            target = pf.empty(
                "Grip." + side,
                (
                    0,
                    0,
                    self.length
                    + (s * 0.0406 if self.cup else s * 0.055 if self.both else 0),
                ),
                parent=b,
            )
            self.gear.grips[side] = Grip(target, grip, b)

    def place(self, u):
        self.p.set_pelvis(
            (0, 0.035, 0.848), pitch_deg=11
        ) if self.press else self.p.set_pelvis(
            (0, 0.027 + 0.202 * u, 0.856 - 0.368 * u), pitch_deg=15 * u
        )
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                Vector((self.width * s, -0.023, 0.067)),
                unit(0.38 * s, -1, 0),
                0,
                0.23,
            )

    def foot_measurements(self, u, side):
        return self.anchors[side], 0

    def sample(self, u):
        if not self.press:
            self.place(u)
        z = (
            (1.214 + 0.2172 * u if self.both else 1.255 + 0.256 * u)
            if self.press
            else 1.214 - 0.391 * u
        )
        if self.both and self.press:
            for side, s in SIDES:
                self.p.set_clavicle(
                    side, lift_deg=4 * u, forward_deg=(7 if s > 0 else 20) * u
                )
        angle = asin((z - self.pivot.z) / self.length)
        self.bar.rotation_quaternion = Matrix.Rotation(
            angle - radians(90), 3, "X"
        ).to_quaternion()
        if self.both and self.press:
            self.bar.rotation_quaternion = (
                Matrix.Rotation(0.027 * u, 3, "Z").to_quaternion()
                @ self.bar.rotation_quaternion
            )
        axis = self.bar.rotation_quaternion @ Z
        for side, s in SIDES:
            if side not in self.gear.grips:
                continue
            self.reach(
                side,
                -axis,
                unit(-0.97 * s if self.both else -0.2, -0.76, 0.54),
                unit(
                    (
                        1.12 - 0.47 * u
                        if self.press and self.both
                        else 1.12
                        if self.both
                        else 0.41
                    )
                    * s,
                    0.09,
                    -1,
                ),
            )
            if self.press and self.both:
                from bar_legs import humerus

                humerus(self.p, side, -s * 29 * u)
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        contact["bar / pivot"] = (self.bar.location - self.pivot).length * 1000
        pen["hand.L / hand.R"] = patches["hand.L"].overlap(patches["hand.R"]) * 1000

    def camera(self, scene):
        if self.both and self.press:
            return frame_camera(
                scene, (5.55, -2.61, 1.15), (0, -0.924, 0.826), 5.02, 66
            )
        frame_camera(scene, (4.38, -4.1, 1.62), (0, -0.922, 0.835), 4.86, 65)
