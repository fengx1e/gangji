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


def highlight_strength(body, side, strength):
    """Ease the active mask to zero at rest without lighting the opposite side."""
    for node in body.data.materials[0].node_tree.nodes:
        if node.type != "MAP_RANGE" or not node.inputs["Value"].is_linked:
            continue
        source = node.inputs["Value"].links[0]
        if source.from_socket.name != "Red":
            continue
        texture = source.from_node.inputs["Color"].links[0].from_node
        if texture.type == "TEX_IMAGE" and texture.image.name == "v3_side_cov_2k":
            active = "To Max" if side == "L" else "To Min"
            node.inputs[active].default_value = strength
            return node.inputs[active].default_value
    raise ValueError("Missing Body V3 active-side mask")


def highlight_signature(body):
    """Read the connected region channels, side masks and colors from Body V3."""
    nodes = body.data.materials[0].node_tree.nodes
    colors = {
        tuple(round(x, 4) for x in rgba): tier
        for tier, rgba in body_v3.CORAL_CEL.items()
    }
    regions = {index: name for name, index in body_v3.FINE_IDX.items()}
    weights = {"L": {}, "R": {}}
    for tex in nodes:
        if (
            tex.type != "TEX_IMAGE"
            or not tex.image
            or not tex.image.name.startswith("v3_region_pack_")
        ):
            continue
        pack = int(tex.image.name.removeprefix("v3_region_pack_"))
        sep = tex.outputs["Color"].links[0].to_node
        for channel, output in enumerate(sep.outputs):
            for link in output.links:
                mul = link.to_node
                mask = mul.inputs[1].links[0].from_node
                source = mask.inputs["Value"].links[0]
                if (
                    source.from_socket.name != "Red"
                    or source.from_node.inputs["Color"].links[0].from_node.image.name
                    != "v3_side_cov_2k"
                    or mul.operation != "MULTIPLY"
                ):
                    raise ValueError("Invalid side mask")
                mix = mul.outputs[0].links[0].to_node
                color = tuple(round(x, 4) for x in mix.inputs["B"].default_value)
                region = regions[pack * 3 + channel]
                for side, field in (("L", "To Max"), ("R", "To Min")):
                    value = mask.inputs[field].default_value
                    if value not in (0, 1) or region in weights[side]:
                        raise ValueError(f"Invalid mask for {region}")
                    if value:
                        weights[side][region] = colors[color]
    return weights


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
    return disc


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
