"""Build the original bench-press scene. Requires the MPFB 2.0.18 extension."""

import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mannequin import make_mannequin, smooth
from render import apply_weights, catalog_weights
from bake_anatomy import bake_normals


KEY = "ex_0025"
FRAME_COUNT = 36
BOTTOM_FRAME = 21
GRIP_X = 0.420
WRIST_Y = 0.028
WRIST_Z = 0.069
BODY_TO_WORLD = Matrix.Translation((0, -1, 0.62)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
WORLD_TO_BODY = BODY_TO_WORLD.inverted()


def material(name, rgb, roughness=0.5, metallic=0):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb, 1)
    result.use_nodes = True
    shader = result.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return result


def finish_geometry(name, mat, bevel, *, smooth_faces=False, parent=None):
    shape = bpy.context.object
    shape.name = name
    shape.data.materials.append(mat)
    for face in shape.data.polygons:
        face.use_smooth = smooth_faces and abs(face.normal.z) < 0.5
    if bevel:
        rounded = shape.modifiers.new("Machined edge", "BEVEL")
        rounded.width = bevel
        rounded.segments = 4
        rounded.harden_normals = True
        normals = shape.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
    if parent:
        local = shape.matrix_world.copy()
        shape.parent = parent
        shape.matrix_basis = local
    return shape


def block(name, at, dimensions, mat, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    bpy.context.object.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish_geometry(name, mat, bevel)


def cylinder(name, parent, at, radius, length, mat, bevel=0.002):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=length, location=at)
    shape = finish_geometry(name, mat, bevel, smooth_faces=True, parent=parent)
    shape.rotation_euler.y = math.pi / 2
    return shape


def bench():
    pad = material("Bench · midnight-blue upholstery", (0.025, 0.070, 0.135), 0.67)
    trim = material("Bench · blue enamel steel", (0.036, 0.160, 0.325), 0.41, 0.1)
    foot = material("Bench · rubber feet", (0.016, 0.029, 0.051), 0.65)
    block("Bench / full-length pad", (0, 0.109, 0.470), (0.323, 1.375, 0.116), pad, 0.034)
    block("Bench / pad support", (0, 0.11, 0.395), (0.195, 1.19, 0.047), trim, 0.009)
    for direction, label in ((1, "head"), (-1, "foot")):
        y = 0.106 + direction * 0.489
        stand = block(f"Bench / {label} support", (0, y, 0.208), (0.088, 0.105, 0.365), trim, 0.010)
        stand.rotation_euler.x = direction * 0.115
        block(f"Bench / {label} crosspiece", (0, y + direction * 0.015, 0.039), (0.475, 0.096, 0.055), trim, 0.011)
        for x in (-0.211, 0.211):
            block(f"Bench / {label} foot cap", (x, y + direction * 0.015, 0.028), (0.083, 0.105, 0.048), foot, 0.009)


def barbell():
    steel = material("Barbell · satin steel", (0.39, 0.48, 0.50), 0.29, 0.68)
    grip = material("Barbell · grip", (0.099, 0.154, 0.163), 0.46, 0.25)
    plate = material("Barbell · midnight-blue plates", (0.026, 0.063, 0.120), 0.42)
    rim = material("Barbell · cobalt ring", (0.053, 0.275, 0.53), 0.45)
    hub = material("Barbell · brushed hub", (0.23, 0.32, 0.32), 0.36, 0.56)
    bar = bpy.data.objects.new("Barbell · motion control", None)
    bpy.context.collection.objects.link(bar)
    bar.empty_display_size = 0.07
    cylinder("Barbell / shaft", bar, (0, 0, 0), 0.014, 1.79, steel)
    for sign, label in ((1, "left"), (-1, "right")):
        cylinder(f"Barbell / {label} grip", bar, (sign * GRIP_X, 0, 0), 0.0155, 0.233, grip, 0.001)
        cylinder(f"Barbell / {label} sleeve", bar, (sign * 0.759, 0, 0), 0.026, 0.286, steel)
        cylinder(f"Barbell / {label} plate", bar, (sign * 0.729, 0, 0), 0.156, 0.059, plate, 0.007)
        cylinder(f"Barbell / {label} sidewall", bar, (sign * 0.763, 0, 0), 0.133, 0.014, rim, 0.004)
        cylinder(f"Barbell / {label} face", bar, (sign * 0.773, 0, 0), 0.118, 0.013, plate, 0.004)
        cylinder(f"Barbell / {label} hub", bar, (sign * 0.792, 0, 0), 0.043, 0.028, hub, 0.004)
        cylinder(f"Barbell / {label} collar", bar, (sign * 0.817, 0, 0), 0.034, 0.023, rim, 0.004)
    return bar


