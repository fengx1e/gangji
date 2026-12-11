"""3D-manifold muscle region segmentation, fine sub-region splits, and seam-free 2K map baking.

Clean-room 3D anatomical partitioning built on top of the CC0 MPFB mesh and the
existing 17-muscle UV masks (originally baked from Diego Lujan Garcia's ecorche,
CC BY 4.0). All scalar muscle fields are strictly symmetrized across X = 0 and
Laplacian-smoothed along 3D manifold mesh edges before barycentric 2K baking,
and both the 3D-uniform-width partition lines and the 21 crisp L/R highlight
masks are derived from the exact same continuous fields so there is zero UV-seam
breakage, zero highlight bleed, and zero jagged stairstepping.
"""

import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.kdtree import KDTree


# Original 17 catalog muscle channels packed in anatomy_mask_pack_0..5 (RGB triplets)
BASE_17 = (
    "chest", "triceps", "deltoids", "abs", "upper-back", "biceps",
    "forearm", "quadriceps", "gluteal", "hamstring", "calves", "lower-back",
    "trapezius", "obliques", "adductors", "neck", "tibialis",
)
BASE_IDX = {name: i for i, name in enumerate(BASE_17)}

# Expanded 21 fine anatomical regions (each independently addressable on Left / Right)
FINE_21 = (
    "chest",
    "deltoid-anterior",
    "deltoid-lateral",
    "deltoid-posterior",
    "biceps",
    "triceps",
    "forearm",
    "abs",
    "obliques",
    "trapezius",
    "rhomboids",
    "lats",
    "lower-back",
    "gluteal",
    "glute-medius",
    "quadriceps",
    "adductors",
    "hamstring",
    "calves",
    "tibialis",
    "neck",
)
FINE_IDX = {name: i for i, name in enumerate(FINE_21)}


