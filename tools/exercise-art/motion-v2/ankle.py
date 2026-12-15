"""Foot-held loads rotate around the ankle or knee, independently of the palms."""

from math import cos, radians, sin

from assemblies import Equipment
from batch_templates import UpperDumbbells, bent_leg, pose_matrix, unit
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Pinch:
    kind = "dumbbell"
    alternating = False
    balanced = True

    def __init__(self, scene, pose, body, ex):
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        self.body = body
        self.p = pose
        self.goals = {}
        pose.reset_pose()
        pose.rig.rotation_mode = "QUATERNION"
        self.seated = ex.motion == "踝部屈伸"
        self.low = ex.params["support"] == "floor_mat"
        self.chest_pad = None
        self.floor_back = self.low
        self.z = 0.534 if self.seated else 0.127 if self.low else 0.62
        self.x = 0.08
        self.targets = {}
        self.bell = self.pf.empty("Foot clamp")
        self.bell.rotation_mode = "QUATERNION"
        self.pf.cyl(
            "Dumbbell shaft", 0.011, 0.108, (0, -0.062, 0), (90, 0, 0), parent=self.bell
        )
        self.cheek = self.pf.cyl(
            "Dumbbell inner",
            0.041,
            0.035,
            parent=self.bell,
            rot=(90, 0, 0),
            mat="plate",
        )
        self.pf.cyl(
            "Dumbbell outer",
            0.041,
            0.035,
            (0, -0.124, 0),
            (90, 0, 0),
            parent=self.bell,
            mat="plate",
        )
        self.extra_contacts = {s + " bell": ("foot." + s, self.cheek) for s, _ in SIDES}
        for s, _ in SIDES:
            goal = self.pf.empty("Ankle." + s)
            goal.rotation_mode = "QUATERNION"
            self.targets[s] = goal
        if self.seated:
            from freebody import spread_hand

            for s, d in SIDES:
                spread_hand(self.p, s, d)
            self.skin_patches = ("leg.L", "leg.R")
            self.measure = self.dorsiflexion_contacts
            self.sample_metrics = self.toe_heights
        self.sample(0)
        if self.low:
            self.z += 0.002 - float(patch(self, "trunk")[:, 2].min())
        else:
            h = float(patch(self, "trunk")[:, 2].min())
            length, y = (0.292, 0.097) if self.seated else (0.74, -0.164)
            self.chest_pad = self.pf.pad(
                "Cushion", (0.325, length, 0.065), (0, y, h - 0.033)
            )
            self.pf.box(
                "Bench", (0.085, length * 0.68, h - 0.066), (0, y, (h - 0.066) / 2)
            )
            self.pf.box("Base", (0.49, length, 0.044), (0, y, 0.022))
        for _ in range(3):
            self.sample(0)
            dist = float(signed(patch(self, "foot.L"), self.cheek).min())
            self.x += 0.001 - dist
        if self.seated:
            # The standard disc sits under the bench. A narrow second disc
            # marks the actual heel contacts far in front of the seat.
            import bpy
            from studio import body_v3

            shadow = body_v3.make_eevee_contact_shadow_disc(
                scene, bpy.data.collections["FloorCol"]
            )
            shadow.name = "Heel contact"
            shadow.location.y = self.targets["L"].matrix_world.translation.y + 0.014
            shadow.scale = (self.x / 0.155, 0.44, 1)
            nodes = shadow.data.materials[0].node_tree.nodes
            falloff = next(n for n in nodes if n.type == "MAP_RANGE")
            falloff.inputs["To Min"].default_value = 0.40

    def sample(self, u):
        p = self.p
        p.set_pelvis((0, 0, self.z), pitch_deg=4 if self.seated else 90)
        p.set_spine(head_pitch_deg=0 if self.seated else -40 if self.low else -27)
        if self.seated:
            # The heel rolls on the pad of the calcaneus while the knee
            # stays nearly extended. Solve reach from ankle height each time.
            angle = -15 - 43 * u
            heel = 0.07555 - 0.0000071 * (angle + 40) ** 2
            hip = p.bone_world_head("upperleg01.L")
            length = 0.995 * (p.upper_leg_len + p.lower_leg_len)
            forward = (length**2 - (hip.z - heel) ** 2 - (self.x - hip.x) ** 2) ** 0.5
            a = Vector((0, hip.y - forward, heel))
        else:
            t = radians(24 + 82 * u)
            a = Vector((0, 0.413 + 0.387 * cos(t), self.z - 0.015 + 0.387 * sin(t)))
            angle = 74 + 24 + 82 * u
        for s, d in SIDES:
            ankle = a + Vector((d * self.x, 0, 0))
            pole = (
                unit(0.012 * d, -0.25, 0.8) if self.seated else unit(0.03 * d, 0.04, -1)
            )
            bent_leg(p, s, ankle, pole, angle)
            self.targets[s].matrix_world = (
                p.rig.matrix_world @ p.pose["foot." + s].matrix
            )
            if self.seated:
                from freebody import rot as tilt
                from rigging import palm_rotation, solve

                m = tilt(42)
                finger = m @ unit(0, -1, 0)
                normal = m @ unit(0, 0, -1)
                rotation = palm_rotation(p.rig, s, d * finger.cross(normal), finger, d)
                wrist = Vector((0.084 * d, -0.185, 0.6015))
                solve(p, s, wrist, rotation, Vector((0.94 * d, 0.27, -0.07)))
            else:
                sh = p.bone_world_head("upperarm01." + s)
                pos = (
                    (0.001 * d, -0.159, -0.094)
                    if self.low
                    else (0.071 * d, 0.16, -0.132)
                )
                p.pose_arm_relaxed(s, sh + Vector(pos), (d, 0.32, 0.018))
        rot = pose_matrix(angle)
        self.bell.rotation_quaternion = rot.to_quaternion()
        self.bell.location = a + rot @ Vector((0, -0.138, -0.021))
        update()
        return [self.bell, *self.targets.values()]

    def toe_heights(self, p, ids):
        result = {}
        for side, _ in SIDES:
            foot = p[ids["foot." + side]]
            tip = foot[foot[:, 1] < foot[:, 1].min() + 0.014]
            result["toe_z_mm." + side] = 1000 * float(tip[:, 2].mean())
        return result

    def dorsiflexion_contacts(self, u, p, ids, patches, pen, contact):
        for s, _ in SIDES:
            hand = p[ids["hand." + s]]
            leg = patches["leg." + s]
            contact["palm / thigh." + s] = 1000 * min(
                leg.bvh.find_nearest(v)[3] for v in hand
            )
            for part in ["hand.", "fore."]:
                pen[part + s + " / thigh"] = 1000 * patches[part + s].overlap(leg)

    def foot_measurements(self, u, side):
        return self.targets[side], 0 if self.seated else None

    def camera(self, scene):
        if self.seated:
            frame_camera(scene, (0.26, -5.4, 1.58), (0, -0.18, 0.66), 3.32, 67)
        else:
            frame_camera(
                scene,
                (4.95, -2.02, 1.28) if self.low else (5.22, 0.55, 0.88),
                (0, 0.025, 0.47 if self.low else 0.63),
                4.14,
                67,
            )


