"""Shared Body V3 scene and Eevee output."""

import bpy
import build_body_v3 as body_v3
import numpy as np
from static_pose import BodyPoser, aim_object

BODY = "BodyV3 · Clean Muscular MPFB"
RIG = "BodyV3 · Rig"
BRIGHT = (249, 248, 246)


def open_studio(body_dir):
    bpy.ops.wm.open_mainfile(
        filepath=str(body_dir / "body_v3_study.blend"), load_ui=False
    )
    scene = bpy.context.scene
    body = bpy.data.objects[BODY]
    body.modifiers["Armature"].use_deform_preserve_volume = True
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.use_persistent_data = True
    return scene, BodyPoser(bpy.data.objects[RIG]), body


def update():
    bpy.context.view_layer.update()


def material(body, exercise, side="both"):
    images = {i.name: i for i in bpy.data.images}
    images.update(lines=images["v3_lines_2k"], side_cov=images["v3_side_cov_2k"])
    body_v3.assign_material(
        body,
        body_v3.make_v3_two_tier_material(
            exercise.key + " · " + side,
            images,
            exercise.weights,
            side=side,
            cel_shaded=True,
        ),
    )


def eevee(scene, shadow_y=-0.45):
    body_v3.configure_eevee_next(scene)
    scene.eevee.taa_render_samples = 32
    floor = bpy.data.objects["StudioFloor"]
    floor.hide_render = True
    floor.hide_viewport = True
    disc = body_v3.make_eevee_contact_shadow_disc(
        scene, bpy.data.collections["FloorCol"]
    )
    disc.location.y = shadow_y
    for name, energy in (
        ("KeySoftbox", 460),
        ("FillSoftbox", 110),
        ("EdgeRimLight", 240),
        ("BackKeySoftbox", 380),
        ("OverheadContactSoftbox", 0),
    ):
        light = bpy.data.objects[name]
        light.data.energy = energy
        light.light_linking.receiver_collection = None


def frame_camera(scene, location, target, distance, lens=70):
    from mathutils import Vector

    target = Vector(target)
    aim_object(scene.camera, target + Vector(location).normalized() * distance, target)
    scene.camera.data.lens = lens
    update()


def composite(path, background):
    original = body_v3.BG_SRGB
    try:
        if background is not None:
            body_v3.BG_SRGB = np.asarray(background, np.float32) / 255
        body_v3.composite_png_exact_srgb(path)
    finally:
        body_v3.BG_SRGB = original


def render_raw(scene, path, size):
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
