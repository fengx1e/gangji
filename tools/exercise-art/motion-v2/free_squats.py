"""Squat variations with trunk, calf and balance supports."""

from math import cos, pi, radians, sin

import numpy as np
from bar_power import window
from batch_templates import bent_leg, ramp, unit
from freebody import FreeBody, rot
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera
from variants import patch


def squat(ex):
    if ex.params.get("support") == "wall_back":
        return Wall
    if ex.params.get("lower_variant") == "sissy":
        return CalfPad
    if "脚尖" in ex.steps[0] and "抓" in ex.steps[0]:
        return Toes
    if ex.params.get("stance") == "single_leg":
        return OneLeg
    return FloorSquat


def hold(start, end):
    return tuple(ramp(min(i / start, (89 - i) / (89 - end))) for i in range(90))


def rise(angle):
    return 0.167 * sin(radians(angle)) - 0.055 * (1 - cos(radians(angle)))


class Folded(FreeBody):
    def arms(self, u):
        if self.posture != "fold":
            return super().arms(u)
        center = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        basis = self.rig.matrix_world.to_3x3().normalized()
        for side, s in SIDES:
            self.palm(
                side,
                center
                + basis @ Vector((-0.028 * s, -0.183 + 0.04 * s, -0.037 + 0.054 * s)),
                basis @ unit(0.95 * s, -0.95, -1),
                basis @ unit(-s, 0.039, 0.266),
                basis @ unit(0, 1, 0),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        for side, other in (("L", "R"), ("R", "L")):
            pen["crossed hands / forearm." + side] = 1000 * patches[
                "hand." + side
            ].overlap(patches["fore." + other])
        pen["crossed arms"] = 1000 * patches["fore.L"].overlap(patches["fore.R"])
        pen["crossed hands"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])


class FloorSquat(Folded):
    def setup(self):
        self.pulses = self.params["cycle"] == "pulse"
        self.pause = self.params["cycle"] == "paused"
        self.raise_up = any("抬起脚跟" in t for t in self.ex.steps)
        self.posture = "fold" if self.raise_up else "forward"
        if self.pause:
            self.balanced = hold(15, 75)
            self.poses = (1, 9, 34)
        if self.pulses:
            self.balanced = "circuit"
            self.poses = (1, 12, 24)
        if self.raise_up:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.balanced = "circuit"
            self.poses = (1, 29, 70)

    def place(self, u):
        a = 0
        if self.raise_up:
            a = 33 * window(u, 0.608, 0.775, 0.812, 0.988)
            u = window(u, 0, 0.302, 0.341, 0.616)
        if self.pulses:
            u = (
                window(u, 0, 0.246, 0.737, 0.998)
                - 0.18 * sin(pi * 3 * max(0, min(1, (u - 0.246) / 0.491))) ** 2
            )
        lift = rise(a)
        self.p.set_pelvis(
            (
                0,
                0.032 + 0.181 * u - 0.055 * sin(radians(a)),
                0.86 - (0.432 if self.pause else 0.383) * u + lift,
            ),
            pitch_deg=21 * u,
        )
        self.p.set_spine(head_pitch_deg=-13 * u)
        feet = {
            k: v + Vector((0, -0.069 * sin(radians(a)), lift))
            for k, v in self.ankles.items()
        }
        self.feet(feet, dict.fromkeys(feet, a), 0.426, 0.258)


class Wall(FreeBody):
    def setup(self):
        self.posture = "forward"
        self.balanced = hold(19, 69)
        self.poses = (1, 11, 38)
        for a in self.ankles.values():
            a.y = -0.394
        self.place(1)
        self.arms(1)
        y = max(float(patch(self, j)[:, 1].max()) for j in ("trunk", "leg.L", "head"))
        self.wall = self.pf.box(
            "Wall", (0.90, 0.054, 1.75), (0, y + 0.028, 0.875), mat="frame"
        )
        self.extra_contacts = {"back / wall": ("trunk", self.wall)}

    def place(self, u):
        self.p.set_pelvis((0, 0.047, 0.753 - 0.268 * u))
        self.feet(self.ankles, {}, 0.071, 0.041)

    def camera(self, scene):
        frame_camera(scene, (5.44, -1.45, 0.792), (0, -0.151, 0.86), 4.21, 67)


