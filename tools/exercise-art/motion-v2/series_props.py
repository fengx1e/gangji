"""Portable props, changing contact points and loaded carries."""

from math import cos, pi, sin, sqrt

from assemblies import RADIUS, line
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from hand_grip import CLOSED_GRIP_ANGLES_L, apply_anatomical_grip
from mathutils import Vector
from rigging import SIDES
from series_rig import Rig, X, Y, Z, bell_curve, track
from series_sling import MatWork


def plate(pf, parent, r=0.168, z=0, t=0.027):
    disk = pf.cyl("Rubber plate", r, t, (0, 0, z), mat="plate", segs=44, parent=parent)
    for s in (-1, 1):
        pf.cyl(
            "Plate centre",
            0.034,
            t * 0.252,
            (0, 0, z + s * t * 0.47),
            mat="steel",
            parent=parent,
        )
        pf.cyl(
            "Bore", 0.017, t * 0.1, (0, 0, z + s * t * 0.611), mat="grip", parent=parent
        )
        for angle in (0, 90, 180, 270):
            off = rot(angle, "Z") @ Vector((0, r * 0.747, z + s * t * 0.498))
            pf.box(
                "Grip cutout",
                (0.477 * r, 0.119 * r, 0.004),
                off,
                (0, 0, angle),
                mat="grip",
                bevel=0.002,
                parent=parent,
            )
    return disk


def cradle(p, side, amount=0.34):
    apply_anatomical_grip(
        p.rig,
        side,
        angles_override={
            k: (a * amount, b * 0.671, c * 0.816)
            for k, (a, b, c) in CLOSED_GRIP_ANGLES_L.items()
        },
    )


def ball(pf, owner, r, mat="frame_mid"):
    item = owner.move(pf.empty("Training ball"))
    item.rotation_mode = "QUATERNION"
    surface = pf.sphere("Ball", r, mat=mat, parent=item)
    for offset in (-0.291, 0.291):
        pf.cyl(
            "Ball seam",
            r * sqrt(1 - offset**2) + 0.0005,
            r * 0.054,
            (0, 0, r * offset),
            mat="accent",
            parent=item,
            segs=36,
            bevel=0.001,
        )
    for s in (-1, 1):
        pf.cyl(
            "Ball logo",
            r * 0.15,
            0.006,
            (r * s, 0, 0),
            (0, 90, 0),
            mat="steel",
            parent=item,
        )
    return item, surface


