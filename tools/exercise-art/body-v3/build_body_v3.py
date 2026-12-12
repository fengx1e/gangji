r"""Round 3 (V3): Clean Muscular CC0 MPFB Body, 23-Region 3D Map & Two-Tier Lines.

Headless reproducible Blender 4.5 pipeline:
  - 100% pure CC0 MPFB base human tuned exclusively via MPFB built-in macro +
    local muscle targets (zero coordinate-pushed vertex bumps, zero normal maps).
  - Subdivision Surface (viewport 1, render 2) + smooth shading + sealed
    sculptural minimal mannequin head.
  - 23 canonical L/R-addressable muscle regions matching `muscle-regions.json`,
    derived directly in 3D space on the new muscular body (zero legacy masks).
  - Two-tier 3D-uniform-width lines:
      * Tier-1: 23 highlightable region boundaries (~1.8 px @ 1024 px, uniform front/back)
      * Tier-2: subtle anatomical sculpture details (half width, lighter opacity)
  - Cycles soft-studio (light-linked 3D self-shadowing + clean pooled floor shadow)
    AND brightened Eevee 3-tone flat-vector cel-shaded comparison.

Usage:
    $env:BLENDER_USER_RESOURCES="D:\\Documents\\ChatGPT\\.codex\\exercise-art-toolchain\\profile"
    blender -b --factory-startup --python-exit-code 1 \
        --python tools/exercise-art/body-v3/build_body_v3.py -- \
        --out "D:/Documents/ChatGPT/exercise-art-preview/body-v3-v3" --size 1024 --samples 96
"""

import argparse
import json
from math import cos, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from region_map import FINE_23, FINE_IDX, REGION_COLORS_HEX, REGION_LABELS_ZH, bake_v3_23region_maps
from static_pose import BodyPoser, aim_object


# Canonical telephoto 95mm cameras (>= 85mm requirement), identical framing across all rows
CAMERAS = {
    "front": ((0.0, -5.50, 0.89), (0.0, 0.0, 0.87), 95.0),
    "back": ((0.0, 5.50, 0.89), (0.0, 0.0, 0.87), 95.0),
    "three_quarter": ((3.42, -4.32, 0.93), (0.0, 0.0, 0.87), 95.0),
}

# Exact off-white studio background sRGB #F2F1EE (242, 241, 238)
BG_SRGB = np.array([242.0 / 255.0, 241.0 / 255.0, 238.0 / 255.0], dtype=np.float32)

# Calibrated Colors (Cycles AgX - Medium High Contrast & Brightened Eevee Cel)
BASE_GRAY_CYCLES = (0.285, 0.285, 0.285, 1.0)
BASE_GRAY_CEL = (0.44, 0.44, 0.44, 1.0)       # Brighter neutral gray for Eevee flat-vector look
LINE_DARK_GRAY = (0.065, 0.065, 0.065, 1.0)

# Saturated coral red highlight tiers (1.0 primary / 0.75 mid / 0.5 secondary — crisp, never pink!)
CORAL_CYCLES = {
    1.0: (0.54, 0.028, 0.020, 1.0),
    0.75: (0.64, 0.085, 0.055, 1.0),
    0.5: (0.76, 0.155, 0.098, 1.0),
}
CORAL_CEL = {
    1.0: (0.66, 0.055, 0.038, 1.0),
    0.75: (0.74, 0.130, 0.088, 1.0),
    0.5: (0.84, 0.235, 0.155, 1.0),
}

# Built-in CC0 MPFB local body sculpting targets (ZERO coordinate-pushed vertex offsets!)
MPFB_MACRO = {
    "gender": 1.0,
    "muscle": 1.0,
    "weight": 0.42,
    "proportions": 0.92,
    "height": 0.50,
    "age": 0.42,
}
MPFB_LOCAL_TARGETS = (
    ("torso/torso-vshape-incr", 0.32),
    ("torso/measure-shoulder-dist-incr", 0.32),
    ("torso/torso-muscle-pectoral-incr", 0.68),
    ("torso/torso-muscle-dorsi-incr", 0.45),
    ("torso/measure-waist-circ-decr", 0.035),
    ("stomach/stomach-tone-incr", 0.56),
    ("arms/l-upperarm-shoulder-muscle-incr", 0.82),
    ("arms/r-upperarm-shoulder-muscle-incr", 0.82),
    ("arms/l-upperarm-muscle-incr", 0.8),
    ("arms/r-upperarm-muscle-incr", 0.8),
    ("arms/measure-upperarm-circ-incr", 0.15),
    ("arms/l-lowerarm-muscle-incr", 0.45),
    ("arms/r-lowerarm-muscle-incr", 0.45),
    ("legs/l-upperleg-muscle-incr", 0.48),
    ("legs/r-upperleg-muscle-incr", 0.48),
    ("legs/l-lowerleg-muscle-incr", 0.45),
    ("legs/r-lowerleg-muscle-incr", 0.45),
    ("buttocks/buttocks-volume-incr", 0.19),
    ("neck/measure-neck-circ-incr", 0.30),
    ("breast/nipple-size-decr", 0.26),
    ("breast/nipple-point-decr", 0.22),
    ("expression/units/caucasian/eye-left-closure", 1.0),
    ("expression/units/caucasian/eye-right-closure", 1.0),
)

DEMO_BENCH = {"chest": 1.0, "deltoid-anterior": 0.5, "triceps": 0.5}
DEMO_PULLDOWN = {"lats": 1.0, "biceps": 0.5}
DEMO_0192 = {"deltoid-lateral": 1.0, "trapezius": 0.5}


def load_exercise_weights(regions_json_path, exercise_key):
    """Load 23-region `mf` weights directly from `muscle-regions.json`."""
    data = json.loads(Path(regions_json_path).read_text(encoding="utf-8"))
    entry = data["exercises"][exercise_key]
    return {k: float(v) for k, v in entry["mf"].items()}


