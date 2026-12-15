"""Additional parameter-driven dumbbell setups and compound movement phases."""

from math import cos, pi, radians, sin

import numpy as np
from assemblies import RADIUS, THICKNESS, orient_prop
from batch_templates import UpperDumbbells, ramp, unit
from hand_grip import _palm_frame_in_wrist_local
from mathutils import Matrix, Vector
from qa_check import geometry, segmentation, signed
from rigging import SIDES, grip_axis, palm_rotation, solve
from studio import frame_camera
from upper import FreeUpper


def variant_for(ex):
    p = ex.params
    setup = p["body_setup"]
    kind = p.get("upper_variant")
    if (
        ex.motion in ("仰卧上拉", "立式推胸")
        or ex.motion == "三头伸展"
        and p.get("load_count") == 1
        and p["limb_mode"] == "bilateral"
    ):
        return SharedPress if p.get("load_count") == 1 else Sandwich
    if ex.motion == "前臂旋转":
        return Variations
    if ex.motion == "弯举" and (
        kind in ("cross_body", "concentration", "preacher")
        or p.get("support") == "wall_back"
        or p.get("grip") == "rotating"
    ):
        return Variations
    if ex.motion == "肩部平举" and (
        p.get("arm_path") == "diagonal"
        or p.get("rep_range") == "full"
        or "press_to_tilt" in p.get("modifiers", [])
    ):
        return Variations
    if ex.motion in ("过头推举", "三头伸展", "夹胸/飞鸟") and (
        kind in ("arnold", "tate") or setup == "prone" or p["grip"] == "rotating"
    ):
        return Variations
    if ex.motion == "组合动作" and p.get("phase_sequence", [None])[0] in (
        "curl",
        "upright_row",
    ):
        return Variations
    if (
        ex.motion in ("髋铰链", "深蹲", "弓步/分腿蹲", "登阶/下阶")
        or p.get("core_variant") == "side_bend"
    ):
        from balance import choose_balance

        return choose_balance(ex)
    from supported import support_for

    return support_for(ex)


def patch(self, region):
    sub = self.body.modifiers["Subdivision"]
    old, sub.levels = sub.levels, sub.render_levels
    mesh, pts = geometry(self.body)
    groups, _ = segmentation(self.body, mesh)
    sub.levels = old
    return pts[groups[region]]


def brace_thigh(pose):
    side, sign = "R", -1
    from freebody import rot as tilt

    m = tilt(-9, "Z") @ tilt(40) @ tilt(-6, "Y")
    finger = m @ unit(0, -1, 0)
    face = m @ unit(0, 0, -1)
    rot = palm_rotation(pose.rig, side, -finger.cross(face), finger, sign)
    knee = pose.bone_world_head("lowerleg01.R")
    wrist = knee + Vector((0.0262, 0.1788, 0.1766))
    solve(pose, side, wrist, rot, Vector((-0.5, 1, 0.3)))


def thigh_contacts(pose, p, ids, patches, pen, contact):
    leg = patches["leg.L"]
    joint = np.array(pose.bone_world_head("lowerarm01.L"))
    # Sample the olecranon across the upper arm and forearm skin seam.
    elbow = np.concatenate([p[ids["upper.L"]], p[ids["fore.L"]]])
    distal = elbow[np.linalg.norm(elbow - joint, axis=1) < 0.059]
    contact["elbow / inner thigh"] = 1000 * min(
        leg.bvh.find_nearest(v)[3] for v in distal
    )
    for part in ("fore.L", "upper.L", "hand.L", "fore.R", "hand.R"):
        for other in ("leg.L", "leg.R"):
            pen[part + " / " + other] = 1000 * patches[part].overlap(patches[other])
    # Keep both the palm and extended fingers supported. A heel of the
    # hand alone can touch the thigh with the fingers still floating.
    hand = p[ids["hand.R"]]
    reach = np.linalg.norm(hand - np.array(pose.bone_world_head("wrist.R")), axis=1)
    gap = patches["leg.R"].bvh.find_nearest
    for label, region in (
        ("brace / free hand", hand[reach < 0.108]),
        ("brace / fingers", hand[reach > 0.116]),
    ):
        contact[label] = 1000 * min(gap(v)[3] for v in region)


