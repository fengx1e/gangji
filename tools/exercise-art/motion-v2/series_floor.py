"""Long holds, constrained stances and mat work."""

from math import cos, radians, sin

from bar_power import window
from batch_templates import bent_leg, unit
from floor_sit import Mat
from free_bridge import Table
from freebody import FreeBody, rot, spread_hand
from lateral_floor import Lateral, tilt_sole
from mathutils import Vector
from push_floor import Press
from rigging import SIDES
from studio import update
from variants import patch


class TableHold(Table):
    def place(self, u):
        # The first window in the table exercise is the lift. Remove the pulses.
        from math import acos, pi

        super().place(0.306 * acos(1 - 2 * min(1, max(0, u))) / pi)


class ShoulderTap(Press):
    def setup(self):
        super().setup()
        self.poses = (1, 23, 68)

    def phases(self, u):
        # With two rising reaches and a quiet two-palm support between them.
        return 0, 0, window(u, 0, 0.20, 0.27, 0.49) - window(u, 0.50, 0.70, 0.77, 1)


class HollowRock(Mat):
    def setup(self):
        super().setup()
        self.balanced = True
        self.poses = (1, 19, 38)
        self.lumbar = True
        self.ground_contacts = ["trunk"]
        self.rock_heights = []
        for i in range(13):
            self.sample(i / 12)
            self.rock_heights.append(0.001 - float(patch(self, "trunk")[:, 2].min()))

    def place(self, u):
        import numpy as np

        super().place(1)
        anchor = Vector((0, 0.08, 0.02))
        r = rot(-6.8 + 14.6 * u)
        self.rig.location = anchor + r @ (self.rig.location - anchor)
        self.rig.rotation_quaternion = r.to_quaternion() @ self.rig.rotation_quaternion
        if len(self.rock_heights) == 13:
            self.rig.location.z += float(
                np.interp(12 * u, range(13), self.rock_heights)
            )
        update()
        self.ankle_targets = {s: self.joint("foot", s) for s, _ in SIDES}

    def arms(self, u):
        super().arms(1 + (-6.8 + 14.6 * u) / 16)

    def measure(self, u, p, ids, patches, pen, contact):
        for a in ("foot", "leg"):
            pen[a + " pair"] = 1000 * patches[a + ".L"].overlap(patches[a + ".R"])


class Copenhagen(Lateral):
    def setup(self):
        self.plank = True
        self.clam = self.inner = self.hold = False
        self.direction = 1
        self.above, self.below = "L", "R"
        self.pad = 0.029
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.place(1)
        h = 0.4716
        self.bench = self.pf.pad(
            "Adductor support", (0.343, 0.216, 0.069), (0.056, -0.657, h - 0.0345)
        )
        self.pf.box("Post", (0.072, 0.10, h - 0.069), (0.117, -0.655, (h - 0.069) / 2))
        self.pf.box("Base", (0.315, 0.265, 0.041), (0.076, -0.655, 0.0205))
        self.extra_contacts = {"inner calf": ("leg.L", self.bench)}

    def place(self, u):
        self.p.set_pelvis((0, 0, 0.48), pitch_deg=-90, roll_deg=-90)
        self.rig.rotation_quaternion = (
            rot(12 * (1 - u)).to_quaternion() @ self.rig.rotation_quaternion
        )
        update()
        self.p.set_spine()
        self.rig.location += Vector((-0.071, 0.426, 0.276)) - self.joint(
            "upperarm01", "R"
        )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            a = (
                Vector((-0.026, -0.779, 0.502))
                if s > 0
                else Vector((-0.131, -0.702, 0.113 + 0.208 * u))
            )
            bent_leg(self.p, side, a, unit(-1, 0, 0.18), -82, 0.025)
            tilt_sole(self, side, rot(-90, "Y"))
            self.ankle_targets[side] = a

    def measure(self, u, p, ids, patches, pen, contact):
        # The pad separates the feet. Check the load-bearing and free sides.
        contact["elbow support"] = 1000 * abs(float(p[ids["fore.R"], 2].min()))
        for r in ("foot", "leg"):
            pen[r + " pair"] = 1000 * patches[r + ".L"].overlap(patches[r + ".R"])
        pen["unloaded foot"] = max(0, 8 - 1000 * float(p[ids["foot.R"], 2].min()))


class Chin(FreeBody):
    def setup(self):
        self.posture = "sides"

    def place(self, u):
        self.p.set_pelvis((0, 0.022, 0.861))
        self.p.set_spine()
        for bone, angle in zip(
            ("neck01", "neck02", "neck03", "head"), (-13, -12, 13, 12), strict=True
        ):
            self.p.pose[bone].rotation_quaternion = rot(angle * u).to_quaternion()
        update()
        self.feet(self.ankles, {})


