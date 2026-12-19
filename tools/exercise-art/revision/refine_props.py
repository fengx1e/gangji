"""Portable equipment. Joint-driven endpoints share a transform with their attachments."""

from math import atan2, cos, sin, pi, sqrt
from series_props import (
    Load,
    Sliding,
    Tire,
    Traverse,
    SIDES,
    Vector,
    X,
    Y,
    Z,
    bell_curve,
    bent_leg,
    ease,
    line,
    rot,
    track,
    unit,
    window,
)
from studio import update


def install(ex, recipe, design):
    pattern = design["params"]["pattern"]
    if pattern == "rope":
        traverse(recipe)
    elif pattern == "load":
        loads(recipe, design)
    elif pattern == "tire":
        tire(recipe)
    elif pattern == "slide":
        sliding(recipe)
    else:
        raise ValueError(pattern)


def traverse(recipe):
    base, place, arm, measure = Traverse.configure, Traverse.place, Traverse.arms, Traverse.measure

    def configure(self):
        base(self)
        pf = self.pf
        if self.action == "climb":
            pf.box("Mounting plate", (0.22, 0.179, 0.027), (0, -0.266, 2.655), mat="frame_mid")
            pf.cyl("Rope socket", 0.046, 0.117, (0, -0.266, 2.59), mat="grip")
            for x in (-0.078, 0.078):
                pf.cyl("Anchor nut", 0.014, 0.021, (x, -0.266, 2.638), mat="steel", segs=6)
            return
        if self.action == "wave":
            for s in (-1, 1):
                pf.cyl("Anchor shackle", 0.023, 0.121, (0.091 * s, -2.012, 0.116), mat="steel")
            return
        if self.action == "tow":
            self.poses = (1, 12, 23)
        body = self.sled
        for s in (-1, 1):
            for h in (-1, 1):
                x, y = s * 0.254, h * 0.283
                pf.cyl("Post receiver", 0.043, 0.176, (x, y, 0.14), mat="frame", parent=body)
                pf.cyl("Retaining pin", 0.013, 0.102, (x, y, 0.166), (0, 90, 0), mat="steel", parent=body)
                pf.cyl("Socket rim", 0.046, 0.014, (x, y, 0.217), mat="accent", parent=body)
            pf.box("Runner", (0.084, 0.779, 0.014), (s * 0.284, 0, 0.007), mat="rubber", parent=body)
            pf.box(
                "Rear ski tip",
                (0.082, 0.154, 0.04),
                (s * 0.284, 0.452, 0.065),
                (27, 0, 0),
                mat="frame_mid",
                parent=body,
            )
            if self.action == "push":
                pf.cyl("Push post", 0.026, 0.671, (x, 0.283, 0.506), mat="frame_mid", parent=body)
                pf.cyl("Post cap", 0.022, 0.022, (x, 0.283, 1.124), mat="accent", parent=body)
            else:
                pf.box(
                    "Pull lug",
                    (0.05, 0.093, 0.052),
                    (s * 0.124, 0.306, 0.128),
                    mat="frame_mid",
                    parent=body,
                )
                pf.cyl(
                    "Tow pin", 0.016, 0.069, (s * 0.124, 0.332, 0.129), (0, 90, 0), mat="steel", parent=body
                )
        pf.cyl("Sleeve collar", 0.044, 0.036, (0, 0, 0.345), mat="steel", parent=body)
        pf.cyl("Top plug", 0.032, 0.019, (0, 0, 0.507), mat="grip", parent=body)
        for o in body.children:
            if o.name.startswith("Resistance"):
                o.scale.x = o.scale.y = 1.145

    def motion(self, u):
        a = self.action
        if a == "push":
            from gait import lower_to_reach
            from free_squats import rise

            self.sled.location = (0, -1.231, 0)
            self.trunk((0, -0.213, 0.656 + 0.016 * cos(4 * pi * u)), 40, head=-16)
            feet, tilts = {}, {}
            for k, s in SIDES:
                t = (u + (0.5 if s < 0 else 0)) % 1
                airborne = max(0, (t - 0.51) / 0.49)
                tilt = 11 + 26 * ease(t, 0.17, 0.526) - 26 * ease(t, 0.57, 0.951)
                y = -0.092 + 0.638 * t - 0.638 * ease(t, 0.505, 0.998)
                z = 0.067 + rise(tilt) + 0.108 * sin(pi * airborne)
                feet[k] = Vector((s * 0.128, y, z))
                tilts[k] = tilt
            lower_to_reach(self, feet)
            self.feet(feet, tilts, 0.12, 0.064)
            for i, o in enumerate(self.ticks):
                o.location.y = (0.319 * (i + 2 * u)) % 2.233 - 1.605
        elif a == "pull":
            self.squat(0.533, tilt=21)
            self.sled.location = (0, -2.30 + 1.11 * window(u, 0, 0.806, 0.826, 1), 0)
        else:
            place(self, u)
            if a == "tow":
                d = 0.5 - 0.5 * cos(4 * pi * u)
                self.trunk((0, 0.032 + 0.093 * (1 - d), 0.68 + 0.132 * d), 13 - 19 * d)
                from free_squats import rise

                feet, tilts = {}, {}
                for k, s in SIDES:
                    phase = ((1 - u) + (0.5 if s < 0 else 0)) % 1
                    lift = sin(pi * max(0, 2 * phase - 1))
                    tilt = 19 * window(phase, 0.31, 0.54, 0.57, 0.85)
                    feet[k] = Vector(
                        (
                            s * 0.154,
                            0.348 * (2 * phase - 0.5 - 2 * ease(phase, 0.505, 0.987)) - 0.044,
                            0.067 + rise(tilt) + 0.064 * lift,
                        )
                    )
                    tilts[k] = tilt
                self.feet(feet, tilts, 0.28, 0.081)
                self.sled.location.y = -1.961 + 0.281 * d

    def arms(self, u):
        if self.action not in ("pull", "tow"):
            return arm(self, u)
        for k, s in SIDES:
            t = 0.5 - 0.5 * cos(4 * pi * u + (pi if s < 0 and self.action == "pull" else 0))
            point = self.shoulders() + Vector((s * 0.221, -0.521 + 0.315 * t, -0.122 - 0.099 * t))
            axis = unit(0, 0.26, -1)
            self.attach(k, point, axis, unit(0, -1, -0.046), unit(0.441 * s, 0.89, -0.716))
            grip = self.gear.grips[k].surface
            grip.location = point
            grip.rotation_mode = "QUATERNION"
            grip.rotation_quaternion = Z.rotation_difference(axis)
            end = self.sled.location + Vector((s * 0.124, 0.332, 0.129))
            line(self.ties[k][0], point + axis * 0.073, end)

    def check(self, u, p, ids, patches, pen, contact):
        measure(self, u, p, ids, patches, pen, contact)
        if self.action in ("push", "tow"):
            contact["support foot"] = min(1000 * abs(float(p[ids["foot." + k], 2].min())) for k, _ in SIDES)

    Traverse.configure, Traverse.place, Traverse.arms, Traverse.measure = configure, motion, arms, check


