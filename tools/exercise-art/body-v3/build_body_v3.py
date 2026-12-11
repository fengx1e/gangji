"""Round 3: Static Full-Body Anatomy Mannequin Study (Body V3).

Reproducible headless Blender 4.5 script that builds a clean CC0 MPFB male human
using ONLY native MPFB macro parameters (zero coordinate-pushed vertex bumps),
Subdivision Surface (viewport 1 / render 2), seam-free 3D-manifold muscle
partition lines & per-muscle interior gradients, 21 fine L/R-addressable muscle
regions, Cycles soft-studio renders, an Eevee 3-tone cel-shaded comparison, and
a Minimal Mannequin Head vs Detailed Head comparison.

Usage:
    $env:BLENDER_USER_RESOURCES="D:\\Documents\\ChatGPT\\.codex\\exercise-art-toolchain\\profile"
    blender -b --factory-startup --python-exit-code 1 \
        --python tools/exercise-art/body-v3/build_body_v3.py -- \
        --out "D:/Documents/ChatGPT/exercise-art-preview/body-v3" \
        --steps all
"""

import argparse
from math import cos, radians, sin
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
DISPLAY_DIR = HERE.parent / "display"
BATCH1_DIR = HERE.parent / "batch1"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(DISPLAY_DIR))
sys.path.insert(0, str(BATCH1_DIR))

from region_map import FINE_21, FINE_IDX, bake_v3_muscle_maps
from rig_core import BodyPoser, aim_object

DISPLAY_BLEND = DISPLAY_DIR / "ex_0025-display.blend"

# Canonical A-pose & Telephoto Camera definitions (identical across ALL versions)
# Telephoto 95mm (>= 85mm requirement) eliminates perspective distortion.
CAMERAS = {
    "front": ((0.0, -5.55, 0.90), (0.0, 0.0, 0.88), 95.0),
    "back": ((0.0, 5.55, 0.90), (0.0, 0.0, 0.88), 95.0),
    "three_quarter": ((3.45, -4.35, 0.94), (0.0, 0.0, 0.88), 95.0),
}
HEAD_CAMERAS = {
    "head_front": ((0.0, -1.65, 1.56), (0.0, -0.02, 1.55), 105.0),
    "head_34": ((1.02, -1.30, 1.58), (0.0, -0.02, 1.55), 105.0),
}

# Exact off-white studio background sRGB #F2F1EE (242, 241, 238)
BG_SRGB = np.array([242.0 / 255.0, 241.0 / 255.0, 238.0 / 255.0], dtype=np.float32)

# Calibrated neutral matte gray (~#B4B4B4 on lit surfaces under AgX - Base Contrast) & coral-red palette
BASE_GRAY = (0.31, 0.31, 0.31, 1.0)
LINE_DARK_GRAY = (0.13, 0.13, 0.13, 1.0)
CORAL_PRIMARY = (0.56, 0.068, 0.048, 1.0)    # Vibrant clean coral red (1.0)
CORAL_SECONDARY = (0.72, 0.225, 0.160, 1.0)  # Lighter warm coral (0.5)

# Demo highlight presets from the Round 3 specification
DEMO_BENCH = {
    "chest": 1.0,
    "deltoid-anterior": 0.5,
    "triceps": 0.5,
}
DEMO_PULLDOWN = {
    "lats": 1.0,
    "biceps": 0.5,
}


def enable_mpfb():
    try:
        bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    except Exception as exc:
        raise RuntimeError(
            "Failed to enable MPFB extension (`bl_ext.user_default.mpfb`). "
            "Set BLENDER_USER_RESOURCES to the Blender profile containing MPFB 2.0.18."
        ) from exc


def configure_cycles_gpu(scene, samples=64):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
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
            break


def configure_eevee_next(scene):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 64
    scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False