class OneLeg(FreeBody):
    def setup(self):
        self.shrimp = self.params["lower_variant"] == "shrimp"
        self.pole = self.params["support"] == "assisted_hand"
        self.fixed["R"] = False
        self.foot_floor["R"] = None
        self.ankles["L"] = Vector((0.085, -0.036, 0.070))
        self.posture = "forward"
        if self.pole:
            from assemblies import RADIUS, THICKNESS, Grip
            from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
            from rigging import wrist_goal

            self.handle = self.pf.empty("Balance station", (-0.394, -0.325, 0))
            stick = self.pf.cyl(
                "Upright grip",
                RADIUS,
                1.62,
                (0, 0, 0.81),
                mat="grip",
                parent=self.handle,
            )
            self.pf.cyl(
                "Post foot",
                0.108,
                0.033,
                (0, 0, 0.0165),
                mat="frame",
                parent=self.handle,
            )
            goal = self.pf.empty("Support point", (0, 0, 0.944), parent=self.handle)
            self.gear.grips["R"] = Grip(goal, stick, self.handle)
            apply_anatomical_grip(self.rig, "R", RADIUS, style="pulldown")
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, "R")
            self.offsets = {"R": c + v * 0.004 + w * (RADIUS + THICKNESS)}
            self.goals["R"] = wrist_goal(self.p, self.pf, "R", goal)

    def place(self, u):
        p = self.p
        p.set_pelvis(
            (
                0.041,
                0.025 + (0.182 if self.shrimp else 0.144) * u,
                0.862 - (0.427 if self.shrimp else 0.55) * u,
            ),
            pitch_deg=(20 if self.shrimp else 16) * u,
        )
        p.set_spine(flex_x_deg=(12 if self.shrimp else 22) * u, head_pitch_deg=-15 * u)
        bent_leg(p, "L", self.ankles["L"], unit(0.155, -1, 0), 0, 0.101)
        h = self.joint("upperleg01", "R")
        if self.shrimp:
            angle = radians(18 + 4 * u)
            end = radians(125 - 13 * u)
            a = (
                h
                + Vector((0, sin(angle), -cos(angle))) * p.upper_leg_len
                + Vector((0, sin(end), -cos(end))) * p.lower_leg_len
            )
            bent_leg(p, "R", a, unit(0, -0.72, -1), 114 - 12 * u, 0.05)
        else:
            a = h + unit(-0.091, -1, -0.62 + 0.54 * u) * 0.806
            bent_leg(p, "R", a, unit(-0.055, -0.17, 1), -32 - 31 * u)
        self.ankle_targets = {"R": a}

    def arms(self, u):
        self.loose("L", 1, "forward")
        if self.pole:
            from bar_motion import BarRig

            BarRig.reach(
                self, "R", unit(0, 0, -1), unit(-0.7, -1, 0), unit(-1.5, 0.165, -1)
            )
        else:
            self.loose("R", -1, "forward")

    def measure(self, u, p, ids, patches, pen, contact):
        if self.shrimp and u > 0.999:
            contact["free knee / floor"] = float(abs(p[ids["leg.R"], 2].min())) * 1000

    def camera(self, scene):
        frame_camera(
            scene,
            (-5.5, -1.41, 0.91)
            if self.shrimp
            else (4.28, -4.45, 0.99)
            if self.pole
            else (5.3, -1.96, 0.757),
            (0, 0.11 if self.shrimp else -0.20, 0.83),
            4.27,
            66,
        )