def tire(recipe):
    init, place = Tire.configure, Tire.place

    def configure(self):
        init(self)
        if self.swing:
            self.ankles["R"].y += 0.083
            self.ankles["L"].y -= 0.037
            self.poses = (1, 23, 46)
        else:
            self.poses = (1, 43, 73)

    def motion(self, u):
        if self.swing:
            return place(self, (u + 0.25) % 1)
        place(self, u)
        # Stop tracking at vertical. Pivot about the leading edge while the tyre
        # tips over, then follow the athlete as each foot steps to the next lift.
        self.advance = 0
        if self.angle <= pi / 2:
            return
        q = self.angle
        low, high = 0.46, 0.603
        for _ in range(20):
            mid = (low + high) * 0.5
            angle = track(mid, [(0.275, 0.737), (0.46, 1.286), (0.603, 1.72), (0.772, pi - 0.079)])
            if angle < pi / 2:
                low = mid
            else:
                high = mid
        start = -1.005 - 0.545 * cos(0.119) + 1.09 * cos(0.119) * ease(mid, 0.192, 0.743)
        new_y = start + 0.552 * cos(min(q, pi)) + 0.135 * (sin(min(q, pi)) - 1)
        y = self.tire.location.y
        follow = ease(u, 0.785, 0.994)
        self.tire.location.y = new_y + (y - new_y) * follow
        self.advance = self.tire.location.y - y
        self.rig.location.y += self.advance * ease(u, 0.611, 0.82)
        update()
        for k, s in SIDES:
            phase = ease(u, 0.552 if s > 0 else 0.651, 0.799 if s > 0 else 0.875)
            ankle = self.ankle_targets[k]
            ankle.y += self.advance * phase
            ankle.z += 0.073 * bell_curve(phase)
            bent_leg(self.p, k, ankle, unit(0.601 * s, -1, 0), 0, 0.242)

    Tire.configure, Tire.place = configure, motion

    def metrics(self, p, ids):
        # QA samples the baked transforms after all frames have been keyed.
        # The Python object's last authored angle is no longer frame-specific.
        world = self.tire.matrix_world
        q = atan2(world[2][1], world[1][1]) % (2 * pi)
        center = world.translation
        return {
            "angle": q,
            "center_y": center.y,
            "center_z": center.z,
            "contact_y": center.y - 0.552 * cos(q) - 0.135 * sin(q),
        }

    if recipe.get("flip"):
        Tire.sample_metrics = metrics


