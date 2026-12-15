"""Pool drills. The open lane leaves both the catch and underwater return visible."""

from math import cos, pi, sin

from bar_power import window
from batch_templates import unit
from mathutils import Vector
from rigging import SIDES
from series_locomotion import Cycle
from series_rig import X, Y, Z, track
from studio import update


class Swim(Cycle):
    no_shadow = True

    def configure(self):
        super().configure()
        pf = self.pf
        a = self.action
        self.back = a == "back"
        self.sign = -1 if self.back else 1
        self.poses = tuple(
            1 + round(t * 89 / self.cycles)
            for t in ((0, 0.338, 0.617) if a in ("fly", "breast") else (0, 0.25, 0.5))
        )
        if a == "kick":
            self.board = self.move(
                pf.box("Kickboard", (0.363, 0.374, 0.043), mat="accent", bevel=0.02)
            )
        if a == "pull":
            self.buoy = self.move(pf.empty("Pull buoy"))
            pf.box(
                "Foam core", (0.043, 0.133, 0.178), mat="frame_mid", parent=self.buoy
            )
            for s in (-1, 1):
                obj = pf.sphere(
                    "Buoy end", 0.081, (0, 0, 0.11 * s), mat="accent", parent=self.buoy
                )
                obj.scale = (0.646, 1.022, 0.478)
        # Floating lane dividers indicate the water line. Keep the near side
        # low contrast so it does not cover the underwater phase of the stroke.
        for s in (-1, 1):
            pf.cyl(
                "Lane line",
                0.009,
                2.18,
                (s * 0.948, -0.074 * self.sign, 0.838),
                (90, 0, 0),
                mat="steel",
            )
            for i in range(14):
                y = (i - 6.5) * 0.155 - 0.074 * self.sign
                pf.cyl(
                    "Float",
                    0.023,
                    0.139,
                    (s * 0.948, y, 0.838),
                    (90, 0, 0),
                    mat="frame_mid" if i % 5 == 0 else "steel",
                    segs=12,
                )
        self.marks = [
            self.move(pf.box("Lane tile", (0.057, 0.179, 0.005), mat="steel", bevel=0))
            for i in range(7)
        ]

    def place(self, u):
        self.ankle_targets = {}
        a = self.action
        t = self.phase(u) % 1
        w = 2 * pi * t
        for i, o in enumerate(self.marks):
            y = (i + 4 * self.phase(u)) % 7
            o.location = (0, self.sign * (0.295 * (y - 3.5) - 0.044), 0.157)
            o.scale.y = min(1, 4 * min(y, 7 - y))
        flex = head = roll = wave = breath = twist = 0
        height = 0.833
        if a == "fly":
            wave = -11 * cos(w + 0.36)
            flex = 10 * cos(w + 0.42)
            head = -24 * window(t, 0.074, 0.32, 0.493, 0.622)
            height += 0.059 * cos(2 * w + 0.091)
        elif a == "breast":
            self.tuck = window(t, 0.256, 0.514, 0.53, 0.694)
            self.kick = window(t, 0.439, 0.575, 0.628, 0.797)
            breath = window(t, 0.149, 0.32, 0.441, 0.623)
            flex = -23 * breath
            wave = 5.2 * breath
            head = -17 * breath
            height += 0.031 * self.kick
        elif a == "kick":
            head = -19
            roll = 3.1 * sin(w)
        else:
            roll = 14.4 * cos(w - 1.305)
            twist = -7.3 * cos(w - 1.305)
            if not self.back:
                breath = window(t, 0.413, 0.596, 0.714, 0.872)
        self.trunk(
            (0, 0, height),
            90 * self.sign + wave,
            roll=roll,
            flex=flex,
            twist=twist,
            head=head,
            shrug=5,
        )
        if a in ("crawl", "race", "pull"):
            self.p.set_spine(
                twist_z_deg=twist, head_pitch_deg=-6 * breath, head_yaw_deg=37 * breath
            )
            update()
        if a == "kick":
            self.board.location = (0, -1.140, 0.847)
        if a == "pull":
            self.buoy.location = self.center("upperleg01") + Y * 0.263 - Z * 0.021
            self.buoy.rotation_mode = "QUATERNION"
            self.buoy.rotation_quaternion = X.rotation_difference(
                (
                    self.joint("upperleg01", "L") - self.joint("upperleg01", "R")
                ).normalized()
            )
        for k, s in SIDES:
            if a == "breast":
                thigh = unit(s * (0.148 + 0.64 * self.tuck), 1, -0.574 * self.tuck)
                shin = track(
                    t,
                    [
                        (0, Y),
                        (0.274, Y),
                        (0.483, Vector((-s * 0.291, -0.271, 0.819))),
                        (0.552, Vector((s * 0.126, -0.254, 0.964))),
                        (0.675, Vector((s * 0.491, 0.913, 0.109))),
                        (0.834, Y),
                        (1, Y),
                    ],
                )
                self.line_leg(
                    k,
                    thigh,
                    shin,
                    156 - 73 * self.tuck,
                    0.093 + 0.628 * self.kick,
                    extra=unit(s * 0.513, -0.091, -1),
                )
            elif a == "fly":
                self.line_leg(
                    k,
                    unit(-0.047 * s, 1, 0.219 * sin(w * 2)),
                    unit(0.019 * s, 1, 0.328 * sin(w * 2 - 1.32) + 0.126),
                    153 + 19 * sin(2 * w - 1.2),
                    extra=-Z,
                )
            else:
                amount = 0 if a == "pull" else 0.164 if a == "kick" else 0.152
                beat = 1 if a == "kick" else 3
                thigh = unit(
                    (0.087 if a == "pull" else 0.041) * s,
                    self.sign,
                    s * amount * cos(beat * w) - 0.016,
                )
                shin = unit(
                    (0.036 if a == "pull" else -0.068) * s,
                    self.sign,
                    s * amount * 1.22 * cos(beat * w - 0.858) + 0.089 * self.sign,
                )
                self.line_leg(
                    k,
                    thigh,
                    shin,
                    self.sign * (156 + s * 7 * cos(beat * w - 0.858)),
                    0.045,
                    extra=-self.sign * Z,
                )

    def arms(self, u):
        if self.action == "kick":
            for k, s in SIDES:
                self.brace(
                    k,
                    (s * 0.142, -0.884, 0.912),
                    unit(s, 0.066, -0.138),
                    unit(0.014 * s, -1, -0.136),
                )
            return
        family = self.action if self.action in ("fly", "breast", "back") else "crawl"
        for k, s in SIDES:
            t = self.phase(u) + (0.5 if family in ("crawl", "back") and s < 0 else 0)
            swim_arm(self.p, k, s, stroke_at(STROKES[family], t))

    def phase(self, u):
        if self.action == "race":
            return self.cycles * u + 0.033 * sin(2 * pi * u)
        return self.cycles * u


