"""Weight shifts, mat sequences and supported balances."""

from math import cos, pi, sin

from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from series_mobility import Movement
from series_rig import X, Y, Z, bell_curve, track
from studio import update


class Standing(Movement):
    def configure(self):
        self.free_feet()
        self.stretch = self.action in (
            "warrior",
            "crescent",
            "side_lunge",
            "revolve_lunge",
        )
        self.open = self.action in ("warrior_two", "triangle", "side_lunge")

    def place(self, u):
        self.ankle_targets = {}
        a = self.action
        if self.open:
            angle = (-58 if a == "side_lunge" else -67 if a == "triangle" else 0) * u
            shift = (-0.283 if a != "triangle" else 0.086) * u
            h = 0.719 - (0.222 * u if a != "triangle" else 0.022 * u)
            self.trunk((shift, 0.018, h), 5 * u, angle, head=4)
            for k, s in SIDES:
                point = Vector((s * 0.479, -0.04, 0.067))
                bent_leg(
                    self.p,
                    k,
                    point,
                    unit(-0.927, 0.02 if s < 0 else -0.53, 0.294),
                    0,
                    1.489 if s < 0 else 0.093,
                )
                self.ankle_targets[k] = self.joint("foot", k)
        elif self.stretch:
            lift = a != "warrior"
            self.trunk(
                (0, -0.047 - 0.122 * u, 0.697 - 0.181 * u),
                32 * u if a == "revolve_lunge" else 0,
                twist=47 * u if a == "revolve_lunge" else 0,
            )
            self.ankle_targets = {
                "L": Vector((0.151, -0.56, 0.067)),
                "R": Vector((-0.146, 0.413, 0.176 if lift else 0.067)),
            }
            bent_leg(
                self.p, "L", self.ankle_targets["L"], unit(0.024, -1, 0.241), 0, 0.04
            )
            bent_leg(
                self.p,
                "R",
                self.ankle_targets["R"],
                unit(-0.345, -1, -0.837),
                49 if lift else 0,
                0.091 if lift else 0.803,
            )
        elif a in ("chair", "revolve"):
            self.squat(
                u if a == "chair" else 0.73 + 0.244 * u,
                flare=0.133,
                drop=0.296,
                tilt=32 if a == "chair" else 52,
                twist=0 if a == "chair" else -44 * u,
            )
        elif a in ("tree", "warrior_three", "half", "dancer", "eagle"):
            eagle = a == "eagle"
            half = a == "half"
            tilt = (
                87 * u if a == "warrior_three" else 36 * u if a == "dancer" else 5 * u
            )
            roll = -81 * u if half else 0
            height = 0.846 - (
                0.193 * u
                if eagle
                else 0.128 * u
                if half
                else 0.061 * u
                if tilt > 9
                else 0
            )
            self.trunk(
                (-0.057, 0.016 + 0.109 * u if not half else 0.027, height),
                tilt,
                roll,
                head=-tilt * 0.216,
            )
            anchor = Vector((-0.104, -0.026, 0.067))
            self.ankle_targets["R"] = anchor
            bent_leg(self.p, "R", anchor, unit(-0.076, -1, 0.015), 0, 0.126)
            if a == "tree":
                point = Vector((0.096 - 0.135 * u, -0.079, 0.131 + 0.421 * u))
                bent_leg(
                    self.p, "L", point, unit(0.95, -0.352, 0.071), 12 + 53 * u, 1.48
                )
                self.ankle_targets["L"] = self.joint("foot", "L")
            elif a == "warrior_three":
                self.line_leg(
                    "L",
                    rot(13 + 79 * u) @ (-Z),
                    rot(18 + 79 * u) @ (-Z),
                    95 * u,
                    extra=rot(13 + 79 * u) @ (-Y),
                )
            elif half:
                self.line_leg(
                    "L",
                    rot(-19 - 78 * u, "Y") @ (-Z),
                    rot(-17 - 71 * u, "Y") @ (-Z),
                    -38 * u,
                    1.32 * u,
                    extra=-Y,
                )
            elif a == "dancer":
                self.line_leg(
                    "L",
                    rot(9 + 53 * u) @ (-Z),
                    rot(126 + 56 * u) @ (-Z),
                    112 + 61 * u,
                    extra=rot(58 + 49 * u) @ (-Y),
                )
            else:
                point = Vector(
                    (0.081 - 0.107 * u, -0.106 + 0.159 * u, 0.16 + 0.104 * u)
                )
                bent_leg(
                    self.p,
                    "L",
                    point,
                    unit(-0.284 - 0.61 * u, -1, 0.22),
                    27 + 36 * u,
                    -0.56 * u,
                )
                self.ankle_targets["L"] = self.joint("foot", "L")
        else:
            raise ValueError(a)

    def arms(self, u):
        a = self.action
        if a in ("tree", "revolve", "revolve_lunge"):
            if a == "tree":
                self.both("chest")
            else:
                axis = (
                    self.joint("upperarm01", "L") - self.joint("upperarm01", "R")
                ).normalized()
                front = axis.cross(Z).normalized()
                for k, s in SIDES:
                    self.brace(
                        k,
                        self.shoulders() + 0.246 * front + 0.034 * s * axis - 0.116 * Z,
                        unit(s, 0.18, -0.6),
                        Z,
                        -axis * s,
                    )
            return
        for k, s in SIDES:
            if self.open:
                f = rot(
                    (-78 if a == "triangle" else -55 if a == "side_lunge" else 0) * u,
                    "Y",
                ) @ (s * X)
                if a == "side_lunge" and s > 0:
                    f = unit(1 - 1.947 * u, 0, 0.648 * u)
                self.sweep(k, f, unit(0.091 * s, 0.92, -0.122))
            elif a == "warrior_three":
                self.sweep(k, -Y + 0.184 * s * X)
            elif a == "half":
                if s < 0:
                    self.brace(k, (-0.864, -0.11, 0.062), unit(-0.042, 0.36, -1))
                else:
                    self.sweep(k, unit(0.23, -0.1, 1))
            elif a == "dancer":
                if s < 0:
                    self.sweep(k, unit(-0.144, -1, 1.021 - 0.817 * u))
                else:
                    self.brace(
                        k,
                        self.joint("foot", k) + 0.043 * X,
                        unit(0.354, 0.652, -1),
                        unit(0.021, 1, 0.16),
                        -X,
                    )
            elif a == "eagle":
                self.brace(
                    k,
                    self.shoulders() + Vector((-0.039 * s, -0.297, 0.031 + 0.088 * u)),
                    unit(-s, -1, -0.165),
                    unit(0.022 * s, -0.093, 1),
                    X * s,
                )
            else:
                self.sweep(
                    k,
                    unit(s * 0.173, -0.178 if a != "chair" else -0.437, 1),
                    unit(s * 0.48, 0.721, -0.134),
                )


