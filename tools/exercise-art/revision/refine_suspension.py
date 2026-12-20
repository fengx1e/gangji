"""Suspension equipment, wrist orientation, supported stance and hand paths."""

from math import cos, radians, sin, sqrt, pi

from series_sling import (
    Assisted,
    Lean,
    MatWork,
    Rings,
    SIDES,
    Sling,
    Stretch,
    Vector,
    Z,
    bell_curve,
    bent_leg,
    ease,
    palm_rotation,
    rot,
    unit,
    update,
)


def install(ex, recipe, design):
    configure = Sling.configure
    init_lean = Lean.initialize
    place_lean = Lean.place

    def mounted(self):
        configure(self)
        y, height = self.pin_y, self.height
        # A short bolted ceiling bracket, separation matched to the two anchors.
        w = self.spread * 2 + 0.18
        self.pf.box(
            "Ceiling plate",
            (w + 0.042, 0.115, 0.018),
            (self.pin_x, y, height + 0.084),
            mat="frame_mid",
            bevel=0.004,
        )
        for s in (-1, 1):
            x = self.pin_x + s * w * 0.476
            self.pf.box("Anchor ear", (0.032, 0.077, 0.096), (x, y, height + 0.035), mat="frame_mid")
            for dy in (-0.036, 0.036):
                self.pf.cyl(
                    "Fixing", 0.011, 0.011, (x - s * 0.048, y + dy, height + 0.071), mat="steel", segs=6
                )
        for k, pin in self.starts.items():
            self.pf.cyl("Anchor pin", 0.013, 0.069, pin, (90, 0, 0), mat="accent", segs=12)

    def initialize(self):
        init_lean(self)
        if self.action == "inverted":
            self.initial = -77
            self.pin_y = 1.085 if self.rings else 0.719
            self.spread = 0.206 if self.rings else 0.375
            self.height = 1.98 if self.rings else 1.727
            if self.rings:
                # Both heels on a single, transverse padded bench.
                pf = self.pf
                pad = pf.pad("Heel bench", (0.878, 0.282, 0.064), (0, -0.035, 0.376))
                pf.box("Bench spine", (0.768, 0.09, 0.068), (0, -0.035, 0.311), mat="frame_mid")
                for k, s in SIDES:
                    pf.box("Bench end", (0.061, 0.064, 0.276), (0.317 * s, -0.035, 0.15), mat="frame_mid")
                    pf.box("Bench shoe", (0.091, 0.365, 0.047), (0.317 * s, -0.035, 0.024), mat="grip")
                    self.extra_contacts["heel." + k] = ("foot." + k, pad)
                    self.ankles[k].z += 0.408
                    self.foot_floor[k] = 0.408
        elif self.action == "row":
            self.initial = -43 if self.one else -50
        elif self.action == "open":
            self.initial = -31
        elif self.action == "supine":
            self.initial = -58
        elif self.push:
            self.initial = 36

    def place(self, u):
        place_lean(self, u)
        if self.action == "inverted" and self.rings:
            self.rig.location.z += 0.408
            update()
            self.feet(self.ankles, {}, 0.121, 0.117)

    Sling.configure = mounted
    Lean.initialize = initialize
    Lean.place = place
    install_rings(recipe)
    install_assisted(recipe)
    install_mat()
    install_stretch()


def install_rings(recipe):
    old_place, old_arms = Rings.place, Rings.arms
    setup = Rings.initialize

    def initialize(self):
        setup(self)
        if self.action == "muscle" and recipe.get("hang"):
            self.height -= recipe["hang"]
            self.ring_h -= recipe["hang"]

    Rings.initialize = initialize

    def grasp(self, k, s, u):
        if self.action == "muscle":
            angle = self.hand_angle
            # False grip with the wrist rolled in over the rim during the pull.
            axis = unit(0.722 * s, cos(radians(angle)), 0)
            f = rot(-angle - 31 * (1 - ease(u, 0.29, 0.652))) @ (-Z)
            return Vector((s * 0.287, 0, self.ring_h)), axis, f
        sign = 1 if self.action == "hang" else -1
        return (
            Vector((s * 0.282, 0, self.ring_h)),
            unit(0.366 * s, -sign, 0),
            unit(0.063 * s, -0.067, sign),
        )

    def place(self, u):
        muscle = self.action == "muscle" and recipe.get("hang")
        if self.action not in ("hold", "hang") and not muscle:
            return old_place(self, u)
        old_place(self, 1 if self.action == "hold" else u)
        k = "L"
        point, axis, f = grasp(self, k, 1, u)
        wrist = point - palm_rotation(self.rig, k, axis, f, 1) @ self.grip_offsets[k]
        sh = self.joint("upperarm01", k)
        length = self.p.upper_arm_len + self.p.lower_arm_len - 0.0025 - 0.00065 * u
        dz = sqrt(length * length - (wrist.x - sh.x) ** 2 - (wrist.y - sh.y) ** 2)
        delta = wrist.z + (-dz if self.action == "hang" or (muscle and u < 0.5) else dz) - sh.z
        if muscle:
            # Only the ends of the motion need full extension. Preserve the
            # measured ring turnover and the false grip in between.
            delta = min(0, delta) * (1 - ease(u, 0, 0.175)) if u < 0.5 else max(0, delta) * ease(u, 0.83, 1)
        self.rig.location.z += delta
        for v in self.ankle_targets.values():
            v.z += delta
        update()

    def arms(self, u):
        if self.action not in ("hold", "hang", "muscle"):
            return old_arms(self, u)
        for k, s in SIDES:
            self.latch(k, *grasp(self, k, s, u), unit(s * 0.66, 1, 0.05))

    Rings.place, Rings.arms = place, arms


