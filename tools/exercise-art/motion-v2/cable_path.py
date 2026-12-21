"""High cable paths with shoulder external rotation or a near-fixed elbow."""

from math import cos, pi, sqrt

from batch_templates import bent_leg, unit
from mathutils import Vector
from pulley_body import PulleyBody
from qa_check import signed
from rigging import SIDES
from static_pose import solve_two_bone_ik
from studio import frame_camera, update
from upper import lean
from variants import patch


class ToFace(PulleyBody):
    def config(self):
        self.rod = self.attach == "straight_bar"
        self.knee = self.params["body_setup"] == "half_kneeling"
        self.sit = self.params["support"] == "floor_mat"
        if self.rod:
            self.half = 0.238
        self.rope_side = -1
        self.rope_length = 0.329
        self.forward = not self.rod and not self.sit and not self.knee
        if self.forward:
            self.rope_length = 0.158
            self.rope_side = 1
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 39)
            self.ankles["L"].y = 0.126
            self.ankles["R"].y = -0.28
        if self.knee or self.sit:
            self.z = 0.478 if self.knee else 0.115
            self.ground_contacts = ("leg.R",) if self.knee else ("trunk",)
            self.ankles = (
                {
                    "L": Vector((0.178, -0.419, 0.067)),
                    "R": Vector((-0.106, 0.413, 0.088)),
                }
                if self.knee
                else {side: Vector((s * 0.145, -0.781, 0.055)) for side, s in SIDES}
            )
            for _ in range(3):
                self.place(0.0)
                self.z += 0.0006 - float(
                    patch(self, self.ground_contacts[0])[:, 2].min()
                )
                for side in self.ankles:
                    self.ankles[side].z += 0.0005 - float(
                        patch(self, "foot." + side)[:, 2].min()
                    )

    def correct_fold(self, body, pose, u, delta):
        if not self.rod and u > 0.32:
            from cable_fold import elbow_relief

            elbow_relief(self, body, pose, delta)

    def place(self, u):
        height = self.z if self.knee or self.sit else 0.826 if self.forward else 0.859
        self.p.set_pelvis((0, 0.048, height))
        if self.knee or self.sit:
            self.ankle_targets = self.ankles
            for side, s in SIDES:
                back = self.knee and s < 0
                bent_leg(
                    self.p,
                    side,
                    self.ankles[side],
                    unit(0, 0, -1) if back else unit(0.014, -1, 0.494),
                    178 if back else -79 if self.sit else 0,
                    0.066,
                )
        else:
            self.feet(self.ankles, {})
        for side, _ in SIDES:
            self.p.set_clavicle(side, 1 + (10 if self.forward else 5) * u, 11 - 18 * u)
        update()

    def outlet(self, side):
        return (
            0,
            -1.247 if self.sit else -1.153,
            1.369 if self.knee else 1.078 if self.sit else 1.674,
        ), (0, -1, 0)

    def path(self, side, s, u):
        sh = self.joint("upperarm01", side)
        x = 0.255 if self.rod else 0.135 + (0.046 if self.forward else 0.068) * u
        delta = 0.119 if self.rod else 0.132
        z = (
            sh.z
            + delta
            + (0.095 if self.rod else -0.002 if self.forward else 0.054) * u
        )
        if self.sit:
            z += 0.039 * (1 - u)
        d = sqrt(0.48**2 - (s * x - sh.x) ** 2 - (z - sh.z) ** 2)
        wrist = Vector(
            (
                s * x,
                sh.y
                - d * (1 - u)
                - (0.176 if self.rod else 0.109 if self.forward else 0.212) * u,
                z,
            )
        )
        pole = unit(
            s,
            0.13 if self.forward else 0.623,
            1.86 if self.forward else 0.951 if not self.rod else 0.531,
        )
        elbow = solve_two_bone_ik(
            sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
        )
        finger = (wrist - elbow).normalized()
        axis = unit(s, 0, 0) if self.rod else unit(s * 0.406, 0.449, -1)
        if self.forward:
            from hand_grip import _palm_frame_in_wrist_local
            from rigging import palm_rotation

            start = palm_rotation(
                self.rig,
                side,
                unit(-s * 0.351, -0.551, -1),
                unit(-s * 0.19, -1, 0.223),
                s,
            )
            end = palm_rotation(
                self.rig,
                side,
                unit(-s * 0.517, -0.95, 0.143),
                unit(-s * 0.93, -0.375, 0.925),
                s,
            )
            turn = start.to_quaternion().slerp(end.to_quaternion(), u).to_matrix()
            axis = turn @ _palm_frame_in_wrist_local(self.rig, side)[0]
            return wrist + turn @ self.offsets[side], axis, turn, pole
        return self.hand_pose(side, s, wrist, pole, finger, axis)

    def camera(self, scene):
        frame_camera(
            scene,
            (5.91, 2.94, 1.612) if self.forward else (5.273, 4.671, 1.729),
            (0, -0.679, 0.589 if self.sit else 0.795 if self.knee else 0.874),
            4.891 if self.sit else 5.064,
            70,
        )


class Sweep(PulleyBody):
    def config(self):
        self.rod = self.attach == "straight_bar"
        self.deep = self.rod or any("屈髋" in t for t in self.ex.steps)
        self.rope_side = -1
        self.rope_length = 0.336
        if self.rod:
            self.half = 0.21
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 39)
            self.ankles = {
                side: Vector((s * 0.183, -0.035, 0.067)) for side, s in SIDES
            }

    def place(self, u):
        self.p.set_pelvis(
            (0, 0.171 if self.deep else 0.10, 0.812 if self.deep else 0.843),
            pitch_deg=30 if self.deep else 15,
        )
        self.p.set_spine(head_pitch_deg=-17 if self.deep else -8)
        self.feet(self.ankles, {})
        for side, _ in SIDES:
            self.p.set_clavicle(side, 4 - 9 * u, 9 - 7 * u)
        update()

    def outlet(self, side):
        return (0, -1.419, 1.971), (0, -1, 0)

    def path(self, side, s, u):
        start = 88 if self.rod else 112
        end = -0.5 if self.rod else -10 if self.deep else 7
        theta = start + (end - start) * u
        sh = self.joint("upperarm01", side)
        a = (lean(-theta) + Vector((s * 0.174, 0, 0))).normalized()
        b = lean(-theta - 11)
        if self.rod:
            x = (
                s * self.half - sh.x + s * 0.0167 - a.x * self.p.upper_arm_len
            ) / self.p.lower_arm_len
            b = b * sqrt(1 - x * x) + Vector((x, 0, 0))
            return self.segments(side, s, a, b, unit(s, 0, 0))
        dx = 0.018 + 0.21 * u if self.deep else 0.016
        a = (a + Vector((s * (dx * 0.37), 0, 0))).normalized()
        b = (b + Vector((s * (dx - 0.219), 0, 0))).normalized()
        axis = unit(0.27 * s, -b.z, b.y)
        return self.segments(side, s, a, b, axis)

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.rod and u > 0.99999:
            for side, s in SIDES:
                contact["thigh / bar." + side] = (
                    abs(
                        float(
                            signed(
                                p[ids["leg." + side]], self.gear.grips[side].surface
                            ).min()
                        )
                    )
                    * 1000
                )

    def camera(self, scene):
        frame_camera(scene, (6.361, 3.399, 1.652), (0, -0.695, 0.973), 5.728, 70)