class Ground(Movement):
    def configure(self):
        self.free_feet()
        a = self.action
        self.leg_circle = a == "circle"
        if a in ("circle", "hundred", "swim", "back_pull", "front_pull", "side_kick"):
            self.balanced = "circuit"
            self.poses = (
                (1, 15, 33) if a in ("circle", "hundred", "swim") else (1, 23, 68)
            )
        if a in ("up", "swan", "front_pull", "back_pull", "side_bend", "side_kick"):
            for k, s in SIDES:
                spread_hand(self.p, k, s)

    def place(self, u):
        self.ankle_targets = {}
        a = self.action
        self.swing = sin(2 * pi * u)
        if a in ("boat", "teaser", "roll_up", "hundred", "circle", "double", "baby"):
            tilt = {
                "boat": -29 - 11 * u,
                "teaser": -79 + 37 * u,
                "roll_up": -90 + 106 * u,
                "hundred": -81,
                "circle": -90,
                "double": -77,
                "baby": -90,
            }[a]
            flex = (
                24
                if a in ("hundred", "double")
                else 31 * u
                if a == "roll_up"
                else 16 * u
                if a == "teaser"
                else 3
            )
            self.trunk(
                (
                    0,
                    0,
                    0.112 if a in ("circle", "hundred", "double", "baby") else 0.125,
                ),
                tilt,
                flex=flex,
                head=9 if a != "circle" else 0,
            )
            for k, s in SIDES:
                if a == "boat":
                    self.line_leg(
                        k,
                        unit(0.134 * s, -1, 0.699),
                        unit(0.014 * s, -1, -0.845 + 1.075 * u),
                        -32 - 21 * u,
                    )
                elif a == "baby":
                    self.line_leg(
                        k,
                        unit(0.788 * s, 0.667, 0.846 - 0.616 * u),
                        unit(0.063 * s, 0.176, 1),
                        -81,
                        0.32,
                    )
                elif a == "double":
                    f = rot(-37) @ (-Y)
                    self.line_leg(
                        k,
                        unit(s * 0.141, 0.212, 1).lerp(f, u),
                        unit(s * 0.076, -1, -0.498).lerp(f, u),
                        -54,
                        extra=unit(0.089 * s, 0.456, 1),
                    )
                elif a == "circle" and s > 0:
                    q = 2 * pi * u
                    v = unit(0.563 * cos(q), -0.631 * sin(q), 1)
                    self.line_leg(k, v, v, -113, extra=Y)
                else:
                    angle = 44 if a == "hundred" else 47 if a == "teaser" else -2
                    v = rot(-angle) @ (-Y)
                    self.line_leg(
                        k, v, v, -67 if angle < 0 else -89, extra=unit(0, 0.14, 1)
                    )
        elif a in ("stand", "rollover"):
            self.trunk((0, 0, 0), -98 - 77 * u, flex=4 + 9 * u, head=8 + 47 * u)
            self.rig.location += Vector((0, 0.326, 0.126)) - self.shoulders()
            update()
            for k, s in SIDES:
                angle = 62 + 31 * u if a == "stand" else 44 + 114 * u
                f = rot(-angle) @ (-Y)
                self.line_leg(k, f, f, 12 + 17 * u, extra=rot(-angle) @ Z)
        elif a == "camel":
            self.trunk(
                (0, 0.012 - 0.07 * u, 0.469), -10 - 32 * u, flex=-35 * u, head=-21 * u
            )
            self.feet(
                {k: Vector((s * 0.163, 0.398, 0.081)) for k, s in SIDES},
                {"L": 151, "R": 151},
            )
        elif a in ("up", "swan", "locust", "bow", "swim"):
            d = 0.8 if a == "swim" else u
            pitch = 83 - (26 if a in ("up", "swan") else 14) * d
            rise = 0.092 * d if a == "up" else 0
            self.trunk(
                (0, 0, 0.109 + rise),
                pitch,
                flex=(-50 if a == "up" else -31) * d,
                head=-7 - 4 * d,
            )
            for k, s in SIDES:
                if a == "bow":
                    self.line_leg(
                        k,
                        rot(6 + 19 * d) @ Y,
                        rot(92 + 43 * d) @ Y,
                        141,
                        extra=unit(s * 0.124, 0.742, -0.746),
                    )
                elif a in ("locust", "swim"):
                    angle = 16 * d + (9 * s * sin(4 * pi * u) if a == "swim" else 0)
                    v = rot(angle) @ Y
                    self.line_leg(k, v, v, 164, extra=-Z)
                else:
                    point = Vector((s * 0.12, 0.78, 0.08))
                    bent_leg(self.p, k, point, unit(s * 0.074, -0.13, -1), 153)
                    self.ankle_targets[k] = self.joint("foot", k)
        elif a == "side_bend":
            self.trunk((0, 0, 0.151 + 0.307 * u), -47 - 37 * u, -90, side=13 * u)
            for k, s in SIDES:
                self.joint("upperleg01", k)
                b = Vector((0.088 * s, -0.407 - 0.261 * u, 0.084))
                bent_leg(self.p, k, b, unit(-1, -0.172, 0.15 * s), -51)
                self.ankle_targets[k] = self.joint("foot", k)
        elif a in ("back_pull", "front_pull"):
            self.trunk(
                (0, 0, 0.385 if a == "back_pull" else 0.424),
                -71 if a == "back_pull" else 74,
                head=7 if a == "back_pull" else -9,
            )
            for k, s in SIDES:
                up = max(0, s * self.swing)
                if a == "back_pull":
                    v = rot(20 - 56 * up) @ (-Y)
                else:
                    v = rot(-16 + 47 * up) @ Y
                self.line_leg(
                    k,
                    v,
                    v,
                    -81 if a == "back_pull" else 73,
                    extra=Z if a == "back_pull" else -Z,
                )
        elif a == "side_kick":
            self.trunk((0.014, 0, 0.459), 6, 77)
            self.ankle_targets["L"] = Vector((0.078, 0.417, 0.078))
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0, 0, -1), 141)
            v = rot(34 * self.swing, "Z") @ (-X)
            self.line_leg("R", v, v, 13, 1.441, extra=-Y)
        else:
            raise ValueError(a)

    def arms(self, u):
        a = self.action
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            if a in ("stand", "rollover", "circle"):
                if a == "stand":
                    self.brace(
                        k, (s * 0.141, 0.221, 0.279), unit(s * 0.093, -1, -1), -Y, -Z
                    )
                else:
                    self.brace(
                        k, (s * 0.25, -0.055, 0.052), unit(s * 0.346, -0.114, -1)
                    )
            elif a == "hundred":
                self.sweep(
                    k, unit(s * 0.217, -1, -0.277 + 0.132 * sin(12 * pi * u)), face=-Z
                )
            elif a in ("roll_up", "teaser"):
                f = rot(102 * u) @ Z if a == "roll_up" else rot(138 * u) @ Y
                self.sweep(k, f + 0.104 * s * X)
            elif a == "boat":
                self.sweep(k, unit(0.127 * s, -1, -0.32))
            elif a == "double":
                b = self.joint("lowerleg01", k) + X * s * 0.084
                self.brace(
                    k,
                    b.lerp(sh + unit(s * 0.179, 0.673, 0.639) * 0.473, u),
                    unit(s, 0.15, -0.166),
                    unit(-s, 0.114, 0.111),
                    -Z,
                )
            elif a == "baby":
                self.brace(
                    k,
                    self.joint("foot", k) + 0.036 * s * X,
                    unit(s, 0.053, -0.419),
                    -0.99 * s * X,
                    Y,
                )
            elif a in ("bow", "camel"):
                point = self.joint("foot", k) + 0.034 * s * X
                self.brace(
                    k, point, unit(s * 0.463, 0.247, -1), unit(0, 1, -0.109), -s * X
                )
            elif a in ("swan", "up"):
                self.brace(
                    k,
                    (s * 0.229, -0.293, 0.062),
                    unit(0.326 * s, 1, 0.11),
                    unit(0.113 * s, -1, -0.194),
                )
            elif a == "locust":
                self.sweep(k, unit(0.173 * s, 1, -0.024 + 0.312 * u))
            elif a == "swim":
                self.sweep(k, unit(0.206 * s, -1, -0.224 - 0.218 * s * sin(4 * pi * u)))
            elif a == "side_kick":
                if s > 0:
                    self.brace(k, (0.696, 0.06, 0.064), unit(s * 0.321, 0.683, -1))
                else:
                    self.loose(k, s, "ears")
            elif a == "side_bend":
                if s < 0:
                    self.brace(
                        k, (-0.107, 0.423, 0.061), unit(-0.725, 0.396, -0.031), -X, -Z
                    )
                else:
                    self.sweep(k, unit(0.131, -0.23 + 1.07 * u, 1 - 0.771 * u))
            elif a in ("front_pull", "back_pull"):
                self.brace(
                    k,
                    (s * 0.194, -0.409 if a == "front_pull" else 0.327, 0.067),
                    unit(s, 0.52, -0.087),
                )
            else:
                raise ValueError(a)


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)