def install_mat():
    phase, on_hand, back = MatWork.phases, MatWork.on_hand, MatWork.back
    burpee = MatWork.burpee

    def phases(self, u):
        d, t, f, s = phase(self, u)
        if self.action == "ring_plank":
            d = -0.067 + 0.001 * u
        return d, t, f, s

    def hand(self, k, s, u):
        return on_hand(self, k, s, 0 if self.action == "ring_plank" else u)

    def raise_hips(self, u):
        if self.action != "bridge":
            return back(self, u)
        pitch = -90 - 53 * u
        self.trunk((0, 0, 0), pitch, flex=51 * u, head=-2)
        self.rig.location += Vector((0, 0.507, 0.106)) - self.shoulders()
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            target = Vector((s * 0.119, -0.456, self.level))
            self.ankle_targets[k] = target
            bent_leg(self.p, k, target, unit(s * 0.083, -0.162, 1), -60 + 12 * u, 0.056)

    def land(self, d):
        burpee(self, d)
        if self.flow:
            foot = self.ankle_targets["L"]
            foot.x += 0.079 * self.flow
            pole = unit(0.24, -1 + 0.847 * self.flow, -0.14 - 0.86 * self.flow)
            bent_leg(self.p, "L", foot, pole, 77 * self.flow + 13 * self.lift, 0.067)

    MatWork.phases, MatWork.on_hand, MatWork.back, MatWork.burpee = phases, hand, raise_hips, land


def straight(self, k, s, aim):
    """Match the actual hand offset rather than a fixed shoulder-to-grip distance."""
    axis = unit(0, -aim.z, aim.y)
    sh = self.joint("upperarm01", k)
    shift = palm_rotation(self.rig, k, axis, aim, s) @ self.grip_offsets[k]
    end = sh + aim * (self.p.upper_arm_len + self.p.lower_arm_len - 0.004) + shift
    self.latch(k, end, axis, aim, unit(s * 0.507, 0.618, -1))


def split(self, d):
    self.trunk((0, 0.016 + 0.326 * d, 0.852 - 0.405 * d), 9 * d, head=-3 * d)
    self.feet({"L": self.ankles["L"], "R": Vector((-0.132, 0.724, 0.186))}, {"R": 69}, 0.108)