def stroke_at(values, q):
    """Cyclic Catmull-Rom interpolation in the joint's local frame."""
    n = len(values)
    a = (q % 1) * n
    i = int(a)
    t = a - i
    return tuple(
        b
        + 0.5
        * t
        * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (-a + 3 * b - 3 * c + d)))
        for a, b, c, d in zip(*(values[(i + j) % n] for j in (-1, 0, 1, 2)))
    )


def swim_arm(p, k, s, angles):
    """FK for circumduction. Twist around the full segment, not each twist bone.

    The two forearm bones share a hinge and a continuous hand roll.
    The jump from -180 to +180 in an IK pole cannot flip the elbow here.
    """
    from math import radians

    from mathutils import Euler, Matrix

    def b(name):
        return p.bones[name + "." + k]

    def h(name):
        return b(name).head_local

    def set_local(name, q):
        bone = b(name)
        p.pose[bone.name].rotation_quaternion = q

    def turn(name, axis, angle, pivot):
        bone = b(name)
        # Use the actual MPFB rest joint, including any lateral offset between
        # the two subdivision bones. This keeps the wrist-to-elbow span fixed.
        frame = bone.matrix_local
        transform = (
            Matrix.Translation(pivot)
            @ Matrix.Rotation(angle, 4, axis)
            @ Matrix.Translation(-pivot)
        )
        p.pose[bone.name].matrix_basis = frame.inverted() @ transform @ frame

    upper = (h("lowerarm01") - h("upperarm01")).normalized()
    lower = (h("wrist") - h("lowerarm01")).normalized()
    hinge = upper.cross(lower).normalized()
    x, y, z, twist, flex, roll = map(radians, angles)
    set_local("upperarm01", Euler((x, s * y, s * z), "XYZ").to_quaternion())
    turn("upperarm02", upper, s * twist, h("upperarm01"))
    basis = b("lowerarm01").matrix_local.to_3x3()
    bend = Matrix.Rotation(flex - upper.angle(lower), 3, hinge)
    start = Matrix.Rotation(0.21 * roll * s, 3, lower)
    set_local("lowerarm01", (basis.transposed() @ bend @ start @ basis).to_quaternion())
    turn("lowerarm02", lower, 0.79 * roll * s, h("lowerarm01"))
    finger = sum(
        (
            b("finger" + n + "-1").tail_local - h("finger" + n + "-1")
            for n in ("2", "3")
        ),
        Vector((0, 0, 0)),
    ).normalized()
    basis = b("wrist").matrix_local.to_3x3()
    set_local(
        "wrist",
        (
            basis.transposed() @ finger.rotation_difference(lower).to_matrix() @ basis
        ).to_quaternion(),
    )


