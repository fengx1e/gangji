"""Take-off, ballistic phase and deceleration. Foot pitch pivots at the metatarsals."""

from math import cos, pi, radians, sin

from bar_power import window
from batch_templates import bent_leg, ramp, unit
from free_squats import rise
from freebody import FreeBody, rot
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera


def jump(ex):
    v = ex.params["phase_variant"]
    if v == "pogo":
        return Pogo
    if v == "jumping_jack":
        return Jack
    if ex.params["stance"] == "single_leg":
        return Hop
    return Leap


def arc(t, a, b):
    q = max(0, min(1, (t - a) / (b - a)))
    return 4 * q * (1 - q)


def pivot(angle):
    t = radians(angle)
    return -0.066 * sin(t) - 0.156 * (1 - cos(t))


class Leap(FreeBody):
    balanced = "circuit"
    poses = (1, 22, 45)

    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.action = self.params["phase_variant"]
        self.tuck = self.action == "tuck_jump"
        self.broad = self.action == "broad_jump"
        self.split = self.action == "jump_lunge"
        self.catch = self.action == "drop_jump"
        self.ticks = []
        if self.broad:
            self.ruler(1.26)
            self.poses = (1, 22, 50)
        if self.catch:
            self.poses = (1, 12, 24)
        if self.split:
            self.poses = (1, 12, 24)

    def ruler(self, travel):
        """On a tracking shot, a row of repeated distance marks shows the actual forward travel."""
        self.period = travel / 4
        self.ticks = [
            self.pf.box(
                "Distance mark",
                (0.155, 0.031, 0.003),
                (-0.329, 0, -0.0015),
                bevel=0,
                mat="steel",
            )
            for i in range(-11, 12)
        ]

    def sample(self, u):
        objects = super().sample(u)
        if self.ticks:
            dy = self.shift_y(u)
            self.rig.location.y += dy
            for a in self.foot_anchors.values():
                a.location.y += dy
        for i, o in enumerate(self.ticks):
            o.location.y = self.period * (i - 11) + self.distance(u) + self.shift_y(u)
            o.scale.x = o.scale.y = max(
                0.00001, ramp((1.26 - abs(o.location.y)) / 0.477)
            )
        return objects + self.ticks

    def shift_y(self, u):
        return 0.63 - self.distance(u) + 1.26 * ramp((u - 0.745) / 0.25)

    def distance(self, u):
        return 1.26 * ramp((u - 0.355) / 0.291)

    def phase(self, u):
        if self.catch:
            d = window(u, 0.041, 0.246, 0.708, 0.982)
            return 0.353 * d, 0, 30 * (1 - d), 167 - 197 * d, 0
        if self.split:
            t = u * 2 % 1
            d = window(t, 0, 0.224, 0.233, 0.421) + window(t, 0.615, 0.773, 0.789, 1)
            return (
                d,
                0.149 * arc(t, 0.406, 0.637),
                18 * window(t, 0.318, 0.438, 0.592, 0.685),
                0,
                0,
            )
        d = window(u, 0.011, 0.241, 0.25, 0.365) + window(u, 0.619, 0.731, 0.749, 0.981)
        h = arc(u, 0.357, 0.645)
        lift = 31 * window(u, 0.285, 0.381, 0.619, 0.695)
        start = 163 if self.action in ("vertical_jump", "broad_jump") else 8
        swing = 97 if self.tuck else 112 if self.broad else 166
        a = (
            start
            + (-43 - start) * ramp((u - 0.008) / 0.23)
            + (swing + 43) * ramp((u - 0.242) / 0.21)
        )
        a += (-24 - swing) * ramp((u - 0.499) / 0.241) + (start + 24) * ramp(
            (u - 0.758) / 0.237
        )
        tuck = window(u, 0.356, 0.49, 0.51, 0.644) if self.tuck else 0
        return d, (0.304 if self.tuck else 0.203) * h, lift, a, tuck

    def place(self, u):
        dip, h, angle, _, k = self.phase(u)
        y = pivot(angle)
        z = rise(angle)
        self.ankle_targets = {}
        if self.split:
            self.p.set_pelvis(
                (0, 0.046 + y, 0.795 - 0.32 * dip + z + h), pitch_deg=6 + 5 * dip
            )
        else:
            lean = (
                window(u, 0.452, 0.57, 0.649, 0.761)
                - window(u, 0.245, 0.35, 0.386, 0.511)
                if self.broad
                else 0
            )
            self.p.set_pelvis(
                (
                    0,
                    0.023 + y + 0.184 * dip + 0.182 * lean,
                    0.859 - 0.384 * dip + z + h + 0.014 * k - 0.041 * lean**2,
                ),
                pitch_deg=38 * dip
                + 16 * k
                + (15 * arc(u, 0.353, 0.65) - 7 * lean if self.broad else 0),
            )
        for side, s in SIDES:
            a = Vector((s * self.width, -0.033 + y, 0.067 + z + h))
            if self.split:
                if s == 1:
                    a.y -= 0.255
                else:
                    angle = 48 + 12 * dip
                    a = Vector(
                        (
                            s * self.width,
                            0.411 + pivot(angle) - pivot(48),
                            0.067 + rise(angle) + h,
                        )
                    )
            if self.broad:
                a.y -= 0.192 * arc(u, 0.41, 0.645)
                a.z += 0.169 * arc(u, 0.357, 0.645)
            if self.tuck:
                a.y -= 0.189 * k
                a.z += 0.529 * k
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(0.155 * s, -1, 0), angle, 0.09)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.phase(u)[1] + self.phase(u)[4] * 0.529 + (
            0.169 * arc(u, 0.357, 0.645) if self.broad else 0
        )

    def swing(self, side, s, a, lateral=0.249, length=0.471):
        sh = self.joint("upperarm01", side)
        m = rot(-a)
        self.p.pose_arm_relaxed(
            side, sh + m @ unit(s * lateral, 0, -1) * length, m @ unit(0.25 * s, 1, 0)
        )

    def arms(self, u):
        dip, _, _, a, k = self.phase(u)
        for side, s in SIDES:
            if self.split:
                self.swing(side, s, -s * (14 + 28 * dip) + 26, 0.34, 0.354)
            else:
                self.swing(side, s, a, 0.222 + 0.217 * k)

    def camera(self, scene):
        high = not (self.tuck or self.split)
        frame_camera(
            scene,
            (5.96, 0.775, 0.306)
            if self.split
            else (5.6, -1.38, 1.48)
            if self.broad
            else (5.6, -2.67, 1.07),
            (0, -0.027, 1.23 if high else 1.0),
            5.37 if high else 4.56,
            67,
        )