def install_assisted(recipe):
    original, old_arms, init = Assisted.place, Assisted.arms, Assisted.initialize
    config = Assisted.configure

    def initialize(self):
        init(self)
        if self.action == "rotate_core":
            self.one = True
            self.pin_x, self.pin_y = 1.11, -0.68
        if self.action in ("pistol", "single", "row_squat"):
            self.pin_y = -1.433

    def configure(self):
        config(self)
        if self.action == "rotate_core":
            handle = self.gear.grips["L"].surface
            handle.scale.z *= 1.55
            for part in self.handles["L"].children:
                if part.name.startswith(("Sling", "End plug")):
                    part.location.x *= 1.54
                    if part.name.startswith("Sling end"):
                        part.scale.z *= 1.317
                        part.rotation_mode = "QUATERNION"
                        part.rotation_quaternion = Vector(
                            (-0.120 if part.location.x > 0 else 0.120, 0, 0.096)
                        ).to_track_quat("Z", "Y")
            self.grip("R", handle, self.handles["L"])

    def place(self, u):
        a = self.action
        self.motion = u
        if a in ("hinge", "plane"):
            y = 0.018 + (0.178 if a == "hinge" else 0.111) * u
            h = 0.844 - (0.026 if a == "hinge" else 0.012) * u
            self.trunk((0, y, h), 68 * u, head=-13 * u)
            feet = dict(self.ankles)
            if a == "plane":
                feet["R"] = self.joint("upperleg01", "R") + rot(22 + 54 * u) @ (-Z) * 0.777
            self.feet(feet, {"R": 20 + 56 * u} if a == "plane" else {})
        elif a in ("pistol", "single"):
            d = u * (0.817 if a == "single" else 1)
            self.trunk((0.037, 0.089 + 0.208 * d, 0.845 - 0.486 * d), -7 + 18 * d, head=-4 * d)
            hip = self.joint("upperleg01", "R")
            ankle = hip + rot(-31 - 50 * d) @ unit(-0.035, 0, -1) * 0.797
            self.feet({"L": self.ankles["L"], "R": ankle}, {"R": -24 - 42 * d}, 0.192)
        elif a == "row_squat":
            d = 1 - ease(u, 0, 0.618)
            self.trunk((0, 0.092 + 0.205 * d, 0.846 - 0.394 * d), -9 + 4 * d, head=-5 * d)
            self.feet(self.ankles, {}, 0.39, 0.196)
        elif a == "cross":
            self.trunk((0.021, 0.061 + 0.145 * u, 0.839 - 0.339 * u), 19 * u, head=-6 * u)
            foot = Vector(
                (
                    -0.148 + 0.517 * ease(u, 0.28, 1),
                    -0.099 + 0.710 * ease(u, 0, 0.914),
                    0.322 - 0.108 * u - 0.046 * bell_curve(u),
                )
            )
            self.feet({"L": self.ankles["L"], "R": foot}, {"R": 11 + 54 * u}, 0.19)
        elif a == "reverse_step":
            step, down = ease(u, 0, 0.473), ease(u, 0.394, 0.986)
            self.trunk(
                (0, 0.016 + 0.31 * step, 0.851 - 0.103 * step - 0.308 * down), 10 * down, head=-6 * down
            )
            foot = self.ankles["R"].lerp(Vector((-0.132, 0.724, 0.186)), step)
            foot.z += 0.094 * bell_curve(step)
            self.feet({"L": self.ankles["L"], "R": foot}, {"R": 69 * step}, 0.12)
        elif a == "rotate_core":
            extend = ease(u, 0, 0.441)
            twist = ease(u, 0.413, 1)
            self.trunk(
                (
                    -0.032 - recipe.get("offset", 0.128) * (extend - twist),
                    0.037,
                    0.836 - recipe.get("sink", 0.035) * (extend - twist),
                ),
                roll=-3 - recipe.get("lean", 11) * (extend - twist),
                yaw=11 * twist,
                twist=recipe.get("sweep", 36) * twist,
            )
            self.feet(self.ankles, {})
        else:
            return original(self, u)

    def arms(self, u):
        a = self.action
        if a == "rotate_core":
            extend = ease(u, 0, 0.441)
            lateral = self.joint("upperarm01", "L") - self.joint("upperarm01", "R")
            lateral.z = 0
            lateral.normalize()
            aim = lateral.cross(Z)
            center = (
                self.shoulders()
                + aim * (0.325 + recipe.get("reach", 0.162) * extend)
                - Z * (0.078 - 0.032 * extend)
            )
            for k, s in SIDES:
                self.attach(
                    k,
                    center + lateral * (s * 0.051),
                    lateral * s,
                    aim,
                    lateral * (1.235 * s) - aim * 0.21 - Z * 0.654,
                )
            self.strap("L", center, lateral)
        elif a in ("pistol", "single", "row_squat", "hinge", "plane"):
            for k, s in SIDES:
                if a in ("hinge", "plane"):
                    straight(self, k, s, unit(s * 0.021, -1, -0.534 + 0.614 * u))
                elif a == "row_squat" and u > 0.618:
                    d = ease(u, 0.618, 1)
                    aim = unit(0.015 * s, -1, -0.114 - 0.421 * d)
                    self.latch(
                        k,
                        self.joint("upperarm01", k) + aim * (0.548 - 0.288 * d),
                        unit(0, -aim.z, aim.y),
                        aim,
                        unit(s * 0.5, 0.6, -1),
                    )
                else:
                    d = 1 - ease(u, 0, 0.618) if a == "row_squat" else u
                    straight(self, k, s, unit(0.015 * s, -1, -0.114 + 0.837 * d))
        else:
            old_arms(self, u)

    Assisted.place, Assisted.arms = place, arms
    Assisted.configure, Assisted.initialize = configure, initialize


def install_stretch():
    orig = Stretch.place

    def place(self, u):
        a = self.action
        if a == "chest":
            self.trunk((0, 0.037 - 0.109 * u, 0.766 - 0.027 * u), 5 + 7 * u, head=-5, forward=-7 * u)
            self.feet(
                {"L": Vector((0.14, -0.321, 0.067)), "R": Vector((-0.14, 0.308, 0.136))}, {"R": 25}, 0.092
            )
        elif a == "sprint":
            self.trunk((0, 0.31 * (1 - u), 0.467 + 0.377 * u), 28 - 15 * u, head=-10)
            foot = Vector((-0.132, 0.724 - 1.04 * u, 0.186 + 0.279 * u + 0.026 * sin(pi * u)))
            self.feet({"L": self.ankles["L"], "R": foot}, {"R": 69 - 61 * u}, 0.132)
        elif a == "hinge":
            y = 0.018 + 0.145 * u
            h = 0.071 + sqrt(0.797**2 - (y + 0.29) ** 2)
            self.trunk((0, y, h), 13 + 45 * u, head=-9 * u)
            self.feet(
                {"L": Vector((0.128, -0.294, 0.075)), "R": Vector((-0.128, 0.176, 0.067))}, {"L": -28}, 0.12
            )
        else:
            orig(self, u)

    Stretch.place = place
