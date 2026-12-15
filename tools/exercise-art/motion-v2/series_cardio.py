"""Cardio equipment. Feet, cranks, handlebars and seats share a phase."""

from itertools import pairwise
from math import atan, cos, degrees, pi, sin

from assemblies import line
from bar_power import ease, window
from batch_templates import unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_locomotion import Cycle, Run
from series_rig import X, Y, Z


def console(pf, y, z, w=0.337):
    pf.box(
        "Console", (w, 0.058, 0.181), (0, y, z), (-22, 0, 0), mat="frame", bevel=0.015
    )
    pf.box(
        "Display",
        (w * 0.81, 0.013, 0.109),
        (0, y + 0.036, z + 0.005),
        (-22, 0, 0),
        mat="grip",
    )
    pf.box(
        "Meter",
        (w * 0.48, 0.01, 0.016),
        (0, y + 0.041, z + 0.025),
        (-22, 0, 0),
        mat="accent",
    )


def footing(pf, y, w=0.555, z=0.061):
    pf.box("Stabilizer", (w, 0.078, 0.054), (0, y, z), mat="frame")
    for s in (-1, 1):
        pf.box(
            "Rubber cap",
            (0.073, 0.083, z + 0.034),
            (s * w * 0.47, y, (z + 0.034) / 2),
            mat="grip",
        )


def hub(pf, y, z, r, w):
    pf.cyl("Flywheel", r, w, (0, y, z), (0, 90, 0), mat="frame_mid", segs=48)
    for s in (-1, 1):
        for d, m, radius in (
            (0.002, "steel", 0.86),
            (0.01, "frame", 0.794),
            (0.016, "accent", 0.27),
            (0.023, "grip", 0.16),
        ):
            pf.cyl(
                "Hub",
                r * radius,
                0.015,
                (s * (w * 0.5 + d), y, z),
                (0, 90, 0),
                mat=m,
                segs=36,
            )


class Treadmill(Run):
    def configure(self):
        super().configure()
        pf = self.pf
        self.grade = 0.098 if self.action == "incline" else 0.01
        self.h = 0.207
        angle = -degrees(atan(self.grade))
        pf.box(
            "Deck",
            (0.817, 1.847, 0.114),
            (0, 0, self.h - 0.073),
            (angle, 0, 0),
            mat="frame_mid",
            bevel=0.027,
        )
        pf.box(
            "Running belt",
            (0.618, 1.81, 0.022),
            (0, 0, self.h - 0.011),
            (angle, 0, 0),
            mat="grip",
        )
        for s in (-1, 1):
            x = 0.374 * s
            pf.box(
                "Foot rail",
                (0.087, 1.827, 0.036),
                (x, 0, self.h - 0.011),
                (angle, 0, 0),
                mat="frame",
            )
            pf.place_frame_bar("Support", (x, -0.73, 0.255), (x, -0.617, 1.371), 0.039)
            pf.place_frame_bar(
                "Handrail", (x, -0.666, 1.259), (x, -0.157, 1.214), 0.026, "grip"
            )
            pf.box(
                "Belt edge",
                (0.018, 1.767, 0.016),
                (x - 0.034 * s, 0, self.h + 0.007),
                (angle, 0, 0),
                mat="accent",
            )
            footing(pf, s * 0.764, 0.803, self.h - 0.154 - 0.073 * s)
        pf.box("Bridge", (0.816, 0.11, 0.162), (0, -0.657, 1.371))
        console(pf, -0.652, 1.493, 0.596)
        self.slats = [
            self.move(
                pf.box(
                    "Belt marker",
                    (0.045, 0.019, 0.003),
                    (0.271, 0, 0),
                    (angle, 0, 0),
                    mat="steel",
                    bevel=0.001,
                )
            )
            for _ in range(6)
        ]

    def place(self, u):
        t = (u * self.cycles) % 1
        if self.action == "incline":
            self.gait(t, 0.473, 0.097, 0.073, 11, 7)
            self.rig.location.z += self.h
            from studio import update

            update()
            feet = {
                k: p + Z * (self.h - self.grade * p.y)
                for k, p in self.ankle_targets.items()
            }
            tilt = {
                k: -5
                + 28
                * window((t + (0.5 if s < 0 else 0)) % 1, 0.341, 0.505, 0.566, 0.81)
                for k, s in SIDES
            }
            self.feet(feet, tilt, 0.046, 0.063)
            self.amplitude = 27
        else:
            self.run(u, self.h, self.grade)
        for i, o in enumerate(self.slats):
            y = 0.292 * ((i + round(self.cycles * 3.5) * u) % 6 - 3)
            o.location.y = y
            o.location.z = self.h - y * self.grade + 0.002


