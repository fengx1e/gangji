"""Static A-pose subset of the project rig (batch1/rig_core.py, d768458)."""
from math import radians, sqrt
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector


def lerp(a, b, t):
    return a + (b - a) * t


def solve_two_bone_ik(root, target, len1, len2, pole_hint):
    """Exact analytic 2-bone IK returning mid-joint (elbow or knee) in world space."""
    delta = target - root
    dist = delta.length
    min_d = abs(len1 - len2) + 0.002
    max_d = (len1 + len2) - 0.002
    if dist < 1e-6:
        axis = Vector((0.0, 0.0, -1.0))
        dist = min_d
    else:
        axis = delta / dist
        dist = max(min_d, min(max_d, dist))
    cos_a = max(-1.0, min(1.0, (len1 * len1 + dist * dist - len2 * len2) / (2.0 * len1 * dist)))
    along = len1 * cos_a
    perp_len = sqrt(max(0.0, len1 * len1 - along * along))
    bend = pole_hint - axis * pole_hint.dot(axis)
    if bend.length < 1e-6:
        bend = axis.orthogonal()
    bend.normalize()
    return root + axis * along + bend * perp_len


def aim_object(obj, loc, target):
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def _set_limb_segment_slerp(rig, bnames, start_world, end_world, rot0_world, rot1_world, blend0=0.0, blend1=1.0):
    """Orient a 2-part deform segment (e.g. upperarm01+02, lowerarm01+02) along start_world -> end_world
    while smoothly distributing axial twist between rot0_world (proximal) and rot1_world (distal).
    """
    rig_inv = rig.matrix_world.inverted()
    rig_rot = rig.matrix_world.to_3x3()
    rig_rot_inv = rig_rot.inverted()
    start_obj = rig_inv @ start_world
    end_obj = rig_inv @ end_world

    b0 = rig.data.bones[bnames[0]]
    b_last = rig.data.bones[bnames[-1]]
    rest_start = b0.head_local.copy()
    rest_end = b_last.tail_local.copy()
    rest_vec = (rest_end - rest_start).normalized()
    goal_vec = (end_obj - start_obj).normalized()

    def _align_rot(ref_rot_w):
        ref_obj = rig_rot_inv @ ref_rot_w
        ref_dir = (ref_obj @ rest_vec).normalized()
        return (ref_dir.rotation_difference(goal_vec).to_matrix() @ ref_obj).to_quaternion()

    q0 = _align_rot(rot0_world)
    q1 = _align_rot(rot1_world)
    if q0.dot(q1) < 0.0:
        q1 = -q1

    blends = (blend0, blend1) if len(bnames) == 2 else tuple(
        lerp(blend0, blend1, i / max(1, len(bnames) - 1)) for i in range(len(bnames))
    )
    # Use mid-rotation for bone head placement along the segment line
    mid_rot = q0.slerp(q1, 0.5).to_matrix()
    for bname, alpha in zip(bnames, blends):
        bone = rig.data.bones[bname]
        pb = rig.pose.bones[bname]
        seg_rot_obj = q0.slerp(q1, alpha).to_matrix()
        m = (seg_rot_obj @ bone.matrix_local.to_3x3()).to_4x4()
        m.translation = start_obj + mid_rot @ (bone.head_local - rest_start)
        pb.matrix = m
        bpy.context.view_layer.update()


