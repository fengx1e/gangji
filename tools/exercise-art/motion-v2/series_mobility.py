"""Mobility, controlled end range and balance. Coordinates are in metres."""

from math import cos, pi, sin, sqrt

from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_props import ball
from series_rig import Rig, X, Y, Z, bell_curve
from studio import update


class Movement(Rig):
    def distal(self, k, wrist, pole, face=None):
        return self.p.pose_arm_relaxed(k, wrist, unit(*pole), face)

    def sweep(self, k, direction, pole=None, length=0.476, face=None):
        d = Vector(direction).normalized()
        s = 1 if k == "L" else -1
        if pole is None:
            pole = unit(0.183 * s, d.z * -1, d.y)
        if face is None:
            face = unit(-s, 0.176, -0.25) if abs(d.x) < 0.774 else unit(0, 0, -1)
        return self.distal(k, self.joint("upperarm01", k) + d * length, pole, face)

    def open_arm(self, k, s, upper, lower, normal=None):
        arm = Vector(upper).normalized()
        fore = Vector(lower).normalized()
        wrist = (
            self.joint("upperarm01", k)
            + self.p.upper_arm_len * arm
            + self.p.lower_arm_len * fore
        )
        self.distal(
            k, wrist, arm, normal if normal is not None else unit(-s, 0.115, -0.218)
        )

    def line_leg(self, k, thigh, shin, angle=0, toe=0.056, extra=None):
        a = Vector(thigh).normalized()
        b = Vector(shin).normalized()
        hip = self.joint("upperleg01", k)
        target = hip + self.p.upper_leg_len * a + self.p.lower_leg_len * b
        pole = extra if extra is not None else a
        if a.cross(b).length < 0.009 and extra is None:
            pole = unit(0, -1, 0.185)
        bent_leg(self.p, k, target, pole, angle, toe)
        self.ankle_targets[k] = self.joint("foot", k)

    def both(self, style):
        for k, s in SIDES:
            self.loose(k, s, style)

    def seated(self, tilt=0, flex=0, head=0, extra=0):
        self.trunk((0, 0.005, 0.538), tilt, flex=flex, head=head, forward=extra)
        self.feet(self.ankles, {})

    def brace(self, k, wrist, pole, finger=-Y, face=-Z):
        sh = self.joint("upperarm01", k)
        r = Vector(wrist) - sh
        target = sh + r.normalized() * min(
            r.length, self.p.upper_arm_len + self.p.lower_arm_len - 0.0015
        )
        self.palm(k, target, pole, finger, face, True)

    def rest(self, k, s):
        wrist = self.joint("lowerleg01", k) + Vector((0.006 * s, 0.12, 0.099))
        self.brace(k, wrist, unit(0.348 * s, 0.73, -0.3), unit(0, -1, -0.3), -Z)


