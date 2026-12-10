"""Fit Z-Anatomy surface muscles to the MPFB rest pose and bake tangent normals."""

from collections import defaultdict

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from mannequin import smooth


SOURCES = {
    "chest": ("pectoralis major",),
    "triceps": ("long head of triceps brachii", "lateral head of triceps brachii"),
    "deltoids": ("part of deltoid muscle",),
    "abs": ("rectus abdominis",),
    "upper-back": ("latissimus dorsi", "infraspinatus", "teres major"),
    "biceps": ("biceps brachii",),
    "forearm": ("brachioradialis", "extensor carpi radialis", "flexor carpi radialis", "extensor digitorum."),
    "quadriceps": ("rectus femoris", "vastus lateralis", "vastus medialis"),
    "gluteal": ("gluteus maximus",),
    "hamstring": ("biceps femoris", "semitendinosus", "semimembranosus"),
    "calves": ("gastrocnemius",),
    "lower-back": ("iliocostalis lumborum", "longissimus thoracis"),
    "trapezius": ("trapezius",),
    "obliques": ("external oblique", "obliquus externus", "external abdominal oblique"),
    "adductors": ("adductor longus", "gracilis"),
    "neck": ("sternocleidomastoid muscle",),
    "tibialis": ("tibialis anterior",),
}
SEGMENT = {
    "triceps": (0, 1), "biceps": (0, 1), "deltoids": (0, 1), "forearm": (1, 2),
    "quadriceps": (3, 4), "hamstring": (3, 4), "adductors": (3, 4),
    "calves": (4, 5), "tibialis": (4, 5),
}


def read_atlas(path):
    parts = defaultdict(list)
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        selected = {name: region for region, terms in SOURCES.items() for name in source.objects
                    if name.lower().endswith((".l", ".r"))
                    and not name.lower().startswith(("tendon", "bursa", "subtendinous", "sciatic bursa",
                                                     "trochanteric bursa", "superior bursa"))
                    and any(term in name.casefold() for term in terms)}
        target.objects = list(selected)
    staging = bpy.data.collections.new("Temporary atlas surfaces")
    bpy.context.scene.collection.children.link(staging)
    for obj in target.objects:
        if obj is not None:
            staging.objects.link(obj)
    bpy.context.view_layer.update()
    for name, object_data in zip(selected, target.objects):
        if object_data is None or object_data.type != "MESH":
            continue
        mesh = object_data.data
        points = np.asarray([object_data.matrix_world @ vertex.co for vertex in mesh.vertices])
        faces = [tuple(face.vertices) for face in mesh.polygons]
        if len(points) and faces:
            side = name[-1].upper()
            parts[selected[name], side].append((points, faces))
            print(f"Atlas {selected[name]} {side}: {name}")
    for object_data in target.objects:
        if object_data is not None:
            bpy.data.objects.remove(object_data)
    bpy.data.collections.remove(staging)
    for region in SOURCES:
        if not all(parts[region, side] for side in ("L", "R")):
            raise ValueError(f"Could not find both atlas sides for {region}")
    return parts


def fit_surfaces(parts, muscle, anchors, target):
    """Fit a bilateral atlas group to the corresponding rest-space region."""
    atlas = np.concatenate([points for points, _ in parts])
    if muscle in SEGMENT:
        first, second = SEGMENT[muscle]
        direction = (anchors[second] - anchors[first]).normalized()
        _, basis = np.linalg.eigh(np.cov(atlas, rowvar=False))
        axis = Vector(basis[:, -1])
        if axis.z > 0:
            axis.negate()
        rotation = np.asarray(axis.rotation_difference(direction).to_matrix())
        atlas = atlas @ rotation.T
        x_axis = direction.cross(Vector((0, 1, 0))).normalized()
        projection = np.array((x_axis, direction.cross(x_axis), direction)).T
    else:
        projection = np.eye(3)
    atlas = atlas @ projection
    target = target @ projection
    src_low, src_high = np.quantile(atlas, (0.02, 0.98), axis=0)
    dst_low, dst_high = np.quantile(target, (0.03, 0.97), axis=0)
    scale = (dst_high - dst_low) / np.maximum(src_high - src_low, 0.00001)
    fitted = (atlas - (src_low + src_high) * 0.5) * scale + (dst_low + dst_high) * 0.5
    faces = []
    cursor = 0
    for points, polygons in parts:
        faces.extend(tuple(index + cursor for index in face) for face in polygons)
        cursor += len(points)
    return BVHTree.FromPolygons((fitted @ projection.T).tolist(), faces)