def _configure_studio_common(scene, size=1024):
    """Attach soft 3-point studio lighting, shadow-catcher floor, AgX color management, and camera."""
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.use_nodes = False

    # AgX - Base Contrast gives smooth velvety neutral gray shading without washed-out midtones
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = 0.0

    # Gentle ambient studio bounce (low enough for smooth sculptural modeling, bright enough for clean shadows)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    wnt = scene.world.node_tree
    wnt.nodes.clear()
    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.inputs[0].default_value = (0.95, 0.945, 0.93, 1.0)
    w_bg.inputs[1].default_value = 0.24
    wnt.links.new(w_bg.outputs[0], w_out.inputs[0])

    # Shadow-catcher floor plane at Z = 0 for very faint grounded contact shadows
    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.is_shadow_catcher = True
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    fmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.92, 0.915, 0.90, 1.0)
    fmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.96
    floor.data.materials.append(fmat)

    def add_area(name, loc, target, energy, size_x, size_y, color=(1.0, 1.0, 1.0), cast_shadow=True):
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.energy = energy
        ldata.color = color
        ldata.use_shadow = cast_shadow
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        aim_object(lobj, loc, target)
        return lobj

    # Large frontal-3/4 softbox key (gentle sculptural modeling, shadow-free on far floor to avoid diagonal streaks)
    add_area("KeySoftbox", (2.45, -3.15, 2.85), (0.0, 0.0, 0.95), energy=315.0, size_x=2.4, size_y=2.6, color=(1.0, 0.995, 0.985), cast_shadow=False)
    # Soft cool fill from opposite side
    add_area("FillSoftbox", (-3.10, -2.10, 1.75), (0.0, 0.0, 0.90), energy=115.0, size_x=3.2, size_y=3.0, color=(0.96, 0.98, 1.0), cast_shadow=False)
    # Back-side modeling key (illuminates Back view with matching soft sculptural modeling)
    add_area("BackRimSoftbox", (-2.15, 3.20, 2.75), (0.0, 0.0, 0.95), energy=285.0, size_x=2.4, size_y=2.6, color=(0.99, 0.995, 1.0), cast_shadow=False)
    # Back-right gentle fill
    add_area("BackFillSoftbox", (2.80, 2.50, 1.70), (0.0, 0.0, 0.90), energy=100.0, size_x=3.0, size_y=2.8, color=(1.0, 0.995, 0.99), cast_shadow=False)
    # Dedicated overhead broad softbox: casts ONLY a whisper-soft, pooled contact shadow directly beneath the feet!
    add_area("OverheadContactSoftbox", (0.20, -0.30, 3.60), (0.0, 0.0, 0.0), energy=145.0, size_x=2.1, size_y=2.1, color=(1.0, 0.998, 0.992), cast_shadow=True)

    cdata = bpy.data.cameras.new("StudioCam")
    cdata.clip_start = 0.05
    cdata.clip_end = 50.0
    cam = bpy.data.objects.new("StudioCam", cdata)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam, floor


def setup_studio_scene(scene, size=1024):
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    return _configure_studio_common(scene, size=size)


def make_eevee_contact_shadow_disc(scene):
    """Soft transparent radial contact shadow disc for Eevee (no visible floor horizon edge!)."""
    bpy.ops.mesh.primitive_plane_add(size=1.15, location=(0.0, 0.0, 0.0005))
    disc = bpy.context.active_object
    disc.name = "EeveeContactShadow"
    mat = bpy.data.materials.new("EeveeContactShadowMat")
    mat.use_nodes = True
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "HASHED"
    nt = mat.node_tree
    nt.nodes.clear()
    link = nt.links.new

    uv = nt.nodes.new("ShaderNodeTexCoord")
    # Two soft elliptical foot shadows at x = ±0.16, y = -0.02 in object space
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    link(uv.outputs["Object"], sep.inputs["Vector"])

    # Compute soft radial shadow around each foot: exp(-((|x|-0.16)/0.14)^2 - ((y+0.04)/0.17)^2)
    abs_x = nt.nodes.new("ShaderNodeMath")
    abs_x.operation = "ABSOLUTE"
    link(sep.outputs["X"], abs_x.inputs[0])

    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.16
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
    dy.inputs[1].default_value = 0.035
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
    alpha_map.inputs["To Min"].default_value = 0.16  # Very faint, tasteful shadow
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