class Load(Rig):
    def configure(self):
        a = self.action
        self.load = self.move(self.pf.empty("Hand load"))
        self.load.rotation_mode = "QUATERNION"
        self.half = 0.17
        self.plate = a not in ("bag_curl", "bag_row", "sand", "isometric", "roller")
        pf = self.pf
        if self.plate:
            r = 0.124 if a == "neck" else 0.14 if a == "pinch" else 0.168
            self.half = r
            self.disk = plate(pf, self.load, r)
            if a == "pinch":
                plate(pf, self.load, r, 0.031)
                self.pair = False
            if a == "neck":
                pf.pad(
                    "Folded towel",
                    (0.124, 0.073, 0.022),
                    (0, 0, -0.021),
                    parent=self.load,
                )
            if a == "step":
                self.free_feet()
            if a in ("arc", "neck"):
                self.bench(-0.013 if a == "neck" else 0.146, 0.434, 0.312, 1.013)
                for k, s in SIDES:
                    self.ankles[k] = Vector((s * 0.234, -0.535, 0.067))
            if a == "wall":
                self.free_feet()
                pf.box(
                    "Foot wall",
                    (0.822, 0.061, 0.782),
                    (0, -0.706, 0.391),
                    mat="frame_mid",
                )
            for k, s in SIDES:
                if a == "pinch" and s < 0:
                    continue
                if a != "press":
                    cradle(self.p, k, 0.547 if a == "pinch" else 0.363)
                self.extra_contacts["hand / plate." + k] = ("hand." + k, self.disk)
        elif a in ("bag_curl", "bag_row"):
            pf.pad("Backpack", (0.321, 0.185, 0.356), (0, 0, -0.278), parent=self.load)
            pf.box(
                "Outer pocket",
                (0.268, 0.057, 0.183),
                (0, -0.106, -0.325),
                mat="frame_mid",
                bevel=0.025,
                parent=self.load,
            )
            pf.box(
                "Pocket zipper",
                (0.236, 0.006, 0.013),
                (0, -0.136, -0.262),
                mat="accent",
                parent=self.load,
            )
            pf.box(
                "Backpack lid",
                (0.316, 0.191, 0.069),
                (0, 0.002, -0.144),
                mat="frame",
                bevel=0.019,
                parent=self.load,
            )
            for k, s in SIDES:
                x = s * 0.105
                surface = pf.cyl(
                    "Carry handle",
                    RADIUS,
                    0.109,
                    (x, 0, 0),
                    (0, 90, 0),
                    mat="grip",
                    parent=self.load,
                )
                for sign in (-1, 1):
                    pf.box(
                        "Bag strap",
                        (0.022, 0.018, 0.138),
                        (x + sign * 0.048, 0, -0.065),
                        mat="accent",
                        parent=self.load,
                    )
                self.grip(k, surface, self.load)
        elif a == "sand":
            self.free_feet()
            self.balanced = "circuit"
            self.poses = (1, 29, 54)
            pf.cyl(
                "Sandbag",
                0.139,
                0.443,
                (0, 0, 0),
                (0, 90, 0),
                mat="pad",
                parent=self.load,
                bevel=0.031,
            )
            for k, s in SIDES:
                pf.cyl(
                    "End",
                    0.121,
                    0.036,
                    (s * 0.217, 0, 0),
                    (0, 90, 0),
                    mat="frame_mid",
                    parent=self.load,
                )
                pf.cyl(
                    "Webbing",
                    0.141,
                    0.042,
                    (s * 0.136, 0, 0),
                    (0, 90, 0),
                    mat="accent",
                    parent=self.load,
                )
                cradle(self.p, k)
        elif a == "isometric":
            self.free_feet()
            self.ties = {}
            for k, s in SIDES:
                o = self.rod("Towel grip", RADIUS, "accent")
                self.ties[k] = o
                self.grip(k, o)
            self.under = self.rod("Foot strap", 0.015, "accent")
        elif a == "roller":
            self.pf.cyl(
                "Wrist roller",
                0.019,
                0.558,
                (0, 0, 0),
                (0, 90, 0),
                mat="steel",
                parent=self.load,
            )
            for k, s in SIDES:
                o = pf.cyl(
                    "Foam handle",
                    0.022,
                    0.149,
                    (s * 0.192, 0, 0),
                    (0, 90, 0),
                    mat="grip",
                    parent=self.load,
                )
                self.grip(k, o, self.load, radius=0.022)
            self.weight = self.move(pf.empty("Roller load"))
            plate(pf, self.weight, 0.099)
            self.lead = self.rod("Roller cord", 0.005, "accent")
            self.spool = self.move(
                pf.cyl(
                    "Winding",
                    0.032,
                    0.052,
                    (0, 0, 0),
                    (0, 90, 0),
                    mat="accent",
                    parent=self.load,
                )
            )

    def place(self, u):
        a = self.action
        if a == "step":
            self.step_back(u, forward=True)
        elif a == "wall":
            self.trunk((0, 0, 0.104 + 0.027 * u), -90 + 7 * u, flex=28 * u, head=17 * u)
            self.feet(
                {k: Vector((s * 0.156, -0.603, 0.484)) for k, s in SIDES},
                {"L": -85, "R": -85},
            )
        elif a in ("arc", "neck"):
            self.trunk((0, 0, 0.542), -90, head=-14 + 46 * u if a == "neck" else 5)
            self.feet(self.ankles, {})
        elif a == "pinch":
            d = 1 - u
            self.trunk((0, 0.023 + 0.249 * d, 0.854 - 0.249 * d), 58 * d, head=-13 * d)
            self.feet(self.ankles, {})
        elif a == "sand":
            if u < 0.284 or u > 0.744:
                d = 1 - ease(u, 0, 0.284) + ease(u, 0.744, 1)
                self.trunk(
                    (0, 0.012 + 0.146 * d, 0.819 - 0.422 * d), 36 * d, head=-14 * d
                )
                self.feet(self.ankles, {}, 0.594, 0.207)
            else:
                self.gait((u - 0.284) / 0.46, 0.404, 0.166, 0.052, 5, 3)
        elif a == "bag_row":
            self.trunk((0, 0.179, 0.755), 53, head=-14)
            self.feet(self.ankles, {})
        elif a == "isometric":
            self.trunk((0, 0, 0.137), 6, head=7)
            self.feet(
                {
                    "L": Vector((0.143, -0.823, 0.087)),
                    "R": Vector((-0.191, -0.548, 0.074)),
                },
                {"L": -77},
                0.372,
            )
        else:
            self.stand()

    def arms(self, u):
        a = self.action
        sh = self.shoulders()
        if a == "pinch":
            center = self.joint("upperarm01", "L") + Vector((0.126, -0.091, -0.659))
            self.load.location = center
            self.load.rotation_quaternion = rot(90, "Y").to_quaternion()
            self.palm(
                "L",
                center + Vector((0.047, 0, 0.219)),
                unit(0.09, 1, 0.07),
                -Z,
                -X,
                True,
            )
            self.loose("R", -1, "hips")
            return
        if a == "roller":
            pos = sh + Vector((0, -0.335, -0.213))
            self.load.location = pos
            self.spool.scale.x = self.spool.scale.y = 1 + 0.478 * u
            self.weight.location = pos - Z * (0.934 - 0.779 * u)
            line(self.lead, pos, self.weight.location)
            for k, s in SIDES:
                f = rot(31 * sin(7 * pi * u) * s) @ (-Y)
                self.attach(k, pos + 0.192 * s * X, s * X, f, unit(s * 0.27, 0.15, -1))
            return
        if a == "isometric":
            toe = self.joint("foot", "L") + Vector((0, -0.085, 0.096))
            for k, s in SIDES:
                point = sh + Vector(
                    (0.083 + s * 0.136, -0.413 + 0.147 * u, -0.381 + 0.187 * u)
                )
                base = toe + 0.064 * s * X
                direction = (base - point).normalized()
                line(self.ties[k], base, point - 0.058 * direction)
                self.attach(
                    k, point, direction, unit(0, -1, 0.844), unit(s * 0.481, 0.09, -1)
                )
            line(self.under, toe - 0.064 * X, toe + 0.064 * X)
            return
        if a in ("bag_curl", "bag_row"):
            if a == "bag_curl":
                f = rot(-22 - 109 * u) @ (-Z)
                pos = sh + Vector((0, -0.154, -0.183)) + f * 0.303
            else:
                pos = sh + Vector((0, -0.046 + 0.139 * u, -0.502 + 0.309 * u))
                f = unit(0, -0.161, -1)
            self.load.location = pos
            for k, s in SIDES:
                self.attach(
                    k,
                    pos + 0.105 * s * X,
                    (-s if a == "bag_curl" else s) * X,
                    f,
                    unit(0.29 * s, 1, -0.643 if a == "bag_curl" else 0.138),
                )
            return
        if a == "sand":
            d = 1 - ease(u, 0, 0.271) + ease(u, 0.762, 1)
            pos = sh + Vector((0, -0.236 + 0.093 * d, -0.194 - 0.272 * d))
            self.load.location = pos
            for k, s in SIDES:
                self.palm(
                    k,
                    pos + Vector((0.181 * s, -0.062, -0.114)),
                    unit(0.74 * s, 0.28, -1),
                    unit(-s, -0.34, 0.07),
                    Z,
                    True,
                )
            return
        if a == "press":
            pos = sh + Vector((0, -0.248 - 0.285 * u, -0.066))
            self.load.rotation_quaternion = rot(90, "Y").to_quaternion()
            self.load.location = pos
            for k, s in SIDES:
                self.palm(
                    k,
                    pos + Vector((s * 0.067, 0.068, -0.013)),
                    unit(0.592 * s, 0.169, -1),
                    -Y,
                    -s * X,
                    True,
                )
            return
        if a == "raise":
            f = rot(-22 - 83 * u) @ (-Z)
            pos = sh + 0.548 * f
        elif a == "arc":
            f = rot(-86 * u) @ Z
            pos = sh + 0.546 * f
        elif a == "neck":
            m = rot(-14 + 46 * u)
            f = m @ Z
            pos = self.joint("head") + m @ Vector((0, 0.09, 0.141))
        elif a == "wall":
            f = rot(7 + 21 * u) @ Z
            pos = sh + Vector((0, -0.093, 0.173))
        else:
            f = -Y
            pos = sh + Vector((0, -0.197, -0.119))
        self.load.location = pos
        self.load.rotation_quaternion = Z.rotation_difference(f)
        for k, s in SIDES:
            aim = f if a != "neck" else unit(0.02 * s, 0.852, 0.542)
            self.palm(
                k,
                pos + X * (self.half + 0.019) * s - 0.079 * aim,
                unit(0.918 * s, -0.125, -1),
                aim - 0.172 * s * X,
                -s * X,
                True,
            )