class BodyPoser:

    def __init__(self, rig):
        self.rig = rig
        self.bones = rig.data.bones
        self.pose = rig.pose.bones
        # Cache rest bone lengths
        self.upper_arm_len = (self.bones["lowerarm01.L"].head_local - self.bones["upperarm01.L"].head_local).length
        self.lower_arm_len = (self.bones["wrist.L"].head_local - self.bones["lowerarm01.L"].head_local).length
        self.upper_leg_len = (self.bones["lowerleg01.L"].head_local - self.bones["upperleg01.L"].head_local).length
        self.lower_leg_len = (self.bones["foot.L"].head_local - self.bones["lowerleg01.L"].head_local).length

    def reset_pose(self):
        self.rig.location = (0.0, 0.0, 0.0)
        self.rig.rotation_euler = (0.0, 0.0, 0.0)
        for pb in self.pose:
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        bpy.context.view_layer.update()

    def set_pelvis(self, pelvis_world, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
        """Place the character's hip-center (`root` head at rest (0, 0.061, 0.904)) at `pelvis_world`
        with world Euler pitch (X: + leans forward toward -Y, - leans back toward +Y), yaw (Z), roll (Y).
        """
        rest_root = self.bones["root"].head_local.copy()
        rot = Euler((radians(pitch_deg), radians(roll_deg), radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        self.rig.matrix_world = Matrix.Translation(Vector(pelvis_world)) @ rot @ Matrix.Translation(-rest_root)
        bpy.context.view_layer.update()

    def set_spine(self, flex_x_deg=0.0, twist_z_deg=0.0, side_y_deg=0.0, head_pitch_deg=0.0, head_yaw_deg=0.0):
        """Distribute natural spine flexion (+ bends forward toward -Y, - arches back) and head look."""
        weights = (("spine05", 0.18), ("spine04", 0.22), ("spine03", 0.22), ("spine02", 0.20), ("spine01", 0.18))
        for bname, w in weights:
            pb = self.pose[bname]
            pb.rotation_quaternion = Euler(
                (radians(flex_x_deg * w), radians(twist_z_deg * w), radians(side_y_deg * w)),
                "XYZ",
            ).to_quaternion()
        # Neck & head counter-pitch so gaze stays level unless overridden
        for bname, w in (("neck01", 0.20), ("neck02", 0.25), ("neck03", 0.25), ("head", 0.30)):
            pb = self.pose[bname]
            pb.rotation_quaternion = Euler(
                (radians(head_pitch_deg * w), radians(head_yaw_deg * w), 0.0),
                "XYZ",
            ).to_quaternion()
        bpy.context.view_layer.update()

    def set_clavicle(self, side, lift_deg=0.0, forward_deg=0.0):
        """Subtle shoulder elevation/protraction for overhead presses, pulldowns, and flyes."""
        sign = 1.0 if side == "L" else -1.0
        pb = self.pose[f"clavicle.{side}"]
        # On MPFB clavicle.L, local +Z lifts shoulder up, local +Y/X protracts forward
        pb.rotation_quaternion = Euler(
            (radians(forward_deg * 0.5), radians(0.0), radians(lift_deg * sign)),
            "XYZ",
        ).to_quaternion()
        bpy.context.view_layer.update()

    def bone_world_head(self, bname):
        return self.rig.matrix_world @ self.pose[bname].head

    def pose_leg(self, side, ankle_world, knee_pole_dir_world, foot_forward_world=None, foot_up_world=Vector((0.0, 0.0, 1.0))):
        """Solve 2-bone leg IK and orient foot cleanly flat (or pointed).
        `knee_pole_dir_world` MUST be a direction vector (e.g. (0, -1, 0) for knees forward), NOT a point.
        """
        hip_w = self.bone_world_head(f"upperleg01.{side}")
        ankle_w = Vector(ankle_world)
        pole_dir = Vector(knee_pole_dir_world).normalized()
        max_r = (self.upper_leg_len + self.lower_leg_len) * 0.996
        if (ankle_w - hip_w).length > max_r:
            ankle_w = hip_w + (ankle_w - hip_w).normalized() * max_r
        knee_w = solve_two_bone_ik(hip_w, ankle_w, self.upper_leg_len, self.lower_leg_len, pole_dir)

        # Construct proper SO(3) (det=+1) thigh rotation from hip->knee and knee_pole_dir_world.
        # In rest pose: +X = character Left, +Y = Back (-front), +Z = Up (-thigh_dir).
        thigh_dir = (knee_w - hip_w).normalized()
        up_t = -thigh_dir
        front_t = pole_dir - thigh_dir * pole_dir.dot(thigh_dir)
        if front_t.length < 1e-5:
            front_t = Vector((0.0, -1.0, 0.0))
        front_t.normalize()
        back_t = -front_t
        left_t = back_t.cross(up_t).normalized()
        back_t = up_t.cross(left_t).normalized()
        rot_t = Matrix((left_t, back_t, up_t)).transposed()
        _set_limb_segment_slerp(self.rig, (f"upperleg01.{side}", f"upperleg02.{side}"), hip_w, knee_w, rot_t, rot_t)

        # Proper SO(3) shin rotation: front of shin aligns with front_t projected perpendicular to shin_dir
        shin_dir = (ankle_w - knee_w).normalized()
        up_s = -shin_dir
        front_s = front_t - shin_dir * front_t.dot(shin_dir)
        if front_s.length < 1e-5:
            front_s = Vector((0.0, -1.0, 0.0))
        front_s.normalize()
        back_s = -front_s
        left_s = back_s.cross(up_s).normalized()
        back_s = up_s.cross(left_s).normalized()
        rot_s = Matrix((left_s, back_s, up_s)).transposed()
        _set_limb_segment_slerp(self.rig, (f"lowerleg01.{side}", f"lowerleg02.{side}"), knee_w, ankle_w, rot_s, rot_s)

        # Orient foot cleanly (proper SO(3): +X = Left, +Y = -forward, +Z = Up)
        f_fwd = Vector(foot_forward_world) if foot_forward_world is not None else front_s
        f_up = Vector(foot_up_world).normalized()
        f_fwd = f_fwd - f_up * f_fwd.dot(f_up)
        if f_fwd.length < 1e-5:
            f_fwd = Vector((0.0, -1.0, 0.0))
        f_fwd.normalize()
        f_back = -f_fwd
        f_left = f_back.cross(f_up).normalized()
        f_back = f_up.cross(f_left).normalized()
        foot_world_rot = Matrix((f_left, f_back, f_up)).transposed()
        foot_bone = self.bones[f"foot.{side}"]
        pb_foot = self.pose[f"foot.{side}"]
        foot_obj_rot = self.rig.matrix_world.to_3x3().inverted() @ foot_world_rot
        fm = (foot_obj_rot @ foot_bone.matrix_local.to_3x3()).to_4x4()
        fm.translation = self.rig.matrix_world.inverted() @ ankle_w
        pb_foot.matrix = fm
        bpy.context.view_layer.update()
        return knee_w, ankle_w

    def _orient_arm_segments(self, side, sh_w, elbow_w, wrist_w, pole_w, wrist_local_to_world):
        """Distribute twist across upperarm01/02 and lowerarm01/02."""
        rig_rot = self.rig.matrix_world.to_3x3()
        rig_inv = self.rig.matrix_world.inverted()
        sh_rest = self.bones[f"upperarm01.{side}"].head_local.copy()
        el_rest = self.bones[f"lowerarm01.{side}"].head_local.copy()
        wr_rest = self.bones[f"wrist.{side}"].head_local.copy()
        wr_rest_rot = self.bones[f"wrist.{side}"].matrix_local.to_3x3()

        u_rest = (el_rest - sh_rest).normalized()
        f_rest = (wr_rest - el_rest).normalized()
        # In rest pose, biceps/elbow-flexion direction is the component of f_rest perpendicular to u_rest
        biceps_rest = (f_rest - u_rest * f_rest.dot(u_rest)).normalized()
        lat_rest = u_rest.cross(biceps_rest).normalized()
        rest_basis = Matrix((u_rest, biceps_rest, lat_rest)).transposed()

        u_dir_obj = (rig_inv @ elbow_w - rig_inv @ sh_w).normalized()
        f_dir_obj = (rig_inv @ wrist_w - rig_inv @ elbow_w).normalized()
        pole_obj = (rig_rot.inverted() @ Vector(pole_w)).normalized()

        # Target biceps direction points toward forearm (or opposite elbow pole when arm is nearly straight)
        flex_comp = f_dir_obj - u_dir_obj * f_dir_obj.dot(u_dir_obj)
        pole_comp = -(pole_obj - u_dir_obj * pole_obj.dot(u_dir_obj))
        if pole_comp.length > 1e-5:
            pole_comp.normalize()
        else:
            pole_comp = u_dir_obj.orthogonal().normalized()
        bend_sin = flex_comp.length
        if bend_sin > 0.12:
            flex_n = flex_comp / bend_sin
            w_flex = min(1.0, (bend_sin - 0.12) / 0.28)
            biceps_tgt = (flex_n * w_flex + pole_comp * (1.0 - w_flex))
            biceps_tgt = (biceps_tgt - u_dir_obj * biceps_tgt.dot(u_dir_obj)).normalized()
        else:
            biceps_tgt = pole_comp

        lat_tgt = u_dir_obj.cross(biceps_tgt).normalized()
        tgt_basis = Matrix((u_dir_obj, biceps_tgt, lat_tgt)).transposed()
        upper_hinge_obj = tgt_basis @ rest_basis.transposed()
        upper_swing_obj = u_rest.rotation_difference(u_dir_obj).to_matrix()

        # Distribute humerus axial roll smoothly: upperarm01 = 45% toward hinge, upperarm02 = 100% hinge
        _set_limb_segment_slerp(
            self.rig,
            (f"upperarm01.{side}", f"upperarm02.{side}"),
            sh_w, elbow_w,
            rig_rot @ upper_swing_obj,
            rig_rot @ upper_hinge_obj,
            blend0=0.45, blend1=1.0,
        )

        # Forearm: proximal ulna (lowerarm01) continues elbow hinge cleanly; distal radius (lowerarm02) twists into wrist!
        f_after_hinge = (upper_hinge_obj @ f_rest).normalized()
        fore_hinge_obj = f_after_hinge.rotation_difference(f_dir_obj).to_matrix() @ upper_hinge_obj

        hand_world_rot = wrist_local_to_world @ wr_rest_rot.transposed()
        hand_obj_rot = rig_rot.inverted() @ hand_world_rot
        f_hand_dir = (hand_obj_rot @ f_rest).normalized()
        fore_hand_obj = f_hand_dir.rotation_difference(f_dir_obj).to_matrix() @ hand_obj_rot

        _set_limb_segment_slerp(
            self.rig,
            (f"lowerarm01.{side}", f"lowerarm02.{side}"),
            elbow_w, wrist_w,
            rig_rot @ fore_hinge_obj,
            rig_rot @ fore_hand_obj,
            blend0=0.22, blend1=0.82,
        )

        # Place wrist exactly at wrist_w with wrist_local_to_world
        wm = (rig_rot.inverted() @ wrist_local_to_world).to_4x4()
        wm.translation = rig_inv @ wrist_w
        self.pose[f"wrist.{side}"].matrix = wm
        bpy.context.view_layer.update()

    def pose_arm_relaxed(self, side, wrist_world, elbow_pole_world, palm_face_world=None):
        """Pose a free non-gripping arm (e.g., resting naturally on hip/waist during single-arm lateral raise)."""
        sign = 1.0 if side == "L" else -1.0
        sh_w = self.bone_world_head(f"upperarm01.{side}")
        wr_w = Vector(wrist_world)
        max_r = (self.upper_arm_len + self.lower_arm_len) * 0.993
        if (wr_w - sh_w).length > max_r:
            wr_w = sh_w + (wr_w - sh_w).normalized() * max_r
        el_w = solve_two_bone_ik(sh_w, wr_w, self.upper_arm_len, self.lower_arm_len, Vector(elbow_pole_world))

        # Palm faces inward toward hip/thigh by default; stack wrist naturally along forearm!
        fore_dir = (wr_w - el_w).normalized()
        palm_in = Vector(palm_face_world).normalized() if palm_face_world is not None else Vector((-sign, 0.0, 0.0))
        palm_in = (palm_in - fore_dir * palm_in.dot(fore_dir))
        if palm_in.length < 1e-5:
            palm_in = Vector((-sign, 0.0, 0.0))
        palm_in.normalize()
        # Index -> pinky axis: perpendicular to forearm and palm_in, thumb pointing forward (-Y)
        u_out = (fore_dir.cross(palm_in) * sign).normalized()
        # Rest palm basis from MPFB knuckles. The fingers continue the forearm axis.
        bones = self.rig.data.bones
        inv = bones[f"wrist.{side}"].matrix_local.inverted()
        finger2, finger3, finger5 = [bones[f"finger{k}-1.{side}"] for k in (2, 3, 5)]
        u = (inv.to_3x3() @ (finger5.head_local - finger2.head_local)).normalized()
        fingers = inv.to_3x3() @ (finger2.tail_local - finger2.head_local + finger3.tail_local - finger3.head_local)
        w = (u.cross(fingers) * sign).normalized()
        v = w.cross(u) * sign
        wrist_local_to_world = Matrix((u_out, fore_dir, palm_in)).transposed() @ Matrix((u, v, w))
        self._orient_arm_segments(side, sh_w, el_w, wr_w, Vector(elbow_pole_world), wrist_local_to_world)
