"""Resistance bands that follow the evaluated attachment points."""

from math import cos, pi, radians, sin
from types import MethodType

from assemblies import RADIUS, line
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Matrix, Vector
from props import _make_mat
from rigging import SIDES
from series_rig import Rig, X, Y, Z, bell_curve
from studio import update


def elastic(pf):
    pf.mats["elastic"] = _make_mat(
        "Woven resistance band", (0.015, 0.281, 0.311, 1.0), roughness=0.54
    )


def eyelet(pf, x, y, z, h=None):
    h = h or z + 0.117
    pf.box("Band anchor", (0.064, 0.071, h), (x, y, h / 2), mat="frame_mid")
    pf.box("Anchor foot", (0.384, 0.316, 0.037), (x, y, 0.019))
    pf.box("Adjustable sleeve", (0.081, 0.087, 0.083), (x, y, z), mat="steel")
    pf.box("Loop stop", (0.082, 0.089, 0.013), (x, y, z + 0.032), mat="accent")
    return Vector((x, y, z))


class Belt:
    def __init__(self, pf, count=14, width=0.059):
        elastic(pf)
        self.parts = []
        for i in range(count):
            o = pf.box("Woven band", (width, 0.005, 1), mat="elastic", bevel=0.0014)
            o.rotation_mode = "QUATERNION"
            self.parts.append(o)

    def draw(self, points, width):
        if len(points) != len(self.parts) + 1:
            raise ValueError("Band segments do not match attachment points")
        for i, o in enumerate(self.parts):
            a, b = points[i : i + 2]
            z = (b - a).normalized()
            y = z.cross(width).normalized()
            x = y.cross(z)
            if x.length < 0.01 or (b - a).length < 0.00001:
                raise ValueError("Collapsed resistance loop")
            o.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()
            o.location = (a + b) * 0.5
            o.scale.z = (b - a).length + 0.002

    def wrap(self, actor, ankles=False):
        centers = []
        axes = []
        for k, s in SIDES:
            a = actor.joint("upperleg01", k)
            b = actor.joint("lowerleg01", k)
            c = actor.joint("foot", k)
            centers.append(c.lerp(b, 0.167) if ankles else b.lerp(a, 0.24))
            axes.append(b - c if ankles else a - b)
        right = (centers[0] - centers[1]).normalized()
        width = (axes[0] + axes[1]).normalized()
        front = right.cross(width).normalized()
        r = 0.053 if ankles else 0.087
        points = []
        for a, sign in zip(centers, (1, -1)):
            for i in range(7):
                t = pi * i / 6
                points.append(a + r * sign * (right * sin(t) + front * cos(t)))
        self.draw(points + [points[0]], width)


