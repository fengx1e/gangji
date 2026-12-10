"""Create the rest-space muscle masks and the reusable MPFB mannequin."""

import bpy

from render import MUSCLES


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
    shoulder_cap = shape(upper - 0.04, y + 0.020, 0.37, 0.105, -0.10)
    shoulder_cap *= smooth(0.160, 0.210, width) * smooth(0.015, 0.042, upper_radial.length)
    triceps = shape(upper - 0.57, upper_radial.x * (1 if x >= 0 else -1) - 0.039, 0.35, 0.057, -0.035)
    triceps *= smooth(-0.033, 0.011, upper_radial.y) * smooth(0.196, 0.235, width)
    biceps = shape(upper - 0.57, upper_radial.x * (1 if x >= 0 else -1) + 0.006, 0.32, 0.051)
    biceps *= 1 - smooth(-0.038, -0.009, upper_radial.y)
    forearm = shape(fore - 0.45, fore_radial.length - 0.043, 0.41, 0.038) * smooth(0.296, 0.343, width)
    neck = shape(width - 0.035, z - 1.505, 0.045, 0.061, 0.8)
    neck *= (1 - smooth(-0.038, -0.013, y)) * (1 - smooth(1.510, 1.539, z))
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


def make_material(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    body = nodes["Principled BSDF"]
    body.inputs["Roughness"].default_value = 0.47
    body.inputs["Specular IOR Level"].default_value = 0.33
    body.location = (370, 100)
    nodes["Material Output"].location = (650, 100)
    zone = nodes.new("ShaderNodeRGB")
    zone.name = "Zone Color"
    zone.location = (-440, 125)
    zone.outputs[0].default_value = (0.41, 0.32, 0.25, 1)
    garment = nodes.new("ShaderNodeAttribute")
    garment.name = "Athletic wear"
    garment.attribute_name = "athletic-wear"
    garment.location = (-440, 325)
    base = nodes.new("ShaderNodeMixRGB")
    base.inputs[2].default_value = (0.055, 0.043, 0.036, 1)
    base.location = (90, 220)
    link(garment.outputs["Fac"], base.inputs[0])
    roughness = nodes.new("ShaderNodeMapRange")
    roughness.location = (-160, 30)
    roughness.inputs["To Min"].default_value = 0.47
    roughness.inputs["To Max"].default_value = 0.92
    link(garment.outputs["Fac"], roughness.inputs["Value"])
    link(roughness.outputs["Result"], body.inputs["Roughness"])
    link(zone.outputs[0], base.inputs[1])
    link(base.outputs[0], body.inputs["Base Color"])
    return material


def clip_region(polygon, plane):
    """Clip a polygon in triangle barycentric coordinates against a linear boundary."""
    if not polygon:
        return []
    result = []
    previous = polygon[-1]
    prior = sum(a * b for a, b in zip(previous, plane))
    for current in polygon:
        value = sum(a * b for a, b in zip(current, plane))
        if (value >= 0) != (prior >= 0):
            t = prior / (prior - value)
            result.append(tuple(a + t * (b - a) for a, b in zip(previous, current)))
        if value >= 0:
            result.append(current)
        previous, prior = current, value
    return result


def cut_boundaries(body):
    """Cut interpolated muscle boundaries into the mesh, retaining UVs and skin weights."""
    geometry = body.data
    threshold = 0.44
    fields = (*MUSCLES, "athletic-wear")
    masks = [[value.value for value in geometry.attributes[name].data] for name in fields]
    scores = list(zip(*masks[:-1]))
    slots = []
    for vertex in scores:
        region = max(range(len(MUSCLES)), key=vertex.__getitem__)
        slots.append(region + 1 if vertex[region] >= threshold else 0)
    geometry.calc_loop_triangles()
    triangles = {}
    for tri in geometry.loop_triangles:
        triangles.setdefault(tri.polygon_index, []).append(tri)
    original_uv = geometry.uv_layers.active
    coords = [vertex.co.copy() for vertex in geometry.vertices]
    weights = [{entry.group: entry.weight for entry in vertex.groups} for vertex in geometry.vertices]
    vertices, faces, uv, materials, keys = [], [], [], [], {}
    subdivisions = []

    def vertex_index(ids, factors):
        key = tuple(sorted((i, round(w, 6)) for i, w in zip(ids, factors) if w > 0.0000005))
        if key not in keys:
            keys[key] = len(vertices)
            vertices.append(sum((coords[i] * w for i, w in key), coords[0] * 0))
            subdivisions.append(key)
        return keys[key]

    def append_face(ids, corners, polygon, slot):
        face_ids = []
        face_uv = []
        for point in polygon:
            index = vertex_index(ids, point)
            if index not in face_ids:
                face_ids.append(index)
                face_uv.append(tuple(sum(v[axis] * factor for v, factor in zip(corners, point))
                                     for axis in range(2)))
        if len(face_ids) >= 3:
            faces.append(face_ids)
            uv.extend(face_uv)
            materials.append(slot)

    for face in geometry.polygons:
        first = slots[face.vertices[0]]
        if all(slots[v] == first for v in face.vertices):
            order = range(len(face.vertices))
            append_face(face.vertices[:], [original_uv.data[i].uv for i in face.loop_indices],
                        [tuple(float(i == j) for j in order) for i in order], first)
            continue
        for tri in triangles[face.index]:
            ids = tri.vertices[:]
            corners = [original_uv.data[i].uv for i in tri.loops]
            full = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
            candidates = [(i + 1, field) for i, field in enumerate(zip(*(scores[v] for v in ids)))
                          if max(field) > threshold]
            neutral = full
            for _, field in candidates:
                neutral = clip_region(neutral, [threshold - v for v in field])
            append_face(ids, corners, neutral, 0)
            for slot, field in candidates:
                patch = clip_region(full, [v - threshold for v in field])
                for other, rival in candidates:
                    if other != slot:
                        patch = clip_region(patch, [a - b for a, b in zip(field, rival)])
                append_face(ids, corners, patch, slot)

    cut_mesh = bpy.data.meshes.new("MPFB skin · cut muscle boundaries")
    cut_mesh.from_pydata(vertices, [], faces)
    cut_mesh.uv_layers.new(name=original_uv.name).data.foreach_set("uv", [v for pair in uv for v in pair])
    for name, field in zip(fields, masks):
        values = [sum(field[i] * w for i, w in key) for key in subdivisions]
        cut_mesh.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", values)
    for face, slot in zip(cut_mesh.polygons, materials):
        face.material_index = slot
    return cut_mesh, subdivisions, weights


def mark_regions(body):
    old_geometry = body.data
    group_names = [group.name for group in body.vertex_groups]
    geometry, subdivisions, weights = cut_boundaries(body)
    geometry.materials.append(make_material("Mannequin"))
    for name in MUSCLES:
        geometry.materials.append(make_material(f"Muscle / {name}"))
    body.data = geometry
    body.vertex_groups.clear()
    groups = [body.vertex_groups.new(name=name) for name in group_names]
    for index, source in enumerate(subdivisions):
        weights_here = {}
        for vertex, sample in source:
            for bone, value in weights[vertex].items():
                weights_here[bone] = weights_here.get(bone, 0) + sample * value
        for bone, value in weights_here.items():
            if value > 0.00001:
                groups[bone].add([index], value, "REPLACE")
    bpy.data.meshes.remove(old_geometry)

    edge_regions = {}
    boundaries = set()
    for face in geometry.polygons:
        slot = face.material_index
        face.use_smooth = True
        for edge in face.edge_keys:
            previous = edge_regions.setdefault(edge, slot)
            if previous != slot:
                boundaries.add(edge)
    fabric = geometry.attributes["athletic-wear"].data
    for edge in geometry.edges:
        edge.use_freestyle_mark = edge.key in boundaries and min(fabric[i].value for i in edge.vertices) < 0.70
    regions = {face.material_index for face in geometry.polygons}
    if len(regions) != len(MUSCLES) + 1:
        raise ValueError(f"Unpainted muscle regions: {set(range(len(MUSCLES) + 1)) - regions}")


def make_mannequin():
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
    joints = {
        side: [rig.data.bones[f"{name}.{side}"].head_local.copy() for name in (
            "upperarm01", "lowerarm01", "wrist", "upperleg01", "lowerleg01", "foot",
        )]
        for side in ("L", "R")
    }

    geometry = body.data
    values = {name: [] for name in MUSCLES}
    wear = []
    silhouette = []
    for vertex in geometry.vertices:
        point = vertex.co.copy()
        masks = anatomy(point, joints)
        for name, amount in masks.items():
            values[name].append(amount)
        shorts = smooth(0.745, 0.754, point.z - 0.08 * abs(point.x)) * (1 - smooth(1.045, 1.054, point.z))
        shoes = 1 - smooth(0.072, 0.08, point.z)
        gloves = smooth(0.437, 0.45, abs(point.x)) * (1 - smooth(-0.190, -0.165, point.y))
        wear.append(max(shorts, shoes, gloves))
        bulk = (0.020 * masks["chest"] + 0.022 * masks["deltoids"]
                + 0.017 * max(masks["biceps"], masks["triceps"])
                + 0.011 * masks["quadriceps"] + 0.008 * masks["hamstring"])
        if 0.79 < point.z < 0.94 and abs(point.x) < 0.074 and point.y < -0.055:
            cloth_fit = (1 - smooth(0.031, 0.074, abs(point.x))) * (
                smooth(0.79, 0.835, point.z) * (1 - smooth(0.90, 0.94, point.z)))
            point.y += max(0, -0.090 - point.y) * cloth_fit
        silhouette.append(point + vertex.normal * bulk)
    for vertex, coordinate in zip(geometry.vertices, silhouette):
        vertex.co = coordinate
    for name, field in {**values, "athletic-wear": wear}.items():
        if max(field, default=0) <= 0.5:
            raise ValueError(f"Empty mannequin mask: {name}")
        geometry.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", field)
    surface = body.modifiers.new("Rest mesh detail", "SUBSURF")
    surface.levels = surface.render_levels = 1
    bpy.ops.object.modifier_move_up(modifier=surface.name)
    bpy.ops.object.modifier_apply(modifier=surface.name)
    mark_regions(body)
    return body, rig, joints
