"""Unloaded body, contact targets and local hand frames."""

from math import radians

from assemblies import Equipment
from batch_templates import bent_leg, stance_width, unit
from mathutils import Matrix, Vector
from rigging import SIDES, lock, palm_rotation, solve
from studio import frame_camera, update


def rot(angle, axis="X"):
    return Matrix.Rotation(radians(angle), 3, axis)


class FreeBody:
    kind = "floor"
    balanced = True
    check_lengths = True
    chest_pad = None

    def __init__(self, scene, pose, body, ex):
        self.p, self.rig, self.body, self.ex = pose, pose.rig, body, ex
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        self.params = ex.params
        self.mode = self.params.get("limb_mode")
        self.alternating = self.mode == "alternating"
        self.width = stance_width(ex)
        self.goals = {}
        self.foot_anchors = {}
        self.fixed = dict.fromkeys(("L", "R"), True)
        self.foot_floor = dict.fromkeys(self.fixed, 0.0)
        self.ankles = {
            side: Vector((s * self.width, -0.034, 0.067)) for side, s in SIDES
        }
        self.shared = False
        pose.reset_pose()
        self.rig.rotation_mode = "QUATERNION"
        self.setup()
        self.sample(0.0)
        for side, s in SIDES:
            if self.fixed[side]:
                a = lock(self.p, self.pf, "foot." + side)
            else:
                a = self.pf.empty("Ankle target." + side)
                a.rotation_mode = "QUATERNION"
                a.location = self.ankle_targets[side]
            self.foot_anchors[side] = a

    def joint(self, part, side=None):
        return self.p.bone_world_head(part + "." + side if side else part)

    def palm(self, side, wrist, pole, finger, face, anchor=False):
        sign = 1 if side == "L" else -1
        finger = Vector(finger).normalized()
        axis = finger.cross(Vector(face)) * sign
        turn = palm_rotation(self.rig, side, axis, finger, sign)
        elbow = solve(self.p, side, Vector(wrist), turn, Vector(pole))
        if anchor:
            if side not in self.goals:
                target = self.goals[side] = self.pf.empty("Palm support." + side)
                target.rotation_mode = "QUATERNION"
            goal = self.goals[side]
            goal.location = wrist
            goal.rotation_quaternion = turn.to_quaternion()
        return elbow

    def loose(self, side, s, posture="chest", basis=None):
        basis = self.rig.matrix_world.to_3x3().normalized() if basis is None else basis
        sh = self.joint("upperarm01", side)
        if posture == "hips":
            hip = self.joint("upperleg01", side)
            return self.palm(
                side,
                hip + basis @ Vector((s * 0.092, -0.003, 0.137)),
                basis @ unit(0.8 * s, 1, 0),
                basis @ unit(-0.29 * s, -0.76, -1),
                basis @ unit(-s, 0.24, 0),
            )
        if posture == "ears":
            return self.palm(
                side,
                self.joint("head") + basis @ Vector((s * 0.119, 0.012, 0.025)),
                basis @ unit(s, 0.34, 0),
                basis @ unit(-0.24 * s, 0.07, 1),
                basis @ unit(-s, 0, 0),
            )
        if posture == "sides":
            return self.p.pose_arm_relaxed(
                side, sh + Vector((s * 0.109, -0.037, -0.465)), unit(s * 0.17, 1, 0)
            )
        if posture == "forward":
            return self.p.pose_arm_relaxed(
                side,
                sh + Vector((s * 0.017, -0.47, 0.012)),
                unit(0.23 * s, 0, -1),
                unit(0, 0, -1),
            )
        center = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        return self.palm(
            side,
            center + basis @ Vector((s * 0.0355, -0.218, -0.075)),
            basis @ unit(0.58 * s, 0, -1),
            basis @ unit(0, -0.20, 1),
            basis @ unit(-s, 0, 0),
        )

    def sample(self, u):
        self.place(u)
        self.arms(u)
        objects = [*self.goals.values()]
        for side, a in self.foot_anchors.items():
            if not self.fixed[side]:
                a.location = self.ankle_targets[side]
                objects.append(a)
        update()
        return objects

    def arms(self, u):
        for side, s in SIDES:
            self.loose(side, s, self.posture)

    def feet(self, ankles, tilts, flaring=0.12, yaw=0.105):
        self.ankle_targets = ankles
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                ankles[side],
                unit(s * flaring, -1, 0),
                tilts.get(side, 0),
                yaw,
            )

    def foot_measurements(self, u, side):
        return self.foot_anchors[side], self.foot_floor[side]

    def camera(self, scene):
        frame_camera(scene, (4.9, -2.47, 1.04), (0, 0, 0.839), 4.13, 67)


def floor_constructor(ex):
    if ex.motion == "深蹲":
        from free_squats import squat

        return squat(ex)
    from free_legs import HingeBody, StrideBody

    return {"弓步/分腿蹲": StrideBody, "髋铰链": HingeBody}.get(ex.motion)