class Upper(Movement):
    def configure(self):
        a = self.action
        self.chair = a in (
            "chin",
            "scap",
            "thoracic",
            "extensor",
            "flexor",
            "pelvis",
            "ankle",
            "knee",
        )
        if self.chair:
            self.bench(0.139, 0.436, 0.392, 0.542)
            for k, s in SIDES:
                self.ankles[k] = Vector((0.15 * s, -0.447, 0.067))
            if a == "thoracic":
                self.pf.pad("Back rest", (0.381, 0.067, 0.462), (0, 0.164, 0.677))
            if a in ("ankle", "knee"):
                self.free_feet("L")
        if a in ("circles", "ankle"):
            self.balanced = "circuit"
            self.poses = (1, 20, 36)
        if a == "angel":
            self.pf.box(
                "Wall", (1.595, 0.042, 1.916), (0, 0.161, 0.958), mat="frame_mid"
            )
            for v in self.ankles.values():
                v.y = -0.212
        if a == "wall":
            self.pf.box(
                "Wall", (0.041, 0.877, 1.747), (0.709, 0.022, 0.874), mat="frame_mid"
            )
        if a in ("dowel", "elastic"):
            if a == "dowel":
                self.rodbar = self.move(
                    self.pf.cyl(
                        "Mobility dowel",
                        0.0145,
                        1.384,
                        (0, 0, 0),
                        (0, 90, 0),
                        mat="accent",
                    )
                )
                for k, s in SIDES:
                    self.grip(k, self.rodbar)
            else:
                from series_bands import elastic

                elastic(self.pf)
                self.rodbar = self.move(
                    self.pf.cyl("Long band", 0.0145, 1, (0, 0, 0), mat="elastic")
                )
                self.rodbar.rotation_mode = "QUATERNION"
                for k, s in SIDES:
                    self.grip(k, self.rodbar)
        if a == "supine":
            for v in self.ankles.values():
                v.y = -0.538
        if a == "sleeper":
            self.free_feet()
        if a == "thomas":
            self.free_feet()
            self.bench(0.449, 0.53, 0.473, 0.986)
        if a == "couch":
            self.free_feet()
            self.pf.box("Wall", (0.659, 0.041, 1.017), (0, 0.173, 0.512))
            self.pf.pad("Knee pad", (0.426, 0.297, 0.025), (0.13, -0.02, 0.012))
        if a == "ball":
            self.free_feet()
            self.ball, self.surface = ball(self.pf, self, 0.296, "frame")

    def place(self, u):
        a = self.action
        if self.chair:
            if a == "pelvis":
                self.seated(-13 + 25 * u, 32 - 52 * u, 2 - 5 * u)
            elif a == "scap":
                self.seated(0, -7 * u, 3 * u, 8 - 23 * u)
            elif a == "thoracic":
                self.seated(3, -37 * u, -11 * u)
            else:
                self.seated()
            if a == "chin":
                for bone, angle in zip(
                    ("neck01", "neck02", "neck03", "head"), (-13, -12, 13, 12)
                ):
                    self.p.pose[bone].rotation_quaternion = rot(
                        angle * u
                    ).to_quaternion()
                update()
            if a in ("ankle", "knee"):
                knee = self.joint("lowerleg01", "L")
                phi = -0.946 if a == "ankle" else -1.497 * u
                end = knee + Vector((0.012, 0.413 * sin(phi), -0.413 * cos(phi)))
                tilt = -22 - 25 * sin(4 * pi * u) if a == "ankle" else -78 * u
                yaw = 0.61 * cos(4 * pi * u) if a == "ankle" else 0.117
                bent_leg(self.p, "L", end, unit(0.079, -1, 0.12 + u), tilt, yaw)
                self.ankle_targets = {"L": self.joint("foot", "L")}
            return
        if a == "sleeper":
            self.trunk((0, 0, 0.197), -90, 90)
            self.feet(
                {k: Vector((0.113, -0.711, 0.162 - s * 0.101)) for k, s in SIDES},
                {"L": -56, "R": -56},
                0.067,
                0.039,
            )
        elif a == "supine":
            self.trunk((0, 0, 0.109), -90, head=3)
            self.feet(self.ankles, {})
        elif a == "thomas":
            self.trunk((0, 0, 0.642), -90, head=8)
            self.ankle_targets = {}
            self.line_leg("R", unit(-0.171, 0.356, 1), unit(-0.008, -1, -0.317), -81)
            theta = -13 - 87 * u
            self.line_leg(
                "L",
                rot(theta) @ Z,
                rot(-86 - 77 * u) @ Z,
                -82 + 81 * u,
                extra=unit(0.03, -1, 1),
            )
        elif a == "couch":
            self.trunk(
                (-0.013, -0.173 + 0.14 * u, 0.443 + 0.044 * u),
                23 * (1 - u),
                head=-8 * (1 - u),
            )
            self.ankle_targets = {
                "R": Vector((-0.136, -0.509, 0.067)),
                "L": Vector((0.144, 0.09, 0.455)),
            }
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.041, -0.02, -1), 169)
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.131, -1, 0), 0)
        elif a == "ball":
            self.trunk(
                (0, -0.08 - 0.384 * u, 0.683 - 0.252 * u),
                -70 * u,
                flex=-31 * u,
                head=-6 * u,
            )
            self.ball.location = (0, 0.041 - 0.145 * u, 0.296)
            self.ball.rotation_quaternion = rot(32 * u).to_quaternion()
            self.feet(
                {
                    k: Vector(
                        (
                            s * 0.189,
                            -0.529
                            - 0.4
                            * ease(
                                u, 0.019 if s > 0 else 0.254, 0.664 if s > 0 else 0.951
                            ),
                            0.067
                            + 0.047
                            * bell_curve((u - (0.018 if s > 0 else 0.235)) / 0.619),
                        )
                    )
                    for k, s in SIDES
                },
                {},
                0.312,
            )
        else:
            side = 25 * u if a in ("lat", "side") else 0
            flex = 21 * u if a == "upper" else -13 * u if a == "extend" else 0
            head = 18 * u if a == "upper" else 3
            forward = 16 * u if a == "upper" else 0
            self.trunk(
                (0, 0.017, 0.857 if a != "angel" else 0.823),
                0,
                yaw=-19 * u if a == "wall" else 0,
                head=head,
                side=side,
                twist=-18 * u if a == "wall" else 0,
                flex=flex,
                forward=forward,
            )
            self.feet(self.ankles, {})
            if a == "trap":
                for b in ("neck01", "neck02", "neck03", "head"):
                    self.p.pose[b].rotation_quaternion = rot(
                        8.3 * u, "Z"
                    ).to_quaternion()
                self.p.set_clavicle("L", -7 * u, 0)
            if a in ("dowel", "elastic", "extend", "lat", "side", "tricep", "angel"):
                for k, s in SIDES:
                    self.p.set_clavicle(
                        k, 14 * sin(pi * u) if a in ("dowel", "elastic") else 9 * u, 0
                    )
            update()

    def arms(self, u):
        a = self.action
        sh = self.shoulders()
        head = self.joint("head")
        if a in ("extensor", "flexor"):
            v = self.joint("upperarm01", "L") + Vector((-0.125, -0.447, -0.039))
            f = rot(12 + 56 * u) @ (-Y)
            self.palm(
                "L",
                v,
                unit(0.43, 0, -1),
                f,
                rot(12 + 56 * u) @ (Z if a == "flexor" else -Z),
                True,
            )
            self.brace(
                "R",
                v + Vector((-0.083, -0.023, -0.021 - 0.074 * u)),
                unit(-0.343, 0.075, -1),
                unit(1, 0.057, -0.26),
                unit(0.074, 1, 0.147),
            )
        elif a == "across":
            f = rot(-43 - 28 * u, "Z") @ (-Y)
            self.sweep("L", f - 0.076 * Z, unit(0.019, -1, -1))
            elbow = self.joint("lowerarm01", "L")
            self.brace(
                "R",
                elbow + Vector((-0.051, -0.053, 0.059)),
                unit(-0.236, -0.438, -1),
                unit(0.34, 0.137, 1),
                Y,
            )
        elif a == "tricep":
            self.open_arm("L", 1, (0.061 - 0.234 * u, 0.077, 1), (-0.492, 0.54, -0.836))
            self.brace(
                "R",
                self.joint("lowerarm01", "L") + Vector((-0.054, -0.062, 0.046)),
                unit(-1, -0.18, 0.781),
                unit(1, 0.22, -0.37),
                -Z,
            )
        elif a in ("side", "lat"):
            self.sweep("L", unit(-0.334 - 0.548 * u, -0.119, 1), unit(0.8, 0.64, 0.03))
            if a == "side":
                self.loose("R", -1, "hips")
            else:
                self.brace(
                    "R",
                    self.joint("wrist", "L") + Vector((-0.07, -0.024, -0.041)),
                    unit(-1, 0.35, 0.38),
                    unit(1, 0.14, 0.358),
                    -Z,
                )
        elif a == "trap":
            self.p.set_clavicle("L", -7 * u, 0)
            self.sweep("L", unit(-0.301, 0.436, -1), unit(0.354, 1, 0), 0.433)
            self.brace(
                "R",
                head + Vector((-0.043, -0.025, 0.156)),
                unit(-1, 0.216, 0.395),
                unit(1, 0.141, -0.191),
                -Z,
            )
        elif a == "upper":
            for k, s in SIDES:
                self.brace(
                    k,
                    sh + Vector((s * 0.051, -0.363 - 0.082 * u, -0.034 - 0.143 * u)),
                    unit(s, 0.08, -1),
                    unit(-s, 0.04, -0.059),
                    -Y,
                )
        elif a == "extend":
            for k, s in SIDES:
                self.sweep(
                    k,
                    rot(-s * (27 + 141 * u), "Y") @ (-Z) - 0.119 * Y,
                    unit(0.311 * s, 1, 0),
                )
        elif a == "circles":
            t = 2 * u % 1
            q = 2 * pi * 2 * (t if u < 0.5 else 1 - t)
            for k, s in SIDES:
                self.sweep(
                    k,
                    unit(s, (-0.32 - 0.693 * t) * cos(q), (0.32 + 0.693 * t) * sin(q)),
                    unit(0.31 * s, 0.747, -0.838),
                )
        elif a == "angel":
            for k, s in SIDES:
                self.open_arm(
                    k,
                    s,
                    rot(-s * (67 + 91 * u), "Y") @ (-Z),
                    unit(-0.28 * s, -0.014, 1),
                    -Y,
                )
        elif a == "wall":
            self.brace(
                "L",
                (0.639, 0.062, 1.299),
                unit(0.03, 0.447, -1),
                unit(0.21, 0.012, 1),
                X,
            )
            self.loose("R", -1, "hips")
        elif a in ("dowel", "elastic"):
            f = rot(-15 - 327 * u) @ (-Z)
            half = 0.513 + 0.06 * sin(pi * u) if a == "elastic" else 0.531
            point = sh + f * sqrt(max(0.01, 0.516**2 - (half - 0.183) ** 2))
            self.rodbar.location = point
            if a == "elastic":
                self.rodbar.rotation_quaternion = Z.rotation_difference(X)
                self.rodbar.scale.z = 2 * half + 0.075
            for k, s in SIDES:
                self.attach(k, point + half * s * X, s * X, f, unit(s, 0.041, -0.117))
        elif a == "sleeper":
            self.open_arm(
                "L", 1, (1, 0.076, 0.026), unit(0.033, -0.911 * u, 1 - 0.58 * u)
            )
            self.brace(
                "R",
                self.joint("wrist", "L") + Vector((-0.041, 0.063, 0.054)),
                unit(0.338, 0.682, 0.173),
                unit(1, -0.157, -0.319),
                -Z,
            )
        elif a in ("supine", "ball"):
            f = rot(-86 * u) @ Z if a == "supine" else rot(-74 - 91 * u) @ (-Z)
            if a == "ball":
                f = rot(-91 * u) @ f
            for k, s in SIDES:
                self.sweep(k, f + X * s * 0.054, unit(0.582 * s, -0.169, -0.711))
        elif a == "thoracic":
            self.both("ears")
        elif a == "scap":
            self.both("sides")
        elif a == "thomas":
            for k, s in SIDES:
                knee = self.joint("lowerleg01", "R")
                self.brace(
                    k,
                    knee + Vector((s * 0.099, 0.019, -0.052)),
                    unit(s, -0.4, -0.24),
                    unit(-s, 0.061, 0.283),
                    -Y,
                )
        elif a == "couch":
            self.both("hips")
        elif self.chair:
            for k, s in SIDES:
                if k == "L" and a == "knee":
                    self.loose(k, s, "sides")
                else:
                    self.rest(k, s)
        else:
            raise ValueError(a)


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params.get("pattern", "upper")](scene, pose, body, ex)


