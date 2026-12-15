"""Ground contacts and supported rows. All lengths are in world metres."""

from math import cos, radians, sin

import numpy as np
from batch_templates import UpperDumbbells, bent_leg, pose_matrix, unit
from mathutils import Matrix, Vector
from rigging import SIDES
from studio import frame_camera
from upper import FreeUpper
from variants import patch


def support_for(ex):
    p = ex.params
    if (
        ex.motion == "划船"
        and p["body_setup"] == "prone"
        and (p["limb_mode"] == "unilateral" or p.get("bench_incline") == "flat")
    ):
        return SupportedRow
    if ex.motion in ("死虫式", "超人式") or p["body_setup"] == "seated_floor":
        return Floor
    if ex.motion in ("躯干旋转", "仰卧起坐"):
        return FloorLoad

    if p["body_setup"] in ("side_lying", "side_plank"):
        return Side
    if (
        ex.motion == "腿弯举"
        or ex.motion == "踝部屈伸"
        and p.get("body_setup") == "seated"
        and p.get("load_count") == 1
    ):
        from ankle import Pinch

        return Pinch
    if ex.motion == "踝部屈伸" and (
        p["body_setup"] == "seated"
        or p["limb_mode"] == "unilateral"
        and p.get("load_count") == 1
    ):
        from ankle import Raise

        return Raise
    from compound import choose

    return choose(ex)


class SupportedRow(UpperDumbbells):
    def setup(self):
        self.flat = self.params.get("bench_incline") == "flat"
        self.posture = "prone"
        self.pitch = 90 if self.flat else 90 - self.params["bench_angle_deg"]
        self.place(0)
        if self.flat:
            z = float(patch(self, "trunk")[:, 2].min())
            self.chest_pad = self.pf.pad(
                "Raised bench", (0.28, 1.54, 0.065), (0, 0.122, z - 0.033)
            )
            for d in (-1, 1):
                self.pf.box(
                    "Trestle",
                    (0.175, 0.074, z - 0.065),
                    (0, 0.09 + d * 0.555, (z - 0.065) / 2),
                )
                self.pf.box("Brace", (0.5, 0.133, 0.033), (0, 0.09 + d * 0.555, 0.0165))
            self.foot_floor = dict.fromkeys(self.fixed, None)
        else:
            for a in self.ankles.values():
                a.x *= 1.7
            self.calibrate_feet(lambda: self.place(0))
            self.chest_pad = FreeUpper.bench(self)
            self.extra_contacts = {"free hand": ("hand.R", self.chest_pad)}

    def place(self, u):
        self.p.set_pelvis(
            (0, 0, 0.894) if self.flat else (0, 0.14, 0.84), pitch_deg=self.pitch
        )
        self.p.set_spine(head_pitch_deg=-9)
        if self.flat:
            for s, d in SIDES:
                bent_leg(
                    self.p,
                    s,
                    Vector((d * 0.121, 0.799, 0.875)),
                    unit(d * 0.07, -0.1, -1),
                    67,
                )
        else:
            self.put_legs(self.ankles)

    def idle(self, side, sign):
        pad = self.chest_pad
        pt = pad.matrix_world @ Vector((-0.235, 0.02, 0.042))
        self.p.pose_arm_relaxed(side, pt, (-1, 1, 0.2))

    def arm_path(self, side, s, u):
        if self.flat:
            return unit(s * (0.37 + 0.59 * u), 0.025 + 0.23 * u, -1 + 2.33 * u), unit(
                s * (0.28 + 0.49 * u), -0.125 - 0.68 * u, -1
            )
        return unit(s * 0.34, 0.05 + 0.63 * u, -1 + 1.55 * u), unit(
            s * 0.035, -0.09 + 0.31 * u, -1
        )

    def camera(self, scene):
        frame_camera(
            scene,
            (4.85, -3.22, 1.81) if self.flat else (5.24, -1.91, 1.58),
            (0, 0, 0.72 if self.flat else 0.78),
            4.36,
            65,
        )


