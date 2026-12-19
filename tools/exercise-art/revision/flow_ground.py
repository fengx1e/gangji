"""Mat exercises. Body support landmarks and limb paths are solved in metres."""

from math import cos, sin, sqrt, pi
from series_flow import (
    Ground,
    SIDES,
    Vector,
    X,
    Y,
    Z,
    bent_leg,
    ease,
    rot,
    toe_height,
    unit,
    update,
    window,
)


def ground(recipe, design):
    configure, place, arms = Ground.configure, Ground.place, Ground.arms

    def setup(self):
        configure(self)
        if self.action == "stand":
            self.pad = self.pf.pad("Folded blanket", (0.749, 0.501, 0.044), (0, 0.124, 0.022))
            self.pf.box("Fold edge", (0.753, 0.496, 0.008), (0, 0.124, 0.016), mat="frame_mid", bevel=0.003)
        if self.action == "hundred":
            self.poses = (1, 22, 50)

    def pose(self, u):
        a = self.action
        self.ankle_targets = {}
        if a in ("bow", "locust", "up"):
            return prone(self, u, recipe)
        if a in ("stand", "baby"):
            return invert(self, u, recipe)
        if a == "camel":
            self.trunk((0, 0.012 - 0.041 * u, 0.436 - 0.031 * u), -4 - 39 * u, flex=-50 * u, head=-21 * u)
            for k, s in SIDES:
                hip = self.joint("upperleg01", k)
                knee = hip + Vector((s * 0.028, 0.014 + 0.03 * u, -0.372))
                foot = Vector((s * 0.146, 0.396, 0.049))
                self.ankle_targets[k] = foot
                bent_leg(self.p, k, foot, knee - hip, 151, 0.06)
            return
        if a == "circle":
            self.trunk((0, 0.004, 0.064), -90, flex=1)
            q = 2 * pi * u
            direction = unit(0.459 * (cos(q) - 1), -0.453 * sin(q), 1)
            self.line_leg("L", direction, direction, -115, extra=Y)
            self.line_leg("R", -Y, -Y, -68, extra=Z)
            return
        if a == "roll_up":
            self.trunk((0, 0, 0.083 + 0.041 * u), -90 + 123 * u, flex=38 * u, head=18 * sin(pi * u))
            for k, s in SIDES:
                hip = self.joint("upperleg01", k)
                z = 0.072
                point = Vector((hip.x, hip.y - sqrt(0.809**2 - (hip.z - z) ** 2), z))
                self.ankle_targets[k] = point
                bent_leg(self.p, k, point, Z, -73, 0.067)
            return
        if a == "hundred":
            d = window(u, 0, 0.176, 0.834, 1)
            self.trunk((0, 0, 0.069 + 0.034 * d), -90 + 9 * d, flex=24 * d, head=10 * d)
            for k, s in SIDES:
                ray = rot(-45) @ (-Y)
                self.line_leg(k, ray, ray, -89, extra=unit(0, 0.14, 1))
            return
        place(self, u)

    def reach(self, u):
        a = self.action
        if a not in ("boat", "stand", "circle", "locust", "hundred", "roll_up", "baby", "bow", "camel"):
            return arms(self, u)
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            if a == "boat":
                hip = self.joint("upperleg01", k)
                knee = self.joint("lowerleg01", k)
                start = hip.lerp(knee, 0.68) + Vector((0.119 * s, 0.003, -0.052))
                release = ease(u, 0.225, 0.815)
                end = sh + unit(s * 0.172, -1, -0.011) * 0.479
                self.brace(
                    k,
                    start.lerp(end, release),
                    unit(s, 0.479, -0.578),
                    unit(-s * 0.845 * (1 - release), -0.327 - 0.724 * release, 0),
                    unit(-s, 0.043, -0.21),
                )
            elif a == "stand":
                dz = 0.081 - 0.001 * u - sh.z
                elbow = sh + Vector((0.091 * s, -sqrt(self.p.upper_arm_len**2 - 0.091**2 - dz * dz), dz))
                target = (
                    elbow
                    + unit(
                        -s * (0.114 + 0.191 * ease(u, 0.78, 1)),
                        0.142 - 0.314 * u + 0.056 * ease(u, 0.84, 1),
                        1,
                    )
                    * self.p.lower_arm_len
                )
                self.brace(
                    k,
                    target,
                    elbow - sh,
                    unit(-s * (0.162 + 0.3 * ease(u, 0.81, 1)), -0.234 * u + 0.39 * ease(u, 0.81, 1), 1),
                    -Y,
                )
            elif a == "circle":
                self.brace(k, (s * 0.329, sh.y - 0.457, 0.03), unit(s, -0.023, -0.186))
            elif a == "locust":
                self.sweep(k, unit(0.289 * s, 1, -0.148 + 0.137 * u), unit(0.437 * s, 0.059, 1), face=Z)
            elif a == "hundred":
                d = window(u, 0, 0.176, 0.834, 1)
                angle = -0.092 - 0.113 * d + 0.061 * d * sin(16 * pi * u)
                self.sweep(k, unit(0.148 * s, -1, angle), unit(0.77 * s, 0.416, -0.223), 0.48, -Z)
            elif a == "roll_up":
                f = rot(-4 + 113 * u) @ Z
                self.sweep(k, f + 0.12 * s * X, pole=unit(s, 0.363, 0.134), face=unit(-s, 0, -0.072))
            elif a == "baby":
                knee = self.joint("lowerleg01", k)
                foot = self.joint("foot", k)
                point = knee + Vector((s * 0.119, -0.032, 0.018))
                end = foot + Vector((s * 0.054, 0.002, -0.079))
                self.brace(
                    k,
                    point.lerp(end, 0.44 + 0.56 * ease(u, 0.089, 0.634)),
                    unit(s, 0.112, -0.235),
                    unit(-0.13 * s, 0.215, 1),
                    -s * X,
                )
            elif a == "bow":
                foot = self.joint("foot", k)
                self.brace(
                    k,
                    foot
                    + Vector(
                        (
                            s * (0.033 + 0.05 * ease(u, 0.06, 0.82) - 0.0015 * ease(u, 0.8, 1)),
                            -0.073 + 0.076 * u,
                            -0.023,
                        )
                    ),
                    unit(s, 0.212, -0.266),
                    unit(0.112 * s, 1, -0.073),
                    -s * X,
                )
            elif a == "camel":
                d = u + 0.042 * s * sin(pi * u)
                belt = Vector((s * 0.158, 0.127 + 0.083 * u, 0.562 - 0.009 * u))
                x, y, z = recipe.get("heel_offset", (0.045, -0.093, 0.117))
                heel = self.joint("foot", k) + Vector((s * x, y, z))
                point = belt.lerp(heel, d) + s * 0.153 * sin(pi * d) * X
                self.brace(
                    k,
                    point,
                    unit(s * 1.253, 0.752, -0.475),
                    unit(-0.525 * s + 0.471 * s * d, 0.04 + 0.96 * d, -0.961 + 0.68 * d),
                    -s * X,
                )

    Ground.configure, Ground.place, Ground.arms = setup, pose, reach