def solve_joint(start, end, first_length, second_length, pole):
    """Solve a two-segment chain, using the pole to choose the plane of flexion."""
    delta = end - start
    distance = delta.length
    if not abs(first_length - second_length) < distance < first_length + second_length:
        raise ValueError(f"The target is outside the limb's reach: {distance:.3f}")
    axis = delta / distance
    side = (pole - axis * pole.dot(axis)).normalized()
    travel = (first_length ** 2 - second_length ** 2 + distance ** 2) / (2 * distance)
    offset = math.sqrt(max(0, first_length ** 2 - travel ** 2))
    return start + travel * axis + offset * side


def basis(direction, transverse):
    aim = direction.normalized()
    across = (transverse - aim * transverse.dot(aim)).normalized()
    return Matrix((aim, across, aim.cross(across))).transposed()


def place_bone(pose, goal, matrices):
    options = {}
    if pose.parent:
        options["parent_matrix"] = matrices.get(pose.parent.name, pose.parent.bone.matrix_local)
        options["parent_matrix_local"] = pose.parent.bone.matrix_local
    pose.matrix_basis = pose.bone.convert_local_to_pose(goal, pose.bone.matrix_local, invert=True, **options)
    matrices[pose.name] = goal


def place_segment(rig, names, start, target, rotation, matrices):
    transform = Matrix.Translation(target - rotation @ start) @ rotation.to_4x4()
    for name in names:
        pose = rig.pose.bones[name]
        place_bone(pose, transform @ pose.bone.matrix_local, matrices)


def hand_rotation(rig, side, sign):
    rest_wrist = rig.data.bones[f"wrist.{side}"].head_local
    index = rig.data.bones[f"finger2-1.{side}"].head_local
    little = rig.data.bones[f"finger5-1.{side}"].head_local
    middle = rig.data.bones[f"finger3-1.{side}"].head_local
    palm = ((index + little + middle) / 3) - rest_wrist
    target = basis(Vector((0, 0.10, 1)), Vector((-sign, 0, 0)))
    return WORLD_TO_BODY.to_3x3() @ target @ basis(palm, index - little).transposed()


def pose_grip(rig, side, sign, hand, wrist, wrist_goal, matrices):
    hand_transform = Matrix.Translation(wrist_goal - hand @ wrist) @ hand.to_4x4()
    fingers = ("metacarpal1", "metacarpal2", "metacarpal3", "metacarpal4")
    for name in fingers:
        pose = rig.pose.bones[f"{name}.{side}"]
        place_bone(pose, hand_transform @ pose.bone.matrix_local, matrices)

    for finger in range(1, 6):
        for segment, angle in enumerate((54, 52, 32) if finger != 1 else (8, 17, 24), 1):
            pose = rig.pose.bones[f"finger{finger}-{segment}.{side}"]
            parent = pose.parent
            goal = matrices[parent.name] @ parent.bone.matrix_local.inverted() @ pose.bone.matrix_local
            axis = WORLD_TO_BODY.to_3x3() @ Vector((1, 0, 0) if finger != 1 else (0.65, -0.58 * sign, -0.32 * sign))
            turn = Matrix.Rotation(math.radians(angle), 4, axis)
            head = goal.translation.copy()
            goal = Matrix.Translation(head) @ turn @ Matrix.Translation(-head) @ goal
            place_bone(pose, goal, matrices)


