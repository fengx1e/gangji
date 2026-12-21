"""Side-supported pelvis, side plank and unilateral hip actions."""

from math import asin, cos, degrees, radians, sin

from bar_power import window
from batch_templates import bent_leg, unit
from free_core import peak
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


def tilt_sole(t, side, m):
    b = t.p.pose["foot." + side]
    w = t.rig.matrix_world @ b.matrix
    roll = (m @ w.to_3x3()).to_4x4()
    roll.translation = w.translation
    b.matrix = t.rig.matrix_world.inverted() @ roll
    update()


class Lateral(FreeBody):
    open_palm = True
    balanced = peak()
    poses = (1, 14, 27)

    def setup(self):
        self.plank = self.params["body_setup"] == "side_plank"
        self.hold = self.params.get("cycle") == "hold"
        self.clam = self.params.get("lower_variant") == "clam"
        self.inner = self.params.get("hip_direction") == "adduction"
        self.direction = (
            -1
            if self.inner or self.hold and getattr(self, "working_arm", "L") == "L"
            else 1
        )
        self.below = "R" if self.direction == 1 else "L"
        self.above = "L" if self.direction == 1 else "R"
        self.skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        if self.hold:
            self.balanced = tuple(window(i, 0, 20, 68, 89) for i in range(90))
        self.ground_contacts = []
        self.heel = 0.047
        self.h = 0.195
        self.pad = 0.029
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.place(0)
        self.heel += 0.0007 - float(patch(self, "foot." + self.below)[:, 2].min())
        self.foot_floor[self.above if self.inner else self.below] = 0.0

    def torso(self, u):
        d = self.direction
        self.p.set_pelvis((0, 0, self.h), pitch_deg=-90, roll_deg=-d * 90)
        if self.plank:
            q = u if self.hold else 1
            a = 28 - 12 * q
            target = Vector((0, 0, 0.267 + 0.093 * q))
            self.rig.matrix_world = (rot(a) @ self.rig.matrix_world.to_3x3()).to_4x4()
            self.rig.location = (
                target
                - self.rig.matrix_world.to_3x3() @ self.p.bones["root"].head_local
            )
            update()
            self.p.set_spine()
        else:
            self.p.set_spine(
                side_y_deg=(-17.1 if self.inner or self.clam else -20.3) * d,
                head_pitch_deg=3,
                twist_z_deg=-30 if self.direction == 1 and not self.clam else 0,
                head_yaw_deg=18 if self.direction == 1 and not self.clam else 0,
            )

    def place(self, u):
        d = self.direction
        self.torso(u)
        self.ankle_targets = {}
        for side, s in SIDES:
            high = s == d
            hip = self.joint("upperleg01", side)
            y = -0.787
            z = self.heel + (
                (0.069 if self.clam else 0.092 if not self.plank else 0.099)
                if high
                else 0
            )
            pole = unit(-d, 0, 0.45 if high else 0.054)
            roll = rot(-90 * d, "Y")
            tilt = -83
            a = Vector((-0.044 * d, y, z))
            if self.clam:
                a = Vector((-0.042 * d, -0.564, z))
                pole = unit(-d, 0.015, 0.064 + (0.117 + 1.12 * u if high else 0))
                tilt = -45
            elif self.inner and high:
                a = Vector((0.358, -0.412, 0.067))
                tilt = 0
                roll = rot(0)
                pole = unit(1, -0.18, 0.68)
            else:
                if self.plank:
                    a.y = -0.738
                if self.hold and high:
                    a = Vector((-0.046 * d, -0.744, self.heel + 0.073))
                    pole = unit(-0.85 * d, 0, 0.63)
                if s > 0 and not self.hold:
                    span = 0.806
                    angle = asin((z - hip.z) / span) + radians(
                        (16 if self.inner else 44) * u
                    )
                    a = hip + Vector((0, -cos(angle), sin(angle))) * span
                    roll = rot(-degrees(angle)) @ roll
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, pole, tilt, 0.025)
            tilt_sole(self, side, roll)

    def arms(self, u):
        d = self.direction
        if self.plank:
            m = rot(-90 * d, "Z") @ flat_frame(-d, 0)
            self.palm(
                self.below,
                (-0.312 * d, 0.465 if self.hold else 0.431, self.pad),
                unit(-0.027 * d, -0.03, -1),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )
        else:
            sh = self.joint("upperarm01", self.below)
            wrist = (
                Vector((0.048 * d, 0.631, 0.245))
                if self.inner or self.clam
                else Vector((-0.162, 0.657, 0.205))
            )
            from static_pose import solve_two_bone_ik

            low, high = -3.2, 3.2
            for _ in range(18):
                z = 0.5 * (low + high)
                pole = unit((-0.127 if self.inner or self.clam else -0.189) * d, 1, z)
                elbow = solve_two_bone_ik(
                    sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
                )
                if elbow.z < 0.056:
                    low = z
                else:
                    high = z
            self.palm(
                self.below,
                wrist,
                pole,
                unit(-d, -0.119, 0.197)
                if self.inner or self.clam
                else unit(0.723, -0.706, 0.165),
                unit(0.05, 0, 1),
                True,
            )
        if self.clam or self.plank or self.inner:
            self.loose(self.above, d, "hips")
        else:
            m = flat_frame(d, 15)
            self.palm(
                self.above,
                (-0.33 * d, 0.298, 0.0274),
                unit(-d, 0.796, 0.168),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.plank:
            if self.hold:
                contact["forearm transverse"] = 1000 * abs(
                    self.joint("wrist", self.below).y
                    - self.joint("lowerarm01", self.below).y
                )
            contact["elbow support"] = 1000 * abs(
                float(p[ids["fore." + self.below], 2].min())
            )
        else:
            contact["head support"] = 1000 * min(
                patches["head"].bvh.find_nearest(v)[3]
                for v in p[ids["hand." + self.below]][::22]
            )
        for part in ("leg", "foot"):
            a = part + ".L"
            b = part + ".R"
            pen[part + "s"] = 1000 * patches[a].overlap(patches[b])
        if self.hold or self.clam or (u < 0.003 and not self.inner and not self.hold):
            contact["feet together"] = 1000 * min(
                patches["foot.R"].bvh.find_nearest(v)[3] for v in p[ids["foot.L"]][::14]
            )

    def camera(self, scene):
        frame_camera(
            scene, (-5.61 * self.direction, 1.43, 1.8), (0.0, 0, 0.357), 4.24, 68
        )