def invert(self, u, recipe):
    if self.action == "baby":
        self.trunk((0, 0, 0.077 + 0.028 * u), -100 - 19 * u, flex=19 + 25 * u, head=5)
        for k, s in SIDES:
            open_leg = ease(u, 0.016, 0.531)
            thigh = unit((0.23 + 0.37 * open_leg) * s, 0.478, 0.398 - 0.372 * u)
            shin = unit(0.03 * s, -0.06 + 0.16 * open_leg, 1)
            self.line_leg(k, thigh, shin, -80, 0.29)
            self.spread(k, 0.356)
        return
    self.trunk((0, 0, 0), -101 - 89 * u, flex=14 + 11 * u, head=6 + 62 * u)
    self.rig.location += Vector((0, 0.326, 0.157 + 0.089 * u)) - self.shoulders()
    update()
    for k, s in SIDES:
        ray = rot(-94) @ (-Y)
        thigh = unit(0.054 * s, 0.253, 0.874).lerp(ray, u)
        shin = unit(0.044 * s, -1, -0.487).lerp(ray, u)
        self.line_leg(k, thigh, shin, -52 + 69 * u, extra=rot(-95) @ Z)


def prone(self, u, recipe):
    a = self.action
    if a == "up":
        pitch, depth, bend = 73 - 10 * u, 0.196 + 0.063 * u, -11 - 21 * u
    elif a == "bow":
        pitch, depth, bend = 83 - 18 * u, 0.17 - 0.014 * u, -6 - 30 * u
    else:
        pitch, depth, bend = 84 - 14 * u, 0.185 - 0.021 * u, -3 - 17 * u
    self.trunk((0, 0, depth), pitch, flex=bend, head=-7 - 4 * u)
    for k, s in SIDES:
        if a == "bow":
            self.line_leg(
                k,
                rot(11 + 25 * u) @ Y + 0.16 * s * X,
                rot(146 - 13 * u) @ Y + 0.148 * s * X,
                145,
                extra=unit(0.13 * s, 0.745, -0.744),
            )
        elif a == "locust":
            ray = rot(-3 + 17 * u) @ Y
            self.line_leg(k, ray, ray, 163, extra=-Z)
        else:
            hip = self.joint("upperleg01", k)
            tilt = 133 + 16 * u
            heel = toe_height(tilt)
            ankle = Vector((s * 0.119, hip.y + sqrt(0.807**2 - (hip.z - heel) ** 2), heel))
            self.ankle_targets[k] = ankle
            bent_leg(self.p, k, ankle, unit(s * 0.074, -0.13, -1), tilt)