class Sliding(MatWork):
    def configure(self):
        self.rings = False
        self.handles = {}
        self.initialize()
        a = self.action
        self.ball = self.params.get("ball", False)
        if self.ball:
            self.r = 0.279
            self.sphere, self.skin = ball(self.pf, self, self.r, "frame")
        else:
            if self.params.get("towel"):
                self.towel = self.move(
                    self.pf.pad("Sliding towel", (0.441, 0.171, 0.022))
                )
                self.towel.rotation_mode = "QUATERNION"
            else:
                self.discs = {
                    k: self.move(self.pf.cyl("Glider", 0.108, 0.021, mat="accent"))
                    for k, s in SIDES
                    if s > 0 or a == "saw"
                }
        if a == "wall":
            self.pf.box(
                "Back wall", (0.865, 0.045, 1.573), (0, 0.707, 0.786), mat="frame_mid"
            )
            for v in self.ankles.values():
                v.y = -0.433

    def place(self, u):
        if self.action == "wall":
            self.trunk((0, 0.013, 0.785 - 0.323 * u), -3)
            self.feet(self.ankles, {}, 0.216)
        elif self.action == "adduct":
            self.trunk((0.044, 0.035, 0.458 - 0.159 * u), 11 + 14 * u, head=-6)
            self.feet(
                {
                    "L": Vector((0.814 + 0.097 * u, -0.057, 0.097)),
                    "R": Vector((-0.182, 0.421, 0.087)),
                },
                {"R": 137},
                0.418,
            )
        else:
            super().place(u)
            if self.ball and self.action == "tuck":
                # Roll the sphere from the distal shin to the top of the foot.
                # The knee stays in front of the ball as it closes.
                for k, s in SIDES:
                    hip = self.joint("upperleg01", k)
                    knee = hip + rot(3 - 109 * u) @ Y * 0.393
                    z = 0.619 + 0.068 * u
                    ankle = Vector(
                        (
                            s * 0.107,
                            knee.y + sqrt(max(0.027, 0.413**2 - (z - knee.z) ** 2)),
                            z,
                        )
                    )
                    bent_leg(self.p, k, ankle, unit(0.034 * s, -0.061, -1), 76 + 47 * u)
                    self.ankle_targets[k] = ankle
            if self.action == "curl" and not self.ball and not hasattr(self, "towel"):
                hip = self.joint("upperleg01", "R")
                end = hip + unit(-0.04, -0.516, 0.531) * 0.798
                self.ankle_targets["R"] = end
                bent_leg(self.p, "R", end, unit(0, 0.49, 0.42), -70)
        if self.ball:
            if self.action == "wall":
                pos = Vector((0, 0.407, 1.158 - 0.214 * u))
            elif self.hanging_hands:
                pos = Vector((0, -0.364, self.r))
            else:
                a = self.center("foot")
                pos = Vector(
                    (
                        0,
                        a.y
                        + (
                            -0.021
                            if self.supine
                            else -0.116
                            + (0.245 if self.action == "tuck" else 0.094) * u
                        ),
                        self.r,
                    )
                )
            self.sphere.location = pos
            turn = (pos.z - 1.16) / self.r if self.action == "wall" else -pos.y / self.r
            self.sphere.rotation_quaternion = rot(turn * 180 / pi).to_quaternion()
        elif hasattr(self, "towel"):
            self.towel.location = Vector((0, self.center("foot").y, 0.012))
        else:
            for k, o in self.discs.items():
                ankle = self.joint("foot", k)
                o.location = Vector(
                    (ankle.x, ankle.y - (0.142 if self.saw else 0), 0.011)
                )

    def arms(self, u):
        if self.action in ("wall", "adduct"):
            for k, s in SIDES:
                self.loose(k, s, "hips" if self.action == "adduct" else "chest")
        else:
            super().arms(u)

    def on_hand(self, k, s, u):
        wrist = self.sphere.location + Vector((s * 0.187, 0.054, 0.258))
        self.palm(
            k,
            wrist,
            unit(0.573 * s, 1, 0.029),
            unit(0.094 * s, -1, -0.321),
            unit(-s, 0.083, -1),
            True,
        )


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)


