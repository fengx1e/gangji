"""Anthropometric stride limits and equipment contacts for cyclical motion."""
from math import cos, pi, radians, sin, sqrt

from assemblies import line
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_rig import X, Z, track
from studio import update


def lower_to_reach(q, ankles):
    reach = 0.993 * (q.p.upper_leg_len + q.p.lower_leg_len)
    excess = 0
    for k, _ in SIDES:
        d = q.joint("upperleg01", k) - ankles[k]
        free = sqrt(max(0.01, reach * reach - d.x**2 - d.y**2))
        excess = max(excess, d.z - free)
    if excess > 0:
        q.rig.location.z -= excess
        update()


def swing(self, k, s, t, amplitude, hinge=88):
    wave = s * cos(2 * pi * (t + 0.059))
    a = 6 + min(amplitude, 41) * wave
    reach = self.yaw_matrix
    upper = reach @ (rot(a) @ (-Z) + 0.425 * s * X)
    lower = reach @ (rot(a - hinge - 5 * wave) @ (-Z) - 0.214 * s * X)
    self.open_arm(k, s, upper, lower, reach @ unit(-s, 0.17, -0.21))


def stride(self, u, offset=0, grade=0):
    t = (self.cycles * u) % 1
    a = self.action
    pace = self.params.get("pace", 0.62)
    if a == "interval":
        pace = 0.27 + 0.73 * window(u, 0.128, 0.383, 0.702, 0.957)
    rapid = a == "ladder"
    span = 0.17 if rapid else 0.342 + 0.171 * pace
    angles, ankles = {}, {}
    for k, s in SIDES:
        f = (t + (0.5 if s < 0 else 0)) % 1
        recovery = window(f, 0.349, 0.554, 0.60, 0.784)
        drive = window(f, 0.526, 0.755, 0.805, 0.993)
        air = sin(pi * max(0, (f - 0.351) / 0.649))
        y = span * track(f, [(0, -0.303), (0.161, 0.107), (0.36, 0.633),
                             (0.514, 0.814), (0.616, 0.476), (0.81, -0.317),
                             (0.924, -0.461), (1, -0.303)]) - 0.025
        height = air * 0.124 + recovery * (0.135 + 0.16 * pace) + drive * (0.051 + 0.087 * pace)
        x = s * 0.095
        angle = 4 + 36 * window(f, 0.19, 0.385, 0.526, 0.714) + 21 * recovery - 8 * drive
        if a == "kick":
            y = -0.035 + 0.248 * recovery + 0.112 * air
            height = 0.481 * recovery + 0.114 * air
        elif a == "high":
            y = -0.028 - 0.343 * drive + 0.102 * recovery
            height = 0.301 * drive + 0.163 * air
        elif rapid:
            x += s * 0.199 * window(u, *([0.063, 0.235, 0.371, 0.463] if s > 0
                                          else [0.503, 0.659, 0.81, 0.955]))
            height = 0.087 * air + 0.019 * drive
            angle *= 0.47
        angles[k] = angle
        z = 0.069 + 0.153 * sin(radians(angle)) + height - grade * y
        ankles[k] = Vector((x, y, offset + z))
    lean = 4 if a == "high" else 10 if rapid else 6 + 7 * pace
    h = 0.812 - 0.029 * cos(4 * pi * (t - 0.14)) + 0.017 * pace
    self.trunk((0.016 * sin(2 * pi * t), 0.033, offset + h - (0.036 if rapid else 0)),
               lean, head=-lean * 0.51, yaw=4 * cos(2 * pi * t), twist=-9 * cos(2 * pi * t))
    lower_to_reach(self, ankles)
    self.ankle_targets = ankles
    for k, s in SIDES:
        bent_leg(self.p, k, ankles[k], unit(0.087 * s, -1, 0), angles[k], 0.053)
    self.amplitude = 23 if rapid else 31 + 12 * pace
    if rapid:
        for i, rung in enumerate(self.rungs):
            pos = 0.33 * ((i + 2 * t) % 6 - 3)
            rung.location.y = pos
            rung.scale.x = min(1, 16 * (0.99 - abs(pos)))