class Floor(UpperDumbbells):
    def setup(self):
        self.action = self.ex.motion
        self.posture = self.params["body_setup"]
        self.variant = self.params.get("core_variant")
        self.angle = 0
        self.base_xyz = (0, 0, 0.122)
        self.zpress = self.posture == "seated_floor"
        self.prone = self.posture == "prone"
        self.floor_back = True
        self.foot_floor = {s: None for s, _ in SIDES}
        self.fixed = dict.fromkeys(
            self.fixed, self.zpress or self.variant in ("russian_twist", "sit_up")
        )
        self.support = self.params.get("support")
        self.heights = []
        for t in np.linspace(0, 1, 7):
            self.place(t)
            pts = patch(self, "trunk")
            self.heights.append(0.124 - float(pts[:, 2].min()))
        if self.zpress or self.variant in ("sit_up", "russian_twist"):
            self.place(0)
            for side, _ in SIDES:
                self.ankles[side].z += 0.001 - float(
                    patch(self, "foot." + side)[:, 2].min()
                )
                self.foot_floor[side] = 0
        if self.prone:
            self.pf.box("Wall stop", (0.65, 0.045, 0.36), (0, 0.908, 0.18))

    def place(self, u):
        t = abs(u)
        z = (
            float(np.interp(t, np.linspace(0, 1, 7), self.heights))
            if len(self.heights) == 7
            else 0.122
        )
        angle = (
            0
            if self.zpress
            else 90 - 17 * t
            if self.prone
            else -45
            if self.variant == "russian_twist"
            else -90 + 76 * t
            if self.variant == "sit_up"
            else -90
        )
        self.p.set_pelvis((0, 0, z), pitch_deg=angle)
        self.p.set_spine(
            twist_z_deg=u * 19 if self.variant == "russian_twist" else 0,
            head_pitch_deg=8 if angle < 0 else -8 if self.prone else 0,
        )
        for side, s in SIDES:
            hip = self.p.bone_world_head("upperleg01." + side)
            tilt = -58
            pole = unit(0.055 * s, -0.18, 1)
            if self.zpress or self.variant in ("sit_up", "russian_twist"):
                bent = self.variant == "russian_twist"
                if self.ankles[side].y > -0.2:
                    self.ankles[side] = Vector(
                        (
                            s * (0.308 if self.zpress else 0.135),
                            -0.471 if bent else -0.861 if self.zpress else -0.843,
                            0.071,
                        )
                    )
                a = self.ankles[side]
                if bent:
                    tilt = 0
            elif self.prone:
                a = Vector((s * 0.145, 0.795, 0.201 + 0.208 * t))
                tilt = 73
                pole = unit(0.05 * s, 0.1, -1)
            else:
                amount = max(0, -s * u)
                pole = unit(0, 0, 1)
                a = hip + Vector((0, -0.402 - 0.399 * amount, 0.39 - 0.402 * amount))
            bent_leg(self.p, side, a, pole, tilt)

    def arm_path(self, side, s, u):
        if self.zpress:
            return super().arm_path(side, s, u)
        if self.prone:
            return unit(s * 0.23, -1, 0.04 + 0.48 * u), unit(
                s * 0.07, -1, 0.02 + 0.42 * u
            )
        a = radians(84 * u)
        return unit(s * 0.23, sin(a), cos(a)), unit(
            s * 0.06, sin(a - 0.085), cos(a - 0.085)
        )

    def camera(self, scene):
        if self.variant == "russian_twist":
            frame_camera(scene, (0.64, -5.4, 3.22), (0, -0.03, 0.45), 3.54, 68)
        elif self.zpress:
            frame_camera(scene, (3.3, -4.5, 1.19), (0, -0.18, 0.72), 3.62, 65)
        else:
            frame_camera(scene, (5.48, -1.31, 1.86), (0, 0, 0.44), 4.41, 63)


