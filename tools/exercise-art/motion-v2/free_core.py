"""Floor trunk flexion. Independent hip, lumbar, cervical and shoulder motion."""

from math import pi, sin

from bar_power import window
from batch_templates import bent_leg, ramp, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera


def peak():
    return tuple(window(i, 0, 26, 56, 89) for i in range(90))


class Curl(FreeBody):
    open_palm = True

    def setup(self):
        a = self.params["core_variant"]
        self.cycle = a == "bicycle_crunch"
        self.reverse = a == "reverse_crunch"
        self.mc = a == "curl_up"
        self.tuck = a == "knee_tuck"
        self.reach = a == "heel_touch"
        self.cross = self.params.get("upper_variant") == "cross_body"
        self.lift = self.reverse or self.cycle or self.tuck
        self.fixed = dict.fromkeys(self.fixed, not self.lift)
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        if self.lift:
            self.foot_floor = dict.fromkeys(self.fixed, None)
        if not self.alternating:
            self.balanced = peak()
            self.poses = (1, 8, 16) if self.mc else (1, 14, 27)
        if self.mc:
            self.balanced = tuple(window(i, 0, 15, 75, 89) for i in range(90))
        if self.cross:
            self.balanced = "circuit"
            self.poses = (1, 13, 57)
            self.correction_times = tuple(i / 32 for i in range(1, 32))
        self.ankles = {
            side: Vector(
                (
                    s * (0.181 if self.reach else 0.133),
                    -0.226 if self.reach else -0.493,
                    0.067,
                )
            )
            for side, s in SIDES
        }
        if self.mc:
            self.ankles["R"] = Vector((-0.161, -0.804, 0.06))
        if self.reverse or self.mc or self.cross:
            for side, s in SIDES:
                spread_hand(self.p, side, s)
        self.base = 0.036
        self.floor_back = True

    def phase(self, u):
        if self.cross:
            t = 2 * u % 1
            return (1 if u < 0.5 else -1) * window(t, 0.004, 0.217, 0.314, 0.513)
        return u

    def place(self, u):
        v = self.phase(u)
        t = abs(v)
        turn = -33 * v if self.alternating and not self.reach else 0
        flex = 46 * t
        lean = -90
        x = 0
        y = 0
        z = self.base
        nod = -10 + 21 * t
        if self.mc:
            z += 0.004
            flex = 9 * t
            nod = -10 + 4 * t
        if self.reverse:
            lean -= 31 * t
            flex = 33 * t
            z += 0.077 * t
            y += 0.028 * t
            nod = -10 - 3 * t
        elif self.reach:
            flex = 40
            nod = 9
        elif self.tuck:
            flex = 63 * t
        elif self.cycle:
            flex = 53 * t
        self.p.set_pelvis((x, y, z), pitch_deg=lean)
        self.p.set_spine(
            flex_x_deg=flex,
            twist_z_deg=turn,
            side_y_deg=28 * v if self.reach else 0,
            head_pitch_deg=nod,
        )
        self.ankle_targets = {}
        for side, s in SIDES:
            a = self.ankles[side]
            hip = self.joint("upperleg01", side)
            tilt = 0
            if self.mc and s < 0:
                tilt = -87
            if self.lift:
                thigh = 0
                shin = 90
                if self.cycle:
                    thigh = -25 * max(0, -s * v) + 77 * max(0, s * v)
                    shin = 96 + 9 * max(0, -s * v)
                elif self.tuck:
                    thigh = 79 - 101 * t
                    shin = 88 + 19 * t
                else:
                    thigh = -32 * t
                    shin = 90 - 17 * t
                # The thigh angles from vertical towards the feet in the lower phase.
                f = rot(thigh) @ unit(0, 0, 1)
                sh = rot(shin) @ unit(0, 0, 1)
                a = hip + f * self.p.upper_leg_len + sh * self.p.lower_leg_len
                tilt = shin - 155
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(0.032 * s, -0.05, 1), tilt, 0.046)

    def ear(self, side, s, k):
        b = self.p.pose["head"]
        m = (
            self.rig.matrix_world.to_3x3()
            @ b.matrix.to_3x3()
            @ self.p.bones["head"].matrix_local.to_3x3().inverted()
        ).normalized()
        wrist = self.joint("head") + m @ Vector((s * 0.106, -0.033, -0.047))
        pole = m @ unit(s, -0.782, -0.82)
        if not self.cross:
            self.palm(
                side, wrist, pole, m @ unit(-0.24 * s, 0.1, 1), m @ unit(-s, 0, 0), True
            )
        else:
            sh = self.joint("upperarm01", side)
            x = 0.334 * s
            start = Vector(
                (
                    x,
                    sh.y - (0.4815**2 - (x - sh.x) ** 2 - (sh.z - 0.0274) ** 2) ** 0.5,
                    0.0274,
                )
            )
            mat = flat_frame(s, 3)
            from hand_grip import _palm_frame_in_wrist_local
            from rigging import palm_rotation

            def ori(frame):
                f = frame @ unit(0, -1, 0)
                n = frame @ unit(0, 0, -1)
                return palm_rotation(
                    self.rig, side, f.cross(n) * s, f, s
                ).to_quaternion()

            f = m @ unit(-0.24 * s, 0.1, 1)
            q = palm_rotation(self.rig, side, f.cross(m @ unit(-s, 0, 0)) * s, f, s)
            b = ori(mat).slerp(q.to_quaternion(), k).to_matrix()
            start = start.lerp(Vector((s * 0.348, 0.031, 0.0274)), ramp(k / 0.304))
            wrist = start.lerp(wrist, k) + Vector((0.049 * s, 0, 0.303)) * sin(pi * k)
            pole = unit(s, 0.178, 0.315).lerp(pole, k)
            _, f, n, _ = _palm_frame_in_wrist_local(self.rig, side)
            self.palm(side, wrist, pole, b @ f, b @ n, True)

    def arms(self, u):
        t = abs(self.phase(u))
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            if self.reverse:
                m = flat_frame(s, 1)
                self.palm(
                    side,
                    (0.341 * s, 0.024, 0.0274),
                    unit(s, 0.13, 0.162),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )
            elif self.reach:
                active = max(0, -s * u)
                towards = (
                    Vector(
                        (s * (0.281 - 0.015 * active), -0.167, 0.078 + 0.024 * active)
                    )
                    - sh
                )
                self.p.pose_arm_relaxed(
                    side, sh + towards.normalized() * 0.477, unit(s, 0.019, 0.216)
                )
            elif self.mc:
                m = rot(-s * 93, "Z") @ rot(-7 - 4 * t) @ flat_frame(s, 0)
                self.palm(
                    side,
                    (s * 0.197, 0.143, 0.0274),
                    unit(s, -0.15, -0.024),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )
            elif self.tuck:
                m = rot(9 + 177 * t)
                self.p.pose_arm_relaxed(
                    side,
                    sh + m @ unit((0.099 - 0.13 * t) * s, 1, 0) * (0.476 - 0.026 * t),
                    m @ unit(0.91 * s, 0, -0.36),
                )
            elif self.cross:

                def sweep(q):
                    x = max(0, min(1, q))
                    return 0.53 * x + 0.47 * ramp(x)

                change = sweep((u - 0.258) / 0.242) - sweep((u - 0.758) / 0.242)
                self.ear(side, s, 1 - change if s == 1 else change)
            else:
                self.ear(side, s, 1)

    def measure(self, u, p, ids, patches, pen, contact):
        for side, s in SIDES:
            for side2, _ in SIDES:
                pen[f"palm.{side} / leg.{side2}"] = 1000 * patches[
                    "leg." + side2
                ].overlap(patches["hand." + side])
            if self.reach and -s * u > 0.995:
                contact["heel." + side] = 1000 * min(
                    patches["foot." + side].bvh.find_nearest(v)[3]
                    for v in p[ids["hand." + side]][::11]
                )
            if self.tuck and u > 0.995:
                contact["shin." + side] = 1000 * min(
                    patches["leg." + side].bvh.find_nearest(v)[3]
                    for v in p[ids["hand." + side]][::11]
                )
            if self.mc:
                contact["lumbar / palm." + side] = 1000 * min(
                    patches["trunk"].bvh.find_nearest(v)[3]
                    for v in p[ids["hand." + side]][::18]
                )
            if self.reach:
                pen["palm / ankle." + side] = 1000 * patches["foot." + side].overlap(
                    patches["hand." + side]
                )
        pen["palms"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])

    def camera(self, scene):
        frame_camera(
            scene,
            (2.31, -3.17, 4.28)
            if self.reach
            else (4.52, -2.81, 3.34)
            if self.alternating
            else (5.34, -1.73, 1.94),
            (0, 0.008, 0.272),
            4.64 if self.tuck else 3.94 if self.cycle else 3.97 if self.mc else 3.01,
            68,
        )