# Original cyclic poses in degrees. The six channels are shoulder XYZ, humeral
# roll, elbow flexion from straight, and pronation. The right side is mirrored.
STROKES = {
    "crawl": (
        (0.9, -24.9, 126.3, -35.8, 12.1, -43.4),
        (4.2, -26.9, 125.0, -29.0, 14.4, -45.0),
        (7.5, -27.5, 121.8, -21.6, 21.0, -50.5),
        (10.3, -26.8, 117.5, -14.9, 31.2, -56.6),
        (12.4, -25.0, 111.3, -9.6, 45.7, -60.0),
        (14.6, -22.5, 104.1, -5.0, 61.5, -59.6),
        (17.7, -19.4, 96.2, -0.6, 74.5, -55.6),
        (22.7, -15.7, 87.4, 3.3, 80.6, -48.6),
        (29.2, -11.0, 78.0, 6.9, 82.4, -40.1),
        (35.6, -5.3, 68.6, 11.3, 82.6, -31.8),
        (41.2, 1.2, 59.5, 17.4, 81.2, -24.9),
        (45.8, 8.5, 50.0, 25.2, 77.4, -20.2),
        (48.6, 16.9, 39.5, 33.8, 68.2, -18.2),
        (48.1, 25.7, 27.5, 41.8, 56.8, -18.5),
        (42.1, 32.9, 13.7, 47.2, 45.9, -19.2),
        (30.6, 36.1, -1.1, 48.1, 38.0, -17.3),
        (16.8, 34.7, -15.0, 45.2, 33.4, -12.3),
        (4.1, 29.5, -24.9, 39.7, 33.0, -5.7),
        (-6.4, 22.5, -28.1, 33.5, 40.1, -0.7),
        (-16.1, 16.4, -24.7, 29.0, 55.1, -1.1),
        (-24.2, 12.9, -15.3, 27.1, 73.5, -8.9),
        (-28.1, 13.4, 0.9, 24.9, 86.0, -25.7),
        (-27.5, 15.8, 20.9, 19.0, 93.9, -49.3),
        (-24.1, 16.4, 40.7, 8.6, 97.0, -75.8),
        (-20.5, 14.4, 57.8, -4.8, 94.1, -100.0),
        (-17.0, 10.9, 73.2, -17.2, 84.9, -116.8),
        (-13.6, 6.3, 87.0, -25.4, 69.4, -121.2),
        (-10.3, 0.6, 97.9, -31.4, 52.7, -113.1),
        (-7.5, -5.4, 107.2, -36.9, 39.5, -97.0),
        (-5.4, -11.4, 114.8, -41.2, 29.5, -77.8),
        (-3.5, -17.0, 120.3, -42.4, 21.8, -60.5),
        (-1.5, -21.6, 124.2, -40.5, 15.5, -48.5),
    ),
    "back": (
        (-5.5, 30.3, 126.1, 12.7, 8.9, -44.7),
        (-16.1, 42.8, 114.9, 22.6, 8.7, -44.4),
        (-31.3, 51.8, 95.2, 33.4, 8.7, -45.9),
        (-49.6, 55.5, 69.5, 44.5, 9.9, -48.3),
        (-63.8, 56.1, 47.0, 54.5, 18.7, -49.9),
        (-69.5, 56.4, 29.7, 59.1, 32.8, -46.7),
        (-69.1, 56.8, 16.3, 56.3, 48.7, -36.1),
        (-65.7, 57.3, 6.2, 48.9, 62.1, -18.6),
        (-60.6, 57.7, -1.7, 42.5, 70.3, -0.8),
        (-53.9, 57.8, -8.1, 40.7, 72.1, 15.2),
        (-45.4, 57.8, -13.3, 42.1, 69.7, 25.2),
        (-36.1, 57.6, -17.7, 44.2, 65.8, 25.5),
        (-27.5, 57.3, -21.4, 44.3, 60.9, 15.5),
        (-20.1, 56.9, -24.4, 40.5, 53.6, -2.0),
        (-12.6, 56.6, -26.3, 34.0, 43.9, -18.9),
        (-3.3, 56.8, -25.7, 27.6, 33.6, -32.4),
        (8.9, 57.3, -20.2, 24.6, 25.1, -44.7),
        (23.7, 57.1, -8.5, 26.5, 20.5, -58.4),
        (39.1, 55.1, 6.5, 31.0, 19.2, -72.7),
        (53.1, 50.9, 21.6, 34.8, 20.3, -86.1),
        (64.5, 44.0, 34.8, 35.1, 22.3, -97.3),
        (72.5, 34.9, 45.5, 31.0, 23.6, -105.6),
        (77.1, 24.6, 54.0, 23.6, 23.6, -110.7),
        (78.6, 14.0, 61.5, 14.8, 22.3, -112.2),
        (77.1, 4.2, 68.9, 6.2, 20.6, -109.4),
        (71.9, -4.7, 77.3, -1.0, 19.3, -102.1),
        (62.3, -12.0, 87.7, -6.4, 18.4, -91.4),
        (49.2, -15.9, 100.3, -9.5, 17.0, -79.6),
        (34.9, -14.5, 113.2, -9.9, 14.8, -69.3),
        (22.4, -7.6, 123.3, -7.5, 11.8, -60.8),
        (12.6, 3.3, 129.1, -2.7, 9.3, -53.5),
        (3.4, 16.5, 130.2, 4.1, 8.9, -47.6),
    ),
    "fly": (
        (2.0, -15.3, 119.9, -21.5, 13.6, -57.6),
        (5.1, -19.8, 115.9, -24.6, 24.6, -48.8),
        (9.4, -22.0, 107.5, -23.5, 38.5, -45.4),
        (13.6, -22.1, 98.6, -19.3, 52.2, -45.4),
        (17.0, -20.8, 90.7, -14.4, 64.2, -46.1),
        (20.5, -18.4, 83.5, -10.7, 74.2, -45.5),
        (24.5, -14.9, 76.6, -8.1, 82.8, -43.0),
        (28.8, -10.4, 70.0, -4.8, 90.3, -39.2),
        (32.9, -5.2, 63.6, 0.3, 94.0, -34.6),
        (37.2, 0.8, 56.9, 7.8, 95.3, -29.2),
        (42.0, 8.7, 48.6, 17.1, 92.5, -22.6),
        (46.3, 18.9, 38.5, 26.2, 82.4, -16.9),
        (47.8, 30.2, 27.0, 33.2, 66.6, -13.9),
        (44.1, 40.2, 14.6, 37.2, 51.1, -12.9),
        (34.0, 46.4, 1.6, 37.7, 39.6, -11.3),
        (20.1, 48.4, -10.9, 35.3, 31.8, -8.5),
        (7.0, 47.1, -20.6, 31.6, 26.3, -6.3),
        (-3.0, 43.9, -24.7, 28.3, 22.8, -7.2),
        (-9.9, 40.3, -23.5, 26.4, 20.8, -12.8),
        (-15.0, 37.2, -19.0, 25.7, 19.2, -22.7),
        (-18.3, 35.0, -11.8, 25.5, 18.2, -36.5),
        (-19.6, 33.7, -0.8, 25.2, 18.1, -53.9),
        (-19.2, 33.0, 12.7, 24.8, 18.5, -73.4),
        (-18.0, 31.8, 26.9, 24.2, 18.7, -92.9),
        (-16.4, 29.8, 40.8, 23.1, 18.4, -109.4),
        (-14.9, 26.8, 54.1, 20.8, 17.8, -120.0),
        (-13.0, 22.9, 67.2, 17.4, 16.8, -124.2),
        (-10.8, 18.0, 79.4, 12.7, 15.1, -122.3),
        (-8.1, 12.1, 90.1, 6.8, 12.5, -114.6),
        (-5.0, 5.3, 99.7, -0.1, 10.0, -102.1),
        (-2.5, -1.9, 108.7, -7.7, 8.9, -86.8),
        (0.0, -9.0, 116.4, -15.2, 9.0, -71.0),
    ),
    "breast": (
        (7.7, -54.1, 131.6, -35.3, 11.4, 4.0),
        (6.8, -52.0, 130.8, -34.5, 9.8, 5.5),
        (6.0, -49.3, 128.3, -33.2, 8.9, 7.4),
        (5.7, -46.2, 124.1, -31.1, 8.9, 9.4),
        (6.3, -42.9, 117.6, -28.4, 8.9, 11.5),
        (7.8, -39.5, 108.5, -25.5, 8.9, 14.1),
        (9.7, -36.2, 98.6, -23.2, 8.9, 16.6),
        (11.6, -32.8, 88.3, -22.0, 12.4, 17.5),
        (13.7, -29.3, 76.9, -21.9, 24.6, 15.9),
        (16.4, -25.0, 64.2, -21.8, 45.1, 12.5),
        (20.1, -19.6, 49.9, -20.7, 68.5, 10.0),
        (25.0, -12.1, 34.4, -17.6, 90.5, 11.1),
        (30.3, -2.3, 18.6, -10.5, 102.2, 17.1),
        (34.8, 7.8, 6.1, -0.5, 107.8, 23.7),
        (41.0, 15.4, -0.4, 5.0, 109.9, 24.1),
        (50.2, 18.7, -0.8, 2.2, 110.0, 17.8),
        (63.5, 15.2, 4.8, -7.2, 107.0, 9.0),
        (77.2, 4.5, 12.1, -18.3, 101.1, 3.1),
        (87.8, -9.9, 18.3, -28.0, 91.3, 2.9),
        (94.0, -24.8, 23.7, -35.6, 75.6, 6.5),
        (96.0, -39.8, 29.9, -41.1, 60.1, 10.6),
        (92.8, -54.3, 38.9, -44.3, 45.2, 12.9),
        (81.1, -65.7, 54.4, -45.1, 32.8, 13.2),
        (59.9, -70.9, 77.7, -44.3, 24.9, 12.8),
        (39.6, -70.8, 98.9, -42.8, 20.3, 12.1),
        (26.1, -68.1, 113.0, -41.5, 17.2, 11.2),
        (18.1, -65.0, 121.4, -40.5, 14.9, 10.2),
        (13.5, -62.0, 126.1, -39.7, 13.6, 8.8),
        (11.1, -59.6, 128.5, -39.0, 13.1, 7.2),
        (10.0, -57.8, 129.8, -38.4, 13.0, 5.8),
        (9.1, -56.6, 130.6, -37.5, 13.0, 4.6),
        (8.5, -55.6, 131.3, -36.4, 12.4, 3.9),
    ),
}


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return Swim(scene, pose, body, ex)
