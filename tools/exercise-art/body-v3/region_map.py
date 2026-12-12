"""100% original 3D-manifold 23-region anatomical segmentation & Two-Tier line baking.

Built directly on the new CC0 MPFB muscular body using native rig bone landmarks
and surface normals (zero legacy projected masks, zero normal maps, zero external
dependencies). All 23 canonical muscle regions match `muscle-regions.json` exactly
and support independent Left / Right highlighting with zero highlight bleed.

Outputs (2048x2048 UV maps baked via Cycles GPU barycentric interpolation):
  - `v3_lines_2k.png`:
      R = Tier-1 3D boundary distance (`d_t1 / 0.020`, highlightable 23-region borders)
      G = Tier-2 3D detail-line distance (`d_t2 / 0.020`, subtle sculptural sub-muscle lines)
      B = Smooth per-muscle interior gradient (0 at border -> 1 at belly center)
  - `v3_region_pack_0..7.png`:
      8 RGB packs (23 crisp anti-aliased masks locked sub-pixel to Tier-1 borders)
  - `v3_side_cov_2k.png`:
      R = left mask, G = muscle coverage, B = posterior line contrast
  - `v3_region_id_color_2k.png`:
      Distinct flat color per region (23 regions) for the Region ID Verification Atlas
"""

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.kdtree import KDTree


# Exact 23 canonical fine regions shared with the app (`muscle-regions.json`)
FINE_23 = (
    "chest",
    "deltoid-anterior",
    "deltoid-lateral",
    "deltoid-posterior",
    "biceps",
    "triceps",
    "forearm",
    "neck",
    "abs",
    "obliques",
    "serratus-anterior",
    "trapezius",
    "rhomboids",
    "lats",
    "lower-back",
    "gluteal",
    "glute-medius",
    "hip-flexors",
    "quadriceps",
    "adductors",
    "hamstring",
    "calves",
    "tibialis",
)
FINE_IDX = {name: i for i, name in enumerate(FINE_23)}

REGION_LABELS_ZH = {
    "chest": "胸大肌",
    "deltoid-anterior": "三角肌前束",
    "deltoid-lateral": "三角肌中束",
    "deltoid-posterior": "三角肌后束",
    "biceps": "肱二头肌",
    "triceps": "肱三头肌",
    "forearm": "前臂肌群",
    "neck": "颈部",
    "abs": "腹直肌",
    "obliques": "腹斜肌",
    "serratus-anterior": "前锯肌",
    "trapezius": "斜方肌",
    "rhomboids": "菱形肌",
    "lats": "背阔肌",
    "lower-back": "下背/竖脊肌",
    "gluteal": "臀大肌",
    "glute-medius": "臀中肌",
    "hip-flexors": "髋屈肌",
    "quadriceps": "股四头肌",
    "adductors": "大腿内收肌",
    "hamstring": "腘绳肌",
    "calves": "小腿三头肌",
    "tibialis": "胫骨前肌",
}

# 23 distinct, high-readability pastel/vivid atlas colors (sRGB hex) for Region ID verification
REGION_COLORS_HEX = {
    "chest": "#E05347",
    "deltoid-anterior": "#F28B30",
    "deltoid-lateral": "#F4C23D",
    "deltoid-posterior": "#D6689A",
    "biceps": "#9A67D6",
    "triceps": "#5B8DEF",
    "forearm": "#48B5C4",
    "neck": "#80CBC4",
    "abs": "#E57373",
    "obliques": "#66BB6A",
    "serratus-anterior": "#26A69A",
    "trapezius": "#AB47BC",
    "rhomboids": "#FFA726",
    "lats": "#2980B9",
    "lower-back": "#8D6E63",
    "gluteal": "#EC407A",
    "glute-medius": "#FFCA28",
    "hip-flexors": "#7E57C2",
    "quadriceps": "#42A5F5",
    "adductors": "#9CCC65",
    "hamstring": "#5C6BC0",
    "calves": "#26C6DA",
    "tibialis": "#A1887F",
}


def hex_to_linear_rgb(h):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def _smoothstep(lo, hi, val):
    """Smoothstep supporting both ascending (lo < hi) and descending (lo > hi) scalar or array bounds."""
    span = hi - lo
    if np.ndim(span) == 0:
        if span < 0.0:
            t = np.clip((lo - val) / max(1e-8, -span), 0.0, 1.0)
        else:
            t = np.clip((val - lo) / max(1e-8, span), 0.0, 1.0)
    else:
        asc = span >= 0.0
        t = np.where(
            asc,
            np.clip((val - lo) / np.maximum(1e-8, np.abs(span)), 0.0, 1.0),
            np.clip((lo - val) / np.maximum(1e-8, np.abs(span)), 0.0, 1.0),
        )
    return t * t * (3.0 - 2.0 * t)


def _window(val, a, b, c, d):
    return _smoothstep(a, b, val) * (1.0 - _smoothstep(c, d, val))


def _along(pts, a, b):
    axis = b - a
    len2 = float(np.dot(axis, axis))
    u = np.sum((pts - a[None, :]) * axis[None, :], axis=1) / max(1e-8, len2)
    rad = pts - a[None, :] - u[:, None] * axis[None, :]
    return u, rad


def _build_subdivided_rest_mesh(body_obj, levels=1):
    # Retain the MPFB mask. Unrendered helper geometry would otherwise share UV
    # coordinates and contaminate the nearest-line calculation near the skin.
    tmp_obj = body_obj.copy()
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.parent = None
    tmp_obj.matrix_world = Matrix.Identity(4)
    for mod in list(tmp_obj.modifiers):
        if mod.type != "MASK":
            tmp_obj.modifiers.remove(mod)
    if levels > 0:
        mod = tmp_obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = levels
        mod.render_levels = levels
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(dg)
    out_mesh = bpy.data.meshes.new_from_object(eval_obj)
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    return out_mesh


def _laplacian_smooth_fields(fields, neighbors, iterations=8, alpha=0.48):
    out = fields.copy()
    deg = np.array([max(1, len(nb)) for nb in neighbors], dtype=np.float32)[:, None]
    src, dst = [], []
    for i, nbs in enumerate(neighbors):
        for j in nbs:
            src.append(j)
            dst.append(i)
    src = np.asarray(src, dtype=np.int32)
    dst = np.asarray(dst, dtype=np.int32)
    for _ in range(iterations):
        acc = np.zeros_like(out)
        np.add.at(acc, dst, out[src])
        out = out * (1.0 - alpha) + (acc / deg) * alpha
    return out


def _get_rig_joints(rig):
    def h(name):
        return np.array(rig.data.bones[name].head_local, dtype=np.float32)

    def t(name):
        return np.array(rig.data.bones[name].tail_local, dtype=np.float32)

    return {
        "head": h("head"),
        "neck": h("neck01"),
        "clav_h": h("clavicle.L"),
        "clav_t": t("clavicle.L"),
        "sh": h("upperarm01.L"),
        "el": h("lowerarm01.L"),
        "wr": h("wrist.L"),
        "hip": h("upperleg01.L"),
        "kn": h("lowerleg01.L"),
        "ank": h("foot.L"),
        "sp1": h("spine01"),
        "sp2": h("spine02"),
        "sp3": h("spine03"),
        "sp4": h("spine04"),
        "sp5": h("spine05"),
    }