class FloorLoad(Floor):
    common_load = True

    def shared_path(self, sh, u):
        if self.variant == "russian_twist":
            self.bell.location = sh + Vector((0.149 * sin(0.99 * u), -0.279, 0.195))
        else:
            self.bell.rotation_mode = "QUATERNION"
            self.bell.rotation_quaternion = pose_matrix(0).to_quaternion()
            self.bell.location = sh + Vector((0, -0.135, 0.451))

    def cup_pole(self, s):
        return (
            (s * 1.45, -0.15, -1)
            if self.variant == "russian_twist"
            else (s * 1.2, 0.27, -0.41)
        )


class Side(UpperDumbbells):
    def setup(self):
        self.action = self.ex.motion
        self.posture = self.params["body_setup"]
        self.plank = self.posture == "side_plank"
        self.hold = self.params.get("cycle") == "hold"
        self.incline = self.params.get("bench_angle_deg") or 0
        self.roll = -90 + (
            26.86
            if self.hold
            else 14.9
            if self.plank
            else self.incline or (16.7 if self.action == "肩袖旋转" else 10.13)
        )
        self.axis = Matrix.Rotation(radians(self.roll), 3, "Y")
        self.h = (
            0.64
            if self.incline
            else 0.465
            if self.hold
            else 0.333
            if self.plank
            else 0.18
        )
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.place(0)
        self.idle("R", -1)
        from qa_check import geometry

        _, p = geometry(self.body)
        if self.incline:
            normal = self.axis @ Vector((1, 0, 0))
            root = self.p.bone_world_head("root")
            center = root - self.axis @ Vector((0, 0, 0.25))
            pts = patch(self, "trunk")
            top = float(((pts - np.array(center)) @ np.array(normal)).min())
            center += normal * (top + 0.055)
            self.chest_pad = self.pf.pad(
                "Slope", (0.882, 0.37, 0.065), center, (0, self.incline, 0)
            )
            headrest = center + self.axis @ Vector((-0.133, 0, 0.865))
            self.pf.pad(
                "Head support", (0.272, 0.35, 0.063), headrest, (0, self.incline, 0)
            )
            self.pf.box(
                "Incline rail",
                (1.12, 0.063, 0.065),
                center + self.axis @ Vector((-0.19, 0, 0.42)),
                (0, self.incline, 0),
            )
            for x in [center.x - 0.27, center.x + 0.27]:
                z = center.z - (x - center.x) * 0.57735 - 0.052
                self.pf.box("Trestle", (0.07, 0.13, z), (x, 0, z / 2))
        else:
            self.h -= float(p[:, 2].min()) - 0.001
            self.place(0)
            self.idle("R", -1)
            self.surface_rest = (
                "hand.R" if self.hold else "fore.R" if self.plank else "upper.R"
            )

            self.ground_contacts = [self.surface_rest, "foot.R"]
            if not self.hold:
                self.pf.pad("Floor mat", (2.03, 0.81, 0.018), (0.01, -0.012, -0.009))

    def place(self, u):
        self.p.set_pelvis((0, 0, self.h), roll_deg=self.roll)
        if not self.plank and not self.incline:
            self.p.set_spine(side_y_deg=7)
        for s, d in SIDES:
            hip = self.p.bone_world_head("upperleg01." + s)
            target = hip + self.axis @ Vector(
                (
                    (
                        -0.055
                        if self.hold
                        else (-0.06 if self.action == "肩袖旋转" else -0.048)
                        if not self.plank and not self.incline
                        else 0.002
                    )
                    * d
                    + (0.09 if self.incline else 0),
                    0.027 if self.plank else 0.179,
                    -0.809 if self.plank else -0.693,
                )
            )
            if self.action == "肩袖旋转":
                target.z += 0.125 if d < 0 else 0.118
            self.p.pose_leg(
                s, target, (0, -1, 0), (0, -1, 0), self.axis @ Vector((0, 0, 1))
            )

    def idle(self, side, sign):
        sh = self.p.bone_world_head("upperarm01.R")
        if self.hold:
            from rigging import palm_rotation, solve

            solve(
                self.p,
                "R",
                sh + Vector((-0.069, 0.016, -0.458)),
                palm_rotation(
                    self.p.rig, "R", Vector((-1, 0, 0)), Vector((0, -1, 0)), -1
                ),
                Vector((1, 0.25, 0)),
            )
            return
        vec = (
            (0.016, -0.25, -0.239)
            if self.plank
            else self.axis
            @ Vector((0.038, -0.141, 0.233) if self.incline else (0.045, -0.082, 0.18))
        )
        if self.plank:
            from rigging import palm_rotation, solve

            solve(
                self.p,
                side,
                sh + Vector(vec),
                palm_rotation(self.p.rig, side, unit(-1, 0, 0), unit(0, -1, 0), -1),
                Vector((0.1, 0, -1)),
            )
            return
        self.p.pose_arm_relaxed(
            side,
            sh
            + (
                Vector((-0.255, 0.045, 0.21))
                if self.action == "肩袖旋转"
                else Vector(vec)
            ),
            (-0.9, -1, 0.36)
            if self.action == "肩袖旋转"
            else (0, 0, -1)
            if self.plank
            else (-0.33, -1, 0.19),
        )

    def arm_path(self, side, s, u):
        if self.hold:
            return unit(0.14, -0.18, 1), unit(-0.01, 0.03, 1)
        if self.action == "肩袖旋转":
            self.waist_contact = side
            a = radians(-11 + 92 * u)
            return unit(1, -0.15, -0.337), unit(0.19, -cos(a), sin(a))
        a = radians(
            (14 - self.incline if not self.plank else 0)
            + (118 if self.incline else 76) * u
        )
        return unit(cos(a), -0.12, sin(a)), unit(cos(a - 0.14), -0.27, sin(a - 0.14))

    def correct_fold(self, body, pose, u, delta):
        """Compress the two sides of the axillary fold without opening the skin."""
        if self.action != "肩袖旋转":
            return
        import bpy
        from corrective import ramp

        graph = bpy.context.evaluated_depsgraph_get()
        verts = body.data.vertices
        co = np.empty((len(verts), 3), np.float32)
        body.evaluated_get(graph).data.vertices.foreach_get("co", co.ravel())
        if not hasattr(self, "arm_influence"):
            groups = {
                g.index
                for g in body.vertex_groups
                if g.name.startswith(("upperarm", "lowerarm")) and g.name.endswith(".L")
            }
            self.arm_influence = np.array(
                [sum(g.weight for g in v.groups if g.group in groups) for v in verts]
            )
        m = np.array(body.matrix_world)
        sh = np.array(pose.bone_world_head("upperarm01.L"))
        x, y, z = (co @ m[:3, :3].T + m[:3, 3] - sh).T
        tilt = radians(6.57)
        x, z = cos(tilt) * x - sin(tilt) * z, sin(tilt) * x + cos(tilt) * z
        area = (
            ramp(0.01, 0.062, x)
            * ramp(0.30, 0.21, x)
            * ramp(0.134, 0.062, abs(y + 0.02))
            * ramp(0.10, 0.047, abs(z + 0.032))
        )
        side = np.tanh((self.arm_influence - 0.43) * 6)
        amount = (
            side
            * area
            * np.clip(
                0.016 - 0.017 * ramp(0.105, 0.16, x) - side * (z + 0.024 + 0.165 * x),
                0,
                0.052,
            )
        )
        direction = body.matrix_world.inverted().to_3x3() @ Vector(
            (sin(tilt), 0, cos(tilt))
        )
        body.crazyspace_eval(graph, bpy.context.scene)
        try:
            for i in np.flatnonzero(abs(amount) > 0.00001):
                delta[i] += body.crazyspace_displacement_to_original(
                    vertex_index=int(i), displacement=direction * float(amount[i])
                )
        finally:
            body.crazyspace_eval_clear()

    def handle_axis(self, f, s, u, axis):
        return Vector((1, 0, 0)) if self.action == "肩袖旋转" else Vector((0, 1, 0))

    def camera(self, scene):
        frame_camera(
            scene,
            (-0.18, -5.5, 0.94) if self.action == "肩袖旋转" else (1.23, -5.43, 1.75),
            (0, 0, 0.69 if self.incline or self.plank else 0.43),
            4.12,
            64,
        )
