"""Suspended loads. Straps terminate at the hand bar, ring or foot cradle."""

from math import cos, pi, radians, sin, sqrt

from assemblies import RADIUS, line
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot, spread_hand
from mathutils import Matrix, Vector
from rigging import SIDES, grip_axis, palm_rotation
from series_rig import Rig, X, Y, Z, bell_curve, track
from studio import update


def ring(pf, root):
    radius = 0.107

    def at(i):
        a = (i - 0.5) * pi / 12
        rise = 1 - cos(a)
        # Reduce curvature at the grip over the width of the closed hand.
        return Vector(
            (
                sin(a) * radius,
                0,
                radius * rise * (0.17 + 0.83 * ease(rise, 0.071, 0.434)),
            )
        )

    for i in range(24):
        piece = pf.place_frame_bar(
            "Wood ring", at(i), at(i + 1), RADIUS, "accent", root
        )
        piece.scale.z += 0.062
        if i == 0:
            grip = piece
    return grip


class Sling(Rig):
    def configure(self):
        self.rings = self.params.get("ring", False)
        self.one = self.params.get("one", False)
        self.handles = {}
        self.cradles = {}
        self.leads = {}
        self.kind_of_end = self.params.get("end", "hands")
        self.bars = {}
        self.starts = {}
        self.pin_y = -0.872
        self.pin_x = 0
        self.height = 2.185
        self.spread = 0.264 if self.rings else 0.064
        self.initialize()
        pf = self.pf
        w = self.spread * 2 + 0.18
        pf.cyl(
            "Suspension rail",
            0.023,
            w,
            (self.pin_x, self.pin_y, self.height),
            (0, 90, 0),
            mat="frame_mid",
        )
        for s in (-1, 1):
            pf.cyl(
                "Cap",
                0.034,
                0.032,
                (self.pin_x + s * w * 0.48, self.pin_y, self.height),
                (0, 90, 0),
                mat="steel",
            )
        for k, s in SIDES:
            if self.one and k != self.params.get("active", "L"):
                continue
            pin = self.starts[k] = Vector(
                (
                    self.pin_x + (0 if self.one else self.spread * s),
                    self.pin_y,
                    self.height,
                )
            )
            pf.box("Buckle", (0.056, 0.063, 0.077), pin, mat="grip")
            root = self.handles[k] = self.move(pf.empty("Moving hanger." + k))
            root.rotation_mode = "QUATERNION"
            if self.rings:
                surface = ring(pf, root)
            elif self.kind_of_end == "foot":
                sign = 1 if k == "L" else -1
                # Fit a wide U strap around the shoe. The foot rests on a
                # transverse web, with a separate free strap on either side.
                rest = pf.pad(
                    "Sole web",
                    (0.117, 0.043, 0.014),
                    (0.006 * sign, -0.102, -0.073),
                    parent=root,
                )
                self.extra_contacts["stirrup." + k] = ("foot." + k, rest)
                for j in (-1, 1):
                    pf.box(
                        "Side web",
                        (0.007, 0.043, 0.093),
                        (0.006 * sign + j * 0.055, -0.102, -0.025),
                        mat="accent",
                        parent=root,
                    )
                self.cradles[k] = [
                    self.rod("Suspension loop", 0.006, "frame_mid") for _ in range(4)
                ]
                surface = None
            else:
                surface = pf.cyl(
                    "Rubber handle",
                    RADIUS,
                    0.164,
                    (0, 0, 0),
                    (0, 90, 0),
                    mat="grip",
                    parent=root,
                )
                for sign in (-1, 1):
                    pf.cyl(
                        "End plug",
                        0.018,
                        0.024,
                        (0.079 * sign, 0, 0),
                        (0, 90, 0),
                        mat="accent",
                        parent=root,
                    )
                    pf.place_frame_bar(
                        "Sling tab",
                        (0.078 * sign, 0, 0),
                        (0.078 * sign, 0, 0.049),
                        0.007,
                        "frame_mid",
                        root,
                    )
                    pf.place_frame_bar(
                        "Sling end",
                        (0.078 * sign, 0, 0.049),
                        (0, 0, 0.145),
                        0.009,
                        "frame_mid",
                        root,
                    )
                pf.box(
                    "Tension lock",
                    (0.043, 0.037, 0.038),
                    (0, 0, 0.142),
                    mat="steel",
                    parent=root,
                )
            if surface:
                self.grip(k, surface, root)
            self.leads[k] = [
                self.move(pf.box("Strap", (0.032, 0.021, 1), mat=m, bevel=0.001))
                for m in ("frame_mid", "accent", "frame_mid")
            ]

    def initialize(self):
        pass

    def strap(self, k, point, axis):
        root = self.handles[k]
        pin = self.starts[k]
        z = (pin - point).normalized()
        x = axis.normalized()
        y = z.cross(x).normalized()
        if y.length < 0.02:
            raise ValueError("Strap has no transverse axis")
        z = x.cross(y).normalized()
        if self.rings and self.action in (
            "hold",
            "L",
            "dip",
            "ring_push",
            "ring_plank",
            "muscle",
        ):
            # Ring support requires canting the top out past the forearm.
            outward = X if k == "L" else -X
            if self.action == "muscle":
                outward = outward * ease(135 - self.hand_angle, 0, 132)
            normal = z + outward * (1.293 if self.action == "dip" else 0.63)
            y = normal.cross(x).normalized()
            z = x.cross(y).normalized()
        if self.action in ("press", "clock", "one_leg", "fly", "extension"):
            # The strap returns over the back of the hand, clear of the ulna.
            swing = radians(
                (52 if self.action != "extension" else 34) * (1 if k == "L" else -1)
            )
            y, z = y * cos(swing) + z * sin(swing), z * cos(swing) - y * sin(swing)
        root.location = point
        root.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()
        h = 0.214 if self.rings else 0.124 if self.kind_of_end == "foot" else 0.145
        base = point + h * z
        self.web(k, base, pin)

    def stirrup(self, k, s):
        foot = "foot." + k
        frame = (
            self.rig.matrix_world.to_3x3()
            @ self.p.pose[foot].matrix.to_3x3()
            @ self.rig.data.bones[foot].matrix_local.to_3x3().inverted()
        )
        root = self.handles[k]
        root.location = ankle = self.joint("foot", k)
        root.rotation_quaternion = frame.to_quaternion()
        centre = ankle + frame @ Vector((0.006 * s, -0.102, -0.026))
        fore = (
            -1 if getattr(self, "supine", False) or getattr(self, "side", False) else 1
        )
        base = centre + Vector((0, 0.102 * fore, 0.306))
        for i, j in enumerate((-1, 1)):
            a = centre + frame @ Vector((0.055 * j, 0, 0.039))
            b = base + Vector((0.08 * j, 0, -0.082))
            line(self.cradles[k][2 * i], a, b)
            line(self.cradles[k][2 * i + 1], b, base)
        self.web(k, base, self.starts[k])

    def web(self, k, base, pin):
        for o, lo, hi in zip(self.leads[k], (0, 0.187, 0.814), (0.188, 0.815, 1.0)):
            a = base.lerp(pin, lo)
            b = base.lerp(pin, hi)
            line(o, a, b)
            # A webbing width perpendicular to the view of the anchor.
            zz = (b - a).normalized()
            yy = zz.cross(unit(1, 0.681, 0)).normalized()
            o.rotation_quaternion = (
                Matrix((yy.cross(zz), yy, zz)).transposed().to_quaternion()
            )

    def latch(self, k, point, axis, aim, pole):
        self.attach(k, point, axis, aim, pole)
        self.strap(k, point, axis)