class Raise(UpperDumbbells):
    def setup(self):
        self.seated = self.params["body_setup"] == "seated"
        self.support = self.params["support"]
        self.posture = self.params["body_setup"]
        self.fixed = dict.fromkeys(self.fixed, False)
        self.extra_contacts = {}
        self.h = 0.115
        self.x = 0.16 if self.seated else 0.094
        self.y = -0.42 if self.seated else -0.038
        self.stop = self.gear.platform(self.h, self.y - 0.185, (0.54, 0.155))
        self.offsets = []
        self.place(0)
        if self.seated:
            self.seat()
        else:
            self.idle("R", -1)
            x = float(patch(self, "hand.R")[:, 0].min())
            self.extra_contacts["brace"] = (
                "hand.R",
                self.pf.pad("Wall", (0.05, 0.32, 1.6), (x - 0.025, -0.132, 0.8)),
            )
        for t in [0, 0.25, 0.5, 0.75, 1]:
            self.place(t)
            self.offsets.append(
                0.001 - float(signed(patch(self, "foot.L"), self.stop).min())
            )
        for side in ("L", "R") if self.seated else ("L",):
            self.extra_contacts["step." + side] = ("foot." + side, self.stop)

        if self.seated:
            self.surface = {side: [] for side, _ in SIDES}
            for t in (0, 0.25, 0.5, 0.75, 1):
                self.place(t)
                for side, sign in SIDES:
                    self.surface[side].append(self.thigh_level(side, sign))

    def thigh_level(self, side, sign):
        # Rest the lower cap on the distal thigh, just proximal to the knee.
        # The plate rim and the central cap have different diameters and depths.
        import numpy as np

        knee = self.p.bone_world_head("lowerleg01." + side)
        points = patch(self, "leg." + side) - np.array(knee)
        r = np.hypot(points[:, 0] - sign * 0.012, points[:, 1] - 0.022)
        levels = [
            points[r <= radius, 2].max() + height
            for radius, height in ((0.049, 0.1155), (0.024, 0.119))
        ]
        return float(max(levels)) + 0.00028

    def place(self, u):
        import numpy as np

        angle = -20 + 46 * u if not self.seated else -11 + 36 * u
        delta = (
            float(np.interp(u, [0, 0.25, 0.5, 0.75, 1], self.offsets))
            if len(self.offsets) == 5
            else 0
        )
        rise = 0.158 * sin(radians(angle)) + delta
        self.p.set_pelvis(
            (0, 0.073, 0.558) if self.seated else (0.078, 0.025, 0.861 + self.h + rise),
            pitch_deg=12 if self.seated else 0,
        )
        for s, d in SIDES:
            a = Vector(
                (
                    d * self.x,
                    self.y - 0.067 * sin(radians(angle)),
                    self.h + 0.071 + rise,
                )
            )
            if s == "R" and not self.seated:
                a += Vector((-0.048, 0.17, 0.114))
            bent_leg(self.p, s, a, unit(d * 0.11, -1, 0), angle)

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], None

    def arm_path(self, side, s, u):
        if self.seated:
            return unit(s * 0.27, -0.26, -1), unit(-s * 0.37, -1, 0.2 + 0.52 * u)
        return unit(0.31, -0.1, -1), unit(0.085, -0.12, -1)

    def idle(self, side, sign):
        sh = self.p.bone_world_head("upperarm01.R")
        self.p.pose_arm_relaxed("R", sh + Vector((-0.428, -0.154, -0.032)), (0, 0, -1))

    def camera(self, scene):
        frame_camera(
            scene,
            (4.52, -3.13, 1.03),
            (0, -0.1, 0.72 if self.seated else 0.95),
            3.35 if self.seated else 4.35,
            67,
        )

    def put_hand(self, side, sign, arm, fore, amount):
        if not self.seated:
            return super().put_hand(side, sign, arm, fore, amount)
        from assemblies import RADIUS, THICKNESS, orient_prop
        from hand_grip import _palm_frame_in_wrist_local
        from rigging import palm_rotation, solve

        f = Vector((0, -1, 0))
        axis = Vector((0, 0, 1))
        rot = palm_rotation(self.p.rig, side, axis, f, sign)
        _, v, w, c = _palm_frame_in_wrist_local(self.p.rig, side)
        item = self.gear.grips[side]
        knee = self.p.bone_world_head("lowerleg01." + side)
        import numpy as np

        height = np.interp(amount, (0, 0.25, 0.5, 0.75, 1), self.surface[side])
        center = knee + Vector((0.012 * sign, 0.022, float(height)))
        wrist = center - rot @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
        orient_prop(item.carrier, center, axis, f)
        solve(self.p, side, wrist, rot, Vector((sign * 1.23, 0.1, -1)))
        goal = self.goals[side]
        goal.location = wrist - center
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()
        self.extra_contacts["thigh." + side] = (
            "leg." + side,
            next(
                o
                for o in item.carrier.children
                if o.name.startswith("Dumbbell end") and o.location.x < 0
            ),
        )
        return item.carrier, goal