class Pogo(Leap):
    poses = (1, 6, 10)

    def phase(self, u):
        t = u * 6 % 1
        jump = arc(t, 0.187, 0.813)
        extension = window(t, 0.005, 0.28, 0.72, 0.995)
        return 1 - extension, 0.082 * jump, 11 + 17 * extension, 0, 0

    def place(self, u):
        dip, h, angle, _, _ = self.phase(u)
        self.p.set_pelvis(
            (0, 0.019 + pivot(angle), 0.861 - 0.017 * dip + h + rise(angle)),
            pitch_deg=4,
        )
        self.feet(
            {
                side: Vector(
                    (s * self.width, -0.031 + pivot(angle), 0.067 + rise(angle) + h)
                )
                for side, s in SIDES
            },
            dict.fromkeys(self.fixed, angle),
        )

    def arms(self, u):
        for side, s in SIDES:
            self.swing(side, s, 31 + 10 * self.phase(u)[0], 0.298, 0.354)

    def camera(self, scene):
        frame_camera(scene, (5.45, -2.92, 0.27), (0, -0.033, 0.941), 4.148, 67)


class Jack(Leap):
    def measure(self, u, p, ids, patches, pen, contact):
        pen["hand / hand"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])

    poses = (1, 21, 44)

    def phase(self, u):
        t = u * 2 % 1
        lift = window(t, 0.163, 0.284, 0.685, 0.832)
        return (
            window(u, 0.163, 0.352, 0.654, 0.839),
            0.102 * arc(t, 0.221, 0.798),
            19 * lift,
            195 * window(u, 0.07, 0.436, 0.564, 0.932),
            0,
        )

    def place(self, u):
        open_, h, angle, _, _ = self.phase(u)
        w = 0.056 + 0.225 * open_
        y = pivot(angle)
        z = rise(angle) + h
        self.p.set_pelvis(
            (
                0,
                0.027 + y,
                0.86
                - 0.015 * open_
                + z
                - 0.045 * window(u * 2 % 1, 0, 0.082, 0.085, 0.22)
                - 0.04 * window(u * 2 % 1, 0.797, 0.915, 0.921, 1),
            )
        )
        self.feet(
            {side: Vector((w * s, -0.032 + y, 0.067 + z)) for side, s in SIDES},
            dict.fromkeys(self.fixed, angle),
            0.109,
            0.042,
        )

    def arms(self, u):
        a = self.phase(u)[3]
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=5 * ramp((a - 77) / 95))
            sh = self.joint("upperarm01", side)
            m = rot(-s * (14 + a), "Y")
            self.p.pose_arm_relaxed(
                side,
                sh + m @ unit(0, -0.13, -1) * 0.477,
                m @ unit(0.234 * s, 0.923, -0.01),
                m @ unit(-s, 0, 0),
            )

    def camera(self, scene):
        frame_camera(scene, (0.34, -5.38, 0.69), (0, -0.035, 1.025), 4.63, 67)