PATTERNS = {"upper": Upper}


class Hip(Movement):
    def configure(self):
        a = self.action
        self.free_feet()
        if a in (
            "sweep",
            "walk",
            "spider",
            "world",
            "switch",
            "hip_orbit",
            "rock",
            "worm",
            "bridge",
            "mermaid",
        ):
            self.balanced = "circuit"
            self.poses = (1, 23, 68)
        if a == "switch":
            self.poses = (1, 23, 46)
        if a == "worm":
            self.poses = (1, 18, 44)
        if a == "bridge":
            self.poses = (1, 29, 47)
        if a in ("lizard", "cat", "frog", "kneeling", "hip_flexor", "pigeon", "child"):
            self.pf.pad("Knee mat", (0.826, 0.846, 0.012), (0, 0.093, -0.006))
        self.hands = "hips"

    def place(self, u):
        a = self.action
        self.ankle_targets = {}
        self.hands = "hips"
        if a in ("switch", "rock", "mermaid"):
            t = sin(2 * pi * u)
            r = cos(2 * pi * u) if a == "switch" else t
            if a == "mermaid":
                r = 1
            self.turn = t
            self.trunk(
                (0, 0.047, 0.143),
                -12 if a != "mermaid" else 2,
                side=-27 * t if a == "mermaid" else 0,
                yaw=13 * r,
            )
            for k, s in SIDES:
                hip = self.joint("upperleg01", k)
                if a == "rock":
                    point = Vector((s * 0.325, -0.433, 0.083))
                    tilt = -17
                    pole = unit(0.955 * r, -0.426, 1 - 0.931 * r * r)
                else:
                    right = s * r
                    knee = hip + 0.395 * unit(
                        0.748 * r + 0.254 * s,
                        -0.791 + 0.532 * right,
                        0.889 * (1 - r * r) - 0.063,
                    )
                    shin = unit(
                        -0.788 * r + 0.083 * s,
                        0.206 + 1.079 * right,
                        -1.104 * (1 - r * r),
                    )
                    point = knee + 0.416 * shin
                    point.z = 0.085
                    pole = (knee - hip).normalized()
                    tilt = -21 - 36 * right
                bent_leg(self.p, k, point, pole, tilt, 0.145 + 1.174 * s * r)
                self.ankle_targets[k] = self.joint("foot", k)
        elif a == "hip_orbit":
            angle = 4 * pi * (u if u < 0.5 else 1 - u)
            self.trunk(
                (0.11 * sin(angle), 0.017 + 0.107 * cos(angle), 0.791),
                -13 * cos(angle),
                -11 * sin(angle),
            )
            self.feet(self.ankles, {}, 0.286, 0.173)
        elif a == "frog":
            self.trunk((0, -0.135 + 0.259 * u, 0.316), 83, head=-13)
            for k, s in SIDES:
                b = Vector((0.467 * s, 0.422, 0.072))
                bent_leg(self.p, k, b, unit(s, -0.668, -0.477), 116, 1.166)
                self.ankle_targets[k] = b
        elif a in ("kneeling", "hip_flexor"):
            self.trunk((0, 0.012 - 0.153 * u, 0.474 - 0.064 * u), -3 * u, head=2 * u)
            self.feet(
                {
                    "L": Vector((0.156, 0.396, 0.093)),
                    "R": Vector((-0.152, -0.489, 0.067)),
                },
                {"L": 132},
                0.127,
            )
        elif a == "pigeon":
            self.trunk((0, 0.019, 0.194 - 0.063 * u), 19 + 47 * u, head=-4, flex=8 * u)
            self.feet(
                {
                    "L": Vector((-0.06, -0.215, 0.083)),
                    "R": Vector((-0.113, 0.767, 0.081)),
                },
                {"L": -33, "R": 128},
                0.355,
            )
            bent_leg(
                self.p, "L", self.ankle_targets["L"], unit(1, -1, -0.356), -17, 1.64
            )
        elif a == "quad":
            self.trunk((-0.056, 0.02, 0.845), 3 - 3 * u)
            self.ankle_targets = {"R": Vector((-0.094, -0.021, 0.067))}
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.06, -1, 0), 0)
            self.line_leg(
                "L",
                unit(0.14, 0.032 + 0.194 * u, -1),
                rot(99 + 43 * u) @ (-Z),
                106 + 41 * u,
            )
        elif a == "side":
            self.trunk(
                (-0.271 * u, 0.042 + 0.122 * u, 0.788 - 0.235 * u),
                11 + 21 * u,
                head=-6 * u,
            )
            self.feet(
                {k: Vector((s * 0.407, -0.034, 0.067)) for k, s in SIDES},
                {},
                0.437,
                0.28,
            )
        elif a in ("hamstring", "sweep"):
            self.active = "L" if a == "hamstring" or u < 0.5 else "R"
            t = u * 2 % 1
            d = u if a == "hamstring" else window(t, 0.157, 0.426, 0.61, 0.878)
            step = 1 if a == "hamstring" else window(t, 0, 0.16, 0.82, 1)
            self.depth = d
            self.trunk(
                (0, 0.043 + 0.127 * d, 0.795 - 0.175 * d), 13 + 57 * d, head=-7 * d
            )
            self.feet(
                {
                    k: Vector(
                        (
                            0.131 * s,
                            -0.047 - (0.189 + 0.084 * d) * step,
                            0.067 + 0.032 * step,
                        )
                    )
                    if k == self.active
                    else Vector((0.131 * s, 0.067, 0.067))
                    for k, s in SIDES
                },
                {self.active: -38 * step},
                0.082,
            )
        elif a in ("four", "hug", "hamstring_up", "twist"):
            self.trunk(
                (0, 0, 0.109),
                -90,
                head=6 if a != "twist" else 0,
                twist=17 * u if a == "twist" else 0,
            )
            for k, s in SIDES:
                if a == "twist" and s > 0:
                    turn = rot(-84 * u, "Y")
                    self.line_leg(
                        k,
                        turn @ unit(0, 0.283, 1),
                        turn @ unit(0, -1, -0.287),
                        -51,
                        extra=turn @ Z,
                    )
                elif a == "hamstring_up" and s > 0:
                    axis = rot(-57 - 51 * u) @ (-Y)
                    self.line_leg(
                        k,
                        axis,
                        axis - 0.087 * Y,
                        -91 - 25 * u,
                        extra=unit(0.05, 0.682, 0.671),
                    )
                elif a in ("twist", "hamstring_up"):
                    self.line_leg(
                        k,
                        unit(-0.039, -1, 0.04),
                        unit(-0.016, -1, -0.093),
                        -66,
                        extra=Z,
                    )
                elif a == "four" and s > 0:
                    self.line_leg(
                        k,
                        unit(0.708, -0.235 + 0.372 * u, 0.721),
                        unit(-1, -0.13, 0.293),
                        -61,
                        0.942,
                    )
                else:
                    self.line_leg(
                        k,
                        unit(0.117 * s, -0.668 + 0.984 * u, 1),
                        unit(0.037 * s, -1, -0.877 + 0.475 * u),
                        -44 - 29 * u,
                    )
        elif a in ("butterfly", "wide"):
            self.trunk(
                (0, 0, 0.138),
                4 + (28 if a == "butterfly" else 48) * u,
                flex=8 * u,
                head=6 * u,
            )
            for k, s in SIDES:
                if a == "butterfly":
                    b = Vector((0.046 * s, -0.341, 0.093))
                    bent_leg(
                        self.p,
                        k,
                        b,
                        unit(s, -0.38, 0.496 - 0.477 * u),
                        -21,
                        -s * 0.094 + 0.394,
                    )
                else:
                    b = self.joint("upperleg01", k) + unit(s, -0.62, -0.062) * 0.801
                    bent_leg(self.p, k, b, unit(0.047 * s, -0.084, 1), -64, 0.894)
                self.ankle_targets[k] = self.joint("foot", k)
        elif a == "cat":
            self.trunk((0, 0, 0.471), 66 + 48 * u, flex=48 - 95 * u, head=32 - 69 * u)
            self.feet(
                {k: Vector((s * 0.142, 0.397, 0.083)) for k, s in SIDES},
                {"L": 132, "R": 132},
                0.078,
            )
        elif a in ("cobra", "extend_floor", "child"):
            if a == "child":
                self.trunk(
                    (0, 0.201 + 0.122 * u, 0.346 - 0.139 * u),
                    48 + 32 * u,
                    flex=19 * u,
                    head=1,
                )
                self.feet(
                    {k: Vector((s * 0.09, 0.402, 0.083)) for k, s in SIDES},
                    {"L": 124, "R": 124},
                    1.186,
                    0.016,
                )
            else:
                d = u if a == "extend_floor" else 0.815 * u
                self.trunk(
                    (0, 0, 0.103 + 0.017 * d), 84 - 23 * d, flex=-42 * d, head=-14 * d
                )
                self.feet(
                    {k: Vector((s * 0.107, 0.774, 0.081)) for k, s in SIDES},
                    {"L": 164, "R": 164},
                    0.169,
                    0.043,
                )
        elif a == "bridge":
            d = window(u, 0, 0.247, 0.714, 1)
            self.arc = window(u, 0.218, 0.448, 0.536, 0.716)
            self.trunk(
                (0, -0.086 * d, 0.126 + 0.329 * d),
                -27 - 51 * d,
                roll=-31 * self.arc,
                twist=-26 * self.arc,
            )
            self.feet({k: Vector((s * 0.166, -0.467, 0.067)) for k, s in SIDES}, {})
        elif a in ("spider", "world"):
            t = 2 * u % 1
            self.active = "L" if u < 0.5 else "R"
            self.drop = d = window(t, 0, 0.276, 0.761, 1)
            self.arc = window(t, 0.315, 0.545, 0.588, 0.832) if a == "world" else 0
            sign = 1 if u < 0.5 else -1
            self.trunk(
                (0.049 * d * sign, -0.105 * d, 0.42 - 0.064 * d),
                73 - 4 * d,
                -26 * self.arc * sign,
                twist=31 * self.arc * sign,
                head=-12,
            )
            for k, s in SIDES:
                step = d if k == self.active else 0
                b = Vector(
                    (
                        s * (0.142 + 0.199 * step),
                        0.769 - 0.116 * d - 1.246 * step,
                        0.162 - 0.094 * step + 0.119 * bell_curve(step),
                    )
                )
                bent_leg(
                    self.p,
                    k,
                    b,
                    unit(s * (0.106 + 0.963 * step), -0.652, -1 + 1.808 * step),
                    74 * (1 - step),
                    0.132 + 0.17 * step,
                )
                self.ankle_targets[k] = self.joint("foot", k)
        elif a == "walk":
            t = 2 * u % 1
            self.active = "L" if u < 0.5 else "R"
            self.drop = d = window(t, 0.043, 0.341, 0.603, 0.946)
            self.trunk((-0.051 * d * (1 if u < 0.5 else -1), 0.021, 0.853), -7 * d)
            for k, s in SIDES:
                if k == self.active:
                    self.line_leg(
                        k, rot(-116 * d) @ (-Z), unit(0.06 * s, 0.109, -1), 22 * d
                    )
                else:
                    self.ankle_targets[k] = self.ankles[k]
                    bent_leg(self.p, k, self.ankles[k], unit(0.092 * s, -1, 0), 0)
        elif a == "worm":
            self.hinge = d = window(u, 0, 0.165, 0.815, 1)
            self.long = t = window(u, 0.156, 0.451, 0.541, 0.829)
            self.trunk(
                (0, 0.119 * d - 0.776 * t, 0.854 - 0.081 * d - 0.347 * t),
                117 * d - 38 * t,
                flex=18 * (d - t),
                head=-11 * d,
            )
            self.feet(
                {k: Vector((0.13 * s, 0, 0.067 + 0.094 * t)) for k, s in SIDES},
                {"L": 64 * t, "R": 64 * t},
            )
        else:
            raise ValueError(a)

    def arms(self, u):
        a = self.action
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            if a in ("switch", "rock"):
                self.brace(
                    k,
                    (s * 0.29, 0.248, 0.061),
                    unit(s, 0.476, -0.209),
                    unit(0.191 * s, 1, -0.15),
                    -Z,
                )
            elif a == "mermaid":
                q = max(0, s * self.turn)
                self.sweep(
                    k,
                    rot(-s * (18 + 189 * q), "Y") @ (-Z) + 0.141 * Y,
                    unit(0.36 * s, 0.87, -0.128),
                    0.457,
                )
            elif a == "frog":
                self.brace(
                    k,
                    (s * 0.212, -0.675, 0.062),
                    unit(0.237 * s, 0.091, -1),
                    unit(-s * 0.207, -1, -0.15),
                )
            elif a == "pigeon":
                self.brace(
                    k, (s * 0.272, -0.391 - 0.271 * u, 0.065), unit(s, 0.153, -0.314)
                )
            elif a == "quad" and k == "L":
                foot = self.joint("foot", k)
                self.brace(
                    k,
                    foot + Vector((0.055, -0.051, 0.018)),
                    unit(s * 0.53, 0.95, -0.28),
                    unit(-0.24, 0.726, -1),
                    -X,
                )
            elif a == "hamstring":
                self.brace(
                    k,
                    self.joint("lowerleg01", "R") + Vector((0.109 * s, 0.061, 0.119)),
                    unit(0.528 * s, 0.067, -1),
                    unit(0, -1, -0.43),
                    -Z,
                )
            elif a == "sweep":
                q = 2 * u % 1
                self.sweep(k, rot(41 - 129 * q) @ (-Z) + 0.218 * s * X)
            elif a == "twist":
                if k == "L":
                    self.sweep(k, X - 0.079 * Z, unit(0, -1, -1), face=-Z)
                else:
                    self.brace(
                        k,
                        self.joint("lowerleg01", "L") - 0.069 * X,
                        unit(-1, -0.317, -0.713),
                        -Y,
                        -Z,
                    )
            elif a in ("hug", "four", "hamstring_up", "walk"):
                side = (
                    "R"
                    if a == "four"
                    else k
                    if a == "hug"
                    else "L"
                    if a == "hamstring_up"
                    else self.active
                )
                point = self.joint("lowerleg01", side) + Vector(
                    (s * 0.108, 0.047, -0.052)
                )
                if a == "walk":
                    point = point.lerp(
                        sh + unit(s * 0.247, -0.124, -1) * 0.47, 1 - self.drop
                    )
                self.brace(
                    k, point, unit(s, 0.026, -0.341), unit(-s, -0.187, 0.058), -Y
                )
            elif a == "butterfly":
                self.brace(
                    k,
                    self.joint("foot", k) + Vector((0.057 * s, 0.072, 0.067)),
                    unit(s, 0.068, -0.948),
                    -Y,
                    -Z,
                )
            elif a == "wide":
                self.sweep(
                    k, unit(0.375 * s, -1, -0.536), unit(0.477 * s, -0.085, -1), face=-Z
                )
            elif a in ("cat", "child", "cobra", "extend_floor"):
                y = -0.484 if a == "cat" else -0.641 if a == "child" else -0.322
                self.brace(
                    k,
                    (s * 0.213, y, 0.063),
                    unit(s * 0.453, 1, -0.132),
                    unit(s * 0.117, -1, -0.214),
                )
            elif a == "bridge":
                point = Vector((s * 0.224, 0.329, 0.061))
                if s > 0:
                    point = point.lerp(sh + unit(-0.526, 0.541, 1) * 0.471, self.arc)
                self.brace(
                    k, point, unit(0.49 * s, 1, 0.2), unit(s * 0.525, 1, -0.162), -Z
                )
            elif a in ("world", "spider"):
                point = Vector((s * 0.208, -0.489, 0.064))
                q = self.arc if k == self.active else 0
                point = point.lerp(sh + unit(0.34 * s, 0, 1) * 0.474, q)
                self.brace(
                    k,
                    point,
                    unit(s * 0.312, 0.817, -0.171),
                    unit(s * 0.121, -1, -0.194 + q),
                    -Z,
                )
            elif a == "worm":
                t = self.long
                point = Vector(
                    (s * 0.189, -0.47 - 0.643 * t - 0.125 * s * sin(6 * pi * t), 0.06)
                )
                point = point.lerp(
                    sh + unit(0.243 * s, -0.167, -1) * 0.475, 1 - self.hinge
                )
                self.brace(
                    k,
                    point,
                    unit(0.221 * s, 1, -0.097),
                    unit(0.04 * s, -1, -1 + self.hinge * 0.751),
                    -Z,
                )
            else:
                self.loose(k, s, self.hands)