def _smoothstep(lo, hi, val):
    t = np.clip((val - lo) / np.maximum(1e-8, hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss(val, center, spread):
    return np.exp(-(((val - center) / np.maximum(1e-8, spread)) ** 2))


def _bilinear_sample(img_arr, uv_xy):
    """Vectorized bilinear sample of an (H, W, C) float32 image at UV coords (N, 2)."""
    h, w = img_arr.shape[:2]
    u = np.clip(uv_xy[:, 0], 0.0, 1.0) * (w - 1)
    v = np.clip(uv_xy[:, 1], 0.0, 1.0) * (h - 1)
    x0 = np.floor(u).astype(np.int32)
    y0 = np.floor(v).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    fx = (u - x0)[:, None]
    fy = (v - y0)[:, None]
    c00 = img_arr[y0, x0]
    c10 = img_arr[y0, x1]
    c01 = img_arr[y1, x0]
    c11 = img_arr[y1, x1]
    return (c00 * (1.0 - fx) + c10 * fx) * (1.0 - fy) + (c01 * (1.0 - fx) + c11 * fx) * fy


def _gaussian_blur_2d(arr, sigma=4.0):
    """Pure-NumPy separable 2D Gaussian blur for (H, W, C) float32 arrays."""
    radius = max(1, int(round(sigma * 3.0)))
    xs = np.arange(-radius, radius + 1, dtype=np.float32)
    kern = np.exp(-0.5 * (xs / sigma) ** 2)
    kern /= kern.sum()

    def _blur_1d(data, axis):
        pad = [(0, 0)] * data.ndim
        pad[axis] = (radius, radius)
        padded = np.pad(data, pad, mode="edge")
        out = np.zeros_like(data, dtype=np.float32)
        for k_i, w in enumerate(kern):
            sl = [slice(None)] * data.ndim
            sl[axis] = slice(k_i, k_i + data.shape[axis])
            out += w * padded[tuple(sl)]
        return out

    return _blur_1d(_blur_1d(arr, axis=1), axis=0)


def load_source_packs(display_blend_path):
    """Load the 6 packed 17-muscle UV masks and normal map from display/ex_0025-display.blend."""
    pack_names = [f"anatomy_mask_pack_{i}" for i in range(6)]
    wanted = set(pack_names) | {"anatomy_normal_2k"}
    loaded = {}
    with bpy.data.libraries.load(str(display_blend_path), link=False) as (data_from, data_to):
        data_to.images = [name for name in data_from.images if name in wanted]
    for img in bpy.data.images:
        if img.name in wanted and img.name not in loaded:
            w, h = img.size
            if w > 0 and h > 0:
                buf = np.empty(w * h * 4, dtype=np.float32)
                img.pixels.foreach_get(buf)
                loaded[img.name] = buf.reshape((h, w, 4))[:, :, :3].copy()
    packs = [loaded[n] for n in pack_names]
    normal_arr = loaded.get("anatomy_normal_2k")
    return packs, normal_arr


def make_soft_normal_image(normal_arr, out_path, sigma=5.0):
    """Create a pre-blurred soft tangent-space normal map (for Step 2 <= 0.15 comparison)."""
    blurred = _gaussian_blur_2d(normal_arr, sigma=sigma)
    nx = blurred[:, :, 0] * 2.0 - 1.0
    ny = blurred[:, :, 1] * 2.0 - 1.0
    nz = np.maximum(0.25, blurred[:, :, 2] * 2.0 - 1.0)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    res = np.ones((normal_arr.shape[0], normal_arr.shape[1], 4), dtype=np.float32)
    res[:, :, 0] = np.clip((nx * inv_len) * 0.5 + 0.5, 0.0, 1.0)
    res[:, :, 1] = np.clip((ny * inv_len) * 0.5 + 0.5, 0.0, 1.0)
    res[:, :, 2] = np.clip((nz * inv_len) * 0.5 + 0.5, 0.0, 1.0)

    h, w = res.shape[:2]
    img = bpy.data.images.new("v3_normal_soft_2k", width=w, height=h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(res.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    return img


def _build_subdivided_rest_mesh(body_obj, levels=1):
    """Create a temporary Catmull-Clark subdivided rest-pose copy of the MPFB body."""
    tmp_mesh = body_obj.data.copy()
    tmp_obj = bpy.data.objects.new("__V3_Subdiv_Work__", tmp_mesh)
    bpy.context.scene.collection.objects.link(tmp_obj)
    tmp_obj.matrix_world = Matrix.Identity(4)
    tmp_obj.modifiers.clear()
    if levels > 0:
        mod = tmp_obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = levels
        mod.render_levels = levels
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = tmp_obj.evaluated_get(dg)
    out_mesh = bpy.data.meshes.new_from_object(eval_obj)
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    bpy.data.meshes.remove(tmp_mesh, do_unlink=True)
    return out_mesh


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


def _bake_vertex_attributes_2k(sub_mesh, fine21, size=2048):
    """Cycles-GPU barycentric-bake exact 3D rest positions AND all 21 smooth muscle fields to 2K!

    Eliminates all Voronoi/nearest-neighbor artifacts: every 2K pixel receives smooth
    triangle-barycentric interpolated values directly from the Subsurf-1 manifold mesh.
    """
    bake_scene, prev_scene = _setup_bake_scene()

    work_obj = bpy.data.objects.new("__V3_BakeWork__", sub_mesh)
    bake_scene.collection.objects.link(work_obj)
    work_obj.matrix_world = Matrix.Identity(4)

    # Store 7 FLOAT_COLOR vertex attributes (3 muscles per pack -> 21 muscles)
    n_v = len(sub_mesh.vertices)
    for pack_i in range(7):
        rgba = np.zeros((n_v, 4), dtype=np.float32)
        rgba[:, 3] = 1.0
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_21):
                rgba[:, ch] = fine21[:, k]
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

    # 1. Bake exact 3D rest position (+2.0 offset so valid texels are strictly > 0.01)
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

    # 2. Bake all 7 smooth barycentric muscle-field packs (21 channels total)
    fine21_2k = np.zeros((size, size, len(FINE_21)), dtype=np.float32)
    for pack_i in range(7):
        aname = f"v3_fpack_{pack_i}"

        def _pack_setup(nt_, emit_, name=aname):
            attr_n = nt_.nodes.new("ShaderNodeAttribute")
            attr_n.attribute_name = name
            nt_.links.new(attr_n.outputs["Color"], emit_.inputs["Color"])

        arr_p = _run_emit_bake(_pack_setup, is_float=False)
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_21):
                fine21_2k[:, :, k] = arr_p[:, :, ch]

    # Cleanup temp bake scene & material
    bpy.context.window.scene = prev_scene
    bpy.data.scenes.remove(bake_scene, do_unlink=True)
    bpy.data.objects.remove(work_obj, do_unlink=True)
    bpy.data.materials.remove(mat, do_unlink=True)
    return pos3d_2k, valid_2k, fine21_2k


def _laplacian_smooth_fields(fields, neighbors, iterations=12, alpha=0.50):
    """Smooth scalar fields (N_verts, K) directly along 3D manifold mesh edges."""
    out = fields.copy()
    deg = np.array([max(1, len(nb)) for nb in neighbors], dtype=np.float32)[:, None]
    src = []
    dst = []
    for i, nbs in enumerate(neighbors):
        for j in nbs:
            src.append(j)
            dst.append(i)
    src = np.asarray(src, dtype=np.int32)
    dst = np.asarray(dst, dtype=np.int32)

    for _ in range(iterations):
        acc = np.zeros_like(out)
        np.add.at(acc, dst, out[src])
        avg = acc / deg
        out = out * (1.0 - alpha) + avg * alpha
    return out


def _get_rig_joints(rig):
    def h(name):
        return rig.data.bones[name].head_local.copy()

    return {
        "shoulder_l": h("upperarm01.L"),
        "elbow_l": h("lowerarm01.L"),
        "wrist_l": h("wrist.L"),
        "hip_l": h("upperleg01.L"),
        "knee_l": h("lowerleg01.L"),
        "ankle_l": h("foot.L"),
        "head": h("head"),
        "neck": h("neck01"),
    }


def _compute_fine_21_fields(coords, normals, base17, joints):
    """Convert smoothed, symmetrized 17 base masks + clean 3D anatomical landmarks into 21 clean muscle fields."""
    n = len(coords)
    x = coords[:, 0]
    y = coords[:, 1]
    z = coords[:, 2]
    ax = np.abs(x)
    p_sym = np.stack([ax, y, z], axis=1)

    sh = np.array(joints["shoulder_l"], dtype=np.float32)
    el = np.array(joints["elbow_l"], dtype=np.float32)
    wr = np.array(joints["wrist_l"], dtype=np.float32)

    # Clean smooth body envelope gates: head/face, hands, and feet stay cleanly neutral (no clutter lines)
    # Taper neck gracefully below jawline (lower in front under chin, slightly higher in back for upper traps)
    jaw_z = 1.445 + 0.030 * _smoothstep(-0.02, 0.06, y)
    not_head = 1.0 - _smoothstep(jaw_z - 0.025, jaw_z + 0.015, z)
    not_foot = _smoothstep(0.095, 0.140, z)

    fore_axis = wr - el
    fore_len2 = float(np.dot(fore_axis, fore_axis))
    u_fore = np.sum((p_sym - el) * fore_axis, axis=1) / fore_len2
    rad_fore = np.linalg.norm((p_sym - el) - u_fore[:, None] * fore_axis[None, :], axis=1)
    is_hand = _smoothstep(0.76, 0.89, u_fore) * (1.0 - _smoothstep(0.075, 0.115, rad_fore)) * _smoothstep(0.32, 0.40, ax)
    body_gate = not_head * not_foot * (1.0 - is_hand)

    # Clean neutral pelvic/groin triangle in front crotch so quads/adductors/abs separate cleanly
    crotch_clear = 1.0 - (
        (1.0 - _smoothstep(0.036, 0.072, ax))
        * _smoothstep(0.75, 0.80, z)
        * (1.0 - _smoothstep(0.89, 0.94, z))
        * (1.0 - _smoothstep(0.015, 0.065, y))
    )
    body_gate = body_gate * crotch_clear

    fine = np.zeros((n, len(FINE_21)), dtype=np.float32)

    # Start with smoothed 17 base channels
    for name in (
        "chest", "biceps", "triceps", "forearm", "abs", "obliques",
        "trapezius", "lower-back", "quadriceps", "adductors", "hamstring",
        "calves", "tibialis", "neck",
    ):
        fine[:, FINE_IDX[name]] = base17[:, BASE_IDX[name]]

    # 0. Refine Chest lower arc cleanly (eliminate any tiny tendon/rib notches from raw source mask)
    front_n = _smoothstep(-0.05, 0.45, -normals[:, 1])
    pec_fill = (
        _smoothstep(1.225, 1.260, z)
        * (1.0 - _smoothstep(1.375, 1.405, z))
        * (1.0 - _smoothstep(0.145, 0.185, ax))
        * _smoothstep(0.000, 0.012, ax)
        * front_n
    )
    fine[:, FINE_IDX["chest"]] = np.maximum(fine[:, FINE_IDX["chest"]], pec_fill * 0.82)
    # Trim any stray pec noise below lower pectoral curve (z < 1.215)
    fine[:, FINE_IDX["chest"]] *= _smoothstep(1.195, 1.235, z)

    # 1. Split `deltoids` -> anterior / lateral / posterior smoothly around shoulder cap
    delt_all = base17[:, BASE_IDX["deltoids"]]
    cap_c = np.array([sh[0] + 0.025, sh[1] - 0.005, sh[2] - 0.020], dtype=np.float32)
    rel_d = p_sym - cap_c[None, :]
    n_sym_x = np.abs(normals[:, 0])
    n_y = normals[:, 1]
    dir_ant = np.clip(-0.68 * n_y - 0.32 * (rel_d[:, 1] / (np.linalg.norm(rel_d[:, :2], axis=1) + 1e-5)), -1.0, 1.0)
    w_ant = _smoothstep(0.12, 0.44, dir_ant)
    w_post = _smoothstep(0.10, 0.42, -dir_ant)
    w_lat = np.clip(1.0 - w_ant - w_post, 0.0, 1.0)
    w_sum = np.maximum(1e-5, w_ant + w_lat + w_post)
    fine[:, FINE_IDX["deltoid-anterior"]] = delt_all * (w_ant / w_sum)
    fine[:, FINE_IDX["deltoid-lateral"]] = delt_all * (w_lat / w_sum)
    fine[:, FINE_IDX["deltoid-posterior"]] = delt_all * (w_post / w_sum)

    # 2. Split `upper-back` cleanly into `rhomboids` (smooth medial scapular kite) & `lats` (sweeping V-taper fan!)
    uback = base17[:, BASE_IDX["upper-back"]]
    traps = base17[:, BASE_IDX["trapezius"]]
    lback = base17[:, BASE_IDX["lower-back"]]
    back_n = _smoothstep(-0.05, 0.40, normals[:, 1])

    # Close any internal tendon notches in the upper/mid back first so lats & rhomboids form clean continuous sheets
    back_sheet = np.maximum(uback, 0.85 * _smoothstep(1.02, 1.09, z) * (1.0 - _smoothstep(1.33, 1.38, z))
                            * (1.0 - _smoothstep(0.175, 0.215, ax)) * back_n)

    # Rhomboids: clean anatomical diamond/trapezoid between the scapulae (z in [1.20, 1.35], width tapers smoothly)
    rhomb_half_w = 0.095 - 0.025 * np.abs((z - 1.275) / 0.085)
    rhomb_zone = (
        (1.0 - _smoothstep(rhomb_half_w - 0.020, rhomb_half_w + 0.020, ax))
        * _smoothstep(1.185, 1.225, z)
        * (1.0 - _smoothstep(1.335, 1.375, z))
        * back_n
    )
    # Lower back: clean paraspinal vertical columns below rhomboids & medial to sweeping lats (z in [0.97, 1.19])
    lback_clean = (
        (1.0 - _smoothstep(0.068, 0.098, ax))
        * _smoothstep(0.955, 0.995, z)
        * (1.0 - _smoothstep(1.170, 1.210, z))
        * back_n
    )
    # Lats: broad sweeping V-taper sheet curving upward & outward from lower thoracic/lumbar into rear armpit!
    # Inner lat border slopes cleanly outward as z rises (V-shape!)
    lat_inner_x = 0.062 + 0.032 * _smoothstep(1.06, 1.28, z)
    lat_zone = (
        _smoothstep(lat_inner_x - 0.022, lat_inner_x + 0.022, ax)
        * (1.0 - _smoothstep(0.185, 0.230, ax))
        * _smoothstep(1.005, 1.060, z)
        * (1.0 - _smoothstep(1.315, 1.360, z))
        * _smoothstep(-0.01, 0.045, y)
    )
    # Upper/mid trapezius sits cleanly above rhomboids & curves smoothly out to shoulders
    trap_clean = np.maximum(traps, 0.85 * (1.0 - _smoothstep(0.065 + 0.09 * _smoothstep(1.36, 1.44, z),
                                                            0.105 + 0.09 * _smoothstep(1.36, 1.44, z), ax))
                            * _smoothstep(1.335, 1.375, z) * (1.0 - _smoothstep(1.455, 1.485, z)) * back_n)

    fine[:, FINE_IDX["rhomboids"]] = np.maximum(back_sheet * rhomb_zone, rhomb_zone * 0.85)
    fine[:, FINE_IDX["lats"]] = np.maximum(uback * (1.0 - 0.90 * rhomb_zone) * (1.0 - 0.85 * lback_clean), lat_zone * 0.88)
    fine[:, FINE_IDX["lower-back"]] = np.maximum(lback * (1.0 - 0.80 * lat_zone), lback_clean * 0.88)
    fine[:, FINE_IDX["trapezius"]] = trap_clean * (1.0 - 0.85 * rhomb_zone)

    # 3. Clean `glute-medius` (upper-outer hip abductor crescent, clearly readable in BOTH Back & 3/4 views!)
    glute = base17[:, BASE_IDX["gluteal"]]
    obliq = base17[:, BASE_IDX["obliques"]]
    quad = base17[:, BASE_IDX["quadriceps"]]
    # Crescent curve sitting above & lateral to gluteus maximus along the iliac crest:
    # z rises slightly toward the outer/rear hip (0.87..1.00), ax > 0.095, lateral-posterior arc
    gmed_z_lo = 0.885 - 0.030 * _smoothstep(0.11, 0.17, ax)
    gmed_z_hi = 0.995 - 0.015 * _smoothstep(0.12, 0.18, ax)
    gmed_zone = (
        _smoothstep(0.092, 0.122, ax)
        * _smoothstep(gmed_z_lo - 0.018, gmed_z_lo + 0.018, z)
        * (1.0 - _smoothstep(gmed_z_hi - 0.018, gmed_z_hi + 0.018, z))
        * _smoothstep(-0.045, 0.005, y)
        * (1.0 - _smoothstep(0.088, 0.125, y))
        * _smoothstep(0.12, 0.45, n_sym_x + 0.35 * np.maximum(0.0, normals[:, 1]))
    )
    fine[:, FINE_IDX["glute-medius"]] = np.maximum(glute * gmed_zone, gmed_zone * 0.92)
    fine[:, FINE_IDX["gluteal"]] = glute * (1.0 - 0.92 * gmed_zone)
    fine[:, FINE_IDX["obliques"]] = obliq * (1.0 - 0.85 * gmed_zone)
    fine[:, FINE_IDX["quadriceps"]] = quad * (1.0 - 0.85 * gmed_zone)

    # 4. Refine neck so it forms clean graceful SCM straps below jawline (no boxy collar ring!)
    fine[:, FINE_IDX["neck"]] *= _smoothstep(1.370, 1.400, z) * (1.0 - _smoothstep(1.445, 1.475, z))

    # Apply smooth body envelope gate
    fine *= body_gate[:, None]
    return fine, body_gate


def bake_v3_muscle_maps(body_obj, rig_obj, display_blend_path, out_dir, size=2048):
    """Compute seam-free 3D-manifold muscle boundaries, interior gradients, and 21 crisp L/R masks."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[region_map] Loading source 17-muscle UV packs (CC BY 4.0)...")
    packs17, normal_arr = load_source_packs(display_blend_path)

    soft_norm_img = None
    if normal_arr is not None:
        soft_norm_img = make_soft_normal_image(normal_arr, out_dir / "v3_normal_soft_2k.png", sigma=5.0)

    print("[region_map] Building Subsurf-1 manifold mesh for 3D symmetric segmentation...")
    sub_mesh = _build_subdivided_rest_mesh(body_obj, levels=1)
    n_v = len(sub_mesh.vertices)
    coords = np.empty(n_v * 3, dtype=np.float32)
    sub_mesh.vertices.foreach_get("co", coords)
    coords = coords.reshape((n_v, 3))
    normals = np.empty(n_v * 3, dtype=np.float32)
    sub_mesh.vertices.foreach_get("normal", normals)
    normals = normals.reshape((n_v, 3))

    # Sample 17 original UV masks onto the 3D manifold vertices
    uv_layer = sub_mesh.uv_layers.active.data
    vert_uv_sum = np.zeros((n_v, 2), dtype=np.float32)
    vert_uv_cnt = np.zeros(n_v, dtype=np.float32)
    for poly in sub_mesh.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            u, v = uv_layer[li].uv
            vert_uv_sum[vi, 0] += u
            vert_uv_sum[vi, 1] += v
            vert_uv_cnt[vi] += 1.0
    vert_uv = vert_uv_sum / np.maximum(1.0, vert_uv_cnt[:, None])

    base17 = np.zeros((n_v, len(BASE_17)), dtype=np.float32)
    for p_i, pack in enumerate(packs17):
        sampled = _bilinear_sample(pack, vert_uv)
        for ch in range(3):
            idx = p_i * 3 + ch
            if idx < len(BASE_17):
                base17[:, idx] = sampled[:, ch]

    # Strict 3D Left-Right mirror symmetrization across X = 0
    kd_verts = KDTree(n_v)
    for i in range(n_v):
        kd_verts.insert(coords[i], i)
    kd_verts.balance()

    mirror_idx = np.empty(n_v, dtype=np.int32)
    for i in range(n_v):
        _, j, _ = kd_verts.find((-coords[i, 0], coords[i, 1], coords[i, 2]))
        mirror_idx[i] = j
    base17 = 0.5 * (base17 + base17[mirror_idx])

    # Build 3D edge adjacency and apply strong smooth 3D Laplacian filtering (eliminates all raw jagged notches!)
    neighbors = [set() for _ in range(n_v)]
    for e in sub_mesh.edges:
        a, b = e.vertices
        neighbors[a].add(b)
        neighbors[b].add(a)
    neighbors = [list(s) for s in neighbors]

    base17 = _laplacian_smooth_fields(base17, neighbors, iterations=14, alpha=0.50)
    base17 = 0.5 * (base17 + base17[mirror_idx])

    joints = _get_rig_joints(rig_obj)
    fine21, _ = _compute_fine_21_fields(coords, normals, base17, joints)
    fine21 = _laplacian_smooth_fields(fine21, neighbors, iterations=12, alpha=0.48)
    fine21 = 0.5 * (fine21 + fine21[mirror_idx])

    # Background threshold competes with the 21 smooth muscle fields
    bg_threshold = 0.34
    scores_v = np.concatenate([np.full((n_v, 1), bg_threshold, dtype=np.float32), fine21], axis=1)
    reg_id_v = np.argmax(scores_v, axis=1).astype(np.int32)
    side_sign_v = np.where(coords[:, 0] >= 0.0, 1, -1).astype(np.int32)
    zone_id_v = np.where(reg_id_v > 0, reg_id_v * side_sign_v, 0)

    # Extract exact sub-edge 3D iso-contour boundary curves on the smoothed manifold mesh
    print("[region_map] Extracting smooth 3D sub-edge partition boundary curves...")
    dense_pts = []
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
            dense_pts.append(pt)
        if len(crossings) == 2:
            p0, p1 = crossings
            seg_len = float(np.linalg.norm(p1 - p0))
            steps = max(2, int(math.ceil(seg_len / 0.0012)))
            for s_i in range(1, steps):
                frac = s_i / float(steps)
                dense_pts.append(p0 * (1.0 - frac) + p1 * frac)

    # Also add subtle horizontal abdominal tendinous intersection lines inside `abs` (MuscleMap style!)
    abs_mask_v = reg_id_v == (FINE_IDX["abs"] + 1)
    for z_band in (1.195, 1.132, 1.068):
        for poly in sub_mesh.polygons:
            vs = poly.vertices
            if not all(abs_mask_v[v] for v in vs):
                continue
            zs = [float(coords[v, 2] - z_band) for v in vs]
            if min(zs) * max(zs) > 0.0:
                continue
            crossings = []
            m = len(vs)
            for k in range(m):
                a, b = vs[k], vs[(k + 1) % m]
                za_b, zb_b = zs[k], zs[(k + 1) % m]
                if za_b * zb_b <= 0.0 and abs(za_b - zb_b) > 1e-7:
                    t = np.clip(za_b / (za_b - zb_b), 0.0, 1.0)
                    pt = coords[a] * (1.0 - t) + coords[b] * t
                    crossings.append(pt)
                    dense_pts.append(pt)
            if len(crossings) == 2:
                p0, p1 = crossings
                steps = max(2, int(math.ceil(float(np.linalg.norm(p1 - p0)) / 0.0012)))
                for s_i in range(1, steps):
                    frac = s_i / float(steps)
                    dense_pts.append(p0 * (1.0 - frac) + p1 * frac)

    dense_pts = np.asarray(dense_pts, dtype=np.float32)
    print(f"[region_map] Extracted {len(dense_pts):,} dense 3D boundary curve samples.")

    kd_bound = KDTree(len(dense_pts))
    for i in range(len(dense_pts)):
        kd_bound.insert(dense_pts[i], i)
    kd_bound.balance()

    # Per-region max interior distance for balanced MuscleMap-style internal shading gradients
    vert_d3d = np.empty(n_v, dtype=np.float32)
    for i in range(n_v):
        vert_d3d[i] = kd_bound.find(coords[i])[2]
    reg_max_d = np.full(len(FINE_21) + 1, 0.042, dtype=np.float32)
    for r in range(1, len(FINE_21) + 1):
        mr = reg_id_v == r
        if np.any(mr):
            reg_max_d[r] = max(0.016, float(np.percentile(vert_d3d[mr], 90)))

    # Barycentric Cycles-GPU bake of BOTH 3D rest positions AND all 21 smooth muscle fields at 2K!
    # This guarantees 100% sub-pixel lock between the 21 highlight masks and the 3D partition lines!
    print(f"[region_map] Barycentric GPU-baking 3D positions & 21 smooth fields at {size}x{size}...")
    pos3d_2k, valid_2k, fine21_2k = _bake_vertex_attributes_2k(sub_mesh, fine21, size=size)

    vy, vx = np.nonzero(valid_2k)
    n_valid = len(vy)
    pts_q = pos3d_2k[vy, vx]
    print(f"[region_map] Evaluating exact 3D boundary distances on {n_valid:,} valid 2K texels...")

    d3d_valid = np.empty(n_valid, dtype=np.float32)
    for idx_q in range(n_valid):
        d3d_valid[idx_q] = kd_bound.find(pts_q[idx_q])[2]

    # Exact winning region & sub-pixel margin directly from the barycentric-baked smooth 2K fields!
    f_valid = fine21_2k[vy, vx]  # (N_valid, 21)
    scores_q = np.concatenate([np.full((n_valid, 1), bg_threshold, dtype=np.float32), f_valid], axis=1)
    top1 = np.argmax(scores_q, axis=1)
    rows = np.arange(n_valid)
    top1_val = scores_q[rows, top1]
    scores_tmp = scores_q.copy()
    scores_tmp[rows, top1] = -1.0
    top2_val = np.max(scores_tmp, axis=1)

    # Crisp anti-aliased masks centered DEAD ON the exact 3D boundary line (0.00 px bleed!)
    margin_21 = np.empty((n_valid, len(FINE_21)), dtype=np.float32)
    for k in range(len(FINE_21)):
        rk = k + 1
        rival = np.where(top1 == rk, top2_val, top1_val)
        margin_21[:, k] = _smoothstep(-0.008, 0.008, scores_q[:, rk] - rival)

    # Build 2K lines + per-muscle interior gradient + body-muscle coverage map
    lines_grad = np.zeros((size, size, 4), dtype=np.float32)
    lines_grad[:, :, 0] = 1.0
    lines_grad[:, :, 1] = 0.5
    lines_grad[:, :, 2] = 0.0
    lines_grad[:, :, 3] = 1.0

    max_d_texel = reg_max_d[top1]
    d_norm = np.clip(d3d_valid / np.maximum(0.015, max_d_texel), 0.0, 1.0)
    grad_val = np.where(top1 > 0, np.sqrt(d_norm) * 0.72 + d_norm * 0.28, 0.5).astype(np.float32)
    muscle_cov = np.clip(1.0 - _smoothstep(-0.008, 0.008, scores_q[:, 0] - np.max(scores_q[:, 1:], axis=1)), 0.0, 1.0)

    lines_grad[vy, vx, 0] = np.clip(d3d_valid / 0.020, 0.0, 1.0)
    lines_grad[vy, vx, 1] = grad_val
    lines_grad[vy, vx, 2] = muscle_cov

    images = {}
    if soft_norm_img is not None:
        images["normal_soft"] = soft_norm_img

    lg_img = bpy.data.images.new("v3_lines_grad_2k", width=size, height=size, alpha=False)
    lg_img.colorspace_settings.name = "Non-Color"
    lg_img.pixels.foreach_set(lines_grad.ravel())
    lg_img.filepath_raw = str(out_dir / "v3_lines_grad_2k.png")
    lg_img.file_format = "PNG"
    lg_img.save()
    images["lines_grad"] = lg_img

    # Save 7 crisp 2K RGB region packs (21 fine muscles)
    for pack_i in range(7):
        arr = np.zeros((size, size, 4), dtype=np.float32)
        arr[:, :, 3] = 1.0
        for ch in range(3):
            k = pack_i * 3 + ch
            if k < len(FINE_21):
                arr[vy, vx, ch] = margin_21[:, k]
        pname = f"v3_region_pack_{pack_i}"
        p_img = bpy.data.images.new(pname, width=size, height=size, alpha=False)
        p_img.colorspace_settings.name = "Non-Color"
        p_img.pixels.foreach_set(arr.ravel())
        p_img.filepath_raw = str(out_dir / f"{pname}.png")
        p_img.file_format = "PNG"
        p_img.save()
        images[pname] = p_img

    # Save crisp 2K Side-L mask (1.0 on Left +X, 0.0 on Right -X)
    side_arr = np.zeros((size, size, 4), dtype=np.float32)
    side_arr[:, :, 3] = 1.0
    side_l = _smoothstep(-0.0010, 0.0010, pts_q[:, 0])
    side_arr[vy, vx, 0] = side_l
    side_arr[vy, vx, 1] = side_l
    side_arr[vy, vx, 2] = side_l
    s_img = bpy.data.images.new("v3_side_l_2k", width=size, height=size, alpha=False)
    s_img.colorspace_settings.name = "Non-Color"
    s_img.pixels.foreach_set(side_arr.ravel())
    s_img.filepath_raw = str(out_dir / "v3_side_l_2k.png")
    s_img.file_format = "PNG"
    s_img.save()
    images["side_l"] = s_img

    bpy.data.meshes.remove(sub_mesh, do_unlink=True)
    print(f"[region_map] Baked 2K smooth barycentric lines, gradients & 21 fine masks into {out_dir}")
    return images
