"""One rotating yoke with forearm handles and upper arm pressure rollers."""

from math import radians

import numpy as np
from batch_templates import unit
from freebody import rot
from lever_frame import Station, frame_station, grip_center
from mathutils import Vector
from rigging import SIDES, grip_axis, palm_rotation, solve
from studio import update
from variants import patch


class Pullover(Station):
    def configure(self):
        self.top = 143
        self.sweep = 124
        self.base_z = 0.558

    def place(self, u):
        self.sit(u, 0, 3)

    def pose(self, side, s, u):
        sh = self.joint("upperarm01", side)
        trans = rot(-self.top + self.sweep * u)
        pole = trans @ unit(s * 0.263, 0, -1)
        fore = trans @ rot(-64) @ unit(-s * 0.183, 0, -1)
        wrist = sh + self.p.upper_arm_len * pole + self.p.lower_arm_len * fore
        axis = grip_axis(fore, "neutral", s)
        turn = palm_rotation(self.rig, side, axis, fore, s)
        return wrist, axis, turn, pole

    def path(self, side, s, u):
        wrist, axis, turn, pole = self.pose(side, s, u)
        point = grip_center(self.rig, side, wrist, turn)
        return point, axis, turn, pole

    def construct(self):
        pf = self.pf
        self.rest(skin=self.cushion(), length=0.34, z=0.833)
        a = self.joint("upperarm01", "L")
        c = Vector((0, a.y, a.z))
        r = self.rocker("central", c, radians(self.sweep))
        bridge = []
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            v = Vector((s * 0.422, 0, 0))
            hub = c + v
            self.hub(hub)
            pf.box("Standard", (0.066, 0.075, c.z), (s * 0.492, c.y, c.z * 0.5))
            pf.box("Rail", (0.089, 1.395, 0.058), (s * 0.492, 0.139, 0.03))
            pf.place_frame_bar(
                "Brace",
                (s * 0.492, c.y, c.z - 0.067),
                (s * 0.492, c.y + 0.334, 0.044),
                0.025,
                "frame_mid",
            )
            wrist, axis, turn, pole = self.pose(side, s, 0.0)
            solve(self.p, side, wrist, turn, pole)
            update()
            point = grip_center(self.rig, side, wrist, turn)
            self.handle(r, side, s, point, axis)
            press = unit(0, -pole.z, pole.y)
            pad = self.contact(sh, side, s, r, pole, press)
            end = Vector((s * 0.422, pad.y, pad.z))
            self.link(r, v, end, 0.027)
            self.link(r, pad, end, 0.018, "steel")
            bar = point - c + axis * 0.087
            mid = Vector((s * 0.423, bar.y, bar.z))
            self.link(r, bar, mid, 0.015, "steel")
            self.link(r, end, mid, 0.019, "frame_mid")
            bridge.append(bar)
            if self.plate:
                horn = v + Vector((0, 0.226, -0.382))
                self.link(r, v, horn, 0.032)
                r.plate(horn, s, 0.136)
            elif side == "R":
                self.effort(
                    "central",
                    s,
                    None,
                    (-0.446, 0.292, -0.201),
                    (-0.446, 0.568, 0.293),
                    (0, 1, 0),
                    tower=1.526,
                    origin=v,
                )
        self.link(r, *bridge, 0.014, "steel")
        pf.box("Base tie", (1.05, 0.082, 0.052), (0, 0.118, 0.028))

    def contact(self, sh, side, s, r, pole, press):
        arm = patch(self, "upper." + side) - np.array(sh)
        origin = pole * 0.177
        direction = unit(0, pole.y, pole.z)
        along = (arm - np.array(origin)) @ np.array(direction)
        mask = abs(along) < 0.048
        height = float(
            (
                (arm[mask] - np.array(origin)) @ np.array(press)
                + np.sqrt(0.048**2 - along[mask] ** 2)
            ).max()
        )
        p = sh + origin + press * (height - 0.001) - r.anchor
        pad = self.pf.cyl(
            "Upper arm pad", 0.048, 0.139, p, (0, 90, 0), "pad", 48, 0.007, r.root
        )
        self.extra_contacts["triceps." + side] = ("upper." + side, pad)
        r.track(pad)
        return p

    def camera(self, scene):
        frame_station(scene, (5.664, 3.788, 1.656), (0, 0, 0.856), 74)