def composite_png_over_offwhite(png_path):
    """Composite transparent RGBA render over EXACT sRGB #F2F1EE (242, 241, 238) and save clean RGB PNG."""
    img = bpy.data.images.load(str(png_path), check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    rgba = buf.reshape((h, w, 4))
    alpha = np.clip(rgba[:, :, 3:4], 0.0, 1.0)
    # Note: Blender `img.pixels` for a loaded sRGB PNG is in linear space -> convert BG #F2F1EE to linear!
    bg_lin = np.where(BG_SRGB <= 0.04045, BG_SRGB / 12.92, ((BG_SRGB + 0.055) / 1.055) ** 2.4).astype(np.float32)
    out_rgb = rgba[:, :, :3] * alpha + bg_lin[None, None, :] * (1.0 - alpha)
    rgba[:, :, :3] = out_rgb
    rgba[:, :, 3] = 1.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(png_path)
    img.file_format = "PNG"
    # Save as clean 8-bit RGB PNG via scene image_settings
    prev_mode = bpy.context.scene.render.image_settings.color_mode
    bpy.context.scene.render.image_settings.color_mode = "RGB"
    img.save_render(filepath=str(png_path))
    bpy.context.scene.render.image_settings.color_mode = prev_mode
    bpy.data.images.remove(img, do_unlink=True)


def composite_png_exact_srgb(png_path):
    """Exact sRGB alpha-over directly on the saved PNG bytes (zero double view-transform!)."""
    # Load as Non-Color so Blender reads raw 8-bit sRGB pixel bytes [0..1] untouched!
    img = bpy.data.images.load(str(png_path), check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    rgba = buf.reshape((h, w, 4))
    alpha = np.clip(rgba[:, :, 3:4], 0.0, 1.0)
    rgba[:, :, :3] = rgba[:, :, :3] * alpha + BG_SRGB[None, None, :] * (1.0 - alpha)
    rgba[:, :, 3] = 1.0
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(png_path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img, do_unlink=True)


def pose_standard_a_pose(rig, body_obj):
    """Place any MPFB default-rig character into the exact canonical relaxed standing A-pose:
    - Upright neutral spine & head facing -Y
    - Feet shoulder-width apart (~0.32m), resting cleanly on Z = 0
    - Arms relaxed ~20 deg abducted from vertical torso, natural slight elbow softness, relaxed open hands
    """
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


def _seal_minimal_mannequin_face(body_obj):
    """Flatten deep hollow MPFB eye sockets & mouth cavity forward into smooth sculptural mannequin relief."""
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    bm.verts.ensure_lookup_table()

    # MPFB base.obj is watertight, with 35mm-deep hollow eye pockets (y in [-0.145, -0.110]) and mouth cavity.
    # Pull recessed eye-socket & inner-mouth cavity vertices flush with the closed eyelid/lip plane, then smooth!
    eye_verts = []
    mouth_verts = []
    for v in bm.verts:
        ax, y, z = abs(v.co.x), v.co.y, v.co.z
        # Recessed eye socket pocket (behind the closed eyelid plane at y ≈ -0.140)
        if (1.556 <= z <= 1.592) and (0.012 <= ax <= 0.056) and (-0.143 <= y <= -0.104):
            # Target smooth curved eyelid surface (gently curves back slightly toward outer temple)
            lid_y = -0.142 + 0.008 * max(0.0, (ax - 0.028) / 0.028)
            if v.co.y > lid_y:
                v.co.y = lid_y
            eye_verts.append(v)
        # Recessed inner mouth cavity (behind closed lips at y ≈ -0.156)
        elif (1.495 <= z <= 1.518) and (ax <= 0.032) and (-0.158 <= y <= -0.118):
            lip_y = -0.156 + 0.006 * (ax / 0.032)
            if v.co.y > lip_y:
                v.co.y = lip_y
            mouth_verts.append(v)

    for _ in range(6):
        if eye_verts:
            bmesh.ops.smooth_vert(bm, verts=eye_verts, factor=0.50, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for _ in range(4):
        if mouth_verts:
            bmesh.ops.smooth_vert(bm, verts=mouth_verts, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body_obj.data)
    bm.free()
    body_obj.data.update()


def create_clean_mpfb_body(scene):
    """Step 1: Create clean CC0 MPFB male human using ONLY built-in macro parameters.

    Zero coordinate-pushed vertex offsets (`athletic_macro_offset` / `chest_pump` / `arm_pump`
    completely deleted). Adds Subdivision Surface (viewport 1, render 2) and smooth shading.
    """
    enable_mpfb()
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService

    macro = TargetService.get_default_macro_info_dict()
    macro.update(
        gender=1.0,        # Male 1.0
        muscle=0.90,       # Athletic muscularity (0.8-0.9 range)
        weight=0.38,       # Low body fat (0.35-0.45 range)
        proportions=0.88,  # Ideal balanced athletic proportions
        height=0.50,       # Average height
        age=0.45,          # Prime adult
    )
    body = HumanService.create_human(extra_vertex_groups=False, macro_detail_dict=macro)
    body.name = "BodyV3 · Clean MPFB"

    # Subtle built-in MPFB mannequin cleanups (smooth chest & closed eyelids)
    for target in ("breast/nipple-size-decr", "breast/nipple-point-decr"):
        TargetService.set_target_value(body, target, 0.92)
    for side in ("left", "right"):
        TargetService.set_target_value(body, f"expression/units/caucasian/eye-{side}-closure", 1.0)

    # Bake target shapekeys into clean basis geometry before rigging
    if body.data.shape_keys:
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)

    # Seal eye sockets & gently smooth lid/mouth slits for pure sculptural mannequin head (Step 5)
    _seal_minimal_mannequin_face(body)

    # Add native MPFB default skeleton
    rig = HumanService.add_builtin_rig(body, "default")
    rig.name = "BodyV3 · Rig"

    # Smooth shading on ALL faces + Subdivision Surface (viewport 1, render 2)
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


def make_simple_matte_material(name="BodyV3_MatteGray", normal_img=None, normal_strength=0.0):
    """Step 1 clean matte neutral gray shader."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = BASE_GRAY
    bsdf.inputs["Roughness"].default_value = 0.66
    bsdf.inputs["Specular IOR Level"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if normal_img is not None and normal_strength > 0.0:
        uv = nt.nodes.new("ShaderNodeTexCoord")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = normal_img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def make_v3_muscle_material(
    name,
    maps,
    weights=None,
    side="both",
    use_lines=True,
    use_gradient=True,
    normal_strength=0.0,
    line_half_width_m=0.00185,
    line_opacity=0.56,
    cel_shaded=False,
):
    """Step 2/3/4 unified V3 material:
    - Clean matte neutral gray base (~#B4B4B4 rendered)
    - Crisp 21-region L/R coral-red highlights aligned strictly under 3D partition lines (0 px bleed)
    - Optional per-muscle smooth interior gradient (brighter center, subtly shaded border)
    - Optional uniform 3D-width partition lines (~1.8px on 1024px, dark gray, opacity ~0.56)
    - Optional pre-blurred normal map (<= 0.15)
    - Optional Eevee 3-tone flat vector cel-shading mode
    """
    weights = weights or {}
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    link = nt.links.new

    uv = nt.nodes.new("ShaderNodeTexCoord")

    side_norm = (side or "both").upper()
    l_val = 1.0 if side_norm in ("BOTH", "L", "LEFT") else 0.0
    r_val = 1.0 if side_norm in ("BOTH", "R", "RIGHT") else 0.0
    side_tex = nt.nodes.new("ShaderNodeTexImage")
    side_tex.image = maps["side_l"]
    link(uv.outputs["UV"], side_tex.inputs["Vector"])

    side_mix = nt.nodes.new("ShaderNodeMapRange")
    side_mix.clamp = True
    side_mix.inputs["From Min"].default_value = 0.0
    side_mix.inputs["From Max"].default_value = 1.0
    side_mix.inputs["To Min"].default_value = r_val
    side_mix.inputs["To Max"].default_value = l_val
    link(side_tex.outputs["Color"], side_mix.inputs["Value"])

    cur_color = nt.nodes.new("ShaderNodeRGB")
    cur_color.outputs[0].default_value = BASE_GRAY
    cur_out = cur_color.outputs[0]

    pack_nodes = {}
    for m_name, w_val in weights.items():
        if w_val <= 0.0:
            continue
        if m_name not in FINE_IDX:
            raise ValueError(f"Unknown fine muscle region: {m_name}")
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

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.data_type = "RGBA"
        mix_c.inputs["B"].default_value = CORAL_PRIMARY if w_val >= 0.75 else CORAL_SECONDARY
        link(mul.outputs["Value"], mix_c.inputs["Factor"])
        link(cur_out, mix_c.inputs["A"])
        cur_out = mix_c.outputs["Result"]

    lg_tex = nt.nodes.new("ShaderNodeTexImage")
    lg_tex.image = maps["lines_grad"]
    link(uv.outputs["UV"], lg_tex.inputs["Vector"])
    lg_sep = nt.nodes.new("ShaderNodeSeparateColor")
    link(lg_tex.outputs["Color"], lg_sep.inputs["Color"])

    # 1. Per-muscle interior soft shading gradient (slightly brighter belly center, gently darker near border)
    if use_gradient:
        grad_scale = nt.nodes.new("ShaderNodeMapRange")
        grad_scale.clamp = True
        grad_scale.inputs["From Min"].default_value = 0.0
        grad_scale.inputs["From Max"].default_value = 1.0
        grad_scale.inputs["To Min"].default_value = 0.84
        grad_scale.inputs["To Max"].default_value = 1.07
        link(lg_sep.outputs["Green"], grad_scale.inputs["Value"])

        gate_mix = nt.nodes.new("ShaderNodeMix")
        gate_mix.data_type = "FLOAT"
        gate_mix.inputs["A"].default_value = 1.0
        link(lg_sep.outputs["Blue"], gate_mix.inputs["Factor"])
        link(grad_scale.outputs["Result"], gate_mix.inputs["B"])

        mul_grad = nt.nodes.new("ShaderNodeMix")
        mul_grad.data_type = "RGBA"
        mul_grad.blend_type = "MULTIPLY"
        mul_grad.inputs["Factor"].default_value = 1.0
        link(cur_out, mul_grad.inputs["A"])
        link(gate_mix.outputs["Result"], mul_grad.inputs["B"])
        cur_out = mul_grad.outputs["Result"]

    # 2. Clean 3D-uniform-width partition lines (R = d3d / 0.020)
    if use_lines:
        half_norm = line_half_width_m / 0.020
        aa_norm = 0.00070 / 0.020
        line_map = nt.nodes.new("ShaderNodeMapRange")
        line_map.interpolation_type = "SMOOTHSTEP"
        line_map.clamp = True
        line_map.inputs["From Min"].default_value = max(0.0, half_norm - aa_norm)
        line_map.inputs["From Max"].default_value = half_norm + aa_norm
        line_map.inputs["To Min"].default_value = line_opacity
        line_map.inputs["To Max"].default_value = 0.0
        link(lg_sep.outputs["Red"], line_map.inputs["Value"])

        line_mix = nt.nodes.new("ShaderNodeMix")
        line_mix.data_type = "RGBA"
        line_mix.blend_type = "MIX"
        line_mix.inputs["B"].default_value = LINE_DARK_GRAY
        link(line_map.outputs["Result"], line_mix.inputs["Factor"])
        link(cur_out, line_mix.inputs["A"])
        cur_out = line_mix.outputs["Result"]

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    if cel_shaded:
        # Eevee 3-tone clean flat-vector cel shading!
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        link(diff.outputs["BSDF"], s2rgb.inputs["Shader"])

        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        link(s2rgb.outputs["Color"], rgb2bw.inputs["Color"])

        # Crisp 3-step toon shade bands (shadow 0.78 | mid 1.06 | lift 1.24)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "LINEAR"
        elts = ramp.color_ramp.elements
        elts[0].position = 0.0
        elts[0].color = (0.78, 0.78, 0.78, 1.0)
        elts[1].position = 0.34
        elts[1].color = (0.78, 0.78, 0.78, 1.0)
        e2 = ramp.color_ramp.elements.new(0.39)
        e2.color = (1.06, 1.06, 1.06, 1.0)
        e3 = ramp.color_ramp.elements.new(0.74)
        e3.color = (1.06, 1.06, 1.06, 1.0)
        e4 = ramp.color_ramp.elements.new(0.79)
        e4.color = (1.24, 1.24, 1.24, 1.0)
        link(rgb2bw.outputs["Val"], ramp.inputs["Fac"])

        cel_mul = nt.nodes.new("ShaderNodeMix")
        cel_mul.data_type = "RGBA"
        cel_mul.blend_type = "MULTIPLY"
        cel_mul.inputs["Factor"].default_value = 1.0
        link(cur_out, cel_mul.inputs["A"])
        link(ramp.outputs["Color"], cel_mul.inputs["B"])

        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.25
        link(cel_mul.outputs["Result"], emit.inputs["Color"])
        link(emit.outputs["Emission"], out.inputs["Surface"])
    else:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.66
        bsdf.inputs["Specular IOR Level"].default_value = 0.24
        link(cur_out, bsdf.inputs["Base Color"])

        if normal_strength > 0.0 and maps.get("normal_soft") is not None:
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = maps["normal_soft"]
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_strength
            link(uv.outputs["UV"], ntex.inputs["Vector"])
            link(ntex.outputs["Color"], nmap.inputs["Color"])
            link(nmap.outputs["Normal"], bsdf.inputs["Normal"])

        link(bsdf.outputs["BSDF"], out.inputs["Surface"])

    return mat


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


def render_baseline_from_display(out_dir, size=1024, samples=64):
    """Step 0: Render the current existing sculpted character in the exact same A-pose & cameras."""
    print("=== Rendering 00_baseline (existing character) ===")
    bpy.ops.wm.open_mainfile(filepath=str(DISPLAY_BLEND))
    scene = bpy.context.scene

    keep_names = {
        "Mannequin · rig",
        "C • Continuous skin with sculpted muscle definition",
        "Head · eyes",
        "Head · eyebrows",
        "Head · short hair",
    }
    for obj in list(scene.objects):
        if obj.name not in keep_names:
            bpy.data.objects.remove(obj, do_unlink=True)

    rig = bpy.data.objects["Mannequin · rig"]
    body = bpy.data.objects["C • Continuous skin with sculpted muscle definition"]
    body.hide_render = False
    body.hide_viewport = False

    cam, _ = _configure_studio_common(scene, size=size)
    configure_cycles_gpu(scene, samples=samples)
    pose_standard_a_pose(rig, body)

    from render_bench import apply_weights
    mat = bpy.data.materials["Matte gray skin / catalog muscle weights"]
    apply_weights(mat, {"chest": 1.0, "triceps": 0.5, "deltoids": 0.5}, side="both")

    render_views(scene, cam, CAMERAS, out_dir, "00_baseline")
    render_views(scene, cam, HEAD_CAMERAS, out_dir, "05_head_detailed")


def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="Output directory for 1024px PNGs and baked 2K maps")
    parser.add_argument("--size", type=int, default=1024, help="Render resolution (default 1024)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles sample count (64-128)")
    parser.add_argument(
        "--steps",
        nargs="+",
        default=["all"],
        choices=["all", "baseline", "step1", "step2", "step3", "eevee", "head"],
        help="Which steps to render",
    )
    args = parser.parse_args(argv)
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    maps_dir = out_dir / "maps_2k"
    steps = set(args.steps)
    do_all = "all" in steps

    if do_all or "baseline" in steps or "head" in steps:
        render_baseline_from_display(out_dir, size=args.size, samples=args.samples)

    if do_all or any(s in steps for s in ("step1", "step2", "step3", "eevee", "head")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        cam, floor = setup_studio_scene(scene, size=args.size)
        configure_cycles_gpu(scene, samples=args.samples)

        print("=== Building Step 1: Clean CC0 MPFB Body (native macro params only) ===")
        body, rig = create_clean_mpfb_body(scene)

        maps = None
        if do_all or any(s in steps for s in ("step2", "step3", "eevee", "head")):
            maps = bake_v3_muscle_maps(body, rig, DISPLAY_BLEND, maps_dir, size=2048)

        pose_standard_a_pose(rig, body)

        if do_all or "step1" in steps:
            print("=== Rendering 01_mpfb_clean (Step 1) ===")
            mat_s1 = make_simple_matte_material("V3_Step1_CleanGray")
            assign_material(body, mat_s1)
            render_views(scene, cam, CAMERAS, out_dir, "01_mpfb_clean")

        if do_all or "step2" in steps:
            print("=== Rendering 02a_denoise_no_normal & 02b_denoise_soft_normal (Step 2) ===")
            mat_2a = make_v3_muscle_material(
                "V3_Step2a_NoNormal", maps, weights=DEMO_BENCH,
                use_lines=False, use_gradient=False, normal_strength=0.0,
            )
            assign_material(body, mat_2a)
            render_views(scene, cam, CAMERAS, out_dir, "02a_denoise_no_normal")

            mat_2b = make_v3_muscle_material(
                "V3_Step2b_SoftNormal", maps, weights=DEMO_BENCH,
                use_lines=False, use_gradient=False, normal_strength=0.14,
            )
            assign_material(body, mat_2b)
            render_views(scene, cam, CAMERAS, out_dir, "02b_denoise_soft_normal")

        if do_all or "step3" in steps or "head" in steps:
            print("=== Rendering 03a_v3_bench & 03b_v3_pulldown (Step 3) ===")
            mat_3a = make_v3_muscle_material(
                "V3_Step3_Bench", maps, weights=DEMO_BENCH,
                use_lines=True, use_gradient=True, normal_strength=0.0,
            )
            assign_material(body, mat_3a)
            if do_all or "step3" in steps:
                render_views(scene, cam, CAMERAS, out_dir, "03a_v3_bench")

            if do_all or "head" in steps:
                print("=== Rendering 05_head_minimal (Step 5: Clean Mannequin Head) ===")
                render_views(scene, cam, HEAD_CAMERAS, out_dir, "05_head_minimal")

            if do_all or "step3" in steps:
                mat_3b = make_v3_muscle_material(
                    "V3_Step3_Pulldown", maps, weights=DEMO_PULLDOWN,
                    use_lines=True, use_gradient=True, normal_strength=0.0,
                )
                assign_material(body, mat_3b)
                render_views(scene, cam, CAMERAS, out_dir, "03b_v3_pulldown")

                assign_material(body, mat_3a)
                bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "body_v3_study.blend"))
                print(f"Saved editable study blend: {out_dir / 'body_v3_study.blend'}")

        if do_all or "eevee" in steps:
            print("=== Rendering 04_eevee_cel (Step 4: Eevee 3-tone Cel-Shaded) ===")
            configure_eevee_next(scene)
            # Hide full Cycles floor (avoids horizon stripe!) and show soft transparent foot contact shadow disc
            floor.hide_render = True
            floor.hide_viewport = True
            make_eevee_contact_shadow_disc(scene)

            bpy.data.objects["KeySoftbox"].data.energy = 420.0
            bpy.data.objects["FillSoftbox"].data.energy = 85.0
            bpy.data.objects["BackRimSoftbox"].data.energy = 360.0
            bpy.data.objects["BackFillSoftbox"].data.energy = 80.0

            mat_eevee = make_v3_muscle_material(
                "V3_Step4_EeveeCel", maps, weights=DEMO_BENCH,
                use_lines=True, use_gradient=True, normal_strength=0.0,
                cel_shaded=True,
            )
            assign_material(body, mat_eevee)
            render_views(scene, cam, CAMERAS, out_dir, "04_eevee_cel")


if __name__ == "__main__":
    main()
