"""Scapular elevation, rear deltoid and elbow-led pulls, forearm support."""

from math import cos, pi, radians, sin

from bar_lifts import trap_bar
from bar_motion import BarRig
from bar_press import Support
from batch_templates import unit
from dumbbell_motion import SupportedWrist
from rigging import SIDES, palm_rotation
from studio import frame_camera
from upper import lean


class Shrug(BarRig):
    def setup(self):
        self.behind = self.params.get("load_position") == "behind"
        self.hex = self.params["equipment"] == "hex_bar"
        self.stand(
            19 if self.behind else 0,
            0.857,
            0.128 if self.behind else 0.022,
            0.017 if self.behind else -0.034,
        )
        self.p.set_spine(head_pitch_deg=-5 if self.behind else 5)
        self.half = 0.317 if self.hex else 0.261

    def equipment(self):
        if self.hex:
            self.bar, self.axes = trap_bar(self.gear, self.radius)
        else:
            super().equipment()

    def sample(self, u):
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=-4 + 21 * u, forward_deg=2 - 5 * u)
        a = 36 if self.behind else 0 if self.hex else -17
        return self.symmetric(
            lean(a + 4),
            lean(a - 4),
            0.37 if self.hex else 0.365 if self.behind else 0.233,
        )

    def camera(self, scene):
        frame_camera(
            scene,
            (3.71, 3.81 if self.behind else -3.98, 1.69),
            (0, 0.084 if self.behind else -0.055, 0.852),
            4.01,
            64,
        )


class Upright(BarRig):
    def setup(self):
        self.stand(0, 0.864, 0.02, -0.036)
        self.half = 0.242 if self.params["grip_width"] == "shoulder" else 0.28

    def sample(self, u):
        sh = self.joint("upperarm01")
        self.bar.location = (
            0,
            sh.y - 0.172 - (0.091 if self.half < 0.26 else 0.051) * u,
            sh.z - 0.523 + 0.478 * u,
        )
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, -0.38 - 0.43 * u, -1 + 0.51 * u),
                unit(s, -0.32, 0.15 + 0.70 * u),
            )
        return [self.bar, *self.goals.values()]

    def camera(self, scene):
        frame_camera(scene, (2.19, -5.21, 1.45), (0, -0.063, 0.866), 4.23, 66)


class Rear(BarRig):
    def setup(self):
        self.stand(77, 0.808, 0.238, 0.043)
        self.half = 0.389
        self.p.set_spine(head_pitch_deg=-16)

    def sample(self, u):
        return self.symmetric(
            lean(1 + 160 * u), lean(-14 + 12 * u - 19 * sin(pi * u)), 0.46 + 0.309 * u
        )

    def camera(self, scene):
        frame_camera(scene, (3.61, 4.01, 2.88), (0, -0.16, 0.59), 4.28, 64)


class Wrist(Support):
    thigh_support = True

    def place(self, u):
        self.close_feet = True
        self.p.set_pelvis(self.base_xyz, pitch_deg=41.5)
        self.p.set_spine(flex_x_deg=3.2)
        for side, s in SIDES:
            self.ankles[side].x = s * 0.062
            self.p.pose_leg(side, self.ankles[side], (s * 0.24, -1, 0.02), (0, -1, 0))

    def prepare(self):
        self.half = 0.155

    def sample(self, u):
        arm, fore = SupportedWrist.arm_path(self, "L", 1, u)
        end = (
            self.joint("upperarm01")
            + arm * self.p.upper_arm_len
            + fore * self.p.lower_arm_len
        )
        theta = radians(-29 + 62 * u)
        finger = unit(0, -cos(theta), sin(theta))
        palm = (
            palm_rotation(self.rig, "L", self.axis("L"), finger, 1) @ self.offsets["L"]
        )
        self.bar.location = (0, end.y + palm.y, end.z + palm.z)
        for side, s in SIDES:
            self.reach(side, self.axis(side), finger, unit(s * 0.055, -0.15, -1))
        return [self.bar, *self.goals.values()]

    def camera(self, scene):
        frame_camera(scene, (3.46, -4.1, 1.22), (0, -0.179, 0.637), 3.72, 67)
