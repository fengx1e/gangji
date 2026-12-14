"""Bench contacts with interchangeable free loads and preacher stations."""

from math import cos, pi, sqrt

from assemblies import orient_prop
from bar_motion import barbell
from batch_templates import unit
from freebody import rot, spread_hand
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES, grip_axis, palm_rotation, solve
from studio import frame_camera, update
from upper import lean
from variants import patch


def bench_constructor(ex):
    if ex.motion in ("深蹲", "弓步/分腿蹲"):
        from bench_legs import Box, Split

        return Box if ex.motion == "深蹲" else Split
    if ex.motion in ("登阶/下阶", "蹬地跳跃"):
        from bench_box import Landing, Step

        return Step if ex.motion == "登阶/下阶" else Landing
    if (
        ex.motion in ("平板/侧平板保持", "臂屈伸（双杠/凳）")
        and ex.params.get("core_variant") != "hollow"
    ):
        from bench_hold import Dip, Hold

        return Hold if ex.motion == "平板/侧平板保持" else Dip
    if ex.motion == "龙旗":
        from bench_long import Flag

        return Flag
    if ex.motion == "撑架/团身保持":
        from bench_long import Hollow

        return Hollow
    if ex.motion == "后踢腿" or ex.params.get("body_setup") == "prone":
        from bench_long import Prone

        return Prone
    if ex.motion in ("仰卧/坐姿举腿", "颈部"):
        from bench_long import Seated

        return Seated
    if ex.motion == "爆发俯卧撑":
        from bench_hold import Plyometric

        return Plyometric
    if ex.motion == "俯卧撑":
        from bench_press import Elevated

        return Elevated
    if ex.motion == "髋外展/内收":
        from bench_side import Adduct

        return Adduct
    if ex.motion in ("臀推/桥", "卷腹", "仰卧起坐"):
        from bench_mat import Decline, Thrust

        return Thrust if ex.motion == "臀推/桥" else Decline
    if ex.motion == "踝部屈伸":
        from bench_calf import Heel

        return Heel
    if ex.motion == "弯举":
        return Preacher
    raise ValueError("Unimplemented bench contact " + ex.motion)


class Preacher(PulleyBody):
    kind = "barbell"

    def config(self):
        self.free = self.params["equipment"] == "dumbbell"
        self.ham = self.grip == "neutral"
        self.ankles = {side: Vector((s * 0.229, -0.319, 0.067)) for side, s in SIDES}
        self.pitch = 43
        self.span = 0.207
        if self.one:
            spread_hand(self.p, "R", -1)
        if any("1秒" in st for st in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 24, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 38)

    def place(self, u):
        self.p.set_pelvis((0, 0.046, 0.543), pitch_deg=14)
        self.p.set_spine(head_pitch_deg=-7)
        self.feet(self.ankles, {}, 0.531)
        for side, s in self.hands:
            self.p.set_clavicle(side, 1, 5)
        update()

    def upper(self, s):
        return unit(s * 0.112, -1, -0.9325)

    def construct(self):
        pf = self.pf
        self.seat_at(
            (0, 0.091, float(patch(self, "trunk")[:, 2].min()) - 0.0005), (0.343, 0.306)
        )
        if self.free:
            for side, s in self.hands:
                self.gear.dumbbell(side)
        else:
            self.bar, self.axes = barbell(
                self.gear, self.params["equipment"], self.span, 0.111
            )
        a = self.upper(1)
        b = lean(-61)
        sh = self.joint("upperarm01", "L")
        el = sh + a * self.p.upper_arm_len
        turn = palm_rotation(self.rig, "L", grip_axis(b, self.grip, 1), b, 1)
        solve(self.p, "L", el + b * self.p.lower_arm_len, turn, a)
        update()
        n = rot(self.pitch) @ unit(0, 0, 1)
        along = rot(self.pitch) @ unit(0, -1, 0)
        pos = sh * 0.36 + el * 0.64
        self.norm = n
        self.forward = along
        pos += n * (-0.0675) + along * 0.1
        pad = pf.pad(
            "Arm board", (0.668, 0.150, 0.056), (0, pos.y, pos.z), (self.pitch, 0, 0)
        )
        self.edge = Vector((0, pos.y, pos.z)) + n * 0.028
        for side, s in self.hands:
            self.extra_contacts["elbow / board." + side] = ("upper." + side, pad)
        if self.one:
            self.extra_contacts["palm / board"] = ("hand.R", pad)
        if any("胸" in st for st in self.ex.steps):
            self.extra_contacts["chest / board"] = ("trunk", pad)
        post = pos - n * 0.048 + along * 0.028
        pf.box("Adjustable mast", (0.057, 0.067, post.z), (0, post.y, post.z / 2))
        pf.box("Trestle", (0.654, 0.086, 0.042), (0, -0.674, 0.026))
        pf.box("Base runner", (0.068, 0.777, 0.05), (0, -0.299, 0.03))
        pf.box(
            "Board back",
            (0.607, 0.099, 0.023),
            (0, (pos - n * 0.038).y, (pos - n * 0.038).z),
            (self.pitch, 0, 0),
        )

    def path(self, side, s, u):
        upper = self.upper(s)
        arm = lean(-61 - 91 * u)
        if self.free:
            return self.segments(side, s, upper, arm)
        ax = self.axes[side] * (-1 if self.grip == "supinated" else 1)
        elbow = self.joint("upperarm01", side) + self.p.upper_arm_len * upper
        fore = arm
        for _ in range(5):
            turn = palm_rotation(self.rig, side, ax, fore, s)
            x = (
                s * self.span - elbow.x - (turn @ self.offsets[side]).x
            ) / self.p.lower_arm_len
            fore = arm * sqrt(1 - x * x) + Vector((x, 0, 0))
        return self.segments(side, s, upper, fore, ax)

    def locate(self, u, paths):
        if self.free:
            objs = []
            for side, (center, axis, turn, pole) in paths.items():
                obj = self.gear.grips[side].carrier
                orient_prop(
                    obj, center, axis, unit(0, -1, 0) if not self.ham else unit(1, 0, 0)
                )
                objs.append(obj)
            return objs
        self.bar.location = (paths["L"][0] + paths["R"][0]) * 0.5
        return [self.bar]

    def free_arm(self, u):
        self.palm(
            "R",
            self.edge
            + Vector((-0.302, 0, 0))
            + self.norm * 0.029
            - self.forward * 0.073,
            unit(-1, 0.5, -1),
            self.forward - self.norm * 0.232,
            -self.norm,
            True,
        )

    def camera(self, scene):
        frame_camera(
            scene,
            (4.757, -3.804, 1.811),
            (0, -0.192, 0.679),
            3.476 if self.free else 3.849,
            72,
        )