def loads(recipe, design):
    import series_props

    config, base, arms = Load.configure, Load.place, Load.arms
    if design["rig"] == "pinch":

        def plain(pf, parent, r=0.14, z=0, t=0.027):
            disc = pf.cyl(
                "Plain disc", r, t - 0.001, (0, 0, z), mat="steel" if z else "plate", segs=48, parent=parent
            )
            for sign in (-1, 1):
                pf.cyl("Bore", 0.023, 0.003, (0, 0, z + sign * t * 0.47), mat="grip", parent=parent)
            return disc

        series_props.plate = plain

    def configure(self):
        config(self)
        if self.action == "neck":
            cloth = next(child for child in self.load.children if child.name.startswith("Folded towel"))
            cloth.scale.x *= 1.43
            # The fold and edge binding move in the plate's own frame.
            for d in (-1, 1):
                self.pf.box(
                    "Fold binding",
                    (0.009, 0.069, 0.019),
                    (0.085 * d, 0, -0.021),
                    mat="accent",
                    parent=self.load,
                    bevel=0.004,
                )
            self.extra_contacts["towel"] = ("head", cloth)
        elif self.action == "roller":
            for d in (-1, 1):
                self.pf.cyl(
                    "Spool flange",
                    0.048,
                    0.006,
                    (0.031 * d, 0, 0),
                    (0, 90, 0),
                    mat="steel",
                    parent=self.load,
                )
            self.pf.cyl("Pin", 0.016, 0.061, (0, 0, 0.017), mat="steel", parent=self.weight)
            self.pf.cyl("Stop", 0.035, 0.008, (0, 0, -0.017), mat="frame_mid", parent=self.weight)
            self.pf.box("Link", (0.023, 0.018, 0.019), (0, 0, 0.054), mat="frame_mid", parent=self.weight)
        elif self.action == "pinch":
            self.extra_contacts["pinch"] = ("hand.L", self.disk)

    def place(self, u):
        if self.action == "bag_row":
            self.trunk((0, 0.152, 0.817), 58, head=-14)
            self.feet(self.ankles, {})
        elif self.action == "pinch":
            self.trunk(
                (0, 0.028 + 0.185 * (1 - u), 0.854 - 0.289 * (1 - u)),
                43 * (1 - u),
                flex=21 * (1 - u),
                head=-11 * (1 - u),
            )
            self.feet(self.ankles, {}, 0.551)
        else:
            base(self, u)

    def load(self, u):
        sh = self.shoulders()
        if self.action == "roller":
            pos = sh + Vector((0, -0.335, -0.213))
            self.load.location = pos
            self.spool.scale.x = self.spool.scale.y = 1 + 0.402 * u
            self.weight.location = pos - Z * (0.934 - 0.825 * u)
            line(self.lead, pos, self.weight.location + Z * 0.061)
            for k, s in SIDES:
                f = rot(24 * sin(6 * pi * u) * s) @ (-Y)
                self.attach(k, pos + 0.192 * s * X, s * X, f, unit(s * 0.271, 0.163, -1))
        elif self.action in ("bag_curl", "bag_row"):
            if self.action == "bag_curl":
                f = rot(-23 - 98 * u) @ (-Z)
                pos = sh + Vector((0, -0.152, -0.19)) + f * 0.288
            else:
                pos = sh + Vector((0, -0.146 + 0.072 * u, -0.506 + 0.274 * u))
                f = unit(0, -0.211, -1)
            self.load.location = pos
            for k, s in SIDES:
                self.attach(
                    k,
                    pos + 0.128 * s * X,
                    (-s if self.action == "bag_curl" else s) * X,
                    f,
                    unit(0.94 * s, 0.255, -1) if self.action == "bag_curl" else unit(0.648 * s, 1, 0.384),
                )
        elif self.action == "pinch":
            center = self.joint("upperarm01", "L") + Vector((0.149, -0.069, -0.646))
            center.z = max(0.142, center.z)
            self.load.location = center
            self.load.rotation_quaternion = rot(90, "Y").to_quaternion()
            self.palm("L", center + Vector((0.047, 0, 0.219)), unit(0.09, 1, 0.07), -Z, -X, True)
            self.loose("R", -1, "sides")
        else:
            arms(self, u)

    Load.configure, Load.place, Load.arms = configure, place, load


