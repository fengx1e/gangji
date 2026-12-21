"""Elbow-axis machines. Forearm length, stop position and roller from the rig."""

from math import radians

import numpy as np
from bar_power import window
from batch_templates import unit
from freebody import rot
from lever_frame import Station, frame_station, grip_center
from mathutils import Vector
from rigging import SIDES, palm_rotation, solve
from studio import update
from variants import patch


class Elbow(Station):
    def configure(self):
        self.extension = self.ex.motion == "三头伸展"
        self.preacher = (
            self.params.get("upper_variant") == "preacher"
            or self.params.get("arm_setup") == "preacher"
        )
        self.slant = 53 if self.extension else 61 if self.preacher else 46
        self.start = 123 if self.extension else 13
        self.range = -111 if self.extension else 114
        self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
        self.poses = (1, 13, 38)
        self.upper = rot(-self.slant) @ unit(0, 0, -1)
        self.normal = rot(-self.slant) @ unit(0, 1, 0)
        self.joints = {}

    def place(self, u):
        self.sit(u, 7 if self.preacher else 0, -1, 3)

    def line(self, s):
        return (
            self.upper + Vector((s * (0.289 if self.slant == 46 else 0.21), 0, 0))
        ).normalized()

    def path(self, side, s, u):
        shoulder = self.joint("upperarm01", side)
        fore = rot(-self.start - u * self.range) @ self.upper
        wrist = (
            shoulder + self.p.upper_arm_len * self.line(s) + self.p.lower_arm_len * fore
        )
        axis = unit(s if self.extension else -s, 0, 0)
        turn = palm_rotation(self.rig, side, axis, fore, s)
        return grip_center(self.rig, side, wrist, turn), axis, turn, self.line(s)

    def construct(self):
        skin = self.cushion()
        pf = self.pf
        if not self.preacher:
            self.rest(skin=skin, z=0.817, length=0.334)
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            elbow = sh + self.line(s) * self.p.upper_arm_len
            self.joints[side] = elbow
            x = 0.408 * s
            pivot = Vector((x, elbow.y, elbow.z))
            r = self.rocker(side, pivot, radians(-self.range))
            self.hub(pivot)
            pf.box(
                "Pivot stand",
                (0.075, 0.079, elbow.z),
                (s * 0.477, elbow.y, 0.5 * elbow.z),
            )
            pf.box("Outer rail", (0.073, 0.865, 0.051), (s * 0.477, elbow.y, 0.027))
            point, _, turn, pole = self.path(side, s, 0)
            wrist = elbow + (rot(-self.start) @ self.upper) * self.p.lower_arm_len
            solve(self.p, side, wrist, turn, pole)
            update()
            pt = self.handle(r, side, s, point)
            p = pt.copy()
            p.x = 0
            self.link(r, (0, 0, 0), p)
            self.link(r, p, pt, 0.017, "steel")
            self.mount_pad(side, s, sh, pivot)
            direction = 1 if self.extension else -1
            eye = rot(16 * direction) @ unit(0, -1, 0.443) * 0.293
            self.effort(
                side,
                s,
                (0, direction * 0.21, -0.247),
                eye,
                (x, -0.829, elbow.z + 0.237),
                (0, -1, 0),
                0.142,
                1.444,
            )
            if not self.plate:
                pf.box(
                    "Tower runner", (0.063, 0.863, 0.042), (s * 0.477, -0.813, 0.024)
                )
        pf.box("Base tie", (1.057, 0.073, 0.049), (0, 0.092, 0.026))

    def mount_pad(self, side, s, sh, pivot):
        pf = self.pf
        arm = patch(self, "upper." + side) - np.array(sh)
        lo = 0.045 if self.preacher else 0.076
        # The triceps taper sharply at the elbow. Require contact on each
        # section, including the distal section closest to the hinge.
        for label, start, end, angle in [
            ("triceps", lo, 0.136, 4),
            ("elbow", 0.13, 0.231, 17),
        ]:
            a = rot(-angle) @ self.upper
            n = rot(-angle) @ self.normal
            middle = (start + end) * 0.5
            d = (
                arm
                - np.array(
                    self.upper * middle
                    + self.normal * (0.068 if start == lo else 0.051)
                )
            ) @ np.array(a)
            band = arm[
                (abs(d) < (end - start) * 0.5) & (abs(arm[:, 0] - s * 0.055) < 0.05)
            ]
            depth = float((band @ np.array(n)).max())
            base = self.upper * middle + self.normal * (0.068 if start == lo else 0.051)
            center = (
                sh
                + base
                + n * (depth + 0.029 - base.dot(n))
                + Vector((s * 0.055, 0, 0))
            )
            pad = pf.pad(
                "Incline rest",
                (0.101, 0.058, end - start),
                center,
                (-self.slant - angle, 0, 0),
            )
            self.extra_contacts[label + "." + side] = ("upper." + side, pad)
        support = center + self.normal * 0.044
        end = Vector((s * 0.477, pivot.y, support.z - 0.101))
        mid = Vector((s * 0.477, support.y, support.z))
        pf.place_frame_bar("Armrest support", support, mid, 0.017, "frame")
        pf.place_frame_bar("Armrest support", mid, end, 0.017, "frame")

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, s in SIDES:
            contact["pivot." + side] = (
                1000 * (self.joint("lowerarm01", side) - self.joints[side]).length
            )

    def camera(self, scene):
        frame_station(
            scene,
            (2.058, -6.291, 2.342)
            if self.plate and not self.extension
            else (5.993, -1.886, 1.87),
            (0, -0.354, 0.811),
            77,
        )