class Lean(Sling):
    def initialize(self):
        a = self.action
        self.push = a in (
            "press",
            "clock",
            "fly",
            "one_leg",
            "extension",
            "tricep",
            "rollout",
        )
        self.kneel = a in ("tricep", "rollout")
        self.low = a in ("inverted", "supine")
        self.side_curl = a == "side_curl"
        self.reach = a in ("T", "Y", "I", "split", "face", "W", "rotate")
        self.initial = (
            31 if self.push else -62 if self.low else -39 if self.reach else -35
        )
        if self.push:
            self.pin_y = 0.617
            self.spread = 0.422 if a in ("press", "fly", "clock", "one_leg") else 0.258
            if self.one:
                self.pin_x = 0.41
        elif self.side_curl:
            self.pin_x = 1.097
            self.pin_y = -0.127
        elif self.low:
            self.pin_y = -0.414
        if a == "one_leg":
            self.free_feet("R")
        if self.kneel:
            if a == "rollout":
                self.pin_y = -1.137
            self.free_feet()
            pad = self.pf.pad("Knee mat", (0.641, 0.435, 0.037), (0, 0.032, 0.0185))
            for k, _ in SIDES:
                self.extra_contacts["knee." + k] = ("leg." + k, pad)
        if self.alternating:
            self.poses = (1, 23, 68)
        if self.params.get("end_start"):
            self.poses = (1, 20, 38)
        self.rest = None

    def path(self, s, u):
        a = self.action
        r = abs(u)
        sign = 1 if s > 0 else -1
        fore = unit(0, -1, -0.04)
        upper = unit(0.075 * s, -1, 0.112)
        axis = None
        grip = "neutral"
        if a in ("press", "one_leg", "clock", "fly"):
            open_arm = a == "fly" or a == "clock" and s * u > 0
            if open_arm:
                fore = rot(s * 67 * r, "Z") @ unit(0, -1, -0.04)
                upper = rot(s * 81 * r, "Z") @ unit(0.075 * s, -1, 0.112)
                axis = rot(s * 67 * r, "Z") @ (s * X)
            else:
                upper = upper.lerp(unit(0.749 * s, 0.227, -0.774), r)
                fore = fore.lerp(unit(0.094 * s, -1, 0.176), r)
                axis = unit(s, 0, -0.473 * r)
        elif a in ("curl", "supine", "reverse", "side_curl"):
            grip = "pronated" if a == "reverse" else "supinated"
            upper = unit(0.15 * s, -1, 0.124)
            fore = rot(-8 - 112 * r) @ (-Y) + 0.103 * s * X
            if a == "side_curl":
                upper = unit(1, -0.25, 0.116)
                fore = rot((-107 * r - 6) * s, "Y") @ X - 0.16 * Y
                axis = -Y
        elif a in ("extension", "tricep", "rollout"):
            grip = "pronated"
            upper = unit(0.251 * s, -1, 0.375 + r * 0.188)
            fore = rot(-13 - 118 * r) @ (-Y) + 0.032 * s * X
            if a == "rollout":
                upper = rot(-76 * r) @ (-Y) + 0.102 * s * X
                fore = rot(-69 * r) @ (-Y) + 0.028 * s * X
        elif a in ("face", "rotate", "W"):
            upper = upper.lerp(
                unit(s, -0.109, 0.097), ease(r, 0.0, 0.72) if a == "rotate" else r
            )
            if a == "rotate":
                fore = fore.lerp(unit(0.067 * s, -0.119, 1), ease(r, 0.566, 0.96))
            else:
                fore = fore.lerp(
                    unit(s * (-0.115 if a == "W" else -0.701), -0.51, 0.826), r
                )
        elif a in ("T", "Y", "I", "split"):
            end = {
                "T": unit(s, -0.063, 0.03),
                "Y": unit(0.782 * s, -0.079, 1),
                "I": unit(0.113 * s, -0.151, 1),
                "split": unit(s * 0.476, -0.486, sign * (1 if u >= 0 else -1)),
            }[a]
            upper = upper.lerp(end, r)
            fore = fore.lerp(end - 0.182 * Y, r)
            axis = unit(s, 0, -0.196) if a in ("I", "split") else None
        else:
            upper = upper.lerp(unit(0.31 * s, 0.317, -1), r)
            fore = fore.lerp(unit(-0.106 * s, -0.93, 0.32), r)
        f = fore.normalized()
        return (
            upper.normalized(),
            f,
            axis if axis is not None else grip_axis(f, grip, s),
        )

    def predict(self, k, s, u):
        a, f, x = self.path(s, u)
        local = Vector((0.197 * s, -0.026, 0.891 if self.kneel else 1.289))
        end = local + self.p.upper_arm_len * a + self.p.lower_arm_len * f
        return end + palm_rotation(self.rig, k, x, f, s) @ self.grip_offsets[k]

    def place(self, u):
        a = self.action
        if self.params.get("end_start"):
            u = 1 - u
        self.current = u
        r = abs(u)
        if self.side_curl:
            self.basis = rot(-29 + 19 * r, "Y")
            self.trunk(
                (-0.350 + 0.228 * r, 0.027, 0.683 + 0.138 * r), roll=-29 + 19 * r
            )
            self.feet(self.ankles, {})
            return
        center = Vector((0, -0.024, 0.07))

        def length(p, amount):
            return sum(
                ((rot(p) @ self.predict(k, s, amount) + center) - self.starts[k]).length
                for k, s in SIDES
                if k in self.handles
            ) / len(self.handles)

        if self.rest is None:
            self.rest = length(self.initial, 0.0)
        # A taut suspension trainer does not extend as the athlete moves.
        # Solve the inclination rather than directly interpolating the hip.
        lo, hi = (16, 68) if self.push else (-79, -4)
        for i in range(11):
            mid = (lo + hi) * 0.5
            if (length(mid, u) > self.rest) == self.push:
                hi = mid
            else:
                lo = mid
        pitch = (lo + hi) * 0.5
        if a == "split":
            pitch = -39 + 29 * r
        if a == "rollout":
            pitch = 9 + 52 * r
        twist = -43 * (1 - r) if a == "open" else 0
        self.basis = m = rot(pitch)
        h = center + m @ Vector((0, 0.048, 0.393 if self.kneel else 0.787))
        self.trunk(
            h,
            pitch,
            twist=twist,
            head=-7 if self.push else 3,
            forward=7 - 14 * r if not self.push else 0,
        )
        if self.kneel:
            self.feet(
                {k: Vector((s * 0.159, 0.377, 0.104)) for k, s in SIDES},
                {"L": 132, "R": 132},
            )
        else:
            feet = {k: b.copy() for k, b in self.ankles.items()}
            if a == "one_leg":
                feet["R"] = (
                    self.joint("upperleg01", "R")
                    + rot(pitch + 13) @ unit(-0.102, 0, -1) * 0.787
                )
            self.feet(feet, {"R": 42} if a == "one_leg" else {}, 0.121, 0.117)

    def arms(self, u):
        t = self.current
        for k, s in SIDES:
            if k not in self.handles:
                if self.action == "open":
                    plane = self.basis @ rot(-114 * (1 - abs(t)), "Z")
                    f = plane @ (-Y)
                    self.palm(
                        k,
                        self.joint("upperarm01", k) + f * 0.469,
                        plane @ unit(-0.287, 0.04, -1),
                        f,
                        plane @ X,
                        True,
                    )
                elif self.push:
                    self.loose(k, s, "forward")
                else:
                    self.loose(k, s, "hips")
                continue
            arm, fore, axis = self.path(s, t)
            m = self.basis
            pos, axis = self.fk(k, s, m @ arm, m @ fore, axis=m @ axis)
            self.strap(k, pos, axis)