def preacher_rest(factory, elbow, thickness, name):
    # The triceps narrow towards the elbow. The board follows the skin
    # tangent at the distal upper arm, rather than the humeral axis.
    tilt = 30
    rotation = Matrix.Rotation(radians(tilt), 3, "X")
    n = rotation @ Vector((0, 0, 1))
    along = rotation @ Vector((0, -1, 0))
    center = (
        elbow + Vector((0.019, 0, 0)) - along * 0.054 - n * (0.0294 + thickness / 2)
    )
    return factory.pad(name, (0.136, 0.112, thickness), center, (tilt, 0, 0)), center, n


def check_preacher(pose, pad, p, ids, contact):
    elbow = np.array(pose.bone_world_head("lowerarm01.L"))
    pts = p[ids["upper.L"]]
    nearby = pts[np.linalg.norm(pts - elbow, axis=1) < 0.072]
    contact["distal arm / preacher"] = 1000 * abs(float(signed(nearby, pad).min()))


class Variations(UpperDumbbells):
    def setup(self):
        p = self.params
        self.variant = p.get("upper_variant")
        self.action = self.ex.motion
        self.posture = p["body_setup"]
        self.support = p["support"]
        self.axis = p.get("arm_path")
        self.sequence = p.get("phase_sequence", [])
        self.turn = self.action == "弯举" and self.grip == "rotating"
        self.extra_contacts = {}
        if self.sequence:
            self.poses = (1, 18 if self.sequence[0] == "curl" else 25, 38)
        if self.variant == "cross_body" and self.action == "弯举":
            self.balanced = tuple(
                ramp((f - 1) / 24) - ramp((f - 54) / 34) for f in range(1, 91)
            )
            self.poses = (1, 13, 25)
            self.check_lengths = True
            self.sample_metrics = self.curl_metrics
            self.measure = self.curl_contact
        if self.turn or self.axis == "diagonal":
            self.balanced = "circuit"
            self.poses = (1, 31, 47) if self.turn else (1, 32, 58)
        if self.posture == "supine" or self.variant == "arnold":
            super().setup()
            return
        self.base_xyz = (0, 0.04, 0.868)
        self.angle = 0
        if self.posture == "prone":
            self.pitch = self.angle = 90 - p["bench_angle_deg"]
            self.base_xyz = (0, 0.14, 0.84)
            self.ankles = {s: Vector((d * 0.158, 0.078, 0.076)) for s, d in SIDES}
        if self.posture == "seated":
            self.base_xyz = (0, 0.10, 0.535)
            self.angle = (
                33
                if self.variant == "concentration"
                else 24
                if self.action == "前臂旋转"
                else 2
            )
            self.ankles = {s: Vector((d * 0.182, -0.37, 0.067)) for s, d in SIDES}
        if self.support == "wall_back":
            self.base_xyz = (0, 0, 0.852)
            for a in self.ankles.values():
                a.y = -0.18
        if self.variant == "concentration":
            self.ankles = {s: Vector((d * 0.392, -0.463, 0.067)) for s, d in SIDES}
            from freebody import spread_hand

            spread_hand(self.p, "R", -1)
            self.skin_patches = ("leg.L", "leg.R")
            self.measure = self.inner_thigh_contact
            self.check_lengths = True
            self.balanced = tuple(
                ramp((f - 1) / 24) - ramp((f - 54) / 34) for f in range(1, 91)
            )
            self.poses = (1, 13, 25)
        if self.variant == "preacher":
            self.angle = 18
            self.base_xyz = (0, 0, 0.853)
        if "press_to_tilt" in p.get("modifiers", []):
            self.base_xyz = (0.125, 0.04, 0.838)
        self.calibrate_feet(lambda: self.place(0))
        if self.posture == "seated":
            self.seat()
        elif self.posture == "prone":
            self.chest_pad = FreeUpper.bench(self)
        elif self.support == "wall_back":
            torso = self.trunk_geometry()
            y = float(torso[:, 1].max())
            self.chest_pad = self.pf.pad(
                "Wall support", (0.42, 0.045, 1.8), (0, y + 0.023, 0.9)
            )

        if self.action == "前臂旋转" or self.variant == "preacher":
            self.fit_support()
        if "press_to_tilt" in p.get("modifiers", []):
            self.post()

    def post(self):
        self.idle("R", -1)
        pts = patch(self, "hand.R")
        x = float(pts[:, 0].min())
        pole = self.pf.box(
            "Hand support", (0.045, 0.16, 1.65), (x - 0.022, 0.01, 0.825)
        )
        self.extra_contacts["post"] = ("hand.R", pole)

    def idle(self, side, sign):
        if self.variant == "concentration":
            brace_thigh(self.p)
            return
        if "press_to_tilt" in self.params.get("modifiers", []):
            sh = self.p.bone_world_head("upperarm01." + side)
            self.p.pose_arm_relaxed(
                side, sh + Vector((-0.49, -0.045, -0.075)), (0, 0, -1)
            )
        else:
            super().idle(side, sign)

    def place(self, u):
        if self.variant == "concentration":
            from batch_templates import bent_leg

            self.p.set_pelvis(self.base_xyz, pitch_deg=37)
            self.p.set_spine(flex_x_deg=23.24, head_pitch_deg=-9)
            for side, s in SIDES:
                bent_leg(
                    self.p, side, self.ankles[side], unit(s * 0.53, -1, 0), 0, 0.105
                )
            return
        super().place(u)
        if self.variant == "cross_body":
            self.p.set_clavicle("L", -3 - 12 * u, 44 + 11 * u)
        if "press_to_tilt" in self.params.get("modifiers", []):
            self.p.set_pelvis(self.base_xyz, roll_deg=11)
            self.put_legs(self.ankles)

    def fit_support(self):
        from batch_templates import pose_matrix

        a, b = self.arm_path("L", 1, 0)
        p = self.p
        sh = p.bone_world_head("upperarm01.L")
        elbow = sh + a * p.upper_arm_len
        pole = elbow - sh
        solve(
            p,
            "L",
            elbow + b * p.lower_arm_len,
            palm_rotation(p.rig, "L", grip_axis(b, "supinated", 1), b, 1),
            pole,
        )
        if self.variant == "preacher":
            pad, top, _ = preacher_rest(self.pf, elbow, 0.056, "Elbow pad")
            self.extra_contacts["elbow pad"] = ("upper.L", pad)
            self.measure = self.preacher_contact
            back = top + Vector((0.037, -0.242, -0.309))
            self.pf.pad("Incline back", (0.229, 0.776, 0.061), back, (45, 0, 0))
            self.pf.pad(
                "Seat", (0.225, 0.299, 0.065), (back.x, back.y - 0.419, back.z - 0.277)
            )
            self.pf.box("Feet", (0.339, 0.808, 0.043), (back.x, back.y - 0.17, 0.0215))
            for dy, dz in ((-0.42, -0.30), (0.12, 0.06)):
                self.pf.box(
                    "Brace",
                    (0.062, 0.063, back.z + dz),
                    (back.x, back.y + dy, (back.z + dz) / 2),
                )
            return
        center = elbow + b * 0.106
        normal = pose_matrix(0) @ Vector((0, 0, 1))
        dist = (patch(self, "fore.L") - np.array(center)) @ np.array(normal)
        top = center + normal * (float(dist.min()) - 0.028)
        pad = self.pf.pad("Elbow pad", (0.17, 0.213, 0.056), top, (0, 0, 0))
        self.extra_contacts["elbow pad"] = ("fore.L", pad)
        self.pf.box(
            "Support column",
            (0.075, 0.085, top.z - 0.04),
            (top.x + 0.065, top.y - 0.024, (top.z - 0.04) / 2),
        )

    def handle_axis(self, f, s, u, axis):
        if self.variant == "cross_body":
            return (
                Matrix.Rotation(radians(-s * 58 * ramp((u - 0.17) / 0.81)), 3, f) @ axis
            )
        if self.action == "前臂旋转":
            return Matrix.Rotation(radians(s * 180 * u), 3, f) @ axis
        if self.grip == "rotating":
            if self.action == "夹胸/飞鸟":
                axis = grip_axis(f, "neutral", s, -1)
                a = 82 * u
            else:
                a = (
                    180 * (1 - ramp((u - 0.33) / 0.20) + ramp((u - 0.84) / 0.16))
                    if self.turn
                    else 180 * (1 - u)
                )
            return (
                Matrix.Rotation(
                    radians(s * a * (1 if self.action == "夹胸/飞鸟" else -1)), 3, f
                )
                @ axis
            )
        if self.sequence and self.sequence[0] == "curl":
            return (
                Matrix.Rotation(radians(s * 90 * ramp((u - 0.27) / 0.38)), 3, f) @ axis
            )
        if self.axis == "diagonal":
            return Vector((s * sin(self.yaw), cos(self.yaw), 0))
        return axis

    def preacher_contact(self, u, p, ids, patches, pen, contact):
        check_preacher(self.p, self.extra_contacts["elbow pad"][1], p, ids, contact)

    def inner_thigh_contact(self, u, p, ids, patches, pen, contact):
        thigh_contacts(self.p, p, ids, patches, pen, contact)
        self.curl_contact(u, p, ids, patches, pen, contact)

    def curl_contact(self, u, p, ids, patches, pen, contact):
        pen["curl forearm / trunk"] = patches["fore.L"].overlap(patches["trunk"]) * 1000
        pen["curl forearm / face"] = patches["fore.L"].overlap(patches["head"]) * 1000

    def curl_metrics(self, p, ids):
        from math import degrees

        elbow = self.p.bone_world_head("lowerarm01.L")
        wrist = self.p.bone_world_head("wrist.L")
        holder = self.gear.grips["L"].carrier
        cap = min(
            (
                obj.matrix_world.translation
                for obj in holder.children
                if obj.name.startswith("Dumbbell head")
            ),
            key=lambda pos: pos.x,
        )
        return {
            "elbow_y_mm": elbow.y * 1000,
            "elbow_x_mm": elbow.x * 1000,
            "wrist_x_mm": wrist.x * 1000,
            "handle_x_mm": holder.matrix_world.translation.x * 1000,
            "forearm_deg": degrees((wrist - elbow).angle(Vector((0, 0, 1)))),
            "inner_cap_mm": [v * 1000 for v in cap],
        }

    def correct_fold(self, body, pose, u, delta):
        """Keep the axilla continuous as the humerus crosses the ribcage."""
        if self.variant != "cross_body":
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
                if g.name.startswith("upperarm") and g.name.endswith(".L")
            }
            self.arm_influence = np.array(
                [sum(g.weight for g in v.groups if g.group in groups) for v in verts]
            )
        m = np.array(body.matrix_world)
        sh = np.array(pose.bone_world_head("upperarm01.L"))
        x, y, z = (co @ m[:3, :3].T + m[:3, 3] - sh).T
        area = (
            ramp(0.005, 0.035, -z)
            * ramp(0.215, 0.145, -z)
            * ramp(-0.152, -0.107, y)
            * ramp(0.078, 0.02, y)
            * ramp(-0.19, -0.144, x)
        )
        side = np.tanh((self.arm_influence - 0.44) * 7)
        amount = (
            side
            * area
            * ramp(0.04, 0.38, u)
            * np.clip(0.012 - side * (x - 0.60 * y + 0.027) * 0.86, 0, 0.043)
        )
        direction = (
            body.matrix_world.inverted().to_3x3() @ Vector((1, -0.60, 0)).normalized()
        )
        body.crazyspace_eval(graph, bpy.context.scene)
        try:
            for i in np.flatnonzero(abs(amount) > 0.00001):
                delta[i] += body.crazyspace_displacement_to_original(
                    vertex_index=int(i), displacement=direction * float(amount[i])
                )
        finally:
            body.crazyspace_eval_clear()

    def arm_path(self, side, s, u):
        if self.action == "前臂旋转":
            return unit(s * 0.26, -0.45, -1), unit(0, -1, -0.03)
        if self.action == "弯举":
            if self.variant == "concentration":
                a = radians(12 + 108 * u)
                contact = -0.019 + 0.020 * sin(pi * u) ** 0.7 - 0.034 * (1 - u) ** 10
                return unit(-s * 0.025, contact, -1), unit(-s * 0.37, -sin(a), -cos(a))
            if self.variant == "preacher":
                a = radians(53 + 97 * u)
                return unit(s * 0.21, -1, -1), unit(-s * 0.05, -sin(a), -cos(a))
            if self.variant == "cross_body":
                # The elbow stays in a fixed frontal plane. Only the upper arm
                # adducts a little, as the forearm folds towards the sternum.
                a = radians(23 + 147 * u)
                sh = self.p.bone_world_head("upperarm01." + side)
                elbow_y = -0.202 - sh.y
                lateral = 0.246 - 0.166 * ramp(u / 0.965) - s * sh.x
                length = self.p.upper_arm_len
                arm = Vector(
                    (
                        s * lateral,
                        elbow_y,
                        -((length**2 - elbow_y**2 - lateral**2) ** 0.5),
                    )
                )
                toward = 0.498 * ramp(u / 0.73) - 0.111 * ramp((u - 0.73) / 0.27)
                return arm.normalized(), unit(-s * toward, -sin(a), -cos(a))
            if self.turn:
                u = ramp(u / 0.33) - ramp((u - 0.53) / 0.31)
            a = radians(24 + (92 if self.turn else 99) * u)
            return unit(s * 0.27, -0.225, -1), unit(
                -s * 0.09 * (1 - u), -sin(a), -cos(a)
            )
        if self.action == "肩部平举":
            if self.axis == "diagonal":
                rise = ramp(u / 0.34) - ramp((u - 0.66) / 0.34)
                self.yaw = radians(80 * ramp((u - 0.34) / 0.32)) * (
                    1 - ramp((u - 0.76) / 0.24)
                )

                def reach(a):
                    return unit(
                        s * sin(a) * cos(self.yaw),
                        -sin(a) * sin(self.yaw) - 0.13,
                        -cos(a),
                    )

                return reach(radians(20 + 70 * rise)), reach(radians(8 + 78 * rise))
            if "press_to_tilt" in self.params.get("modifiers", []):
                a = radians(8 + 91 * u)
                return unit(s * sin(a), -0.24, -cos(a)), unit(
                    s * sin(a - 0.11), -0.34, -cos(a - 0.11)
                )
            a = radians(21 + (69 if self.mode == "unilateral" else 169) * u)
            return unit(s * sin(a), -0.14, -cos(a)), unit(
                s * sin(a - 0.19), -0.28, -cos(a - 0.19)
            )
        if self.action == "夹胸/飞鸟":
            a = radians(2 + 89 * u)
            return unit(s * sin(a), -0.07, cos(a)), unit(
                s * sin(a - 0.34), -0.16, cos(a - 0.34)
            )
        if self.posture == "prone":
            return unit(s * (0.5 - 0.25 * u), -0.14 - 0.75 * u, -1 + 1.43 * u), unit(
                -s * 0.14, -0.95, 0.12 + 0.36 * u
            )
        if self.variant == "tate":
            return unit(s * (0.23 + 0.77 * u), -0.14, 1 - 0.59 * u), unit(
                -s * (0.1 + 0.87 * u), -0.19, 1 - 0.39 * u
            )
        if self.variant == "arnold":
            return unit(
                s * (0.16 + 0.58 * sin(3.14 * u)), -0.70 + 0.6 * u, -0.79 + 1.79 * u
            ), unit(-s * 0.135, -0.36 + 0.31 * u, 1)
        if self.sequence[0] == "curl":
            a = radians(20 + 104 * ramp(u / 0.48))
            v = ramp((u - 0.45) / 0.55)
            return unit(s * 0.232, -0.21, -1).slerp(unit(s * 0.28, -0.04, 1), v), unit(
                -s * 0.03, -sin(a), -cos(a)
            ).lerp(unit(-s * 0.12, 0, 1), v)
        lift = ramp(u / 0.32)
        press = ramp((u - 0.68) / 0.32)
        angle = radians(22 + 158 * ramp((u - 0.24) / 0.52))
        return unit(
            s * (0.34 + 0.66 * lift - 0.72 * press), -0.26, -1 + lift + press
        ), unit(-s * 0.12, -sin(angle), -cos(angle))

    def camera(self, scene):
        if self.posture == "supine":
            super().camera(scene)
        elif self.posture == "prone":
            frame_camera(scene, (4.8, -2.7, 1.32), (0, -0.2, 0.94), 4.65, 66)
        else:
            z = 0.88 if self.posture == "seated" or self.action == "弯举" else 1.065
            frame_camera(
                scene,
                (4.54, -2.68, 1.53)
                if self.variant == "preacher" or self.sequence
                else (0, -5.57, 1.24)
                if self.variant == "cross_body"
                else (2.89, -4.8, 1.38),
                (0, 0, z),
                4.6 if z > 1 else 4.16,
                66,
            )


