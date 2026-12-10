"""Create the rest-space muscle masks and the reusable MPFB mannequin."""

import bpy

from render import MUSCLES, apply_weights, catalog_weights


def smooth(low, high, value):
    t = min(1, max(0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def shape(x, y, width, height, tilt=0):
    distance = (x / width) ** 2 + ((y - x * tilt) / height) ** 2
    return 1 - smooth(0.70, 1.13, distance)


def along(point, start, end):
    axis = end - start
    fraction = (point - start).dot(axis) / axis.length_squared
    radial = point - start - fraction * axis
    return fraction, radial


def anatomy(point, joints):
    """Paint paired anatomical regions on the rest mesh, with a narrow eased edge."""
    x, y, z = point
    width = abs(x)
    side = "L" if x >= 0 else "R"
    shoulder, elbow, wrist, hip, knee, ankle = joints[side]
    front = 1 - smooth(-0.062, -0.025, y)
    back = smooth(0.028, 0.071, y)
    upper, upper_radial = along(point, shoulder, elbow)
    fore, fore_radial = along(point, elbow, wrist)
    thigh, thigh_radial = along(point, hip, knee)
    shin, shin_radial = along(point, knee, ankle)
    chest = shape(width - 0.100, z - 1.306, 0.088, 0.087, 0.18) * front
    shoulder_cap = shape(upper - 0.12, y + 0.020, 0.38, 0.113, -0.03)
    shoulder_cap *= smooth(0.160, 0.210, width) * smooth(0.015, 0.042, upper_radial.length)
    triceps = shape(upper - 0.57, upper_radial.x * (1 if x >= 0 else -1) - 0.039, 0.35, 0.057, -0.035)
    triceps *= smooth(-0.033, 0.011, upper_radial.y) * smooth(0.196, 0.235, width)
    biceps = shape(upper - 0.57, upper_radial.x * (1 if x >= 0 else -1) + 0.006, 0.32, 0.051)
    biceps *= 1 - smooth(-0.038, -0.009, upper_radial.y)
    forearm = shape(fore - 0.45, fore_radial.length - 0.043, 0.41, 0.038) * smooth(0.296, 0.343, width)
    neck = shape(width - 0.035, z - 1.505, 0.045, 0.061, 0.8)
    neck *= 1 - smooth(-0.038, -0.013, y)
    return {
        "chest": chest,
        "deltoids": shoulder_cap,
        "triceps": triceps,
        "biceps": biceps * smooth(0.197, 0.242, width),
        "forearm": forearm,
        "abs": shape(width - 0.037, z - 1.135, 0.038, 0.139) * front,
        "upper-back": shape(width - 0.119, z - 1.267, 0.092, 0.154, 0.68) * back,
        "lower-back": shape(width - 0.053, z - 1.130, 0.050, 0.126, 0.25) * back,
        "trapezius": shape(width - 0.054, z - 1.392, 0.092, 0.128, 0.57) * back,
        "obliques": shape(width - 0.115, z - 1.132, 0.053, 0.118, 0.8) * (1 - smooth(0.022, 0.057, y)),
        "gluteal": shape(width - 0.092, z - 0.941, 0.095, 0.117, 0.14) * back,
        "quadriceps": shape(thigh - 0.48, thigh_radial.x * (1 if x >= 0 else -1) - 0.021, 0.45, 0.087)
        * (1 - smooth(-0.055, -0.022, thigh_radial.y)),
        "hamstring": shape(thigh - 0.53, thigh_radial.x, 0.41, 0.070) * smooth(0.028, 0.060, thigh_radial.y),
        "adductors": shape(thigh - 0.35, thigh_radial.y + 0.031, 0.31, 0.065)
        * (1 - smooth(-0.062, -0.030, thigh_radial.x * (1 if x >= 0 else -1))),
        "calves": shape(shin - 0.39, shin_radial.x, 0.34, 0.074) * smooth(0.020, 0.053, shin_radial.y),
        "tibialis": shape(shin - 0.44, shin_radial.x * (1 if x >= 0 else -1) - 0.023, 0.40, 0.034)
        * (1 - smooth(-0.034, -0.014, shin_radial.y)),
        "neck": neck,
    }


def make_material():
    material = bpy.data.materials.new("Mannequin")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    body = nodes["Principled BSDF"]
    body.inputs["Roughness"].default_value = 0.53
    body.inputs["Specular IOR Level"].default_value = 0.29
    body.location = (420, 120)
    nodes["Material Output"].location = (690, 120)

    garment = nodes.new("ShaderNodeAttribute")
    garment.attribute_name = "athletic-wear"
    garment.location = (-480, 360)
    base = nodes.new("ShaderNodeMixRGB")
    base.inputs[1].default_value = (0.098, 0.135, 0.161, 1)
    base.inputs[2].default_value = (0.023, 0.050, 0.064, 1)
    base.location = (-230, 360)
    link(garment.outputs["Fac"], base.inputs[0])

    muscle = nodes.new("ShaderNodeAttribute")
    muscle.attribute_name = "muscle-strength"
    muscle.location = (-705, -115)
    muscle_factor = muscle.outputs["Fac"]
    coverage = nodes.new("ShaderNodeAttribute")
    coverage.attribute_name = "muscle-coverage"
    coverage.location = (-705, 115)
    threshold = nodes.new("ShaderNodeMapRange")
    threshold.interpolation_type = "SMOOTHSTEP"
    threshold.inputs["From Min"].default_value = 0.36
    threshold.inputs["From Max"].default_value = 0.63
    threshold.location = (-435, 115)
    link(coverage.outputs["Fac"], threshold.inputs["Value"])
    palette = nodes.new("ShaderNodeValToRGB")
    palette.location = (-435, -115)
    ramp = palette.color_ramp
    ramp.elements[0].position = 0.50
    ramp.elements[0].color = (0.83, 0.34, 0.25, 1)
    ramp.elements[1].color = (0.82, 0.091, 0.047, 1)
    ramp.elements.new(0.75).color = (0.83, 0.20, 0.12, 1)
    link(muscle_factor, palette.inputs[0])
    result = nodes.new("ShaderNodeMixRGB")
    result.location = (145, 120)
    link(threshold.outputs["Result"], result.inputs[0])
    link(base.outputs[0], result.inputs[1])
    link(palette.outputs["Color"], result.inputs[2])
    link(result.outputs[0], body.inputs["Base Color"])
    return material


def make_mannequin(key):
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.targetservice import TargetService

    shape_details = TargetService.get_default_macro_info_dict()
    shape_details.update(gender=0.94, muscle=0.76, weight=0.52, age=0.50)
    body = HumanService.create_human(extra_vertex_groups=False, macro_detail_dict=shape_details)
    for target in ("nipple-size-decr", "nipple-point-decr"):
        TargetService.set_target_value(body, f"breast/{target}", 0.8)
    for side in ("left", "right"):
        TargetService.set_target_value(body, f"expression/units/caucasian/eye-{side}-closure", 0.85)
    rig = HumanService.add_builtin_rig(body, "default")
    body.name = "Mannequin · CC0 mesh"
    rig.name = "Mannequin · rig"
    rig.show_in_front = True

    bpy.context.view_layer.objects.active = body
    shape = body.shape_key_add(name="Baked silhouette", from_mix=True)
    coordinates = [vertex.co.copy() for vertex in shape.data]
    body.shape_key_clear()
    for vertex, coordinate in zip(body.data.vertices, coordinates):
        vertex.co = coordinate
    bpy.ops.object.modifier_move_up(modifier="Hide helpers")
    bpy.ops.object.modifier_apply(modifier="Hide helpers")
    next(modifier for modifier in body.modifiers if modifier.type == "ARMATURE").use_deform_preserve_volume = True
    surface = body.modifiers.new("Smooth silhouette", "SUBSURF")
    surface.levels = surface.render_levels = 2
    joints = {
        side: [rig.data.bones[f"{name}.{side}"].head_local.copy() for name in (
            "upperarm01", "lowerarm01", "wrist", "upperleg01", "lowerleg01", "foot",
        )]
        for side in ("L", "R")
    }

    geometry = body.data
    values = {name: [] for name in MUSCLES}
    wear = []
    for vertex in geometry.vertices:
        point = vertex.co
        for name, amount in anatomy(point, joints).items():
            values[name].append(amount)
        shorts = smooth(0.745, 0.754, point.z - 0.08 * abs(point.x)) * (1 - smooth(1.045, 1.054, point.z))
        shoes = 1 - smooth(0.072, 0.08, point.z)
        gloves = smooth(0.437, 0.45, abs(point.x)) * (1 - smooth(-0.190, -0.165, point.y))
        wear.append(max(shorts, shoes, gloves))
    for name, field in {**values, "athletic-wear": wear}.items():
        if max(field, default=0) <= 0.5:
            raise ValueError(f"Empty mannequin mask: {name}")
        geometry.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", field)
    apply_weights(geometry, catalog_weights(key))
    geometry.materials.clear()
    geometry.materials.append(make_material())
    for face in geometry.polygons:
        face.material_index = 0
        face.use_smooth = True
    return body, rig, joints
