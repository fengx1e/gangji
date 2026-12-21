"""Hip extension about a fixed shoulder support with a shared transverse dumbbell."""

from math import radians

import numpy as np
from assemblies import Equipment, Grip
from batch_templates import bent_leg, unit
from hand_grip import _palm_frame_in_wrist_local
from mathutils import Matrix, Vector
from qa_check import geometry, segmentation, signed
from rigging import SIDES, lock, palm_rotation, solve, wrist_goal
from studio import frame_camera, update


class HipExtension:
    balanced = True
    alternating = False
    kind = "dumbbell"

    def __init__(self, scene, pose, body, ex):
        self.crossed = ex.params["leg_shape"] == "figure_four"
        if self.crossed:
            self.skin_patches = ("leg.L", "leg.R", "foot.R")
        self.shift = 0.104 if self.crossed else 0.0
        if ex.params["load_count"] != 1:
            raise ValueError("髋部横置负重需要一只哑铃")
        self.floor_back = ex.params["lower_variant"] == "bridge"
        self.raised = ex.params["foot_contact"] == "bench" or self.crossed
        self.single = ex.params["limb_mode"] == "unilateral"
        # Clear the flexing thigh so it cannot carry the plate off the pelvis.
        self.load_offset = (
            0.002
            if self.crossed
            else 0.037
            if self.single
            else -0.026
            if self.raised
            else -0.067
        )
        if self.floor_back and self.raised:
            self.load_offset = 0.063
        self.body = body
        self.p = pose
        self.gear = Equipment(scene)
        pf = self.pf = self.gear.factory
        pose.reset_pose()
        pose.rig.rotation_mode = "QUATERNION"
        self.chest_pad = None
        self.base = 0 if self.floor_back else 0.40
        self.foot_z = (
            0.106
            if self.crossed
            else 0.084
            if self.floor_back and self.raised
            else 0.19
            if self.raised
            else 0
        )
        self.ankles = {
            side: Vector(
                (
                    sign * 0.145,
                    -0.666 if self.floor_back and self.raised else -0.45,
                    0.067 + self.foot_z,
                )
            )
            for side, sign in SIDES
        }
        if self.raised:
            self.gear.platform(self.foot_z, -0.49, (0.60, 0.38))
        if not self.floor_back:
            self.chest_pad = pf.pad(
                "Shoulder pad", (0.70, 0.25, 0.069), (0, 0.505, self.base - 0.0345)
            )
            for sign in (-1, 1):
                pf.box(
                    f"Bridge riser {sign}",
                    (0.072, 0.16, 0.33),
                    (sign * 0.246, 0.505, 0.165),
                )
        self.pivot = Vector((0, 0.403, self.base + 0.124))
        self.fit = []
        self.place(0)
        sub = body.modifiers["Subdivision"]
        previous, sub.levels = sub.levels, sub.render_levels
        mesh, coords = geometry(body)
        ids, _ = segmentation(body, mesh)
        for side, _ in SIDES:
            self.ankles[side].z += self.foot_z - float(
                coords[ids["foot." + side], 2].min()
            )
        # Fit the actual subdivided back patch to the pad through the full arc.
        samples = 21 if not (self.single or self.raised) else 11
        for u in np.linspace(0, 1, samples):
            self.place(u)
            for _ in range(2):
                _, pts = geometry(body)
                patch = pts[ids["trunk"]]
                contact = (
                    patch[:, 2] if self.floor_back else signed(patch, self.chest_pad)
                )
                offset = float(contact.min())
                self.p.rig.location.z += 0.0015 - offset
                update()
            # Solve the knees again at the corrected pelvis height. Otherwise
            # the thigh used for fitting moves when the feet are locked.
            self.legs()
            _, pts = geometry(body)
            hip = self.p.bone_world_head("root")
            # Lower the load to tangent contact with the hip crease. A box
            # spanning the entire abdomen would pick up unrelated high vertices.
            x = np.abs(pts[:, 0] - self.shift)
            center_y = hip.y + self.load_offset
            dy = pts[:, 1] - center_y
            radius = np.where(x < 0.077, 0.0145, 0.052)
            hit = (x < 0.135) & (np.abs(dy) < radius)
            top = pts[hit, 2] + np.sqrt(radius[hit] ** 2 - dy[hit] ** 2)
            self.fit.append(
                (
                    u,
                    self.p.rig.location.z,
                    float(top.max()) + (-0.00041 if self.single else 0.0008),
                )
            )
        sub.levels = previous
        self.bell = pf.empty("Bridge weight")
        pf.cyl(
            "Dumbbell shaft",
            0.0145,
            0.174,
            rot=(0, 90, 0),
            parent=self.bell,
            mat="steel",
        )
        self.goals = {}
        self.grip_offsets = {}
        for side, s in SIDES:
            head = pf.cyl(
                "Dumbbell cheek." + side,
                0.052,
                0.058,
                (s * 0.106, 0, 0),
                (0, 90, 0),
                mat="plate",
                parent=self.bell,
            )
            anchor = pf.empty(
                "Bridge palm." + side,
                (
                    s * (0.122 if self.single else 0.106),
                    0,
                    0.076 if self.single else 0.07,
                ),
                parent=self.bell,
            )
            self.gear.grips[side] = Grip(anchor, head, self.bell)
            _, v, w, c = _palm_frame_in_wrist_local(pose.rig, side)
            self.grip_offsets[side] = c + v * 0.007 + w * 0.019
            self.goals[side] = wrist_goal(pose, pf, side, anchor)
        self.sample(0)
        self.feet = {
            s: lock(pose, pf, "foot." + s)
            for s, d in SIDES
            if not (self.crossed and s == "R")
        }
        if self.crossed:
            self.feet["R"] = pf.empty("Ankle on knee")
            self.feet["R"].rotation_mode = "QUATERNION"

    def place(self, u):
        self.rise = u
        pitch = (
            (-62 - 28 * u if self.single and not self.crossed else -36 - 54 * u)
            if not self.floor_back
            else -90 - (27 if self.raised else 22) * u
        )
        if self.raised and not self.floor_back:
            # The elevated knees call for a mild upslope at lockout.
            pitch -= (32 if self.crossed else 12) * (1 - u) + 5 * u
        direction = Matrix.Rotation(radians(pitch), 3, "X") @ Vector((0, 0, 1))
        self.p.set_pelvis(self.pivot - direction * 0.408, pitch_deg=pitch)
        self.p.set_spine(
            head_pitch_deg=10 + (47 if self.raised else 30) * u
            if self.floor_back
            else 10
        )
        # Shared with the barbell bridge, which fits a different grid.
        if getattr(self, "fit", None) and self.fit[-1][0] == 1.0:
            self.p.rig.location.z = float(np.interp(u, *np.array(self.fit).T[:2]))
            update()
        self.legs()

    def legs(self):
        for side, sign in SIDES:
            ankle = self.ankles[side]
            if side == "R" and self.single:
                if self.crossed:
                    knee = self.p.bone_world_head("lowerleg01.L")
                    ankle = knee + Vector(
                        (
                            0.034,
                            0.071,
                            0.067
                            + 0.0234 * self.rise
                            - 0.012 * self.rise * (1 - self.rise),
                        )
                    )
                    pole = unit(-1, 0.08, 0.16)
                    bent_leg(self.p, side, ankle, pole, 0)
                    # Keep the free foot neutral relative to its own rotated
                    # lower leg. A world-space pitch twists the crossed ankle.
                    up = (self.p.bone_world_head("lowerleg01.R") - ankle).normalized()
                    left = pole.cross(
                        ankle - self.p.bone_world_head("upperleg01.R")
                    ).normalized()
                    back = up.cross(left).normalized()
                    orientation = Matrix((back.cross(up), back, up)).transposed()
                    inv = self.p.rig.matrix_world.inverted()
                    mat = (
                        inv.to_3x3()
                        @ orientation
                        @ self.p.bones["foot.R"].matrix_local.to_3x3()
                    ).to_4x4()
                    mat.translation = inv @ ankle
                    self.p.pose["foot.R"].matrix = mat
                    update()
                    continue
                ankle = Vector((-0.257, -0.514, 0.294))
            bent_leg(self.p, side, ankle, unit(0.08 * sign, -0.12, 1), 0)

    def sample(self, u):
        self.place(u)
        height = np.interp(u, [k[0] for k in self.fit], [k[2] for k in self.fit])
        self.bell.location = (
            self.shift,
            self.p.bone_world_head("root").y + self.load_offset,
            height,
        )
        update()
        for side, s in SIDES:
            target = self.gear.grips[side].target.matrix_world.translation
            rot = palm_rotation(
                self.p.rig, side, Vector((s, 0, 0)), Vector((0, -1, 0)), s
            )
            if self.crossed and side == "R":
                rot = Matrix.Rotation(radians(22), 3, "Z") @ rot
            wrist = target - rot @ self.grip_offsets[side]
            solve(
                self.p,
                side,
                wrist,
                rot,
                Vector((s * 1.55, 0.32, 0.14))
                if self.floor_back and self.raised
                else Vector((-1, 0.34, 0.28))
                if self.crossed and side == "R"
                else Vector((s * 0.8, 0.15, -0.3)),
            )
            goal = self.goals[side]
            goal.location = wrist - target
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = rot.to_quaternion()
        if self.crossed and hasattr(self, "feet"):
            self.feet["R"].matrix_world = (
                self.p.rig.matrix_world @ self.p.pose["foot.R"].matrix
            )
            return [self.bell, *self.goals.values(), self.feet["R"]]
        return [self.bell, *self.goals.values()]

    def sample_metrics(self, p, ids):
        left = self.p.bone_world_head("upperleg01.L")
        right = self.p.bone_world_head("upperleg01.R")
        load = self.bell.matrix_world.translation
        return {
            "bell_x_mm": 1000 * load.x,
            "support_hip_x_mm": 1000 * left.x,
            "bell_minus_hip_y_mm": 1000 * (load.y - 0.5 * (left.y + right.y)),
        }

    def measure(self, u, p, ids, patches, pen, contact):
        if self.crossed:
            foot, leg = patches["foot.R"], patches["leg.L"]
            pen["figure four / ankle"] = 1000 * foot.overlap(leg)
            pen["figure four / shin"] = 1000 * patches["leg.R"].overlap(leg)
            # The lateral malleolus straddles the shin and foot skin groups.
            joint = np.array(self.p.bone_world_head("foot.R"))
            skin = np.concatenate([p[ids["foot.R"]], p[ids["leg.R"]]])
            ankle = skin[np.linalg.norm(skin - joint, axis=1) < 0.067]
            contact["figure four / ankle"] = 1000 * min(
                leg.bvh.find_nearest(v)[3] for v in ankle
            )

    def foot_measurements(self, u, side):
        return self.feet[side], None if self.single and side == "R" else self.foot_z

    def camera(self, scene):
        frame_camera(scene, (4.1, -1.6, 0.86), (0, 0, 0.48), 3.8, 65)
