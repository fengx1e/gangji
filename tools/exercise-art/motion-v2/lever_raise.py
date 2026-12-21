"""Shoulder-height lateral machine. The pads, grip and elbows trace one arc."""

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


class Lateral(Station):
    def configure(self):
        self.standing = self.layout == "standing"
        self.opening = 18 if self.one else 15
        self.joints = {}
        if not self.standing:
            self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
            self.poses = (1, 13, 38)

    def place(self, u):
        if self.standing:
            self.p.set_pelvis((0, 0.012, 0.86))
            self.feet(self.ankles, {})
            for side, s in SIDES:
                self.p.set_clavicle(side, -1, 0)
        else:
            self.sit(u, 0, -1)
        update()

    def path(self, side, s, u):
        sh = self.joint("upperarm01", side)
        angle = (
            41 if self.one and side == "R" else self.opening + (90 - self.opening) * u
        )
        pole = rot(-s * angle, "Y") @ unit(0, 0, -1)
        fore = unit(0, -1, 0)
        wrist = sh + self.p.upper_arm_len * pole + self.p.lower_arm_len * fore
        turn = palm_rotation(self.rig, side, pole, fore, s)
        return grip_center(self.rig, side, wrist, turn), pole, turn, pole

    def construct(self):
        pf = self.pf
        if not self.standing:
            self.rest(skin=self.cushion(), length=0.315, width=0.208)
            if self.params.get("support") == "bench_back":
                # Compress the upholstery slightly at the shoulder blades.
                self.chest_pad.location.y -= 0.0034
        pf.box("Foot bar", (1.34, 0.098, 0.063), (0, 0.36, 0.033))
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            self.joints[side] = sh
            pivot = Vector((sh.x, 0.206, sh.z))
            r = self.rocker(side, pivot, -s * radians(90 - self.opening), (0, 1, 0))
            pf.box(
                "Rail",
                (0.086, 1.076, 0.062),
                (s * 0.345 if self.standing else sh.x, 0.289, 0.032),
            )
            pf.box("Pivot riser", (0.073, 0.082, sh.z), (sh.x, 0.332, sh.z * 0.5))
            pf.cyl("Bushing", 0.05, 0.122, (sh.x, 0.27, sh.z), (90, 0, 0), "frame_mid")
            pf.cyl("Pivot bolt", 0.024, 0.196, (sh.x, 0.246, sh.z), (90, 0, 0))
            point, axis, turn, pole = self.path(side, s, 0.0)
            elbow = sh + self.p.upper_arm_len * pole
            solve(
                self.p, side, elbow + self.p.lower_arm_len * unit(0, -1, 0), turn, pole
            )
            update()
            self.handle(r, side, s, point, axis)
            pad, normal = self.support(r, side, s, sh, pole)
            outside = pad + normal * 0.044
            link = outside.copy()
            link.y = 0
            self.link(r, (0, 0, 0), link, 0.027)
            self.link(r, link, outside, 0.021)
            tip = point - pivot + axis * 0.089
            self.link(r, outside, tip, 0.017, "steel")
            if self.plate:
                self.plate_arm(r, s)
            else:
                self.effort(
                    side,
                    s,
                    None,
                    (s * 0.132, 0.029, -0.334),
                    (s * 0.491, 0.477, 0.327),
                    (0, 1, 0),
                    tower=1.542,
                )
        if self.one:
            self.seat_handle()

    def support(self, r, side, s, sh, axis):
        opening = 41 if self.one and side == "R" else self.opening
        normal = rot(-s * opening, "Y") @ unit(s, 0, 0)
        arr = patch(self, "upper." + side) - np.array(sh)
        along = arr @ np.array(axis)
        extent = float(
            (arr[(along > 0.139) & (along < 0.233)] @ np.array(normal)).max()
        )
        center = sh + axis * 0.186 + normal * (extent + 0.025) - r.anchor
        center.y -= 0.042
        pad = self.pf.pad(
            "Abduction bolster",
            (0.052, 0.233, 0.094),
            center,
            (0, -s * opening, 0),
            parent=r.root,
        )
        if side == "L" or not self.one:
            self.extra_contacts["arm pad." + side] = ("upper." + side, pad)
        return center, normal

    def plate_arm(self, r, s):
        end = Vector((s * 0.263, 0, -0.354))
        self.link(r, (0, 0, 0), end, 0.036, "frame_mid")
        pf = self.pf

        def disc(name, radius, width, y, mat):
            return pf.cyl(
                name,
                radius,
                width,
                end + Vector((0, y, 0)),
                (90, 0, 0),
                mat,
                48,
                0.003,
                r.root,
            )

        disc("Loading pin", 0.026, 0.267, 0.109, "steel")
        for offset in (0.075, 0.119):
            r.track(disc("Bumper", 0.139, 0.044, offset, "plate"))
            disc("Rim", 0.107, 0.006, offset - 0.022, "rubber")
        disc("Retainer", 0.039, 0.024, 0.158, "accent")

    def free_arm(self, u):
        self.brace_post()
        side, pos, _, _ = self.brace
        goal = self.goals[side]
        solve(
            self.p,
            side,
            pos + goal.location,
            goal.rotation_quaternion.to_matrix(),
            unit(-0.473, 1, 0),
        )

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, s in self.hands:
            sh = self.joint("upperarm01", side)
            contact["shoulder pivot." + side] = 1000 * (sh - self.joints[side]).length
            if u > 0.9999:
                contact["elbow height." + side] = 1000 * abs(
                    self.joint("lowerarm01", side).z - sh.z
                )

    def camera(self, scene):
        frame_station(scene, (2.23, -6.57, 1.41), (0, 0.056, 0.865), 74)