PATTERNS = {"load": Load, "slide": Sliding}


class Throw(Rig):
    balanced = "circuit"
    poses = (1, 34, 45)

    def configure(self):
        self.r = 0.142
        self.ball, self.skin = ball(self.pf, self, self.r, "plate")
        for k, s in SIDES:
            cradle(self.p, k, 0.265)
        a = self.action
        if a == "slam":
            self.poses = (1, 33, 60)
            return
        lateral = a == "side"
        height = 2.83 if a == "wallball" else 2.09
        self.face = Vector((1.704, 0, 0)) if lateral else Vector((0, -1.31, 0))
        at = (
            Vector((1.581, -0.26, 1.311))
            if lateral
            else Vector(
                (
                    0,
                    -1.188,
                    2.467 if a == "wallball" else 1.67 if a == "overhead" else 1.32,
                )
            )
        )
        self.hit = at
        self.pf.box(
            "Rebound wall",
            (0.061, 0.857, height) if lateral else (0.884, 0.061, height),
            self.face + 0.5 * height * Z,
            mat="frame",
        )
        self.pf.cyl(
            "Wall target",
            0.231,
            0.016,
            at + (0.083 * X if lateral else -0.083 * Y),
            (0, 90, 0) if lateral else (90, 0, 0),
            mat="accent",
        )
        if a == "overhead":
            self.ankles["R"].y = 0.163
            self.ankles["L"].y = -0.216

    def place(self, u):
        a = self.action
        self.winding = wind = window(u, 0.007, 0.188, 0.193, 0.376)
        self.reach = r = window(u, 0.212, 0.364, 0.644, 0.853)
        if a == "slam":
            self.low = d = 1 - window(u, 0.0, 0.273, 0.527, 0.724)
            self.trunk((0, 0.021 + 0.208 * d, 0.856 - 0.361 * d), 58 * d, head=-15 * d)
            self.feet(self.ankles, {}, 0.686, 0.352)
        elif a == "wallball":
            self.squat(wind + 0.223 * window(u, 0.628, 0.767, 0.782, 0.966), tilt=17)
        elif a == "side":
            self.trunk(
                (0, 0.035, 0.789 - 0.073 * wind),
                9,
                yaw=-20 * wind + 22 * r,
                twist=-31 * wind + 32 * r,
            )
            self.feet(self.ankles, {}, 0.478, 0.259)
        elif a == "overhead":
            self.trunk((0, 0.03, 0.798), -8 * wind + 9 * r, head=-4)
            self.feet(self.ankles, {})
        else:
            self.trunk((0, 0.026 + 0.027 * wind, 0.828 - 0.067 * wind), 3 + 6 * r)
            self.feet(self.ankles, {})

    def arms(self, u):
        a = self.action
        sh = self.shoulders()
        w = self.winding
        r = self.reach
        if a == "slam":
            start = Vector((0, -0.447, self.r))
            ease(u, 0.0, 0.339)
            ease(u, 0.431, 0.626)
            pitch = track(
                u,
                [
                    (0, -19),
                    (0.165, -82),
                    (0.306, -172),
                    (0.376, -181),
                    (0.456, -159),
                    (0.589, -64),
                    (0.714, -21),
                    (1, -19),
                ],
            )
            f = rot(pitch) @ (-Z)
            target = sh + f * 0.551
            target = target.lerp(start, 1 - window(u, 0.0, 0.138, 0.57, 0.743))
            center = target.copy()
            if u >= 0.546:
                d = min(1, (u - 0.546) / 0.122)
                center.z = max(self.r, 1.241 - 0.709 * d - 0.39 * d * d)
                center.y = -0.449 - 0.181 * (1 - d)
                if u >= 0.668:
                    center = start + Z * 0.055 * bell_curve((u - 0.668) / 0.083)
            axis = X
        else:
            if a == "overhead":
                f = rot(-7 - 16 * w + 59 * r) @ Z
                target = sh + f * 0.539
                axis = X
            elif a == "side":
                f = rot(14 - 64 * w + 46 * r, "Z") @ (-Y)
                axis = rot(14 - 64 * w + 46 * r, "Z") @ X
                target = (
                    sh + f * (0.362 + 0.142 * r) - Z * (0.138 + 0.113 * w - 0.103 * r)
                )
            else:
                f = unit(0, -1, 1.724 * r if a == "wallball" else 0.092)
                axis = X
                target = (
                    sh + f * (0.287 - 0.053 * w + 0.256 * r) - Z * (0.061 * (1 - r))
                )
            center = target.copy()
            if 0.364 < u < 0.644:
                outbound = u < 0.488
                q = (u - 0.364) / 0.124 if outbound else (0.644 - u) / 0.156
                center = target.lerp(self.hit, q)
                center.z += (
                    0.5 * 9.81 * (0.372 if outbound else 0.468) ** 2 * q * (1 - q)
                )
        self.ball.location = center
        self.ball.rotation_quaternion = rot(-115 * self.reach).to_quaternion()
        for k, s in SIDES:
            wrist = target + axis * s * 0.141 - f * 0.096
            self.palm(
                k, wrist, unit(s, 0.28, -0.694), f - 0.39 * s * axis, -axis * s, True
            )


