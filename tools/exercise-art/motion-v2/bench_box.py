"""Raised platform, airborne landing, step-down and knee-drive sequences."""

from bar_power import ease, window
from batch_templates import bent_leg, unit
from free_jumps import Leap, arc, pivot
from free_squats import rise
from freebody import FreeBody
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import frame_camera
from variants import patch


class Step(FreeBody):
    posture = "hips"

    def platform(self, y, depth):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.pad = self.gear.platform(self.h, y, (0.751, depth))
        self.pf.box(
            "Box frame",
            (0.739, depth - 0.012, self.h - 0.047),
            (0, y, (self.h - 0.047) / 2),
            mat="frame_mid",
        )
        self.pf.box(
            "Tape", (0.743, depth - 0.009, 0.013), (0, y, self.h - 0.059), mat="steel"
        )

    def setup(self):
        self.down = self.params["step_direction"] == "down"
        self.knee = "knee_drive" in self.params["modifiers"]
        self.h = 0.173 if self.down else 0.272 if self.knee else 0.182
        self.platform(0.043 if self.down else -0.376, 0.395 if self.down else 0.474)
        if self.knee:
            self.balanced = tuple(window(t, 0, 39, 47, 89) for t in range(90))
            self.poses = (1, 19, 44)
        if self.down:
            self.posture = "forward"
            self.low = 0.051
            self.place(1)
            self.low += 0.0006 - float(patch(self, "foot.R")[:, 2].min())

    def place(self, u):
        self.ankle_targets = {}

        if self.down:
            self.p.set_pelvis(
                (0.077, 0.027 + 0.083 * u, 0.853 + self.h - (self.h + 0.077) * u),
                pitch_deg=22 * u,
            )
            self.p.set_spine(head_pitch_deg=-10 * u)
            for side, s in SIDES:
                a = (
                    Vector((0.108, 0.058, 0.067 + self.h))
                    if s > 0
                    else Vector(
                        (
                            -0.089,
                            -0.244 - 0.039 * u,
                            self.low + (self.h + 0.065) * (1 - u),
                        )
                    )
                )
                self.ankle_targets[side] = a
                bent_leg(
                    self.p, side, a, unit(0.084 * s, -1, 0), 0 if s > 0 else -25, 0.042
                )

        else:
            climb = ease(u, 0.446, 0.969)
            move = ease(u, 0.15, 0.428)
            peak = window(u, 0.37, 0.575, 0.58, 0.955)
            self.p.set_pelvis(
                (
                    0.061 * climb,
                    0.242
                    - 0.144 * ease(u, 0.274, 0.584)
                    - 0.379 * ease(u, 0.512, 0.964),
                    0.861 + self.h * climb - 0.081 * peak,
                ),
                pitch_deg=17 * peak,
            )
            self.p.set_spine(head_pitch_deg=-9 * peak)
            a = Vector(
                (
                    0.129,
                    0.208 - 0.507 * move,
                    0.067 + self.h * ease(u, 0.01, 0.272) + 0.121 * arc(u, 0.011, 0.47),
                )
            )
            self.ankle_targets["L"] = a
            bent_leg(self.p, "L", a, unit(0.1, -1, 0), 0, 0.065)

            follow = ease(u, 0.612, 0.99)
            end = 0.391 if self.knee else 0
            b = Vector(
                (
                    -0.108,
                    0.208
                    - (0.861 if self.knee else 0.507) * ease(u, 0.715, 1)
                    + pivot(14 * peak),
                    0.067
                    + rise(14 * peak)
                    + (self.h + end) * follow
                    + (0.089 if self.knee else 0.156) * arc(u, 0.617, 1),
                )
            )
            self.ankle_targets["R"] = b
            bent_leg(self.p, "R", b, unit(-0.097, -1, 0.088), 14 * peak, 0.065)

    def level(self, u, side):
        if self.down:
            return self.h if side == "L" else 0 if u > 0.9999 else None
        if side == "L":
            return 0 if u < 0.011 else self.h if u >= 0.47 else None
        return self.h if u > 0.99999 and not self.knee else 0 if u < 0.368 else None

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.level(u, side)

    def measure(self, u, p, ids, patches, pen, contact):
        for side, _ in SIDES:
            if self.level(u, side) == self.h:
                contact["top." + side] = (
                    abs(float(signed(p[ids["foot." + side]], self.pad).min())) * 1000
                )

    def camera(self, scene):
        frame_camera(
            scene,
            (-5.534, -3.421, 1.213) if self.down else (5.534, -2.431, 1.368),
            (0, -0.032, 0.956),
            4.496,
            66,
        )


class Landing(Step):
    balanced = "circuit"
    poses = (1, 18, 39)

    def setup(self):
        self.h = 0.263
        self.platform(-0.362, 0.489)

    def place(self, u):
        h = self.h

        self.ankle_targets = {}
        dip = window(u, 0.006, 0.168, 0.18, 0.288) + 0.82 * window(
            u, 0.361, 0.497, 0.519, 0.624
        )
        descend = ease(u, 0.726, 0.843)
        drop = window(u, 0.685, 0.798, 0.844, 0.978)
        step = ease(u, 0.654, 0.839)
        close = ease(u, 0.849, 0.993)
        # Parabolic flight of the hips; flex the knees to clear the leading edge.
        t = max(0, min(1, (u - 0.274) / 0.178))
        air = 4 * t * (1 - t)
        forward = ease(u, 0.239, 0.473)
        pitch = 36 * dip + 17 * air + 19 * drop
        self.p.set_pelvis(
            (
                0.061 * drop,
                0.234 - 0.542 * forward + 0.16 * dip + 0.357 * step + 0.185 * close,
                0.856 - 0.328 * dip + h * (t - descend) + 0.287 * air - 0.078 * drop,
            ),
            pitch_deg=pitch,
        )
        self.p.set_spine(head_pitch_deg=-0.53 * pitch)
        self.swing = (
            -34 * window(u, 0, 0.138, 0.169, 0.26)
            + 110 * window(u, 0.16, 0.316, 0.357, 0.492)
            - 20 * window(u, 0.401, 0.518, 0.537, 0.631)
            + 42 * drop
        )
        for side, s in SIDES:
            phase = step if s < 0 else close
            dy = ease(u, 0.325, 0.433)
            tilt = 20 * window(u, 0.221, 0.283, 0.366, 0.434)
            z = h * ease(u, 0.274, 0.354) + 0.22 * air
            if s < 0:
                z += 0.096 * arc(u, 0.65, 0.81) - h * ease(u, 0.728, 0.838)
            else:
                z += 0.097 * arc(u, 0.838, 0.969) - h * ease(u, 0.925, 0.996)
            a = Vector(
                (
                    s * 0.174,
                    0.201 - 0.512 * (dy - phase) + pivot(tilt),
                    0.067 + rise(tilt) + z,
                )
            )
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(0.19 * s, -1, 0.067), tilt, 0.09)

    def level(self, u, side):
        if u <= 0.274 or u >= (0.838 if side == "R" else 0.996):
            return 0
        if 0.452 <= u <= (0.65 if side == "R" else 0.838):
            return self.h

    def arms(self, u):
        for side, s in SIDES:
            Leap.swing(self, side, s, self.swing, 0.267)

    def camera(self, scene):
        frame_camera(scene, (5.576, -2.267, 1.492), (0, -0.116, 1.114), 5.259, 66)
