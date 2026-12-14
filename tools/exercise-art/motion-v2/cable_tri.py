"""Fixed humerus triceps extensions on high or low pulley."""

from math import cos, pi, radians, sin

from batch_templates import unit
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import grip_axis
from studio import frame_camera
from upper import lean


class CableExtension(PulleyBody):
    def config(self):
        p = self.params
        self.over = p["arm_setup"] == "overhead"
        self.high = p["pulley_position"] == "high"
        self.kick = p["upper_variant"] == "kickback"
        self.cross = p["upper_variant"] == "cross_body"
        self.v = self.attach == "v_handle"
        self.rope_side = -1
        self.rope_length = 0.281
        if self.attach == "straight_bar":
            self.half = 0.219 if not self.over else 0.149
        if self.v:
            self.half = 0.17
        if self.over and self.high:
            self.ankles["R"].y = -0.312
            self.ankles["L"].y = 0.112
        if any("1秒" in step for step in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 36)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 37)

    def place(self, u):
        if self.over and self.high:
            self.p.set_pelvis(
                (0, 0.06, 0.806), pitch_deg=30 if self.attach == "rope" else 22
            )
            self.p.set_spine(head_pitch_deg=-11)
        elif self.kick:
            self.p.set_pelvis((0, 0.217, 0.791), pitch_deg=77)
            self.p.set_spine(head_pitch_deg=-12)
        else:
            self.p.set_pelvis(
                (0, 0.046, 0.851), pitch_deg=0 if self.cross or self.over else 10
            )
        self.feet(self.ankles, {})

    def outlet(self, side):
        if self.kick:
            return (0.577, -0.934, 0.13), (0, -1, 0)
        if self.cross:
            return (-0.845, -0.178, 1.795), (-1, 0, 0)
        if self.over:
            return (
                0.528 if self.one else 0,
                0.864 if self.one else 0.93,
                1.732 if self.high else 0.143,
            ), (0, 1, 0)
        return (0.248 if self.one else 0, -0.849, 1.842), (0, -1, 0)

    def path(self, side, s, u):
        axis = None
        if self.cross:
            a = (
                unit(-0.369, -1.487, -0.578)
                .lerp(unit(0.56, -0.679, -1), u)
                .normalized()
            )
            b = unit(-cos(radians(-26 + 129 * u)), -0.327, -sin(radians(-26 + 129 * u)))
            return self.segments(side, s, a, b, unit(0, 1, 0))
        if self.kick:
            a = unit(0.277, 0.965, -0.01)
            b = (lean(-1 + 83 * u) + Vector((0.081, 0, 0))).normalized()
            return self.segments(side, s, a, b)
        if self.over:
            top = (
                -148
                if self.high and self.attach == "rope"
                else -155
                if self.high
                else -177
            )
            a = (lean(top) + Vector((s * -0.046, 0, 0))).normalized()
            b = lean(top - 118 + 107 * u)
            if self.half:
                x = (
                    s * self.half
                    - self.joint("upperarm01", side).x
                    - a.x * self.p.upper_arm_len
                ) / self.p.lower_arm_len
                b = b * (1 - x * x) ** 0.5 + Vector((x, 0, 0))
                axis = unit(s, 0, 0)
            else:
                b = (
                    b
                    + Vector(
                        (s * (-0.154 if self.one else -0.233 + 0.176 * u**2), 0, 0)
                    )
                ).normalized()
                if self.one:
                    axis = unit(-0.528, 0, 0) + grip_axis(b, "neutral", s)
        else:
            a = unit(
                s * 0.208,
                -0.102 if self.one or self.half and self.grip != "supinated" else 0.021,
                -1,
            )
            b = lean(-108 + (90 if self.v else 95) * u)
            if self.half:
                x = (
                    s * (self.half + (0.02 if self.v else 0))
                    - self.joint("upperarm01", side).x
                    - a.x * self.p.upper_arm_len
                ) / self.p.lower_arm_len
                b = b * (1 - x * x) ** 0.5 + Vector((x, 0, 0))
                axis = unit(-s if self.grip == "supinated" else s, 0, 0)
                if self.v:
                    axis = grip_axis(lean(-108 + 95 * u), "neutral", s)
            elif self.one:
                b = (b + Vector((-0.048, 0, 0))).normalized()
            else:
                b = (b + Vector((s * (-0.466 + 0.438 * u**2), 0, 0))).normalized()
        return self.segments(side, s, a, b, axis)

    def camera(self, scene):
        if self.attach == "rope" and not self.over and not self.one:
            return frame_camera(
                scene, (4.522, -4.814, 1.203), (0, -0.469, 0.951), 4.943, 68
            )
        if self.kick:
            return frame_camera(
                scene, (5.625, 1.417, 1.584), (0, -0.546, 0.872), 4.65, 68
            )
        if self.cross:
            return frame_camera(
                scene, (2.13, -5.942, 1.948), (-0.519, -0.094, 0.932), 4.621, 69
            )
        if self.over and self.one:
            return frame_camera(
                scene, (4.61, -3.86, 1.324), (0.285, 0.257, 0.958), 4.745, 69
            )
        if self.over:
            return frame_camera(
                scene, (5.26, -2.46, 1.694), (0, 0.418, 0.98), 4.859, 69
            )
        frame_camera(scene, (5.21, 2.794, 1.709), (0, -0.432, 0.967), 4.598, 69)