def sled(rig):
    pf = rig.pf
    carrier = rig.move(pf.empty("Sled carriage"))
    pf.box("Load deck", (0.601, 0.582, 0.062), (0, 0, 0.107), parent=carrier)
    pf.cyl("Loading shaft", 0.03, 0.426, (0, 0, 0.296), mat="steel", parent=carrier)
    for i in range(4):
        pf.cyl(
            "Resistance",
            0.186,
            0.041,
            (0, 0, 0.159 + i * 0.045),
            mat="plate",
            parent=carrier,
        )
    for k, s in SIDES:
        pf.box(
            "Sled rail",
            (0.086, 0.819, 0.089),
            (s * 0.284, 0, 0.046),
            mat="frame_mid",
            parent=carrier,
        )
        pf.box(
            "Sled toe",
            (0.084, 0.173, 0.041),
            (s * 0.284, -0.469, 0.062),
            (-27, 0, 0),
            mat="frame_mid",
            parent=carrier,
        )
        if rig.action == "push":
            pf.cyl(
                "Upright",
                0.019,
                1.022,
                (s * 0.254, 0.283, 0.612),
                mat="steel",
                parent=carrier,
            )
            handle = pf.cyl(
                "Sled handle",
                0.021,
                0.293,
                (s * 0.254, 0.283, 0.972),
                mat="grip",
                parent=carrier,
            )
            rig.grip(k, handle, carrier, radius=0.021)
    return carrier


