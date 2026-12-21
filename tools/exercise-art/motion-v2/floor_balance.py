"""Hip abduction and quadruped supports with measured knee/palm contacts."""

from math import asin, cos, degrees, radians, sin

from bar_power import window
from batch_templates import bent_leg, ramp, unit
from free_core import peak
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


def hips(ex):
    if ex.params["body_setup"] == "standing":
        return Upright
    if ex.params["body_setup"] == "quadruped":
        return Quad
    from lateral_floor import Lateral

    return Lateral


def supports(ex):
    action = ex.params["core_variant"]
    if action == "bear_plank":
        return Quad
    if action == "side_plank":
        from lateral_floor import Lateral

        return Lateral
    if action == "reverse_plank":
        from hold_floor import Reverse

        return Reverse
    from hold_floor import High, Low

    return High if ex.params["hold_position"] == "lockout" else Low


def turns(ex):
    if ex.params["body_setup"] == "quadruped":
        return Quad
    from floor_sit import Twist, Wiper

    return Twist if ex.params["core_variant"] == "russian_twist" else Wiper


class Upright(FreeBody):
    balanced = peak()
    poses = (1, 14, 27)

    def setup(self):
        self.posture = "hips"
        self.fixed["L"] = False
        self.foot_floor["L"] = None
        self.ankles["R"] = Vector((-0.061, -0.033, 0.067))

    def place(self, u):
        weight = ramp(u / 0.205)
        self.p.set_pelvis((-0.054 * weight, 0.019, 0.871 - 0.005 * weight), pitch_deg=3)
        a = Vector((0.061, -0.033, 0.067))
        hip = self.joint("upperleg01", "L")
        angle = radians(44 * max(0, u - 0.164) / 0.836)
        a = a.lerp(hip + unit(0, 0, -1) * 0.802, weight)
        a.x += 0.802 * sin(angle)
        a.z += 0.802 * (1 - cos(angle))
        self.feet({"L": a, "R": self.ankles["R"]}, {}, 0.12, 0.03)
        bone = self.p.pose["foot.L"]
        m = self.rig.matrix_world @ bone.matrix
        out = (rot(-degrees(angle), "Y") @ m.to_3x3()).to_4x4()
        out.translation = m.translation
        bone.matrix = self.rig.matrix_world.inverted() @ out
        update()

    def camera(self, scene):
        frame_camera(scene, (1.327, 4.63, 1.22), (0.102, 0, 0.844), 3.98, 68)