class Hop(Leap):
    """Diagonal transfer, skater transfer and repeated same-side bounds."""

    poses = (1, 17, 35)

    def setup(self):
        super().setup()
        self.skate = self.params["step_direction"] == "lateral"
        self.forward = self.params["step_direction"] == "forward"
        if self.forward:
            self.ruler(1.36)
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        if self.alternating:
            self.poses = (1, 33, 59)

    def measure(self, u, p, ids, patches, pen, contact):
        for a in ("leg.L", "foot.L"):
            for b in ("leg.R", "foot.R"):
                pen[f"{a} / {b}"] = 1000 * patches[a].overlap(patches[b])

    def shift_y(self, u):
        t = 2 * u % 1
        return -0.34 + 0.68 * (ramp(t / 0.405) - ramp((t - 0.506) / 0.488))

    def distance(self, u):
        return 0.68 * (ramp((u - 0.253) / 0.244) + ramp((u - 0.753) / 0.244))

    def pattern(self, u):
        t = 2 * u % 1
        which = 1 if u < 0.5 or not self.alternating else -1
        d = window(t, 0.009, 0.234, 0.274, 0.506)
        h = (0.136 if self.skate else 0.18) * arc(t, 0.507, 0.994)
        tilt = 26 * window(t, 0.411, 0.556, 0.887, 0.998)
        swap = ramp((t - 0.51) / 0.484) if self.alternating else 0.0
        return t, d, h, tilt, which * (1 - 2 * swap)

    def shift(self, u, s):
        t, _, h, tilt, stance = self.pattern(u)
        f = (1 - s * stance) / 2
        if not self.alternating:
            f = 1 if s < 0 else 0
        width = 0.362 if self.skate else 0.211 if self.alternating else 0.047
        base = width * stance
        leg = Vector((base + s * 0.081, -0.055 + pivot(tilt), 0.067 + rise(tilt) + h))
        free = Vector(
            (
                base + s * (0.146 - 0.159 * f**3 if self.skate else 0.117),
                0.351 if self.skate else 0.209,
                0.273 + h + rise(tilt),
            )
        )
        if self.forward:
            leg.y += 0.145 * sin(2 * pi * max(0, min(1, (t - 0.507) / 0.487)))
            leg.z += 0.045 * arc(t, 0.507, 0.994)
        if not self.skate:
            knee_drive = window(t, 0.31, 0.706, 0.723, 0.998)
            free.y -= 0.405 * knee_drive
            free.z += 0.094 * knee_drive
        return leg.lerp(free, f), tilt + 22 * f, f

    def place(self, u):
        _, d, h, tilt, stance = self.pattern(u)
        width = 0.362 if self.skate else 0.211 if self.alternating else 0.047
        y = 0.016 + 0.112 * d + pivot(tilt)
        self.p.set_pelvis(
            (width * stance, y, 0.817 + rise(tilt) + h - 0.207 * d),
            pitch_deg=(17 if self.skate else 14 if self.forward else 7) + 24 * d,
        )
        self.ankle_targets = {}
        for side, s in SIDES:
            a, angle, free = self.shift(u, s)
            self.ankle_targets[side] = a
            bent_leg(
                self.p,
                side,
                a,
                unit((0.138 + (0.363 * free if self.skate else 0)) * s, -1, 0),
                angle,
                0.097,
            )

    def foot_measurements(self, u, side):
        _, _, f = self.shift(u, 1 if side == "L" else -1)
        return self.foot_anchors[side], None if f > 0.0001 else self.pattern(u)[2] + (
            0.045 * arc(u * 2 % 1, 0.507, 0.994) if self.forward else 0
        )

    def arms(self, u):
        t, _, _, _, stance = self.pattern(u)
        for side, s in SIDES:
            drive = (
                stance
                if self.alternating
                else 1 - 2 * window(t, 0.295, 0.591, 0.72, 0.985)
            )
            self.swing(side, s, 24 - drive * s * 50, 0.388, 0.341)

    def camera(self, scene):
        frame_camera(
            scene,
            (0.82, -5.63, 1.51)
            if self.skate
            else (4.42, -3.09, 1.345)
            if self.alternating
            else (5.43, -2.02, 1.31),
            (0, -0.021, 0.931),
            4.78 if self.forward and self.alternating else 4.36,
            67,
        )