def wheel(actor, y):
    pf = actor.pf
    center = actor.move(pf.empty("Wheel", (0, y, 0.339)))
    center.rotation_mode = "QUATERNION"
    pf.cyl("Axle", 0.034, 0.112, mat="steel", rot=(0, 90, 0), parent=center)
    for i in range(32):
        a, b = (2 * pi * j / 32 for j in (i, i + 1))
        p = Vector((0, 0.321 * sin(a), 0.321 * cos(a)))
        q = Vector((0, 0.321 * sin(b), 0.321 * cos(b)))
        tyre = pf.place_frame_bar("Tire", p, q, 0.019, "rubber", center)
        tyre.scale.z = 1.057
        if i % 2 == 0:
            pf.place_frame_bar("Spoke", (0, 0, 0), p, 0.003, "steel", center)
    return center


class Bike(Cycle):
    def configure(self):
        super().configure()
        pf = self.pf
        a = self.action
        self.air = a == "air"
        self.outside = a == "road"
        self.crank = Vector((0, -0.063, 0.319))
        self.h = 1.006
        # A narrow nose leaves room for both thighs on the downstroke.
        sit_z = (
            0.865
            if a in ("warm", "cool", "air")
            else 0.849
            if a in ("sprint", "road", "hill")
            else 0.855
        )
        self.saddle = Vector((0, 0.189, sit_z))
        pf.pad("Saddle", (0.134, 0.104, 0.041), self.saddle)
        pf.pad(
            "Saddle nose", (0.032, 0.153, 0.033), self.saddle - Y * 0.118 - Z * 0.012
        )
        pf.place_frame_bar("Seat stem", self.saddle, self.crank, 0.022, "steel")
        pf.place_frame_bar(
            "Seat tube", self.crank, self.saddle.lerp(self.crank, 0.262), 0.035, "frame"
        )
        self.handle_y = (
            -0.659
            if self.outside
            else -0.549
            if a in ("warm", "cool")
            else -0.58
            if a in ("interval", "steady", "hill")
            else -0.593
        )
        self.handle_z = (
            1.137
            if a in ("cool", "warm", "air")
            else 1.057
            if self.outside or a == "sprint"
            else 1.094
        )
        stem = Vector((0, -0.539, 0.795))
        pf.place_frame_bar("Down tube", self.crank, stem, 0.035, "frame_mid")
        pf.place_frame_bar("Top tube", stem, (0, 0.098, 0.723), 0.023, "frame")
        pf.cyl("Chain wheel", 0.109, 0.113, self.crank, (0, 90, 0), mat="frame")
        pf.cyl("Bearing", 0.045, 0.18, self.crank, (0, 90, 0), mat="steel")
        self.wheels = []
        if self.outside:
            # A vented shell, with air between the skull and the protective ribs.
            self.helmet = self.move(pf.empty("Helmet"))
            for i in range(-3, 4):
                x = 0.0295 * i
                drop = (0.0, 0.004, 0.016, 0.049)[abs(i)]
                pts = [
                    (x, y, z - drop)
                    for y, z in (
                        (-0.148, 0.096),
                        (-0.098, 0.139),
                        (-0.044, 0.16),
                        (0.007, 0.163),
                        (0.067, 0.143),
                        (0.105, 0.089),
                    )
                ]
                for p, q in pairwise(pts):
                    pf.place_frame_bar(
                        "Vent rib",
                        p,
                        q,
                        0.014,
                        "accent" if abs(i) == 1 else "frame",
                        parent=self.helmet,
                    )
            for s in (-1, 1):
                pf.place_frame_bar(
                    "Helmet rim",
                    (-0.088, 0.119 * s - 0.021, 0.082),
                    (0.088, 0.119 * s - 0.021, 0.082),
                    0.011,
                    "frame",
                    parent=self.helmet,
                )
            for axle in (-0.664, 0.406):
                self.wheels.append(wheel(self, axle))
                for s in (-1, 1):
                    mount = (s * 0.057, axle, 0.339)
                    pf.place_frame_bar(
                        "Fork",
                        mount,
                        stem if axle < 0 else (0, 0.107, 0.744),
                        0.013,
                        "frame_mid",
                    )
                    if axle > 0:
                        pf.place_frame_bar("Chain stay", mount, self.crank, 0.014)
        else:
            for y in (-0.536, 0.343):
                footing(pf, y)
                pf.place_frame_bar(
                    "Base rail", (0, y, 0.066), self.crank, 0.031, "frame"
                )
            pf.place_frame_bar("Front riser", (0, -0.536, 0.074), stem, 0.028, "frame")
            hub(
                pf,
                -0.575,
                0.375,
                0.308 if self.air else 0.254,
                0.123 if self.air else 0.071,
            )
        self.pedals = {}
        self.handles = {}
        self.levers = {}
        if not self.air:
            pf.place_frame_bar(
                "Riser", stem, (0, self.handle_y, self.handle_z), 0.022, "steel"
            )
            pf.cyl(
                "Bar",
                0.015,
                0.342,
                (0, self.handle_y, self.handle_z),
                (0, 90, 0),
                mat="frame",
            )
        for k, s in SIDES:
            self.pedals[k] = [
                self.rod("Crank", 0.017, "frame_mid"),
                self.rod("Pedal axle", 0.012, "steel"),
                self.move(pf.box("Pedal", (0.123, 0.081, 0.023), mat="grip")),
            ]
            grip = self.rod("Handle", 0.015, "grip")
            self.grip(k, grip)
            self.handles[k] = grip
            if self.air:
                self.levers[k] = self.rod("Fan lever", 0.017, "frame")
                pf.place_frame_bar(
                    "Pivot",
                    (0.166 * s, -0.566, 0.387),
                    (0, -0.566, 0.387),
                    0.035,
                    "steel",
                )

    def place(self, u):
        a = self.action
        extra = (
            window(u, 0.048, 0.373, 0.593, 0.96)
            if a in ("interval", "sprint", "hill")
            else 0
        )
        modulation = sin(2 * pi * u) / (2 * pi)
        rate = -0.623 if a in ("interval", "sprint") else 0.349 if a == "hill" else 0
        if a == "warm":
            rate = 0.17
        t = (self.cycles * (u + rate * modulation)) % 1
        phase = 2 * pi * t
        self.phase = phase
        lean = {
            "road": 41,
            "air": 25,
            "warm": 26,
            "cool": 23,
            "spin": 34,
            "steady": 31,
            "interval": 29,
            "sprint": 38,
            "hill": 32,
        }[a] + extra * 7
        effort = 0.303 + extra * 0.647 + (0.32 if self.air else 0)
        self.trunk(
            (0.023 * effort * sin(phase), 0.163, self.h + 0.006 * cos(phase * 2)),
            lean,
            roll=effort * 3 * cos(phase),
            twist=-effort * 7 * sin(phase),
            head=-lean * 0.618,
        )
        if self.outside:
            self.helmet.location = self.joint("head")
            for obj in self.wheels:
                obj.rotation_quaternion = rot(720 * t).to_quaternion()
        ankles = {}
        tilts = {}
        for k, s in SIDES:
            arm, pin, plate = self.pedals[k]
            axle = self.crank + s * 0.088 * X
            pivot = axle + Vector((0, -s * 0.161 * sin(phase), s * 0.161 * cos(phase)))
            support = pivot + s * 0.069 * X
            tilt = 9 + 13 * s * sin(phase - 0.51)
            plate.rotation_mode = "QUATERNION"
            plate.rotation_quaternion = rot(tilt).to_quaternion()
            plate.location = support
            line(arm, axle, pivot)
            line(pin, pivot, support + 0.049 * s * X)
            ankles[k] = support + rot(tilt) @ Vector((0, 0.087, 0.077))
            tilts[k] = tilt
        self.feet(ankles, tilts, 0.152, 0.049)

    def arms(self, u):
        for k, s in SIDES:
            if self.air:
                pivot = Vector((s * 0.163, -0.566, 0.387))
                point = pivot + rot(-4 + 5.5 * s * sin(self.phase)) @ Vector(
                    (s * 0.079, 0, 0.818)
                )
                axis = (point - pivot).normalized()
                line(self.levers[k], pivot, point - 0.082 * axis)
            else:
                point = Vector((s * 0.216, self.handle_y, self.handle_z))
                axis = unit(1, 0.097 * s, 0)
            self.attach(
                k, point, axis, unit(0.042 * s, -1, -0.771), unit(0.371 * s, 0.633, -1)
            )
            line(self.handles[k], point - 0.086 * axis, point + 0.086 * axis)