def sliding(recipe):
    from variants import patch
    import numpy as np

    place, arms = Sliding.place, Sliding.arms

    def on_back(self, u):
        curl = self.action == "curl"
        angle = 23 + 20 * u if curl else 26 * u
        self.trunk((0, 0, 0), -90 - angle, flex=angle * 0.934, head=-2)
        self.rig.location += Vector((0, 0.508, 0.106)) - self.shoulders()
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            z = 0.601
            limit = sqrt(0.803**2 - (hip.z - z) ** 2 - (hip.x - 0.106 * s) ** 2)
            y = hip.y - limit + (0.327 * u if curl else 0.021)
            ankle = Vector((0.106 * s, y, z))
            self.ankle_targets[k] = ankle
            bent_leg(
                self.p, k, ankle, unit(0.101 * s, -0.201, 1), -58 + (0.0 if not curl else 44 * u), 0.053
            )

    def motion(self, u):
        if self.action in ("bridge", "curl") and self.ball:
            on_back(self, u)
            # Solve horizontal tangency to both heel meshes at a fixed ball radius.
            balls = np.vstack([patch(self, "foot." + k) for k, s in SIDES])
            x, y, z = balls.T
            d = (self.r + 0.002) ** 2 - x * x - (z - self.r) ** 2
            mask = d > 0
            result = (
                float(np.min(y[mask] - np.sqrt(d[mask]))) if mask.any() else self.center("foot").y - 0.076
            )
            self.sphere.location = (0, result, self.r)
            self.sphere.rotation_quaternion = rot(-result * 180 / pi / self.r).to_quaternion()
        else:
            place(self, u)
            if self.action == "tuck" and self.ball:
                for k, s in SIDES:
                    hip = self.joint("upperleg01", k)
                    z = 0.547 - 0.022 * u
                    reach = sqrt(0.804**2 - (hip.z - z) ** 2)
                    ankle = Vector((s * 0.109, hip.y + reach * (1 - 0.508 * u), z))
                    self.ankle_targets[k] = ankle
                    bent_leg(self.p, k, ankle, unit(0.115 * s, -0.122, -1), 146 - 28 * u, 0.039)
                y = self.roll_to_contact(self.center("foot").y)
                self.sphere.location = (0, y, self.r)
                self.sphere.rotation_quaternion = rot(-y * 180 / pi / self.r).to_quaternion()

    def palms(self, u):
        if self.action != "adduct":
            return arms(self, u)
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            center = hip + Vector((s * 0.083, -0.047, 0.132))
            self.palm(k, center, unit(0.912 * s, 0.655, -0.173), unit(0.046 * s, -0.62, -1), -s * X, True)

    Sliding.place, Sliding.arms = motion, palms