class Handles(Rig):
    def configure(self):
        elastic(self.pf)
        self.sticks = {}
        self.webbing = {}
        self.ties = {}
        self.extra = {}
        self.one = self.params.get("one", False)
        a = self.action
        self.common = a in ("chop", "pallof")
        self.grounded = a in (
            "curl",
            "lateral",
            "overhead",
            "shrug",
            "kick",
            "morning",
            "rdl",
        )
        self.across = a == "apart"
        if self.grounded:
            w = self.width
            self.pf.box(
                "Underfoot strap",
                (0.138 if self.one else 2 * w + 0.141, 0.046, 0.004),
                (w if self.one else 0, -0.094, 0.002),
                mat="elastic",
                bevel=0.001,
            )
        elif not self.across:
            where = {
                "through": (0, 0.895, 0.195),
                "row": (0, -1.188, 1.096),
                "face": (0, -1.207, 1.917),
                "kneel": (0, -0.722, 1.843),
                "sit": (0, -0.524, 1.627),
                "pullover": (0, -1.202, 2.014),
                "down": (0, -1.116, 2.177),
                "chop": (-1.109, -0.339, 1.118),
                "pallof": (-1.131, -0.315, 1.137),
                "rotate": (-0.932, -0.486, 1.072),
                "internal": (0.919, -0.34, 1.082),
            }
            self.pin = eyelet(self.pf, *where[a])
        if a == "kneel":
            self.free_feet()
            self.pf.pad("Mat", (0.722, 0.819, 0.019), (0, 0.227, -0.009))
        if a == "sit":
            self.free_feet()
        if self.across or a == "morning":
            self.return_band = self.rod("Band centre", 0.013, "elastic")
        for k, s in SIDES:
            if self.one and s < 0:
                continue
            handle = self.sticks[k] = self.move(
                self.pf.cyl(
                    "Band grip", RADIUS, 0.142 if self.common else 0.159, mat="grip"
                )
            )
            self.grip(k, handle)
            if not self.across and not (self.common and s > 0):
                self.ties[k] = self.rod(
                    "Elastic cord", 0.005 if a == "through" else 0.007, "elastic"
                )
                if not self.common and a not in ("morning", "through"):
                    self.webbing[k] = [
                        self.rod("Handle loop", 0.0045, "grip") for i in range(4)
                    ]
            if a == "morning":
                self.extra[k] = [
                    self.rod("Shoulder loop", 0.012, "elastic") for i in range(2)
                ]

    def place(self, u):
        a = self.action
        if a in ("rdl", "morning", "through", "kick"):
            d = 1 - u if a == "through" else 1 if a == "kick" else u
            tilt = (71 if a == "kick" else 65 if a == "rdl" else 59) * d
            self.trunk(
                (0, 0.019 + 0.217 * d, 0.857 - 0.13 * d), tilt, head=-0.23 * tilt
            )
            self.feet(self.ankles, {}, 0.578 if a == "through" else 0.12)
        elif a == "kneel":
            self.trunk((0, 0.055, 0.48), -6, shrug=9 - 14 * u)
            self.feet(
                {k: Vector((s * 0.148, 0.413, 0.104)) for k, s in SIDES},
                {"L": 131, "R": 131},
            )
        elif a == "sit":
            self.trunk((0, 0.023, 0.128), -10, shrug=9 - 14 * u)
            self.feet(
                {k: Vector((s * 0.163, -0.817, 0.085)) for k, s in SIDES},
                {"L": -69, "R": -69},
            )
        elif a == "chop":
            self.trunk(
                (0, 0.036, 0.789), 6, yaw=-16 + 32 * u, twist=-26 + 52 * u, head=-4
            )
            self.feet(self.ankles, {}, 0.376, 0.206)
        elif a == "pallof":
            self.squat(0.128)
        elif a in ("pullover", "down"):
            tilt = 26 if a == "pullover" else 10
            self.trunk(
                (
                    0,
                    0.158 if a == "pullover" else 0.082,
                    0.788 if a == "pullover" else 0.829,
                ),
                tilt,
                head=-6,
            )
            self.feet(self.ankles, {})
        else:
            self.trunk(
                (0, 0.034, 0.844),
                5 if a == "row" else 0,
                shrug=19 * u
                if a == "shrug"
                else 8 * u
                if a in ("overhead", "lateral")
                else 0,
                forward=8 - 16 * u if a in ("face", "row", "apart") else 0,
            )
            self.feet(self.ankles, {})

    def correct_fold(self, body, pose, u, delta):
        if self.action in ("rotate", "internal"):
            from cable_fold import arm_rest

            arm_rest(self, body, pose, delta)

    def limb(self, k, s, u):
        a = self.action
        if a == "curl":
            return self.fk(
                k,
                s,
                (s * 0.291, -0.078, -1),
                rot(-14 - 98 * u) @ (-Z) - 0.035 * s * X,
                "supinated",
            )
        if a == "lateral":
            f = rot((-16 - 74 * u) * s, "Y") @ (-Z)
            return self.fk(k, s, f - 0.075 * Y, f - 0.261 * Y, axis=Y)
        if a == "overhead":
            return self.fk(
                k,
                s,
                unit(s, -0.562, -0.411).lerp(unit(0.19 * s, -0.08, 1), u),
                unit(-s * 0.056, -0.174, 1).lerp(unit(-0.086 * s, -0.045, 1), u),
                "pronated",
            )
        if a == "shrug":
            return self.fk(k, s, (s * 0.307, 0, -1), (s * 0.054, -0.114, -1))
        if a == "kick":
            return self.fk(k, s, (s * 0.31, 1, 0.004), rot(82 * u) @ (-Z))
        if a == "rdl":
            return self.fk(
                k,
                s,
                (s * 0.258, -0.202 + 0.148 * u, -1),
                (s * 0.052, -0.318 + 0.159 * u, -1),
                "pronated",
            )
        if a == "morning":
            pos = self.shoulders() + rot(59 * u) @ Vector((s * 0.221, -0.185, -0.109))
            axis = unit(-0.062 * s, 0.24, -1)
            return self.attach(
                k, pos, axis, unit(0.04 * s, -1, 0.2), unit(s * 0.8, 0.37, -1)
            ), axis
        if a == "through":
            point = self.shoulders() + Vector(
                (s * 0.049, 0.211 - 0.451 * u, -0.413 - 0.06 * sin(pi * u))
            )
            axis = unit(0, 1, -0.126)
            return self.attach(k, point, axis, -Z, unit(s, 0.436, 0.05)), axis
        if a == "row":
            arm = rot(-82 + 125 * u) @ (-Z) + 0.31 * s * X
            fore = unit(0.068 * s, -1, 0.14 - 0.447 * u)
            return self.fk(k, s, arm, fore)
        if a == "face":
            arm = unit(0.229 * s, -1, 0.38).lerp(unit(1 * s, 0.04, 0.063), u)
            fore = unit(0.107 * s, -1, 0.535).lerp(unit(-0.553 * s, -0.364, 0.612), u)
            return self.fk(k, s, arm, fore)
        if a in ("kneel", "sit"):
            arm = rot(s * (20 + 127 * u), "Y") @ Z - 0.36 * Y
            fore = unit(-0.167 * s, -0.501, 1).lerp(unit(-0.269 * s, -0.497, 0.705), u)
            return self.fk(k, s, arm, fore, "pronated")
        if a in ("pullover", "down"):
            f = rot(-136 + 123 * u) @ (-Z)
            return self.fk(k, s, f + 0.213 * s * X, rot(-7) @ f, "pronated")
        if a in ("rotate", "internal"):
            ang = radians(41 - 96 * u if a == "internal" else -41 + 98 * u)
            arm = unit(-0.049 if a == "internal" else -0.094, -0.152, -1)
            fore = unit(sin(ang), -cos(ang), -0.094 * sin(ang) + 0.152 * cos(ang))
            return self.fk(k, s, arm, fore, axis=-Z)
        if a == "apart":
            arm = rot(s * (3 + 70 * u), "Z") @ (-Y)
            fore = rot(s * (-1 + 69 * u), "Z") @ (-Y)
            return self.fk(k, s, arm - 0.078 * Z, fore + 0.043 * Z, axis=s * X)
        if self.common:
            axis = rot(-37 + 74 * u if a == "chop" else 0, "Z") @ X
            f = axis.cross(Z)
            pos = (
                self.shoulders()
                + (f * (0.462 if a == "chop" else 0.232 + 0.284 * u))
                - 0.065 * Z
                + 0.071 * s * axis
            )
            return self.attach(
                k,
                pos,
                axis * s,
                f,
                unit(0.968 * s, 0.181, -1)
                if a != "chop"
                else 0.978 * s * axis - 0.882 * Z - 0.157 * f,
            ), axis * s
        raise ValueError(a)

    def arms(self, u):
        hands = {}
        for k, s in SIDES:
            if k not in self.sticks:
                self.loose(k, s, "hips")
                continue
            point, axis = self.limb(k, s, u)
            hands[k] = point
            h = self.sticks[k]
            h.location = point
            h.rotation_mode = "QUATERNION"
            h.rotation_quaternion = Z.rotation_difference(axis.normalized())
            if self.across:
                continue
            if self.grounded:
                pin = Vector((s * (self.width + 0.065), -0.094, 0.012))
            else:
                pin = self.pin + Vector(
                    (s * (0.005 if self.action == "through" else 0.028), 0, 0.0)
                )
            if self.common:
                if s < 0:
                    line(self.ties[k], pin, point + axis * 0.07)
                continue
            if k in self.webbing:
                pull = (pin - point).normalized()
                f = pull - axis * pull.dot(axis)
                if self.action == "overhead":
                    f -= 0.471 * Y
                if f.length < 0.01:
                    f = axis.orthogonal()
                f.normalize()
                ring = point + f * 0.133
                for j, sign in enumerate((-1, 1)):
                    end = point + axis * (0.076 * sign)
                    bend = end + f * 0.055
                    line(self.webbing[k][j * 2], end, bend)
                    line(self.webbing[k][j * 2 + 1], bend, ring)
            else:
                ring = point + axis * 0.076
            line(self.ties[k], pin, ring)
            if self.action == "morning":
                sh = self.shoulders() + rot(59 * u) @ Vector((s * 0.155, -0.069, 0.10))
                back = self.shoulders() + rot(59 * u) @ Vector(
                    (s * 0.108, 0.107, 0.067)
                )
                line(self.extra[k][0], point - axis * 0.076, sh)
                line(self.extra[k][1], sh, back)
        if self.across:
            line(self.return_band, hands["L"], hands["R"])
        if self.action == "morning":
            line(self.return_band, back, back + 0.216 * X)


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    if "inherit" in design:
        return augment(scene, pose, body, ex, design)
    return (Handles if ex.params.get("handles") else Legs)(scene, pose, body, ex)