class Rower(Cycle):
    def configure(self):
        super().configure()
        pf = self.pf
        footing(pf, -0.911)
        footing(pf, 0.792)
        pf.box("Seat rail", (0.082, 1.856, 0.076), (0, -0.053, 0.211), mat="frame_mid")
        for y in (-0.91, 0.786):
            pf.box("Riser", (0.069, 0.076, 0.163), (0, y, 0.137))
        hub(pf, -0.94, 0.461, 0.278, 0.213)
        pf.place_frame_bar(
            "Monitor mount", (0, -1.034, 0.686), (0, -0.809, 1.061), 0.019
        )
        console(pf, -0.822, 1.072, 0.22)
        self.trolley = self.move(pf.empty("Seat carriage"))
        pf.pad("Sliding pad", (0.313, 0.218, 0.056), (0, 0, 0.295), parent=self.trolley)
        pf.box("Carriage", (0.137, 0.131, 0.051), (0, 0, 0.26), parent=self.trolley)
        self.rail = self.rod("Tether", 0.007, "grip")
        self.bar = self.move(pf.empty("Stroke handle"))
        pf.cyl(
            "Center bar",
            0.013,
            0.471,
            (0, 0, 0),
            (0, 90, 0),
            mat="steel",
            parent=self.bar,
        )
        for k, s in SIDES:
            self.ankles[k] = Vector((s * 0.138, -0.266, 0.254))
            pf.box(
                "Foot brace",
                (0.142, 0.317, 0.043),
                (s * 0.138, -0.365, 0.224),
                (-44, 0, 0),
                mat="frame_mid",
            )
            pf.place_frame_bar(
                "Foot brace support",
                (s * 0.141, -0.392, 0.202),
                (0, -0.371, 0.171),
                0.027,
            )
            surf = pf.cyl(
                "Stroke grip",
                0.016,
                0.147,
                (s * 0.182, 0, 0),
                (0, 90, 0),
                mat="grip",
                parent=self.bar,
            )
            self.grip(k, surf, self.bar, radius=0.016)
        self.poses = tuple(
            1 + round(89 * q / self.cycles)
            for q in (
                (0, 0.132, 0.31) if self.action == "interval" else (0, 0.18, 0.406)
            )
        )

    def place(self, u):
        rate = 0.41 * sin(2 * pi * u) / (2 * pi) if self.action == "interval" else 0
        phase = (self.cycles * (u + rate)) % 1
        self.legs = window(phase, 0.012, 0.253, 0.737, 0.997)
        self.back = window(phase, 0.123, 0.312, 0.587, 0.785)
        self.draw = window(phase, 0.241, 0.406, 0.448, 0.634)
        y = 0.048 + 0.496 * self.legs
        self.trunk(
            (0, y, 0.427),
            1 - 15 * self.back,
            flex=21 * (1 - self.back),
            head=-7 + 12 * self.back,
            forward=9 - 18 * self.draw,
        )
        self.trolley.location.y = y
        self.feet(self.ankles, {"L": -43, "R": -43}, 0.108, 0.062)

    def arms(self, u):
        sh = self.shoulders()
        center = sh + Vector(
            (0, -0.539 + 0.266 * self.draw, -0.083 - 0.178 * self.draw)
        )
        self.bar.location = center
        line(self.rail, Vector((0, -0.913, 0.717)), center)
        for k, s in SIDES:
            self.attach(
                k,
                center + 0.182 * s * X,
                X,
                unit(0, -1, -0.093),
                unit(0.631 * s, 1, -0.463),
            )


