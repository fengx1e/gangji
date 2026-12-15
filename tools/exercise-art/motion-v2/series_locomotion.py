"""Tracked walking, running, ground locomotion and cyclic conditioning."""

from math import cos, pi, radians, sin, sqrt

from assemblies import line
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot, spread_hand
from hand_grip import apply_anatomical_grip
from mathutils import Vector
from rigging import SIDES
from series_mobility import Movement
from series_props import Traverse, cradle
from series_rig import X, Z, bell_curve, track


class Cycle(Movement):
    balanced = "circuit"
    poses = (1, 12, 23)

    def configure(self):
        self.free_feet()
        self.cycles = self.params.get("cycles", 2)
        self.poses = tuple(1 + round(89 * f / self.cycles) for f in (0, 0.246, 0.501))
        if self.action in (
            "run",
            "distance",
            "recover",
            "interval",
            "tempo",
            "high",
            "kick",
            "ladder",
            "shuttle",
            "walk",
            "incline",
            "toes",
            "hop",
        ):
            for k, s in SIDES:
                cradle(self.p, k, 0.316)
        self.yaw_matrix = rot(0, "Z")

    def swing(self, k, s, t, amplitude, hinge=91):
        # Contact foot and contralateral arm advance together.
        wave = s * cos(2 * pi * (t + 0.056))
        a = 9 + amplitude * wave
        upper = self.yaw_matrix @ (rot(a) @ (-Z) + 0.151 * s * X)
        fore = self.yaw_matrix @ (rot(a - hinge - 5 * wave) @ (-Z) - 0.176 * s * X)
        self.open_arm(k, s, upper, fore, self.yaw_matrix @ unit(-s, 0.1, -0.17))


class Walk(Cycle):
    def configure(self):
        super().configure()
        a = self.action
        if a == "hike":
            self.poles = {}
            for k, s in SIDES:
                grip = self.move(self.pf.cyl("Trekking grip", 0.016, 1.0, mat="grip"))
                self.grip(k, grip, radius=0.016)
                self.poles[k] = [
                    self.rod("Hiking pole", radius, mat)
                    for radius, mat in (
                        (0.011, "steel"),
                        (0.008, "frame_mid"),
                        (0.013, "accent"),
                    )
                ]
        if a == "tight":
            self.pf.box(
                "Balance line",
                (0.031, 1.53, 0.002),
                (0, 0, -0.002),
                mat="frame_mid",
                bevel=0,
            )

    def place(self, u):
        a = self.action
        t = self.cycles * u % 1
        if a not in ("tight", "toes"):
            self.gait(
                t,
                0.432 if a == "hike" else 0.521,
                0.093,
                0.087 if a == "hike" else 0.058,
                10 if a == "hike" else 4,
            )
            return
        ankles = {}
        tilts = {}
        mode = window(u, 0.0, 0.092, 0.408, 0.532)
        stride = 0.232 if a == "tight" else 0.344
        d = 22 * mode - 16 * (1 - mode) if a == "toes" else 0
        level = 0.067 + max(0.141 * sin(radians(d)), -0.047 * sin(radians(d)))
        for k, s in SIDES:
            q = (t + (0.5 if s < 0 else 0)) % 1
            lift = sin(pi * max(0, 2 * q - 1))
            x = 0.009 + 0.091 * lift if a == "tight" else 0.097
            y = stride * (2 * q - 0.5 - ease(q, 0.5, 0.984)) - 0.045
            ankles[k] = Vector((s * x, y, level + 0.073 * lift))
            tilts[k] = d + 11 * lift
        self.trunk(
            (0.022 * sin(2 * pi * t), 0.021, level + 0.777 - 0.009 * cos(4 * pi * t)),
            2,
            twist=-5 * cos(2 * pi * t),
        )
        self.feet(ankles, tilts, 0.042, 0.016)

    def arms(self, u):
        t = (self.cycles * u) % 1
        for k, s in SIDES:
            if self.action == "tight":
                self.sweep(
                    k, unit(s, -0.073, 0.016 - 0.054 * s * sin(2 * pi * t)), face=-Z
                )
            elif self.action == "hike":
                q = (t + (0.5 if s > 0 else 0)) % 1
                lift = sin(pi * max(2 * q - 1, 0))
                tip = Vector(
                    (
                        0.342 * s,
                        0.109 + 0.718 * (q - 0.5 * ease(q, 0.513, 0.981) - 0.248) * 2,
                        0.011 + 0.145 * lift,
                    )
                )
                pole = unit(-s * 0.086, -0.274 - 0.139 * sin(2 * pi * q), 1)
                point = tip + pole * 1.063
                sh = self.joint("upperarm01", k)
                point = sh + (point - sh).normalized() * min(0.542, (point - sh).length)
                direction = (point - tip).normalized()
                self.attach(
                    k,
                    point,
                    direction,
                    unit(-s * 0.082, -1, 0.043),
                    unit(0.395 * s, 1, -1),
                )
                grip = self.gear.grips[k].surface
                line(grip, point - direction * 0.079, point + direction * 0.079)
                start = point
                for obj, r in zip(self.poles[k], (0.526, 0.952, 1)):
                    end = point.lerp(tip, r)
                    line(obj, start, end)
                    start = end
            else:
                self.swing(k, s, t, 27, 82 if self.action == "walk" else 37)


