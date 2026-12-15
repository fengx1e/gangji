"""Analytic rowing, elbow flexion and push-up templates."""

from math import atan2, cos, degrees, radians, sin, sqrt

import numpy as np
from assemblies import RADIUS, THICKNESS, Equipment, line, orient_prop
from checks import check
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Matrix, Vector
from qa_check import geometry, segmentation
from rigging import SIDES, bind, grip_axis, lock, palm_rotation, solve, wrist_goal
from studio import frame_camera, update


def lean(angle):
    return Vector((0, sin(radians(angle)), -cos(radians(angle))))


def grip_width(ex, pose):
    shoulder = (
        pose.bone_world_head("upperarm01.L") - pose.bone_world_head("upperarm01.R")
    ).length
    return (
        shoulder
        * {"narrow": 0.78, "shoulder": 1.02, "wide": 1.30, "extra_wide": 1.52}[
            ex.setting("grip_width", "shoulder")
        ]
    )


class FreeUpper:
    def __init__(self, scene, pose, body, ex):
        self.ex, self.p, self.body = ex, pose, body
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        params = ex.params
        self.mode = params["limb_mode"]
        if self.mode not in ("bilateral", "unilateral", "alternating"):
            raise ValueError("This template needs a supported side pattern")
        self.sides = ("L",) if self.mode == "unilateral" else ("L", "R")
        self.alternating = self.mode == "alternating"
        self.kind = params["equipment"]
        kit = {"dumbbell": "dumbbells", "barbell": "barbells", "cable": "cables"}.get(
            self.kind
        )
        if kit is None or ex.asset_group != kit:
            raise ValueError(
                f"Unsupported upper-body scene assembly {ex.asset_group}/{ex.scene}"
            )
        if not self.row and (
            params.get("upper_variant") not in ("standard", "spider")
            or "leg_drive" in params.get("modifiers", [])
        ):
            raise ValueError("This curl variant requires a separate drive path")
        self.grip = ex.setting(
            "grip", "neutral" if self.kind in ("dumbbell", "cable") else "supinated"
        )
        if self.grip not in ("neutral", "pronated", "supinated"):
            raise ValueError("握法需要独立的动态转腕或合持装配")
        self.support = params["support"]
        if (
            "strict" in params.get("modifiers", [])
            or params.get("bench_incline") == "flat"
            and self.row
            and self.support == "bench_chest"
        ):
            raise ValueError("当前装配缺少贴墙或架高平凳的固定点")
        if self.row and self.mode == "unilateral" and self.support == "bench_chest":
            raise ValueError("单臂胸托划船需要非工作手扶凳沿的独立接触约束")

        self.posture = params["body_setup"]
        self.pitch = 0
        self.chest_pad = None
        self.extra_contacts = {}
        self.brace = False
        self.rest_cord = None
        pose.reset_pose()
        pose.rig.rotation_mode = "QUATERNION"
        if (
            self.row
            and self.support in ("bench_hand", "bench_knee")
            and self.mode == "unilateral"
        ):
            self.table_brace()
        elif self.posture in ("hinge", "prone"):
            self.pitch = (
                48 if self.support == "none" else 90 - ex.setting("bench_angle_deg", 30)
            )
            if self.support not in ("none", "bench_chest"):
                raise ValueError("This row support assembly is not implemented")
            pose.set_pelvis((0, 0.14, 0.84), pitch_deg=self.pitch)
            self.stand((0.158, 0.078))
            if self.support == "bench_chest":
                self.chest_pad = self.bench()
        elif self.posture == "standing" and self.support == "none":
            stance = (
                0.195
                if self.kind == "dumbbell" and params.get("stance") == "shoulder_width"
                else 0.149
            )
            self.stand((stance, -0.023))
        else:
            raise ValueError("Unsupported stance/support for this rollout")
        self.width = grip_width(ex, pose) if self.kind == "barbell" else None
        if self.kind == "barbell" and self.mode == "bilateral":
            self.bar = self.gear.barbell(self.width)
        elif self.kind == "dumbbell":
            if ex.setting("load_count", len(self.sides)) != len(self.sides):
                raise ValueError("One dumbbell per displayed lifting hand is required")
            for side in self.sides:
                self.gear.dumbbell(side)
        elif (
            self.kind == "cable"
            and self.row
            and self.mode == "unilateral"
            and self.posture == "standing"
        ):
            if not ex.setting("attachment", "d_handle") == "d_handle":
                raise ValueError(
                    "Standing cable row currently implements a single handle"
                )
            z = {
                "waist": 1.02,
                "chest": 1.25,
                "high": 1.49,
                "low": 0.32,
                "overhead": 1.79,
            }[ex.setting("pulley_position", "chest")]
            self.gear.cable("L", (0.23, -1.20, z), 1)
        else:
            raise ValueError("Unsupported equipment or side mode")
        for side, _ in SIDES:
            if side in self.sides:
                apply_anatomical_grip(pose.rig, side, RADIUS, style="pulldown")
            elif not self.brace:
                sh = pose.bone_world_head("upperarm01." + side)
                pose.pose_arm_relaxed(
                    side, sh + Vector((-0.08, -0.04, -0.55)), (-0.4, 0.3, 0)
                )
        self.goals = {
            side: wrist_goal(pose, self.pf, side, g.target)
            for side, g in self.gear.grips.items()
        }
        self.anchors = {
            f"foot.{side}": lock(pose, self.pf, "foot." + side) for side, _ in SIDES
        }

    def table_brace(self):
        self.brace = True
        p = self.p
        pf = self.pf
        straddle = self.support == "bench_knee"
        p.set_pelvis((0.052, 0.133, 0.835), pitch_deg=68 if straddle else 64)
        ankle = 0.067
        for _ in range(2):
            p.pose_leg(
                "L",
                (0.21, 0.035 if straddle else 0.236, ankle),
                (0.15, -1, 0),
                (0.06, -1, 0),
            )
            if straddle:
                p.pose_leg(
                    "R",
                    (-0.27, 0.56, 0.63),
                    (-0.09, -0.48, -1),
                    (-0.04, 0.65, -0.76),
                    (0, 0.76, 0.65),
                )
            else:
                p.pose_leg("R", (-0.17, -0.07, ankle), (-0.14, -1, 0), (-0.06, -1, 0))
            _mesh, coords = geometry(self.body)
            chosen = (coords[:, 0] > 0.04) if straddle else np.ones(len(coords), bool)
            ankle -= float(coords[chosen, 2].min())
        z = 0.49
        y = -0.10 if straddle else -0.43
        span = 1.00 if straddle else 0.42
        if straddle:
            knee = p.bone_world_head("lowerleg01.R")
            mask = (
                (abs(coords[:, 1] - knee.y) < 0.065)
                & (abs(coords[:, 0] - knee.x) < 0.068)
                & (coords[:, 2] > 0.28)
            )
            z = float(coords[mask, 2].min()) + 0.001
        pad = pf.pad("Row support pad", (0.30, span, 0.058), (-0.32, y, z - 0.029))
        for sy in (-1, 1):
            loc = y + sy * span * 0.32
            pf.box(
                "Row bench column " + str(sy),
                (0.058, 0.066, z - 0.06),
                (-0.32, loc, (z - 0.06) / 2),
            )
            pf.box(
                "Row bench foot " + str(sy), (0.40, 0.086, 0.036), (-0.32, loc, 0.018)
            )
        rotation = palm_rotation(p.rig, "R", Vector((-1, 0, 0)), Vector((0, -1, 0)), -1)
        w = Vector((-0.289, -0.37 if straddle else -0.43, z + 0.035))
        for _ in range(2):
            solve(p, "R", w, rotation, Vector((-0.65, 0.55, 0.1)))
            _, xyz = geometry(self.body)
            scope = (
                (xyz[:, 0] < -0.205)
                & (xyz[:, 0] > -0.48)
                & (abs(xyz[:, 1] - w.y) < 0.15)
                & (xyz[:, 2] > z - 0.10)
                & (xyz[:, 2] < z + 0.11)
            )
            w.z += z - float(xyz[scope, 2].min())
        solve(p, "R", w, rotation, Vector((-0.65, 0.55, 0.1)))
        lock(p, pf, "wrist.R")
        self.extra_contacts["bench.hand.R"] = ("hand.R", pad)
        if straddle:
            self.extra_contacts["bench.knee.R"] = ("leg.R", pad)
        self.raised_support = straddle

    def foot_measurements(self, u, side):
        z = None if getattr(self, "raised_support", False) and side == "R" else 0
        return self.anchors["foot." + side], z

    def stand(self, stance):
        x, y = stance
        ankle = 0.076
        for _ in range(2):
            for side, s in SIDES:
                self.p.pose_leg(
                    side, (s * x, y, ankle), (s * 0.12, -1, 0), (s * 0.07, -1, 0)
                )
            _, pts = geometry(self.body)
            ankle -= float(pts[:, 2].min())

    def bench(self):
        shoulder = (
            sum((self.p.bone_world_head("upperarm01." + k) for k, _ in SIDES), Vector())
            / 2
        )
        axis = -lean(self.pitch)
        normal = Vector((0, cos(radians(self.pitch)), sin(radians(self.pitch))))
        center = shoulder - axis * 0.09
        sub = self.body.modifiers["Subdivision"]
        previous, sub.levels = sub.levels, sub.render_levels
        mesh, pts = geometry(self.body)
        ids, _ = segmentation(self.body, mesh)
        q = pts[ids["trunk"]] - np.array(center)
        sub.levels = previous
        use = (
            (abs(q @ np.array(axis)) < 0.175)
            & (abs(q[:, 0]) < 0.142)
            & (abs(q @ np.array(normal)) < 0.23)
        )
        depth = (q[use] @ np.array(normal)).min()
        center += normal * float(depth + 0.001)
        return self.gear.chest_bench(center, self.pitch)

    def path(self, side, sign, u):
        sh = self.p.bone_world_head("upperarm01." + side)
        a, b = self.p.upper_arm_len, self.p.lower_arm_len
        arm, fore = self.arm_path(u)
        if self.width:
            x = sign * 0.31
        else:
            x = sign * (0.46 if self.row else 0.35)
        arm = (Vector((x, 0, 0)) + arm * (1 - x * x) ** 0.5).normalized()
        elbow = sh + arm * a
        if self.width:
            # Modest elbow abduction clears the torso. Forearm converges toward the fixed grip width.
            lateral = (sign * self.width / 2 - elbow.x) / b
            fore = fore * (1 - lateral * lateral) ** 0.5 + Vector((lateral, 0, 0))
        wrist = elbow + fore * b
        axis = Vector((sign, 0, 0))
        if self.kind == "dumbbell":
            axis = grip_axis(fore, self.grip, sign)
        elif self.grip == "supinated":
            axis = -axis
        elif self.grip == "neutral":
            axis = Matrix.Rotation(radians(sign * 90), 3, fore) @ axis
        rotation = palm_rotation(self.p.rig, side, axis, fore, sign)
        _, v, w, c = _palm_frame_in_wrist_local(self.p.rig, side)
        offset = c + v * 0.004 + w * (RADIUS + THICKNESS)
        grip = wrist + rotation @ offset
        pole = elbow - sh
        return wrist, rotation, grip, axis, pole

    def sample(self, u):
        props = []
        for side, sign in SIDES:
            if side not in self.sides:
                continue
            amount = max(0, sign * u) if self.alternating else u
            wrist, rot, center, axis, pole = self.path(side, sign, amount)
            grip = self.gear.grips[side]
            if self.kind == "barbell":
                # Both tracks are mirror-symmetric. One rigid bar owns both grips.
                prop = grip.carrier
                prop.location = (0, center.y, center.z)
            else:
                prop = grip.carrier
                swivel_normal = (
                    (center - self.gear.cord[0])
                    if self.gear.cord
                    else rot @ _palm_frame_in_wrist_local(self.p.rig, side)[1]
                )
                if abs(swivel_normal.normalized().dot(axis.normalized())) > 0.99:
                    swivel_normal = Vector((0, 0, 1))
                orient_prop(prop, center, axis, swivel_normal)
            if prop not in props:
                props.append(prop)
            update()
            anchor = grip.target.matrix_world.translation
            # For the mirrored fixed bar, solve toward the actual grip point.
            wrist += anchor - center
            solve(self.p, side, wrist, rot, pole)
            goal = self.goals[side]
            goal.location = wrist - anchor
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = rot.to_quaternion()
            props.append(goal)
        if self.gear.cord:
            pulley, tip, cable, top, stack, return_cord, base = self.gear.cord
            update()
            point = tip.matrix_world.translation
            span = (point - pulley).length
            if self.rest_cord is None:
                self.rest_cord = span
            stack.location.z = base + span - self.rest_cord
            line(cable, pulley, point)
            line(return_cord, top, Vector((top.x, top.y, stack.location.z + 0.29)))
            props.extend((stack, cable, return_cord))
        update()
        return props

    def camera(self, scene):
        if self.gear.cord:
            frame_camera(scene, (4.3, 3.0, 0.85), (0, -0.62, 1.02), 5.0, 69)
        elif self.row and self.support == "bench_hand":
            frame_camera(scene, (5.3, -0.95, 1.18), (0, -0.04, 0.83), 4.0, 67)
        elif self.row:
            frame_camera(scene, (4.6, 2.9, 1.10), (0, -0.04, 0.88), 4.0, 67)
        else:
            frame_camera(scene, (3.2, -5.1, 0.78), (0, -0.04, 0.89), 4.35, 70)


