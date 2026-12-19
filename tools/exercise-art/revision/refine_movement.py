"""Reused supports, static holds and floor contact adaptations."""

from math import sin, cos, radians
from mathutils import Vector
from rigging import SIDES
from batch_templates import bent_leg, unit
from bar_power import ease, window
from freebody import rot
from studio import update


def install(ex, recipe, design):
    rig = design["rig"]
    if "range" in recipe:
        design["range"] = recipe["range"]
    if "hands" in recipe:
        design["hands"] = recipe["hands"]
    if rig in ("rack_dips.Dips", "rack_legs.Elevation", "hang"):
        from refine_racks import install

        install(ex, recipe, design)
    if rig == "rack_legs.Elevation":
        from rack_legs import Elevation

        base = Elevation.place

        def tuck(self, u):
            base(self, u)
            self.legs(4 + recipe.get("knee", 134) * u, 8 + 117 * u, 0.066, 16)

        Elevation.place = tuck
    elif rig == "hang":
        from series_weights import Towel

        def place(self, u):
            self.trunk(1, 12 - 3 * u, 1)
            self.align(0, 0.076, self.height_for(0, 0.076, reach=0.482 - 0.001 * u))
            self.legs(3, 7 + 2 * u, 0.106, 12 + 2 * u)

        Towel.place = place
    elif rig in ("high_pull", "hang_clean"):
        return pull(recipe, design)
    elif rig == "bar_special.SpecialSquat":
        from bar_special import SpecialSquat

        old = SpecialSquat.place

        def tall(self, u):
            old(self, u)
            self.rig.location.z += recipe.get("lift", 0.013)
            update()
            for k, s in SIDES:
                bent_leg(self.p, k, self.ankles[k], unit(0.64 * s, -1, 0), 0, 0.35)

        SpecialSquat.place = tall
    elif rig == "copenhagen":
        from series_floor import Copenhagen

        setup = Copenhagen.setup

        def support(self):
            setup(self)
            # Continuous transverse bench end rather than a floating, narrow plate.
            self.bench.scale.x *= 2.64
            pf = self.pf
            pf.box("Through rail", (0.828, 0.064, 0.034), (0.056, -0.657, 0.385), mat="frame_mid")
            for s in (-1, 1):
                x = 0.056 + 0.392 * s
                pf.box("Leg", (0.056, 0.076, 0.33), (x, -0.657, 0.173))
                pf.box("End foot", (0.092, 0.312, 0.042), (x, -0.657, 0.021), mat="grip")

        Copenhagen.setup = support
    elif rig == "book":
        from series_floor import Book

        def arms(self, u):
            left, right = (self.joint("upperarm01", s) for s, _ in SIDES)
            center = (left + right) * 0.5
            for k, sign in SIDES:
                sh = self.joint("upperarm01", k)
                d = unit(-1, 0, 0)
                if sign > 0:
                    a = radians(188 * u)
                    d = unit(-cos(a), -0.014, sin(a))
                toward = Vector((-0.622, center.y, center.z + 0.034 * sign)) - sh
                start = toward.normalized()
                direction = start.lerp(d, ease(u, 0, 0.486)).normalized()
                if sign < 0:
                    direction = unit(-1, 0.093, 0.329 * (1 - u) ** 3 - 0.07 * u)
                axis = unit(0, 0.133, -sign)
                if sign > 0:
                    axis = rot(188 * u, "Y") @ axis
                wrist = sh + direction * (self.p.upper_arm_len + self.p.lower_arm_len - 0.0024)
                self.palm(k, wrist, unit(0, -sign, 0.022), direction, axis, True)

        Book.arms = arms
    elif rig == "rock":
        from series_floor import HollowRock

        base = HollowRock.place

        def rock(self, u):
            base(self, u)
            add = recipe.get("angle", 3.7) * (2 * u - 1)
            center = Vector((0, 0.08, 0.02))
            self.rig.location = center + rot(add) @ (self.rig.location - center)
            self.rig.rotation_quaternion = rot(add).to_quaternion() @ self.rig.rotation_quaternion
            update()
            self.ankle_targets = {s: self.joint("foot", s) for s, _ in SIDES}

        HollowRock.place = rock
    elif rig == "floor_sit.Mat":
        from floor_sit import Mat

        base = Mat.spine

        def spine(self, u):
            base(self, u)
            for bone, deg in zip(
                ("spine03", "spine02", "spine01", "neck01"), recipe.get("bend", [-5, -9, 3, 6])
            ):
                b = self.p.pose[bone]
                b.rotation_quaternion = b.rotation_quaternion @ rot(deg).to_quaternion()
            update()

        Mat.spine = spine
    elif rig == "standing_curl":
        from series_floor import StandingCurl

        base = StandingCurl.place
        setup = StandingCurl.setup

        def prepare(self):
            setup(self)
            for s in (-1, 1):
                self.pf.box("Foot", (0.076, 0.411, 0.042), (s * 0.351, -0.477, 0.021), mat="frame_mid")
                self.pf.cyl("End stop", 0.024, 0.017, (s * 0.365, -0.477, 1.122), (0, 90, 0), mat="steel")

        def flex(self, u):
            base(self, u)
            hip = self.joint("upperleg01", "L")
            a = radians(21 + 107 * u)
            ankle = hip + Vector(
                (0.061, 0.017 + self.p.lower_leg_len * sin(a), -0.39 - self.p.lower_leg_len * cos(a))
            )
            self.ankle_targets["L"] = ankle
            bent_leg(self.p, "L", ankle, unit(0.08, -1, -0.1), 3 + 91 * u)

        StandingCurl.setup, StandingCurl.place = prepare, flex


