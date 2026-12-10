"""Reusable anatomical cylinder-grip solver for the 163-bone MPFB rig.

Designed to be shared across ALL gripping exercises in the library:
barbell bench press, barbell row, deadlift, overhead press, dumbbell lateral raise,
bicep curl, cable pulldown, cable row, pull-up, etc.

Key design principles:
1. Pure local anatomical joint rotations ONLY (all finger/metacarpal pose.location = 0),
   preserving 100% of MPFB's native skinning and knuckle/web geometry with zero crushing.
2. Exact 1-DOF hinge flexion (+X local axis) on PIP (-2) and DIP (-3) joints; bounded
   anatomical flexion + tiny parallel-alignment splay on MCP (-1) joints; natural
   CMC opposition + MCP/IP flexion on the thumb (finger1-1/2/3).
3. Exact wrist-local palm-crease alignment (`wrist_transform_for_handle`) so any cylindrical
   bar/handle of radius R seats cleanly in the palm with all 4 knuckles level along the bar.
"""

from math import radians
from mathutils import Euler, Matrix, Vector


# Pure local Euler XYZ angles (degrees) for a tight, anatomically natural closed full grip
# around a standard R=15.5mm barbell/cable/dumbbell handle (defined for Left hand; Right hand
# automatically mirrors Y and Z signs while keeping +X flexion identical).
# Format: bone_prefix -> (flex_x_deg, roll_y_deg, splay_z_deg)
CLOSED_GRIP_ANGLES_L = {
    # Subtle natural metacarpal arch (pinky side cups slightly forward around the bar)
    "metacarpal1": (1.5, 0.0, 0.0),
    "metacarpal2": (2.5, 0.0, 0.0),
    "metacarpal3": (4.5, 0.0, 0.0),
    "metacarpal4": (7.5, 0.0, 0.0),
    # Index finger (finger2)
    "finger2-1": (49.0, 0.0, -3.5),
    "finger2-2": (80.0, 0.0, 0.0),
    "finger2-3": (50.0, 0.0, 0.0),
    # Middle finger (finger3)
    "finger3-1": (51.0, 0.0, -1.0),
    "finger3-2": (82.0, 0.0, 0.0),
    "finger3-3": (52.0, 0.0, 0.0),
    # Ring finger (finger4)
    "finger4-1": (50.0, 0.0, 2.0),
    "finger4-2": (78.0, 0.0, 0.0),
    "finger4-3": (50.0, 0.0, 0.0),
    # Pinky finger (finger5)
    "finger5-1": (48.0, 0.0, 5.0),
    "finger5-2": (74.0, 0.0, 0.0),
    "finger5-3": (48.0, 0.0, 0.0),
    # Thumb (finger1): natural CMC opposition + clean MCP/IP wrap over index/middle fingertips
    "finger1-1": (27.0, 26.0, 38.0),
    "finger1-2": (35.0, 0.0, 12.0),
    "finger1-3": (42.0, 0.0, 2.0),
}

THUMBLESS_GRIP_ANGLES_L = {
    **CLOSED_GRIP_ANGLES_L,
    "finger1-1": (12.0, -8.0, -10.0),
    "finger1-2": (18.0, 0.0, 0.0),
    "finger1-3": (15.0, 0.0, 0.0),
}

GRIP_STYLES = {
    "closed": CLOSED_GRIP_ANGLES_L,
    "thumbless": THUMBLESS_GRIP_ANGLES_L,
}