class Stepper(Cycle):
    def configure(self):
        super().configure()
        a = self.action
        pf = self.pf
        self.levers = {}
        self.steps = {}
        self.linkages = {}
        self.mill = a == "stairs"
        self.vers = a == "vertical"
        if self.mill:
            self.treads = [
                self.move(
                    pf.box("Moving tread", (0.612, 0.291, 0.049), mat="frame_mid")
                )
                for _ in range(5)
            ]
            for s in (-1, 1):
                pf.place_frame_bar(
                    "Climber casing",
                    (0.342 * s, -0.741, 0.804),
                    (0.342 * s, 0.682, 0.041),
                    0.068,
                )
                pf.place_frame_bar(
                    "Rail post",
                    (0.354 * s, -0.532, 0.624),
                    (0.354 * s, -0.532, 1.522),
                    0.032,
                )
                pf.place_frame_bar(
                    "Handrail",
                    (0.354 * s, -0.532, 1.522),
                    (0.354 * s, -0.199, 1.441),
                    0.013,
                    "frame_mid",
                )
            pf.box("Cowl", (0.783, 0.159, 0.154), (0, -0.671, 0.819), mat="frame")
            pf.box("Tower", (0.082, 0.083, 1.064), (0, -0.599, 1.292), mat="frame")
            console(pf, -0.588, 1.782)
        elif self.vers:
            footing(pf, -0.395, 0.772)
            pf.box("Frame", (0.133, 0.111, 2.271), (0, -0.412, 1.169), mat="frame")
            pf.box("Strip", (0.046, 0.112, 2.118), (0, -0.411, 1.157), mat="accent")
            for s in (-1, 1):
                pf.box(
                    "Handle guide",
                    (0.034, 0.043, 1.011),
                    (s * 0.125, -0.412, 1.677),
                    mat="steel",
                )
                pf.place_frame_bar(
                    "Brace link",
                    (s * 0.282, -0.412, 1.114),
                    (s * 0.047, -0.412, 1.114),
                    0.022,
                    "frame_mid",
                )
                pf.place_frame_bar(
                    "Brace",
                    (s * 0.369, 0.411, 0.048),
                    (s * 0.282, -0.412, 1.114),
                    0.027,
                )
                pf.place_frame_bar(
                    "Stabilizer",
                    (s * 0.369, 0.411, 0.048),
                    (s * 0.369, -0.395, 0.048),
                    0.029,
                )
        else:
            for y in (-0.721, 0.642):
                footing(pf, y, 0.669)
            pf.box(
                "Foot rail", (0.095, 1.436, 0.072), (0, -0.043, 0.079), mat="frame_mid"
            )
            hub(pf, 0.534, 0.302, 0.234, 0.145)
            pf.place_frame_bar(
                "Console mast", (0, -0.681, 0.081), (0, -0.547, 1.403), 0.043
            )
            console(pf, -0.566, 1.453, 0.312)
            pf.cyl(
                "Pivot axle", 0.034, 0.567, (0, -0.565, 0.973), (0, 90, 0), mat="steel"
            )
        for k, s in SIDES:
            handle = self.rod("Handle", 0.016, "grip")
            self.grip(k, handle, radius=0.016)
            if not self.mill:
                self.steps[k] = self.move(
                    pf.box("Foot platform", (0.146, 0.337, 0.036), mat="grip")
                )
                self.levers[k] = self.rod(
                    "Pivot", 0.014 if self.vers else 0.019, "frame_mid"
                )
                self.linkages[k] = self.rod("Linkage", 0.021, "frame")

    def place(self, u):
        t = self.t = (self.cycles * u) % 1
        feet = {}
        if self.mill:
            for i, o in enumerate(self.treads):
                q = (i + 2 * self.cycles * u) % 5
                o.location = (0, 0.292 * (q - 2.5), 0.815 - 0.155 * q)
                o.scale.x = min(1, 5 * min(q, 5 - q))
            z = 1.234 - 0.026 * cos(4 * pi * t)
            self.trunk((0.037 * sin(2 * pi * t), 0.055, z), 13, head=-6)
            for k, s in SIDES:
                f = (t + (0.5 if s < 0 else 0)) % 1
                v = ease(f, 0.519, 0.939)
                q = 1.998 + 2 * (f - v)
                feet[k] = Vector(
                    (
                        s * 0.145,
                        0.292 * (q - 2.5) + 0.062,
                        0.908
                        - 0.155 * q
                        + 0.194 * window(f, 0.502, 0.646, 0.844, 0.997),
                    )
                )
        else:
            self.trunk(
                (
                    0.017 * sin(2 * pi * t),
                    0.042,
                    (1.092 if self.vers else 0.999) + 0.016 * cos(4 * pi * t),
                ),
                12 if self.vers else 7,
                head=-4,
            )
            for k, s in SIDES:
                phase = s * sin(2 * pi * t)
                if self.vers:
                    y = -0.037
                    z = 0.382 + 0.167 * phase
                elif self.action == "arc":
                    y = -0.063 + 0.244 * phase
                    z = 0.205 + 0.114 * phase * phase
                else:
                    y = -0.032 + 0.236 * phase
                    z = 0.229 + 0.082 * s * cos(2 * pi * t)
                p = Vector((s * 0.161, y - 0.064, z))
                self.steps[k].location = p - Z * 0.018
                b = (
                    Vector((0.067 * s, -0.412, z - 0.046))
                    if self.vers
                    else Vector((0.128 * s, 0.531, 0.206 + 0.061 * s * cos(2 * pi * t)))
                )
                line(self.linkages[k], b, p - 0.041 * Z)
                feet[k] = p + Vector((0, 0.064, 0.068))
        self.feet(feet, {}, 0.071, 0.049)

    def arms(self, u):
        phase = sin(2 * pi * self.t)
        for k, s in SIDES:
            if self.mill:
                point = Vector((s * 0.354, -0.297, 1.465))
                axis = unit(0, 1, -0.243)
            elif self.vers:
                point = Vector((s * 0.219, -0.463, 1.697 - 0.126 * phase * s))
                line(
                    self.levers[k],
                    point - X * s * 0.122 + Y * 0.051,
                    point - X * s * 0.091,
                )
                axis = X
            else:
                pivot = Vector((s * 0.283, -0.565, 0.973))
                v = rot(-6 + 8 * s * phase) @ Z
                point = pivot + v * 0.536
                line(
                    self.levers[k],
                    self.steps[k].location + Vector((s * 0.047, -0.135, 0)),
                    pivot,
                )
                axis = v
                if not hasattr(self, "poles"):
                    self.poles = {}
                if k not in self.poles:
                    self.poles[k] = self.rod("Ski pole", 0.021, "steel")
                line(self.poles[k], pivot, point - 0.093 * axis)
            self.attach(
                k,
                point,
                axis,
                unit(0, -1, -0.512 if self.mill else 0.32),
                unit(s * 0.377, 0.076, -1) if self.vers else unit(s * 0.384, 0.646, -1),
            )
            line(self.gear.grips[k].surface, point - axis * 0.099, point + axis * 0.099)