class Legs(Rig):
    def configure(self):
        a = self.action
        self.posture = "chest"
        elastic(self.pf)
        if a in ("squat", "seated", "thrust", "side", "monster", "sumo", "out"):
            self.belt = Belt(
                self.pf, width=0.044 if a in ("out", "side", "monster") else 0.062
            )
            self.moving.extend(self.belt.parts)
        if a == "seated":
            self.bench(0.133, 0.425, 0.373, 0.471)
            for foot in self.ankles.values():
                foot.y = -0.414
        if a == "thrust":
            bench = self.bench(0.2845, 0.419, 0.881, 0.299)
            self.extra_contacts["bench support"] = ("trunk", bench)
            for foot in self.ankles.values():
                foot.y = -0.785
        if a == "kneel":
            self.free_feet()
            self.pin = eyelet(self.pf, 0, 1.177, 0.301, 0.583)
            pad = self.pf.pad("Knee mat", (0.697, 0.405, 0.045), (0, 0.043, 0.0225))
            for k, s in SIDES:
                self.extra_contacts["knee support." + k] = ("leg." + k, pad)
            self.belt = Belt(self.pf, 8, 0.062)
            self.moving.extend(self.belt.parts)
        if a in ("side", "monster", "sumo"):
            self.balanced = "circuit"
            self.poses = (1, 21, 42)
            self.free_feet()
        if a in ("out", "in", "curl"):
            self.free_feet("L")
            self.posture = "hips"
            self.ankles["R"].x = -0.091
        if a == "in":
            post = self.pf.cyl(
                "Brace", RADIUS, 1.223, (-0.523, -0.301, 0.614), mat="steel"
            )
            self.grip("R", post)
            self.pf.box("Base", (0.219, 0.282, 0.042), (-0.523, -0.301, 0.021))
        if a in ("curl", "in", "prone", "knee", "toe", "mobilize"):
            x, y, z, h = {
                "in": (1.197, -0.233, 0.178, 0.471),
                "prone": (0, 1.49, 0.144, 0.41),
                "curl": (0.149, -0.578, 0.138, 0.966),
                "knee": (0.141, -0.899, 0.464, 0.651),
                "toe": (0, -1.451, 0.119, 0.388),
                "mobilize": (0.321, 0.837, 0.094, 0.264),
            }[a]
            self.pin = eyelet(self.pf, x, y, z, h)
            if a == "curl":
                brace = self.pf.cyl(
                    "Brace", RADIUS, 0.286, (x, y, h + 0.141), mat="grip"
                )
                self.grip("L", brace)
            self.strings = {}
            self.cuffs = {}
            for k, s in SIDES:
                if k == "R" and a not in ("prone", "toe"):
                    continue
                self.strings[k] = self.rod("Elastic lead", 0.007, "elastic")
                self.cuffs[k] = Belt(self.pf, 12, 0.043 if a != "toe" else 0.036)
                self.moving.extend(self.cuffs[k].parts)
            if a == "prone":
                self.free_feet()
                pad = self.bench(-0.278, 0.496, 0.331, 1.193)
                self.extra_contacts["hip support"] = ("trunk", pad)
            if a in ("toe", "mobilize"):
                self.free_feet()
                self.balanced = tuple(window(t, 0, 18, 22, 89) for t in range(90))
                self.poses = (1, 10, 23)
            if a == "knee":
                self.ankles["L"].y = -0.167
                self.ankles["R"].y = 0.103
                self.ankles["L"].z = 0.091
                self.foot_floor["L"] = None

    def place(self, u):
        a = self.action
        if a == "squat":
            self.squat(u, flare=0.44 + 0.275 * u)
        elif a == "seated":
            self.trunk((0, 0, 0.535), -6)
            self.feet(self.ankles, {}, 0.042 + 0.719 * u, 0.144)
        elif a == "thrust":
            self.trunk((0, 0, 0), -43 - 46 * u, head=18)
            self.rig.location += (
                Vector((0, 0.058, 0.469 + 0.006 * sin(pi * u))) - self.shoulders()
            )
            update()
            self.feet(self.ankles, {}, 0.30 + 0.181 * u, 0.167)
        elif a == "kneel":
            angle = radians(38 * (1 - u))
            self.trunk(
                (0, 0.046 + 0.39 * sin(angle), 0.076 + 0.387 * cos(angle)),
                12 * (1 - u),
                head=-6 * (1 - u),
            )
            self.feet(
                {k: Vector((s * 0.173, 0.407, 0.091)) for k, s in SIDES},
                {"L": 137, "R": 137},
                0.134,
            )
            hip = self.center("upperleg01")
            points = [self.pin + 0.04 * X]
            points.extend(
                hip + 0.225 * cos(i * pi / 6) * X - 0.126 * sin(i * pi / 6) * Y
                for i in range(7)
            )
            self.belt.draw(points + [self.pin - 0.04 * X], Z)
        elif a in ("side", "sumo", "monster"):
            side = a == "side"
            sumo = a == "sumo"
            t = u * 2 % 1
            pos = {}
            for k, s in SIDES:
                if side:
                    x = -0.197 + 0.39 * window(
                        u,
                        0.009 if s > 0 else 0.24,
                        0.231 if s > 0 else 0.475,
                        0.746 if s > 0 else 0.511,
                        0.99 if s > 0 else 0.733,
                    )
                    lift = bell_curve((t * 2) % 1) * int(
                        (s > 0) == ((t < 0.5) == (u < 0.5))
                    )
                    pos[k] = Vector((s * 0.122 + x, -0.035, 0.067 + 0.067 * lift))
                else:
                    q = (u + (0.5 if s > 0 else 0)) % 1
                    lift = sin(pi * max(0, 2 * q - 1))
                    y = (0.346 if sumo else 0.489) * (
                        2 * q - 0.5 - ease(q, 0.523, 0.961)
                    )
                    pos[k] = Vector(
                        (
                            s * ((0.277 if sumo else 0.166) + 0.071 * lift),
                            y - 0.034,
                            0.067 + 0.092 * lift,
                        )
                    )
            x = (pos["L"].x + pos["R"].x) * 0.5
            self.trunk(
                (x, 0.116, 0.589 if sumo else 0.727 + 0.016 * cos(4 * pi * u)),
                21 if sumo else 16,
                head=-8,
            )
            self.feet(pos, {}, 0.789 if sumo else 0.258, 0.49 if sumo else 0.094)
        elif a in ("in", "out", "curl"):
            self.trunk(
                (-0.058, 0.017, 0.856 if a == "curl" else 0.838),
                5 if a == "curl" else 0,
            )
            h = self.joint("upperleg01", "L")
            if a == "curl":
                left = (
                    h + Vector((0.045, 0.027, -0.389)) + rot(24 + 95 * u) @ (-Z) * 0.406
                )
                angle = 4 + 86 * u
            else:
                left = (
                    h
                    + unit(
                        0.097 + 0.802 * u if a == "out" else 0.687 - 0.979 * u,
                        -0.301 if a == "in" else -0.025,
                        -1,
                    )
                    * 0.779
                )
                angle = 0
            self.feet({"L": left, "R": self.ankles["R"]}, {"L": angle}, 0.041)
        elif a == "mobilize":
            self.trunk(
                (0, -0.078 - 0.239 * u, 0.422 - 0.11 * u + 0.025 * bell_curve(u)),
                6 + 11 * u,
            )
            self.feet(
                {
                    "L": Vector((0.161, -0.465, 0.067)),
                    "R": Vector((-0.156, 0.306, 0.112)),
                },
                {"R": 129},
            )
        elif a == "knee":
            self.trunk((0, -0.016, 0.816 + 0.039 * u), 8 - 5 * u)
            self.feet(self.ankles, {"L": 10}, 0.085)
        elif a == "prone":
            self.trunk((0, 0, 0.682), 86.6, head=-16)
            self.ankle_targets = {}
            for k, s in SIDES:
                h = self.joint("upperleg01", k)
                b = h + Vector((s * 0.023, 0.39, -0.008)) + rot(6 + 102 * u) @ Y * 0.416
                self.ankle_targets[k] = b
                bent_leg(self.p, k, b, unit(0.024 * s, 0.013, -1), 99 + 88 * u)
        elif a == "toe":
            self.trunk((0, 0, 0.072), -14)
            self.ground_contacts = ["trunk", "hand.L", "hand.R"]
            self.ankle_targets = {}
            for k, s in SIDES:
                point = Vector((s * 0.146, -0.852, 0.076 - 0.016 * u**1.73))
                bent_leg(self.p, k, point, Z, -43 - 43 * u, 0.061)
                self.ankle_targets[k] = point
        else:
            raise ValueError(a)
        if a in ("squat", "seated", "thrust", "side", "monster", "sumo", "out"):
            self.belt.wrap(self, a in ("out", "side", "monster"))
        if hasattr(self, "cuffs"):
            for k, cuff in self.cuffs.items():
                h = self.joint("foot", k)
                b = self.joint("lowerleg01", k)
                axis = (b - h).normalized()
                pos = h.lerp(b, 0.158)
                radius = 0.049
                if a == "knee":
                    pos = b
                    radius = 0.074
                if a == "toe":
                    axis = rot(-43 - 43 * u) @ (-Y)
                    pos = h + axis * 0.122
                    radius = 0.07
                f = (self.pin - pos).normalized()
                if a == "prone":
                    f -= X * (1.134 if k == "L" else -1.134)
                r = (f - axis * f.dot(axis)).normalized()
                j = axis.cross(r)
                path = [
                    pos + radius * (cos(i * pi / 6) * r + sin(i * pi / 6) * j)
                    for i in range(12)
                ]
                cuff.draw(path + path[:1], axis)
                line(self.strings[k], path[0], self.pin)

    def arms(self, u):
        if self.action in ("toe", "prone", "curl", "in"):
            for k, s in SIDES:
                if self.action == "prone":
                    self.palm(
                        k,
                        (s * 0.241, -0.786, 0.482),
                        unit(s, 0, 0.4),
                        unit(0.13 * s, 0.05, -1),
                        unit(-s, 0.03, 0),
                        True,
                    )
                elif self.action == "toe":
                    self.palm(
                        k,
                        (s * 0.313, 0.161, 0.048),
                        unit(s, 1, 0),
                        unit(s * 0.279, 1, -0.13),
                        -Z,
                        True,
                    )
                elif self.action == "curl" and s > 0:
                    self.attach(
                        k,
                        (0.149, -0.578, 1.146),
                        -Z,
                        unit(0, -1, -0.063),
                        unit(0.56, 0.035, -1),
                    )
                elif self.action == "in" and s < 0:
                    self.attach(
                        k,
                        (-0.523, -0.301, 1.115),
                        -Z,
                        unit(-0.57, -1, 0.01),
                        unit(-0.932, 0.5, -1),
                    )
                else:
                    self.loose(k, s, "hips")
        else:
            super().arms(u)


