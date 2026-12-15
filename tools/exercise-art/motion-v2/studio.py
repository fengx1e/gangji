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

    if exercise.params.get("core_variant") == "russian_twist":
        # Retain both halves of the abdominal brace during trunk rotation.
        tree = body.data.materials[0].node_tree
        pack, channel = divmod(body_v3.FINE_IDX["abs"], 3)
        texture = next(
            n
            for n in tree.nodes
            if n.type == "TEX_IMAGE"
            and n.image
            and n.image.name == f"v3_region_pack_{pack}"
        )
        separate = texture.outputs["Color"].links[0].to_node
        multiply = separate.outputs[channel].links[0].to_node
        moving = multiply.inputs[1].links[0].from_node
        constant = tree.nodes.new("ShaderNodeMapRange")
        constant.label = "Abdominal brace"
        constant.inputs["To Max"].default_value = 1.0
        constant.inputs["To Min"].default_value = 1.0
        tree.links.new(
            moving.inputs["Value"].links[0].from_socket, constant.inputs["Value"]
        )
        tree.links.new(constant.outputs["Result"], multiply.inputs[1])


def side_mask(body):
    """Find the connected, moving left/right mask in the V3 material."""
    for node in body.data.materials[0].node_tree.nodes:
        if (
            node.type != "MAP_RANGE"
            or node.label == "Abdominal brace"
            or not node.inputs["Value"].is_linked
        ):
            continue
        source = node.inputs["Value"].links[0]
        if source.from_socket.name != "Red":
            continue
        texture = source.from_node.inputs["Color"].links[0].from_node
        if texture.type == "TEX_IMAGE" and texture.image.name == "v3_side_cov_2k":
            return node
    raise ValueError("Missing Body V3 active-side mask")


def highlight_strength(body, side, strength):
    """Ease the active mask to zero at rest without lighting the opposite side."""
    active = "To Max" if side == "L" else "To Min"
    node = side_mask(body)
    node.inputs[active].default_value = strength
    return node.inputs[active].default_value


def twist_strength(body, side, travel):
    """Brace centrally, then emphasize the contralateral external oblique."""
    node = side_mask(body)
    active, other = ("To Max", "To Min") if side == "L" else ("To Min", "To Max")
    x = min(1.0, abs(travel) / 0.42)
    node.inputs[active].default_value = 1.0
    node.inputs[other].default_value = 1.0 - x * x * (3 - 2 * x)
    return node.inputs[active].default_value, node.inputs[other].default_value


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
    if "paired_heel_shadow" in scene:
        # Leave the broad bench shadow in place. The heel contact points
        # in front of the seat need a separate, narrower contact shadow.
        x, y = scene["paired_heel_shadow"]
        heels = body_v3.make_eevee_contact_shadow_disc(
            scene, bpy.data.collections["FloorCol"]
        )
        heels.name = "Heel contact"
        heels.location.y = y
        heels.scale = (x / 0.155, 0.44, 1)
        nodes = heels.data.materials[0].node_tree.nodes
        falloff = next(n for n in nodes if n.type == "MAP_RANGE")
        falloff.inputs["To Min"].default_value = 0.40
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
