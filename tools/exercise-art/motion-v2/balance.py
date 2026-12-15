"""Asymmetric lower body, staggered supports and travelling steps."""

from math import cos, pi, radians, sin

from batch_templates import Dumbbells, Lunge, bent_leg, pose_matrix, ramp, unit
from mathutils import Vector
from rigging import SIDES
from studio import frame_camera, update


def choose_balance(ex):
    p = ex.params
    # Windmills also carry side_bend in the catalogue, but keep the load overhead.
    if ex.motion == "躯干侧屈" and p.get("core_variant") == "side_bend":
        return Single
    if ex.motion == "髋铰链":
        if p.get("load_count") == 1:
            return Single
        if p.get("stance") == "single_leg":
            return Balance
    if p.get("lower_variant") == "pistol" or ex.motion == "登阶/下阶":
        return Balance
    if (
        p.get("foot_contact") == "rear_on_bench"
        or p.get("step_direction") in ("walking", "cross")
        or p.get("step_direction") == "lateral"
        and p.get("load_position") == "between_legs"
    ):
        return Stride
    return None


class Balance(Dumbbells):
    leg_motion = True

    def setup(self):
        self.kind_of = self.params.get("lower_variant", self.params.get("core_variant"))
        self.pistol = self.kind_of == "pistol"
        if self.kind_of == "good_morning":
            self.measure = self.shoulder_contact
            self.check_lengths = True
        self.step = self.ex.motion == "登阶/下阶"
        self.high = "high_box" in self.params.get("modifiers", [])
        self.free = (
            self.pistol or self.step or self.params.get("stance") == "single_leg"
        )
        self.kick = self.params.get("stance") == "kickstand"
        self.sidebend = self.kind_of == "side_bend"
        if self.sidebend:
            self.balanced = "circuit"
            # The unloaded side raises the torso back to vertical.
            self.sides = ("R",)
            self.poses = (1, 32, 68)
        if self.free:
            self.fixed["R"] = False
            self.ankles["L"].x = 0.084
        if self.step:
            self.height = 0.38 if self.high else 0.17
            self.foot_floor["L"] = self.height
            self.ankles["L"] = Vector((0.105, -0.399, self.height + 0.067))
            self.gear.platform(
                self.height,
                -0.509 if self.high else -0.485,
                (0.67, 0.335 if self.high else 0.4),
            )
        if self.kick:
            # L is the working hip. Keep the contralateral load on R.
            self.sides = ("R",)
            self.sample_metrics = self.support_metrics
            self.ankles["L"].y = -0.112
            self.ankles["R"].y = 0.13
            self.ankles["R"].z = 0.137
        if self.kind_of == "swing":
            for s, d in SIDES:
                self.ankles[s].x = d * 0.321
            self.poses = (1, 16, 38)
        if self.pistol:
            self.ankles["L"].z = 0.069
        else:
            self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        p = self.p
        tilt = 0
        if self.sidebend:
            u = (
                ramp(u / 0.35)
                - 1.35 * ramp((u - 0.35) / 0.4)
                + 0.35 * ramp((u - 0.75) / 0.25)
            )
        self.phase = u
        if self.step:
            x, y, z = (
                0.069 * u,
                0.017 - 0.37 * u,
                0.839 + self.height * u + (0.024 * u if self.high else 0),
            )
            tilt = 16 * sin(pi * u)
        elif self.pistol:
            x, y, z = 0.044, 0.022 + 0.134 * u, 0.866 - 0.558 * u
            tilt = 32 * u
        elif self.sidebend:
            x, y, z = 0, 0.037, 0.868
        else:
            t = sin(pi * u) ** 2 if self.kind_of == "swing" else u
            x, y, z = (
                (0.053 if self.free else 0.044 if self.kick else 0),
                0.033 + 0.18 * t,
                0.86,
            )
            tilt = (61 if self.kind_of == "swing" else 77) * t
        p.set_pelvis((x, y, z), pitch_deg=tilt)
        if not (self.pistol or self.step or self.sidebend):
            side = "L"
            d = p.bone_world_head("upperleg01." + side) - self.ankles[side]
            reach = (p.upper_leg_len + p.lower_leg_len) * (
                0.967 if self.kind_of != "swing" else 0.94 - 0.11 * t
            )
            p.rig.location.z += (reach**2 - d.x**2 - d.y**2) ** 0.5 - d.z
            update()
        p.set_spine(
            side_y_deg=25 * u if self.sidebend else 0,
            head_pitch_deg=-tilt * 0.14,
            twist_z_deg=-22 * u if self.params.get("stance") == "cross_step" else 0,
        )
        for side, sign in SIDES:
            a = self.ankles[side].copy()
            angle = 24 if self.kick and side == "R" else 0
            if self.free and side == "R":
                hip = p.bone_world_head("upperleg01.R")
                if self.step:
                    a.y -= 0.727 * u**3.6 if self.high else 0.375 * u**2
                    a.z += self.height * u + (
                        0.465 * u * u + 0.014 * sin(pi * u)
                        if self.high
                        else 0.211 * sin(pi * u)
                    )
                elif self.pistol:
                    angle = -35 - 24 * u
                    a = hip + unit(-0.1, -1, -0.75 + 0.57 * u) * 0.8
                else:
                    angle = 10 + 59 * u
                    t = radians(15 + 72 * u)
                    a = hip + Vector((-0.039, 0.76 * sin(t), -0.76 * cos(t)))
            bent_leg(
                p,
                side,
                a,
                unit(-0.06, -0.17, 1)
                if self.pistol and side == "R"
                else unit(0.08 * sign, -1, 0.015),
                angle,
            )

    def foot_measurements(self, u, side):
        z = self.foot_floor[side]
        if side == "R" and self.free:
            z = (
                0
                if self.step and u < 0.001
                else self.height
                if self.step and not self.high and u > 0.999
                else None
            )
        return self.foot_anchors[side], z

    def arm_path(self, side, s, u):
        if self.kind_of == "good_morning":
            return None, None
        if self.kind_of == "swing":
            a = radians(22 - 57 * sin(pi * u) + 76 * u - 18 * max(0, 2 * u - 1) ** 2)
            return unit(0.069, -sin(a), -cos(a)), unit(
                -0.57, -sin(a + 0.22), -cos(a + 0.25)
            )
        if self.params.get("stance") == "cross_step":
            return unit(0.24 - 0.75 * u, -0.32 + 0.21 * u, -1), unit(
                -0.17 - 0.49 * u, -0.50 + 0.36 * u, -1
            )
        if self.kick:
            return unit(s * (0.32 - 0.18 * u), -0.22 + 0.22 * u, -1), unit(
                s * (0.08 - 0.53 * u), -0.32 + 0.42 * u, -1
            )
        if self.sidebend:
            u = self.phase
            return unit(s * (0.34 - 0.12 * u), -0.082, -1), unit(
                s * (0.12 - 0.08 * u), -0.12, -1
            )
        return unit(s * 0.3, -0.15 + 0.18 * u, -1), unit(s * 0.06, -0.31 + 0.43 * u, -1)

    def put_hand(self, side, sign, arm, fore, amount):
        if self.kind_of != "good_morning":
            return super().put_hand(side, sign, arm, fore, amount)
        from assemblies import RADIUS, THICKNESS, orient_prop
        from hand_grip import _palm_frame_in_wrist_local
        from rigging import palm_rotation, solve

        p = self.p
        shoulder = p.bone_world_head("upperarm01." + side)
        basis = pose_matrix(77 * amount)
        center = shoulder + basis @ Vector((-0.012, -0.006, 0.179))
        up = basis @ Vector((0, 0, 1))
        finger = basis @ unit(-0.822, 0.57, 0)
        rotation = palm_rotation(p.rig, side, up, finger, sign)
        _, v, w, c = _palm_frame_in_wrist_local(p.rig, side)
        wrist = center - rotation @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        item = self.gear.grips[side]
        orient_prop(item.carrier, center, up, finger)
        solve(p, side, wrist, rotation, basis @ unit(0.87, -0.57, -0.52))
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rotation.to_quaternion()
        return item.carrier, goal

    def support_metrics(self, p, ids):
        front = self.p.bone_world_head("foot.L")
        back = self.p.bone_world_head("foot.R")
        return {
            "stride_mm": (back.y - front.y) * 1000,
            "rear_heel_rise_mm": (back.z - front.z) * 1000,
            "loaded_side": next(iter(self.gear.grips)),
        }

    def shoulder_contact(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        holder = self.gear.grips["L"].carrier
        support = [
            o
            for o in holder.children
            if o.name.startswith(("Dumbbell head L.-1", "Dumbbell end L.-1"))
        ]
        gap = (
            min(
                float(signed(p[ids[z]], o).min())
                for z in ("trunk", "upper.L")
                for o in support
            )
            * 1000
        )
        contact["shoulder shelf"] = abs(gap)
        pen["shoulder shelf"] = max(0, -gap)

    def idle(self, side, sign):
        if self.sidebend:
            from rigging import palm_rotation, solve

            hip = self.p.bone_world_head("upperleg01." + side)
            rot = palm_rotation(
                self.p.rig, side, unit(0, 0.44, -1), unit(-sign * 0.23, -1, -0.44), sign
            )
            solve(
                self.p,
                side,
                hip + Vector((sign * (0.067 - 0.022 * self.phase), 0.023, 0.134)),
                rot,
                Vector((sign, 0.62, 0.08)),
            )
        elif self.kick:
            hip = self.p.bone_world_head("upperleg01." + side)
            self.p.pose_arm_relaxed(
                side,
                hip
                + pose_matrix(77 * self.phase) @ Vector((sign * 0.138, 0.007, 0.097)),
                (sign, 0.36, 0),
            )
        else:
            super().idle(side, sign)

    def camera(self, scene):
        if self.params.get("stance") == "cross_step":
            frame_camera(scene, (0.44, -5.52, 1.27), (0, 0, 0.86), 4.13, 67)
        elif self.kick:
            frame_camera(scene, (2.7, -4.87, 1.45), (0, 0, 0.85), 4.09, 67)
        elif self.kind_of == "swing":
            frame_camera(scene, (2.65, -4.95, 1.21), (0, -0.08, 0.87), 4.07, 67)
        elif self.sidebend:
            frame_camera(scene, (1.87, -5.35, 1.22), (0, 0, 0.87), 4.1, 67)
        elif self.step:
            frame_camera(scene, (5.4, -1.62, 1.25), (0, -0.21, 1.05), 4.69, 63)
        else:
            frame_camera(scene, (5.05, -2.46, 1.2), (0, 0.025, 0.86), 4.03, 65)


class Single(Balance):
    single_load = True


class Stride(Lunge):
    def setup(self):
        if self.params.get("step_direction") == "cross":
            self.action = "squat"
        self.direction = self.params["step_direction"]
        self.front_lift = False
        self.rear_lift = self.params.get("foot_contact") == "rear_on_bench"
        if self.rear_lift:
            self.ankles = {
                "L": Vector((0.112, -0.305, 0.069)),
                "R": Vector((-0.112, 0.48, 0.475)),
            }
            self.place(0)
            from variants import patch

            z = float(patch(self, "foot.R")[:, 2].min())
            self.foot_floor["R"] = z
            self.extra_contacts = {
                "rear support": (
                    "foot.R",
                    self.pf.pad(
                        "Split pad", (0.65, 0.29, 0.065), (0, 0.471, z - 0.0325)
                    ),
                )
            }
            self.pf.box(
                "Bench support", (0.14, 0.125, z - 0.065), (0, 0.48, (z - 0.065) / 2)
            )
        elif self.direction == "lateral":
            self.ankles = {s: Vector((d * 0.434, -0.035, 0.07)) for s, d in SIDES}
            self.fixed["R"] = False
        elif self.direction == "walking":
            self.balanced = "walk"
            self.fixed = dict.fromkeys(self.fixed, False)
            self.ankles = {s: Vector((d * 0.107, -0.055, 0.069)) for s, d in SIDES}
        else:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.ankles = {s: Vector((d * 0.122, -0.035, 0.069)) for s, d in SIDES}

    def stride(self, u):
        a = {s: v.copy() for s, v in self.ankles.items()}
        tilts = dict.fromkeys(a, 0)
        lift = dict(self.foot_floor)
        if self.rear_lift:
            tilts["R"] = 127
            return a, tilts, lift, (0, -0.02 - 0.052 * u, 0.815 - 0.266 * u), 11 * u
        if self.direction == "lateral":
            tilts["R"] = -52 * u
            a["R"].z += 0.008 * u
            return (
                a,
                tilts,
                lift,
                (0.323 * u, 0.033 + 0.13 * u, 0.752 - 0.285 * u),
                23 * u,
            )
        if self.direction == "cross":
            v = abs(u)
            side = "L" if u >= 0 else "R"
            stride = ramp(v / 0.5)
            dip = ramp((v - 0.34) / 0.66)
            a[side].x -= 0.33 * stride * (1 if u >= 0 else -1)
            a[side].y += 0.53 * stride
            lift[side] = 0.091 * sin(pi * stride)
            a[side].z += lift[side]
            return (
                a,
                tilts,
                lift,
                (
                    -0.136 * stride * (1 if u >= 0 else -1),
                    0.04 + 0.208 * stride,
                    0.86 - 0.078 * stride - 0.27 * dip,
                ),
                9 * dip,
            )
        half = (2 * u) % 1
        moving = "L" if u < 0.5 else "R"
        # Follow the pelvis with a tracking camera in a neutral, unmarked studio.
        step = ramp(half / 0.36) - ramp((half - 0.65) / 0.35)
        dip = ramp((half - 0.24) / 0.25) - ramp((half - 0.53) / 0.25)
        for s, ankle in a.items():
            ankle.y += (-0.306 if s == moving else 0.306) * step
            swing = half / 0.36 if s == moving else (half - 0.65) / 0.35
            if 0 < swing < 1:
                lift[s] = 0.079 * sin(pi * swing) ** 2
                ankle.z += lift[s]
        return a, tilts, lift, (0, 0.012, 0.862 - 0.081 * step - 0.277 * dip), 7 * dip

    def place(self, u):
        ankles, tilts, _, base, pitch = self.stride(u)
        self.ankle_targets = ankles
        self.p.set_pelvis(base, pitch_deg=pitch)
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                ankles[side],
                unit(s * (0.5 if self.direction == "lateral" else 0.08), -1, 0),
                tilts[side],
            )

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.stride(u)[2][side]

    def camera(self, scene):
        if self.direction in ("cross", "lateral"):
            frame_camera(
                scene,
                (0.22, -5.6, 1.37) if self.direction == "cross" else (1.9, -5.32, 1.05),
                (0, 0.05, 0.83),
                4.03,
                67,
            )
        else:
            super().camera(scene)
