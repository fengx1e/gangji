"""Closed-chain pressing. Hands are positioned on the measured support surface."""

from math import atan2, cos, degrees, pi, radians, sin, sqrt

from bar_power import window
from batch_templates import bent_leg, ramp, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


def push_variant(ex):
    if ex.params.get("support") == "hands_wall":
        return PushWall
    if ex.params.get("upper_variant") == "pike":
        return Pike
    return Press


class Press(FreeBody):
    open_palm = True

    def setup(self):
        p = self.params
        self.act = p.get("upper_variant")
        self.kneel = p.get("support") == "floor_knees"
        self.grip = p.get("grip_width")
        self.narrow = self.grip == "narrow"
        self.single = self.mode == "unilateral"
        self.archer = self.act == "archer"
        self.spider = self.act == "spiderman"
        self.pseudo = self.act == "pseudo_planche"
        self.tap = self.act == "shoulder_tap"
        self.plus = self.act == "plus"
        self.width = {
            "shoulder": 0.233,
            "wide": 0.311,
            "extra_wide": 0.399,
            "narrow": 0.123,
        }[self.grip]
        if self.spider or self.tap:
            self.width = 0.258
        if self.single:
            self.width = 0.119
        self.toe = 0.368 if self.kneel else 0.712
        self.sep = 0.241 if self.single else 0.134 if self.spider or self.tap else 0.072
        self.high = 0.039
        self.ankle = 0.066 if self.kneel else 0.16
        self.offset = 0.207 if self.pseudo else 0.072 if self.narrow else 0.012
        self.outward = (
            104
            if self.pseudo
            else 43
            if self.archer
            else 25
            if self.grip == "extra_wide"
            else 5
        )
        self.bottom = (
            0.196
            if self.tap
            else 0.183
            if self.kneel
            else 0.194
            if self.narrow
            else 0.199
            if self.archer
            else 0.172
        )
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.pole = (
            0.95
            if self.single
            else 0.53
            if self.narrow
            else 0.327
            if self.pseudo
            else 2.33
            if self.grip == "extra_wide"
            else 1.35
            if self.width > 0.28
            else 0.913
        )
        self.measure_span()
        if self.kneel:
            self.foot_floor = dict.fromkeys(self.fixed, None)
            self.ground_contacts = ["leg.L", "leg.R"]
        if self.plus or self.tap:
            self.balanced = "circuit"
            self.correction_times = tuple(i / 28 for i in range(1, 28)) + (
                0.105,
                0.115,
                0.605,
                0.615,
            )
            self.poses = (1, 24, 70) if self.plus else (1, 11, 34)
        if self.spider:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.skin_patches = ("leg.L", "leg.R")
        self.calibrate()

    def measure_span(self):
        p = self.p
        shoulder = p.bones["upperarm01.L"].head_local
        hip = p.bones["upperleg01.L"].head_local
        torso = shoulder - hip
        torso.x = 0
        self.rest_angle = degrees(atan2(-torso.y, torso.z))
        self.torso = torso.length
        self.span = self.torso + sqrt(
            (0.993 * (p.upper_leg_len + p.lower_leg_len)) ** 2 - (self.sep - hip.x) ** 2
        )
        if self.kneel:
            self.span = self.torso + p.upper_leg_len

    def calibrate(self):
        def surface(region):
            return float(patch(self, region)[:, 2].min())

        for _ in range(2):
            self.geometry()
            self.sample(0.0)
            self.high -= surface("hand.L")
            self.ankle -= surface("leg.L" if self.kneel else "foot.L")
        self.geometry()

    def geometry(self):
        self.start = self.high + sqrt(
            0.482**2 - (self.width - 0.206) ** 2 - self.offset**2
        )
        self.y = (
            self.toe - sqrt(self.span**2 - (self.start - self.ankle) ** 2) + self.offset
        )

    def correct_fold(self, body, pose, u, delta):
        if self.tap:
            delta *= 1.38

    def phases(self, u):
        if self.plus:
            return window(u, 0, 0.235, 0.271, 0.53), window(u, 0.53, 0.744, 0.825, 1), 0
        if self.tap:
            t = u * 2 % 1
            return (
                window(t, 0, 0.201, 0.217, 0.433),
                0,
                window(t, 0.436, 0.707, 0.719, 0.998) * (1 if u < 0.5 else -1),
            )
        return abs(u), 0, 0

    def place(self, u):
        d, extra, tap = self.phases(u)
        x = -0.049 * tap
        z = self.start + (self.bottom - self.start) * d
        if self.archer:
            # The assisting arm traces a fixed-radius arc, not a linear side shift.
            low, high = 0.0, 0.31
            for _ in range(18):
                x = (low + high) / 2
                radius = sqrt(
                    (self.span - 0.0135 * x / 0.251) ** 2 - (z - self.ankle) ** 2
                )
                dy = sqrt(radius**2 - x * x)
                span = Vector(
                    (
                        self.width + x - 0.206 * dy / radius,
                        self.toe - dy - 0.206 * x / radius - self.y,
                        z - self.high,
                    )
                )
                if span.length > 0.482:
                    high = x
                else:
                    low = x
        reach = (
            self.span - (0.023 if self.tap else 0.0135) * abs(x) / 0.251 - 0.023 * extra
        )
        y = self.toe - sqrt(reach**2 - (z - self.ankle) ** 2 - x * x)
        sh = Vector((x, y, z))
        base = Vector((0, self.toe, self.ankle))
        direction = sh - base
        pitch = degrees(atan2(-direction.y, direction.z)) - self.rest_angle
        if self.kneel:
            angle = radians(pitch + self.rest_angle + 8.87 * d)
            pitch += 8.87 * d
            sh.y = (
                self.toe
                - self.torso * sin(angle)
                - sqrt(
                    self.p.upper_leg_len**2
                    - (z - self.ankle - self.torso * cos(angle)) ** 2
                )
            )
        yaw = degrees(atan2(x, -direction.y))
        self.p.set_pelvis(
            sh - direction * (self.torso / self.span),
            pitch_deg=pitch - 6 * extra,
            yaw_deg=yaw,
        )
        self.p.set_spine(flex_x_deg=18 * extra, head_pitch_deg=-12 - 6 * extra)
        for side, s in SIDES:
            self.p.set_clavicle(side, forward_deg=29 * extra)
        self.rig.location += (
            sh - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.legs(u)

    def legs(self, u):
        self.ankle_targets = {}
        for side, s in SIDES:
            a = Vector((s * self.sep, self.toe, self.ankle))
            if self.kneel:
                h = self.joint("upperleg01", side)
                knee = Vector((h.x, self.toe, self.ankle))
                angle = radians(34 + 10 * s)
                a = (
                    knee
                    + Vector((-0.36 * s, 0.933 * cos(angle), 0.933 * sin(angle)))
                    * self.p.lower_leg_len
                )
                bent_leg(self.p, side, a, knee - h, 120 + 9 * s, 0.06)
            elif self.spider and u * s > 0:
                from static_pose import solve_two_bone_ik

                hip = self.joint("upperleg01", side)
                knee = solve_two_bone_ik(
                    hip,
                    a,
                    self.p.upper_leg_len,
                    self.p.lower_leg_len,
                    unit(0.052 * s, 0, -1),
                )
                k = ramp(abs(u))
                t = (
                    (knee - hip)
                    .normalized()
                    .rotation_difference(unit(0.806 * s, -0.451, -0.062))
                )
                from mathutils import Quaternion

                thigh = Quaternion().slerp(t, k) @ (knee - hip)
                aim = (a - knee).normalized().lerp(unit(s * 0.535, 1, 0.131), k)
                aim.z += 0.117 * sin(pi * k)
                shin = aim.normalized() * self.p.lower_leg_len
                a = hip + thigh + shin
                bent_leg(self.p, side, a, thigh, 41 + 26 * k, 0.08 + 0.55 * k)
            else:
                bent_leg(self.p, side, a, unit(0.052 * s, 0, -1), 41, 0.039)
            self.ankle_targets[side] = a

    def foot_measurements(self, u, side):
        air = self.spider and (
            (u > 1e-6 and side == "L") or (u < -1e-6 and side == "R")
        )
        return self.foot_anchors[side], None if air else self.foot_floor[side]

    def arms(self, u):
        _, _, tap = self.phases(u)
        for side, s in SIDES:
            if self.single and side == "R":
                basis = self.rig.matrix_world.to_3x3()
                self.palm(
                    side,
                    self.joint("root") + basis @ Vector((-0.092, 0.067, 0.171)),
                    basis @ unit(-1, 0.84, -0.54),
                    basis @ unit(1, -0.15, -0.63),
                    basis @ unit(0, 1, 0),
                    True,
                )
                continue
            target = Vector((s * self.width, self.y, self.high))
            flat = flat_frame(s, 81 if self.archer and side == "R" else self.outward)
            t = max(0, s * tap)
            if t:
                other = "R" if side == "L" else "L"
                point = self.joint("upperarm01", other) + Vector(
                    (0.148 * s, -0.092, -0.117)
                )
                target = target.lerp(point, t) + Vector((0, -0.036, 0.039)) * sin(
                    pi * t
                )
                flat = rot(-s * 81 * t, "Z") @ rot(s * 148 * t, "Y") @ flat
            self.palm(
                side,
                target,
                unit(
                    s * (self.pole + 0.5 * t),
                    1,
                    0.323 if self.archer else 0.045 - 2.77 * t,
                ),
                flat @ unit(0, -1, 0),
                flat @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        _, _, tap = self.phases(u)
        for side, s in SIDES:
            if self.single and side == "R":
                contact["hand behind back"] = 1000 * min(
                    patches["trunk"].bvh.find_nearest(v)[3]
                    for v in p[ids["hand.R"]][::18]
                )
                continue
            if tap * s > 1e-5:
                other = "R" if side == "L" else "L"
                pen["tapping hand." + side] = 1000 * patches["upper." + other].overlap(
                    patches["hand." + side]
                )
                if tap * s > 0.996:
                    contact["shoulder tap." + side] = 1000 * min(
                        patches["upper." + other].bvh.find_nearest(v)[3]
                        for v in p[ids["hand." + side]][::18]
                    )
                continue
            import numpy as np

            hand = p[ids["hand." + side]]
            delta = hand - np.array(self.joint("wrist", side))
            advance = delta @ np.array(
                rot(s * (81 if self.archer and side == "R" else self.outward), "Z")
                @ unit(0, -1, 0)
            )
            contact["palm." + side] = (
                abs(float(hand[(advance > 0.008) & (advance < 0.061), 2].min())) * 1000
            )
            contact["finger pads." + side] = (
                abs(float(hand[advance > 0.144, 2].min())) * 1000
            )
            if self.spider:
                for part in ("upper.", "fore."):
                    pen[part + " / knee." + side] = 1000 * patches[part + side].overlap(
                        patches["leg." + side]
                    )
        pen["hand / hand"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])

    def camera(self, scene):
        frame_camera(
            scene,
            (0.65, -5.01, 2.72) if self.archer else (4.79, -3.29, 1.92),
            (0, 0.019, 0.354),
            3.86,
            68,
        )


class PushWall(FreeBody):
    open_palm = True

    def setup(self):
        self.width = 0.252
        self.y = -0.565
        self.board = self.pf.box(
            "Press panel",
            (1.03, 0.049, 1.875),
            (0, self.y - 0.0245, 0.9375),
            mat="frame",
        )
        self.extra_contacts = {}
        for side, s in SIDES:
            spread_hand(self.p, side, s)
            self.ankles[side] = Vector((s * 0.109, 0, 0.067))
            self.extra_contacts["hands / wall." + side] = ("hand." + side, self.board)

    def place(self, u):
        delta = 0.085 + 0.257 * u
        shoulder = Vector((0, -delta, 0.067 + sqrt(1.226**2 - delta**2)))
        self.p.set_pelvis(
            (0, 0.01, 0.862), pitch_deg=degrees(atan2(delta, shoulder.z - 0.067)) - 2.55
        )
        self.p.set_spine(head_pitch_deg=-8 * u)
        self.rig.location += (
            shoulder
            - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.feet(self.ankles, {})

    def arms(self, u):
        for side, s in SIDES:
            m = rot(-90) @ flat_frame(s, 7)
            self.palm(
                side,
                (self.width * s, self.y + 0.028, 1.162),
                unit(s, 0, -1),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def camera(self, scene):
        frame_camera(scene, (5.37, 1.86, 1.01), (0, -0.25, 0.907), 4.25, 67)


class Pike(Press):
    balanced = "circuit"
    poses = (1, 26, 48)
    correction_times = tuple(i / 28 for i in range(1, 28))

    def setup(self):
        self.toe = 0.727
        self.ankle = 0.1632
        self.y = -0.5
        self.sep = 0.091
        self.high = 0.0274
        self.fixed = dict.fromkeys(self.fixed, False)
        self.width = 0.21
        self.outward = 6
        self.single = self.archer = self.kneel = self.spider = self.tap = False
        self.pole = 0.716
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.measure_span()

    def phases(self, u):
        return window(u, 0.286, 0.521, 0.549, 0.792), 0, 0

    def steps(self, u, s):
        t = (
            window(u, 0, 0.146, 0.855, 1)
            if s > 0
            else window(u, 0.074, 0.211, 0.789, 0.926)
        )
        return Vector(
            (s * self.sep, self.toe - 0.286 * t, self.ankle + 0.075 * sin(pi * t))
        )

    def place(self, u):
        d, _, _ = self.phases(u)
        up = window(u, 0.012, 0.273, 0.727, 0.988)
        a = radians(39 + 12 * d)
        b = radians(138 + 6 * d)
        leg = 0.808
        hip = Vector((0, 0.441 - leg * sin(a), self.ankle + leg * cos(a)))
        sh = hip + Vector((0, -sin(b), cos(b))) * self.torso
        flat = Vector(
            (0, self.toe - sqrt(self.span**2 - (0.505 - self.ankle) ** 2), 0.505)
        )
        shoulder = flat.lerp(sh, up)
        shoulder.z -= 0.040 * sin(pi * up)
        start = degrees(atan2(self.toe - flat.y, flat.z - self.ankle))
        self.p.set_pelvis(
            (0, 0, 0.7), pitch_deg=start + (degrees(b) - start) * up - self.rest_angle
        )
        self.p.set_spine(head_pitch_deg=-11 + 24 * up)
        self.rig.location += (
            shoulder
            - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            target = self.steps(u, s)
            self.ankle_targets[side] = target
            bent_leg(self.p, side, target, unit(0.1 * s, -up, -1), 41, 0.039)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.steps(
            u, 1 if side == "L" else -1
        ).z - self.ankle

    def camera(self, scene):
        frame_camera(scene, (5.37, -1.2, 1.54), (0, 0.012, 0.436), 3.74, 67)
