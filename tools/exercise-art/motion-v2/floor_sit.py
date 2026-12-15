"""Seated rotations and reclined leg paths."""

from math import cos, pi, radians, sin

import numpy as np
from bar_power import window
from batch_templates import bent_leg, unit
from free_core import Curl, peak
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Wiper(FreeBody):
    open_palm = True

    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.ground_contacts = ("hand.L", "hand.R")
        self.floor_back = True
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        for side, s in SIDES:
            spread_hand(self.p, side, s)

    def place(self, u):
        a = 76 * u
        lift = abs(sin(radians(a)))
        self.p.set_pelvis(
            (0.026 * u, 0, 0.036 + 0.101 * lift), pitch_deg=-90, roll_deg=a
        )
        self.p.set_spine(twist_z_deg=-a, head_pitch_deg=-7 + 17 * lift)
        self.rig.matrix_world = (
            rot(-15 * lift) @ self.rig.matrix_world.to_3x3()
        ).to_4x4()
        update()
        mid = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        self.rig.location += Vector((0, 0.4263, 0.107 - 0.008 * min(1, lift * 3))) - mid
        update()
        self.ankle_targets = {}
        m = rot(-15 * lift) @ rot(a, "Y")
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            ankle = hip + m @ unit(-s * 0.078, -0.112, 1) * 0.807
            self.ankle_targets[side] = ankle
            bent_leg(self.p, side, ankle, m @ unit(0.187 * s, 1, 0), -152, 0.016)
            from lateral_floor import tilt_sole

            tilt_sole(self, side, m)

    def arms(self, u):
        for side, s in SIDES:
            m = flat_frame(s, 87)
            self.palm(
                side,
                (0.678 * s, 0.416, 0.0274),
                unit(0.09 * s, 1, 0.16),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    def measure(self, u, p, ids, patches, pen, contact):
        for k in ("foot", "leg"):
            pen[k] = 1000 * patches[k + ".L"].overlap(patches[k + ".R"])
        contact["feet together"] = 1000 * min(
            patches["foot.R"].bvh.find_nearest(v)[3] for v in p[ids["foot.L"]][::10]
        )

    def camera(self, scene):
        frame_camera(scene, (0.42, -5.15, 4.01), (0, 0.203, 0.353), 4.38, 68)


class Twist(FreeBody):
    open_palm = True
    floor_back = True

    def setup(self):
        self.mat = self.pf.pad(
            "Exercise mat", (0.941, 1.321, 0.024), (0, -0.23, -0.012)
        )
        self.h = 0.067
        for side, s in SIDES:
            self.ankles[side] = Vector((s * 0.077, -0.633, 0.061))
            from hand_grip import CLOSED_GRIP_ANGLES_L, apply_anatomical_grip

            thumb, curl = (1.0, 1.15) if s > 0 else (0.52, 0.48)
            angles = {}
            for name, values in CLOSED_GRIP_ANGLES_L.items():
                rate = (
                    thumb
                    if name.startswith("finger1")
                    else curl
                    if name.startswith("finger")
                    else 1.0
                )
                angles[name] = tuple(x * rate for x in values)
            apply_anatomical_grip(self.rig, side, angles_override=angles)
        self.place(0)
        self.h += 0.0055 - float(patch(self, "trunk")[:, 2].min())
        for side, s in SIDES:
            self.ankles[side].z += 0.0006 - float(
                patch(self, "foot." + side)[:, 2].min()
            )

    def place(self, u):
        self.p.set_pelvis((0, 0, self.h), pitch_deg=-45)
        self.p.set_spine(
            flex_x_deg=11 * abs(u),
            twist_z_deg=90 * u,
            side_y_deg=-1 * u,
            head_pitch_deg=14,
        )
        for side, s in SIDES:
            self.p.set_clavicle(
                side, forward_deg=8 * max(0, -s * u), lift_deg=5 * max(0, -s * u)
            )
            bent_leg(self.p, side, self.ankles[side], unit(-0.061 * s, 0, 1), -31, 0.07)

    def arms(self, u):
        t = abs(u)
        # The right palm cups the closed left fist. Carry both frames as
        # one rigid clasp, keeping the outer knuckles just clear of the mat.
        m = rot(64 * u, "Z") @ rot(28 * u, "Y") @ rot(76 * t - 2)
        center = Vector(
            (0.258 * u, -0.065 + 0.104 * t, 0.48 - (0.3828 + 0.0037 * u) * t**1.5)
        )
        sep = Vector((0.07939, 0.0082195, -0.000109))
        for side, s in SIDES:
            wrist = center + s * (m @ sep)
            pole = unit(s * 1.1, 0.15, -0.52).lerp(
                unit(0, -1, -0.42) if s * u < 0 else unit(s, -1, -0.78), t
            )
            local = (
                rot(-51.073, "Z")
                if s > 0
                else rot(43.858, "Z") @ rot(0.507, "Y") @ rot(-1.518)
            )
            base = m @ local
            self.palm(
                side, wrist, pole, base @ unit(0, -1, 0), base @ unit(-s, 0, 0), True
            )

    def measure(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        contact["pelvis / mat"] = 1000 * abs(
            float(signed(p[ids["trunk"]], self.mat).min())
        )
        a = "hand.L"
        b = "hand.R"
        pen["palms"] = 1000 * patches[a].overlap(patches[b])
        contact["palms"] = 1000 * min(
            patches[a].bvh.find_nearest(v)[3] for v in p[ids[b]][::24]
        )
        for digit in range(1, 6):
            tip = self.rig.matrix_world @ self.p.pose[f"finger{digit}-3.R"].tail
            points = patches[b].xyz
            close = np.linalg.norm(points - np.asarray(tip), axis=1) < 0.014
            contact[f"clasp tip {digit}"] = 1000 * min(
                patches[a].bvh.find_nearest(v)[3] for v in points[close]
            )
        if abs(u) > 0.995:
            contact["floor tap"] = 1000 * min(
                abs(float(signed(p[ids[k]], self.mat).min())) for k in (a, b)
            )

    def camera(self, scene):
        frame_camera(scene, (1.77, -4.35, 2.66), (0, -0.128, 0.347), 3.28, 68)


class Mat(FreeBody):
    """Ankle paths referenced to hip centres with the torso touching the mat."""

    open_palm = True
    floor_back = True

    def setup(self):
        self.action = self.params["core_variant"]
        self.vee = self.params["body_setup"] == "seated"
        self.sit = self.action == "sit_up"
        self.over = self.action == "v_up"
        self.dead = self.action == "dead_bug"
        self.work_left = getattr(self, "working_arm", "L") == "L"
        self.hollow = self.action == "hollow"
        self.cross = False
        self.scissor = self.params.get("foot_contact") == "scissor"
        self.sides = self.action == "straight_leg_raise" and not self.vee
        self.lumbar = self.sides or self.hollow or self.dead
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.ankles = {side: Vector((s * 0.128, -0.552, 0.067)) for side, s in SIDES}
        if not self.sit:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.foot_floor = dict.fromkeys(self.fixed, None)
        if self.sides:
            for side, s in SIDES:
                spread_hand(self.p, side, s)
            self.ground_contacts = ("hand.L", "hand.R")
        if self.alternating:
            self.repeat_sweeps = True
            cycles = 2 if self.scissor else 3
            self.balanced = tuple(
                sin(2 * cycles * pi * f / 89) if f != 89 else 0.0 for f in range(90)
            )
            self.poses = (1, 12, 34) if self.scissor else (1, 8, 23)
        elif self.hollow or self.vee:
            self.balanced = tuple(window(i, 0, 18, 70, 89) for i in range(90))
            self.poses = (1, 10, 20)
        self.fit = []
        if not self.lumbar:
            for u in np.linspace(0.0, 1.0, 9):
                self.place(float(u))
                self.arms(float(u))
                self.fit.append(0.001 - float(patch(self, "trunk")[:, 2].min()))

    def spine(self, u):
        if self.lumbar:
            from mathutils import Euler

            # Fit the contact band of the evaluated back, from sacrum through L1.
            # In a hollow hold the thorax curls above it without lifting the waist.
            v = u if self.hollow else 0.0
            self.p.set_pelvis((0, 0, 0.0392), pitch_deg=-102.44 - 0.59 * v)
            self.p.set_spine(head_pitch_deg=-12.06 - 0.5 * v)
            angles = (
                -10.64 + 0.87 * v,
                10 - 0.34 * v,
                27.24 - 0.59 * v,
                -3.39 + 10.34 * v,
                -12.78 + 6.06 * v,
            )
            for i, a in enumerate(angles):
                self.p.pose[f"spine0{5 - i}"].rotation_quaternion = Euler(
                    (radians(a), 0, 0), "XYZ"
                ).to_quaternion()
            update()
            return
        lean = -90
        flex = 0
        nod = -10
        if self.vee:
            lean = -45 + 4 * u
            flex = 6 * u
            nod = 13
        elif self.hollow:
            flex = 25 * u
            nod = -10 + 16 * u
        elif self.over:
            lean += 44 * u
            flex = 28 * u
            nod = -10 + 17 * u
        elif self.sit:
            lean += 76 * u**1.27
            flex = 23 * sin(2.3 * u)
            nod = -10 + 19 * sin(2.7 * u)
        self.p.set_pelvis((0, 0, 0.036), pitch_deg=lean)
        self.p.set_spine(flex_x_deg=flex, head_pitch_deg=nod)
        if len(self.fit) == 9:
            self.rig.location.z += float(np.interp(u, np.linspace(0, 1, 9), self.fit))
            update()

    def place(self, u):
        self.spine(u)
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            if self.sit:
                bent_leg(
                    self.p, side, self.ankles[side], unit(0.025 * s, 0, 1), 0, 0.045
                )
                continue
            x = -s * 0.05
            if self.vee:
                angle = 4 + 24 * u
            elif self.hollow:
                angle = 2 + 9 * u
            elif self.over:
                angle = 2 + 61 * u
            elif self.alternating:
                angle = 11 + 7 * s * u
                if self.scissor:
                    x = s * (-0.041 + 0.29 * sin(pi * abs(u)) - 0.092 * abs(u))
                    angle = 18 + 13 * s * u
            else:
                angle = 3 + 83 * u
            thigh = 90 - angle
            shin = thigh
            if self.dead:
                t = u if (s < 0) == self.work_left else 0
                thigh = 80 * t
                shin = 90 + 2 * t
                x = 0.0
            a = (
                hip
                + unit(x, -sin(radians(thigh)), cos(radians(thigh)))
                * self.p.upper_leg_len
                + unit(x, -sin(radians(shin)), cos(radians(shin)))
                * self.p.lower_leg_len
            )
            if not self.dead:
                a = hip + (a - hip).normalized() * 0.807
            self.ankle_targets[side] = a
            pole = (
                unit(0.015 * s, cos(radians(thigh)), sin(radians(thigh)))
                if not self.dead
                else unit(0.026 * s, -0.04, 1)
            )
            bent_leg(
                self.p,
                side,
                a,
                pole,
                shin
                - (154 if self.dead or self.sides and not self.alternating else 125),
                0.025,
            )

    def arms(self, u):
        for side, s in SIDES:
            if self.sit:
                Curl.ear(self, side, s, 1.0)
            elif self.sides:
                m = flat_frame(s, 2)
                self.palm(
                    side,
                    (0.334 * s, 0.037, 0.0274),
                    unit(s, 0.19, 0.16),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )
            else:
                sh = self.joint("upperarm01", side)
                angle = (
                    168
                    if self.vee
                    else 90 - (83 * u if (s > 0) == self.work_left else 0)
                    if self.dead
                    else 2 + 140 * u
                    if self.over
                    else 2 + 16 * u
                )
                m = rot(angle)
                axis = m @ unit(-s * (0.108 * u if self.over else 0.014), 1, 0)
                self.p.pose_arm_relaxed(
                    side, sh + axis * 0.48, m @ unit(0.57 * s, 0, -0.35), unit(-s, 0, 0)
                )

    def measure(self, u, p, ids, patches, pen, contact):
        for k in ("foot", "leg"):
            pen[k] = 1000 * patches[k + ".L"].overlap(patches[k + ".R"])
        if self.lumbar:
            back = p[ids["trunk"]]
            for i in range(5):
                y = 0.045 + i * 0.033
                contact[f"lumbar strip {i}"] = 1000 * abs(
                    float(back[(back[:, 1] >= y) & (back[:, 1] < y + 0.033), 2].min())
                )
        for side, _ in SIDES:
            for k in ("leg", "foot"):
                pen["hand / " + k + "." + side] = 1000 * patches[
                    "hand." + side
                ].overlap(patches[k + "." + side])

    def camera(self, scene):
        target = (0, 0, 0.227)
        pos = (5.13, -1.71, 1.94)
        width = 4.13
        if self.sit:
            width = 3.28
            target = (0, 0, 0.361)
        if self.vee:
            width = 3.67
            target = (0, -0.127, 0.368)
        if self.dead:
            width = 4.52
        if self.over or self.hollow:
            width = 4.91
            target = (0, 0.056, 0.326)
        if self.alternating:
            pos = (3.34, -3.96, 3.25)
        if self.scissor:
            pos = (0.074, -2.79, 4.72)
        frame_camera(scene, pos, target, width, 68)


class Superman(Mat):
    balanced = peak()
    poses = (1, 14, 27)

    def spine(self, u):
        self.p.set_pelvis((0, 0, 0.13), pitch_deg=89)
        self.p.set_spine(flex_x_deg=-14 * u, head_pitch_deg=-8 + 6 * u)
        if len(self.fit) == 9:
            self.rig.location.z += float(np.interp(u, np.linspace(0, 1, 9), self.fit))
            update()

    def place(self, u):
        self.spine(u)
        self.ankle_targets = {}
        for side, s in SIDES:
            m = rot(-3.48 + 17.48 * u)
            a = self.joint("upperleg01", side) + m @ unit(-0.046 * s, 1, 0) * 0.807
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, m @ unit(0.033 * s, 0, -1), 135 + 35 * u, 0.04)

    def arms(self, u):
        for side, s in SIDES:
            m = rot(9.63 - 22.63 * u)
            sh = self.joint("upperarm01", side)
            self.p.pose_arm_relaxed(
                side,
                sh + m @ unit(s * 0.009, -1, 0) * 0.481,
                m @ unit(s * 0.75, 0, 0.39),
                m @ unit(0, 0, -1),
            )

    def camera(self, scene):
        frame_camera(scene, (4.98, 1.79, 3.38), (0, -0.081, 0.227), 4.81, 68)
