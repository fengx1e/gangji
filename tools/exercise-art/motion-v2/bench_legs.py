"""Split positions, vertical support heights and the final box touch."""

from math import pi, sin

from batch_templates import bent_leg, ramp, unit
from free_squats import FloorSquat, OneLeg, rise
from freebody import FreeBody
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Box(FreeBody):
    def setup(self):
        self.one = self.params["stance"] == "single_leg"
        if self.one:
            OneLeg.setup(self)
        else:
            FloorSquat.setup(self)
        self.place(1)
        hips = patch(self, "trunk")
        height = float(hips[hips[:, 1] > 0.181, 2].min()) - 0.0006
        self.top = self.gear.platform(height, 0.399, (0.614, 0.447), 0)
        self.pf.box(
            "Box shell",
            (0.593, 0.421, height - 0.063),
            (0, 0.399, height * 0.5 - 0.022),
            mat="frame_mid",
        )
        self.pf.box(
            "Step stripe",
            (0.604, 0.424, 0.018),
            (0, 0.399, height - 0.079),
            mat="steel",
        )

    def place(self, u):
        if self.one:
            self.p.set_pelvis(
                (0.042, 0.028 + 0.207 * u, 0.862 - 0.392 * u), pitch_deg=19 * u
            )
            self.p.set_spine(flex_x_deg=14 * u, head_pitch_deg=-16 * u)
            bent_leg(self.p, "L", self.ankles["L"], unit(0.155, -1, 0), 0, 0.029)
            a = (
                self.joint("upperleg01", "R")
                + unit(-0.086, -1, -0.627 + 0.491 * u) * 0.806
            )
            bent_leg(self.p, "R", a, unit(-0.055, -0.17, 1), -32 - 31 * u)
            self.ankle_targets = {"R": a}
        else:
            FloorSquat.place(self, u)

    def measure(self, u, p, ids, patches, pen, contact):
        if u > 0.99999:
            contact["pelvis / box"] = (
                abs(float(signed(p[ids["trunk"]], self.top).min())) * 1000
            )

    def camera(self, scene):
        frame_camera(scene, (5.881, -2.941, 1.815), (0, 0.014, 0.818), 3.953, 70)


class Split(FreeBody):
    def setup(self):
        self.raised = self.params["foot_contact"] == "rear_on_bench"
        self.posture = "forward" if self.raised else "hips"
        self.extra_contacts = {}
        if self.raised:
            self.ankles = {
                "L": Vector((0.112, -0.351, 0.068)),
                "R": Vector((-0.112, 0.326, 0.422)),
            }
            self.place(0.0)
            z = float(patch(self, "foot.R")[:, 2].min()) - 0.0005
            self.foot_floor["R"] = z
            pad = self.gear.platform(z, 0.481, (0.687, 0.254))
            self.extra_contacts["foot / pad"] = ("foot.R", pad)
        else:
            self.ankles = {
                "L": Vector((0.112, -0.091, 0.224)),
                "R": Vector((-0.112, -0.091, 0.224)),
            }
            self.fixed["R"] = False
            self.foot_floor["L"] = self.h = 0.157
            deck = self.gear.platform(self.h, -0.158, (0.649, 0.337))
            self.extra_contacts["front step"] = ("foot.L", deck)

    def place(self, u):
        if self.raised:
            self.p.set_pelvis(
                (0, -0.04 - 0.052 * u, 0.817 - 0.316 * u), pitch_deg=13 * u
            )
            self.ankle_targets = self.ankles
            bent_leg(self.p, "L", self.ankles["L"], unit(0.078, -1, 0), 0, 0.055)
            bent_leg(
                self.p, "R", self.ankles["R"], unit(-0.011, -0.489, -1), 151, 0.061
            )
        else:
            stride = ramp(u / 0.559)
            dip = ramp((u - 0.42) / 0.58)
            self.p.set_pelvis(
                (
                    0.05 * stride,
                    -0.039 + 0.167 * stride - 0.08 * dip,
                    1.012 - 0.277 * stride - 0.25 * dip,
                ),
                pitch_deg=9 * stride + 5 * dip,
            )
            self.ankle_targets = {
                "L": self.ankles["L"],
                "R": self.ankles["R"]
                + Vector(
                    (
                        0,
                        0.641 * stride,
                        -0.157 * stride + 0.118 * sin(pi * stride) + rise(33 * stride),
                    )
                ),
            }
            for side, s in SIDES:
                bent_leg(
                    self.p,
                    side,
                    self.ankle_targets[side],
                    unit(s * 0.089, -1, 0),
                    0 if s > 0 else 33 * stride,
                    0.056,
                )
        update()

    def foot_measurements(self, u, side):
        if not self.raised and side == "R":
            q = ramp(u / 0.559)
            return self.foot_anchors[side], self.h if q == 0 else 0 if q == 1 else None
        return super().foot_measurements(u, side)

    def camera(self, scene):
        frame_camera(
            scene,
            (6.214, -2.24, 1.275),
            (0, 0.061, 0.847 if self.raised else 0.918),
            4.282 if self.raised else 4.569,
            69,
        )