class Ski(Cycle):
    def configure(self):
        super().configure()
        self.cables = {}
        self.poses = (1, 1 + round(19 / self.cycles), 1 + round(41 / self.cycles))
        pf = self.pf
        footing(pf, -0.856, 0.764)
        pf.box("Long foot", (0.083, 0.864, 0.044), (0, -0.622, 0.028))
        pf.box("Ski mast", (0.133, 0.142, 2.062), (0, -0.906, 1.075))
        hub(pf, -0.857, 0.419, 0.324, 0.172)
        for k, s in SIDES:
            pf.place_frame_bar(
                "Yoke", (0, -0.905, 1.831), (s * 0.302, -0.773, 2.137), 0.027
            )
            pf.cyl(
                "Pulley",
                0.058,
                0.043,
                (s * 0.302, -0.773, 2.137),
                (0, 90, 0),
                mat="frame_mid",
            )
            self.cables[k] = self.rod("Pull cable", 0.006, "grip")
            self.grip(k, self.rod("Ski handle", 0.016, "grip"), radius=0.016)

    def place(self, u):
        t = (u * self.cycles) % 1
        self.bend = window(t, 0.025, 0.372, 0.502, 0.984)
        self.drive = window(t, 0.094, 0.451, 0.508, 0.966)
        self.trunk(
            (0, 0.034 + 0.153 * self.bend, 0.847 - 0.157 * self.bend),
            8 + 46 * self.bend,
            flex=8 * self.bend,
            head=-14 * self.bend,
        )
        self.feet(self.ankles, {})

    def arms(self, u):
        for k, s in SIDES:
            v = self.drive
            upper = rot(-128 + 157 * v) @ (-Z) + X * s * 0.217
            fore = rot(-149 + 136 * v) @ (-Z) + X * s * 0.128
            axis = unit(0.08 * s, -0.192 - 0.61 * v, 1 - 1.64 * v)
            center, _ = self.fk(k, s, upper, fore, axis=axis)
            line(
                self.gear.grips[k].surface, center - axis * 0.076, center + axis * 0.076
            )
            line(
                self.cables[k],
                Vector((s * 0.302, -0.773, 2.137)),
                center + axis * 0.061,
            )


PATTERNS = {
    "treadmill": Treadmill,
    "bike": Bike,
    "row": Rower,
    "step": Stepper,
    "ski": Ski,
}


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)