class Run(Cycle):
    """Stance with a rolling forefoot, then heel recovery and forward swing."""

    def configure(self):
        super().configure()
        if self.action == "ladder":
            for s in (-1, 1):
                self.pf.box(
                    "Webbing",
                    (0.037, 2.032, 0.005),
                    (0.257 * s, -0.031, 0.002),
                    mat="grip",
                    bevel=0.001,
                )
            self.rungs = [
                self.move(
                    self.pf.box(
                        "Rung", (0.513, 0.036, 0.007), mat="accent", bevel=0.001
                    )
                )
                for _ in range(6)
            ]
        if self.action == "shuttle":
            for s in (-1, 1):
                self.pf.box(
                    "Turn line",
                    (0.962, 0.051, 0.004),
                    (0, 0.727 * s, 0.002),
                    mat="accent",
                    bevel=0.001,
                )
            self.poses = (1, 20, 38)

    def place(self, u):
        self.run(u)

    def run(self, u, offset=0, grade=0):
        a = self.action
        t = (self.cycles * u) % 1
        pace = self.params.get("pace", 0.62)
        if a == "interval":
            pace = 0.231 + 0.769 * window(u, 0.127, 0.386, 0.701, 0.951)
        ladder = a == "ladder"
        kicks = a == "kick"
        high = a == "high"
        turn = a == "shuttle"
        offset_y = yaw = shift = 0.0
        if turn:
            offset_y = 0.543 * cos(2 * pi * u)
            yaw = 180 * (
                ease(u, 0, 0.087) + ease(u, 0.412, 0.584) + ease(u, 0.913, 1) - 1
            )
            shift = abs(cos(2 * pi * u)) ** 9
            pace = 0.956 - 0.733 * shift
        phi = self.yaw_matrix = rot(yaw, "Z")
        ankles = {}
        tilts = {}
        span = 0 if high or kicks else 0.347 if ladder else 0.393 + 0.252 * pace
        for k, s in SIDES:
            q = (t + (0.5 if s < 0 else 0)) % 1
            swing = window(q, 0.36, 0.548, 0.618, 0.793)
            drive = window(q, 0.541, 0.781, 0.824, 0.986)
            lift = sin(pi * max(0, (q - 0.354) / 0.646))
            # Feet sweep backward during contact. The tangent at takeoff is
            # continuous with the recovering ankle and the kick in late swing.
            y = (
                track(
                    q,
                    [
                        (0, -0.322),
                        (0.169, 0.137),
                        (0.36, 0.678),
                        (0.501, 0.849),
                        (0.631, 0.483),
                        (0.793, -0.288),
                        (0.922, -0.471),
                        (1, -0.322),
                    ],
                )
                * span
                - 0.041
            )
            dz = (
                lift * 0.129
                + swing * (0.189 + 0.213 * pace)
                + drive * (0.052 + 0.101 * pace)
            )
            if kicks:
                y += 0.311 * swing + 0.112 * lift
                dz = 0.488 * swing + 0.126 * lift
            if high:
                y -= 0.372 * drive
                y += 0.073 * swing
                dz = 0.281 * drive + 0.171 * lift
            if ladder:
                dz = 0.132 * lift + 0.064 * drive
            angle = (
                4 + 36 * window(q, 0.199, 0.39, 0.511, 0.715) + 23 * swing - 8 * drive
            )
            z = 0.068 + 0.15 * sin(radians(angle)) + dz
            x = s * (
                0.093
                + 0.042 * shift
                + (
                    0.211 * window(u, 0.067, 0.238, 0.371, 0.463)
                    if ladder and s > 0
                    else 0.211 * window(u, 0.497, 0.657, 0.824, 0.955)
                    if ladder
                    else 0
                )
            )
            ankles[k] = Vector((0, offset_y, offset)) + phi @ Vector(
                (x, y, z - y * grade)
            )
            tilts[k] = angle
        height = 0.814 - 0.034 * cos(4 * pi * (t - 0.144)) + 0.018 * pace
        if ladder:
            height -= 0.054
        height -= 0.227 * shift
        lean = 4 if high else 12 if ladder else 6 + 8 * pace + 24 * shift
        self.trunk(
            Vector((0, offset_y, offset + height))
            + phi @ Vector((0.017 * sin(2 * pi * t), 0.054 + 0.138 * shift, 0)),
            lean,
            yaw=yaw + 5 * cos(2 * pi * t),
            twist=-11 * cos(2 * pi * t),
            head=-lean * 0.55,
        )
        self.ankle_targets = ankles
        for k, s in SIDES:
            bent_leg(
                self.p,
                k,
                ankles[k],
                phi @ unit(0.084 * s, -1, 0),
                tilts[k],
                0.053 + s * radians(yaw),
            )
        if ladder:
            for i, bar in enumerate(self.rungs):
                pos = 0.33 * ((i + 2 * t) % 6 - 3)
                bar.location.y = pos
                bar.scale.x = min(1, 16 * (0.99 - abs(pos)))
        self.amplitude = 34 + 14 * pace

    def arms(self, u):
        for k, s in SIDES:
            self.swing(k, s, self.cycles * u, self.amplitude, 86)


