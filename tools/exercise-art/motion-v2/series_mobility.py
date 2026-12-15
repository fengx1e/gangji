"""Mobility, controlled end range and balance. Coordinates are in metres."""

from math import cos, pi, sin, sqrt

from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_props import ball
from series_rig import Rig, X, Y, Z, bell_curve, track
from studio import update


class Movement(Rig):
    def spread(self, k, weight=0.33):
        """Share femoral roll across both thigh segments, retaining the kneecap direction."""
        hip = self.p.bones["upperleg01." + k]
        knee = self.p.bones["lowerleg01." + k]
        bone = self.p.pose[hip.name]
        lower = self.p.pose["upperleg02." + k]
        held = lower.matrix.copy()
        axis = knee.head_local - hip.head_local
        hinge = bone.matrix.to_3x3() @ hip.matrix_local.to_3x3().inverted()
        swing = axis.rotation_difference(hinge @ axis)
        turn = swing.slerp(hinge.to_quaternion(), weight)
        position = (turn.to_matrix() @ hip.matrix_local.to_3x3()).to_4x4()
        position.translation = bone.matrix.translation
        bone.matrix = position
        update()
        lower.matrix = held
        update()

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
        self.trunk(
            (
                0,
                0.005,
                0.524 + (0.011 * max(0, tilt) / 12 if self.action == "pelvis" else 0),
            ),
            tilt,
            flex=flex,
            head=head,
            forward=extra,
        )
        self.feet(self.ankles, {})

    def brace(self, k, wrist, pole, finger=-Y, face=-Z):
        sh = self.joint("upperarm01", k)
        r = Vector(wrist) - sh
        target = sh + r.normalized() * min(
            r.length, self.p.upper_arm_len + self.p.lower_arm_len - 0.0015
        )
        self.palm(k, target, pole, finger, face, True)

    def rest(self, k, s):
        wrist = self.joint("lowerleg01", k) + Vector((0.049 * s, 0.12, 0.099))
        self.brace(k, wrist, unit(0.885 * s, 0.373, -0.536), unit(0, -1, -0.3), -Z)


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
                self.pf.pad("Back rest", (0.381, 0.067, 0.462), (0, 0.211, 0.677))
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
            self.pf.box("Wall", (0.659, 0.041, 1.017), (0, 0.268, 0.512))
            self.pf.pad("Knee pad", (0.426, 0.297, 0.026), (0.13, -0.087, 0.013))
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
            from lateral_floor import tilt_sole

            self.trunk((0, 0, 0.282), -96, 90)
            self.ankle_targets = {}
            for k, s in SIDES:
                target = Vector((-0.016, -0.744, 0.123 - s * 0.079))
                self.ankle_targets[k] = target
                bent_leg(self.p, k, target, unit(1, -0.08, 0.071), -78, 0)
                tilt_sole(self, k, rot(68, "Y"))
        elif a == "supine":
            self.trunk((0, 0, 0.109), -90, head=3)
            self.feet(self.ankles, {})
        elif a == "thomas":
            self.trunk((0, 0, 0.565), -90, head=-4)
            self.ankle_targets = {}
            self.line_leg("R", unit(-0.171, 0.356, 1), unit(-0.008, -1, -0.317), -81)
            theta = -14 + 107 * u
            self.line_leg(
                "L",
                rot(theta) @ Z,
                rot(105 + 74 * u) @ Z,
                -75 + 74 * u,
                extra=unit(0.052, -0.1, 1),
            )
        elif a == "couch":
            self.trunk(
                (-0.013, -0.286 + 0.077 * u, 0.413 + 0.025 * u),
                23 * (1 - u),
                head=-8 * (1 - u),
            )
            self.ankle_targets = {
                "R": Vector((-0.136, -0.619, 0.067)),
                "L": Vector((0.144, 0.059, 0.453)),
            }
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.041, -0.02, -1), 169)
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.131, -1, 0), 0)
        elif a == "ball":
            self.trunk(
                (
                    0,
                    -0.068 - 0.38 * u,
                    0.664
                    - 0.181 * u
                    + 0.131 * u**3
                    - track(
                        u,
                        (
                            (0, 0.026),
                            (0.19, 0.021),
                            (0.33, 0.021),
                            (0.5, 0.029),
                            (0.665, 0.047),
                            (0.812, 0.068),
                            (0.923, 0.039),
                            (1, 0.016),
                        ),
                    ),
                ),
                -70 * u,
                flex=-31 * u,
                head=-6 * u,
            )
            self.ball.location = (0, 0.03 - 0.208 * u, 0.296)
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
            if a in ("across", "extensor", "flexor"):
                self.p.set_clavicle("L", 2, 22)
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
            v = self.joint("upperarm01", "L") + Vector((-0.117, -0.456, 0.006))
            f = rot(12 + 56 * u) @ (-Y)
            self.palm(
                "L",
                v,
                unit(1, 0, -0.31) if a == "extensor" else unit(0.95, 0, -0.92),
                f,
                rot(12 + 56 * u) @ (Z if a == "flexor" else -Z),
                True,
            )
            self.brace(
                "R",
                v + Vector((-0.094, -0.022, -0.021 - 0.074 * u)),
                unit(-1, -0.460, -0.22),
                unit(1, 0.057, -0.26),
                unit(0.074, 1, 0.147),
            )
        elif a == "across":
            f = rot(-35 - 16 * u, "Z") @ (-Y)
            self.sweep("L", f - 0.076 * Z, unit(0.18, -1, 0.197), face=-Z)
            elbow = self.joint("lowerarm01", "L")
            self.brace(
                "R",
                elbow + Vector((-0.051, -0.053, 0.059)),
                unit(-1, -0.34, -0.61),
                unit(0.34, 0.137, 1),
                Y,
            )
        elif a == "tricep":
            self.open_arm("L", 1, (0.061 - 0.234 * u, 0.077, 1), (-0.492, 0.68, -0.796))
            self.brace(
                "R",
                self.joint("upperarm01", "R")
                + Vector((0.278 - 0.019 * u, -0.046, 0.339)),
                unit(-0.6, -0.58, 1),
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
            self.brace(
                "L",
                self.joint("upperleg01", "L") + Vector((0.110, 0.192, 0.107)),
                unit(1, 0.62, 0),
                unit(-1, 0.05, -0.36),
                Y,
            )
            self.brace(
                "R",
                head + Vector((-0.043, -0.025, 0.204)),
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
                    face=-Y,
                )
        elif a == "circles":
            t = 1 - abs(2 * u - 1)
            q = 4 * pi * t
            for k, s in SIDES:
                self.sweep(
                    k,
                    unit(s, (-0.32 - 0.693 * t) * cos(q), (0.32 + 0.693 * t) * sin(q)),
                    unit(0.31 * s, 0.747, -0.838),
                    face=-Z,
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
            f = rot(-30 - 286 * u) @ (-Z)
            half = 0.531 + 0.004 * sin(pi * u) if a == "elastic" else 0.531
            point = sh + f * sqrt(max(0.01, 0.516**2 - (half - 0.183) ** 2))
            self.rodbar.location = point
            if a == "elastic":
                self.rodbar.rotation_quaternion = Z.rotation_difference(X)
                self.rodbar.scale.z = 2 * half + 0.075
            for k, s in SIDES:
                self.attach(k, point + half * s * X, s * X, f, unit(s, 0.732, -1.512))
        elif a == "sleeper":
            self.open_arm(
                "L", 1, (1, 0.076, 0.011), unit(0.033, -0.776 * u, 1 - 0.419 * u), Y
            )
            self.brace(
                "R",
                self.joint("wrist", "L") + Vector((0.042, 0.038, 0.064)),
                unit(0.71, -0.75, 0.42),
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
            for k, s in SIDES:
                self.brace(
                    k,
                    head + Vector((s * 0.13, 0.13 + 0.027 * u, 0.042 - 0.056 * u)),
                    unit(s, -0.267, 0.33),
                    unit(-s, 0.412, 0.33),
                    -Y,
                )
        elif a == "scap":
            self.both("sides")
        elif a == "thomas":
            for k, s in SIDES:
                knee = self.joint("lowerleg01", "R")
                self.brace(
                    k,
                    knee + Vector((s * 0.099 + (0.078 if s > 0 else 0), 0.019, -0.039)),
                    unit(s, -0.85, 0.1),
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
                (0, 0.031, 0.063 + 0.017 * r * r if a != "mermaid" else 0.085),
                -34 if a != "mermaid" else -25,
                flex=11 if a != "mermaid" else 18,
                side=36 * t if a == "mermaid" else 0,
                yaw=9 * r,
            )
            for k, s in SIDES:
                right = s * r
                if a == "rock":
                    point = Vector((s * 0.365, -0.402, 0.068 + 0.012 * r * r))
                    tilt = -4
                    pole = unit(0.97 * r + 0.166 * s, -0.29, 1 - 0.51 * r * r)
                    yaw = 0.1
                else:
                    point = Vector(
                        (
                            s * (0.36 + 0.369 * right - 0.181 * r * r),
                            -0.415 + 0.376 * right + 0.319 * r * r,
                            0.079,
                        )
                    )
                    pole = unit(
                        0.748 * r + 0.254 * s,
                        -0.791 + 0.532 * right,
                        0.889 * (1 - r * r) - 0.019,
                    )
                    tilt = -8 + 12 * right
                    yaw = 0.16 + 0.997 * right
                bent_leg(self.p, k, point, pole, tilt, yaw)
                self.spread(k)
                self.ankle_targets[k] = point
        elif a == "hip_orbit":
            angle = 4 * pi * (u if u < 0.5 else 1 - u)
            self.trunk(
                (0.11 * sin(angle), 0.017 + 0.107 * cos(angle), 0.791),
                -13 * cos(angle),
                -11 * sin(angle),
            )
            self.feet(self.ankles, {}, 0.286, 0.173)
        elif a == "frog":
            self.trunk(
                (0, -0.122 + 0.238 * u, 0.271 + 0.004 * sin(pi * u)),
                84 - 3.4 * sin(pi * u),
                head=-13,
            )
            for k, s in SIDES:
                b = Vector((0.414 * s, 0.402, 0.048))
                bent_leg(self.p, k, b, unit(s, -0.67, -0.49), 163, 0.116)
                self.ankle_targets[k] = b
        elif a in ("kneeling", "hip_flexor"):
            self.trunk((0, 0.012 - 0.153 * u, 0.443 - 0.04 * u), -3 * u, head=2 * u)
            self.feet(
                {
                    "L": Vector((0.156, 0.396, 0.104)),
                    "R": Vector((-0.152, -0.489, 0.067)),
                },
                {"L": 132},
                0.127,
            )
        elif a == "pigeon":
            self.trunk(
                (0, 0.013, 0.151 - 0.008 * u), 9 + 22 * u, flex=12 + 27 * u, head=-7
            )
            self.ankle_targets = {
                "L": Vector((-0.08, -0.248, 0.081)),
                "R": Vector((-0.119, 0.759, 0.074)),
            }
            self.line_leg(
                "R",
                unit(-0.039, 1, -0.144 + 0.157 * u),
                unit(-0.018, 1, -0.033 + 0.089 * u),
                161,
                extra=-Z,
            )
            bent_leg(
                self.p, "L", self.ankle_targets["L"], unit(1, -1, -0.219), -16, 1.162
            )
            self.spread("L")
        elif a == "quad":
            self.trunk((-0.056, 0.02, 0.845), 3 - 3 * u)
            self.ankle_targets = {"R": Vector((-0.094, -0.021, 0.067))}
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.06, -1, 0), 0)
            self.line_leg(
                "L",
                unit(0.096, 0.054 + 0.102 * u, -1),
                rot(109 + 36 * u) @ (-Z),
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
            y = 0.062 + 0.146 * d
            pitch = 12 + 34 * d
            toe = 0.067 + 0.009 * step
            reach = 0.803
            dy = y - 0.049 * cos(pitch * pi / 180) + 0.018 + 0.253 * step
            z = min(0.858, toe + 0.049 * sin(pitch * pi / 180) + sqrt(reach**2 - dy**2))
            self.trunk((0, y, z), pitch, flex=13 * d, head=-7 * d)
            self.feet(
                {
                    k: Vector((0.131 * s, -0.018 - 0.253 * step, toe))
                    if k == self.active
                    else Vector((0.131 * s, 0.04, 0.067))
                    for k, s in SIDES
                },
                {self.active: -27 * step},
                0.082,
            )
        elif a in ("four", "hug", "hamstring_up", "twist"):
            self.trunk(
                (0, 0, 0.036 + (0.009 * u * u if a == "twist" else 0)),
                -90,
                head=6 if a != "twist" else 0,
                twist=6 * u if a == "twist" else 0,
                forward=19 if a in ("four", "hamstring_up") else 0,
            )
            for k, s in SIDES:
                if a == "twist" and s > 0:
                    turn = rot(-77 * u, "Y")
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
                        unit(-0.016, -1, -0.071),
                        -66,
                        extra=Z,
                    )
                elif a == "four" and s > 0:
                    self.line_leg(
                        k,
                        unit(0.746, -0.309 + 0.511 * u, 0.862),
                        unit(-1, -0.155, 0.216),
                        -61,
                        0.942,
                    )
                    self.spread(k, 0.24)
                else:
                    self.line_leg(
                        k,
                        unit(0.117 * s, -0.668 + 0.984 * u, 1),
                        unit(0.037 * s, -1, -0.877 + 0.475 * u),
                        -44 - 29 * u,
                    )
        elif a in ("butterfly", "wide"):
            self.trunk(
                (0, 0, (0.097 if a == "butterfly" else 0.089) + 0.018 * u),
                -13 + 17 * u,
                flex=(19 if a == "butterfly" else 35) * u,
                head=6 * u,
            )
            for k, s in SIDES:
                if a == "butterfly":
                    b = Vector((0.067 * s, -0.384, 0.077))
                    bent_leg(
                        self.p, k, b, unit(s, -0.498, 0.618 - 0.467 * u), -36, 0.053
                    )
                    self.spread(k, 0.12)
                else:
                    b = Vector((s * 0.692, -0.541, 0.07))
                    bent_leg(self.p, k, b, unit(0.02 * s, -0.05, 1), -69, 0.846)
                    self.spread(k, 0.54)
                self.ankle_targets[k] = b
        elif a == "cat":
            self.trunk((0, 0, 0.488), 70 + 40 * u, flex=39 - 79 * u, head=24 - 56 * u)
            self.feet(
                {k: Vector((s * 0.142, 0.397, 0.105)) for k, s in SIDES},
                {"L": 132, "R": 132},
                0.078,
            )
        elif a in ("cobra", "extend_floor", "child"):
            if a == "child":
                self.trunk(
                    (0, 0.076 + 0.094 * u, 0.327 - 0.049 * u),
                    58 + 15 * u,
                    flex=12 * u,
                    head=-7,
                )
                self.feet(
                    {k: Vector((s * 0.099, 0.466, 0.108)) for k, s in SIDES},
                    {"L": 132, "R": 132},
                    0.84 + 0.138 * u,
                    0.016,
                )
            else:
                d = u if a == "extend_floor" else 0.842 * u
                self.trunk(
                    (0, 0, 0.188 - 0.006 * d), 86 - 17 * d, flex=-54 * d, head=-12 * d
                )
                self.ankle_targets = {}
                for k, s in SIDES:
                    self.line_leg(
                        k,
                        unit(0.008 * s, 1, -0.084 + 0.068 * d),
                        unit(0.009 * s, 1, -0.032 - 0.026 * d),
                        136,
                        0.033,
                        extra=-Z,
                    )
        elif a == "bridge":
            d = window(u, 0, 0.247, 0.714, 1)
            self.arc = window(u, 0.218, 0.448, 0.536, 0.716)
            self.trunk(
                (0, -0.096 * d, 0.072 + 0.284 * d),
                -38 - 46 * d,
                roll=-17 * self.arc,
                twist=-18 * self.arc,
            )
            self.feet({k: Vector((s * 0.166, -0.467, 0.067)) for k, s in SIDES}, {})
        elif a in ("spider", "world"):
            t = 2 * u % 1
            self.active = "L" if u < 0.5 else "R"
            self.drop = d = window(t, 0, 0.276, 0.761, 1)
            self.arc = window(t, 0.198, 0.545, 0.563, 0.928) if a == "world" else 0
            sign = 1 if u < 0.5 else -1
            self.trunk(
                (0.043 * d * sign, -0.114 * d, 0.426 - 0.182 * d),
                75 - 59 * d - 7 * sin(pi * d),
                -13 * self.arc * sign,
                flex=58 * d + 11 * sin(pi * d),
                twist=29 * self.arc * sign,
                head=-11,
            )
            self.step = d
            for k, s in SIDES:
                step = d if k == self.active else 0
                path = sin(step * pi)
                y = 0.731 - 0.111 * d - 1.178 * step
                b = Vector(
                    (
                        s * (0.128 + 0.276 * step + 0.265 * path),
                        y,
                        0.191 - 0.124 * step + 0.062 * path,
                    )
                )
                bent_leg(
                    self.p,
                    k,
                    b,
                    unit(s * (0.095 + 0.957 * step), -0.73, -1 + 1.71 * step),
                    70 * (1 - step),
                    0.124 + 0.18 * step,
                )
                self.spread(k, 0.491)
                self.ankle_targets[k] = b
        elif a == "walk":
            t = 2 * u % 1
            self.active = "L" if u < 0.5 else "R"
            self.drop = d = window(t, 0.043, 0.341, 0.603, 0.946)
            self.trunk(
                (-0.051 * d * (1 if u < 0.5 else -1), 0.021, 0.853),
                -7 * d,
                forward=17 * d,
            )
            for k, s in SIDES:
                rise = d if k == self.active else 0
                hip = self.joint("upperleg01", k)
                thigh = rot(-117 * rise) @ (-Z)
                end = (
                    hip
                    + self.p.upper_leg_len * thigh
                    + self.p.lower_leg_len * unit(0.064 * s, 0.113, -1)
                )
                end = self.ankles[k].lerp(end, ease(rise, 0, 0.414))
                end.z = max(end.z, 0.067 + 0.072 * rise)
                self.ankle_targets[k] = end
                bent_leg(
                    self.p, k, end, unit(0.117 * s, -1, 0.771 * rise), 18 * rise, 0.091
                )
        elif a == "worm":
            self.hinge = d = window(u, 0, 0.165, 0.815, 1)
            self.long = t = window(u, 0.156, 0.451, 0.541, 0.829)
            self.trunk(
                (0, 0.02 * d - 0.766 * t, 0.854 - 0.056 * d - 0.381 * t),
                88 * d - 11 * t,
                flex=45 * (d - t),
                shrug=18 * (d - t),
                forward=15 * (d - t),
                head=-11 * d,
            )
            self.feet(
                {
                    k: Vector((0.13 * s, 0, 0.067 + 0.125 * t + 0.022 * sin(pi * t)))
                    for k, s in SIDES
                },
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
                    (s * 0.337, 0.252, 0.05),
                    unit(s, 0.49, 0.16),
                    unit(0.191 * s, 1, -0.15),
                    -Z,
                )
            elif a == "mermaid":
                q = max(0, s * self.turn)
                d = rot(-s * (16 + 189 * q), "Y") @ (-Z)
                point = sh + (d + 0.04 * Y).normalized() * 0.461
                point.z = max(0.051, point.z)
                self.brace(
                    k,
                    point,
                    unit(s * 0.31, 1, -0.051),
                    d.lerp(unit(s, 0.17, -0.16), max(0, 1 - 1.88 * q)),
                    -Y,
                )
            elif a == "frog":
                elbow = Vector((0.3 * s, -0.435, 0.048))
                self.brace(
                    k,
                    elbow + unit(-0.217 * s, -1, 0.021) * 0.247,
                    elbow - sh,
                    unit(-0.211 * s, -1, -0.161),
                )
            elif a == "pigeon":
                self.brace(
                    k, (s * 0.278, -0.258 - 0.366 * u, 0.056), unit(s, 0.761, -0.29)
                )
            elif a == "quad" and k == "L":
                self.brace(
                    k,
                    sh
                    + Vector(
                        (0.118 - 0.062 * u, 0.182 + 0.064 * u, -0.414 + 0.034 * u)
                    ),
                    unit(s, 0.63, 0.16),
                    unit(-0.78, 0.74, -1),
                    -X,
                )
            elif a == "hamstring":
                self.brace(
                    k,
                    sh.lerp(
                        self.joint("lowerleg01", "R")
                        + Vector((0.148 * s + 0.058, 0.032, 0.12)),
                        self.depth * 0.96,
                    )
                    + Vector((s * 0.099, -0.073, -0.434)) * (1 - self.depth * 0.96),
                    unit(s, 0.62, -0.063),
                    unit(-0.33, -1, -1.24 + 0.67 * self.depth),
                    -Z,
                )
            elif a == "sweep":
                q = 2 * u % 1
                angle = 25 * window(q, 0, 0.15, 0.24, 0.56) - 64 * window(
                    q, 0.45, 0.737, 0.78, 1
                )
                self.sweep(
                    k,
                    rot(angle) @ (-Z) + 0.222 * s * X,
                    unit(0.52 * s, 1, -0.3),
                    face=unit(-s, 0, -0.18),
                )
            elif a == "twist":
                if k == "L":
                    self.sweep(k, X - 0.016 * Z, unit(0, -1, 0.14), face=-Z)
                else:
                    q = ease(u, 0, 0.967)
                    d = rot(63 * q, "Z") @ (-X)
                    point = sh + (
                        d + Z * (0.153 * sin(pi * q) + 0.31 * q - 0.105)
                    ).normalized() * (0.472 - 0.116 * q)
                    self.brace(
                        k,
                        point,
                        unit(-0.813, 0.78, 0.254),
                        rot(111 * q, "Z") @ (-X),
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
                if a in ("hamstring_up", "four"):
                    point = self.joint("upperleg01", side).lerp(
                        self.joint("lowerleg01", side), 0.54
                    ) + Vector((0.124 * s, 0.046, 0.035))
                    if (s > 0) == (side == "R"):
                        point.x += s * (0.178 - 0.071 * u if a == "four" else 0.089)
                    if a == "four":
                        point.y += 0.079 * (1 - u)
                if a == "walk":
                    q = self.drop
                    palm = self.joint("lowerleg01", side) + Vector(
                        (0.169 * s, -0.026, 0.048)
                    )
                    point = (sh + unit(s * 0.231, -0.424, -1) * 0.465).lerp(palm, q)
                    point.y = min(point.y, sh.y - 0.126)
                    self.brace(
                        k,
                        point,
                        unit(s, 0.872, -0.374),
                        unit(-s * 0.57, -0.685, -0.737 + q * 1.05),
                        unit(-s, 0.13 + 0.473 * q, 0.087),
                    )
                    continue
                self.brace(
                    k,
                    point,
                    (
                        unit(s, -0.324, -0.712)
                        if a in ("four", "hamstring_up")
                        else unit(s, 0.026, -0.341)
                    ),
                    unit(-s, -0.187, 0.058),
                    -Y,
                )
            elif a == "butterfly":
                self.brace(
                    k,
                    self.joint("foot", k)
                    + Vector((0.097 * s, 0.119 - 0.046 * u, 0.096 - 0.029 * u)),
                    unit(s, 0.423, -0.231),
                    -Y,
                    -Z,
                )
            elif a == "wide":
                self.sweep(
                    k, unit(0.375 * s, -1, -0.536), unit(0.477 * s, -0.085, -1), face=-Z
                )
            elif a in ("cat", "child", "cobra", "extend_floor"):
                y = -0.444 if a == "cat" else -0.612 if a == "child" else -0.246
                self.brace(
                    k,
                    (
                        s * (0.277 if a in ("cobra", "extend_floor") else 0.224),
                        y,
                        0.055,
                    ),
                    unit(s * 0.632, 1, 0.104),
                    unit(s * 0.117, -1, -0.214),
                )
            elif a == "bridge":
                q = self.arc if s > 0 else 0
                point = Vector((s * 0.336, 0.354, 0.051))
                d = rot(-155 * q, "Y") @ (point - sh).normalized()
                if q > 0:
                    point = sh + d * min(0.476, (point - sh).length + 0.142 * q)
                self.brace(
                    k,
                    point,
                    unit(0.657 * s, 1, 0.043),
                    unit(s * 0.729, 1, -0.233 + 0.646 * q),
                    unit(0.421 * s * q, -0.729 * q, -1 + q),
                )
            elif a in ("world", "spider"):
                point = Vector((s * 0.311, -0.473, 0.055))
                q = self.arc if k == self.active else 0
                if q > 0:
                    d = rot(-155 * s * q, "Y") @ (point - sh).normalized()
                    point = sh + d * (
                        min((point - sh).length, 0.474) * (1 - q) + 0.478 * q
                    )
                self.brace(
                    k,
                    point,
                    unit(s * (0.961 - 1.22 * q), 1, -0.123 - 0.253 * q),
                    unit(s * 0.121, -1, -0.195 + 0.746 * q),
                    unit(s * q, -q, -1 + q),
                )
            elif a == "worm":
                t = self.long
                point = Vector(
                    (s * 0.219, -0.276 - 0.896 * t - 0.056 * s * sin(6 * pi * t), 0.055)
                )
                point = point.lerp(
                    sh + unit(0.211 * s, -0.146, -1) * 0.471,
                    1 - ease(self.hinge, 0.67, 1),
                )
                self.brace(
                    k,
                    point,
                    unit(0.706 * s, 1, -0.125),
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
            self.poses = (1, 13, 23)
            self.balanced = tuple(
                min(i / 44.0, 1.0, (89 - i) / 44.0) for i in range(90)
            )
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
                (
                    0,
                    0.024 + (0.179 if self.tool == "db" else 0.141) * d,
                    0.859 - 0.033 * d + self.rise,
                ),
                (88 if self.tool == "db" else 78) * d,
                flex=(53 if self.tool == "db" else 42) * ease(u, 0.082, 0.918),
                head=32 * ease(u, 0, 0.323),
                forward=17 if self.tool == "bell" else 0,
            )
            self.feet(
                {k: Vector((s * 0.119, -0.029, self.rise + 0.067)) for k, s in SIDES},
                {},
                0.105,
            )
            return
        if self.halo:
            self.stand()
            for k, s in SIDES:
                self.p.set_clavicle(
                    k, 16 * ease(0.5 - 0.5 * cos(2 * pi * u), 0, 0.43), 4
                )
            update()
            return
        if a in ("calf", "soleus", "test"):
            if a == "test":
                self.trunk(
                    (0, -0.041 - 0.115 * u, 0.425 - 0.025 * u + 0.004 * sin(pi * u)),
                    8 + 7 * u,
                )
                self.feet(
                    {
                        "L": Vector((0.156, -0.451, 0.067)),
                        "R": Vector((-0.154, 0.326, 0.125)),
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
            y = track(
                u,
                ((0, 0.179), (0.3, 0.16), (0.487, 0.074), (0.679, -0.238), (1, -0.697)),
            )
            z = track(
                u,
                ((0, 0.067), (0.3, 0.209), (0.487, 0.413), (0.679, 0.566), (1, 0.734)),
            )
            point = Vector((-0.11 + 0.066 * u, y, z))
            self.ankle_targets["R"] = point
            bent_leg(self.p, "R", point, unit(-0.136, -1, 0.08), 20 * u)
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
            (-0.061, 0.021, 0.822 if a == "touch" else 0.868), 3 if a == "swing" else 0
        )
        self.ankle_targets["R"] = Vector((-0.105, -0.031, 0.067))
        bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.127, -1, 0), 0)
        if a == "swing":
            t = -73 + 123 * u
            thigh = rot(t) @ (-Z)
            shin = rot(t + 16) @ (-Z)
            point = self.joint("upperleg01", "L") + thigh * 0.393 + shin * 0.417
            point.z = max(point.z, 0.103 + 0.13 * max(0, sin((t + 12) * pi / 180)))
            self.ankle_targets["L"] = point
            bent_leg(self.p, "L", point, rot(t) @ (-Y), t + 12)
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
            thigh = rot(-u * (44 if a == "support" else 91)) @ (-Z)
            shin = rot(6 + 29 * u) @ (-Z)
            point = self.joint("upperleg01", "L") + thigh * 0.393 + shin * 0.417
            point.z = max(point.z, 0.067 + 0.247 * u)
            self.ankle_targets["L"] = point
            bent_leg(self.p, "L", point, unit(0.083, -1, 0.271 * u), 20 * u)

    def arms(self, u):
        from series_rig import along

        a = self.action
        if self.halo:
            root = self.tools["C"]
            t = 2 * pi * u
            front = cos(t)
            side = sin(t)
            back = (1 - front) * 0.5
            bell = self.tool == "bell"
            head = self.joint("head")
            # Tilt the implement tangentially beside the temple to keep both
            # elbows free of the ribs without passing the hands through the face.
            arc = rot(6 * side, "Z")
            frame = arc @ rot((5 if bell else 11) * side, "Y")
            axis = frame @ X
            lift = track(
                back,
                [
                    (0.0, 0.0),
                    (0.081, 0.219),
                    (0.205, 0.672),
                    (0.369, 1.0),
                    (0.423, 1.0),
                ],
            )
            center = head + Vector(
                (
                    (0.132 if bell else 0.153) * side,
                    -(0.25 if bell else 0.237) * front
                    - 0.025
                    - (0.099 if bell else 0.06) * (1 - ease(back, 0.17, 0.52)),
                    (-0.248 if bell else -0.14)
                    + (0.398 if bell else 0.416) * lift
                    - (0.079 if bell else 0.164) * ease(back, 0.69, 1),
                )
            )
            if bell:
                along(root, center, axis, frame @ Z)
            else:
                along(root, center, axis, frame @ (-Z))
            for k, s in SIDES:
                inner = s * side
                pole = unit(s, -0.626 - 0.245 * lift, -0.7 + 1.3 * lift - 0.1 * inner)
                if bell:
                    point = center + root.rotation_quaternion @ Vector(
                        (s * 0.101, 0, -0.065)
                    )
                    self.attach(
                        k,
                        point,
                        root.rotation_quaternion @ unit(-s * 0.29, 0, -1),
                        frame
                        @ rot(-s * 86 * ease(back, 0.026, 0.715), "Z")
                        @ unit(-0.133 * s, -1, 0.167),
                        pole,
                    )
                else:
                    point = center + frame @ Vector((s * 0.194, 0.0, -0.072))
                    self.brace(
                        k, point, pole, frame @ unit(-s * 0.17, -0.331, 1), -axis * s
                    )
        elif self.roll and self.tool in ("bell", "bar"):
            center = self.shoulders() + Vector(
                (0, -0.199 + 0.083 * u, -0.476 if self.tool == "bell" else -0.507)
            )
            along(self.tools["C"], center, X, -Z)
            for k, s in SIDES:
                self.attach(
                    k,
                    center + s * (0.055 if self.tool == "bell" else 0.215) * X,
                    s * X,
                    unit(0, -0.29, -1),
                    unit(1.31 * s, 0.77, 0.11)
                    if self.tool == "bell"
                    else unit(0.37 * s, 1, 0.15),
                )
        else:
            for k, s in SIDES:
                if k in self.tools:
                    point, axis = self.fk(
                        k, s, unit(0.36 * s, -0.082, -1), unit(0.104 * s, -0.168, -1)
                    )
                    along(self.tools[k], point, axis, -Z)
                elif self.roll:
                    self.sweep(
                        k, unit(0.238 * s, -0.121, -1), unit(0.642 * s, 1, 0.073)
                    )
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
                        unit(0.279 * s, -0.12 + s * (0.568 - 1.296 * u), -1),
                        pole=unit(0.673 * s, 1, 0.052),
                        length=0.435,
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
            w = (
                0.464
                if self.action not in ("inner", "calf")
                else 0.352
                if self.action == "inner"
                else 0.286
            )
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

        if self.action != "sole":
            from freebody import spread_hand

            for k, s in SIDES:
                if (
                    self.action in ("hamstring", "calf", "quad", "inner")
                    or (self.action == "outer" and s < 0)
                    or (self.action == "glute" and s > 0)
                ):
                    spread_hand(self.p, k, s)
            regions = {
                "outer": "leg.R",
                "quad": "leg.L",
                "hamstring": "leg.L",
                "inner": "leg.L",
                "calf": "leg.L",
            }
            self.extra_contacts["roller"] = (
                regions.get(self.action, "trunk"),
                self.device,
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
            inner = a == "inner"
            x = 0.349 + 0.088 * q if inner else 0
            y = 0.019 if inner else 0.205 + 0.107 * q
            z = 0.317 if inner else track(u, [(0, 0.326), (0.52, 0.332), (1, 0.331)])
            self.trunk(
                (0.176 * q if inner else 0, 0 if inner else 0.215 * q, z),
                86 if inner else 89,
                head=-14,
            )
            for k, s in SIDES:
                if inner and s > 0:
                    self.line_leg(
                        k, unit(1, -0.134, -0.079), unit(0.013, 1, -0.204), 115, 0.427
                    )
                    self.spread(k, 0.48)
                elif inner:
                    self.line_leg(
                        k, unit(0.036 * s, 1, -0.185), unit(0.034 * s, 1, -0.155), 145
                    )
                else:
                    self.line_leg(
                        k,
                        unit(0.051 * s, 1, -0.067),
                        unit(0.051 * s, 1, 0.136 + 0.403 * sin(pi * u) ** 2),
                        136,
                    )
        elif a in ("hamstring", "calf", "glute"):
            glute = a == "glute"
            calf = a == "calf"
            q *= 0.64 if glute else 1
            y = (-0.213 if a == "hamstring" else -0.576 if calf else 0.007) + 0.096 * q
            x = 0.115 if calf else 0
            z = (
                0.18 + 0.009 * u
                if glute
                else 0.159 - 0.004 * u
                if not calf
                else 0.19 - 0.014 * u * u
            )
            self.trunk(
                (0, 0.192 * q, z), -66 if not glute else -62, roll=8 if glute else 0
            )
            for k, s in reversed(SIDES):
                if glute and s > 0:
                    opposite = self.joint("lowerleg01", "R")
                    ankle = opposite + Vector((-0.027, 0.075, 0.095))
                    bent_leg(self.p, k, ankle, unit(1, -0.227, 0.416), -32, 0.78)
                    self.ankle_targets[k] = ankle
                elif (glute or calf) and s < 0:
                    pos = Vector((-0.285 if calf else -0.195, -0.556, 0.067))
                    bent_leg(self.p, k, pos, unit(-0.067, -0.1, 1), 0, 0.087)
                    self.ankle_targets[k] = pos
                else:
                    v = unit(0.026 * s, -1, -0.012)
                    self.line_leg(k, v, v, -57, extra=Z)
        elif a in ("outer", "lat"):
            from lateral_floor import tilt_sole

            lat = a == "lat"
            y = (0.294 if lat else -0.188) + 0.091 * q
            self.trunk((0, 0, 0), -90, -90)
            self.rig.matrix_world = (
                rot(12 if lat else 14) @ self.rig.matrix_world.to_3x3()
            ).to_4x4()
            self.rig.location = (
                Vector(
                    (
                        0,
                        0.182 * q,
                        0.335 - 0.076 * u + 0.009 * sin(pi * u)
                        if lat
                        else 0.373 + 0.007 * u,
                    )
                )
                - self.rig.matrix_world.to_3x3() @ self.p.bones["root"].head_local
            )
            update()
            for k, s in SIDES:
                if s > 0:
                    point = Vector((-0.26, -0.367, 0.067))
                    bent_leg(self.p, k, point, unit(-1, 0.093, 0.812), 0, -1.232)
                else:
                    h = self.joint("upperleg01", k)
                    point = Vector((-0.018, h.y - 0.752, 0.051))
                    bent_leg(self.p, k, point, unit(-1, 0, 0.07), -82, 0.021)
                    tilt_sole(self, k, rot(-90, "Y"))
                self.ankle_targets[k] = point
        elif a in ("back", "thoracic_roll"):
            extend = a == "thoracic_roll"
            y = 0.273 if extend else 0.297 + 0.101 * q
            self.trunk(
                (
                    0,
                    0 if extend else 0.202 * q,
                    (0.039 + 0.01 * u if extend else 0.119 + 0.011 * u),
                ),
                -60 + 16 * u if extend else -78,
                flex=-33 * u if extend else 0,
                head=8 - 17 * u if extend else 7,
            )
            self.feet({k: Vector((s * 0.171, -0.542, 0.067)) for k, s in SIDES}, {})
        else:
            raise ValueError(a)
        self.root.location = (x, y, 0.081)
        self.root.rotation_quaternion = (
            rot(90 if a == "inner" else 0, "Z") @ rot(-74 * q, "X")
        ).to_quaternion()

    def arms(self, u):
        from freebody import flat_frame

        a = self.action
        for k, s in SIDES:
            if a in ("quad", "inner"):
                wide = 0.354 if a == "inner" else 0.294
                elbow = Vector((s * wide, -0.423, 0.046))
                self.brace(
                    k,
                    (s * wide, -0.669, 0.028),
                    elbow - self.joint("upperarm01", k),
                    flat_frame(s, 0) @ (-Y),
                    flat_frame(s, 0) @ (-Z),
                )
            elif a in ("hamstring", "calf", "glute"):
                if a == "glute" and s < 0:
                    self.rest(k, s)
                else:
                    m = rot(126 * s, "Z") @ flat_frame(s, 0)
                    self.brace(
                        k,
                        (s * 0.293, 0.504, 0.028),
                        unit(s * 0.734, 1, -0.088),
                        m @ (-Y),
                        m @ (-Z),
                    )
            elif a in ("lat", "outer"):
                if s > 0:
                    self.loose(k, s, "hips")
                elif a == "lat":
                    self.sweep(
                        k, Y - 0.195 * Z - 0.078 * X, unit(0.87, 0.273, -0.3), face=Z
                    )
                else:
                    m = rot(-90, "Z") @ flat_frame(s, 0)
                    elbow = Vector((-0.113, 0.439, 0.051))
                    self.brace(
                        k,
                        (-0.359, 0.439, 0.028),
                        elbow - self.joint("upperarm01", k),
                        m @ (-Y),
                        m @ (-Z),
                    )
            elif a == "sole":
                self.loose(k, s, "hips")
            else:
                goal = self.joint("head") + Vector((s * 0.116, 0.087, -0.028))
                self.brace(
                    k,
                    goal,
                    unit(s * 0.896, 0.047, 1),
                    unit(-s * 0.412, 0.912, 0.025),
                    -s * X,
                )


PATTERNS.update(roller=Roller)