PATTERNS.update(hip=Hip)


class Balance(Movement):
    def configure(self):
        from series_bells import kettlebell

        a = self.action
        self.tool = self.params.get("load", "none")
        self.tools = {}
        self.roll = a == "roll"
        self.step = a == "step"
        self.halo = a == "halo"
        self.free_feet()
        if self.roll or self.step:
            self.rise = 0.302 if self.step else 0.171 if self.tool != "none" else 0.0
            if self.rise:
                y = -0.376 if self.step else -0.021
                self.gear.platform(self.rise, y, (0.606, 0.399 if self.step else 0.31))
                self.pf.box(
                    "Block",
                    (0.581, 0.38 if self.step else 0.288, self.rise - 0.047),
                    (0, y, (self.rise - 0.047) * 0.5),
                    mat="frame_mid",
                )
            if self.step:
                self.balanced = tuple(window(t, 0, 26, 56, 89) for t in range(90))
        if self.halo:
            self.poses = (1, 19, 38)
        if self.tool == "bell":
            if self.step:
                for k, s in SIDES:
                    root, handle, _ = kettlebell(self, "Side load")
                    self.tools[k] = root
                    self.grip(k, handle, root)
            else:
                root, handle, horns = kettlebell(self, "Weight", True)
                self.tools["C"] = root
                for k, s in SIDES:
                    self.grip(k, horns[k] if self.halo else handle, root)
        if self.tool == "bar":
            from bar_motion import barbell

            self.tools["C"] = self.move(barbell(self.gear, "barbell", 0.215, 0.117)[0])
            for k, s in SIDES:
                g = self.gear.grips[k]
                self.grip(k, g.surface, g.carrier)
        if self.tool == "db":
            if self.halo:
                from series_props import cradle

                self.gear.dumbbell("L")
                root = self.move(self.gear.grips.pop("L").carrier)
                self.tools["C"] = root
                for k, s in SIDES:
                    cradle(self.p, k, 0.43)
            else:
                for k, s in SIDES:
                    self.gear.dumbbell(k)
                    g = self.gear.grips[k]
                    self.grip(k, g.surface, g.carrier)
                    self.tools[k] = self.move(g.carrier)
        if a in ("calf", "soleus", "test"):
            self.wall = -0.812 if a != "test" else -0.672
            self.pf.box(
                "Wall",
                (0.741, 0.04, 1.646 if a != "test" else 0.812),
                (0, self.wall, 0.823 if a != "test" else 0.406),
                mat="frame_mid",
            )
        if a in ("swing", "support"):
            self.pf.box(
                "Hand brace",
                (0.042, 0.617, 1.594),
                (-0.659, 0.036, 0.797),
                mat="frame_mid",
            )
        if a == "touch":
            self.balanced = "circuit"
            self.poses = (14, 46, 76)
        if a == "down":
            self.gear.platform(0.203, 0, (0.357, 0.387), 0.153)
            self.pf.box("Step", (0.345, 0.374, 0.168), (0.153, 0, 0.084))

    def place(self, u):
        a = self.action
        self.ankle_targets = {}
        if self.roll:
            d = ease(u, 0.149, 1)
            self.trunk(
                (0, 0.024 + 0.179 * d, 0.859 - 0.033 * d + self.rise),
                88 * d,
                flex=53 * ease(u, 0.082, 0.918),
                head=32 * ease(u, 0, 0.323),
            )
            self.feet(
                {k: Vector((s * 0.119, -0.029, self.rise + 0.067)) for k, s in SIDES},
                {},
                0.105,
            )
            return
        if self.halo:
            self.stand()
            return
        if a in ("calf", "soleus", "test"):
            if a == "test":
                self.trunk((0, -0.049 - 0.228 * u, 0.476 - 0.097 * u), 8 + 11 * u)
                self.feet(
                    {
                        "L": Vector((0.156, -0.451, 0.067)),
                        "R": Vector((-0.154, 0.326, 0.097)),
                    },
                    {"R": 124},
                )
            else:
                h = 0.768 - 0.063 * u if a == "calf" else 0.716 - 0.107 * u
                self.trunk((0, -0.079 - 0.147 * u, h), 17 + 9 * u)
                self.feet(
                    {
                        "L": Vector((0.139, 0.206 if a == "calf" else 0.142, 0.067)),
                        "R": Vector((-0.126, -0.48, 0.067)),
                    },
                    {},
                    0.093,
                )
            return
        if self.step:
            self.trunk(
                (0.069 * u, 0.024 - 0.317 * u, 0.77 + 0.38 * u),
                17 * (1 - u),
                head=-7 * (1 - u),
            )
            self.ankle_targets["L"] = Vector((0.115, -0.316, 0.369))
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.15, -1, 0), 0)
            a1 = rot(15 - 104 * u) @ (-Z)
            a2 = rot(31 - 32 * u) @ (-Z)
            self.line_leg("R", a1, a2, 21 * u, extra=unit(-0.084, -1, 0.051))
            return
        if a == "down":
            self.trunk((0.046, 0.025 + 0.089 * u, 1.054 - 0.168 * u), 17 * u)
            self.feet(
                {
                    "L": Vector((0.11, -0.024, 0.27)),
                    "R": Vector((-0.115, -0.149, 0.295 - 0.182 * u)),
                },
                {"R": -17},
            )
            return
        if a == "tandem":
            self.trunk((0, 0.035, 0.839), 0)
            self.feet(
                {
                    k: Vector(
                        (
                            s * (0.137 - 0.13 * u),
                            -0.029 - 0.131 * u * s,
                            0.067 + 0.04 * bell_curve(u),
                        )
                    )
                    for k, s in SIDES
                },
                {},
                0.111,
                0.012,
            )
            return
        self.trunk(
            (-0.061, 0.021, 0.822 if a == "touch" else 0.848), 3 if a == "swing" else 0
        )
        self.ankle_targets["R"] = Vector((-0.105, -0.031, 0.067))
        bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.127, -1, 0), 0)
        if a == "swing":
            t = -73 + 123 * u
            self.line_leg(
                "L", rot(t) @ (-Z), rot(t + 14) @ (-Z), t + 13, extra=rot(t) @ (-Y)
            )
        elif a == "touch":
            q = (u * 3) % 1
            f = rot(90 * int(u * 3), "Z") @ (-Y)
            self.ankle_targets["L"] = (
                Vector((0.12, -0.047, 0.231))
                + 0.273 * bell_curve(q) * f
                - 0.129 * bell_curve(q) * Z
            )
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.054, -1, 0.121), 13)
        else:
            self.line_leg(
                "L",
                rot(-u * (44 if a == "support" else 91)) @ (-Z),
                rot(4 + 31 * u) @ (-Z),
                9 + 21 * u,
                extra=-Y,
            )

    def arms(self, u):
        from series_rig import along

        a = self.action
        if self.halo:
            root = self.tools["C"]
            t = 2 * pi * u
            q = 0.5 - 0.5 * cos(t)
            head = self.joint("head")
            center = head + Vector(
                (0.226 * sin(t), -0.244 * cos(t), -0.208 + 0.336 * sin(pi * u))
            )
            axis = rot(32 * sin(t), "Z") @ X
            if self.tool == "bell":
                along(root, center, axis, Z)
                for k, s in SIDES:
                    point = center + root.rotation_quaternion @ Vector(
                        (s * 0.101, 0, -0.065)
                    )
                    self.attach(
                        k,
                        point,
                        root.rotation_quaternion @ unit(-s * 0.29, 0, -1),
                        unit(-0.142 * s, -1 + 0.216 * q, 0.176),
                        unit(s, 0.105, -1 + 1.594 * q),
                    )
            else:
                along(root, center, axis, -Z)
                for k, s in SIDES:
                    self.brace(
                        k,
                        center + s * 0.143 * axis - 0.056 * Z,
                        unit(s, 0.074, -1 + 1.65 * q),
                        unit(-s * 0.17, -0.331, 1),
                        -axis * s,
                    )
        elif self.roll and self.tool in ("bell", "bar"):
            center = self.shoulders() + Vector((0, -0.198 + 0.154 * u, -0.508))
            along(self.tools["C"], center, X, -Z)
            for k, s in SIDES:
                self.attach(
                    k,
                    center + s * (0.055 if self.tool == "bell" else 0.215) * X,
                    s * X,
                    unit(0, -0.29, -1),
                    unit(0.37 * s, 1, 0.15),
                )
        else:
            for k, s in SIDES:
                if k in self.tools:
                    point, axis = self.fk(
                        k, s, unit(0.36 * s, -0.082, -1), unit(0.104 * s, -0.168, -1)
                    )
                    along(self.tools[k], point, axis, -Z)
                elif self.roll:
                    self.sweep(k, unit(0.137 * s, -0.14, -1))
                elif a in ("calf", "soleus", "test"):
                    self.brace(
                        k,
                        (s * 0.214, self.wall + 0.078, 0.744 if a == "test" else 1.165),
                        unit(s, 0.024, -1),
                        unit(0, -0.159, 1),
                        -Y,
                    )
                elif a in ("support", "swing") and s < 0:
                    self.brace(
                        k, (-0.603, -0.067, 1.226), unit(-0.024, 0.71, -1), Z, -X
                    )
                elif a == "step":
                    self.sweep(
                        k,
                        unit(0.167 * s, -0.14 + s * (0.63 - 1.43 * u), -1),
                        length=0.422,
                    )
                elif a in ("down", "tandem", "touch"):
                    self.sweep(k, unit(s, -0.136, -0.328))
                else:
                    self.loose(k, s, "hips")