class Ground(Cycle):
    def configure(self):
        super().configure()
        for k, s in SIDES:
            spread_hand(self.p, k, s)
        if self.action == "plyo":
            self.poses = (1, 16, 31)

    def place(self, u):
        a = self.action
        t = (self.cycles * u) % 1
        crawl = a == "crawl"
        plyo = a == "plyo"
        self.dip = (
            window(t, 0, 0.284, 0.338, 0.534)
            + 0.296 * window(t, 0.774, 0.874, 0.904, 1)
            if plyo
            else 0.0
        )
        self.lift = 0.104 * bell_curve((t - 0.524) / 0.262) if plyo else 0.0
        self.trunk(
            (0, 0.023, 0.472 + 0.012 * cos(4 * pi * t))
            if crawl
            else (0, 0.054, 0.349 - 0.204 * self.dip + 0.079 * self.lift / 0.133),
            90 if crawl else 72 + 15 * self.dip - 5 * self.lift / 0.133,
            head=-13,
        )
        self.ankle_targets = {}
        for k, s in SIDES:
            q = (t + (0.5 if s < 0 else 0)) % 1
            if crawl:
                point = Vector(
                    (
                        s * 0.143,
                        0.369 + 0.16 * (2 * q - 0.5 - ease(q, 0.5, 1)),
                        0.161 + 0.063 * sin(pi * max(0, 2 * q - 1)),
                    )
                )
                angle = 72
            else:
                draw = 0 if plyo else 0.5 - 0.5 * cos(2 * pi * q)
                h = self.joint("upperleg01", k)
                z = 0.173 + 0.111 * draw
                d = sqrt(max(0.01, 0.804**2 - (z - h.z) ** 2))
                point = Vector(((0.119 + 0.039 * draw) * s, h.y + d - 0.623 * draw, z))
                angle = 73 + 20 * draw
            bent_leg(self.p, k, point, unit(s * 0.122, -0.3, -1), angle, 0.037)
            self.ankle_targets[k] = point

    def arms(self, u):
        t = (self.cycles * u) % 1
        for k, s in SIDES:
            q = (t + (0.5 if s > 0 else 0)) % 1
            y = -0.366
            z = 0.063 + self.lift
            if self.action == "crawl":
                y = -0.407 + 0.16 * (2 * q - 0.5 - ease(q, 0.5, 1))
                z += 0.053 * sin(pi * max(0, 2 * q - 1))
            self.brace(
                k,
                (s * 0.224, y, z),
                unit(s * 0.812, 1, -0.077),
                unit(0.083 * s, -1, -0.229),
            )


