"""Lower-body patterns solved below a fixed Smith carriage plane."""

from math import pi, sin, sqrt

from bar_legs import ShoulderLoad
from bar_supports import Calf
from batch_templates import bent_leg, ramp, unit
from mathutils import Vector
from rigging import SIDES
from smith_frame import Guided
from studio import update
from variants import patch


class Rack(Guided, ShoulderLoad):
    eye = (3.82, -4.71, 1.32)

    def under_bar(self, z, pitch):
        self.p.set_pelvis((0, 0, z), pitch_deg=pitch)
        self.p.set_spine(head_pitch_deg=-0.23 * pitch)
        front = self.load == "front_rack"
        rot = self.rig.matrix_world.to_3x3().normalized()
        offset = rot @ Vector(
            (0, -0.082 if front else 0.083, 0.078 if front else 0.054)
        )
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        self.rig.location.y -= sh.y + offset.y
        update()


class Split(Rack):
    eye = (4.82, -3.55, 1.048)

    def leg_setup(self):
        self.reverse = self.params.get("step_direction") == "backward"
        self.direction = self.params.get("step_direction")
        self.elevated = self.params["foot_contact"] == "rear_on_bench"
        self.fixed["R"] = not self.reverse
        self.ankles = {
            "L": Vector((self.width, -0.171 if self.reverse else -0.267, 0.067)),
            "R": Vector(
                (
                    -self.width,
                    -0.171 if self.reverse else 0.542 if self.elevated else 0.395,
                    0.067 if self.reverse else 0.475 if self.elevated else 0.143,
                )
            ),
        }
        if self.elevated:
            self.place(0)
            z = float(patch(self, "foot.R")[:, 2].min()) - 0.0037
            self.foot_floor["R"] = z
            top = self.pf.pad(
                "Rear bench", (0.819, 0.24, 0.067), (0, 0.569, z - 0.0335)
            )
            for s in (-1, 1):
                self.pf.box(
                    "Rear pedestal",
                    (0.059, 0.064, z - 0.067),
                    (0.304 * s, 0.541, (z - 0.067) * 0.5),
                )
                self.pf.box(
                    "Rear base", (0.076, 0.363, 0.042), (0.304 * s, 0.541, 0.021)
                )
            self.extra_contacts = {"rear instep": ("foot.R", top)}
        else:
            self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        t = ramp(u / 0.46) if self.reverse else 1
        d = ramp((u - 0.34) / 0.66) if self.reverse else u
        self.ankle_targets = pos = {k: v.copy() for k, v in self.ankles.items()}
        if self.reverse:
            pos["R"].y += 0.566 * t
            pos["R"].z += 0.068 * sin(pi * t) + 0.071 * t
        initial = 0.841 - 0.05 * t if self.reverse else 0.82 if self.elevated else 0.79
        z = (
            initial
            + ((0.505 if self.elevated else 0.438 if self.reverse else 0.465) - initial)
            * d
        )
        self.under_bar(z, 10 + 3 * d if self.elevated else 3 * d)
        for side, s in SIDES:
            tilt = 0 if side == "L" else 127 if self.elevated else 29 * t
            bent_leg(self.p, side, pos[side], unit(0.065 * s, -1, 0), tilt)

    def foot_measurements(self, u, side):
        if self.reverse and side == "R":
            return self.foot_anchors[side], 0.068 * sin(pi * ramp(u / 0.46))
        return super().foot_measurements(u, side)


class Squat(Rack):
    def leg_setup(self):
        self.front = self.load == "front_rack"
        self.hinge = self.params.get("lower_variant") == "good_morning"
        for a in self.ankles.values():
            a.y = 0.093 if self.hinge else -0.079 if self.front else -0.109
        self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        if self.hinge:
            self.under_bar(0.858, 78 * u)
            v = self.joint("upperleg01") - self.ankles["L"]
            reach = (self.p.upper_leg_len + self.p.lower_leg_len) * 0.975
            self.rig.location.z += sqrt(reach**2 - v.x**2 - v.y**2) - v.z
            update()
        else:
            self.under_bar(
                (0.837 if self.front else 0.86) * (1 - u) + 0.494 * u,
                (11 if self.front else 17) * u,
            )
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit((0.09 if self.hinge else 0.39) * s, -1, 0),
                0,
                0.1 if self.hinge else 0.28,
            )


class HeelLift(Guided, Calf):
    eye = (3.63, 4.77, 1.15)

    def leg_setup(self):
        super().leg_setup()
        self.pause()

    def place(self, u):
        super().place(u)
        self.rig.location.y += 0.014 - (0.035 - 0.044 * u)
        update()
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                self.ankle_targets[side],
                unit(s * 0.11, -1, 0),
                -19 + 46 * u,
            )