class Assisted(Sling):
    def initialize(self):
        a = self.action
        self.pin_y = -1.072
        if a in ("single", "pistol", "plane", "cross"):
            self.free_feet("R")
        if a in ("reverse_step", "lateral", "bound"):
            self.free_feet()
        if a == "bound":
            self.balanced = "circuit"
            self.poses = (1, 23, 47)
        if a == "rotate_core":
            self.pin_y = -0.244
            self.pin_x = 1.117
        if a == "rear":
            self.posture = "hips"
            self.free_feet("R")
            self.pin_y = 0.717
        self.motion = 0

    def place(self, u):
        a = self.action
        d = 1 - u if a == "row_squat" else u
        self.motion = d
        if a in ("squat", "row_squat"):
            self.squat(d, drop=0.427, tilt=15)
        elif a in ("hinge", "plane"):
            self.trunk((0, 0.023 + 0.227 * d, 0.855 - 0.124 * d), 66 * d, head=-13 * d)
            feet = {k: v.copy() for k, v in self.ankles.items()}
            if a == "plane":
                feet["R"] = (
                    self.joint("upperleg01", "R") + rot(24 + 58 * d) @ (-Z) * 0.771
                )
            self.feet(feet, {"R": 23 + 58 * d} if a == "plane" else {})
        elif a in ("single", "pistol"):
            from free_squats import OneLeg

            self.shrimp = False
            OneLeg.place(self, d * (0.84 if a == "single" else 1))
        elif a == "bound":
            jump = bell_curve((u - 0.377) / 0.288)
            d = window(u, 0, 0.212, 0.248, 0.387) + 0.56 * window(
                u, 0.641, 0.747, 0.781, 0.991
            )
            self.motion = d
            self.trunk((0, 0.012 + 0.177 * d, 0.848 - 0.367 * d + 0.224 * jump), 20 * d)
            self.feet(
                {k: v + 0.256 * jump * Z for k, v in self.ankles.items()},
                {"L": 21 * jump, "R": 21 * jump},
            )
        elif a == "reverse_step":
            self.step_back(u)
        elif a == "lateral":
            step = ease(u, 0, 0.453)
            squat = ease(u, 0.265, 1)
            self.trunk(
                (
                    0.297 * step + 0.231 * squat,
                    0.027 + 0.131 * squat,
                    0.855 - 0.102 * step - 0.193 * squat,
                ),
                21 * squat,
            )
            self.feet(
                {
                    "L": self.ankles["L"]
                    + 0.605 * step * X
                    + 0.125 * bell_curve(step) * Z,
                    "R": self.ankles["R"],
                },
                {},
            )
        elif a == "cross":
            self.trunk(
                (0.026, 0.041 + 0.136 * d, 0.844 - 0.318 * d), 26 * d, head=-9 * d
            )
            self.feet(
                {
                    "L": self.ankles["L"],
                    "R": Vector(
                        (-0.137 + 0.421 * d, 0.151 + 0.438 * d, 0.142 + 0.054 * d)
                    ),
                },
                {"R": 25 + 44 * d},
            )
        elif a == "rear":
            self.trunk((0.038, 0.135 + 0.164 * d, 0.826 - 0.319 * d), 8 + 9 * d)
            self.feet(
                {
                    "L": self.ankles["L"],
                    "R": Vector((-0.133, 0.493 + 0.239 * d, 0.326 - 0.122 * d)),
                },
                {"R": 111 - 21 * d},
            )
        elif a == "rotate_core":
            self.trunk(
                (-0.186 + 0.163 * u, 0.033, 0.798 + 0.038 * u),
                roll=-16 + 15 * u,
                yaw=13 * u,
                twist=38 * u,
            )
            self.feet(self.ankles, {})
        else:
            raise ValueError(a)

    def arms(self, u):
        if self.action == "rear":
            self.stirrup("R", -1)
            for k, s in SIDES:
                self.loose(k, s, "hips")
            return
        d = self.motion
        for k, s in SIDES:
            if self.action == "rotate_core":
                m = rot(4 + 48 * u, "Z")
                direction = m @ (-Y)
                point = self.shoulders() + direction * 0.457 + m @ X * (s * 0.096)
                self.latch(k, point, m @ (s * X), direction, m @ unit(s, 0.19, -0.793))
                continue
            sh = self.joint("upperarm01", k)
            reach = 0.332 + 0.208 * d
            if self.action in ("plane", "hinge"):
                reach = 0.525
            if self.action == "row_squat":
                reach = 0.248 + 0.288 * d
            lift = -0.371 + 0.931 * d
            if self.action in ("hinge", "plane"):
                lift = -0.53 + 0.419 * d
            elif self.action in ("single", "pistol"):
                lift = -0.44 + 0.743 * d
            elif self.action == "row_squat":
                lift = -0.243 + 0.814 * d
            aim = unit(0.056 * s, -1, lift)
            point = sh + aim * reach
            self.latch(
                k, point, unit(0, -aim.z, aim.y), aim, unit(s * 0.648, 0.518, -1)
            )


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)


