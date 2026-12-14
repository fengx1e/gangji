"""Swappable facing direction of a dual overhead butterfly machine."""

from math import radians

from bar_power import window
from batch_templates import unit
from freebody import rot
from lever_frame import Station, frame_station, grip_center
from mathutils import Vector
from rigging import SIDES, palm_rotation


class Butterfly(Station):
    def configure(self):
        self.reverse = self.ex.motion == "反向飞鸟"
        self.start = -6.4 if self.reverse else -14.5
        self.sweep = 81 - self.start
        self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
        self.poses = (1, 13, 38)

    def place(self, u):
        self.sit(u, 0, -2, 1)

    def path(self, side, s, u):
        sh = self.joint("upperarm01", side)
        angle = self.start + self.sweep * (u if self.reverse else 1 - u)
        a = rot(angle * s, "Z")
        pole = a @ unit(0.227 * s, -1, -0.168)
        fore = a @ unit(-0.177 * s, -1, 0.138 if self.reverse else 0.091)
        wrist = sh + self.p.upper_arm_len * pole + self.p.lower_arm_len * fore
        axis = a @ unit(s, 0, 0) if self.reverse else unit(0, 0, -1)
        turn = palm_rotation(self.rig, side, axis, fore, s)
        return grip_center(self.rig, side, wrist, turn), axis, turn, pole

    def construct(self):
        pf = self.pf
        self.rest(self.reverse, skin=self.cushion(), z=0.833, length=0.248)
        y = -0.927 if self.reverse else 0.476
        pf.box("Cross rail", (1.145, 0.088, 0.061), (0, y, 0.031))
        pf.box("Seat rail", (0.062, abs(y) + 0.067, 0.05), (0, y * 0.5, 0.025))
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            pivot = Vector((sh.x, sh.y, 1.441))
            r = self.rocker(
                side,
                pivot,
                radians(self.sweep * s * (1 if self.reverse else -1)),
                (0, 0, 1),
            )
            pf.cyl("Swivel post", 0.054, 0.121, (sh.x, sh.y, pivot.z + 0.062))
            pf.cyl(
                "Bearing", 0.068, 0.036, (sh.x, sh.y, pivot.z + 0.025), mat="frame_mid"
            )
            point, axis, _, _ = self.path(side, s, 0.0)
            mount = self.handle(r, side, s, point, axis)
            end = mount if self.reverse else point - pivot - axis * 0.088
            corner = Vector((end.x, end.y, 0))
            self.link(r, (0, 0, 0), corner, 0.025)
            self.link(r, corner, end, 0.018, "steel")
            pf.sphere("Bend", 0.029, corner, "frame_mid", parent=r.root)
            forward = -1 if self.reverse else 1
            out = (s * 0.394, y, pivot.z + 0.099)
            top = Vector((sh.x, sh.y, out[2]))
            pf.place_frame_bar("Top yoke", top, out, 0.035, "frame")
            eye = (
                rot(s * -forward * 20, "Z") @ (Vector(out) - pivot).normalized() * 0.196
            )
            eye.z = -0.039
            self.effort(side, s, None, eye, out, (0, forward, 0))
            pf.box(
                "Foot rail",
                (0.084, 1.25, 0.056),
                (s * 0.489, y - 0.37 * forward, 0.028),
            )

    def camera(self, scene):
        frame_station(
            scene, (2.725, 6.922 if self.reverse else -6.922, 2.398), (0, 0, 0.908), 78
        )
