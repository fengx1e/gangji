"""Floor steps and hip hinges with phase-specific support contacts."""

from math import cos, radians, sin

from balance import Stride
from batch_templates import Dumbbells, Lunge, bent_leg, ramp, unit
from freebody import FreeBody
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update


class StrideBody(FreeBody):
    calibrate_feet = Dumbbells.calibrate_feet

    def steps(self, u):
        a, t, h, m = Lunge.steps(self, u)
        if self.lateral:
            a[m].x += (0.161 if m == "L" else -0.161) * ramp(abs(u) / 0.45)
        return a, t, h, m

    stride = Stride.stride

    def setup(self):
        self.direction = self.params["step_direction"]
        self.front_lift = self.rear_lift = False
        self.lateral = self.direction == "lateral"
        self.wide = self.lateral and self.mode == "unilateral"
        self.walk = self.direction == "walking"
        self.drive = "knee_drive" in self.params["modifiers"]
        self.turn = "rotate_torso" in self.params["modifiers"]
        self.posture = (
            "hips"
            if ("叉腰" in self.ex.steps[0] and "胸前" not in self.ex.steps[0])
            else "chest"
        )
        if self.drive:
            self.fixed["R"] = False
            self.ankles["L"] = Vector((0.097, -0.275, 0.067))
            self.foot_floor["R"] = None
        elif self.walk or self.wide:
            Stride.setup(self)
            if self.turn:
                self.poses = (1, 45, 87)
            if self.wide:
                for side, s in SIDES:
                    self.ankles[side].x = 0.497 * s
        else:
            Lunge.setup(self)
            if self.lateral:
                for side, s in SIDES:
                    self.ankles[side].x = 0.037 * s
            if self.direction not in ("none", "lateral") and not self.alternating:
                self.poses = (1, 17, 38)

    def travel(self, u):
        return 0.5 * u if self.turn else u

    def place(self, u):
        if self.drive:
            self.p.set_pelvis(
                (0.046 * u, 0.027 - 0.262 * u, 0.495 + 0.364 * u), pitch_deg=12 - 9 * u
            )
            b = Vector((-0.097, 0.346 - 0.753 * u, 0.127 + 0.368 * u))
            self.feet({"L": self.ankles["L"], "R": b}, {"R": 23 - 12 * u})
        elif self.lateral:
            if self.wide:
                a, t, _, _, _ = self.stride(u)
                shift = 0.322 * u
                z = 0.744 - 0.338 * u
                y = 0.022 + 0.162 * u
                angle = 21 * u
            else:
                a, t, _, m = self.steps(u)
                step = ramp(abs(u) / 0.45)
                v = ramp((abs(u) - 0.37) / 0.63)
                shift = (0.411 * step + 0.329 * v) * (1 if u >= 0 else -1)
                z = 0.862 - 0.118 * step - 0.319 * v
                y = 0.016 + 0.154 * v
                angle = 26 * v
            self.p.set_pelvis((shift, y, z), pitch_deg=angle)
            self.ankle_targets = a
            for side, s in SIDES:
                yaw = (
                    0.435
                    if self.wide
                    else 0.023 + 0.405 * ramp(abs(u) / 0.45)
                    if side == m
                    else 0.023
                )
                bent_leg(self.p, side, a[side], unit(s * 0.62, -1, 0), t[side], yaw)
        elif self.walk:
            Stride.place(self, self.travel(u))
            if self.turn:
                twist = 35 * (ramp((u - 0.395) / 0.102) - ramp((u - 0.512) / 0.108))
                self.p.set_spine(twist_z_deg=twist, head_yaw_deg=-twist * 0.27)
        else:
            if self.direction == "none":
                self.p.set_pelvis((0, -0.014, 0.8245 - 0.3335 * u), pitch_deg=6 * u)
                self.feet(self.ankles, {"R": 15}, 0.065)
            else:
                Lunge.place(self, u)

    def arms(self, u):
        if self.drive:
            for side, s in SIDES:
                a = radians(s * (40 - 85 * u))
                sh = self.joint("upperarm01", side)
                self.p.pose_arm_relaxed(
                    side,
                    sh
                    + Vector(
                        (
                            0.099 * s,
                            0.246 * (sin(a) - cos(a)),
                            -0.246 * (cos(a) + sin(a)),
                        )
                    ),
                    unit(0.43 * s, 1, -1),
                )
        else:
            basis = self.rig.matrix_world.to_3x3().normalized()
            if self.turn:
                across = (
                    self.joint("upperarm01", "L") - self.joint("upperarm01", "R")
                ).normalized()
                basis = (
                    Vector((1, 0, 0)).rotation_difference(across).to_matrix() @ basis
                )
            for side, s in SIDES:
                if self.turn:
                    c = (
                        self.joint("upperarm01", "L") + self.joint("upperarm01", "R")
                    ) * 0.5
                    self.palm(
                        side,
                        c + basis @ Vector((s * 0.035, -0.241, -0.062)),
                        basis @ unit(s * 0.92, 0.04, -1),
                        basis @ unit(0, -0.36, 1),
                        basis @ unit(-s, 0, 0),
                    )
                else:
                    self.loose(side, s, self.posture, basis)

    def measure(self, u, p, ids, patches, pen, contact):
        if self.posture != "chest" or self.drive:
            return
        pen["palms"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])
        if not self.lateral or self.wide:
            return
        contact["palms"] = 1000 * min(
            patches["hand.L"].bvh.find_nearest(v)[3] for v in p[ids["hand.R"]][::18]
        )
        if abs(u) < 1e-6:
            gap = p[ids["foot.L"], 0].min() - p[ids["foot.R"], 0].max()
            contact["feet together"] = 1000 * abs(float(gap))
            pen["feet together"] = 1000 * max(0, -float(gap))

    def foot_measurements(self, u, side):
        if self.drive:
            return self.foot_anchors[side], 0 if side == "L" or u <= 0.001 else None
        if self.wide or self.walk:
            return Stride.foot_measurements(self, self.travel(u), side)
        return Lunge.foot_measurements(self, u, side)

    def camera(self, scene):
        if self.lateral:
            frame_camera(scene, (1.2, -5.5, 1.06), (0, 0, 0.84), 4.42, 66)
        else:
            y = (
                -0.29
                if self.direction == "forward"
                else 0.28
                if self.direction == "backward"
                else -0.14
                if self.drive
                else 0
            )
            frame_camera(
                scene,
                (4.81, -2.52 if self.turn else -1.47, 1.02),
                (0, y, 0.839),
                4.18,
                67,
            )