def compute_23_anatomical_fields(coords, normals, joints):
    """Pure clean-room 3D bone-relative anatomical field definition for all 23 regions.

    Evaluated in mirror-symmetric Left (+X) canonical space (`ax = |x|`) so Left and Right
    are mathematically identical by construction. Every boundary follows the real muscular
    landmarks of the CC0 MPFB athletic body.
    """
    n = len(coords)
    x = coords[:, 0]
    y = coords[:, 1]
    z = coords[:, 2]
    ax = np.abs(x)
    p = np.stack([ax, y, z], axis=1)

    nx = np.abs(normals[:, 0])
    ny = normals[:, 1]
    nz = normals[:, 2]

    sh = joints["sh"]      # ~(0.189, -0.017, 1.298)
    el = joints["el"]      # ~(0.349, -0.015, 1.121)
    wr = joints["wr"]      # ~(0.474, -0.193, 1.002)
    hip = joints["hip"]    # ~(0.103,  0.005, 0.875)
    kn = joints["kn"]      # ~(0.136, -0.031, 0.483)
    ank = joints["ank"]    # ~(0.188, -0.014, 0.067)
    head_z = float(joints["head"][2])  # ~1.488
    clav_z = float(joints["clav_t"][2])  # ~1.342

    # Limb local coordinates (projected onto Left arm & Left leg axes)
    u_arm, rad_arm = _along(p, sh, el)
    arm_r = np.linalg.norm(rad_arm, axis=1)
    u_fore, rad_fore = _along(p, el, wr)
    fore_r = np.linalg.norm(rad_fore, axis=1)
    u_thigh, rad_thigh = _along(p, hip, kn)
    thigh_r = np.linalg.norm(rad_thigh, axis=1)
    u_shin, rad_shin = _along(p, kn, ank)
    shin_r = np.linalg.norm(rad_shin, axis=1)

    # Limb vs torso isolation gates (prevents arm masks spilling onto ribcage or vice-versa)
    # In rest A-pose, upper arm runs diagonally from (0.189, 1.298) to (0.349, 1.121):
    # Arm cylinder mask: within 0.11m radial distance of humerus AND laterally outside ribcage!
    # Line separating torso ribcage from upper arm in (ax, z): ax_sep(z) ≈ 0.165 + (1.26 - z)*0.22
    arm_sep_x = 0.162 + np.clip(1.27 - z, 0.0, 0.30) * 0.35
    is_upper_arm = _smoothstep(arm_sep_x - 0.018, arm_sep_x + 0.018, ax) * (1.0 - _smoothstep(0.095, 0.135, arm_r)) * _window(u_arm, -0.25, -0.08, 0.90, 1.04)
    is_forearm = _smoothstep(0.295, 0.335, ax) * (1.0 - _smoothstep(0.075, 0.115, fore_r)) * _window(u_fore, -0.04, 0.05, 0.78, 0.88)
    is_hand = _smoothstep(0.36, 0.42, ax) * (1.0 - _smoothstep(0.080, 0.120, fore_r)) * _smoothstep(0.80, 0.90, u_fore)
    is_torso_x = 1.0 - _smoothstep(arm_sep_x - 0.012, arm_sep_x + 0.022, ax)

    # Clean head/face & foot exclusions
    jaw_z = head_z - 0.045 + 0.028 * _smoothstep(-0.02, 0.05, y)
    not_head = 1.0 - _smoothstep(jaw_z - 0.016, jaw_z + 0.014, z)
    not_foot = _smoothstep(ank[2] + 0.022, ank[2] + 0.058, z)
    not_knee_cap = 1.0 - (
        _window(u_thigh, 0.87, 0.93, 1.04, 1.10)
        * (1.0 - _smoothstep(0.065, 0.100, thigh_r))
        * _smoothstep(-0.02, 0.45, -ny)
    )

    # Front / Back smooth orientation helpers on torso
    back_face = _smoothstep(-0.005, 0.045, y) * _smoothstep(-0.15, 0.25, ny)

    F = np.zeros((n, len(FINE_23)), dtype=np.float32)

    # -------------------------------------------------------------------------
    # 1. NECK (Sternocleidomastoid V-straps below jawline down to clavicle/sternal notch)
    # -------------------------------------------------------------------------
    neck_top = jaw_z - 0.005
    neck_bot = clav_z - 0.012 + 0.022 * _smoothstep(0.03, 0.09, ax)
    F[:, FINE_IDX["neck"]] = (
        _window(z, neck_bot - 0.015, neck_bot + 0.015, neck_top - 0.015, neck_top + 0.010)
        * (1.0 - _smoothstep(0.055, 0.088, ax))
        * _smoothstep(0.030, -0.020, y)
        * not_head
    )

    # -------------------------------------------------------------------------
    # 2. CHEST (True anatomical Pectoralis Major — strictly BELOW clavicle & deltopectoral groove!)
    # -------------------------------------------------------------------------
    # Superior pec border sits below clavicle: dips gently at sternum (z=1.312), arches to 1.320 mid-clavicle,
    # then sweeps diagonally DOWN-AND-OUT along the deltopectoral groove toward the armpit!
    pec_top = 1.316 - 0.010 * (1.0 - _smoothstep(0.0, 0.055, ax)) - 0.048 * _smoothstep(0.095, 0.185, ax)
    # Inferior pec shelf: arches cleanly from sternum (z=1.182) gently out (1.175) then sweeps UP into anterior axilla!
    pec_bot = 1.174 + 0.012 * (1.0 - _smoothstep(0.0, 0.045, ax)) + 0.058 * _smoothstep(0.115, 0.195, ax)
    # Lateral border curves cleanly along deltopectoral groove (stops before front deltoid cap!)
    pec_lat_x = 0.175 - 0.030 * _smoothstep(1.27, 1.33, z) + 0.015 * _smoothstep(1.19, 1.25, z)
    F[:, FINE_IDX["chest"]] = (
        _window(z, pec_bot - 0.016, pec_bot + 0.016, pec_top - 0.016, pec_top + 0.014)
        * (1.0 - _smoothstep(pec_lat_x - 0.016, pec_lat_x + 0.016, ax))
        * _smoothstep(-0.040, -0.092, y)
        * _smoothstep(-0.05, 0.35, -ny)
    )

    # -------------------------------------------------------------------------
    # 3. DELTOIDS (Anterior / Lateral / Posterior wrapping the rounded shoulder cap cleanly!)
    #    Tapers cleanly to the V-shaped deltoid tuberosity at u_arm ≈ 0.36 (NOT reaching elbow!)
    # -------------------------------------------------------------------------
    # Deltoid envelope around shoulder joint (sh):
    # Starts smoothly at lateral clavicle / acromion / scapular spine (ax > 0.125),
    # extends down humerus to u_arm ≈ 0.35 (slightly longer laterally for classic teardrop cap!)
    cap_c = sh + np.array([0.022, -0.004, -0.010], dtype=np.float32)
    rel_d = p - cap_c[None, :]
    # Horizontal angle around shoulder cap: -Y = anterior, +X = lateral, +Y = posterior
    # Blend surface normal and radial offset for smooth anatomical division
    rad_xy_len = np.maximum(1e-5, np.linalg.norm(rel_d[:, :2], axis=1))
    ant_score = -0.58 * ny - 0.42 * (rel_d[:, 1] / rad_xy_len)
    lat_score = 0.62 * nx + 0.38 * (rel_d[:, 0] / rad_xy_len)

    # Classic deltoid teardrop extends slightly lower on the lateral head (u_arm=0.38) vs front/back (0.31)
    delt_u_end = 0.255 + 0.15 * _smoothstep(0.15, 0.86, lat_score)
    delt_med_x = 0.128 + 0.026 * _smoothstep(-0.15, 0.35, -ny)  # front meets chest at deltopectoral groove (~0.152)
    delt_top_z = clav_z + 0.048 - 0.030 * _smoothstep(0.14, 0.22, ax)
    delt_env = (
        _smoothstep(delt_med_x - 0.015, delt_med_x + 0.015, ax)
        * (1.0 - _smoothstep(delt_u_end - 0.05, delt_u_end + 0.05, u_arm))
        * _smoothstep(-0.32, -0.10, u_arm)
        * (1.0 - _smoothstep(0.105, 0.140, arm_r))
        * (1.0 - _smoothstep(delt_top_z - 0.016, delt_top_z + 0.016, z))
        * _smoothstep(1.165, 1.205, z)
    )
    # Exclude inner armpit underside (facing down-inward into torso)
    not_armpit_under = 1.0 - (_smoothstep(0.05, 0.55, -nz) * (1.0 - _smoothstep(0.19, 0.24, ax)))
    delt_env *= not_armpit_under

    # Keep a wide lateral cap above the humerus, tapering towards its insertion.
    cap_width = 0.66 - 0.23 * _smoothstep(0.17, 0.37, u_arm)
    w_ant = _smoothstep(cap_width - 0.13, cap_width + 0.13, ant_score)
    rear_cap = 0.84 - 0.12 * _smoothstep(0.13, 0.38, u_arm)
    w_post = _smoothstep(rear_cap - 0.105, rear_cap + 0.105, -ant_score)
    w_lat = np.clip(1.0 - w_ant - w_post, 0.0, 1.0)
    w_dsum = np.maximum(1e-5, w_ant + w_lat + w_post)

    F[:, FINE_IDX["deltoid-anterior"]] = delt_env * (w_ant / w_dsum)
    F[:, FINE_IDX["deltoid-lateral"]] = delt_env * (w_lat / w_dsum)
    # Extend posterior deltoid slightly onto posterior scapular rotator cuff (infraspinatus/teres minor per spec)
    rot_cuff = (
        _window(z, 1.225, 1.255, 1.320, 1.350)
        * _window(ax, 0.080, 0.110, 0.185, 0.215)
        * back_face
    )
    F[:, FINE_IDX["deltoid-posterior"]] = np.maximum(delt_env * (w_post / w_dsum), rot_cuff * 0.90)

    # -------------------------------------------------------------------------
    # 4. BICEPS & TRICEPS (Centered squarely on the UPPER-ARM MUSCLE BELLIES, NOT the elbow!)
    # -------------------------------------------------------------------------
    # Compute local anterior/posterior/lateral unit directions perpendicular to the humerus axis
    arm_axis = el - sh
    arm_dir = arm_axis / np.linalg.norm(arm_axis)
    # In rest pose, humerus runs (+X, ~0, -Z); local anterior is -Y, local outer-up is arm_dir x (-Y)
    arm_ant_dir = np.array([0.0, -1.0, 0.0], dtype=np.float32)
    arm_ant_dir -= np.dot(arm_ant_dir, arm_dir) * arm_dir
    arm_ant_dir /= np.linalg.norm(arm_ant_dir)
    arm_out_dir = np.cross(arm_ant_dir, arm_dir)  # points outward-upward (+X, +Z) on Left arm
    arm_out_dir /= np.linalg.norm(arm_out_dir)

    rad_unit = rad_arm / np.maximum(1e-5, arm_r[:, None])
    # Anterior component of radial vector around humerus (+1 = front/biceps, -1 = back/triceps)
    arm_ant = np.sum(rad_unit * arm_ant_dir[None, :], axis=1)
    arm_out = np.sum(rad_unit * arm_out_dir[None, :], axis=1)

    # Biceps belly: u_arm from 0.22 (right below pec/anterior delt!) to 0.89 (cleanly above elbow crease!)
    bicep_u = _window(u_arm, 0.16, 0.26, 0.84, 0.92)
    bicep_ang = _smoothstep(-0.18, 0.22, arm_ant - 0.22 * arm_out)
    F[:, FINE_IDX["biceps"]] = is_upper_arm * bicep_u * bicep_ang * (1.0 - 0.85 * delt_env)

    # Triceps belly: u_arm from 0.18 (right below rear/lat delt!) to 0.89 (cleanly above olecranon!)
    tricep_u = _window(u_arm, 0.14, 0.24, 0.85, 0.93)
    tricep_ang = _smoothstep(-0.22, 0.18, -arm_ant + 0.22 * arm_out)
    F[:, FINE_IDX["triceps"]] = is_upper_arm * tricep_u * tricep_ang * (1.0 - 0.85 * delt_env)

    # -------------------------------------------------------------------------
    # 5. FOREARM (Clean sleeve below elbow down to 3cm above wrist)
    # -------------------------------------------------------------------------
    F[:, FINE_IDX["forearm"]] = is_forearm * (1.0 - is_hand)

    # -------------------------------------------------------------------------
    # 6. ABS, SERRATUS ANTERIOR (NEW!), OBLIQUES (Front & Lateral Torso)
    # -------------------------------------------------------------------------
    # Rectus Abdominis: tapered central vertical column from inferior pec border (~1.18) down to pelvis (~0.87)
    abs_half_w = 0.056 + 0.016 * _smoothstep(0.95, 1.16, z) - 0.016 * (1.0 - _smoothstep(0.87, 0.95, z))
    F[:, FINE_IDX["abs"]] = (
        _window(z, 0.855, 0.880, 1.168, 1.192)
        * (1.0 - _smoothstep(abs_half_w - 0.012, abs_half_w + 0.012, ax))
        * _smoothstep(-0.045, -0.095, y)
        * _smoothstep(-0.05, 0.35, -ny)
    )

    # Serratus Anterior (NEW): lateral ribcage between lower-outer pec/armpit above & obliques below,
    # flanked by abs in front and lats behind!
    serr_top = pec_bot + 0.008
    serr_bot = 1.095 + 0.018 * _smoothstep(0.11, 0.17, ax)
    F[:, FINE_IDX["serratus-anterior"]] = (
        _window(z, serr_bot - 0.014, serr_bot + 0.014, serr_top - 0.014, serr_top + 0.014)
        * _smoothstep(abs_half_w - 0.012, abs_half_w + 0.012, ax)
        * is_torso_x
        * _window(y, -0.175, -0.120, 0.005, 0.035)
    )

    # External Obliques: lateral waist from below serratus & ribs down to iliac crest / inguinal line!
    # In front, lower border slopes diagonally down-inward along the inguinal crease (V-line)
    obliq_bot = 0.895 + 0.045 * _smoothstep(0.065, 0.145, ax)
    obliq_top = 1.105 + 0.035 * (1.0 - _smoothstep(0.075, 0.135, ax))
    F[:, FINE_IDX["obliques"]] = (
        _window(z, obliq_bot - 0.016, obliq_bot + 0.016, obliq_top - 0.016, obliq_top + 0.016)
        * _smoothstep(abs_half_w - 0.006, abs_half_w + 0.016, ax)
        * is_torso_x
        * _window(y, -0.145, -0.095, 0.015, 0.055)
    )

    # -------------------------------------------------------------------------
    # 7. TRAPEZIUS, RHOMBOIDS, LATS, LOWER-BACK (Clean Back Anatomy)
    # -------------------------------------------------------------------------
    # Trapezius (incl. levator scapulae): classic diamond/kite hood from upper neck (z=1.45)
    # flaring across top of shoulders out to acromion (ax=0.165 at z=1.35) and tapering above rhomboids!
    trap_w = 0.063 + 0.115 * _window(z, 1.245, 1.33, 1.38, 1.43)
    trap_bot = 1.241 + 0.086 * np.clip(ax / 0.153, 0.0, 1.0)
    lumbar_top = 1.100 + 0.055 * np.clip(ax / 0.080, 0.0, 1.0)
    F[:, FINE_IDX["trapezius"]] = (
        _window(z, trap_bot - 0.016, trap_bot + 0.016, 1.435, 1.465)
        * (1.0 - _smoothstep(trap_w - 0.016, trap_w + 0.016, ax))
        * _smoothstep(-0.045, 0.015, y)  # visible cleanly along front shoulder-neck slope too!
        * not_head
    )

    # Rhomboids: clean anatomical trapezoid/diamond between medial scapulae (z in [1.14, 1.29])
    rhomb_w = 0.100 - 0.045 * (1.0 - _smoothstep(1.11, 1.26, z))
    F[:, FINE_IDX["rhomboids"]] = (
        _window(z, lumbar_top - 0.018, lumbar_top + 0.018, trap_bot - 0.018, trap_bot + 0.018)
        * (1.0 - _smoothstep(rhomb_w - 0.015, rhomb_w + 0.015, ax))
        * back_face
    )

    # Lower Back (Erector Spinae): paired vertical paraspinal columns flanking lumbar spine (z in [0.94, 1.14])
    lback_w = 0.044 + 0.027 * _smoothstep(1.00, 1.16, z) + 0.024 * (1.0 - _smoothstep(0.94, 1.01, z))
    F[:, FINE_IDX["lower-back"]] = (
        _window(z, 0.928, 0.955, lumbar_top - 0.018, lumbar_top + 0.018)
        * (1.0 - _smoothstep(lback_w - 0.014, lback_w + 0.014, ax))
        * back_face
    )

    # Latissimus Dorsi (Lats): iconic broad V-taper wing sweeping from lateral lumbar up-and-out into rear armpit!
    lat_in_x = np.where(z < lumbar_top, lback_w, rhomb_w)
    lat_top = 1.255 + 0.022 * _smoothstep(0.11, 0.17, ax)
    lat_bot = 0.937 + 0.040 * _smoothstep(0.07, 0.14, ax)
    F[:, FINE_IDX["lats"]] = (
        _window(z, lat_bot - 0.016, lat_bot + 0.016, lat_top - 0.016, lat_top + 0.016)
        * _smoothstep(lat_in_x - 0.015, lat_in_x + 0.015, ax)
        * is_torso_x
        * _smoothstep(-0.012, 0.035, y)
    )

    # -------------------------------------------------------------------------
    # 8. GLUTEAL, GLUTE-MEDIUS, HIP-FLEXORS (NEW!)
    # -------------------------------------------------------------------------
    # Gluteus Medius (hip abductors): crisp upper-outer lateral hip crescent above & lateral to glute max,
    # clearly readable in BOTH Back and 3/4 views!
    gmed_bot = 0.850 - 0.033 * _smoothstep(0.10, 0.16, ax)
    gmed_top = 0.958 - 0.018 * _smoothstep(0.10, 0.16, ax)
    F[:, FINE_IDX["glute-medius"]] = (
        _window(z, gmed_bot - 0.014, gmed_bot + 0.014, gmed_top - 0.014, gmed_top + 0.014)
        * _smoothstep(0.088, 0.112, ax)
        * _window(y, -0.080, -0.028, 0.075, 0.110)
        * _smoothstep(0.15, 0.50, nx + 0.35 * np.maximum(0.0, ny))
    )

    # Gluteus Maximus: rounded posterior buttock from sacrum/glute-medius down to gluteal fold (z ≈ 0.745)
    glute_top = 0.938 - 0.040 * _smoothstep(0.085, 0.145, ax)
    glute_bot = 0.741 + 0.025 * _smoothstep(0.106, 0.175, ax) + 0.014 * (1.0 - _smoothstep(0.030, 0.076, ax))
    F[:, FINE_IDX["gluteal"]] = (
        _window(z, glute_bot - 0.015, glute_bot + 0.015, glute_top - 0.015, glute_top + 0.015)
        * (1.0 - _smoothstep(0.156, 0.189, ax))
        * _smoothstep(0.012, 0.058, y)
        * _smoothstep(-0.10, 0.30, ny)
    )

    # Hip Flexors (NEW): Iliopsoas/TFL anterior projection — clean diagonal wedge across the front hip/groin
    # right between lower abs/obliques above and upper quadriceps/adductors below!
    hf_top = 0.892 + 0.048 * _smoothstep(0.055, 0.145, ax)
    hf_bot = 0.808 + 0.045 * _smoothstep(0.055, 0.145, ax)
    F[:, FINE_IDX["hip-flexors"]] = (
        _window(z, hf_bot - 0.014, hf_bot + 0.014, hf_top - 0.014, hf_top + 0.014)
        * _window(ax, 0.033, 0.055, 0.152, 0.175)
        * _smoothstep(-0.020, -0.075, y)
        * _smoothstep(-0.05, 0.35, -ny)
    )

    # -------------------------------------------------------------------------
    # 9. QUADRICEPS, ADDUCTORS, HAMSTRING (Thigh)
    # -------------------------------------------------------------------------
    th_rad_u = rad_thigh / np.maximum(1e-5, thigh_r[:, None])
    th_ant = -th_rad_u[:, 1]
    th_lat = th_rad_u[:, 0]  # +1 = outer thigh, -1 = inner (medial) thigh

    is_thigh = (1.0 - _smoothstep(0.129, 0.170, thigh_r)) * _window(u_thigh, -0.02, 0.06, 0.89, 0.96)

    # Quadriceps: anterior & anterolateral thigh from below hip-flexors/glute-medius down to patella
    quad_top_z = 0.818 + 0.050 * _smoothstep(0.08, 0.15, ax)
    # Opposing fields share one curved border. Preserve a medial adductor wedge
    # near the groin, then let the hamstrings wrap farther around the distal thigh.
    posterior = -th_ant + 0.06 * th_lat
    split = 0.36 + 0.10 * (1.0 - _smoothstep(0.24, 0.70, u_thigh))
    ham_sector = _smoothstep(split - 0.19, split + 0.19, posterior)
    inner_edge = _smoothstep(0.235, 0.555, -th_lat - 0.42 * _smoothstep(0.27, 0.84, u_thigh))
    inner_edge *= (1.0 - _smoothstep(0.70, 0.88, u_thigh))
    quad_ang = (1.0 - ham_sector) * (1.0 - inner_edge)
    F[:, FINE_IDX["quadriceps"]] = (
        is_thigh
        * (1.0 - _smoothstep(quad_top_z - 0.016, quad_top_z + 0.016, z))
        * quad_ang
        * not_knee_cap
    )

    # Adductors: clean inner medial thigh wedge from groin down toward medial knee
    add_ang = inner_edge * (1.0 - ham_sector)
    F[:, FINE_IDX["adductors"]] = (
        is_thigh
        * _window(u_thigh, 0.02, 0.10, 0.82, 0.90)
        * add_ang
        * _smoothstep(0.014, 0.033, ax)
        * (1.0 - _smoothstep(0.815, 0.845, z))
    )

    # Hamstrings: full posterior thigh below gluteal fold down to back of knee
    F[:, FINE_IDX["hamstring"]] = (
        is_thigh
        * (1.0 - _smoothstep(glute_bot - 0.014, glute_bot + 0.016, z))
        * _window(u_thigh, 0.12, 0.205, 0.86, 0.94)
        * ham_sector
    )

    # -------------------------------------------------------------------------
    # 10. CALVES & TIBIALIS (Lower Leg)
    # -------------------------------------------------------------------------
    sh_rad_u = rad_shin / np.maximum(1e-5, shin_r[:, None])
    sh_ant = -sh_rad_u[:, 1]
    sh_lat = sh_rad_u[:, 0]
    is_shin = (1.0 - _smoothstep(0.085, 0.125, shin_r)) * _window(u_shin, 0.05, 0.13, 0.80, 0.89) * not_foot

    # Calves (Gastrocnemius & Soleus): posterior & posterolateral lower leg
    F[:, FINE_IDX["calves"]] = is_shin * _smoothstep(-0.22, 0.18, -sh_ant)

    # Tibialis Anterior: clean anterolateral shin strip (between tibia crest and outer calf!)
    F[:, FINE_IDX["tibialis"]] = is_shin * _smoothstep(0.10, 0.45, sh_ant) * _smoothstep(-0.25, 0.18, sh_lat)

    # Keep central lower crotch strictly neutral (clean anatomical mannequin gap)
    crotch_clear = 1.0 - (
        (1.0 - _smoothstep(0.023, 0.040, ax))
        * _window(z, 0.73, 0.77, 0.855, 0.885)
        * (1.0 - _smoothstep(0.010, 0.055, y))
    )
    F *= (not_head * not_foot * (1.0 - is_hand) * crotch_clear)[:, None]
    return F