def _palm_frame_in_wrist_local(rig, side):
    """Compute exact orthonormal palm basis and palm-crease anchor in wrist.{side} local space.

    Returns (u_handle, v_fingers, w_palm_face, palm_crease_local) where:
      - u_handle: unit vector from index knuckle toward pinky knuckle (barbell outward axis)
      - v_fingers: unit vector from wrist toward extended fingertips
      - w_palm_face: unit vector pointing OUT of the palm (toward the barbell interior)
      - palm_crease_local: anchor point on the palm skin plane where the bar rests
    """
    sign = 1.0 if side == "L" else -1.0
    w_bone = rig.data.bones[f"wrist.{side}"]
    w_inv = w_bone.matrix_local.inverted()

    f2 = w_inv @ rig.data.bones[f"finger2-1.{side}"].head_local
    f3 = w_inv @ rig.data.bones[f"finger3-1.{side}"].head_local
    f4 = w_inv @ rig.data.bones[f"finger4-1.{side}"].head_local
    f5 = w_inv @ rig.data.bones[f"finger5-1.{side}"].head_local
    f2_t = w_inv @ rig.data.bones[f"finger2-1.{side}"].tail_local
    f3_t = w_inv @ rig.data.bones[f"finger3-1.{side}"].tail_local

    # Outward knuckle axis (index -> pinky)
    u_handle = (f5 - f2).normalized()
    # Finger direction orthogonalized to knuckle axis
    raw_f = ((f2_t - f2) + (f3_t - f3)).normalized()
    v_fingers = (raw_f - u_handle * raw_f.dot(u_handle)).normalized()
    # Palm outward normal (for L: u x v points OUT of the palm; for R: v x u points OUT of the palm)
    w_palm_face = (u_handle.cross(v_fingers) * sign).normalized()
    v_fingers = (w_palm_face.cross(u_handle) * sign).normalized()

    # Palm crease anchor sits ~18 mm proximal to the mid-knuckle line on the palmar side
    k_mid = (f2 + f3 + f4 + f5) * 0.25
    palm_crease_local = k_mid - 0.018 * v_fingers
    return u_handle, v_fingers, w_palm_face, palm_crease_local


def wrist_transform_for_handle(
    rig,
    side,
    handle_center_world,
    handle_outward_axis_world,
    palm_face_dir_world,
    bar_radius=0.0155,
    palm_thickness=0.0205,
    roll_around_bar_deg=0.0,
    ulnar_tilt_deg=0.0,
):
    """Compute exact (wrist_head_world, wrist_rot_world_3x3) so the cylindrical handle sits cleanly
    inside the palm crease with all 4 knuckles aligned parallel to the handle axis.

    Parameters:
      - side: 'L' or 'R'
      - handle_center_world: 3D point on the handle axis where the hand centers
      - handle_outward_axis_world: direction along handle from index side toward pinky side
        (e.g. (+1, 0, 0) for Left hand and (-1, 0, 0) for Right hand on a horizontal barbell)
      - palm_face_dir_world: direction the palm faces (e.g. (0, 0, +1) upward for bench press,
        (0, -1, 0) forward for pronated pulldown, (0, +1, 0) toward body for bicep curl)
      - bar_radius: cylinder radius in meters (default 15.5 mm standard knurled barbell grip)
      - palm_thickness: distance from metacarpal bone plane to palmar skin surface (~13.5 mm)
      - roll_around_bar_deg: optional wrist extension/flexion tilt around the bar axis
      - ulnar_tilt_deg: optional slight radial/ulnar deviation around palm normal
    """
    sign = 1.0 if side == "L" else -1.0
    u_loc, v_loc, w_loc, crease_loc = _palm_frame_in_wrist_local(rig, side)

    u_w = handle_outward_axis_world.normalized()
    w_raw = palm_face_dir_world.normalized()
    w_w = (w_raw - u_w * w_raw.dot(u_w)).normalized()
    v_w = (w_w.cross(u_w) * sign).normalized()

    # Optional ergonomic wrist pitch around bar axis and slight ulnar deviation
    if abs(roll_around_bar_deg) > 1e-4:
        rot_roll = Matrix.Rotation(radians(roll_around_bar_deg), 3, u_w)
        v_w = (rot_roll @ v_w).normalized()
        w_w = (rot_roll @ w_w).normalized()
    if abs(ulnar_tilt_deg) > 1e-4:
        rot_uln = Matrix.Rotation(radians(sign * ulnar_tilt_deg), 3, w_w)
        u_w = (rot_uln @ u_w).normalized()
        v_w = (rot_uln @ v_w).normalized()

    # Local basis matrix M_loc maps local palm basis to wrist bone local coordinates;
    # World basis matrix M_w maps local palm basis to desired world coordinates.
    # Thus wrist_local_to_world = M_w @ M_loc^T
    m_loc = Matrix((u_loc, v_loc, w_loc)).transposed()
    m_w = Matrix((u_w, v_w, w_w)).transposed()
    wrist_local_to_world = m_w @ m_loc.transposed()

    # Position wrist head so palm_crease_local + (bar_radius + palm_thickness) * w_loc lands at handle_center_world
    bar_center_in_wrist_local = crease_loc + w_loc * (bar_radius + palm_thickness)
    wrist_head_world = handle_center_world - wrist_local_to_world @ bar_center_in_wrist_local

    return wrist_head_world, wrist_local_to_world


