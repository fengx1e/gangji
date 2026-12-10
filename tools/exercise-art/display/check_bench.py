"""Check the animated rig and prop clearances in the finished exercise."""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils.bvhtree import BVHTree

scene = bpy.context.scene
rig = bpy.data.objects["Mannequin · rig"]
skin = bpy.data.objects["C • Continuous skin with sculpted muscle definition"]
bar = bpy.data.objects["Barbell · motion control"]
bar_meshes = [obj for obj in bar.children if obj.type == "MESH"]
rack = [obj for obj in scene.objects if obj.name.startswith("Rack /")]
faces = [face.vertices[:] for face in skin.data.polygons]
head_faces = [face for face in faces if all(skin.data.vertices[i].co.z > 1.447 for i in face)]
chest_gap = (100, None)
visible = [1, 1, 0, 0]
head_hits, rack_hits, plate_hits = [], [], []


def world_mesh(obj, graph):
    obj = obj.evaluated_get(graph)
    return [obj.matrix_world @ vertex.co for vertex in obj.data.vertices], [
        face.vertices[:] for face in obj.data.polygons]


def prop_trees(props, graph):
    return {obj.name: BVHTree.FromPolygons(*world_mesh(obj, graph)) for obj in props}


for tick in range(2, 2 * scene.frame_end + 1):
    frame, half = divmod(tick, 2)
    scene.frame_set(frame, subframe=half * 0.5)
    graph = bpy.context.evaluated_depsgraph_get()
    computed = skin.evaluated_get(graph)
    body = [computed.matrix_world @ vertex.co for vertex in computed.data.vertices]
    head = BVHTree.FromPolygons(body, head_faces)
    tree = BVHTree.FromPolygons(body, faces)
    props = prop_trees(bar_meshes, graph)
    rack_props = prop_trees(rack, graph)
    for name, prop in props.items():
        if prop.overlap(head):
            head_hits.append((tick / 2, name))
        if any(part in name for part in ("plate", "sidewall", "face", "collar", "hub")) and prop.overlap(tree):
            plate_hits.append((tick / 2, name))
        if any(prop.overlap(post) for post in rack_props.values()):
            rack_hits.append((tick / 2, name))
    for ix in range(-8, 9):
        for iy in (-0.010, 0, 0.010):
            x, y = ix * 0.02, bar.location.y + iy
            hit, _, _, _ = tree.ray_cast((x, y, 2), (0, 0, -1))
            if hit is not None:
                gap = bar.location.z - math.sqrt(0.014 ** 2 - iy ** 2) - hit.z
                if gap < chest_gap[0]:
                    chest_gap = (round(gap, 5), tick / 2)
    if frame in (1, 21, 30) and not half:
        for point in body[::12] + [p for obj in bar_meshes + rack for p in world_mesh(obj, graph)[0]]:
            pos = world_to_camera_view(scene, scene.camera, point)
            visible = [min(visible[0], pos.x), min(visible[1], pos.y),
                       max(visible[2], pos.x), max(visible[3], pos.y)]
    if frame == 1 and not half:
        shoulder, elbow, wrist = (rig.matrix_world @ rig.pose.bones[name + ".L"].head
                                  for name in ("upperarm01", "lowerarm01", "wrist"))
        lockout = (shoulder.y - bar.location.y, math.degrees((shoulder - elbow).angle(wrist - elbow)))

print("LOCKOUT chest offset (m) and elbow angle (degree)", lockout)
print("CLOSEST CHEST CLEARANCE (m) and frame", chest_gap)
print("HEAD CONTACTS", head_hits)
print("PLATE CONTACTS", plate_hits)
print("RACK CONTACTS", rack_hits)
print("FRAME BOUNDS", [round(value, 4) for value in visible])
print("POSE SAMPLES", 2 * scene.frame_end - 1)
