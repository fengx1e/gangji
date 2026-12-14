"""Fixed-foot hinge through a low front or rear pulley."""

from batch_templates import unit
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES
from studio import frame_camera, update
from upper import lean


class Hinge(PulleyBody):
    def config(self):
        self.rear = self.params["lower_variant"] == "hip_hinge"
        if self.rear:
            self.rope_length = 0.264
            for side, s in SIDES:
                self.ankles[side].x = 0.274 * s
            self.skin_patches = ("leg.L", "leg.R")
        else:
            self.half = 0.224

    def place(self, u):
        self.p.set_pelvis((0, 0.026 + 0.237 * u, 0.851), pitch_deg=75 * u)
        reach = (self.p.upper_leg_len + self.p.lower_leg_len) * (
            0.96 if self.rear else 0.974
        )
        delta = self.joint("upperleg01", "L") - self.ankles["L"]
        self.rig.location.z += (reach**2 - delta.x**2 - delta.y**2) ** 0.5 - delta.z
        update()
        self.p.set_spine(head_pitch_deg=-12 * u)
        self.feet(self.ankles, {}, 0.981 if self.rear else 0.11)

    def outlet(self, side):
        if self.rear:
            return (0, 1.041, 0.151), (0, 1, 0)
        return (0, -1.064, 0.156), (0, -1, 0)

    def path(self, side, s, u):
        if self.rear:
            a = lean(-22 + 47 * u) + Vector((s * (0.124 - 0.226 * u), 0, 0))
            b = lean(-33 + 66 * u) + Vector((-s * (0.478 - 0.13 * u), 0, 0))
            return self.segments(side, s, a, b)
        a = unit(s * 0.232, -0.25 + 0.268 * u, -1)
        x = (
            s * self.half
            - self.joint("upperarm01", side).x
            - a.x * self.p.upper_arm_len
        ) / self.p.lower_arm_len
        b = lean(-21 + 17 * u) * (1 - x * x) ** 0.5 + Vector((x, 0, 0))
        return self.segments(side, s, a, b, unit(s, 0, 0))

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.rear:
            for side, _ in SIDES:
                for part in ("hand.", "fore."):
                    pen[part + side + " / thigh"] = 1000 * patches[part + side].overlap(
                        patches["leg." + side]
                    )

    def camera(self, scene):
        frame_camera(
            scene,
            (5.83, 2.68 if self.rear else 2.07, 1.19),
            (0, 0.51 if self.rear else -0.512, 0.868),
            4.41,
            68,
        )