def hike(self, u):
    t = self.cycles * u % 1
    for k, s in SIDES:
        q = (t + (0.5 if s > 0 else 0)) % 1
        lift = sin(pi * max(2 * q - 1, 0))
        reach = 2 * q - 0.5 - 2 * ease(q, 0.51, 0.987)
        # Keep the shaft on the far side of the bent elbow and below the grip.
        point = self.joint("upperarm01", k) + Vector((s * 0.196, -0.344 + 0.165 * reach,
                                                      -0.287 + 0.053 * lift))
        tip = Vector((s * 0.411, -0.068 + 0.423 * reach, 0.012 + 0.093 * lift))
        axis = (point - tip).normalized()
        self.attach(k, point, axis, unit(0.135 * s, -1, -0.229), unit(0.98 * s, 0.25, -1))
        grip = self.gear.grips[k].surface
        line(grip, point - axis * 0.091, point + axis * 0.089)
        start = point - axis * 0.091
        for obj, part in zip(self.poles[k], (0.527, 0.956, 1)):
            end = point.lerp(tip, part)
            line(obj, start, end)
            start = end


def finish_row(self, u):
    # Elbows pass beside the rib cage; the bar finishes below the sternum.
    center = self.shoulders() + Vector((0, -0.542 + 0.278 * self.draw,
                                       -0.111 - 0.128 * self.draw))
    self.bar.location = center
    line(self.rail, Vector((0, -0.913, 0.717)), center)
    for k, s in SIDES:
        self.attach(k, center + 0.182 * s * X, X, unit(0, -1, -0.105 + 0.373 * self.draw),
                    unit(0.672 * s, 1, -0.374))


def steps(self, u):
    t = self.t = self.cycles * u % 1
    for i, tread in enumerate(self.treads):
        q = (i + 2 * self.cycles * u) % 5
        tread.location = (0, 0.292 * (q - 2.5), 0.815 - 0.155 * q)
        tread.scale.x = min(1, 5 * min(q, 5 - q))
        face, trim = self.faces[i], self.nosings[i]
        face.scale.x = trim.scale.x = tread.scale.x
        top = tread.location.z - 0.015
        height = min(top, 0.146)
        face.scale.z = height / 0.146
        face.location = (0, tread.location.y + 0.133, top - height * 0.5)
        trim.location = tread.location + Vector((0, 0.132, 0.021))
    feet = {}
    self.trunk((0.031 * sin(2 * pi * t), 0.054, 1.217 - 0.023 * cos(4 * pi * t)), 13, head=-6)
    for k, s in SIDES:
        f = (t + (0.5 if s < 0 else 0)) % 1
        q = 2 + 2 * (f - ease(f, 0.56, 0.936))
        lift = 0.223 * window(f, 0.489, 0.638, 0.868, 0.995)
        feet[k] = Vector((s * 0.133, 0.292 * (q - 2.5) + 0.065, 0.91 - 0.155 * q + lift))
    lower_to_reach(self, feet)
    self.feet(feet, {}, 0.071, 0.049)


def air_arms(self, u):
    for k, s in SIDES:
        pivot = Vector((s * 0.176, -0.566, 0.387))
        angle = self.lever_angles[k] if hasattr(self, "lever_angles") else -9 + 5.4 * s * sin(self.phase)
        point = pivot + rot(angle) @ Vector((s * 0.141, 0, 0.818))
        axis = (point - pivot).normalized()
        line(self.levers[k], pivot, point - 0.095 * axis)
        self.attach(k, point, axis, unit(0.109 * s, -1, -0.524), unit(0.701 * s, 0.711, -1))
        line(self.handles[k], point - 0.093 * axis, point + 0.093 * axis)