def enable_mpfb():
    try:
        bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    except Exception as exc:
        raise RuntimeError(
            "Failed to enable MPFB extension (`bl_ext.user_default.mpfb`). "
            "Set BLENDER_USER_RESOURCES to the Blender profile containing MPFB 2.0.18."
        ) from exc


def configure_cycles_gpu(scene, samples=96):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 4

    prefs = bpy.context.preferences.addons["cycles"].preferences
    scene.cycles.device = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            if backend == "OPTIX":
                scene.cycles.denoiser = "OPTIX"
            break


def configure_eevee_next(scene):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False


def setup_studio_scene(scene, size=1024):
    """Setup soft high-contrast sculptural Cycles studio with native Light Linking:
    - Key, Fill, Rim, BackKey cast TRUE 3D self-shadows on the body (sculpted pecs/delts/arms/legs)
      while light-linked to BodyCol only (ZERO diagonal shadow streaks on floor!)
    - OverheadContactSoftbox is linked to FloorCol + casts a whisper-soft centered contact shadow under feet!
    """
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.use_nodes = False

    # AgX - Medium High Contrast brings rich sculptural shading & vivid coral red without crushing gray
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.0

    # Gentle low ambient world fill so key-to-fill contrast sculpts every muscle volume cleanly
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    wnt = scene.world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs[0].default_value = (0.95, 0.945, 0.935, 1.0)
    w_bg.inputs[1].default_value = 0.11
    wnt.links.new(w_bg.outputs[0], w_out.inputs[0])

    # Collections for clean Cycles Light Linking (Body vs Floor)
    body_col = bpy.data.collections.new("BodyCol")
    floor_col = bpy.data.collections.new("FloorCol")
    scene.collection.children.link(body_col)
    scene.collection.children.link(floor_col)

    # Shadow-catcher floor plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = True
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    floor_col.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.915, 0.90, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.96
    floor.data.materials.append(fmat)

    def add_area(name, loc, target, energy, sx, sy, color=(1.0, 1.0, 1.0), receiver_col=None):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = sx
        ldata.size_y = sy
        ldata.energy = energy
        ldata.color = color
        ldata.use_shadow = True
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        aim_object(lobj, loc, target)
        if receiver_col is not None and hasattr(lobj, "light_linking"):
            lobj.light_linking.receiver_collection = receiver_col
        return lobj

    # High-contrast sculptural 3-point lighting (ALL cast real 3D body self-shadows, zero floor streaks!)
    # 1. Strong 3/4 side-top softbox key -> carves chest shelf, deltoid cap, arm & quad volumes
    add_area("KeySoftbox", (2.75, -2.50, 2.95), (0.0, 0.0, 0.96), energy=480.0, sx=1.85, sy=2.10, color=(1.0, 0.992, 0.98), receiver_col=body_col)
    # 2. Cool subtle opposite fill -> preserves smooth shadow detail without flattening form
    add_area("FillSoftbox", (-3.25, -1.85, 1.65), (0.0, 0.0, 0.88), energy=80.0, sx=3.0, sy=2.8, color=(0.94, 0.97, 1.0), receiver_col=body_col)
    # 3. Crisp side-back rim light -> clean contour edge separation against off-white studio
    add_area("EdgeRimLight", (-2.65, 2.30, 2.55), (0.0, 0.0, 1.02), energy=208.0, sx=1.35, sy=2.20, color=(0.98, 0.99, 1.0), receiver_col=body_col)
    # 4. Back-side modeling key (for sculpted Back view, subtle on Front)
    add_area("BackKeySoftbox", (2.25, 3.10, 2.80), (0.0, 0.0, 0.96), energy=340.0, sx=1.95, sy=2.20, color=(1.0, 0.995, 0.985), receiver_col=body_col)
    # 5. Dedicated overhead contact-shadow softbox linked to FloorCol ONLY -> clean soft shadow under feet!
    add_area("OverheadContactSoftbox", (0.15, -0.25, 3.50), (0.0, 0.0, 0.0), energy=220.0, sx=2.0, sy=2.0, color=(1.0, 1.0, 1.0), receiver_col=floor_col)

    cdata = bpy.data.cameras.new("StudioCam")
    cdata.clip_start = 0.05
    cdata.clip_end = 50.0
    cam = bpy.data.objects.new("StudioCam", cdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, floor, body_col, floor_col


def make_eevee_contact_shadow_disc(scene, floor_col):
    """Whisper-soft transparent radial contact shadow disc for Eevee (zero floor horizon line!)."""
    bpy.ops.mesh.primitive_plane_add(size=1.15, location=(0.0, 0.0, 0.0005))
    disc = bpy.context.active_object
    disc.name = "EeveeContactShadow"
    for c in list(disc.users_collection):
        c.objects.unlink(disc)
    floor_col.objects.link(disc)

    mat = bpy.data.materials.new("EeveeContactShadowMat")
    mat.use_nodes = True
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    nt = mat.node_tree
    nt.nodes.clear()
    link = nt.links.new

    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(uv.outputs["Object"], sep.inputs["Vector"])

    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    link(sep.outputs["X"], abs_x.inputs[0])

    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.155
    link(abs_x.outputs["Value"], dx.inputs[0])

    dx_s = nt.nodes.new("ShaderNodeMath")
    dx_s.operation = "DIVIDE"
    dx_s.inputs[1].default_value = 0.145
    link(dx.outputs["Value"], dx_s.inputs[0])

    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    link(dx_s.outputs["Value"], dx2.inputs[0])
    link(dx_s.outputs["Value"], dx2.inputs[1])

    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "ADD"
    dy.inputs[1].default_value = 0.032
    link(sep.outputs["Y"], dy.inputs[0])

    dy_s = nt.nodes.new("ShaderNodeMath")
    dy_s.operation = "DIVIDE"
    dy_s.inputs[1].default_value = 0.185
    link(dy.outputs["Value"], dy_s.inputs[0])

    dy2 = nt.nodes.new("ShaderNodeMath")
    dy2.operation = "MULTIPLY"
    link(dy_s.outputs["Value"], dy2.inputs[0])
    link(dy_s.outputs["Value"], dy2.inputs[1])

    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    link(dx2.outputs["Value"], r2.inputs[0])
    link(dy2.outputs["Value"], r2.inputs[1])

    alpha_map = nt.nodes.new("ShaderNodeMapRange")
    alpha_map.interpolation_type = "SMOOTHSTEP"
    alpha_map.clamp = True
    alpha_map.inputs["From Min"].default_value = 0.0
    alpha_map.inputs["From Max"].default_value = 1.65
    alpha_map.inputs["To Min"].default_value = 0.15
    alpha_map.inputs["To Max"].default_value = 0.0
    link(r2.outputs["Value"], alpha_map.inputs["Value"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.04, 0.04, 0.04, 1.0)
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    link(alpha_map.outputs["Result"], mix_sh.inputs["Fac"])
    link(transp.outputs["BSDF"], mix_sh.inputs[1])
    link(emit.outputs["Emission"], mix_sh.inputs[2])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    link(mix_sh.outputs["Shader"], out.inputs["Surface"])
    disc.data.materials.append(mat)
    return disc


def composite_png_exact_srgb(png_path):
    """Alpha-over transparent render onto EXACT sRGB #F2F1EE (242, 241, 238)."""
    img = bpy.data.images.load(str(png_path), check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    rgba = buf.reshape((h, w, 4))
    alpha = np.clip(rgba[:, :, 3:4], 0.0, 1.0)
    # Restrict diffuse floor shading to the bottom of the frame. Keep opaque skin intact.
    height = np.arange(h, dtype=np.float32)[:, None, None] / h
    fade = np.clip((0.195 - height) / 0.11, 0.0, 1.0)
    floor_mix = fade * fade * (3.0 - 2.0 * fade)
    opaque = np.clip((alpha - 0.56) / 0.44, 0.0, 1.0)
    alpha *= opaque + (1.0 - opaque) * floor_mix * 0.56
    rgba[:, :, :3] = rgba[:, :, :3] * alpha + BG_SRGB[None, None, :] * (1.0 - alpha)
    rgba[:, :, 3] = 1.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(png_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img, do_unlink=True)


def _seal_minimal_mannequin_face(body_obj, rig_obj):
    """Pull ONLY deep recessed MPFB eye-socket & inner-mouth cavity vertices flush to closed lids/lips.

    Samples lid plane strictly centered on pupil X (`|ax - ex| < 0.005`) so it NEVER samples the nose bridge!
    """
    eye_h = rig_obj.data.bones["eye.L"].head_local
    head_h = rig_obj.data.bones["head"].head_local
    ez = float(eye_h.z)
    ex = float(eye_h.x)
    ey = float(eye_h.y)
    mz = float(head_h.z) - 0.014

    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    bm.verts.ensure_lookup_table()

    # Eyeball center sits at `ey`; closed front lid surface sits ~11mm in front (`ey - 0.011`)
    # Only pull vertices strictly INSIDE the recessed dark cavity (y > ey - 0.009) forward to `ey - 0.010`!
    lid_plane = ey - 0.0105
    lip_plane = ey - 0.022

    eye_verts = []
    mouth_verts = []
    for v in bm.verts:
        ax, y, z = abs(v.co.x), v.co.y, v.co.z
        if (ez - 0.011 <= z <= ez + 0.012) and (ex - 0.014 <= ax <= ex + 0.018) and (lid_plane < y <= ey + 0.025):
            target_y = lid_plane + 0.006 * max(0.0, (ax - ex) / 0.018)
            if v.co.y > target_y:
                v.co.y = target_y
            eye_verts.append(v)
        elif (mz - 0.009 <= z <= mz + 0.010) and (ax <= 0.025) and (lip_plane < y <= ey + 0.015):
            target_y = lip_plane + 0.005 * (ax / 0.025)
            if v.co.y > target_y:
                v.co.y = target_y
            mouth_verts.append(v)

    for _ in range(4):
        if eye_verts:
            bmesh.ops.smooth_vert(bm, verts=eye_verts, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for _ in range(3):
        if mouth_verts:
            bmesh.ops.smooth_vert(bm, verts=mouth_verts, factor=0.40, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body_obj.data)
    bm.free()
    body_obj.data.update()


def create_muscular_mpfb_body(body_col):
    """Build smooth muscular CC0 MPFB body using ONLY MPFB native macro + local muscle targets."""
    enable_mpfb()
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService

    macro = TargetService.get_default_macro_info_dict()
    macro.update(**MPFB_MACRO)
    body = HumanService.create_human(extra_vertex_groups=False, macro_detail_dict=macro)
    body.name = "BodyV3 · Clean Muscular MPFB"

    # create_human only registers macros. The MPFB setter silently skips absent keys.
    import bl_ext.user_default.mpfb as mpfb
    target_root = Path(mpfb.__file__).parent / "data" / "targets"
    for tname, val in MPFB_LOCAL_TARGETS:
        path = target_root / (tname + ".target.gz")
        if not path.is_file():
            raise FileNotFoundError(path)
        TargetService.load_target(body, str(path), weight=val, name=tname)
        key = body.data.shape_keys.key_blocks.get(tname)
        if not key or key.mute or abs(key.value - val) > 1e-5:
            raise RuntimeError(f"MPFB target did not load at {val}: {tname}")
    body["mpfb_local_targets_json"] = json.dumps(dict(MPFB_LOCAL_TARGETS))
    body["mpfb_macro_json"] = json.dumps(MPFB_MACRO)
    print(f"Verified {len(MPFB_LOCAL_TARGETS)} local MPFB targets before applying mix")

    bpy.context.view_layer.update()
    if body.data.shape_keys:
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)

    rig = HumanService.add_builtin_rig(body, "default")
    rig.name = "BodyV3 · Rig"

    # Seal recessed eye/mouth sockets using exact rig eye.L bone coordinates
    _seal_minimal_mannequin_face(body, rig)

    # Move body & rig into BodyCol for clean Light Linking
    for obj in (body, rig):
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        body_col.objects.link(obj)

    for poly in body.data.polygons:
        poly.use_smooth = True
    for mod in body.modifiers:
        if mod.type == "ARMATURE":
            mod.use_deform_preserve_volume = True
    sub = body.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2

    bpy.context.view_layer.update()
    return body, rig


def pose_standard_a_pose(rig, body_obj):
    """Canonical relaxed standing A-pose (arms ~20 deg out, feet shoulder-width, grounded on Z = 0)."""
    if rig.animation_data:
        rig.animation_data_clear()

    poser = BodyPoser(rig)
    poser.reset_pose()

    rest_root_z = rig.data.bones["root"].head_local.z
    poser.set_pelvis((0.0, 0.0, rest_root_z), pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0)
    poser.set_spine(flex_x_deg=0.0, twist_z_deg=0.0, side_y_deg=0.0, head_pitch_deg=0.0, head_yaw_deg=0.0)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        ank_z = rig.data.bones[f"foot.{side}"].head_local.z
        poser.pose_leg(
            side,
            ankle_world=(sx * 0.155, -0.012, ank_z),
            knee_pole_dir_world=(sx * 0.06, -1.0, 0.0),
            foot_forward_world=(sx * 0.10, -1.0, 0.0),
            foot_up_world=(0.0, 0.0, 1.0),
        )

    ang_rad = radians(20.5)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        poser.set_clavicle(side, lift_deg=-1.5, forward_deg=0.0)
        sh_w = poser.bone_world_head(f"upperarm01.{side}")
        arm_reach = (poser.upper_arm_len + poser.lower_arm_len) * 0.985
        wr_w = sh_w + Vector((sx * arm_reach * sin(ang_rad), -0.038, -arm_reach * cos(ang_rad)))
        elbow_pole = Vector((sx * 0.40, 0.90, -0.15)).normalized()
        palm_in = Vector((-sx * 0.94, 0.20, -0.25)).normalized()
        poser.pose_arm_relaxed(side, wr_w, elbow_pole, palm_face_world=palm_in)

        open_hand = {
            "metacarpal1": (4.0, 6.0, -12.0), "finger1-1": (10.0, 0.0, -4.0), "finger1-2": (8.0, 0.0, 0.0), "finger1-3": (6.0, 0.0, 0.0),
            "finger2-1": (14.0, 0.0, 0.0), "finger2-2": (12.0, 0.0, 0.0), "finger2-3": (8.0, 0.0, 0.0),
            "finger3-1": (16.0, 0.0, 0.0), "finger3-2": (14.0, 0.0, 0.0), "finger3-3": (9.0, 0.0, 0.0),
            "finger4-1": (18.0, 0.0, 0.0), "finger4-2": (15.0, 0.0, 0.0), "finger4-3": (10.0, 0.0, 0.0),
            "finger5-1": (20.0, 0.0, 0.0), "finger5-2": (16.0, 0.0, 0.0), "finger5-3": (11.0, 0.0, 0.0),
        }
        for prefix, (rx, ry, rz) in open_hand.items():
            pb = rig.pose.bones.get(f"{prefix}.{side}")
            if pb:
                pb.location = (0.0, 0.0, 0.0)
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = Euler((radians(rx), radians(ry * sx), radians(rz * sx)), "XYZ").to_quaternion()

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = body_obj.evaluated_get(dg)
    min_z = min((eval_obj.matrix_world @ v.co).z for v in eval_obj.data.vertices)
    rig.location.z -= min_z
    bpy.context.view_layer.update()


def make_shape_only_material(name="V3_ShapeOnly"):
    """Row 1: Pure matte gray sculptural silhouette (zero lines, zero highlights)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = BASE_GRAY_CYCLES
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_region_id_material(name, maps):
    """Row 2: Distinct color per 23-region ID + crisp Tier-1 boundary lines for visual verification."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    link = nt.links.new

    uv = nt.nodes.new("ShaderNodeTexCoord")
    id_tex = nt.nodes.new("ShaderNodeTexImage")
    id_tex.image = maps["region_id_color"]
    link(uv.outputs["UV"], id_tex.inputs["Vector"])

    l_tex = nt.nodes.new("ShaderNodeTexImage")
    l_tex.image = maps["lines"]
    link(uv.outputs["UV"], l_tex.inputs["Vector"])
    l_sep = nt.nodes.new("ShaderNodeSeparateColor")
    link(l_tex.outputs["Color"], l_sep.inputs["Color"])

    # Overlay crisp dark Tier-1 border line so every region silhouette is 100% readable
    t1_map = nt.nodes.new("ShaderNodeMapRange")
    t1_map.interpolation_type = "SMOOTHSTEP"
    t1_map.clamp = True
    t1_map.inputs["From Min"].default_value = 0.0011 / 0.020
    t1_map.inputs["From Max"].default_value = 0.0024 / 0.020
    t1_map.inputs["To Min"].default_value = 0.72
    t1_map.inputs["To Max"].default_value = 0.0
    link(l_sep.outputs["Red"], t1_map.inputs["Value"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (0.08, 0.08, 0.08, 1.0)
    link(t1_map.outputs["Result"], mix.inputs["Factor"])
    link(id_tex.outputs["Color"], mix.inputs["A"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Specular IOR Level"].default_value = 0.16
    link(mix.outputs["Result"], bsdf.inputs["Base Color"])

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    link(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_v3_two_tier_material(
    name,
    maps,
    weights=None,
    side="both",
    cel_shaded=False,
    t1_half_w_m=0.00185,
    t1_opacity=0.70,
    t2_half_w_m=0.00120,
    t2_opacity=0.48,
):
    """Unified V3 material with 23-region L/R coral highlight + Two-Tier 3D lines + interior gradient.

    - Tier-1 lines: ~1.8 px @ 1024 px, darker gray, uniform across Front/Back/3/4
    - Tier-2 lines: ~0.95 px @ 1024 px, lighter opacity (~0.30), pure sculptural detail
    - Supports both Cycles soft-studio PBR AND brightened Eevee 3-tone flat-vector cel shading!
    """
    weights = weights or {}
    palette = CORAL_CEL if cel_shaded else CORAL_CYCLES
    base_gray = BASE_GRAY_CEL if cel_shaded else BASE_GRAY_CYCLES

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    link = nt.links.new

    uv = nt.nodes.new("ShaderNodeTexCoord")

    # Side L/R + body muscle-coverage mask
    sc_tex = nt.nodes.new("ShaderNodeTexImage")
    sc_tex.image = maps["side_cov"]
    link(uv.outputs["UV"], sc_tex.inputs["Vector"])
    sc_sep = nt.nodes.new("ShaderNodeSeparateColor")
    link(sc_tex.outputs["Color"], sc_sep.inputs["Color"])

    side_norm = (side or "both").upper()
    if side_norm not in {"BOTH", "L", "LEFT", "R", "RIGHT"}:
        raise ValueError(f"Unknown muscle side: {side}")
    l_val = 1.0 if side_norm in ("BOTH", "L", "LEFT") else 0.0
    r_val = 1.0 if side_norm in ("BOTH", "R", "RIGHT") else 0.0
    side_mix = nt.nodes.new("ShaderNodeMapRange")
    side_mix.clamp = True
    side_mix.inputs["From Min"].default_value = 0.0
    side_mix.inputs["From Max"].default_value = 1.0
    side_mix.inputs["To Min"].default_value = r_val
    side_mix.inputs["To Max"].default_value = l_val
    link(sc_sep.outputs["Red"], side_mix.inputs["Value"])

    # Base color: neutral gray + active 23-region coral-red highlights
    cur_rgb = nt.nodes.new("ShaderNodeRGB")
    cur_rgb.outputs[0].default_value = base_gray
    cur_out = cur_rgb.outputs[0]

    pack_nodes = {}
    for m_name, w_val in weights.items():
        if w_val <= 0.0:
            continue
        if m_name not in FINE_IDX:
            raise ValueError(f"Unknown region in weights: {m_name}")
        k = FINE_IDX[m_name]
        p_i, ch = divmod(k, 3)
        if p_i not in pack_nodes:
            ptex = nt.nodes.new("ShaderNodeTexImage")
            ptex.image = maps[f"v3_region_pack_{p_i}"]
            link(uv.outputs["UV"], ptex.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            link(ptex.outputs["Color"], sep.inputs["Color"])
            pack_nodes[p_i] = sep
        ch_out = pack_nodes[p_i].outputs[ch]

        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        link(ch_out, mul.inputs[0])
        link(side_mix.outputs["Result"], mul.inputs[1])

        tier = 1.0 if w_val >= 0.9 else (0.75 if w_val >= 0.65 else 0.5)
        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.inputs["B"].default_value = palette[tier]
        link(mul.outputs["Value"], mix_c.inputs["Factor"])
        link(cur_out, mix_c.inputs["A"])
        cur_out = mix_c.outputs["Result"]

    # Sample 2K Two-Tier lines + interior gradient texture
    l_tex = nt.nodes.new("ShaderNodeTexImage")
    l_tex.image = maps["lines"]
    link(uv.outputs["UV"], l_tex.inputs["Vector"])
    l_sep = nt.nodes.new("ShaderNodeSeparateColor")
    link(l_tex.outputs["Color"], l_sep.inputs["Color"])

    # 1. Per-muscle interior gradient (slightly brighter belly center, gently shaded border)
    grad_scale = nt.nodes.new("ShaderNodeMapRange")
    grad_scale.clamp = True
    grad_scale.inputs["From Min"].default_value = 0.0
    grad_scale.inputs["From Max"].default_value = 1.0
    grad_scale.inputs["To Min"].default_value = 0.78
    grad_scale.inputs["To Max"].default_value = 1.10
    link(l_sep.outputs["Blue"], grad_scale.inputs["Value"])

    gate_grad = nt.nodes.new("ShaderNodeMix")
    gate_grad.data_type = "FLOAT"
    gate_grad.inputs["A"].default_value = 1.0
    link(sc_sep.outputs["Green"], gate_grad.inputs["Factor"])
    link(grad_scale.outputs["Result"], gate_grad.inputs["B"])

    mul_grad = nt.nodes.new("ShaderNodeMix")
    mul_grad.data_type = "RGBA"
    mul_grad.blend_type = "MULTIPLY"
    mul_grad.inputs["Factor"].default_value = 1.0
    link(cur_out, mul_grad.inputs["A"])
    link(gate_grad.outputs["Result"], mul_grad.inputs["B"])
    cur_out = mul_grad.outputs["Result"]

    # 2. Tier-2 subtle anatomical detail lines (half width, lighter opacity)
    t2_aa = 0.00055 / 0.020
    t2_hw = t2_half_w_m / 0.020
    t2_map = nt.nodes.new("ShaderNodeMapRange")
    t2_map.interpolation_type = "SMOOTHSTEP"
    t2_map.clamp = True
    t2_map.inputs["From Min"].default_value = max(0.0, t2_hw - t2_aa)
    t2_map.inputs["From Max"].default_value = t2_hw + t2_aa
    t2_map.inputs["To Min"].default_value = t2_opacity
    t2_map.inputs["To Max"].default_value = 0.0
    link(l_sep.outputs["Green"], t2_map.inputs["Value"])

    # 3. Tier-1 primary 23-region partition lines (~1.8 px @ 1024 px, darker, uniform!)
    t1_aa = 0.00065 / 0.020
    t1_hw = t1_half_w_m / 0.020
    t1_map = nt.nodes.new("ShaderNodeMapRange")
    t1_map.interpolation_type = "SMOOTHSTEP"
    t1_map.clamp = True
    t1_map.inputs["From Min"].default_value = max(0.0, t1_hw - t1_aa)
    t1_map.inputs["From Max"].default_value = t1_hw + t1_aa
    t1_map.inputs["To Min"].default_value = t1_opacity
    t1_map.inputs["To Max"].default_value = 0.0
    link(l_sep.outputs["Red"], t1_map.inputs["Value"])

    # Combine lines with MAX so Tier-1 always takes crisp visual priority over Tier-2 at intersections!
    line_max = nt.nodes.new("ShaderNodeMath")
    line_max.operation = "MAXIMUM"
    # Blue carries a continuous rear-facing weight in rest space, including side transitions.
    rear = nt.nodes.new("ShaderNodeMapRange")
    rear.inputs["To Min"].default_value = 1.0
    rear.inputs["To Max"].default_value = 1.23
    link(sc_sep.outputs["Blue"], rear.inputs["Value"])
    contrast = nt.nodes.new("ShaderNodeMath")
    contrast.operation = "MULTIPLY"
    contrast.use_clamp = True
    link(t1_map.outputs["Result"], contrast.inputs[0])
    link(rear.outputs["Result"], contrast.inputs[1])
    link(contrast.outputs["Value"], line_max.inputs[0])
    link(t2_map.outputs["Result"], line_max.inputs[1])

    # Apply lines cleanly over both gray and coral red
    line_mix = nt.nodes.new("ShaderNodeMix")
    line_mix.data_type = "RGBA"
    line_mix.blend_type = "MIX"
    line_mix.inputs["B"].default_value = LINE_DARK_GRAY
    link(line_max.outputs["Value"], line_mix.inputs["Factor"])
    link(cur_out, line_mix.inputs["A"])
    cur_out = line_mix.outputs["Result"]

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if cel_shaded:
        # Brightened 3-tone clean flat-vector cel shading for Eevee!
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        link(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        link(s2rgb.outputs["Color"], rgb2bw.inputs["Color"])

        # Clean 3-tone shading bands (soft shadow 0.70 | neutral mid 1.01 | gentle lift 1.26)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "LINEAR"
        elts = ramp.color_ramp.elements
        elts[0].position = 0.0
        elts[0].color = (0.70, 0.70, 0.70, 1.0)
        elts[1].position = 0.34
        elts[1].color = (0.70, 0.70, 0.70, 1.0)
        e2 = ramp.color_ramp.elements.new(0.40)
        e2.color = (1.01, 1.01, 1.01, 1.0)
        e3 = ramp.color_ramp.elements.new(0.75)
        e3.color = (1.01, 1.01, 1.01, 1.0)
        e4 = ramp.color_ramp.elements.new(0.81)
        e4.color = (1.26, 1.26, 1.26, 1.0)
        # A view-relative softbox gives the head, fingers and feet readable planes
        # in all three views. Retain the studio contribution for cast shadows.
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        offset = nt.nodes.new("ShaderNodeVectorMath")
        offset.operation = "ADD"
        link(geo.outputs["Incoming"], offset.inputs[0])
        offset.inputs[1].default_value = (0.46, 0.0, 0.52)
        normalize = nt.nodes.new("ShaderNodeVectorMath")
        normalize.operation = "NORMALIZE"
        link(offset.outputs["Vector"], normalize.inputs[0])
        facing = nt.nodes.new("ShaderNodeVectorMath")
        facing.operation = "DOT_PRODUCT"
        link(geo.outputs["Normal"], facing.inputs[0])
        link(normalize.outputs["Vector"], facing.inputs[1])
        light = nt.nodes.new("ShaderNodeMath")
        light.operation = "MINIMUM"
        light.inputs[1].default_value = 1.0
        link(rgb2bw.outputs["Val"], light.inputs[0])
        blend = nt.nodes.new("ShaderNodeMix")
        blend.data_type = "FLOAT"
        blend.inputs["Factor"].default_value = 0.22
        link(facing.outputs["Value"], blend.inputs["A"])
        link(light.outputs["Value"], blend.inputs["B"])
        link(blend.outputs["Result"], ramp.inputs["Fac"])

        cel_mul = nt.nodes.new("ShaderNodeMix")
        cel_mul.data_type = "RGBA"
        cel_mul.blend_type = "MULTIPLY"
        cel_mul.inputs["Factor"].default_value = 1.0
        link(cur_out, cel_mul.inputs["A"])
        link(ramp.outputs["Color"], cel_mul.inputs["B"])

        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.15
        link(cel_mul.outputs["Result"], emit.inputs["Color"])
        link(emit.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
        link(cur_out, bsdf.inputs["Base Color"])
        link(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat


def compute_posed_region_2d_anchors(scene, cam, rig, body_obj, out_json):
    """Project each of the 23 regions' posed A-pose visual anchor into Front & Back 2D pixel space
    so `stitch_sheets.py` can draw crisp non-overlapping Region ID callout labels!
    """
    from region_map import _get_rig_joints, compute_23_anatomical_fields
    rest_pts = np.array([list(v.co) for v in body_obj.data.vertices], dtype=np.float32)
    rest_nrm = np.array([list(v.normal) for v in body_obj.data.vertices], dtype=np.float32)
    joints = _get_rig_joints(rig)
    f23 = compute_23_anatomical_fields(rest_pts, rest_nrm, joints)
    scores = np.concatenate([np.full((len(rest_pts), 1), 0.34, dtype=np.float32), f23], axis=1)
    reg_id_rest = np.argmax(scores, axis=1).astype(np.int32)

    # Store region_id + rest_x + rest_ny as point attributes so MPFB's Mask modifier propagates them 1-to-1!
    for aname, dtype, arr in (
        ("_tmp_reg_id", "INT", reg_id_rest),
        ("_tmp_rest_x", "FLOAT", rest_pts[:, 0]),
        ("_tmp_rest_ny", "FLOAT", rest_nrm[:, 1]),
    ):
        if aname in body_obj.data.attributes:
            body_obj.data.attributes.remove(body_obj.data.attributes[aname])
        attr = body_obj.data.attributes.new(aname, dtype, "POINT")
        attr.data.foreach_set("value", arr)

    sub_mod = body_obj.modifiers.get("Subdivision")
    prev_show = sub_mod.show_viewport if sub_mod else True
    if sub_mod:
        sub_mod.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev_base = body_obj.evaluated_get(dg)
    n_ev = len(ev_base.data.vertices)
    posed_pts = np.array([list(ev_base.matrix_world @ v.co) for v in ev_base.data.vertices], dtype=np.float32)
    reg_id = np.empty(n_ev, dtype=np.int32)
    ev_base.data.attributes["_tmp_reg_id"].data.foreach_get("value", reg_id)
    rx = np.empty(n_ev, dtype=np.float32)
    ev_base.data.attributes["_tmp_rest_x"].data.foreach_get("value", rx)
    rny = np.empty(n_ev, dtype=np.float32)
    ev_base.data.attributes["_tmp_rest_ny"].data.foreach_get("value", rny)

    if sub_mod:
        sub_mod.show_viewport = prev_show
    for aname in ("_tmp_reg_id", "_tmp_rest_x", "_tmp_rest_ny"):
        body_obj.data.attributes.remove(body_obj.data.attributes[aname])
    bpy.context.view_layer.update()

    anchors = {"front": {}, "back": {}}
    for view_name in ("front", "back"):
        loc, tgt, lens = CAMERAS[view_name]
        cam.data.lens = lens
        aim_object(cam, loc, tgt)
        bpy.context.view_layer.update()
        for k, rname in enumerate(FINE_23):
            m = (reg_id == (k + 1)) & (rx >= -0.002)
            if not np.any(m):
                continue
            pts_r = posed_pts[m]
            vis = (rny[m] < 0.25) if view_name == "front" else (rny[m] > -0.25)
            if np.sum(vis) >= 3:
                pts_r = pts_r[vis]
            c3d = Vector(np.mean(pts_r, axis=0))
            co_2d = world_to_camera_view(scene, cam, c3d)
            anchors[view_name][rname] = {
                "u": float(co_2d.x),
                "v": float(1.0 - co_2d.y),
                "zh": REGION_LABELS_ZH[rname],
                "hex": REGION_COLORS_HEX[rname],
            }

    Path(out_json).write_text(json.dumps(anchors, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved 2D callout anchors for all 23 regions -> {out_json}")


def render_views(scene, cam, cameras_dict, out_dir, prefix):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for view_name, (loc, tgt, lens) in cameras_dict.items():
        cam.data.lens = lens
        aim_object(cam, loc, tgt)
        dst = out_dir / f"{prefix}_{view_name}.png"
        scene.render.filepath = str(dst)
        bpy.ops.render.render(write_still=True)
        composite_png_exact_srgb(dst)
        print(f"  Rendered {dst.name}")


def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def prepare_study(scene, body):
    """Open on the body. Arrange the generated nodes upstream of their outputs."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    scene.camera.data.passepartout_alpha = 1.0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D" and area.spaces.active.region_3d:
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes = mat.node_tree.nodes
        levels = {n: 0 for n in nodes if n.type == "OUTPUT_MATERIAL"}
        for _ in range(len(nodes)):
            updated = False
            for link in mat.node_tree.links:
                if link.to_node not in levels:
                    continue
                depth = levels[link.to_node] + 1
                if depth > levels.get(link.from_node, -1):
                    levels[link.from_node] = depth
                    updated = True
            if not updated:
                break
        rows = {}
        for node, depth in levels.items():
            node.location = (-340 * depth, -560 * rows.get(depth, 0))
            rows[depth] = rows.get(depth, 0) + 1


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="Output directory for 1024px PNGs and 2K maps")
    parser.add_argument("--size", type=int, default=1024, help="Render resolution (default 1024)")
    parser.add_argument("--samples", type=int, default=96, help="Cycles samples (64-128)")
    parser.add_argument("--regions-json", type=Path, default=None, help="Optional path to muscle-regions.json")
    parser.add_argument("--shape-only", action="store_true", help="Check silhouette without baking maps")
    parser.add_argument("--proof", action="store_true", help="Render just the ID and line rows")
    args = parser.parse_args(argv)

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    maps_dir = out_dir / "maps_2k"

    bench_w = load_exercise_weights(args.regions_json, "ex_0025") if args.regions_json else DEMO_BENCH
    single_w = load_exercise_weights(args.regions_json, "ex_0192") if args.regions_json else DEMO_0192
    pulldown_w = DEMO_PULLDOWN  # Brief demo: lats 1.0, biceps 0.5 (can pass any ex_XXXX via load_exercise_weights)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    cam, floor, body_col, floor_col = setup_studio_scene(scene, size=args.size)
    configure_cycles_gpu(scene, samples=args.samples)

    print("=== Building Muscular Clean CC0 MPFB Body (native macro + local targets only) ===")
    body, rig = create_muscular_mpfb_body(body_col)

    if args.shape_only:
        pose_standard_a_pose(rig, body)
        assign_material(body, make_shape_only_material())
        render_views(scene, cam, CAMERAS, out_dir, "01_shape_only")
        return

    # Bake 100% original 23-region 2K maps + Tier-1/Tier-2 lines + Region ID color map in rest pose!
    maps, _ = bake_v3_23region_maps(body, rig, maps_dir, size=2048)

    # Pose into canonical A-pose & export 2D callout anchors for the 23-region ID Atlas
    pose_standard_a_pose(rig, body)
    compute_posed_region_2d_anchors(scene, cam, rig, body, out_dir / "region_labels_2d.json")

    # Row 1: Pure shape only (no lines, no highlights)
    print("=== Row 1: 01_shape_only (New Muscular MPFB Body) ===")
    assign_material(body, make_shape_only_material("V3_ShapeOnly"))
    if not args.proof:
        render_views(scene, cam, CAMERAS, out_dir, "01_shape_only")

    # Row 2: 23-Region ID Color Verification Map
    print("=== Row 2: 02_region_id (23-Region ID Color Map) ===")
    assign_material(body, make_region_id_material("V3_RegionID", maps))
    render_views(scene, cam, CAMERAS, out_dir, "02_region_id")

    # Row 3: Two-Tier Lines Only (Tier-1 + Tier-2, zero highlights)
    print("=== Row 3: 03_lines_only (Two-Tier Lines Only) ===")
    assign_material(body, make_v3_two_tier_material("V3_LinesOnly", maps, weights={}, cel_shaded=False))
    render_views(scene, cam, CAMERAS, out_dir, "03_lines_only")

    if args.proof:
        return

    # Row 4: Cycles Soft Studio — Bench Press Highlight
    print("=== Row 4: 04_cycles_bench ===")
    mat_c_bench = make_v3_two_tier_material("V3_Cycles_Bench", maps, weights=bench_w, cel_shaded=False)
    assign_material(body, mat_c_bench)
    render_views(scene, cam, CAMERAS, out_dir, "04_cycles_bench")

    # Row 5: Cycles Soft Studio — Lat Pulldown Highlight
    print("=== Row 5: 05_cycles_pulldown ===")
    mat_c_pull = make_v3_two_tier_material("V3_Cycles_Pulldown", maps, weights=pulldown_w, cel_shaded=False)
    assign_material(body, mat_c_pull)
    render_views(scene, cam, CAMERAS, out_dir, "05_cycles_pulldown")

    # Static L/R proof with the actual 0192 weights. Neither rig nor camera framing changes.
    for side in ("L", "R"):
        assign_material(body, make_v3_two_tier_material(f"V3_0192_{side}", maps, single_w, side=side))
        render_views(scene, cam, CAMERAS, out_dir, f"08_0192_{side}")

    # Keep maps and alternate materials even when unused by the default view.
    assign_material(body, bpy.data.materials["V3_LinesOnly"])
    for mat in bpy.data.materials:
        if mat.name.startswith("V3_"):
            mat.use_fake_user = True
    for image in maps.values():
        image.use_fake_user = True
        image.pack()
    aim_object(cam, *CAMERAS["front"][:2])
    scene.render.filepath = "//study.png"
    bpy.context.view_layer.update()
    prepare_study(scene, body)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "body_v3_study.blend"))
    print(f"Saved editable study blend: {out_dir / 'body_v3_study.blend'}")

    # Row 6 & Row 7: Brightened Eevee 3-Tone Cel-Shaded (Bench + Lat Pulldown)
    print("=== Row 6 & Row 7: 06_eevee_bench & 07_eevee_pulldown ===")
    configure_eevee_next(scene)
    floor.hide_render = True
    floor.hide_viewport = True
    make_eevee_contact_shadow_disc(scene, floor_col)

    # Clear Cycles light-linking for Eevee & balance directional lighting for crisp 3-tone cel bands
    for lname, en in (
        ("KeySoftbox", 460.0),
        ("FillSoftbox", 110.0),
        ("EdgeRimLight", 240.0),
        ("BackKeySoftbox", 380.0),
        ("OverheadContactSoftbox", 0.0),
    ):
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.data.energy = en
            if hasattr(lo, "light_linking"):
                lo.light_linking.receiver_collection = None

    assign_material(body, make_v3_two_tier_material("V3_Eevee_Bench", maps, weights=bench_w, cel_shaded=True))
    render_views(scene, cam, CAMERAS, out_dir, "06_eevee_bench")

    assign_material(body, make_v3_two_tier_material("V3_Eevee_Pulldown", maps, weights=pulldown_w, cel_shaded=True))
    render_views(scene, cam, CAMERAS, out_dir, "07_eevee_pulldown")
    for mat in bpy.data.materials:
        if mat.name.startswith("V3_Eevee_"):
            mat.use_fake_user = True
    assign_material(body, bpy.data.materials["V3_Eevee_Bench"])
    aim_object(cam, *CAMERAS["front"][:2])
    bpy.context.view_layer.update()
    scene.render.filepath = "//study_eevee.png"
    prepare_study(scene, body)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "body_v3_eevee.blend"))


if __name__ == "__main__":
    main()