def pull(recipe, design):
    from series_weights import HighPull, HangClean
    from free_squats import rise

    if design["rig"] == "hang_clean":

        def place(self, u):
            dip = window(u, 0, 0.251, 0.283, 0.532)
            catch = window(u, 0.58, 0.781, 0.846, 0.999)
            self.p.set_pelvis(
                (0, 0.015 + 0.213 * dip + 0.128 * catch, 0.862 - 0.146 * dip - 0.193 * catch),
                pitch_deg=42 * dip + 14 * catch,
            )
            self.p.set_spine(head_pitch_deg=-13 * dip)
            self.put_legs(self.ankles)
            for k, s in SIDES:
                self.p.set_clavicle(k, 12 * window(u, 0.405, 0.529, 0.55, 0.727), 3 * catch)

        HangClean.place = place
        return

    setup = HighPull.setup
    original = HighPull.sample

    def start(self):
        setup(self)
        self.tall += recipe.get("stand", 0.011 if self.sumo else 0.006)
        if not self.sumo:
            # Recompute the toe-pivot transform, then drive the constraint with that transform.
            self.neutral = {k: v.copy() for k, v in self.ankles.items()}
            self.bend = 0
            for anchor in self.anchors.values():
                anchor.rotation_mode = "QUATERNION"

    def sample(self, u):
        if self.sumo:
            return original(self, u)
        self.bend = 21 * ease(u, 0.492, 0.847)
        self.tall = 0.866 + recipe.get("stand", 0.006) + rise(self.bend)
        self.ankles = {
            k: v + Vector((0, -0.058 * sin(radians(self.bend)), rise(self.bend)))
            for k, v in self.neutral.items()
        }
        objects = original(self, u)
        for k, s in SIDES:
            b = self.p.pose["foot." + k]
            hold = b.constraints["Static contact"]
            hold.mute = True
            bent_leg(self.p, k, self.ankles[k], unit(0.16 * s, -1, 0), self.bend, 0.10)
            self.anchors[k].matrix_world = self.p.rig.matrix_world @ b.matrix
            hold.mute = False
            update()
        return objects + list(self.anchors.values())

    HighPull.setup, HighPull.sample = start, sample
