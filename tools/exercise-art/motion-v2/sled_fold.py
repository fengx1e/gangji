"""Separate the moving thigh from the abdomen on the continuous V3 mesh."""

import numpy as np
from corrective import ramp
from mathutils import Vector
from rigging import SIDES


def hip_crease(owner, body, pose, delta):
    import bpy

    graph = bpy.context.evaluated_depsgraph_get()
    verts = body.data.vertices
    if not hasattr(owner, "hip_weights"):
        groups = {g.index for g in body.vertex_groups if g.name.startswith("upperleg")}
        owner.hip_weights = np.array(
            [sum(g.weight for g in v.groups if g.group in groups) for v in verts]
        )
        surface = {
            g.index
            for g in body.vertex_groups
            if g.name.startswith(("upperleg", "pelvis", "root", "spine"))
        }
        owner.lower_skin = ramp(
            0.08,
            0.68,
            np.array(
                [sum(g.weight for g in v.groups if g.group in surface) for v in verts]
            ),
        )
        raw = np.empty((len(verts), 3), np.float32)
        verts.foreach_get("co", raw.ravel())
        owner.side_blend = ramp(-0.038, 0.038, raw[:, 0])
    inv = pose.rig.matrix_world.inverted() @ body.matrix_world
    basis = np.array(inv.to_3x3())
    posed = np.empty((len(verts), 3), np.float32)
    body.evaluated_get(graph).data.vertices.foreach_get("co", posed.ravel())
    posed = posed @ basis.T + np.array(inv.translation)
    push = np.zeros_like(posed)
    for side, s in SIDES:
        h = pose.pose["upperleg01." + side].head
        thigh = (pose.pose["lowerleg01." + side].head - h).normalized()
        back = Vector((0, 0, 1))
        bisect = (thigh + back).normalized()
        normal = (thigh - back).normalized()
        offset = posed - np.array(h)
        span = offset @ np.array(bisect)
        depth = offset @ np.array(normal)
        across = offset @ np.array(bisect.cross(normal))
        influence = owner.side_blend if s == 1 else 1 - owner.side_blend
        fold = (
            ramp(-0.85, -0.27, thigh.z)
            * ramp(0.028, 0.076, span)
            * ramp(0.352, 0.272, span)
            * ramp(0.165, 0.111, abs(across))
            * ramp(0.179, 0.104, abs(depth))
        )
        which = np.tanh((owner.hip_weights - 0.5) * 7.0)
        gap = 0.006 + 0.026 * span
        amount = (
            which
            * np.clip(gap - depth * which, 0, 0.082)
            * fold
            * influence
            * owner.lower_skin
        )
        push += np.outer(amount, np.array(normal))
    local = push @ np.linalg.inv(basis).T
    body.crazyspace_eval(graph, bpy.context.scene)
    try:
        for i in np.flatnonzero(np.linalg.norm(local, axis=1) > 1e-5):
            delta[i] += body.crazyspace_displacement_to_original(
                vertex_index=int(i), displacement=Vector(local[i])
            )
    finally:
        body.crazyspace_eval_clear()