def augment(scene, pose, body, ex, design):
    from floor_balance import Quad
    from free_bridge import Bridge
    from lateral_floor import Lateral
    from push_floor import Press
    from rack_dips import Dips
    from rack_pull import Pull

    a = design["rig"]
    actor = {
        "clam": Lateral,
        "hydrant": Quad,
        "bridge": Bridge,
        "pull": Pull,
        "dip": Dips,
        "push": Press,
    }[a](scene, pose, body, ex)
    old = actor.sample
    wrap = a in ("clam", "bridge", "hydrant")
    belt = Belt(actor.pf) if wrap else Belt(actor.pf, 5 if a == "push" else 3, 0.041)

    def follow(self, u):
        result = old(u)
        if wrap:
            belt.wrap(self)
        elif a == "pull":
            feet = (self.joint("foot", "L") + self.joint("foot", "R")) * 0.5
            start = Vector((0.045, 0, self.height))
            toe = feet + Vector((0.115, -0.085, -0.124))
            belt.draw([start, toe, toe - 0.23 * X, start - 0.09 * X], Y)
        elif a == "dip":
            top = self.gear.grips["L"].target.matrix_world.translation + 0.091 * Y
            low = self.joint("lowerleg01", "L") - 0.077 * Z
            belt.draw(
                [
                    top,
                    low,
                    self.joint("lowerleg01", "R") - 0.077 * Z,
                    self.gear.grips["R"].target.matrix_world.translation + 0.091 * Y,
                ],
                Y,
            )
        else:
            sh = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
            hip = (self.joint("upperleg01", "L") + self.joint("upperleg01", "R")) * 0.5
            rear = sh.lerp(hip, 0.265) + 0.121 * Z
            points = []
            for k, s in SIDES:
                wrist = self.joint("wrist", k)
                points.extend(
                    [
                        wrist - 0.037 * Y,
                        wrist.lerp(rear, 0.541) + 0.188 * s * X,
                        rear + 0.138 * s * X,
                    ][::s]
                )
            belt.draw(points, Y)
        return [*result, *belt.parts]

    actor.sample = MethodType(follow, actor)
    return actor