PATTERNS = {"lean": Lean, "assisted": Assisted}


class MatWork(Sling):
    """The leg support can be a suspended cradle, slider or rolling ball."""

    def initialize(self):
        self.free_feet()
        a = self.action
        self.supine = a in ("curl", "bridge")
        self.side = a == "side"
        self.saw = a == "saw"
        self.hanging_hands = a in ("ring_plank", "ring_push", "ball_push")
        self.level = self.params.get("elevation", 0.315)
        self.hand_level = (
            self.params.get("hand_height", 0.184) if self.hanging_hands else 0
        )
        self.pin_y = (
            -0.286
            if self.hanging_hands
            else -0.713
            if self.supine or self.side
            else 0.752
        )
        self.height = 1.677
        if a in ("atomic", "burpee"):
            self.balanced = "circuit"
            self.poses = (1, 22, 61) if a == "atomic" else (1, 39, 81)
            if a == "burpee":
                self.height = 2.18
        if self.hanging_hands:
            self.spread = 0.341
            self.height = 1.43
        if not self.hanging_hands:
            for k, s in SIDES:
                spread_hand(self.p, k, s)
            if a not in ("burpee", "wall", "adduct"):
                self.ground_contacts = (
                    ["fore.R"]
                    if self.side
                    else ["fore.L", "fore.R"]
                    if self.saw
                    else ["hand.L", "hand.R"]
                )
        elif self.rings:
            self.level = 0.192
            self.ground_contacts = ["foot.L", "foot.R"]

    def phases(self, u):
        a = self.action
        self.flow = self.lift = self.crouch = 0.0
        dip = tuck = fold = saw = 0.0
        if a in ("push", "ring_push", "ball_push"):
            dip = u
        elif a == "plank":
            dip = 0.211 * (1 - u)
        elif a == "ring_plank":
            dip = 0.176 * (1 - u)
        elif a == "saw":
            saw = 0.137 * u
        elif a == "tuck":
            tuck = u
        elif a == "pike":
            fold = u
        elif a == "inverted":
            fold = 1.26
            dip = 0.632 * u
        elif a == "atomic":
            dip = 0.912 * window(u, 0, 0.201, 0.243, 0.443)
            tuck = window(u, 0.486, 0.684, 0.75, 0.991)
        elif a == "burpee":
            self.flow = window(u, 0.184, 0.34, 0.511, 0.668)
            self.crouch = window(u, 0, 0.185, 0.662, 0.826)
            self.lift = bell_curve(ease(u, 0.826, 0.996))
            dip = 0.926 * window(u, 0.342, 0.423, 0.435, 0.509)
        return dip, tuck, fold, saw

    def place(self, u):
        if self.supine:
            self.back(u)
            return
        if self.side:
            self.trunk((0, 0, 0), -87, -90, side=-17 * (1 - u))
            self.rig.location += Vector((0, 0.276, 0.273)) - self.joint(
                "upperarm01", "R"
            )
            update()
            self.ankle_targets = {}
            for k, s in SIDES:
                hip = self.joint("upperleg01", k)
                dx = 0.103 * s - hip.x
                dz = self.level + 0.044 * s - hip.z
                b = hip + Vector(
                    (dx, -sqrt(max(0.07, 0.805**2 - dx * dx - dz * dz)), dz)
                )
                self.ankle_targets[k] = b
                bent_leg(self.p, k, b, unit(-1, -0.054, 0.083), -69, 0.078)
                from lateral_floor import tilt_sole

                tilt_sole(self, k, rot(-46, "Y"))
            return
        from math import asin, degrees

        dip, tuck, fold, saw = self.phases(u)
        z = (
            (0.534 if self.hanging_hands else 0.5)
            - (0.366 if self.hanging_hands else 0.255) * dip
            + self.hand_level
        )
        if self.action == "ball_push":
            z = 0.998 - 0.241 * dip
        if self.saw:
            z = 0.279 - 0.037 * u + 0.011 * bell_curve(u)
        if self.action == "inverted":
            z = 0.486 - 0.196 * dip
        if self.action == "burpee":
            self.burpee(dip)
            return
        angle = (
            90
            - degrees(asin(max(-0.8, min(0.8, (z - self.level) / 1.279))))
            + 59 * fold
            + 7 * tuck
        )
        self.trunk((0, 0, 0), angle, head=-13, flex=15 * tuck)
        self.rig.location += (
            Vector(
                (
                    0,
                    -0.318
                    + (0.052 if getattr(self, "rolling", False) else -0.089) * dip
                    + saw
                    - 0.104 * fold,
                    z,
                )
            )
            - self.shoulders()
        )
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            h = self.joint("upperleg01", k)
            x = (0.103 if self.hanging_hands else 0.116) * s
            z = self.level + 0.179 * bell_curve(tuck) + 0.117 * fold
            free_span = sqrt(max(0.028, 0.805**2 - (h.z - z) ** 2 - (h.x - x) ** 2))
            target = Vector((x, h.y + free_span * (1 - 0.763 * tuck), z))
            self.ankle_targets[k] = target
            bent_leg(
                self.p,
                k,
                target,
                unit(0.166 * s, -0.115, -1),
                76 + 32 * tuck - 19 * fold,
                0.051,
            )

    def burpee(self, dip):
        step = self.flow
        low = self.crouch
        jump = self.lift
        pitch = 5 + low * 27 + step * (48 + 12 * dip) + 15 * bell_curve(step)
        self.trunk((0, 0, 0), pitch, flex=low * (1 - step) * 61, head=-16 * low)
        center = Vector((0.049, -0.074, 1.264 + 0.15 * jump)).lerp(
            Vector((0, -0.316 - 0.084 * dip, 0.505 - 0.264 * dip)), low
        )
        self.rig.location += center - self.shoulders()
        update()
        self.ground_contacts = []
        self.ankle_targets = {}
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            x = 0.119 * s
            z = 0.312 if s < 0 else 0.192
            length = sqrt(max(0.1, 0.806**2 - (z - hip.z) ** 2 - (x - hip.x) ** 2))
            target = Vector((x, hip.y + length, z))
            if s > 0:
                start = Vector((0.129, -0.116, 0.067 + 0.191 * jump))
                tilt = 77 * step + 13 * jump
            else:
                start = Vector((-0.149, 0.473, 0.317 + 0.107 * jump))
                tilt = 98 - 18 * step
            ankle = start.lerp(target, step)
            if s > 0:
                ankle.z += 0.073 * bell_curve(step)
            pole = unit(0.24 * s, -1 + 0.847 * step, -0.14 - 0.86 * step)
            bent_leg(self.p, k, ankle, pole, tilt, 0.067)
            self.ankle_targets[k] = ankle

    def measure(self, u, p, ids, patches, pen, contact):
        if self.action != "burpee":
            return
        self.phases(u)
        if self.crouch >= 0.999:
            for k in ("hand.L", "hand.R"):
                contact["palm support " + k] = abs(1000 * float(p[ids[k], 2].min()))
        if self.lift == 0 and self.flow in (0, 1):
            contact["takeoff"] = abs(1000 * float(p[ids["foot.L"], 2].min()))

    def back(self, u):
        bridge = self.action == "bridge"
        if self.level < 0.19:
            pitch = -106 - 25 * u if not bridge else -90 - 33 * u
        else:
            pitch = -111 - 21 * u if not bridge else -90 - 39 * u
        self.trunk((0, 0, 0), pitch, flex=-90 - pitch, head=-1)
        self.rig.location += Vector((0, 0.507, 0.106)) - self.shoulders()
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            z = self.level
            if bridge:
                y = -0.487
            else:
                y = hip.y - sqrt(max(0.09, 0.805**2 - (hip.z - z) ** 2)) + 0.337 * u
            target = Vector((s * 0.119, y, z))
            self.ankle_targets[k] = target
            bent_leg(self.p, k, target, unit(s * 0.093, -0.134, 1), -60 + 12 * u, 0.056)

    def arms(self, u):
        from freebody import flat_frame

        for k, s in SIDES:
            if self.side:
                if k == "R":
                    self.palm(
                        k,
                        (-0.249, 0.264, 0.061),
                        unit(0.181, -0.172, -1),
                        unit(-1, 0.104, -0.12),
                        -Z,
                        True,
                    )
                else:
                    self.loose(k, s, "hips")
            elif self.supine:
                self.palm(
                    k,
                    (s * 0.345, 0.069, 0.027),
                    unit(s, 0.076, -0.152),
                    unit(0.183 * s, -1, -0.032),
                    -Z,
                    True,
                )
            elif self.saw:
                self.palm(
                    k,
                    (s * 0.203, -0.546, 0.031),
                    unit(s * 0.114, 0.246, -1),
                    unit(-s * 0.104, -1, -0.054),
                    -Z,
                    True,
                )
            elif self.hanging_hands:
                self.on_hand(k, s, u)
            else:
                airborne = 0
                shift = Vector((0, 0, 0))
                point = Vector(
                    (s * 0.231, -0.369 if self.action == "inverted" else -0.328, 0.029)
                )
                if self.action == "burpee":
                    airborne = 1 - self.crouch
                    sh = self.joint("upperarm01", k)
                    shift = (
                        sh + rot(-7 - 82 * self.lift) @ unit(0.184 * s, 0, -1) * 0.451
                    )
                    point = point.lerp(shift, airborne)
                    off = point - sh
                    point = sh + off.normalized() * min(off.length, 0.478)
                m = rot((71 - 79 * self.lift) * airborne) @ flat_frame(s)
                self.palm(
                    k, point, unit(s * 0.787, 1, -0.037), m @ (-Y), m @ (-Z), True
                )
            self.support(k, s, u)

    def on_hand(self, k, s, u):
        point = Vector((s * (0.235 + 0.021 * u), -0.297, self.hand_level))
        self.latch(k, point, unit(0.16 * s, 1, 0), -Z, unit(0.617 * s, 1, 0.061))

    def support(self, k, s, u):
        if not self.hanging_hands and k in self.handles:
            self.stirrup(k, s)