def pose_legs(rig, joints):
    for sign, side in ((1, "L"), (-1, "R")):
        _, _, _, hip, knee, ankle = joints[side]
        ankle_world = Vector((sign * 0.238, -0.592, ankle.z + 0.0015))
        knee_world = solve_joint(BODY_TO_WORLD @ hip, ankle_world, (knee - hip).length,
                                 (ankle - knee).length, Vector((sign * 0.17, -0.35, 1)))
        knee_goal = WORLD_TO_BODY @ knee_world
        ankle_goal = WORLD_TO_BODY @ ankle_world
        matrices = {}
        thigh = (knee - hip).rotation_difference(knee_goal - hip).to_matrix()
        shin = (ankle - knee).rotation_difference(ankle_goal - knee_goal).to_matrix()
        foot = WORLD_TO_BODY.to_3x3() @ Matrix.Rotation(sign * 0.14, 3, "Z")
        for names, start, target, rotation in (
            (("upperleg01", "upperleg02"), hip, hip, thigh),
            (("lowerleg01", "lowerleg02"), knee, knee_goal, shin),
            (("foot",), ankle, ankle_goal, foot),
        ):
            place_segment(rig, [f"{name}.{side}" for name in names], start, target, rotation, matrices)


def motion(bar, rig, joints, body):
    for pose in rig.pose.bones:
        pose.rotation_mode = "QUATERNION"
    pose_legs(rig, joints)
    neck = rig.data.bones["neck01"].head_local
    place_segment(rig, ("neck01", "neck02", "neck03", "head"), neck, neck, Matrix.Rotation(-0.20, 3, "X"), {})
    hands = {side: hand_rotation(rig, side, sign) for side, sign in (("L", 1), ("R", -1))}
    shoulder, elbow, wrist, *_ = joints["L"]
    shoulder_world = BODY_TO_WORLD @ shoulder
    top_y, bottom_y = shoulder_world.y - 0.071, 0.234
    reach = 0.997 * ((elbow - shoulder).length + (wrist - elbow).length)
    rise = math.sqrt(reach ** 2 - (GRIP_X - shoulder_world.x) ** 2 - (top_y + WRIST_Y - shoulder_world.y) ** 2)
    top_z = shoulder_world.z + rise + WRIST_Z
    skin = BVHTree.FromPolygons([vertex.co for vertex in body.data.vertices],
                                [face.vertices[:] for face in body.data.polygons])
    chest = [skin.ray_cast((x / 100, -1, bottom_y + 1), (0, 1, 0))[0] for x in range(-14, 15, 2)]
    bottom_z = max((BODY_TO_WORLD @ hit).z for hit in chest if hit is not None) + 0.021
    bpy.context.scene.frame_set(1)
    for frame in range(1, FRAME_COUNT + 2):
        lowered = smooth(3, 20, frame) * (1 - smooth(22, 35, frame))
        y = top_y + (bottom_y - top_y) * lowered
        z = top_z + (bottom_z - top_z) * lowered
        bar.location = (0, y, z)
        bar.keyframe_insert("location", frame=frame)
        for sign, side in ((1, "L"), (-1, "R")):
            shoulder, elbow, wrist, *_ = joints[side]
            grip = Vector((sign * GRIP_X, y + WRIST_Y, z - WRIST_Z))
            elbow_world = solve_joint(BODY_TO_WORLD @ shoulder, grip, (elbow - shoulder).length,
                                      (wrist - elbow).length, Vector((sign * 0.38, -0.30, -0.90)))
            elbow_goal, wrist_goal = WORLD_TO_BODY @ elbow_world, WORLD_TO_BODY @ grip
            upper = (elbow - shoulder).rotation_difference(elbow_goal - shoulder).to_matrix()
            hand = hands[side]
            fore = (hand @ (wrist - elbow)).rotation_difference(wrist_goal - elbow_goal).to_matrix() @ hand
            matrices = {}
            for names, start, target, rotation in (
                (("upperarm01", "upperarm02"), shoulder, shoulder, upper),
                (("lowerarm01", "lowerarm02"), elbow, elbow_goal, fore),
                (("wrist",), wrist, wrist_goal, hand),
            ):
                place_segment(rig, [f"{name}.{side}" for name in names], start, target, rotation, matrices)
            pose_grip(rig, side, sign, hand, wrist, wrist_goal, matrices)
            for name in matrices:
                pose = rig.pose.bones[name]
                pose.keyframe_insert("rotation_quaternion", frame=frame, group=name)
                pose.keyframe_insert("location", frame=frame, group=name)
    for obj, name in ((bar, "Bench press / bar path"), (rig, "Bench press / linked grip and elbows")):
        obj.animation_data.action.name = name
        for curve in obj.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"