class HingeBody(FreeBody):
    def setup(self):
        self.free = self.params["stance"] == "single_leg"
        self.good = self.params.get("lower_variant") == "good_morning"
        self.posture = (
            "ears"
            if self.good
            else "hips"
            if "扶在髋部" in "".join(self.ex.steps)
            else "sides"
        )
        if self.free:
            self.fixed["R"] = False
            self.foot_floor["R"] = None
            self.ankles["L"].x = 0.095

    def place(self, u):
        tilt = (
            82
            if self.good
            else 80
            if self.free
            else 73
            if self.posture == "hips"
            else 87
        ) * u
        self.p.set_pelvis(
            (
                0.039 if self.free else 0,
                0.03 + (0.157 if self.free else 0.233) * u,
                0.86,
            ),
            pitch_deg=tilt * 0.712,
        )
        d = self.joint("upperleg01", "L") - self.ankles["L"]
        r = (self.p.upper_leg_len + self.p.lower_leg_len) * (
            0.978 if self.good else 0.975 if self.free else 0.992 - 0.012 * u
        )
        self.rig.location.z += (r * r - d.x * d.x - d.y * d.y) ** 0.5 - d.z
        update()
        self.p.set_spine(flex_x_deg=tilt * 0.39, head_pitch_deg=-tilt * 0.1)
        a = {k: v.copy() for k, v in self.ankles.items()}
        if self.free:
            t = radians(22 + 66 * u)
            a["R"] = self.joint("upperleg01", "R") + Vector(
                (-0.046, 0.791 * sin(t), -0.791 * cos(t))
            )
        self.feet(a, {"R": 12 + 58 * u} if self.free else {})

    def arms(self, u):
        if self.good or self.free or self.posture == "hips":
            return super().arms(u)
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            distance = 0.095 - 0.0925 * u
            self.p.pose_arm_relaxed(
                side,
                sh + Vector((s * distance, -0.03 + 0.139 * u, -0.473)),
                unit(0.305 * s, 1, 0),
            )

    def camera(self, scene):
        frame_camera(
            scene,
            (4.79, -3.04, 1.11)
            if self.posture == "sides" and not self.free
            else (5.22, -1.86, 1.11),
            (0, 0.093 if self.free else -0.045, 0.842),
            4.29 if self.free else 4.18,
            66,
        )