class Traverse(Rig):
    balanced = "circuit"
    poses = (1, 23, 47)

    def configure(self):
        a = self.action
        self.ties = {}
        if a in ("push", "pull", "tow"):
            self.sled = sled(self)
        if a in ("push", "tow", "climb"):
            self.free_feet()
        self.ticks = []
        if a in ("push", "tow"):
            for i in range(7):
                self.ticks.append(
                    self.move(
                        self.pf.box(
                            "Floor marker",
                            (0.133, 0.043, 0.003),
                            (-0.479, 0, -0.001),
                            mat="steel",
                        )
                    )
                )
        if a == "climb":
            self.rope = self.pf.cyl(
                "Climbing rope", 0.018, 2.631, (0, -0.266, 1.32), mat="accent"
            )
            for k, s in SIDES:
                self.grip(k, self.rope, radius=0.018)
        if a in ("pull", "tow", "wave"):
            if a == "wave":
                self.pf.box("Rope anchor", (0.31, 0.22, 0.132), (0, -2.06, 0.066))
                self.poses = (1, 28, 56)
            for k, s in SIDES:
                self.ties[k] = [
                    self.rod(
                        "Rope section",
                        0.021 if a == "wave" else 0.014,
                        "frame_mid" if a == "wave" else "accent",
                    )
                    for _ in range(14 if a == "wave" else 1)
                ]
                grip = self.move(self.pf.cyl("Rope end", 0.017, 0.156, mat="grip"))
                self.grip(k, grip, radius=0.017)
        if a == "pull":
            self.poses = (1, 21, 43)

    def place(self, u):
        a = self.action
        if a == "push":
            self.sled.location = Vector((0, -1.231, 0))
            self.trunk((0, -0.218, 0.683 + 0.023 * sin(4 * pi * u)), 39, head=-13)
            feet = {}
            tilts = {}
            for k, s in SIDES:
                t = (u + (0.5 if s < 0 else 0)) % 1
                lift = sin(pi * max(0, t * 2 - 1))
                y = 0.195 + 0.641 * (2 * t - 0.54 - ease(t, 0.508, 0.966))
                feet[k] = Vector((s * 0.144, y, 0.121 + 0.062 * t + 0.158 * lift))
                tilts[k] = 28 + 45 * t - 49 * ease(t, 0.739, 1)
            self.feet(feet, tilts, 0.096, 0.075)
        elif a == "climb":
            t = 2 * u % 1
            flex = window(t, 0, 0.339, 0.483, 1)
            self.trunk(
                (0, 0.026, 0.671 + 0.431 * ease(u, 0, 0.81) - 0.431 * ease(u, 0.82, 1)),
                -7,
                head=-12,
            )
            self.feet(
                {
                    k: self.joint("upperleg01", k)
                    + Vector((-s * 0.062, -0.233, -0.699 + 0.358 * flex + 0.079 * s))
                    for k, s in SIDES
                },
                {"L": 17, "R": -19},
                0.414,
            )
        elif a == "wave":
            self.w = window(u, 0.0, 0.294, 0.342, 0.53)
            self.squat(0.603 - 0.554 * self.w, tilt=32)
        elif a == "tow":
            self.gait((1 - u) % 1, 0.375, 0.162, 0.034, -13, 3)
            self.sled.location = (0, -1.69 + 0.215 * bell_curve(u), 0)
        else:
            self.squat(0.468, tilt=25)
            self.sled.location = (0, -1.981 + 0.832 * window(u, 0, 0.778, 0.815, 1), 0)
        for i, o in enumerate(self.ticks):
            y = 0.28 * (i - 3 + (2 * u if a == "push" else -2 * u)) - 0.459
            length = 1.947
            o.location.y = (y + 0.5 * length) % length - 1.44

    def arms(self, u):
        for k, s in SIDES:
            a = self.action
            if a == "push":
                pos = self.sled.location + Vector((s * 0.254, 0.283, 1.004))
                self.attach(k, pos, -Z, unit(0, -1, -0.271), unit(0.81 * s, 0.32, -1))
                continue
            if a == "climb":
                sh = self.joint("upperarm01", k)
                pos = Vector((0, -0.266, sh.z + 0.223 + s * 0.158 * cos(4 * pi * u)))
                self.attach(
                    k, pos, -Z, unit(-s * 0.38, -1, 0.733), unit(0.584 * s, 0.318, -1)
                )
                continue
            if a == "wave":
                w = self.w
                arm = rot(-31 - 103 * w) @ (-Z) + X * 0.309 * s
                fore = rot(-53 - 87 * w) @ (-Z) + X * 0.143 * s
                axis = unit(0, -1, -0.615 + 1.22 * w)
                point, axis = self.fk(k, s, arm, fore, axis=axis)
                end = Vector((s * 0.091, -2.06, 0.109))
            else:
                t = 0.5 - 0.5 * cos(4 * pi * u + (0.0 if s > 0 else pi))
                if a == "tow":
                    t = 0.5 - 0.5 * cos(4 * pi * u)
                point = self.shoulders() + Vector(
                    (s * 0.217, -0.515 + 0.354 * t, -0.141 - 0.086 * t)
                )
                axis = unit(0, 0.26, -1)
                self.attach(
                    k, point, axis, unit(0, -1, -0.046), unit(0.351 * s, 0.82, -0.8)
                )
                end = self.sled.location + Vector((s * 0.124, 0.293, 0.135))
            grip = self.gear.grips[k].surface
            grip.location = point
            grip.rotation_mode = "QUATERNION"
            grip.rotation_quaternion = Z.rotation_difference(axis)
            p = point
            for i, o in enumerate(self.ties[k], 1):
                q = i / len(self.ties[k])
                nxt = point.lerp(end, q)
                if a == "wave":
                    front = ease(u, 0.357, 0.973)
                    pulse = bell_curve((q - front + 0.303) / 0.646) * window(
                        u, 0.266, 0.427, 0.884, 0.99
                    )
                    nxt.z = max(
                        0.026, nxt.z - 0.407 * sin(pi * q) + 0.797 * pulse * sin(pi * q)
                    )
                line(o, p, nxt)
                p = nxt