def _extract_iso_curve_points(sub_mesh, coords, scalar_fn, mask_v):
    """Extract dense 3D points along the 0-crossing iso-contour of `scalar_fn` inside `mask_v`."""
    vals = scalar_fn(coords)
    pts = []
    for poly in sub_mesh.polygons:
        vs = poly.vertices
        if not all(mask_v[v] for v in vs):
            continue
        fvs = [float(vals[v]) for v in vs]
        if min(fvs) * max(fvs) > 0.0:
            continue
        crossings = []
        m = len(vs)
        for k in range(m):
            a, b = vs[k], vs[(k + 1) % m]
            fa, fb = fvs[k], fvs[(k + 1) % m]
            if fa * fb <= 0.0 and abs(fa - fb) > 1e-7:
                t = np.clip(fa / (fa - fb), 0.0, 1.0)
                pt = coords[a] * (1.0 - t) + coords[b] * t
                crossings.append(pt)
                pts.append(pt)
        if len(crossings) == 2:
            p0, p1 = crossings
            steps = max(2, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.0012)))
            for s_i in range(1, steps):
                frac = s_i / float(steps)
                pts.append(p0 * (1.0 - frac) + p1 * frac)
    return pts


def _extract_tier2_detail_points(sub_mesh, coords, reg_id_v, joints):
    """Extract all Tier-2 pure sculptural anatomical detail lines (half width, lighter opacity).

    Includes every Tier-2 anatomical detail specified in the Round 3 V2 brief:
      1. Quadriceps: vastus lateralis / rectus femoris / vastus medialis (teardrop) divisions
      2. Calves: gastrocnemius medial/lateral cleft + gastrocnemius-to-soleus curve
      3. Triceps: long head vs lateral head separation line
      4. Chest: clavicular-to-sternal division + subtle sub-clavicular line
      5. Serratus anterior: 3 slanted rib-serration digits
      6. Abs: 3 subtle horizontal tendinous intersections (lighter Tier-2!)
      7. Obliques: subtle upper rib-to-iliac contour
    """
    sh, el = joints["sh"], joints["el"]
    hip, kn, ank = joints["hip"], joints["kn"], joints["ank"]
    ax = np.abs(coords[:, 0])
    p_sym = np.stack([ax, coords[:, 1], coords[:, 2]], axis=1)

    u_arm, rad_arm = _along(p_sym, sh, el)
    arm_r = np.linalg.norm(rad_arm, axis=1)
    arm_dir = (el - sh) / np.linalg.norm(el - sh)
    arm_ant_dir = np.array([0.0, -1.0, 0.0], dtype=np.float32)
    arm_ant_dir -= np.dot(arm_ant_dir, arm_dir) * arm_dir
    arm_ant_dir /= np.linalg.norm(arm_ant_dir)
    arm_out_dir = np.cross(arm_ant_dir, arm_dir)
    arm_out_dir /= np.linalg.norm(arm_out_dir)
    arm_out = np.sum((rad_arm / np.maximum(1e-5, arm_r[:, None])) * arm_out_dir[None, :], axis=1)

    u_thigh, rad_thigh = _along(p_sym, hip, kn)
    th_r = np.linalg.norm(rad_thigh, axis=1)
    th_lat = rad_thigh[:, 0] / np.maximum(1e-5, th_r)

    u_shin, rad_shin = _along(p_sym, kn, ank)
    sh_r = np.linalg.norm(rad_shin, axis=1)
    sh_lat = rad_shin[:, 0] / np.maximum(1e-5, sh_r)

    pts = []

    # 1. Quadriceps sub-heads: Rectus Femoris medial & lateral borders + Vastus Medialis teardrop!
    m_quad = reg_id_v == (FINE_IDX["quadriceps"] + 1)
    # Lateral rectus femoris / vastus lateralis seam (curves gently outward toward upper thigh)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: th_lat - (0.23 + 0.24 * np.sin(np.pi * u_thigh)),
        m_quad & (u_thigh > 0.14) & (u_thigh < 0.84),
    )
    # Medial rectus femoris / vastus medialis (teardrop) seam (sweeps inward toward inner knee!)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: th_lat - (-0.16 + 0.14 * np.sin(np.clip((u_thigh - 0.55) * 4.0, -1.5, 1.5))),
        m_quad & (u_thigh > 0.20) & (u_thigh < 0.86),
    )

    # Follow the long axis of the hamstrings, sweeping towards the lateral tendon.
    m_ham = reg_id_v == (FINE_IDX["hamstring"] + 1)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: th_lat - (0.08 + 0.27 * _smoothstep(0.40, 0.86, u_thigh)),
        m_ham & (u_thigh > 0.32) & (u_thigh < 0.83),
    )
    # The forearm seam follows the elbow-to-wrist direction and fades before the wrist.
    u_fore, rad_fore = _along(p_sym, el, joints["wr"])
    fore_lat = rad_fore[:, 0] / np.maximum(1e-5, np.linalg.norm(rad_fore, axis=1))
    m_fore = reg_id_v == (FINE_IDX["forearm"] + 1)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: fore_lat - (0.21 - 0.42 * _smoothstep(0.10, 0.73, u_fore)),
        m_fore & (u_fore > 0.10) & (u_fore < 0.71),
    )

    # 2. Calves: Gastrocnemius medial/lateral cleft + curved lower gastroc-to-soleus arch
    m_calf = reg_id_v == (FINE_IDX["calves"] + 1)
    # Vertical cleft between medial & lateral gastroc heads (upper calf)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: sh_lat - 0.12 * np.sin(6.0 * u_shin),
        m_calf & (u_shin > 0.14) & (u_shin < 0.51) & (coords[:, 1] > 0.0),
    )
    # Curved lower arch separating gastrocnemius from soleus (medially sits slightly lower than laterally!)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: u_shin - (0.47 - 0.065 * sh_lat + 0.042 * np.sin(np.pi * np.abs(sh_lat))),
        m_calf & (u_shin > 0.34) & (u_shin < 0.64),
    )

    # 3. Triceps: Long head vs lateral head separation line on posterior/outer upper arm
    m_tri = reg_id_v == (FINE_IDX["triceps"] + 1)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: arm_out - (0.28 - 0.22 * (u_arm - 0.35)),
        m_tri & (u_arm > 0.25) & (u_arm < 0.78),
    )

    # 4. Chest: Subtle clavicular-to-sternal division line sweeping diagonally from medial clavicle to axilla
    m_chest = reg_id_v == (FINE_IDX["chest"] + 1)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: c[:, 2] - (1.285 - 0.042 * (np.abs(c[:, 0]) / 0.16)),
        m_chest & (ax > 0.015) & (ax < 0.155),
    )

    # 5. Serratus anterior: 3 slanted rib-serration digits on the lateral ribcage
    m_serr = reg_id_v == (FINE_IDX["serratus-anterior"] + 1)
    for z0 in (1.120, 1.150, 1.180):
        pts += _extract_iso_curve_points(
            sub_mesh, coords,
            lambda c, zb=z0: c[:, 2] - (zb + 0.28 * (np.abs(c[:, 0]) - 0.11)),
            m_serr,
        )

    # 6. Abs: 3 subtle horizontal tendinous intersections (Tier-2 light, NOT heavy!)
    m_abs = reg_id_v == (FINE_IDX["abs"] + 1)
    for z_band in (1.128, 1.072, 1.014):
        pts += _extract_iso_curve_points(
            sub_mesh, coords,
            lambda c, zb=z_band: c[:, 2] - zb + 0.005 * np.sin(np.pi * ax / 0.068),
            m_abs & (ax > 0.004),
        )

    # 7. Obliques: subtle slanted fiber/contour line from lower ribs toward iliac crest
    m_ob = reg_id_v == (FINE_IDX["obliques"] + 1)
    pts += _extract_iso_curve_points(
        sub_mesh, coords,
        lambda c: c[:, 2] - (0.985 + 0.35 * (np.abs(c[:, 0]) - 0.085)),
        m_ob & (coords[:, 1] < -0.025),
    )

    return np.asarray(pts, dtype=np.float32) if pts else np.zeros((1, 3), dtype=np.float32)