class Hop(Cycle):
    def configure(self):
        super().configure()
        self.poses = (1, 12, 23)
        for s in (-1, 1):
            self.pf.box(
                "Test line", (0.031, 0.958, 0.003), (0.2 * s, 0, 0.001), mat="accent"
            )

    def place(self, u):
        t = (u * self.cycles) % 1
        f = (2 * t) % 1
        sign = 1 if t < 0.5 else -1
        flight = bell_curve((f - 0.183) / 0.711)
        x = 0.285 * sign * (1 - 2 * ease(f, 0.183, 0.894))
        lean = cos(2 * pi * t)
        self.trunk(
            (0.236 * lean - 0.08, 0, 0.766 + 0.183 * flight),
            15 - 9 * flight,
            roll=-9 * lean,
            head=-6,
        )
        pos = Vector((x, -0.021, 0.074 + 0.129 * flight))
        self.feet(
            {
                "L": pos,
                "R": Vector((0.236 * lean - 0.261, 0.231, 0.283 + 0.133 * flight)),
            },
            {"L": 16 * flight, "R": 57},
            0.176,
        )

    def arms(self, u):
        for k, s in SIDES:
            q = s * cos(2 * pi * self.cycles * u)
            self.open_arm(
                k,
                s,
                unit(s * (0.64 - 0.503 * q), -0.412 * q, -1),
                unit(0.54 * s, -1, 0.132 * q),
            )


class Footwork(Cycle):
    def configure(self):
        super().configure()
        self.poses = (1, 18, 45)
        for k, s in SIDES:
            apply_anatomical_grip(self.rig, k, 0.009, style="pulldown")

    def place(self, u):
        self.pulses = (
            window(u, 0.049, 0.164, 0.193, 0.289)
            + window(u, 0.519, 0.598, 0.645, 0.807),
            window(u, 0.211, 0.316, 0.348, 0.488)
            + window(u, 0.794, 0.885, 0.903, 0.999),
        )
        z = 0.803 + 0.016 * cos(8 * pi * u)
        x = 0.072 * sin(2 * pi * u)
        y = 0.103 * cos(2 * pi * u)
        self.trunk(
            (x, y, z), 8, yaw=-12, twist=27 * (self.pulses[1] - self.pulses[0]), head=4
        )
        self.feet(
            {
                k: Vector(
                    (
                        s * 0.198 + 0.083 * sin(2 * pi * u + s * 0.715),
                        -0.17 * s - 0.047 + 0.132 * cos(2 * pi * u + s * 0.573),
                        0.068 + 0.038 * max(0, s * sin(4 * pi * u)),
                    )
                )
                for k, s in SIDES
            },
            {k: 14 * max(0, s * sin(4 * pi * u)) for k, s in SIDES},
            0.217,
            0.264,
        )

    def arms(self, u):
        for (k, s), v in zip(SIDES, self.pulses):
            hook = window(u, 0.484, 0.54, 0.704, 0.821) if s > 0 else 0
            start = self.joint("head") + Vector((0.117 * s, -0.189, -0.079))
            sh = self.joint("upperarm01", k)
            travel = unit(-s * (0.173 + 0.372 * hook), -1, 0.176)
            self.brace(
                k,
                start.lerp(sh + travel * (0.477 - 0.177 * hook), v),
                unit((0.272 + 1.37 * hook) * s, 0.026, -1),
                unit(-s * 0.28, -0.446 - 0.659 * v, 0.906 - 0.851 * v),
                unit(-s, -0.06, -v),
            )