class Book(FreeBody):
    open_palm = True

    def setup(self):
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.fixed = dict.fromkeys(self.fixed, False)
        self.h = 0.18
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.place(0)
        self.h += 0.003 - float(patch(self, "leg.R")[:, 2].min())
        self.skin_patches = ("leg.L", "leg.R")
        if self.params.get("pillow"):
            pillow = self.pf.pad(
                "Head rest", (0.299, 0.196, 0.23), (-0.084, 0.689, 0.115)
            )
            self.extra_contacts = {"head support": ("head", pillow)}

    def place(self, u):
        # Side-lying with both knees stacked. Rotate the upper spine alone.
        self.p.set_pelvis((0, 0, self.h), pitch_deg=-90, roll_deg=-90)
        self.p.set_spine(
            twist_z_deg=0,
            side_y_deg=-22 * (1 - u),
            head_pitch_deg=8,
            head_yaw_deg=-49 * u,
        )
        for name in ("neck01", "neck02", "neck03", "head"):
            bone = self.p.pose[name]
            bone.rotation_quaternion = (
                bone.rotation_quaternion @ rot(9.25 * (1 - u), "Z").to_quaternion()
            )
        for i in range(1, 6):
            p = self.p.pose["spine0" + str(i)]
            p.rotation_quaternion = (
                p.rotation_quaternion @ rot(15 * u, "Y").to_quaternion()
            )
        update()
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = hip + Vector((-0.417, -0.39, 0.015 - 0.061 * s))
            bent_leg(self.p, side, a, unit(-1, 0.1, 0.035 * s), -78, 0)
            tilt_sole(self, side, rot(-90, "Y"))
            self.ankle_targets[side] = a

    def arms(self, u):
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            angle = radians(223 * u - 21) if s > 0 else 0
            direction = unit(-cos(angle), 0.12 * (1 - u), sin(angle))
            if s < 0:
                target = Vector(
                    (-0.507 - 0.135 * u, 0.405 + 0.022 * u, 0.041 + 0.19 * (1 - u) ** 3)
                )
                self.palm(
                    side, target, unit(0, 1, 0.043), unit(-1, 0, 0), unit(0, 0, 1), True
                )
            else:
                f = min(1, u * 4)
                self.palm(
                    side,
                    sh + direction * 0.469,
                    unit(0, -1, 0.1),
                    unit(-1, 0, -0.04).lerp(direction, f),
                    unit(0, 0, -1).lerp(unit(-sin(angle), 0, -cos(angle)), f),
                    True,
                )


def adapt(scene, pose, body, ex, design):
    # Only the pose generator is inherited. The cues, weights, active side
    # and time curve always come from the exercise being rendered.
    from bar_land import Landmine
    from bar_legs import BarSquat
    from bar_special import SpecialSquat
    from bench_hold import Dip
    from dynamic_press import Inverted
    from floor_balance import Quad
    from free_bridge import Bridge
    from free_legs import HingeBody, StrideBody
    from mat_work import Pivots
    from rack_dips import Dips
    from rack_legs import Elevation
    from rear_frame import Extension

    known = (
        Landmine,
        BarSquat,
        SpecialSquat,
        Dip,
        Inverted,
        Quad,
        Mat,
        Bridge,
        HingeBody,
        StrideBody,
        Lateral,
        Pivots,
        Dips,
        Elevation,
        Extension,
    )
    constructors = {f"{c.__module__}.{c.__name__}": c for c in known}
    constructor = constructors[design["rig"]]
    if design.get("source_motion"):
        from dataclasses import replace

        rig_motion = design["source_motion"]
        ex = replace(ex, motion=rig_motion)
    actor = constructor(scene, pose, body, ex)
    if "hands" in design:
        actor.posture = design["hands"]
    return actor


def create(scene, pose, body, ex, design):
    return {
        "squat": StaticSquat,
        "standing_curl": StandingCurl,
        "taps": ShoulderTap,
        "table_hold": TableHold,
        "rock": HollowRock,
        "copenhagen": Copenhagen,
        "chin": Chin,
        "book": Book,
    }[design["rig"]](scene, pose, body, ex)


class StaticSquat(FreeBody):
    def setup(self):
        self.depth = self.params["drop"]
        self.posture = "forward"
        self.wide = self.params.get("stance") == "wide"

    def place(self, u):
        self.p.set_pelvis(
            (0, 0.031 + (0.196 if self.wide else 0.269) * u, 0.856 - self.depth * u),
            pitch_deg=(26 if self.wide else 30) * u,
        )
        self.p.set_spine(head_pitch_deg=-17 * u)
        self.feet(
            self.ankles, {}, 0.54 if self.wide else 0.32, 0.34 if self.wide else 0.21
        )


class StandingCurl(FreeBody):
    def setup(self):
        self.fixed["L"] = False
        self.foot_floor["L"] = None
        self.ankles["R"].x = -0.094
        self.bar = self.pf.cyl(
            "Brace", 0.014, 0.73, (0, -0.477, 1.122), (0, 90, 0), mat="grip"
        )
        for sign in (-1, 1):
            self.pf.box("Upright", (0.04, 0.05, 1.14), (0.351 * sign, -0.477, 0.57))
        self.extra_contacts = {
            "support." + s: ("hand." + s, self.bar) for s, _ in SIDES
        }
        from hand_grip import apply_anatomical_grip

        for side, _ in SIDES:
            apply_anatomical_grip(self.rig, side, 0.018, style="pulldown")

    def place(self, u):
        self.p.set_pelvis((-0.076, 0.018, 0.858), pitch_deg=5)
        self.p.set_spine(head_pitch_deg=-4)
        hip = self.joint("upperleg01", "L")
        a = radians(23 + 96 * u)
        self.ankle_targets = {
            "L": hip
            + Vector(
                (
                    0.061,
                    0.017 + self.p.lower_leg_len * sin(a),
                    -0.39 - self.p.lower_leg_len * cos(a),
                )
            )
        }
        bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.08, -1, -0.1), 3 + 83 * u)
        bent_leg(self.p, "R", self.ankles["R"], unit(-0.08, -1, 0), 0)
        update()

    def arms(self, u):
        from assemblies import THICKNESS
        from hand_grip import _palm_frame_in_wrist_local
        from rigging import palm_rotation, solve

        for side, s in SIDES:
            rot = palm_rotation(self.rig, side, unit(s, 0, 0), unit(0, -1, -0.15), s)
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            wrist = Vector((0.231 * s - 0.043, -0.477, 1.122)) - rot @ (
                c + 0.004 * v + (0.018 + THICKNESS) * w
            )
            solve(self.p, side, wrist, rot, unit(s * 0.4, 0.51, -1))
