"""Side plank with inner ankle or knee on a fixed bench."""

from math import cos, degrees, sin, sqrt

from batch_templates import bent_leg, unit
from freebody import rot, spread_hand
from lateral_floor import Lateral, tilt_sole
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update


class Adduct(Lateral):
    def setup(self):
        self.plank = True
        self.clam = False
        self.inner = False
        self.hold = False
        self.direction = 1
        self.below = "R"
        self.above = "L"
        self.knee = self.params["support"] == "bench_knee"
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.pad = 0.028
        self.start = 0.162
        self.top = 0.4
        self.span = self.p.upper_leg_len if self.knee else 0.808
        self.y = -self.span + 0.01
        self.contact_h = self.top + (0.071 if self.knee else 0.045)
        self.support = self.pf.pad(
            "Adductor rest",
            (1.202, 0.163, 0.044),
            (0, self.y - 0.055 if self.knee else self.y + 0.01, self.top - 0.022),
        )
        for s in (-1, 1):
            x = s * 0.553
            self.pf.box(
                "Leg",
                (0.061, 0.12, self.top - 0.044),
                (
                    x,
                    self.y - 0.055 if self.knee else self.y + 0.01,
                    (self.top - 0.044) / 2,
                ),
            )
            self.pf.box(
                "Bench foot",
                (0.074, 0.365, 0.027),
                (x, self.y - 0.055 if self.knee else self.y + 0.01, 0.0135),
            )
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.extra_contacts = {
            "inside knee" if self.knee else "inside ankle": (
                "leg.L" if self.knee else "foot.L",
                self.support,
            )
        }

    def place(self, u):
        self.contact_h = 0.49 - 0.043 * u + 0.026 * (1 - u) ** 7 if self.knee else 0.441
        h = self.start + (0.476 - self.start) * u
        # Rotate the shoulder section around a fixed forearm while fitting
        # the length of the supported leg between pelvis and pad.
        alpha = 0.23 * (1 - u)
        self.p.set_pelvis((0, 0, h), pitch_deg=-90, roll_deg=-90)
        base = self.rig.matrix_world.to_3x3()
        self.p.set_spine(head_pitch_deg=3, side_y_deg=-37 * (1 - u))
        for _ in range(4):
            dz = self.contact_h - h - 0.1032 * cos(alpha)
            y = self.y + sqrt(self.span**2 - dz**2) + 0.1032 * sin(alpha)
            m = rot(degrees(alpha)) @ base
            self.rig.matrix_world = m.to_4x4()
            self.rig.location = Vector((0, y, h)) - m @ self.p.bones["root"].head_local
            update()
            sh = self.joint("upperarm01", "R")
            wanted = (
                0.053
                + 0.006 * sin(3.14159 * u)
                + sqrt(max(0.01, self.p.upper_arm_len**2 - (sh.y - 0.431) ** 2))
            )
            alpha += (wanted - sh.z) / 0.463
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            if s > 0:
                a = Vector((hip.x, self.y, self.contact_h))
                if self.knee:
                    a += Vector((self.p.lower_leg_len, 0, 0))
            else:
                z = 0.088 + (0.139 if self.knee else 0.212) * u
                if self.knee:
                    a = Vector(
                        (
                            hip.x + self.p.lower_leg_len - 0.058 * u,
                            hip.y - sqrt(self.p.upper_leg_len**2 - (z - hip.z) ** 2),
                            z,
                        )
                    )
                else:
                    a = hip + Vector((0, -sqrt(0.805**2 - (z - hip.z) ** 2), z - hip.z))
            self.ankle_targets[side] = a
            pole = (
                (a - hip - Vector((self.p.lower_leg_len, 0, 0))).normalized()
                if self.knee
                else unit(-1, 0, 0.01)
            )
            bent_leg(self.p, side, a, pole, 2 if self.knee else -84, 0)
            tilt_sole(self, side, rot(-90, "Y"))

    def arms(self, u):
        from freebody import flat_frame

        m = rot(-90, "Z") @ flat_frame(-1, 0)
        self.palm(
            "R",
            (-0.312, 0.466, self.pad),
            unit(-0.027, -0.03, -1),
            m @ unit(0, -1, 0),
            m @ unit(0, 0, -1),
            True,
        )
        m = self.rig.matrix_world.to_3x3()
        self.palm(
            "L",
            self.joint("upperleg01", "L")
            + m @ Vector((0.099 + 0.029 * (1 - u), -0.013, 0.12)),
            m @ unit(0.833, 1, -0.094),
            m @ unit(-0.31, -0.76, -1),
            m @ unit(-1, 0.24, 0),
        )

    def measure(self, u, p, ids, patches, pen, contact):
        contact["elbow support"] = 1000 * abs(float(p[ids["fore.R"], 2].min()))
        for part in ("leg", "foot"):
            pen[part + "s"] = 1000 * patches[part + ".L"].overlap(patches[part + ".R"])

    def camera(self, scene):
        frame_camera(
            scene,
            (-5.541, 1.442, 1.647),
            (0, 0.024, 0.313),
            4.253 if not self.knee else 3.973,
            68,
        )
