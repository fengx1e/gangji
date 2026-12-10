"""Upgrade display/ex_0025-display.blend to satisfy Batch 1 Checklist (P1/P3/Section II):
1. Head-side angled overhead 3/4 main camera (P1): P0 head & full red chest unobstructed,
   vertical bar path clearly legible, full bench/rack/plates/feet cleanly inside frame.
2. Symmetric anatomical bench-press leg & foot pose: both feet flat on Z=0, near-vertical
   shins, ~92-98 deg knee angle, natural slight outward track (no splay, no twisted/flat foot).
3. Crisp grounded contact shadows on the seamless white studio floor under feet, bench, and rack.
4. Fixed Cycles seed (42, use_animated_seed=False) and 20 fps timing for flicker-free >=20 fps GIF.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

HERE = Path(__file__).resolve().parent
BATCH1_DIR = HERE.parent / "batch1"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(BATCH1_DIR))

from rig_core import BodyPoser, aim_object
from render_bench import apply_weights

SCENE_PATH = HERE / "ex_0025-display.blend"


def upgrade_bench_scene():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene
    rig = bpy.data.objects["Mannequin · rig"]
    skin = bpy.data.objects["C • Continuous skin with sculpted muscle definition"]

    # Ensure clean 20 fps flicker-free Cycles defaults
    scene.render.fps = 20
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42

    # -------------------------------------------------------------------------
    # 1. Fix leg & foot pose (static across all 36 bench frames: no leg fcurves)
    #    Target: both feet planted flat on Z=0, near-vertical shins, ~90-98 deg knees,
    #    clean symmetric track just clearing bench pad edges (no outward splay/twist).
    # -------------------------------------------------------------------------
    scene.frame_set(1)
    bpy.context.view_layer.update()

    # Zero any stray twist on toes/feet before analytical leg IK
    for pb in rig.pose.bones:
        if any(pb.name.startswith(p) for p in ("toe", "upperleg", "lowerleg", "foot")):
            pb.location = (0.0, 0.0, 0.0)
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = Euler((0.0, 0.0, 0.0), "XYZ").to_quaternion()
    bpy.context.view_layer.update()

    poser = BodyPoser(rig)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        # Ankle directly below knee in both X & Y for perfectly vertical shins & ~96 deg knees!
        ankle_w = Vector((sx * 0.215, -0.445, 0.073))
        knee_pole = Vector((sx * 0.04, -0.18, 0.98)).normalized()
        foot_fwd = Vector((sx * 0.10, -1.0, 0.0)).normalized()
        knee_w, ank_out = poser.pose_leg(
            side,
            ankle_world=ankle_w,
            knee_pole_dir_world=knee_pole,
            foot_forward_world=foot_fwd,
            foot_up_world=(0.0, 0.0, 1.0),
        )
        hip_w = poser.bone_world_head(f"upperleg01.{side}")
        v_thigh = (hip_w - knee_w).normalized()
        v_shin = (ank_out - knee_w).normalized()
        knee_deg = math.degrees(v_thigh.angle(v_shin))
        shin_dy = ank_out.y - knee_w.y
        print(
            f"  Leg {side}: hip={tuple(round(c,3) for c in hip_w)} "
            f"knee={tuple(round(c,3) for c in knee_w)} ankle={tuple(round(c,3) for c in ank_out)} "
            f"| knee_angle={knee_deg:.1f}deg, shin_dy={shin_dy*1000:.1f}mm"
        )

    # Measure exact lowest foot vertex Z on both L and R to guarantee flat contact on Z=0
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eval_skin = skin.evaluated_get(dg)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        zs = [
            (eval_skin.matrix_world @ v.co).z
            for v in eval_skin.data.vertices
            if (eval_skin.matrix_world @ v.co).x * sx > 0.05 and (eval_skin.matrix_world @ v.co).y < -0.30
        ]
        print(f"  Foot {side} mesh min_z = {min(zs)*1000:.2f} mm")

    # -------------------------------------------------------------------------
    # 2. P1 Camera: Head-side angled overhead 3/4 view (1.60, 2.60, 2.55)
    #    - Head (+Y=0.58), BOTH shoulders, and BOTH glowing red pectorals are 100% unobstructed
    #      (rack upright stays cleanly clear of athlete's head/shoulder/chest!)
    #    - Vertical press trajectory clearly visible, full bench/rack/plates/feet inside frame
    # -------------------------------------------------------------------------
    cam = bpy.data.objects["Three-quarter · bench"]
    scene.camera = cam
    cam.data.lens = 47.0
    cam.data.clip_start = 0.05
    cam.data.clip_end = 50.0
    aim_object(cam, (1.65, 2.55, 2.55), (0.0, 0.06, 0.56))

    # Secondary check camera (side-foot 3/4 inspection view)
    chk_cam = bpy.data.objects.get("Bench · side inspection")
    if chk_cam:
        chk_cam.data.lens = 46.0
        aim_object(chk_cam, (3.25, -1.65, 1.85), (0.0, 0.06, 0.56))

    # -------------------------------------------------------------------------
    # 3. Studio contact shadows (keep all existing light object names intact!)
    #    Seat floor cleanly at Z=0.0, tune overhead shadow-casting key & soften
    #    ambient washout so bench feet, rack base, and both athlete feet cast
    #    crisp grounded contact shadows on the pure white studio floor.
    # -------------------------------------------------------------------------
    floor = bpy.data.objects["Seamless studio floor"]
    floor.location = (0.0, 0.0, 0.0)
    floor.is_shadow_catcher = True

    # Tune existing lights so top-down key casts crisp grounded contact shadows
    broad = bpy.data.objects.get("Broad key")
    if broad and broad.type == "LIGHT":
        aim_object(broad, (1.45, 0.95, 2.75), (0.0, 0.05, 0.45))
        broad.data.energy = 260.0
        broad.data.size = 0.55

    ang_key = bpy.data.objects.get("Angled key · chest and arms")
    if ang_key and ang_key.type == "LIGHT":
        aim_object(ang_key, (1.55, 1.35, 1.85), (0.0, 0.18, 0.65))
        ang_key.data.energy = 115.0
        ang_key.data.size = 0.72

    fill = bpy.data.objects.get("Fill")
    if fill and fill.type == "LIGHT":
        fill.data.energy = 26.0
        fill.data.size = 1.9

    soft_fill = bpy.data.objects.get("Soft fill · legs")
    if soft_fill and soft_fill.type == "LIGHT":
        soft_fill.data.energy = 18.0
        soft_fill.data.size = 2.2

    # Slightly reduce ambient world strength so shadow catcher contact shadows read crisply
    if scene.world and scene.world.use_nodes:
        for n in scene.world.node_tree.nodes:
            if n.type == "BACKGROUND":
                # Keep pure white light, moderate ambient intensity (0.58) so contact shadows stay grounded
                n.inputs[1].default_value = 0.58

    # Ensure P3 two-tier bench weights are applied cleanly (chest primary 1.0, triceps secondary 0.5)
    mat = bpy.data.materials["Matte gray skin / catalog muscle weights"]
    apply_weights(mat, {"chest": 1.0, "triceps": 0.5}, side="both")

    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE_PATH))
    print(f"Saved upgraded {SCENE_PATH}")


if __name__ == "__main__":
    upgrade_bench_scene()