def revise_support(original, lower=0, rail=False):
    def setup(self):
        pf = self.pf
        pad, bar = pf.pad, pf.place_frame_bar

        def cushion(name, size, loc, *args, **kwargs):
            if name.startswith("Saddle"):
                loc = Vector(loc) - lower * Z
            return pad(name, size, loc, *args, **kwargs)

        def brace(name, a, b, *args, **kwargs):
            if name == "Seat stem":
                a = Vector(a) - lower * Z
            if name == "Seat tube":
                b = Vector(b) - 0.738 * lower * Z
            if rail and name == "Handrail":
                # End the steel tube at the start of the separate rubber grip.
                b = Vector(a).lerp(Vector(b), 0.422)
            return bar(name, a, b, *args, **kwargs)

        pf.pad, pf.place_frame_bar = cushion, brace
        try:
            original(self)
        finally:
            pf.pad, pf.place_frame_bar = pad, bar
        if lower:
            self.saddle.z -= lower
        if rail:
            # Close the stair faces and carry the returning flight inside the
            # casing. The rails meet their posts instead of hanging in air.
            self.faces = [self.move(pf.box("Riser", (0.607, 0.019, 0.146), mat="frame",
                                           bevel=0.004)) for _ in self.treads]
            self.nosings = [self.move(pf.box("Tread edge", (0.597, 0.017, 0.008),
                                             mat="steel", bevel=0.003)) for _ in self.treads]
            for s in (-1, 1):
                pf.box("Skirt", (0.098, 1.667, 0.148), (s * 0.343, -0.009, 0.404),
                       (-27.97, 0, 0), "frame", 0.032)
                pf.box("Entry foot", (0.129, 1.437, 0.061), (s * 0.335, -0.059, 0.039),
                       mat="grip", bevel=0.014)
                pf.place_frame_bar("Rail elbow", (s * 0.354, -0.199, 1.441),
                                   (s * 0.437, -0.151, 1.345), 0.014, "frame_mid")
                pf.place_frame_bar("Side handrail", (s * 0.437, -0.151, 1.345),
                                   (s * 0.422, 0.257, 1.116), 0.019, "frame_mid")
                pf.place_frame_bar("Return post", (s * 0.422, 0.257, 1.116),
                                   (s * 0.354, 0.287, 0.291), 0.03)
            # Hide the return of each step inside the entrance, so its width
            # never visibly changes while crossing the threshold.
            pf.box("Entry cowl", (0.713, 0.351, 0.128), (0, 0.771, 0.064),
                   mat="frame_mid", bevel=0.025)
            pf.box("Anti-slip threshold", (0.668, 0.267, 0.022), (0, 0.785, 0.134),
                   mat="grip", bevel=0.009)
            for s in (-1, 1):
                pf.box("Corner cover", (0.139, 0.285, 0.159), (s * 0.344, 0.72, 0.0795),
                       mat="frame", bevel=0.023)
            pf.box("Stair well", (0.663, 1.365, 0.147), (0, -0.14, 0.291),
                   (-27.97, 0, 0), "frame_mid", 0.022)
            pf.box("Drive cabinet", (0.741, 0.319, 0.633), (0, -0.581, 0.343),
                   mat="frame", bevel=0.053)
    return setup


def install(ex, design):
    import series_cardio as cardio
    import series_locomotion as locomotion

    rig = design["rig"]
    pattern = design.get("params", {}).get("pattern")
    if pattern in ("run", "walk", "treadmill"):
        locomotion.Cycle.swing = swing
        locomotion.Run.run = stride
        if rig == "hike":
            locomotion.Walk.arms = hike
    elif pattern == "row":
        cardio.Rower.arms = finish_row
    elif pattern == "bike":
        if rig in ("air", "sprint"):
            cardio.Bike.configure = revise_support(cardio.Bike.configure, lower=0.0245)
        if rig == "air":
            cardio.Bike.arms = air_arms
            if design.get("params", {}).get("open_fan"):
                import fan
                fan.install(cardio.Bike)
    elif pattern == "step" and rig == "stairs":
        cardio.Stepper.configure = revise_support(cardio.Stepper.configure, rail=True)
        cardio.Stepper.place = steps