def sample_relief(geometry, joints, atlas):
    coords = np.asarray([vertex.co for vertex in geometry.vertices])
    normals = [vertex.normal.copy() for vertex in geometry.vertices]
    height = np.zeros(len(coords))
    influence = np.zeros(len(coords))
    for region in SOURCES:
        mask = np.asarray([sample.value for sample in geometry.attributes[region].data])
        for side, sign in (("L", 1), ("R", -1)):
            membership = coords[:, 0] * sign
            indices = np.flatnonzero((mask > 0.13) & (membership >= 0))
            interior = coords[(mask >= 0.43) & (membership >= 0)]
            tree = fit_surfaces(atlas[region, side], region, joints[side], interior)
            touched = 0
            for index in indices:
                point, normal = Vector(coords[index]), normals[index]
                hit, _, _, _ = tree.ray_cast(point + normal * 0.07, -normal, 0.14)
                if hit is not None:
                    visibility = 1.0
                    touched += 1
                else:
                    hit, _, _, distance = tree.find_nearest(point, 0.034)
                    if hit is None:
                        continue
                    visibility = 1 - smooth(0.008, 0.034, distance)
                relief = (hit - point).dot(normal)
                taper = smooth(0.13, 0.66, mask[index]) * visibility
                height[index] += min(0.019, max(-0.014, 0.011 + relief * 0.58)) * taper
                influence[index] += taper
            if touched == 0:
                raise ValueError(f"Atlas did not project into {region} {side}")
            print(f"Projected {region} {side}: {touched}/{len(indices)} skin rays hit")

    height /= np.maximum(influence, 1.0)
    connected = [[] for _ in coords]
    for edge in geometry.edges:
        a, b = edge.vertices
        connected[a].append(b)
        connected[b].append(a)
    for _ in range(4):
        height = np.array([0.50 * value + 0.50 * height[neighbors].mean() if neighbors else value
                           for value, neighbors in zip(height, connected)])
    return [vertex.co + normal * distance for vertex, normal, distance in zip(geometry.vertices, normals, height)]


def bake_normals(body, joints, source):
    atlas = read_atlas(source)
    relief = sample_relief(body.data, joints, atlas)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    rig_modifier = next(item for item in body.modifiers if item.type == "ARMATURE")
    rig_modifier.show_render = rig_modifier.show_viewport = False

    high = bpy.data.objects.new("Fitted Z-Anatomy skin relief", body.data.copy())
    bpy.context.collection.objects.link(high)
    for vertex, coordinate in zip(high.data.vertices, relief):
        vertex.co = coordinate
    high.data.update()
    surface = high.modifiers.new("Smooth projected anatomy", "SUBSURF")
    surface.levels = surface.render_levels = 1

    image = bpy.data.images.new("Z-Anatomy · tangent normal bake", width=2048, height=2048, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    material = bpy.data.materials.new("Normal bake target")
    material.use_nodes = True
    target = material.node_tree.nodes.new("ShaderNodeTexImage")
    target.image = image
    material.node_tree.nodes.active = target
    originals = list(body.data.materials)
    for index in range(len(originals)):
        body.data.materials[index] = material
    bpy.ops.object.select_all(action="DESELECT")
    high.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_selected_to_active=True,
                        cage_extrusion=0.024, max_ray_distance=0.059, margin=8)
    image.pack()
    bpy.data.objects.remove(high, do_unlink=True)
    rig_modifier.show_render = rig_modifier.show_viewport = True
    for index, original in enumerate(originals):
        body.data.materials[index] = original
        nodes = original.node_tree.nodes
        texture = nodes.new("ShaderNodeTexImage")
        texture.label = "Z-Anatomy • baked surface muscle normals"
        texture.image = image
        texture.location = (-440, -135)
        normal = nodes.new("ShaderNodeNormalMap")
        normal.uv_map = body.data.uv_layers.active.name
        normal.location = (110, -150)
        strength = nodes.new("ShaderNodeMapRange")
        strength.label = "Fade anatomical relief beneath clothing"
        strength.location = (-170, -145)
        strength.inputs["To Min"].default_value = 0.77
        strength.inputs["To Max"].default_value = 0
        link = original.node_tree.links.new
        link(nodes["Athletic wear"].outputs["Fac"], strength.inputs["Value"])
        link(strength.outputs["Result"], normal.inputs["Strength"])
        link(texture.outputs["Color"], normal.inputs["Color"])
        link(normal.outputs["Normal"], nodes["Principled BSDF"].inputs["Normal"])
    bpy.data.materials.remove(material)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene["atlas_provenance"] = "Z-Anatomy · CC BY-SA 4.0 · Gauthier Kervyn · adapted from BodyParts3D (DBCLS)"