PATTERNS = {"standing": Standing, "ground": Ground}


class Dog(Movement):
    def configure(self):
        self.free_feet()
        for k, s in SIDES:
            spread_hand(self.p, k, s)
        if self.action == "sun":
            self.balanced = "circuit"
            self.poses = (7, 42, 62)

    def place(self, u):
        a = self.action
        self.ankle_targets = {}
        self.rise = 0
        self.raise_arms = 0
        self.extra = 0
        self.dog = 0
        if a == "crow":
            self.trunk(
                (0, 0.094 - 0.113 * u, 0.564 + 0.091 * u),
                91 + 11 * u,
                flex=11,
                head=-28,
            )
            for k, s in SIDES:
                b = Vector((s * 0.138, 0.063 + 0.207 * u, 0.084 + 0.277 * u))
                bent_leg(self.p, k, b, unit(0.616 * s, -1, -0.246), 42 + 37 * u)
                self.ankle_targets[k] = b
            return
        if a == "sun":
            self.raise_arms = window(u, 0.0, 0.076, 0.106, 0.196) + window(
                u, 0.846, 0.915, 0.937, 1
            )
            fold = window(u, 0.106, 0.192, 0.258, 0.349) + window(
                u, 0.757, 0.816, 0.846, 0.925
            )
            self.rise = 1 - window(u, 0.117, 0.201, 0.846, 0.923)
            plank = window(u, 0.238, 0.361, 0.721, 0.829)
            low = window(u, 0.365, 0.432, 0.447, 0.517)
            up = window(u, 0.455, 0.524, 0.549, 0.637)
            dog = window(u, 0.568, 0.67, 0.711, 0.802)
            h = (
                0.856
                - 0.082 * fold
                - 0.437 * plank
                - 0.223 * low
                - 0.219 * up
                + 0.272 * dog
            )
            y = 0.025 + 0.064 * fold - 0.209 * plank + 0.214 * dog
            self.trunk(
                (0, y, h),
                121 * fold + 73 * plank + 17 * low - 11 * up + 57 * dog,
                flex=15 * fold - 42 * up,
                head=-13 * plank,
            )
            self.dog = dog
            for k, s in SIDES:
                d = window(
                    u,
                    0.22 if s > 0 else 0.249,
                    0.308 if s > 0 else 0.365,
                    0.749 if s > 0 else 0.716,
                    0.834 if s > 0 else 0.808,
                )
                pos = Vector(
                    (
                        s * 0.132,
                        0.64 * d,
                        0.067 + 0.093 * d + 0.144 * bell_curve(d) - 0.082 * up,
                    )
                )
                bent_leg(
                    self.p, k, pos, unit(0.063 * s, -1, -0.684 * d), 67 * d + 89 * up
                )
                self.ankle_targets[k] = self.joint("foot", k)
            return
        quad = 1 - u if a in ("dog", "dolphin") else 0
        up = ease(u, 0.474, 1) if a == "up_flow" else 0
        active = (
            1
            if a in ("dog", "dolphin", "three")
            else 1 - ease(u, 0, 0.58 if a == "up_flow" else 0.91)
        )
        dog = active * (1 - quad)
        self.dog = dog
        extra = u if a == "three" else 1 - u if a == "high_knee" else 0
        knee = ease(u, 0.321, 1) if a in ("high_knee", "knee") else 0
        elbow = a == "dolphin"
        z = 0.421 + 0.273 * dog + 0.05 * quad - 0.224 * up
        y = -0.201 + 0.234 * dog + 0.094 * quad - 0.097 * up
        angle = 73 + 55 * dog + 5 * quad - 11 * up
        if elbow:
            angle += 18
        self.trunk((0, y, z), angle, head=-10 + 9 * dog, flex=7 * knee - 42 * up)
        for k, s in SIDES:
            if s > 0 and (extra or knee):
                a1 = (
                    track(u, [(0, -47), (1, 52)])
                    if a == "three"
                    else track(
                        u,
                        [(0, 52 if a == "high_knee" else -47), (0.387, -24), (1, -139)],
                    )
                )
                a2 = a1 + 4 + 123 * knee
                self.line_leg(
                    k,
                    rot(a1) @ Y,
                    rot(a2) @ Y,
                    66 + 39 * knee + 63 * extra,
                    extra=rot((a1 + a2) * 0.5) @ (-Z),
                )
            else:
                b = Vector(
                    (
                        s * 0.129,
                        0.519 - 0.226 * quad - 0.081 * up,
                        0.157 - 0.05 * dog - 0.069 * quad - 0.074 * up,
                    )
                )
                bent_leg(
                    self.p,
                    k,
                    b,
                    unit(s * 0.09, -0.681 * dog + 0.026, -1),
                    72 - 41 * dog + 52 * quad + 86 * up,
                )
                self.ankle_targets[k] = self.joint("foot", k)

    def arms(self, u):
        for k, s in SIDES:
            y = -0.614
            if self.action == "dolphin":
                y = -0.737
            elif self.action == "crow":
                y = -0.311
            elif self.action == "sun":
                y = -0.407 - 0.169 * window(u, 0.225, 0.356, 0.757, 0.828)
            point = Vector((s * 0.207, y, 0.062))
            f = unit(0.094 * s, -1, -0.207)
            if self.action == "sun":
                fore = rot(-11 - 157 * self.raise_arms) @ unit(s * 0.248, 0, -1)
                point = point.lerp(
                    self.joint("upperarm01", k) + fore * 0.473, self.rise
                )
                f = f.lerp(fore, self.rise)
            self.brace(
                k,
                point,
                unit(s * 0.58, 1, -0.177),
                f,
                -Z if abs(f.z) < 0.84 else -s * X,
            )


PATTERNS.update(dog=Dog)