def solve_stacked_wrist_for_handle(
    rig,
    side,
    shoulder_world,
    upper_len,
    lower_len,
    handle_center_world,
    handle_outward_axis_world,
    elbow_pole_world,
    solve_joint_fn,
    initial_palm_face_world=Vector((0.0, -1.0, 0.0)),
    bar_radius=0.0155,
    palm_thickness=0.0175,
    wrist_extension_deg=2.0,
    ulnar_tilt_deg=0.0,
):
    """Iteratively align wrist rotation directly to the solved forearm axis ('立腕' / neutral stacked wrist)
    so the barbell/dumbbell/cable handle stacks cleanly over the forearm bones with zero wrist collapse.

    Returns (wrist_world, elbow_world, wrist_local_to_world).
    """
    sign = 1.0 if side == "L" else -1.0
    u_w = handle_outward_axis_world.normalized()
    palm_dir = initial_palm_face_world.normalized()
    max_reach = (upper_len + lower_len) * 0.993

    wrist_w = handle_center_world.copy()
    elbow_w = shoulder_world.copy()
    wrist_local_to_world = Matrix.Identity(3)

    for _ in range(4):
        wrist_w, wrist_local_to_world = wrist_transform_for_handle(
            rig,
            side,
            handle_center_world=handle_center_world,
            handle_outward_axis_world=u_w,
            palm_face_dir_world=palm_dir,
            bar_radius=bar_radius,
            palm_thickness=palm_thickness,
            ulnar_tilt_deg=ulnar_tilt_deg,
        )
        if (wrist_w - shoulder_world).length > max_reach:
            wrist_w = shoulder_world + (wrist_w - shoulder_world).normalized() * max_reach
        elbow_w = solve_joint_fn(shoulder_world, wrist_w, upper_len, lower_len, elbow_pole_world)

        fore_dir = (wrist_w - elbow_w).normalized()
        fore_perp = fore_dir - u_w * fore_dir.dot(u_w)
        if fore_perp.length > 1e-5:
            fore_perp.normalize()
            # Neutral palm normal perpendicular to both handle axis u_w and forearm direction fore_perp
            neutral_palm = (u_w.cross(fore_perp) * sign).normalized()
            # Tiny ergonomic extension angle (+deg tilts palm slightly backward/upward around handle)
            rot_ext = Matrix.Rotation(radians(-wrist_extension_deg * sign), 3, u_w)
            palm_dir = (rot_ext @ neutral_palm).normalized()

    return wrist_w, elbow_w, wrist_local_to_world


def apply_anatomical_grip(rig, side, bar_radius=0.0155, style="closed", angles_override=None, frame=None):
    """Apply pure local-space anatomical finger & thumb joint rotations for a clean cylinder grip.
    Automatically mirrors Y/Z axes for Right hand and scales curl smoothly for bar_radius.
    """
    sign = 1.0 if side == "L" else -1.0
    base_angles = dict(GRIP_STYLES[style])
    if angles_override:
        base_angles.update(angles_override)

    # Smooth radius adaptation: thicker handle opens finger curl slightly; thinner handle closes tighter
    # Reference radius = 15.5 mm
    radius_scale = max(0.75, min(1.18, 1.0 - (bar_radius - 0.0155) * 26.0))

    posed = []
    for prefix, (rx_deg, ry_deg, rz_deg) in base_angles.items():
        bname = f"{prefix}.{side}"
        pb = rig.pose.bones.get(bname)
        if pb is None:
            continue
        pb.location = Vector((0.0, 0.0, 0.0))
        pb.rotation_mode = "QUATERNION"

        # Scale flexion (X) smoothly with bar radius on phalanges (keep metacarpal & thumb CMC steady)
        scale = radius_scale if (prefix.startswith("finger") and not prefix == "finger1-1") else 1.0
        euler = Euler(
            (radians(rx_deg * scale), radians(ry_deg * sign), radians(rz_deg * sign)),
            "XYZ",
        )
        pb.rotation_quaternion = euler.to_quaternion()
        if frame is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
            pb.keyframe_insert("location", frame=frame, group=pb.name)
        posed.append(bname)
    return posed
