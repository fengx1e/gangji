"""Rope held beside the head. The trunk drives the loaded flexion."""

from math import cos, pi

from batch_templates import unit
from cable_rows import CableRow
from freebody import rot
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES
from studio import frame_camera, update


class CableCrunch(PulleyBody):
    def config(self):
        self.kneel = self.params["body_setup"] == "kneeling"
        self.foots = self.high = self.bent = False
        self.rope_side = 1 if self.kneel else -1
        self.rope_length = 0.276
        if self.kneel:
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((i - 1) / 24, 1, (89 - i) / 34)))
                for i in range(1, 91)
            )
            self.poses = (1, 13, 35)
            CableRow.knee_setup(self)

    def place(self, u):
        if self.kneel:
            CableRow.place(self, 0.0)
            pitch = 0
        else:
            pitch = 5 + 19 * u
            self.p.set_pelvis((0, 0.051 + 0.073 * u, 0.818), pitch_deg=pitch)
            self.feet(self.ankles, {})
        flex = 10 + 64 * u if self.kneel else 4 + 43 * u
        self.p.set_spine(flex_x_deg=flex, head_pitch_deg=7 + 8 * u)
        self.basis = rot(flex + pitch)
        for side, s in SIDES:
            self.p.set_clavicle(side, 1, 6)
        update()

    def outlet(self, side):
        if self.kneel:
            return (0, -1.139, 1.744), (0, -1, 0)
        return (0, 0.768, 1.888), (0, 1, 0)

    def path(self, side, s, u):
        head = self.joint("head")
        sh = self.joint("upperarm01", side)
        wrist = head + self.basis @ Vector(
            (
                s * 0.159,
                -0.199 if self.kneel else -0.045,
                -0.015 if self.kneel else 0.036,
            )
        )
        pole = self.basis @ unit(s * 0.212, -0.912, -0.88)
        from static_pose import solve_two_bone_ik

        elbow = solve_two_bone_ik(
            sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
        )
        fore = (wrist - elbow).normalized()
        return self.hand_pose(side, s, wrist, pole, fore)

    def camera(self, scene):
        frame_camera(
            scene,
            (5.442, 2.662 if self.kneel else -2.8, 1.408),
            (0, -0.45 if self.kneel else 0.159, 0.847 if self.kneel else 0.966),
            4.679,
            68,
        )