class Rings(Sling):
    """Suspension support, hang, dip and the transition from pull to support."""

    def initialize(self):
        self.pin_y = 0
        self.height = 2.524
        self.spread = 0.465 if self.action == "dip" else 0.346
        self.free_feet()
        a = self.action
        self.ring_h = 2.146 if a in ("hang", "muscle") else 1.01 if a == "L" else 1.297
        if a == "muscle":
            self.height = 3.236
            self.poses = (1, 23, 44)

            # Preserve a short hold but spend more time in the transition.
            def phase(f):
                d = min(f, 89 - f, 42)
                a = min(d, 42 - d)
                edge = (a * a / 6 if a < 3 else a - 1.5) / 39
                return edge if d <= 21 else 1 - edge

            self.balanced = tuple(phase(i) for i in range(90))

    def place(self, u):
        a = self.action
        if a == "muscle":
            relative = track(
                u,
                [
                    (0, Vector((0, 0.047, -0.531))),
                    (0.322, Vector((0, 0.244, -0.203))),
                    (0.493, Vector((0, 0.306, 0.034))),
                    (0.657, Vector((0, 0.053, 0.304))),
                    (0.78, Vector((0, -0.132, 0.367))),
                    (1, Vector((0, 0, 0.539))),
                ],
            )
            pitch = -13 * window(u, 0, 0.258, 0.359, 0.535) + 26 * window(
                u, 0.457, 0.666, 0.718, 0.934
            )
            raise_arm = 11 - 19 * ease(u, 0.131, 0.895)
            flex = 10 + 15 * window(u, 0.236, 0.472, 0.535, 0.884)
            bend = 14 + 24 * window(u, 0.269, 0.47, 0.64, 0.965)
            self.hand_angle = 174 - 168 * ease(u, 0.128, 0.741)
        elif a == "hang":
            pitch = 1
            raise_arm = 14 - 7 * u
            relative = Vector((0, 0.034, -0.526 + 0.014 * u))
            flex, bend = 3 + 5 * u, 7 + 12 * u
            self.hand_angle = 174
        else:
            d = u if a == "dip" else 0.217 * (1 - u) if a == "hold" else 0
            relative = Vector((0, -0.221 * d, 0.529 - 0.339 * d))
            pitch = 3 + 23 * d
            raise_arm = -7 + 10 * d
            flex = 5 + 84 * u if a == "L" else 3
            bend = 7 if a != "dip" else 51
            self.hand_angle = 4 + 18 * d
        self.trunk((0, 0, 0), pitch, head=-5, shrug=raise_arm)
        self.rig.location += Z * self.ring_h + relative - self.shoulders()
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            b = hip + rot(-flex) @ (-Z) * 0.393 + rot(bend - flex) @ (-Z) * 0.412
            b.x = 0.072 * s
            self.ankle_targets[k] = b
            bent_leg(
                self.p,
                k,
                b,
                rot(-flex + bend / 2) @ unit(s * 0.107, -1, 0),
                17 + bend - flex,
                0.054,
            )

    def arms(self, u):
        for k, s in SIDES:
            point = Vector((s * 0.287, 0, self.ring_h))
            f = rot(-self.hand_angle) @ (-Z)
            # The wrist turns under the ring during the transition.
            axis = unit(
                (0.722 if self.action == "muscle" else 0.386) * s,
                cos(radians(self.hand_angle)),
                0,
            )
            self.latch(k, point, axis, f, unit(s * 0.793, 1, 0.027))