class Quad(FreeBody):
    open_palm = True
    balanced = peak()
    poses = (1, 14, 27)

    def setup(self):
        self.fire = self.params.get("hip_direction") == "abduction"
        self.bear = self.params.get("core_variant") == "bear_plank"
        self.bird = self.params.get("core_variant") == "bird_dog"
        # The unilateral highlight includes the extending glute. The forward
        # arm is contralateral to that leg, not the ipsilateral support arm.
        self.reach_side = getattr(self, "working_arm", "R") if self.bird else "L"
        self.support_side = "R" if self.reach_side == "L" else "L"
        self.turn = self.params.get("core_variant") == "rotation"
        self.turn_side = self.bird or self.turn
        self.still = self.bear or self.turn
        if self.bear:
            self.balanced = tuple(window(i, 0, 18, 70, 89) for i in range(90))
            self.poses = (1, 10, 20)
        elif self.turn:
            self.balanced = True
            self.poses = (1, 19, 38)
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.ground_contacts = ["hand." + self.support_side]
        if not self.turn_side:
            self.ground_contacts.append("hand.L")
        if not self.bear:
            if self.turn:
                self.ground_contacts += ["leg.L", "leg.R"]
            else:
                self.ground_contacts.append(
                    "leg." + self.reach_side if self.bird else "leg.R"
                )
        self.z = 0.502
        self.pitch = 81
        self.toe = 0.1632 if self.bear else 0.091
        self.y = -0.429
        self.place(0)
        self.z += 0.001 - float(patch(self, "leg.R")[:, 2].min())
        self.place(0)
        self.toe += 0.0006 - float(patch(self, "foot.R")[:, 2].min())
        self.place(0)
        self.y = self.joint("upperarm01", "R").y
        self.skin_patches = ("leg.L", "leg.R")

    def dimensions(self, u):
        return 0.037 * u if self.bear else 0

    def place(self, u):
        lift = self.dimensions(u)
        twist = (-17 + 65 * u) if self.turn else 0
        pitch = self.pitch + lift * 129 + (twist * 0.39 if self.turn else 0)
        self.p.set_pelvis((0, 0.055, self.z + lift), pitch_deg=pitch)
        self.p.set_spine(
            twist_z_deg=twist, head_pitch_deg=-5, head_yaw_deg=twist * 0.36
        )
        for _ in range(2):
            sh = self.joint("upperarm01", "R")
            desired = (
                0.0274 + (0.48**2 - (sh.x + 0.223) ** 2 - (sh.y - self.y) ** 2) ** 0.5
            )
            pitch += 128 * (sh.z - desired)
            self.p.set_pelvis((0, 0.055, self.z + lift), pitch_deg=pitch)
        self.ankle_targets = {}
        for side, s in SIDES:
            move = not self.still and (side != self.reach_side if self.bird else s > 0)
            t = u if move else 0
            hip = self.joint("upperleg01", side)
            hi = self.z + lift - 0.0486 - self.p.upper_leg_len
            phi = asin((self.toe - hi) / self.p.lower_leg_len)
            angle = 176 - degrees(phi) if not self.bear else 41
            if self.fire:
                m = rot(-77 * t, "Y")
                thigh = m @ unit(0, 0, -1)
                shin = m @ unit(0, cos(phi), sin(phi))
            else:
                m = rot((84.8 if self.bird else 89) * t)
                thigh = m @ unit(0, 0, -1)
                shin = rot(degrees(phi) + (6.1 if self.bird else 83) * t) @ unit(
                    0, 1, 0
                )
                angle += (-90 if self.bird else 9) * t
            a = hip + self.p.upper_leg_len * thigh + self.p.lower_leg_len * shin
            if self.bear:
                a = Vector((s * 0.103, 0.46, self.toe))
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, thigh, angle, 0.046)
            if self.fire and move:
                b = self.p.pose["foot." + side]
                w = self.rig.matrix_world @ b.matrix
                roll = (m @ w.to_3x3()).to_4x4()
                roll.translation = w.translation
                b.matrix = self.rig.matrix_world.inverted() @ roll
                update()

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 2)
            start = Vector((s * 0.223, self.y, 0.0274))
            if self.turn and side == "L":
                b = self.p.pose["head"]
                base = (
                    self.rig.matrix_world.to_3x3()
                    @ b.matrix.to_3x3()
                    @ self.p.bones["head"].matrix_local.to_3x3().inverted()
                ).normalized()
                self.palm(
                    side,
                    self.joint("head") + base @ Vector((0.105, 0.027, 0.043)),
                    unit(0.814, 0.28, -1 + 2.31 * u),
                    base @ unit(-0.684, 0.407, 0.66),
                    base @ unit(-1, -0.61, -0.17),
                    True,
                )
                continue
            if self.bird and side == self.reach_side:
                sh = self.joint("upperarm01", side)
                start = sh + rot(-89 * u) @ (start - sh)
                m = rot(7 * u) @ m
            self.palm(
                side,
                start,
                unit(
                    s * 0.82,
                    1,
                    -0.395 * u if self.bird and side == self.reach_side else 0,
                ),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        pen["legs"] = 1000 * patches["leg.L"].overlap(patches["leg.R"])
        if self.bird:
            leg = self.support_side
            contact["diagonal support"] = max(
                abs(float(p[ids["hand." + leg], 2].min())) * 1000,
                abs(float(p[ids["leg." + self.reach_side], 2].min())) * 1000,
            )
            if u > 0.999:
                contact["ankle / hip level." + leg] = 1000 * abs(
                    self.joint("foot", leg).z - self.joint("upperleg01", leg).z
                )
                contact["wrist / shoulder level." + self.reach_side] = 1000 * abs(
                    self.joint("wrist", self.reach_side).z
                    - self.joint("upperarm01", self.reach_side).z
                )
        if self.turn:
            contact["hand / rear of head"] = 1000 * min(
                patches["head"].bvh.find_nearest(v)[3] for v in p[ids["hand.L"]][::14]
            )
        if self.bear:
            for side, _ in SIDES:
                gap = p[ids["leg." + side], 2].min()
                contact["knee height." + side] = (
                    abs(float(gap) - self.dimensions(u)) * 1000
                )

    def camera(self, scene):
        frame_camera(
            scene,
            (1.59, 5.23, 2.86)
            if self.fire
            else (5.14, -2.09, 2.21)
            if self.turn
            else (5.75, -0.38, 0.762)
            if self.bear
            else (5.07, 1.64, 1.817),
            (0, 0, 0.416),
            4.92 if self.bird else 3.77 if not self.bear else 3.22,
            68,
        )