PATTERNS.update(throw=Throw, rope=Traverse)


def tire(actor):
    radius = 0.439
    pf = actor.pf
    root = actor.move(pf.empty("Gym tire"))
    root.rotation_mode = "QUATERNION"
    for i in range(24):
        angle = 15 * i
        pf.box(
            "Tire wall",
            (0.181, 0.113, 0.264),
            rot(angle, "Z") @ (radius * X),
            (0, 0, angle),
            mat="rubber",
            bevel=0.031,
            parent=root,
        )
        for s in (-1, 1):
            pf.box(
                "Tread",
                (0.041, 0.072, 0.116),
                rot(angle, "Z") @ Vector((radius + 0.089, 0, s * 0.062)),
                (s * 26, 0, angle),
                mat="grip",
                bevel=0.009,
                parent=root,
            )
    return root


class Tire(Rig):
    balanced = "circuit"

    def configure(self):
        self.tire = tire(self)
        self.swing = self.action == "swing"
        pf = self.pf
        if self.swing:
            self.tire.location = (0, -0.911, 0.137)
            self.poses = (1, 25, 46)
            self.mallet = self.move(pf.empty("Rubber training mallet"))
            self.mallet.rotation_mode = "QUATERNION"
            handle = pf.cyl(
                "Handle", RADIUS, 0.813, (0, 0, 0.275), mat="frame", parent=self.mallet
            )
            pf.box(
                "Rubber head",
                (0.207, 0.115, 0.116),
                (0, 0, 0.694),
                mat="rubber",
                bevel=0.022,
                parent=self.mallet,
            )
            pf.box(
                "Stripe",
                (0.067, 0.117, 0.12),
                (0, 0, 0.694),
                mat="accent",
                bevel=0.008,
                parent=self.mallet,
            )
            for k, s in SIDES:
                self.grip(k, handle, self.mallet)
        else:
            self.poses = (1, 39, 70)
            self.free_feet()
            for k, s in SIDES:
                cradle(self.p, k, 0.277)

    def place(self, u):
        if self.swing:
            self.s = 1 if u < 0.5 else -1
            t = u * 2 % 1
            self.up = window(t, 0, 0.421, 0.525, 0.867)
            self.trunk(
                (0, 0.219 - 0.175 * self.up, 0.602 + 0.234 * self.up),
                51 - 48 * self.up,
                yaw=self.s * 12 * self.up,
                twist=self.s * 19 * self.up,
                head=-11 * (1 - self.up),
            )
            self.feet(self.ankles, {}, 0.463, 0.234)
            return
        # Track forward with the athlete. The next repetition begins with
        # the same relative tire position after the follow-through.
        self.angle = q = track(
            u,
            [
                (0, 0.0),
                (0.067, 0.033),
                (0.284, 0.79),
                (0.451, 1.312),
                (0.636, 1.889),
                (0.773, pi),
                (0.85, pi),
                (1, pi),
            ],
        )
        self.progress = p = ease(u, 0.243, 0.99)
        self.tire.location = Vector(
            (
                0,
                -1.246 + 0.526 * cos(q) + 1.052 * p,
                0.134 * abs(cos(q)) + 0.539 * sin(q),
            )
        )
        self.tire.rotation_quaternion = rot(q * 180 / pi).to_quaternion()
        self.sink = d = 1 - window(u, 0.042, 0.409, 0.822, 1)
        self.trunk((0, 0.056 + 0.148 * d, 0.809 - 0.344 * d), 19 + 39 * d, head=-18 * d)
        ankles = {}
        for k, s in SIDES:
            sweep = 0.439 * window(
                u,
                0.21 if s > 0 else 0.466,
                0.427 if s > 0 else 0.691,
                0.521 if s > 0 else 0.751,
                0.781 if s > 0 else 0.996,
            )
            ankles[k] = Vector(
                (
                    s * 0.197,
                    -0.034 - 0.46 * sweep,
                    0.067 + 0.073 * abs(sin(2 * pi * sweep)),
                )
            )
        self.feet(ankles, {}, 0.412, 0.236)

    def arms(self, u):
        if self.swing:
            sign = self.s
            t = u * 2 % 1
            sh = self.shoulders()
            arc = rot(-self.up * sign * 21, "Z") @ rot(-66 - 105 * self.up) @ (-Z)
            pos = sh + Vector(
                (
                    sign * 0.281 * self.up,
                    -0.251 + 0.167 * self.up,
                    -0.427 + 0.496 * self.up,
                )
            )
            pos.z += 0.319 * (1 - self.up) - 0.079 * self.up
            self.mallet.location = pos
            self.mallet.rotation_quaternion = Z.rotation_difference(arc)
            for k, s in SIDES:
                off = s * 0.073 + 0.189 * self.up * (s > 0)
                point = pos + arc * off
                self.attach(
                    k,
                    point,
                    -arc,
                    unit(-s * 0.298, -0.825, 0.267),
                    unit(0.763 * s, 0.357, -1),
                )
            return
        contact = self.tire.location + self.tire.rotation_quaternion @ Vector(
            (0, 0.469, -0.085)
        )
        released = window(u, 0.461, 0.696, 0.811, 0.994)
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            point = contact + s * 0.197 * X
            delta = point - sh
            wrist = sh + delta.normalized() * min(0.479, delta.length)
            wrist = wrist.lerp(sh + unit(0.365 * s, -0.883, -0.379) * 0.438, released)
            t = ease(u, 0.288, 0.53)
            self.palm(
                k,
                wrist,
                unit(0.623 * s, 0.726, -1),
                unit(0.086 * s, -1 + 0.75 * t, 0.056 + 0.893 * t),
                unit(0, -t, 1 - t),
                True,
            )


PATTERNS.update(tire=Tire)
