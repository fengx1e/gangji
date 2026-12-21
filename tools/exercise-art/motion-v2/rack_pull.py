"""Vertical pull from a fixed bar. The bar and heels define the body path."""

from bar_power import window
from batch_templates import unit
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import update


class Pull(Rack):
    def configure(self):
        self.chin = self.grip == "supinated"
        self.back = self.params.get("pull_style") == "behind_head"
        self.scap = self.params.get("pull_style") == "scapular"
        self.seated = self.params.get("assist") == "feet"
        self.ell = self.params.get("leg_shape") == "l_sit"
        self.archer = self.params.get("upper_variant") == "archer"
        self.commando = self.params.get("upper_variant") == "commando"
        self.dead = self.params.get("core_variant") == "dead_hang"
        self.flexed = self.params.get("core_variant") == "bent_arm_hang"
        self.negative = self.params.get("cycle") == "eccentric"
        self.pause = self.params.get("cycle") == "paused"
        if self.seated:
            self.height = 1.271
            self.fixed = dict.fromkeys(self.fixed, True)
            self.foot_floor = dict.fromkeys(self.fixed, 0.0)
            self.ankles = {k: Vector((s * 0.137, -0.143, 0.067)) for k, s in SIDES}
        if self.ell:
            self.gap = 0.962
        if self.back:
            self.span = 0.369
        if self.archer:
            self.span = 0.426
            self.balanced = False
            self.poses = (1, 23, 68)
        if self.commando:
            self.alternating = True
            self.both_sides = True
            self.balanced = tuple(
                window(i, 0, 19, 25, 44) - window(i, 44, 63, 70, 89) for i in range(90)
            )
            self.poses = (1, 21, 65)
        if self.chin:
            self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        if self.commando:
            self.close_bar()
        else:
            self.overhead()
        if not self.commando and any("1秒" in t for t in self.ex.steps):
            self.balanced = tuple(window(i, 0, 25, 55, 89) for i in range(90))
            self.poses = (1, 14, 37)
        if self.suspended:
            self.add_plate()
        if self.assisted:
            self.assist()
        if self.pause:
            self.balanced = tuple(window(i, 0, 22, 55, 89) for i in range(90))
            self.poses = (1, 12, 23)
        if self.negative or self.flexed:
            from variants import patch

            self.place(0.0)
            top = float(patch(self, "foot.L")[:, 2].min()) + 0.00085
            self.step = self.pf.box(
                "Jump box", (0.544, 0.478, top), (0, 0.021, top / 2), mat="frame"
            )
            for s in (-1, 1):
                self.pf.box(
                    "Handle",
                    (0.139, 0.008, 0.037),
                    (0, 0.021 + s * 0.239, top * 0.632),
                    mat="pad",
                )
            from bar_power import ramp

            def lower(i):
                if i <= 59:
                    t = i / 59
                    return 1 - 0.51 * t - 0.49 * ramp(t)
                return window(i, 65, 85, 90, 92)

            self.balanced = tuple(lower(i) for i in range(90))
            self.poses = (1, 31, 60)
        if self.flexed or self.dead:
            self.balanced = tuple(window(i, 0, 17, 68, 89) for i in range(90))
            self.poses = (1, 10, 31)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.neutral and not self.commando:
            # The elbow can travel forwards, but cannot flare far out from the ribcage.
            for side, s in SIDES:
                dx = (self.joint("lowerarm01", side) - self.joint("upperarm01", side)).x
                contact["lateral elbow overrun." + side] = 1000 * max(
                    0, abs(dx) - 0.071
                )
        if (self.negative or self.flexed) and u < 0.00001:
            from qa_check import signed

            for side, s in SIDES:
                contact["plant / step." + side] = 1000 * abs(
                    signed(p[ids["foot." + side]], self.step).min()
                )

    def camera(self, scene):
        from studio import frame_camera

        if self.dead:
            frame_camera(scene, (3.34, -6.168, 1.02), (0, 0.093, 1.111), 5.698, 67)
        elif self.seated:
            frame_camera(scene, (4.5, 5.69, 1.33), (0, -0.024, 0.861), 4.629, 71)
        elif self.suspended:
            frame_camera(scene, (5.04, 4.753, 1.012), (0, 0.077, 1.281), 6.418, 69)
        elif self.commando:
            frame_camera(scene, (6, 5.24, 1.35), (0, 0.099, 1.24), 6.266, 70)
        elif self.ell:
            frame_camera(scene, (5.52, 5.21, 1.132), (0, -0.141, 1.261), 6.15, 69)
        elif self.chin:
            frame_camera(scene, (4.32, 5.99, 1.10), (0, 0.094, 1.28), 6.294, 69)
        elif self.assisted:
            frame_camera(scene, (5.06, 6.71, 1.25), (0, -0.089, 1.266), 6.452, 69)
        else:
            frame_camera(
                scene,
                (1.4 if self.archer or self.commando else 2.91, 7.067, 1.32),
                (0, 0.047, 1.26),
                6.205,
                69,
            )

    def close_bar(self):
        from assemblies import RADIUS

        pf = self.pf
        for y in (-0.781, 0.905):
            pf.box("Crossfoot", (1.217, 0.108, 0.064), (0, y, 0.032))
            pf.box(
                "Upright",
                (0.082, 0.079, self.height - 0.027),
                (0, y, self.height * 0.5 + 0.026),
            )
            pf.box(
                "Socket", (0.092, 0.111, 0.092), (0, y, self.height), mat="frame_mid"
            )
        self.rail = pf.cyl(
            "Traverse grip", RADIUS, 1.691, loc=(0, 0.062, self.height), rot=(90, 0, 0)
        )
        for side, s in SIDES:
            self.anchor(
                side,
                (0, s * 0.059, self.height),
                self.rail,
                unit(0, -1, 0),
                unit(-s * 0.882, 0, 1),
            )
        update()

    def place(self, u):
        t = abs(u)
        if self.dead:
            self.trunk(-2, 7 + 7 * t, 2 + 4 * t, head=2 + 5 * t)
            self.align(0, 0.063, self.height_for(0, 0.063, reach=0.484))
            self.legs(2, 6, 0.059, 19)
            return
        lift = 13 - 22 * t if self.scap else 10 - 16 * t
        if self.commando:
            self.trunk(-4 - 13 * t, lift, 7 + 18 * t, head=-6 + 19 * t)
        elif self.back:
            self.trunk(5, lift, 5 - 7 * t, head=22)
        else:
            self.trunk(
                -3 if self.scap else -3 - 7 * t, lift, 8 - 15 * t, head=-9 + 10 * t
            )
        y = (
            (-0.077 - 0.046 * t)
            if self.back
            else 0.075 + (0.105 if self.chin or self.neutral else 0.127) * t
        )
        y = 0.102 if self.scap else y
        z = self.height_for(0, y, "L", 0.484)
        end = self.height - (
            0.099
            if self.back
            else 0.096
            if self.seated
            else 0.067
            if self.chin
            else 0.074
        )
        if self.archer:
            x = 0.212 * u
            y = 0.069 + 0.115 * t
            far = "R" if u > 0 else "L"
            z = self.height_for(x, y, far, 0.4838)
            self.align(x, y, z)
        elif self.commando:
            x = 0.169 * u * (3.8 - 4.76 * t + 1.96 * t * t)
            y = 0.016 + 0.238 * t
            z = max(self.height_for(x, y, k, 0.482) for k, s in SIDES)
            self.align(x, y, z + (self.height - 0.119 - z) * t)
        else:
            self.align(0, y, z if self.scap else z + (end - z) * t)
        if self.seated:
            self.feet(self.ankles, {})
        elif self.assisted:
            self.legs(1, 98, 0.114, -6)
        elif self.ell:
            self.legs(90, 0, 0.061, 12)
        else:
            if self.suspended:
                self.legs(-3, 21, 0.101)
            elif self.flexed:
                self.legs(4 + 12 * t, 8, 0.061, -4 + 29 * t)
            elif self.negative:
                self.legs(4, 8, 0.091, -4 + 26 * t)
            elif self.chin:
                self.cross()
            else:
                self.legs(5, 14)

    def arms(self, u):
        for side, s in SIDES:
            pole = (
                unit(s * (0.28 + 0.7 * max(0, 1 - 2 * u)), -0.833, -1)
                if self.chin or self.span < 0.17
                else unit(s * (0.341 + 0.5 * max(0, 1 - 5 * u)), -1.26, -1)
                if self.neutral
                else unit(
                    s, -0.36 if self.back else 0.11, -0.55 if self.back else -1.381
                )
            )
            if self.archer:
                pole = unit(s * 0.817, 0.067, -1.0)
            if self.commando:
                bias = window(s * u, 0, 0.19, 0.545, 0.816)
                pole = unit(
                    s * (1.51 - 0.855 * s * u + bias),
                    -0.734,
                    -0.84 + 0.95 * s * u + 1.12 * bias,
                )
            self.reach(side, pole)
            if self.back:
                from bar_legs import humerus

                humerus(self.p, side, s * 72 * u * u)
        update()