class Row(FreeUpper):
    row = True

    def arm_path(self, u):
        if self.kind == "cable":
            return lean(-66 + 93 * u), lean(-81 - 5 * u)
        if self.kind == "dumbbell":
            # Bring the handle back alongside the ribs or hip as the elbow lifts.
            hip = self.ex.params["target"] == "hip"
            end = 111 if hip else 101 if self.support == "bench_chest" else 95
            return lean(6 + (end - 6) * u), lean(-7 + (27 if hip else 14) * u)
        return lean(12 + 59 * u), lean(-21 - 23 * u)


class Curl(FreeUpper):
    row = False

    def arm_path(self, u):
        return lean(-5 + 8 * u), lean(
            -31 - (76 if self.width or self.grip == "supinated" else 90) * u
        )


class Push:
    def __init__(self, scene, pose, body, ex):
        self.ex, self.p, self.body = ex, pose, body
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        self.alternating = False
        self.kind = "bodyweight"
        self.chest_pad = None
        self.support = ex.params["support"]
        close = (
            ex.asset_group == "dumbbells"
            and ex.params["equipment"] == "dumbbell"
            and ex.params.get("load_count") == 1
            and ex.params.get("grip_width") == "narrow"
            and self.support == "floor_mat"
        )
        if not close and ex.asset_group not in ("studio", "benches"):
            raise ValueError(
                f"Unsupported push-up scene assembly {ex.asset_group}/{ex.scene}"
            )
        if (
            (not close and ex.params["equipment"] != "bodyweight")
            or ex.params["limb_mode"] != "bilateral"
            or ex.params["upper_variant"] != "standard"
            or self.support not in ("floor_mat", "elevated_hands", "elevated_feet")
        ):
            raise ValueError(
                "Supported push-up variants are bilateral floor, hands-up and feet-up"
            )
        pose.reset_pose()
        pose.rig.rotation_mode = "QUATERNION"
        self.width = grip_width(ex, pose)
        self.high_hand = 0.36 if self.support == "elevated_hands" else 0
        if close:
            # A compact upright bell lets the heels of both palms bear on its
            # upper cap while the long fingers wrap down to the lower rim.
            self.width = 0.1394
            self.high_hand = 0.134
            self.radius = 0.08
            self.thickness = 0.023
            self.balanced = True
            self.check_lengths = True
            self.reach = 0.0294
            self.measure = self.compact_support
        self.on_dumbbell = close
        self.high_foot = 0.30 if self.support == "elevated_feet" else 0
        self.pad = None
        self.toe_y = 0.72
        self.ankle = 0.16 + self.high_foot
        self.plane = self.high_hand
        # Find the resting hip-to-shoulder axis in Body V3. The joints are
        # offset from the rig's vertical axis, so aligning only the rig would
        # leave the hips too high and the knees visibly bent.
        torso = (
            pose.bones["upperarm01.L"].head_local
            - pose.bones["upperleg01.L"].head_local
        )
        torso.x = 0
        self.rest_pitch = degrees(atan2(-torso.y, torso.z))
        self.span = torso.length + 0.989 * (pose.upper_leg_len + pose.lower_leg_len)
        z_start = (
            self.high_hand + 0.04 + 0.975 * (pose.upper_arm_len + pose.lower_arm_len)
        )
        self.y = self.toe_y - sqrt(self.span**2 - (z_start - self.ankle) ** 2) - 0.05
        if close:
            self.y += 0.095
            self.bottom = self.pf.cyl(
                "Dumbbell foot",
                self.radius,
                self.thickness,
                (0, self.y, self.thickness / 2),
                mat="plate",
                segs=64,
                bevel=0.001,
            )
            self.pf.cyl(
                "Dumbbell stem",
                RADIUS,
                self.high_hand - 2 * self.thickness,
                (0, self.y, self.high_hand * 0.5),
                mat="steel",
            )
            self.pad = self.pf.cyl(
                "Dumbbell palm support",
                self.radius,
                self.thickness,
                (0, self.y, self.high_hand - self.thickness / 2),
                mat="plate",
                segs=64,
                bevel=0.001,
            )
        elif self.high_hand:
            self.pad = self.gear.platform(self.high_hand, self.y - 0.045)
        if self.high_foot:
            self.pad = self.gear.platform(
                self.high_foot, self.toe_y - 0.055, (0.55, 0.32)
            )
        self.goals, self.targets, self.anchors = {}, {}, {}
        for side, s in SIDES:
            p = (s * self.width / 2, self.y, self.plane)
            self.targets[side] = self.pf.empty("Palm contact." + side, p)
            self.goals[side] = wrist_goal(pose, self.pf, side, self.targets[side])
        # Calibrate the initial open-hand skin and toe projection to the
        # platform tops, before freezing the exercise-specific contacts.
        self.hand_raise = {side: (0.06 if close else 0.028) for side, _ in SIDES}
        for _ in range(2):
            self.sample(0.0)
            _, points = geometry(body)
            for side, s in SIDES:
                selected = points[
                    (points[:, 0] * s > (0.0 if close else 0.05))
                    & (points[:, 1] < self.y + 0.055)
                ]
                if close:
                    from qa_check import signed

                    lo, hi = -0.08, 0.08
                    for _ in range(14):
                        dz = (lo + hi) * 0.5
                        if (
                            signed(selected + np.array((0, 0, dz)), self.pad).min()
                            < -0.0012
                        ):
                            lo = dz
                        else:
                            hi = dz
                    self.hand_raise[side] += hi
                else:
                    self.hand_raise[side] += self.high_hand - float(
                        selected[:, 2].min()
                    )
            self.ankle += self.high_foot - float(points[points[:, 1] > 0.46, 2].min())
        self.sample(0.0)
        self.anchors = {
            "foot." + side: lock(pose, self.pf, "foot." + side) for side, _ in SIDES
        }

    def sample(self, u):
        pose = self.p
        hand_z = self.high_hand
        a, b = pose.upper_arm_len, pose.lower_arm_len
        shoulder_z = hand_z + 0.04 + (a + b) * (0.975 - 0.55 * u)
        if self.on_dumbbell:
            # Compute the highest supported shoulder position from the
            # measured hand contacts without lengthening either forearm.
            sh_x = pose.bones["upperarm01.L"].head_local.x
            level = hand_z + self.hand_raise["L"]
            start = level + 0.46
            for _ in range(5):
                y = self.toe_y - sqrt(self.span**2 - (start - self.ankle) ** 2)
                span_y = self.y - self.reach - y
                start = level + sqrt(
                    0.4825**2 - (sh_x - self.width / 2) ** 2 - span_y**2
                )
            shoulder_z = start * (1 - u) + (hand_z + 0.247) * u
        shoulder_y = self.toe_y - sqrt(self.span**2 - (shoulder_z - self.ankle) ** 2)
        # Torso and pelvis form a line along the axis from toes to shoulders.
        foot = Vector((0, self.toe_y, self.ankle))
        shoulder = Vector((0, shoulder_y, shoulder_z))
        d = shoulder - foot
        pitch = degrees(atan2(-d.y, d.z))
        root = shoulder - d * 0.36
        pose.set_pelvis(root, pitch_deg=pitch - self.rest_pitch)
        pose.set_spine(head_pitch_deg=-11)
        sh = (
            sum((pose.bone_world_head("upperarm01." + k) for k, _ in SIDES), Vector())
            / 2
        )
        pose.rig.location += shoulder - sh
        update()
        for side, s in SIDES:
            orientation = radians(40)
            pose.pose_leg(
                side,
                (s * 0.12, self.toe_y, self.ankle),
                (s * 0.10, 0, -1),
                (0, -cos(orientation), -sin(orientation)),
                (0, -sin(orientation), cos(orientation)),
            )
            wrist = Vector(
                (s * self.width / 2, self.y, self.high_hand + self.hand_raise[side])
            )
            shift = Vector((0, self.reach if self.on_dumbbell else -0.047, 0))
            rotation = palm_rotation(
                pose.rig, side, Vector((s, 0, 0)), Vector((0, -1, 0)), s
            )
            if self.on_dumbbell:
                rotation = (
                    Matrix.Rotation(radians(64.8 * s), 3, "Z")
                    @ Matrix.Rotation(radians(-1.4 * s), 3, "Y")
                    @ Matrix.Rotation(radians(86.5), 3, "X")
                    @ rotation
                )
                from mathutils import Euler

                for digit in range(2, 6):
                    for segment, angle in enumerate((18, 6, 4), 1):
                        bone = pose.rig.pose.bones[f"finger{digit}-{segment}.{side}"]
                        bone.rotation_mode = "QUATERNION"
                        bone.rotation_quaternion = Euler(
                            (radians(angle), 0, 0)
                        ).to_quaternion()
            target = self.targets[side].location
            wrist -= shift
            pole = (
                Vector((s * (1.08 - 0.20 * u), 1, 0.149))
                if self.on_dumbbell
                else Vector((s * 0.78, 0.48, 0.02))
            )
            solve(pose, side, wrist, rotation, pole)
            goal = self.goals[side]
            goal.location = wrist - target
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = rotation.to_quaternion()
        return list(self.goals.values())

    def compact_support(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        for side, _ in SIDES:
            hand = p[ids["hand." + side]]
            pen["support forearm / trunk." + side] = (
                patches["fore." + side].overlap(patches["trunk"]) * 1000
            )
            contact["lower rim." + side] = (
                abs(float(signed(hand, self.bottom).min())) * 1000
            )
            wrist = self.p.bone_world_head("wrist." + side)
            fingertips = hand[(np.linalg.norm(hand - np.array(wrist), axis=1) > 0.132)]
            contact["tip / lower rim." + side] = 1000 * float(
                np.abs(signed(fingertips, self.bottom)).min()
            )
            radius = np.linalg.norm(hand[:, :2] - np.array((0, self.y)), axis=1)
            top = hand[
                (radius < self.radius - 0.003)
                & (hand[:, 2] > self.high_hand - self.thickness)
            ]
            if not len(top):
                raise ValueError("Palm missed upper face")
            contact["top face." + side] = (
                float(abs(top[:, 2] - self.high_hand).min()) * 1000
            )
        near = patches["hand.R"].bvh
        contact["hand spacing"] = 1000 * min(
            near.find_nearest(a)[3] for a in p[ids["hand.L"]]
        )

    def camera(self, scene):
        if self.on_dumbbell:
            from lever_frame import frame_station

            frame_station(scene, (5, -3.87, 0.5), (0, 0.015, 0.373), 77)
            return
        frame_camera(scene, (4.7, -2.4, 1.12), (0, 0.045, 0.43), 3.85, 67)


def build(scene, pose, body, exercise, out):
    from batch_templates import batch_constructor
    from dumbbell_motion import StrictCurl
    from variants import variant_for

    variant = variant_for(exercise) if exercise.asset_group == "dumbbells" else None
    if exercise.asset_group == "small_props":
        from portable import small_template

        constructor = small_template(exercise)
    elif exercise.asset_group == "posterior_support":
        from rear_frame import posterior_template

        constructor = posterior_template(exercise)
    elif exercise.asset_group == "sled_station":
        from sled_frame import sled_template

        constructor = sled_template(exercise)
    elif exercise.asset_group == "lower_lever":
        from lower_station import lower_template

        constructor = lower_template(exercise)
    elif exercise.asset_group == "smith_rack":
        from smith_frame import smith_template

        constructor = smith_template(exercise)
    elif exercise.asset_group == "lever_station":
        from lever_frame import machine_template

        constructor = machine_template(exercise)
    elif exercise.asset_group == "bodyweight_rack":
        from rack_frame import rack_template

        constructor = rack_template(exercise)
    elif exercise.asset_group == "benches":
        from bench_station import bench_constructor

        constructor = bench_constructor(exercise)
    elif exercise.asset_group == "cables":
        from pulley_body import cable_constructor

        constructor = cable_constructor(exercise)
    elif (
        exercise.asset_group == "studio"
        and exercise.params.get("equipment") == "bodyweight"
    ):
        from freebody import floor_constructor

        constructor = floor_constructor(exercise)
    elif exercise.asset_group == "barbells":
        from bar_motion import bar_constructor

        constructor = bar_constructor(exercise)
    elif variant:
        constructor = variant
    elif exercise.motion == "划船":
        constructor = Row
    elif (
        exercise.motion == "弯举"
        and exercise.asset_group == "dumbbells"
        and exercise.params["limb_mode"] == "bilateral"
        and exercise.params.get("grip") in ("supinated", "pronated")
        and exercise.params.get("support") in ("none", "bench_chest", "bench_back")
        and exercise.params.get("bench_incline") in (None, "upright")
        and exercise.params.get("upper_variant") == "standard"
    ) or (
        exercise.motion == "弯举"
        and exercise.asset_group == "dumbbells"
        and exercise.params.get("upper_variant") == "spider"
    ):
        constructor = StrictCurl
    elif exercise.motion == "弯举" and exercise.params["body_setup"] in (
        "standing",
        "prone",
    ):
        constructor = Curl
    elif exercise.motion == "俯卧撑":
        constructor = Push
    else:
        constructor = batch_constructor(exercise.motion)
    if constructor is None:
        raise ValueError(f"No motion entry for {exercise.motion}")
    template = constructor(scene, pose, body, exercise)
    control = bind(
        scene,
        pose,
        body,
        template.pf,
        template.sample,
        template.goals,
        template.alternating,
        isinstance(template, Push) or getattr(template, "open_palm", False),
        getattr(template, "balanced", False),
    )
    template.camera(scene)
    check(scene, pose, body, control, template, out)

    def side(frame):
        if getattr(template, "both_sides", False):
            return "both"
        if template.alternating:
            # Match the extended pose and material at the GIF boundary.
            first = frame <= 45 or frame == 90
            # The visible external oblique rotates the torso to the opposite side.
            if exercise.params.get("core_variant") in ("heel_touch", "russian_twist"):
                first = not first
            if getattr(template, "repeat_sweeps", False):
                first = template.balanced[frame - 1] >= 0
            return "L" if first else "R"
        if exercise.unilateral or exercise.params.get("limb_mode") == "unilateral":
            return "L"
        return "both"

    poses = (
        (1, 30, 59)
        if getattr(template, "balanced", False) == "tempo"
        else (1, 23, 68)
        if template.alternating or getattr(template, "balanced", False) == "walk"
        else (1, 19, 38)
        if getattr(template, "balanced", False)
        else (1, 16, 31)
    )
    return control, getattr(template, "poses", poses), 0.0, side
