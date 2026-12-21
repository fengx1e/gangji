"""Weight shifts, mat sequences and supported balances."""

from math import acos, atan2, cos, degrees, pi, radians, sin, sqrt

from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from series_mobility import Movement
from series_rig import X, Y, Z, track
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
            triangle = a == "triangle"
            angle = (-19 if a == "side_lunge" else -34 if triangle else 0) * u
            shift = (-0.249 if not triangle else 0.09) * u
            h = 0.772 - 0.029 * u if triangle else 0.75 - 0.223 * u
            side = (-46 if a == "side_lunge" else -39 if triangle else 0) * u
            self.trunk((shift, 0.018, h), 5 * u, angle, side=-side, head=4)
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
                self.spread(k, 0.32 if s < 0 else 0.74)
                self.ankle_targets[k] = point
        elif self.stretch:
            lift = a != "warrior"
            self.trunk(
                (0, -0.047 - 0.122 * u, 0.697 - 0.181 * u),
                32 * u if a == "revolve_lunge" else 0,
                twist=47 * u if a == "revolve_lunge" else 0,
            )
            self.ankle_targets = {
                "L": Vector((0.151, -0.56, 0.067)),
                "R": Vector(
                    (-0.146, 0.413 if lift else 0.404, 0.176 if lift else 0.067)
                ),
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
            roll = -89 * u if half else 0
            height = 0.846 - (
                0.193 * u
                if eagle
                else -0.015 * u
                if half
                else -0.028 * u
                if a == "warrior_three"
                else 0.097 * u
                if a in ("warrior_three", "dancer")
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
                    rot(20 + 38 * u) @ (-Z) + 0.324 * X,
                    rot(156 + 39 * u) @ (-Z) + 0.130 * X,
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
                        self.shoulders() + 0.306 * front + 0.029 * s * axis - 0.151 * Z,
                        unit(s, 0.18, -0.6),
                        Z,
                        -axis * s,
                    )
            return
        for k, s in SIDES:
            if self.open:
                tilt = (
                    -82
                    if a == "triangle"
                    else (-149 if s > 0 else -66)
                    if a == "side_lunge"
                    else 0
                ) * u
                turn = rot(tilt, "Y")
                self.sweep(
                    k, turn @ (s * X), unit(0.091 * s, 0.92, -0.122), face=turn @ (-Z)
                )
            elif a == "warrior_three":
                self.sweep(k, -Y + 0.184 * s * X)
            elif a == "half":
                turn = rot(-85 * u, "Y")
                self.sweep(
                    k, turn @ (s * X), unit(0.1 * s, 0.946, -0.083), face=turn @ (-Z)
                )
            elif a == "dancer":
                if s < 0:
                    self.sweep(k, unit(-0.144, -1, 1.021 - 0.817 * u))
                else:
                    self.brace(
                        k,
                        self.joint("foot", k) + 0.038 * X + 0.067 * Z - 0.082 * Y,
                        unit(1, 0.156, -0.475),
                        unit(-0.191, 0.413, -1),
                        -X,
                    )
            elif a == "eagle":
                self.brace(
                    k,
                    self.shoulders()
                    + Vector((-0.011 * s, -0.368, 0.04 + 0.033 * u + 0.023 * s)),
                    unit(0.277 * s, -1, -0.495 + 0.214 * s),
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
        if a in (
            "circle",
            "stand",
            "rollover",
            "up",
            "swan",
            "front_pull",
            "back_pull",
            "side_bend",
            "side_kick",
        ):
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
                "baby": -110 - 20 * u,
            }[a]
            flex = (
                24
                if a in ("hundred", "double")
                else 31 * u
                if a == "roll_up"
                else 16 * u
                if a == "teaser"
                else 26 + 24 * u
                if a == "baby"
                else 3
            )
            self.trunk(
                (
                    0,
                    0,
                    (0.073 + 0.045 * u)
                    if a == "baby"
                    else 0.063
                    if a == "circle"
                    else 0.112
                    if a in ("hundred", "double")
                    else 0.125,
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
                        unit(0.553 * s, 0.474, 0.238 - 0.23 * u),
                        unit(0.03 * s, 0.192, 1),
                        -81,
                        0.32,
                    )
                    self.spread(k, 0.36)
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
            self.trunk((0, 0, 0), -104 - 65 * u, flex=14 + 37 * u, head=4 + 42 * u)
            self.rig.location += Vector((0, 0.326, 0.105)) - self.shoulders()
            update()
            for k, s in SIDES:
                angle = 65 + 27 * u if a == "stand" else 47 + 110 * u
                f = rot(-angle) @ (-Y)
                self.line_leg(k, f, f, 12 + 17 * u, extra=rot(-angle) @ Z)
        elif a == "camel":
            self.trunk(
                (0, 0.012 - 0.041 * u, 0.434), -4 - 41 * u, flex=-51 * u, head=-21 * u
            )
            self.feet(
                {k: Vector((s * 0.163, 0.386, 0.048)) for k, s in SIDES},
                {"L": 151, "R": 151},
            )
        elif a in ("up", "swan", "locust", "bow", "swim"):
            d = 0.8 if a == "swim" else u
            if a in ("up", "swan"):
                pitch = 74 - 13 * d
                rise = 0.195 + 0.009 * d if a == "up" else 0.195 + 0.017 * d
                arch = -10 - (28 if a == "up" else 17) * d
            else:
                pitch = 82 - 14 * d
                rise = (0.177 if a == "locust" else 0.17) - 0.013 * d
                arch = -6 - 25 * d
            self.trunk((0, 0, rise), pitch, flex=arch, head=-7 - 4 * d)
            for k, s in SIDES:
                if a == "bow":
                    self.line_leg(
                        k,
                        rot(11 + 20 * d) @ Y + 0.177 * s * X,
                        rot(143 + 7 * d) @ Y + 0.194 * s * X,
                        141,
                        extra=unit(s * 0.124, 0.742, -0.746),
                    )
                elif a in ("locust", "swim"):
                    angle = 16 * d + (9 * s * sin(4 * pi * u) if a == "swim" else 0)
                    v = rot(angle) @ Y
                    self.line_leg(k, v, v, 164, extra=-Z)
                else:
                    hip = self.joint("upperleg01", k)
                    tilt = 135 + 8 * d
                    heel = toe_height(tilt)
                    point = Vector(
                        (s * 0.12, hip.y + sqrt(0.811**2 - (hip.z - heel) ** 2), heel)
                    )
                    bent_leg(self.p, k, point, unit(s * 0.074, -0.13, -1), tilt)
                    self.ankle_targets[k] = self.joint("foot", k)
        elif a == "side_bend":
            from lateral_floor import tilt_sole

            self.trunk((0, 0, 0), -90, -90)
            self.rig.matrix_world = (
                rot(31 - 9 * u) @ self.rig.matrix_world.to_3x3()
            ).to_4x4()
            self.rig.location = (
                Vector((0, -0.082 * (1 - u), 0.186 + 0.252 * u))
                - self.rig.matrix_world.to_3x3() @ self.p.bones["root"].head_local
            )
            update()
            self.p.set_spine(side_y_deg=-8 * u)
            for k, s in SIDES:
                if s > 0:
                    point = Vector((-0.133, -0.578, 0.051))
                else:
                    point = Vector((-0.027, -0.417 - 0.281 * u, 0.052))
                bent_leg(
                    self.p, k, point, unit(-1, 0.096, 0.116 + 0.047 * s), -83, 0.025
                )
                tilt_sole(self, k, rot(-90, "Y"))
                self.ankle_targets[k] = point
        elif a in ("back_pull", "front_pull"):
            self.trunk(
                (0, 0, 0.298 if a == "back_pull" else 0.436),
                -71 if a == "back_pull" else 74,
                head=7 if a == "back_pull" else -9,
            )
            for k, s in SIDES:
                up = max(0, s * self.swing)
                if a == "back_pull":
                    v = rot(20 - 51 * up) @ (-Y)
                else:
                    v = rot(-14 + 42 * up) @ Y
                self.line_leg(
                    k,
                    v,
                    v,
                    -81 if a == "back_pull" else 73,
                    extra=Z if a == "back_pull" else -Z,
                )
        elif a == "side_kick":
            self.trunk((0.014, 0, 0.54), 4, 77)
            self.ankle_targets["L"] = Vector((0.069, 0.381, 0.073))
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
                        k,
                        (s * 0.165, 0.23, 0.245 + 0.052 * u),
                        unit(s * 0.967, -1, -1),
                        unit(-s * 0.23, 0.16, 1),
                        -Y,
                    )
                else:
                    self.brace(
                        k,
                        (s * 0.349, -0.119 if a == "rollover" else -0.023, 0.029),
                        unit(s * 0.839, -0.114, -0.077),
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
                if a == "bow":
                    point = self.joint("foot", k) + Vector(
                        (s * 0.071, -0.101 + 0.092 * u, -0.023)
                    )
                else:
                    belt = Vector((s * 0.183, 0.126, 0.556))
                    heel = self.joint("foot", k) + Vector((s * 0.033, -0.104, 0.098))
                    point = belt.lerp(heel, u) + 0.139 * s * sin(pi * u) * X
                self.brace(
                    k,
                    point,
                    unit(s * 1.246, 0.066, -0.733)
                    if a == "bow"
                    else unit(s * 1.253, 0.752, -0.475),
                    unit(-0.054 * s, 1, -0.281),
                    -s * X,
                )
            elif a in ("swan", "up"):
                flat = flat_frame(s, 5)
                self.brace(
                    k,
                    (s * 0.29, -0.209, 0.028),
                    unit(0.941 * s, 1, 0.09),
                    flat @ (-Y),
                    flat @ (-Z),
                )
            elif a == "locust":
                self.sweep(
                    k, unit(0.389 * s, 1, -0.142 + 0.247 * u), unit(s * 0.525, 0.059, 1)
                )
            elif a == "swim":
                self.sweep(k, unit(0.206 * s, -1, -0.224 - 0.218 * s * sin(4 * pi * u)))
            elif a == "side_kick":
                if s > 0:
                    self.brace(k, (0.671, 0.001, 0.029), unit(s * 0.321, 0.683, -1))
                else:
                    self.loose(k, s, "ears")
            elif a == "side_bend":
                if s < 0:
                    m = rot(-90, "Z") @ flat_frame(s, 0)
                    self.brace(
                        k,
                        (-0.203, 0.467, 0.028),
                        unit(0.95, 0.373, 0.194),
                        m @ (-Y),
                        m @ (-Z),
                    )
                else:
                    turn = rot(82 - 142 * u)
                    self.sweep(
                        k, turn @ Z - X * 0.162, unit(0.925, 0.012, -0.136), face=-X
                    )
            elif a in ("front_pull", "back_pull"):
                self.brace(
                    k,
                    (s * 0.255, -0.416 if a == "front_pull" else 0.371, 0.028),
                    unit(s, 0.684, -0.067),
                )
            else:
                raise ValueError(a)


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)


PATTERNS = {"standing": Standing, "ground": Ground}


def toe_height(tilt):
    """Ankle height with the forefoot (or instep) touching the mat."""
    spans = (
        0.0666,
        0.0935,
        0.1198,
        0.1427,
        0.1618,
        0.1764,
        0.1864,
        0.191,
        0.1904,
        0.1839,
        0.172,
        0.155,
        0.1332,
        0.1074,
        0.0787,
        0.0478,
        0.0304,
        0.0244,
        0.019,
    )
    w = max(0, min(17.999, tilt / 10))
    i = int(w)
    return spans[i] + (spans[i + 1] - spans[i]) * (w - i)


class Dog(Movement):
    def configure(self):
        self.free_feet()
        for k, s in SIDES:
            spread_hand(self.p, k, s)
        if self.action == "sun":
            self.balanced = "circuit"
            self.poses = (11, 41, 57)

    def salute(self, u):
        """Keep both palms planted from the step back to the final forward fold."""
        t = u * 89
        f = min(t, 89 - t)
        rise = track(
            f, [(0, 13), (3, 46), (10, 157), (13, 123), (19, 26), (22, 4), (26, 1)]
        )
        self.raise_arms = rise
        self.plant = ease(f, 20, 25)
        self.flatten = ease(f, 15, 24)
        self.hands = -0.576
        arm_height = 0.498
        back = track(
            t, [(0, 0), (24, 0), (27, 0.138), (35, 1), (56, 1), (63, 0.135), (65, 0)]
        )
        lift = sin(pi * back)
        low = window(t, 35, 40, 41, 47)
        up = window(t, 41, 47, 47, 54)
        dog = window(t, 50, 56, 57, 64)
        fold = track(f, [(0, 0), (9, 0), (14, 0.326), (20, 1), (22, 0.905), (25, 1)])
        tilt = 72 * back + 69 * up - 59 * dog
        heel = toe_height(tilt) + 0.122 * lift
        pitch = (72 * fold) * (1 - back) + back * (82 + 9 * low - 21 * up + 44 * dog)
        arch = 42 * fold * (1 - back) - 35 * up
        head = -8 * back + 7 * dog - 8 * fold * (1 - back)
        self.trunk((0, 0, 0), pitch, flex=arch, head=head)
        root = self.rig.matrix_world @ self.p.pose["root"].head
        free = Vector((0, -0.202 + 0.112 * fold, 0.863 - 0.152 * fold))
        center = Vector(
            (
                0,
                self.hands + 0.322 * dog - 0.052 * low - 0.027 * (1 - back),
                arm_height - 0.161 * low - 0.127 * dog,
            )
        )
        self.rig.location += (free - root).lerp(center - self.shoulders(), self.plant)
        update()
        for k, s in SIDES:
            y = -0.204 + 0.801 * back - 0.091 * up - 0.039 * low + 0.032 * sin(pi * up)
            point = Vector((s * 0.128, y, heel))
            pole = unit(s * 0.115, -1 + 0.798 * back, -0.02 - 0.98 * back)
            bent_leg(self.p, k, point, pole, tilt, 0.052)
            self.ankle_targets[k] = point

    def place(self, u):
        a = self.action
        self.ankle_targets = {}
        self.rise = 0
        self.raise_arms = 0
        self.extra = 0
        self.dog = 0
        if a == "crow":
            self.trunk(
                (0, 0.161 - 0.113 * u, 0.574 + 0.092 * u),
                53 + 14 * u,
                flex=75,
                head=-45,
            )
            for k, s in SIDES:
                lift = ease(u, 0.282 if s > 0 else 0.493, 0.8 if s > 0 else 0.966)
                b = Vector((s * 0.119, 0.206, 0.189 + 0.139 * lift))
                bent_leg(
                    self.p, k, b, unit(0.468 * s, -1, -0.341), 63 + 58 * lift, 0.067
                )
                self.ankle_targets[k] = b
            return
        if a == "sun":
            self.salute(u)
            return
        quad = 1 - u if a in ("dog", "dolphin") else 0
        up = ease(u, 0.534, 1) if a == "up_flow" else 0
        elbow = a == "dolphin"
        dog = (
            u
            if a in ("dog", "dolphin")
            else 1
            if a == "three"
            else 1 - ease(u, 0, 0.534 if a == "up_flow" else 0.936)
        )
        draw = (
            ease(u, 0.457 if a == "high_knee" else 0.214, 1)
            if a in ("high_knee", "knee")
            else 0
        )
        self.dog = dog
        self.hands = -0.576
        theta = 72 - 59 * dog + 69 * up - 15 * sin(pi * up)
        heel = toe_height(theta)
        anchor = 0.597 - 0.131 * elbow - (0.138 if elbow else 0.297) * quad - 0.098 * up
        length = 0.472
        alpha = radians(43 * dog)
        sh = Vector((0, self.hands + length * sin(alpha), 0.028 + length * cos(alpha)))
        if elbow:
            sh = Vector(
                (
                    0,
                    self.hands + 0.107 * dog,
                    0.051
                    + sqrt(self.p.upper_arm_len**2 - (0.107 * dog) ** 2 - 0.050**2),
                )
            )
        # The torso and the planted leg form a second two-link chain.
        # Re-solve this triangle as the shoulders migrate over the wrists.
        v = Vector((0, anchor, heel)) - sh
        bones = self.p.bones
        torso = bones["upperarm01.L"].head_local - bones["upperleg01.L"].head_local
        torso.x = 0
        rest = degrees(atan2(-torso.y, torso.z))
        leg = 0.801
        beta = atan2(v.z, v.y) + acos(
            max(
                -1,
                min(
                    1,
                    (torso.length**2 + v.length_squared - leg**2)
                    / (2 * torso.length * v.length),
                ),
            )
        )
        pitch = (90 + degrees(beta) - rest) * (1 - quad) + (109 if elbow else 82) * quad
        pitch = pitch * (1 - up) + 61 * up
        if draw:
            pitch -= 12 * draw
        self.trunk(
            (0, 0, 0),
            pitch,
            head=-9 + 7 * dog - 39 * elbow * dog,
            flex=14 * draw - 35 * up,
        )
        self.rig.location += sh - self.shoulders()
        update()
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            if s > 0 and (draw or a in ("three", "high_knee")):
                if a == "three":
                    lift = u
                elif a == "high_knee":
                    lift = 1 - ease(u, 0, 0.445)
                else:
                    lift = 0
                angle0 = atan2(heel - hip.z, anchor - hip.y)
                angle = angle0 * (1 - draw - lift) + radians(44 * lift - 118 * draw)
                if draw:
                    # Keep the knee above the mat while crossing under the hip.
                    bend = angle - 0.083
                    knee = hip + self.p.upper_leg_len * unit(
                        s * 0.104, cos(bend), sin(bend)
                    )
                    rise = heel + 0.092 * sin(pi * draw) + 0.018 * draw - knee.z
                    rise = min(
                        self.p.lower_leg_len - 0.004,
                        max(-self.p.lower_leg_len + 0.004, rise),
                    )
                    point = knee + Vector(
                        (0, sqrt(self.p.lower_leg_len**2 - rise**2), rise)
                    )
                    bent_leg(self.p, k, point, knee - hip, theta + 17 * draw, 0.04)
                    self.ankle_targets[k] = point
                else:
                    ray = rot(degrees(angle)) @ Y
                    point = (
                        hip
                        + ray
                        * (Vector((0, anchor, heel)) - Vector((0, hip.y, hip.z))).length
                    )
                    bent_leg(
                        self.p,
                        k,
                        point,
                        rot(degrees(angle)) @ (-Z),
                        theta + 133 * lift,
                        0.05,
                    )
                    self.ankle_targets[k] = point
            else:
                if up:
                    anchor = hip.y + sqrt(0.807**2 - (hip.z - heel) ** 2)
                point = Vector((s * 0.128, anchor, heel))
                bent_leg(
                    self.p,
                    k,
                    point,
                    unit(0.056 * s, -0.65 * dog - 0.159, -1),
                    theta,
                    0.035,
                )
                self.ankle_targets[k] = point

    def arms(self, u):
        for k, s in SIDES:
            if self.action == "dolphin":
                self.brace(
                    k,
                    (s * 0.256, self.hands - 0.246, 0.028),
                    Vector((s * 0.256, self.hands, 0.051))
                    - self.joint("upperarm01", k),
                    flat_frame(s, 0) @ (-Y),
                    flat_frame(s, 0) @ (-Z),
                )
                continue
            if self.action != "sun":
                flat = flat_frame(s, 5)
                y = -0.272 if self.action == "crow" else self.hands
                self.brace(
                    k,
                    (s * 0.234, y, 0.028),
                    unit(s * 0.653, 1, -0.074),
                    flat @ (-Y),
                    flat @ (-Z),
                )
                continue
            reach = self.plant
            a = rot(-self.raise_arms)
            extension = a @ (-Z) + s * (0.069 + 0.099 * (1 - reach)) * X
            point = self.joint("upperarm01", k) + 0.458 * extension
            planted = Vector((s * 0.234, self.hands, 0.028))
            point = point.lerp(planted, reach)
            pole = (a @ Y).lerp(Y, reach) + s * 0.826 * X
            turn = (
                (a @ rot(90))
                .to_quaternion()
                .slerp(flat_frame(s, 5).to_quaternion(), self.flatten)
                .to_matrix()
            )
            self.brace(k, point, pole, turn @ (-Y), turn @ (-Z))


PATTERNS.update(dog=Dog)