def light(name, at, target, power, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color = power, size, color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def studio(scene):
    ground = material("Studio · warm limestone", (0.60, 0.548, 0.466), 0.87)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.001))
    finish_geometry("Seamless studio floor", ground, 0)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.53, 0.58, 0.65, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.32
    light("Softbox · key", (1.8, -0.7, 3.6), (0, 0.05, 0.6), 235, 3.6, (1, 0.92, 0.83))
    light("Softbox · fill", (-2.3, -0.95, 2.2), (0, 0, 0.55), 130, 2.9, (0.83, 0.92, 1))
    light("Softbox · shoulder rim", (0.15, 2.6, 2.8), (0, 0.15, 0.65), 190, 2.0, (1, 0.97, 0.89))
    camera_data = bpy.data.cameras.new("Three-quarter · bench")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 2.15
    scene.camera = bpy.data.objects.new(camera_data.name, camera_data)
    bpy.context.collection.objects.link(scene.camera)
    target = Vector((0, 0.015, 0.64))
    scene.camera.location = target + Vector((2.9, -2.65, 1.73))
    scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat("-Z", "Y").to_euler()


def muscle_lines(scene):
    scene.render.use_freestyle = True
    layer = scene.view_layers[0]
    layer.use_freestyle = True
    settings = layer.freestyle_settings
    lines = settings.linesets[0] if settings.linesets else settings.linesets.new("Muscle boundaries")
    lines.name = "Marked muscle boundaries"
    for kind in ("silhouette", "border", "crease", "edge_mark", "contour", "external_contour",
                 "material_boundary", "suggestive_contour", "ridge_valley"):
        setattr(lines, f"select_{kind}", kind == "edge_mark")
    lines.linestyle.name = "Muscle division"
    lines.linestyle.color = (0.115, 0.058, 0.040)
    lines.linestyle.alpha = 0.70
    lines.linestyle.thickness = 0.65


def main(atlas):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.name = "杠铃卧推 · ex_0025"
    scene["exercise_key"] = KEY
    scene["bottom_frame"] = BOTTOM_FRAME
    scene["hold_at_seam"] = [2, 3, FRAME_COUNT - 1, FRAME_COUNT]
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.fps = 15
    scene.render.resolution_x = scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.frame_start, scene.frame_end = 1, FRAME_COUNT
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.timeline_markers.new("Top", frame=1)
    scene.timeline_markers.new("Chest", frame=BOTTOM_FRAME)
    scene.timeline_markers.new("Top / loop", frame=FRAME_COUNT + 1)
    body, rig, joints = make_mannequin()
    bake_normals(body, joints, atlas)
    apply_weights(catalog_weights(KEY))
    rig.matrix_world = BODY_TO_WORLD
    bench()
    motion(barbell(), rig, joints, body)
    studio(scene)
    muscle_lines(scene)
    scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
    attribution = bpy.data.texts.new("Third-party attribution")
    attribution.write((HERE / "THIRD_PARTY.md").read_text(encoding="utf-8"))
    attribution.use_fake_user = True
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / f"{KEY}.blend"), compress=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(args) != 1 or not Path(args[0]).is_file():
        raise SystemExit("Pass the Z-Anatomy Startup.blend path after --")
    main(Path(args[0]).resolve())