class SharedPress(UpperDumbbells):
    common_load = True

    def shared_path(self, sh, u):
        self.bell.rotation_mode = "QUATERNION"
        if self.action == "立式推胸":
            theta = 0
            offset = Vector((0, -0.28 - 0.195 * u, -0.14 + 0.025 * u))
        elif self.action == "仰卧上拉":
            theta = -98 * u
            offset = Matrix.Rotation(radians(theta), 3, "X") @ Vector((0, -0.06, 0.471))
        else:
            theta = -113 * u - 16
            offset = Vector((0, 0.023, 0.205 + 0.049 * (1 - u) ** 2)) + Matrix.Rotation(
                radians(theta), 3, "X"
            ) @ Vector((0, 0, 0.229))
        self.bell.rotation_quaternion = Matrix.Rotation(
            radians(theta), 3, "X"
        ).to_quaternion()
        self.bell.location = sh + offset

    def cup_pole(self, s):
        if self.action == "立式推胸":
            return s * 2.35, 0.30, -1
        if self.action == "仰卧上拉":
            return s * 1.45, 0.04, -0.18
        return s * 0.36, -0.75, 0.64


class Sandwich(UpperDumbbells):
    def arm_path(self, side, s, u):
        return None, None

    def put_hand(self, side, sign, arm, fore, amount):
        axis = Vector((0, 0, 1))
        forward = Vector((0, -1, 0))
        rot = palm_rotation(self.p.rig, side, axis, forward, sign)
        _, v, w, c = _palm_frame_in_wrist_local(self.p.rig, side)
        sh = self.p.bone_world_head("upperarm01." + side)
        center = Vector((sign * 0.049, sh.y - 0.255 - 0.33 * amount, sh.z - 0.088))
        wrist = center - rot @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        item = self.gear.grips[side]
        orient_prop(item.carrier, center, axis, forward)
        solve(self.p, side, wrist, rot, Vector((sign * 1.08, 0.36, -1)))
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()
        return item.carrier, goal