class CalfPad(Folded):
    def setup(self):
        self.posture = "fold"
        self.width = 0.126
        self.h = 0.05
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, self.h)
        self.ankles = {k: Vector((s * self.width, 0, 0.067 + self.h)) for k, s in SIDES}
        self.place(0)
        leg = patch(self, "leg.L")
        calf = leg[(leg[:, 2] > 0.25) & (leg[:, 2] < 0.425)]
        back = float(calf[:, 1].max())
        front = float(leg[(leg[:, 2] > 0.132) & (leg[:, 2] < 0.227), 1].min())
        self.pf.box("Footplate", (0.562, 0.576, 0.044), (0, -0.017, 0.028))
        for side, s in SIDES:
            self.pf.box("Rear foot", (0.056, 1.06, 0.05), (s * 0.24, 0.215, 0.025))
        self.pf.box("Shin support", (0.091, 0.083, 0.34), (0, back + 0.108, 0.20))
        self.pad = self.pf.pad(
            "Calf support", (0.474, 0.092, 0.175), (0, back + 0.046, 0.3375)
        )
        self.pf.box("Roller link", (0.045, 0.047, 0.141), (0, front - 0.05, 0.11))
        self.roller = self.pf.cyl(
            "Shin roller",
            0.048,
            0.472,
            (0, front - 0.0495, 0.181),
            (0, 90, 0),
            mat="pad",
        )
        self.extra_contacts = {"calf." + k: ("leg." + k, self.pad) for k, s in SIDES}
        self.extra_contacts.update(
            {"shin." + k: ("leg." + k, self.roller) for k, s in SIDES}
        )

    def place(self, u):
        a = 6 + 73 * u
        elevation = 11 * u
        lift = rise(elevation)
        r = self.p.upper_leg_len
        knee = Vector(
            (0, -0.036, self.ankles["L"].z + self.p.lower_leg_len - 0.00155 + lift)
        )
        pos = knee + rot(-a) @ Vector((0, 0.0494, r - 0.0036))
        self.p.set_pelvis(pos, pitch_deg=-a)
        self.p.set_spine(head_pitch_deg=8 * u)
        self.feet(
            {k: v + Vector((0, -0.004 * u, lift)) for k, v in self.ankles.items()},
            dict.fromkeys(self.ankles, elevation),
            0.032,
            0.028,
        )

    def camera(self, scene):
        frame_camera(scene, (5.74, -1.38, 1.03), (0, 0.303, 0.856), 4.48, 67)


class Toes(FreeBody):
    skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")
    open_palm = True

    def setup(self):
        from hand_grip import CLOSED_GRIP_ANGLES_L, apply_anatomical_grip

        for side, s in SIDES:
            apply_anatomical_grip(
                self.rig,
                side,
                angles_override={
                    b: tuple(
                        v * (0.72 if b.startswith("finger1") else 0.53) for v in angles
                    )
                    for b, angles in CLOSED_GRIP_ANGLES_L.items()
                },
            )
            self.ankles[side] = Vector((0.192 * s, -0.029, 0.067))

    def place(self, u):
        self.p.set_pelvis(
            (
                0,
                0.252 - 0.037 * u,
                0.864 - 0.514 * u - 0.019 * sin(pi * u) - 0.002 * (1 - u),
            ),
            pitch_deg=70 - 56 * u,
        )
        self.p.set_spine(
            flex_x_deg=64 - 14 * u - 2 * sin(pi * u), head_pitch_deg=-25 - 21 * u
        )
        self.feet(self.ankles, {}, 0.727, 0.32)

    def arms(self, u):
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=20 * (1 - u), forward_deg=7 * (1 - u))
            self.palm(
                side,
                (s * 0.2446, -0.1954, 0.1359),
                unit((0.33 + 0.611 * u * u) * s, -1, 0),
                unit(0.108 * s, -0.3076, -1),
                unit(-0.0744 * s, 1, 0),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        for side, s in SIDES:
            for part in ("upper.", "fore."):
                pen[part + " / knee." + side] = 1000 * patches[part + side].overlap(
                    patches["leg." + side]
                )
            if u > 0.999:
                elbow = np.array(self.joint("lowerarm01", side))
                zone = p[ids["upper." + side]]
                zone = zone[np.linalg.norm(zone - elbow, axis=1) < 0.086]
                contact["elbow guide." + side] = 1000 * min(
                    patches["leg." + side].bvh.find_nearest(v)[3] for v in zone
                )
            # A palm-to-toe distance alone accepts fingertips hovering above
            # the toes. Check opposition on the evaluated skin throughout the rep.
            hand = p[ids["hand." + side]]
            foot_tree = patches["foot." + side].bvh
            for digit, label in enumerate(("thumb", "index", "middle"), start=1):
                tip = (
                    self.rig.matrix_world @ self.p.pose[f"finger{digit}-3." + side].tail
                )
                area = hand[np.linalg.norm(hand - np.array(tip), axis=1) < 0.014]
                contact["toe " + label + "." + side] = 1000 * min(
                    (foot_tree.find_nearest(v)[3] for v in area), default=1.0
                )
            foot = p[ids["foot." + side]]
            toes = foot[foot[:, 1] < -0.145]
            pen["foot / hand." + side] = 1000 * patches["hand." + side].overlap(
                patches["foot." + side]
            )
            contact["toe grip." + side] = 1000 * min(
                patches["hand." + side].bvh.find_nearest(v)[3] for v in toes[::12]
            )

    def camera(self, scene):
        frame_camera(scene, (3.26, -4.89, 0.62), (0, -0.065, 0.452), 2.58, 68)