PATTERNS.update(mat=MatWork, rings=Rings)


class Stretch(Sling):
    """Supported split stance, half-kneeling and sprint drills."""

    def initialize(self):
        self.free_feet()
        if self.action == "chest":
            self.pin_y = 0.733
        self.spread = 0.136
        self.height = 1.97

    def place(self, u):
        a = self.action
        if a == "chest":
            self.trunk(
                (0, 0.061 - 0.156 * u, 0.794 - 0.018 * u),
                5 + 7 * u,
                head=-5,
                forward=-7 * u,
            )
            self.feet(
                {
                    "L": Vector((0.14, -0.321, 0.067)),
                    "R": Vector((-0.14, 0.266, 0.133)),
                },
                {"R": 25},
                0.092,
            )
        elif a == "hip":
            self.trunk(
                (0, 0.025 - 0.119 * u, 0.423 - 0.032 * u + 0.004 * bell_curve(u)),
                2,
                flex=-3 * u,
            )
            self.feet(
                {
                    "L": Vector((0.155, -0.484, 0.067)),
                    "R": Vector((-0.155, 0.43, 0.063)),
                },
                {"R": 145},
                0.122,
            )
        elif a == "hinge":
            self.trunk(
                (0, 0.048 + 0.123 * u, 0.811 - 0.049 * u), 12 + 46 * u, head=-9 * u
            )
            self.feet(
                {
                    "L": Vector((0.128, -0.316, 0.074)),
                    "R": Vector((-0.128, 0.156, 0.067)),
                },
                {"L": -28},
                0.12,
            )
        else:
            self.trunk((0, 0.308 * (1 - u), 0.528 + 0.321 * u), 27 - 12 * u, head=-12)
            self.feet(
                {
                    "L": Vector((0.129, -0.063, 0.067)),
                    "R": Vector(
                        (
                            -0.132,
                            0.682 - 0.974 * u,
                            0.183 + 0.281 * u + 0.102 * sin(pi * u),
                        )
                    ),
                },
                {"R": 55 - 47 * u},
                0.132,
            )

    def arms(self, u):
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            if self.action == "chest":
                point = sh + unit(s, -0.392 + 0.851 * u, -0.233 + 0.156 * u) * 0.512
                axis = unit(0.275, s, 0.125)
                pole = unit(s * 0.217, 1, -0.552)
            else:
                point = Vector((s * 0.291, -0.595 - 0.081 * u, 1.005 - 0.197 * u))
                if self.action == "hip":
                    point = Vector((s * 0.232, -0.541, 1.012))
                if self.action == "sprint":
                    point = Vector((s * 0.228, -0.401 - 0.202 * u, 0.957 + 0.414 * u))
                axis = unit(0.593, s, 0.215)
                pole = unit(s * 0.232, 0.633, -1)
            direction = point - sh
            point = sh + direction.normalized() * min(
                direction.length, 0.501 if self.action in ("chest", "hinge") else 0.533
            )
            self.latch(k, point, axis, point - sh, pole)


class Climb(MatWork):
    def initialize(self):
        super().initialize()
        self.balanced = "circuit"
        self.poses = (1, 23, 67)

    def place(self, u):
        super().place(0)
        for k, s in SIDES:
            draw = max(0, s * sin(2 * pi * u)) ** 1.34
            ankle = self.ankle_targets[k].copy()
            ankle.y -= 0.456 * draw
            ankle.z += 0.049 * draw
            ankle.x += s * 0.033 * draw
            bent_leg(
                self.p, k, ankle, unit(0.164 * s, -0.413, -1), 76 + 27 * draw, 0.051
            )
            self.ankle_targets[k] = ankle


PATTERNS.update(stretch=Stretch, climb=Climb)