def _setup_bake_scene():
    bake_scene = bpy.data.scenes.new("__V3_AttrBake__")
    prev_scene = bpy.context.window.scene
    bpy.context.window.scene = bake_scene

    bake_scene.render.engine = "CYCLES"
    bake_scene.cycles.samples = 1
    bake_scene.cycles.use_denoising = False
    prefs = bpy.context.preferences.addons["cycles"].preferences
    bake_scene.cycles.device = "CPU"
    for bk in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = bk
            prefs.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(d.type == bk for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == bk
            bake_scene.cycles.device = "GPU"
            break

    bake_scene.render.bake.use_selected_to_active = False
    bake_scene.render.bake.margin = 16
    if hasattr(bake_scene.render.bake, "margin_type"):
        bake_scene.render.bake.margin_type = "EXTEND"
    bake_scene.render.bake.use_clear = True
    return bake_scene, prev_scene


def _bake_vertex_attributes_2k(sub_mesh, fine23, size=2048):
    """Cycles-GPU barycentric-bake 3D rest positions and all 23 smooth fields onto 2K UV."""
    bake_scene, prev_scene = _setup_bake_scene()
    work_obj = bpy.data.objects.new("__V3_BakeWork__", sub_mesh)
    bake_scene.collection.objects.link(work_obj)
    work_obj.matrix_world = Matrix.Identity(4)

    n_v = len(sub_mesh.vertices)
    n_packs = (len(FINE_23) + 2) // 3  # 8 packs for 23 regions
    for pack_i in range(n_packs):
        rgba = np.zeros((n_v, 4), dtype=np.float32)
        rgba[:, 3] = 1.0
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_23):
                rgba[:, ch] = fine23[:, k]
        attr = sub_mesh.attributes.new(f"v3_fpack_{pack_i}", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", rgba.ravel())

    mat = bpy.data.materials.new("__V3_BakeMat__")
    mat.use_nodes = True
    nt = mat.node_tree
    sub_mesh.materials.clear()
    sub_mesh.materials.append(mat)

    bpy.ops.object.select_all(action="DESELECT")
    work_obj.select_set(True)
    bake_scene.view_layers[0].objects.active = work_obj

    def _run_emit_bake(setup_fn, is_float=False):
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        emit = nt.nodes.new("ShaderNodeEmission")
        setup_fn(nt, emit)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

        img = bpy.data.images.new("__V3_TmpBake__", width=size, height=size, alpha=False, float_buffer=is_float)
        img.colorspace_settings.name = "Non-Color"
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.nodes.active = tex
        bpy.ops.object.bake(type="EMIT")

        buf = np.empty(size * size * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
        arr = buf.reshape((size, size, 4))[:, :, :3].copy()
        bpy.data.images.remove(img, do_unlink=True)
        return arr

    def _pos_setup(nt_, emit_):
        geom = nt_.nodes.new("ShaderNodeNewGeometry")
        add = nt_.nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        add.inputs[1].default_value = (2.0, 2.0, 2.0)
        nt_.links.new(geom.outputs["Position"], add.inputs[0])
        nt_.links.new(add.outputs["Vector"], emit_.inputs["Color"])

    raw_pos = _run_emit_bake(_pos_setup, is_float=True)
    valid_2k = np.any(raw_pos > 0.01, axis=2)
    pos3d_2k = raw_pos - 2.0

    fine23_2k = np.zeros((size, size, len(FINE_23)), dtype=np.float32)
    for pack_i in range(n_packs):
        aname = f"v3_fpack_{pack_i}"

        def _pack_setup(nt_, emit_, name=aname):
            attr_n = nt_.nodes.new("ShaderNodeAttribute")
            attr_n.attribute_name = name
            nt_.links.new(attr_n.outputs["Color"], emit_.inputs["Color"])

        arr_p = _run_emit_bake(_pack_setup, is_float=False)
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_23):
                fine23_2k[:, :, k] = arr_p[:, :, ch]

    bpy.context.window.scene = prev_scene
    bpy.data.scenes.remove(bake_scene, do_unlink=True)
    bpy.data.objects.remove(work_obj, do_unlink=True)
    bpy.data.materials.remove(mat, do_unlink=True)
    return pos3d_2k, valid_2k, fine23_2k


def bake_v3_23region_maps(body_obj, rig_obj, out_dir, size=2048):
    """Build all 23 clean 3D regions, Tier-1 + Tier-2 3D lines, interior gradients & Region ID color map."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[region_map] Building Subsurf-1 manifold mesh for 23-region 3D segmentation...")
    sub_mesh = _build_subdivided_rest_mesh(body_obj, levels=1)
    n_v = len(sub_mesh.vertices)
    coords = np.empty(n_v * 3, dtype=np.float32)
    sub_mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape((n_v, 3))
    normals = np.empty(n_v * 3, dtype=np.float32)
    sub_mesh.vertices.foreach_get("normal", normals)
    normals = normals.reshape((n_v, 3))

    # Strict 3D mirror index for guaranteed 100.00% Left/Right symmetry
    kd_verts = KDTree(n_v)
    for i in range(n_v):
        kd_verts.insert(coords[i], i)
    kd_verts.balance()
    mirror_idx = np.empty(n_v, dtype=np.int32)
    for i in range(n_v):
        _, j, _ = kd_verts.find((-coords[i, 0], coords[i, 1], coords[i, 2]))
        mirror_idx[i] = j

    neighbors = [set() for _ in range(n_v)]
    for e in sub_mesh.edges:
        a, b = e.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    neighbors = [list(s) for s in neighbors]

    joints = _get_rig_joints(rig_obj)
    fine23 = compute_23_anatomical_fields(coords, normals, joints)
    fine23 = 0.5 * (fine23 + fine23[mirror_idx])
    fine23 = _laplacian_smooth_fields(fine23, neighbors, iterations=8, alpha=0.45)
    fine23 = 0.5 * (fine23 + fine23[mirror_idx])

    # Bridge small neutral gaps at the hip and shoulder seams without growing
    # the coverage over the patella, elbow or wrist. Bake these scores into all maps.
    z, x = coords[:, 2], np.abs(coords[:, 0])
    join_hip = _window(z, 0.70, 0.735, 0.920, 0.960) * _window(x, 0.034, 0.054, 0.19, 0.22)
    join_shoulder = _window(z, 1.19, 1.23, 1.36, 1.38) * _window(x, 0.115, 0.155, 0.224, 0.26)
    join_scale = 1.0 + 1.7 * (join_hip + join_shoulder)
    # Scale all candidates equally, keeping the order and the values in [0, 1].
    fine23 *= np.minimum(join_scale, 1.0 / np.maximum(fine23.max(axis=1), 1e-6))[:, None]
    bg_threshold = 0.34
    scores_v = np.concatenate([np.full((n_v, 1), bg_threshold, dtype=np.float32), fine23], axis=1)
    reg_id_v = np.argmax(scores_v, axis=1).astype(np.int32)
    side_sign_v = np.where(coords[:, 0] >= 0.0, 1, -1).astype(np.int32)
    zone_id_v = np.where(reg_id_v > 0, reg_id_v * side_sign_v, 0)

    for side in (-1, 1):
        missing = [k for i, k in enumerate(FINE_23, 1) if not np.any(zone_id_v == i * side)]
        if missing:
            raise RuntimeError(f"Missing regions on side {side}: {missing}")
    # Verify all 23 regions are non-empty on the mesh and report vertex counts
    counts = {FINE_23[r - 1]: int(np.sum(reg_id_v == r)) for r in range(1, len(FINE_23) + 1)}
    empty = [k for k, v in counts.items() if v == 0]
    print(f"[region_map] 23-region vertex coverage: min={min(counts.values())}, empty={empty}")
    if empty:
        raise RuntimeError(f"Empty muscle regions on mesh: {empty}")

    # 1. Extract Tier-1 3D sub-edge partition boundary curves
    print("[region_map] Extracting Tier-1 3D partition curves...")
    t1_pts = []
    for poly in sub_mesh.polygons:
        vs = poly.vertices
        zs = [int(zone_id_v[v]) for v in vs]
        if len(set(zs)) <= 1:
            continue
        crossings = []
        m = len(vs)
        for k in range(m):
            a, b = vs[k], vs[(k + 1) % m]
            za, zb = int(zone_id_v[a]), int(zone_id_v[b])
            if za == zb:
                continue
            ra, rb = int(reg_id_v[a]), int(reg_id_v[b])
            if ra == rb and ra > 0:
                xa, xb = float(coords[a, 0]), float(coords[b, 0])
                t = np.clip(xa / (xa - xb), 0.0, 1.0) if abs(xa - xb) > 1e-7 else 0.5
            else:
                da = float(scores_v[a, ra] - scores_v[a, rb])
                db = float(scores_v[b, ra] - scores_v[b, rb])
                t = np.clip(da / (da - db), 0.0, 1.0) if abs(da - db) > 1e-7 else 0.5
            pt = coords[a] * (1.0 - t) + coords[b] * t
            crossings.append(pt)
            t1_pts.append(pt)
        # Triple junctions need a continuous spoke for each incoming boundary.
        if len(crossings) > 2:
            center = np.mean(crossings, axis=0)
            t1_pts.append(center)
            segments = [(p, center) for p in crossings]
        else:
            segments = [crossings] if len(crossings) == 2 else []
        for p0, p1 in segments:
            steps = max(2, math.ceil(float(np.linalg.norm(p1 - p0)) / 0.0008))
            for i in range(1, steps):
                t1_pts.append(p0 + (p1 - p0) * (i / steps))

    t1_pts = np.asarray(t1_pts, dtype=np.float32)
    kd_t1 = KDTree(len(t1_pts))
    for i in range(len(t1_pts)):
        kd_t1.insert(t1_pts[i], i)
    kd_t1.balance()

    # 2. Extract Tier-2 3D sculptural detail curves
    print("[region_map] Extracting Tier-2 3D anatomical detail curves...")
    t2_pts = _extract_tier2_detail_points(sub_mesh, coords, reg_id_v, joints)
    kd_t2 = KDTree(len(t2_pts))
    for i in range(len(t2_pts)):
        kd_t2.insert(t2_pts[i], i)
    kd_t2.balance()
    print(f"[region_map] Curves extracted: Tier-1={len(t1_pts):,} pts | Tier-2={len(t2_pts):,} pts")

    # Compute per-region max interior distance for balanced MuscleMap-style internal shading
    vert_d1 = np.empty(n_v, dtype=np.float32)
    for i in range(n_v):
        vert_d1[i] = kd_t1.find(coords[i])[2]
    reg_max_d = np.full(len(FINE_23) + 1, 0.042, dtype=np.float32)
    for r in range(1, len(FINE_23) + 1):
        mr = reg_id_v == r
        if np.any(mr):
            reg_max_d[r] = max(0.015, float(np.percentile(vert_d1[mr], 90)))

    # 3. Cycles GPU barycentric bake of 3D rest positions + 23 smooth fields at 2K
    print(f"[region_map] Barycentric GPU-baking 3D positions & 23 smooth fields at {size}x{size}...")
    pos3d_2k, valid_2k, fine23_2k = _bake_vertex_attributes_2k(sub_mesh, fine23, size=size)
    vy, vx = np.nonzero(valid_2k)
    n_valid = len(vy)
    pts_q = pos3d_2k[vy, vx]
    print(f"[region_map] Querying Tier-1 & Tier-2 3D distances on {n_valid:,} valid 2K texels...")

    d1_valid = np.empty(n_valid, dtype=np.float32)
    d2_valid = np.empty(n_valid, dtype=np.float32)
    for idx_q in range(n_valid):
        p_q = pts_q[idx_q]
        d1_valid[idx_q] = kd_t1.find(p_q)[2]
        d2_valid[idx_q] = kd_t2.find(p_q)[2]

    # Exact winning region & sub-pixel AA masks from the SAME smooth 2K fields (0px highlight bleed!)
    f_valid = fine23_2k[vy, vx]
    scores_q = np.concatenate([np.full((n_valid, 1), bg_threshold, dtype=np.float32), f_valid], axis=1)
    top1 = np.argmax(scores_q, axis=1)
    rows = np.arange(n_valid)
    top1_val = scores_q[rows, top1]
    scores_tmp = scores_q.copy()
    scores_tmp[rows, top1] = -1.0
    top2_val = np.max(scores_tmp, axis=1)

    margin_23 = np.empty((n_valid, len(FINE_23)), dtype=np.float32)
    for k in range(len(FINE_23)):
        rk = k + 1
        rival = np.where(top1 == rk, top2_val, top1_val)
        margin_23[:, k] = _smoothstep(-0.008, 0.008, scores_q[:, rk] - rival)

    # Save v3_lines_2k.png: R = Tier-1 dist/0.020, G = Tier-2 dist/0.020, B = interior gradient
    lines_arr = np.zeros((size, size, 4), dtype=np.float32)
    lines_arr[:, :, 0] = 1.0
    lines_arr[:, :, 1] = 1.0
    lines_arr[:, :, 2] = 0.5
    lines_arr[:, :, 3] = 1.0

    max_d_texel = reg_max_d[top1]
    d_norm = np.clip(d1_valid / np.maximum(0.014, max_d_texel), 0.0, 1.0)
    grad_val = np.where(top1 > 0, np.sqrt(d_norm) * 0.72 + d_norm * 0.28, 0.5).astype(np.float32)

    lines_arr[vy, vx, 0] = np.clip(d1_valid / 0.020, 0.0, 1.0)
    lines_arr[vy, vx, 1] = np.clip(d2_valid / 0.020, 0.0, 1.0)
    lines_arr[vy, vx, 2] = grad_val

    images = {}
    lg_img = bpy.data.images.new("v3_lines_2k", width=size, height=size, alpha=False)
    lg_img.colorspace_settings.name = "Non-Color"
    lg_img.pixels.foreach_set(lines_arr.ravel())
    lg_img.filepath_raw = str(out_dir / "v3_lines_2k.png")
    lg_img.file_format = "PNG"
    lg_img.save()
    images["lines"] = lg_img

    # Save 8 crisp 2K RGB region packs (23 muscles)
    n_packs = (len(FINE_23) + 2) // 3
    for pack_i in range(n_packs):
        arr = np.zeros((size, size, 4), dtype=np.float32)
        arr[:, :, 3] = 1.0
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_23):
                arr[vy, vx, ch] = margin_23[:, k]
        pname = f"v3_region_pack_{pack_i}"
        p_img = bpy.data.images.new(pname, width=size, height=size, alpha=False)
        p_img.colorspace_settings.name = "Non-Color"
        p_img.pixels.foreach_set(arr.ravel())
        p_img.filepath_raw = str(out_dir / f"{pname}.png")
        p_img.file_format = "PNG"
        p_img.save()
        images[pname] = p_img

    # Save crisp 2K Side-L mask (1.0 on Left +X, 0.0 on Right -X) & body-coverage mask
    side_arr = np.zeros((size, size, 4), dtype=np.float32)
    side_arr[:, :, 3] = 1.0
    side_l = _smoothstep(-0.0010, 0.0010, pts_q[:, 0])
    muscle_cov = np.clip(1.0 - _smoothstep(-0.008, 0.008, scores_q[:, 0] - np.max(scores_q[:, 1:], axis=1)), 0.0, 1.0)
    side_arr[vy, vx, 0] = side_l
    side_arr[vy, vx, 1] = muscle_cov
    side_arr[vy, vx, 2] = _smoothstep(-0.030, 0.055, pts_q[:, 1])
    s_img = bpy.data.images.new("v3_side_cov_2k", width=size, height=size, alpha=False)
    s_img.colorspace_settings.name = "Non-Color"
    s_img.pixels.foreach_set(side_arr.ravel())
    s_img.filepath_raw = str(out_dir / "v3_side_cov_2k.png")
    s_img.file_format = "PNG"
    s_img.save()
    images["side_cov"] = s_img

    # Save 2K Region ID distinct color map (for Row 2 Region ID verification render!)
    id_pal = np.zeros((len(FINE_23) + 1, 3), dtype=np.float32)
    id_pal[0] = (0.62, 0.62, 0.62)  # neutral head/hands/feet
    for k, name in enumerate(FINE_23):
        id_pal[k + 1] = hex_to_linear_rgb(REGION_COLORS_HEX[name])

    id_arr = np.full((size, size, 4), 1.0, dtype=np.float32)
    id_arr[:, :, :3] = id_pal[0]
    id_arr[vy, vx, :3] = id_pal[top1]
    id_img = bpy.data.images.new("v3_region_id_color_2k", width=size, height=size, alpha=False)
    id_img.colorspace_settings.name = "Linear Rec.709"
    id_img.pixels.foreach_set(id_arr.ravel())
    id_img.filepath_raw = str(out_dir / "v3_region_id_color_2k.png")
    id_img.file_format = "PNG"
    id_img.save()
    images["region_id_color"] = id_img

    # Also compute exact 3D centroid of every region (Left side +X) in rest space for clean Atlas callout labels!
    centroids_3d = {}
    for k, name in enumerate(FINE_23):
        m = (reg_id_v == (k + 1)) & (coords[:, 0] >= 0.0)
        if np.any(m):
            centroids_3d[name] = tuple(float(v) for v in np.mean(coords[m], axis=0))

    bpy.data.meshes.remove(sub_mesh, do_unlink=True)
    print(f"[region_map] Baked 23-region 2K maps + Tier-1/Tier-2 lines + Region ID atlas into {out_dir}")
    return images, centroids_3d