PATTERNS.update(balance=Balance)


class Roller(Movement):
    def configure(self):
        self.free_feet()
        self.root = self.move(self.pf.empty("Moving roller"))
        self.root.rotation_mode = "QUATERNION"
        if self.action == "sole":
            self.device = self.pf.sphere(
                "Massage ball", 0.04, mat="accent", parent=self.root
            )
        else:
            w = 0.464 if self.action != "inner" else 0.352
            self.device = self.pf.cyl(
                "Foam roll",
                0.081,
                w,
                (0, 0, 0),
                (0, 90, 0),
                mat="frame",
                parent=self.root,
            )
            for s in (-1, 1):
                self.pf.cyl(
                    "End band",
                    0.082,
                    0.024,
                    (s * (w / 2 - 0.027), 0, 0),
                    (0, 90, 0),
                    mat="accent",
                    parent=self.root,
                )
                self.pf.cyl(
                    "Core",
                    0.044,
                    0.004,
                    (s * w / 2, 0, 0),
                    (0, 90, 0),
                    mat="grip",
                    parent=self.root,
                )

    def place(self, u):
        a = self.action
        q = u - 0.5
        self.ankle_targets = {}
        if a == "sole":
            self.trunk((-0.057, 0.01, 0.837), 4)
            self.feet(
                {
                    "L": Vector((0.149, -0.218 + 0.339 * q, 0.153)),
                    "R": self.ankles["R"],
                },
                {},
            )
            self.root.location = (0.145, -0.281 + 0.168 * q, 0.04)
            self.root.rotation_quaternion = rot(-241 * q).to_quaternion()
            return
        x = 0
        if a in ("quad", "inner"):
            y = 0.205 + 0.107 * q
            if a == "inner":
                x = 0.349 + 0.104 * q
                y = 0.019
            self.trunk(
                (
                    0.215 * q if a == "inner" else 0,
                    0.215 * q if a == "quad" else 0,
                    0.288,
                ),
                84,
                head=-14,
            )
            for k, s in SIDES:
                if s > 0 and a == "inner":
                    self.line_leg(
                        k, unit(1, -0.108, -0.079), unit(0.013, 1, -0.29), 121, 0.427
                    )
                elif a == "inner":
                    self.line_leg(
                        k, unit(0.036 * s, 1, -0.272), unit(0.034 * s, 1, -0.112), 124
                    )
                else:
                    self.line_leg(
                        k, unit(0.051 * s, 1, -0.067), unit(0.051 * s, 1, 0.25), 136
                    )
        elif a in ("hamstring", "calf", "glute"):
            y = (
                -0.223 if a == "hamstring" else -0.571 if a == "calf" else 0
            ) + 0.096 * q
            self.trunk(
                (
                    0,
                    0.192 * q,
                    0.277 if a == "glute" else 0.258 if a == "hamstring" else 0.218,
                ),
                -48 if a != "glute" else -32,
                roll=11 if a == "glute" else 0,
            )
            for k, s in SIDES:
                if a == "glute" and s > 0:
                    self.line_leg(
                        k,
                        unit(0.832, -0.779, 0.33),
                        unit(-1, -0.386, 0.295),
                        -36,
                        0.922,
                    )
                elif (a == "glute" or a == "calf") and s < 0:
                    pos = Vector((-0.217, -0.537, 0.068))
                    bent_leg(self.p, k, pos, unit(-0.14, -0.41, 1), 0)
                    self.ankle_targets[k] = pos
                else:
                    v = unit(0.026 * s, -1, -0.036)
                    self.line_leg(k, v, v, -57, extra=Z)
        elif a in ("outer", "lat"):
            y = (-0.193 if a == "outer" else 0.312) + 0.121 * q
            self.trunk((0, 0.242 * q, 0.322 if a == "outer" else 0.247), -85, -90)
            for k, s in SIDES:
                if s > 0 and a == "outer":
                    point = Vector((-0.245, -0.434, 0.067))
                    bent_leg(self.p, k, point, unit(-1, 0.093, 0.812), 0)
                else:
                    h = self.joint("upperleg01", k)
                    point = h + unit(0.075 * s, -1, -0.138) * 0.799
                    bent_leg(self.p, k, point, -X, -68)
                self.ankle_targets[k] = self.joint("foot", k)
        elif a in ("back", "thoracic_roll"):
            d = u if a == "thoracic_roll" else 0
            y = 0.273 if a == "thoracic_roll" else 0.292 + 0.101 * q
            self.trunk(
                (
                    0,
                    0 if a == "thoracic_roll" else 0.202 * q,
                    0.123 if a == "thoracic_roll" else 0.184,
                ),
                -54 if a == "thoracic_roll" else -75,
                flex=-49 * d,
                head=7 - 21 * d,
            )
            self.feet({k: Vector((s * 0.171, -0.542, 0.067)) for k, s in SIDES}, {})
        else:
            raise ValueError(a)
        self.root.location = (x, y, 0.081)
        self.root.rotation_quaternion = (
            rot(90 if a == "inner" else 0, "Z") @ rot(-74 * q, "X")
        ).to_quaternion()

    def arms(self, u):
        a = self.action
        for k, s in SIDES:
            if a in ("quad", "inner"):
                self.brace(k, (s * 0.193, -0.704, 0.056), unit(0.116 * s, 0.317, -1))
            elif a in ("hamstring", "calf", "glute"):
                self.brace(
                    k,
                    (s * 0.248, 0.381, 0.061),
                    unit(s * 0.417, 1, -0.418),
                    unit(0.228 * s, 1, -0.126),
                    -Z,
                )
            elif a in ("lat", "outer"):
                if s < 0 and a == "lat":
                    self.sweep(k, Y - 0.137 * Z)
                elif s > 0 and a == "outer":
                    self.loose(k, s, "hips")
                else:
                    self.brace(
                        k, (-0.328, 0.398, 0.065), unit(0.121, 0.213, -1), -X, -Z
                    )
            elif a == "sole":
                self.loose(k, s, "hips")
            else:
                self.loose(k, s, "ears")


PATTERNS.update(roller=Roller)