class JumpRope(Cycle):
    def configure(self):
        super().configure()
        self.double = self.action == "double"
        self.leads = {}
        for k, s in SIDES:
            grip = self.rod("Speed handle", 0.014, "grip")
            self.grip(k, grip, radius=0.014)
            self.leads[k] = [self.rod("Speed cord", 0.006, "accent") for _ in range(13)]
        self.poses = (1, 7, 12) if self.double else (1, 8, 15)

    def place(self, u):
        t = (self.cycles * u) % 1
        self.phase = 2 * pi * ((2 * t + 0.25) if self.double else t)
        jump = (
            bell_curve((t - 0.095) / 0.81)
            if self.double
            else bell_curve((t - 0.216) / 0.568)
        )
        spring = 0.183 if self.double else 0.072
        ankle = 0.068 + (spring + 0.034) * jump
        self.trunk(
            (0, 0.014, 0.808 + (spring + 0.082) * jump - 0.019 * cos(2 * pi * t)), 3
        )
        self.feet(
            {k: Vector((0.089 * s, -0.042, ankle)) for k, s in SIDES},
            {k: 19 * jump for k, s in SIDES},
            0.045,
            0.031,
        )

    def arms(self, u):
        radial = Vector((0, -sin(self.phase), cos(self.phase)))
        level = self.shoulders().z
        for k, s in SIDES:
            point = Vector((s * 0.311, -0.171, level - 0.344)) + radial * 0.034
            axis = unit(s, -0.388, 0.049)
            self.attach(
                k, point, axis, unit(s * 0.261, -1, -0.53), unit(s * 0.131, 1, -0.173)
            )
            tip = point + axis * 0.074
            line(self.gear.grips[k].surface, point - axis * 0.078, tip)
            p = tip
            for i, o in enumerate(self.leads[k], 1):
                a = 0.5 * pi * i / len(self.leads[k])
                nxt = Vector((tip.x * cos(a), tip.y, tip.z)) + radial * (1.011 * sin(a))
                if cos(self.phase) < 0:
                    nxt.z = tip.z + (max(0.015, tip.z - 1.013) - tip.z) * (
                        -cos(self.phase)
                    ) * sin(a)
                line(o, p, nxt)
                o.scale.z += 0.001
                p = nxt


class AlternatingRopes(Traverse):
    balanced = "circuit"

    def configure(self):
        super().configure()
        self.poses = (1, 7, 13)

    def place(self, u):
        self.squat(0.41 + 0.027 * cos(16 * pi * u), tilt=45)

    def arms(self, u):
        for k, s in SIDES:
            phase = 8 * pi * u
            w = s * cos(phase)
            hand, axis = self.fk(
                k,
                s,
                rot(-23 - 29 * w) @ (-Z) + X * s * 0.39,
                rot(-65 - 34 * w) @ (-Z) + s * 0.154 * X,
                axis=unit(s * 0.066, -1, 0.171 + 0.259 * w),
            )
            surface = self.gear.grips[k].surface
            surface.location = hand
            surface.rotation_mode = "QUATERNION"
            surface.rotation_quaternion = Z.rotation_difference(axis)
            p = hand + 0.071 * axis
            anchor = Vector((s * 0.083, -2.06, 0.093))
            start = p
            for i, o in enumerate(self.ties[k], 1):
                q = i / len(self.ties[k])
                nxt = start.lerp(anchor, q)
                nxt.z = max(
                    0.031,
                    nxt.z
                    + (0.196 * s * cos(phase - 9 * q) - 0.197 * w) * (1 - q)
                    - 0.177 * sin(pi * q),
                )
                line(o, p, nxt)
                o.scale.z += 0.007
                p = nxt


PATTERNS = {
    "walk": Walk,
    "run": Run,
    "ground": Ground,
    "hop": Hop,
    "footwork": Footwork,
    "rope": JumpRope,
    "waves": AlternatingRopes,
}


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)
