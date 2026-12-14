"""Axillary skin correction for the arm at rest against the side."""

import numpy as np
from mathutils import Vector


def arm_rest(self, body, pose, delta):
    """Use the humeral skin weights as a continuous crease mask."""
    import bpy
    from corrective import ramp

    graph = bpy.context.evaluated_depsgraph_get()
    verts = body.data.vertices
    co = np.empty((len(verts), 3), np.float32)
    body.evaluated_get(graph).data.vertices.foreach_get("co", co.ravel())
    if not hasattr(self, "arm_influence"):
        groups = {
            g.index
            for g in body.vertex_groups
            if g.name.startswith(("upperarm", "lowerarm", "wrist"))
            and g.name.endswith(".L")
        }
        self.arm_influence = np.array(
            [sum(g.weight for g in v.groups if g.group in groups) for v in verts]
        )
    m = np.array(body.matrix_world)
    sh = np.array(pose.bone_world_head("upperarm01.L"))
    x, y, z = (co @ m[:3, :3].T + m[:3, 3] - sh).T
    area = (
        ramp(0.006, 0.049, -z)
        * ramp(0.194, 0.133, -z)
        * ramp(-0.135, -0.094, y)
        * ramp(0.161, 0.080, y)
        * ramp(-0.193, -0.118, x)
    )
    side = np.tanh((self.arm_influence - 0.432) * 6.5)
    plane = -0.025 + 0.128 * z
    amount = side * area * np.clip(0.009 - side * (x - plane), 0, 0.055)
    direction = body.matrix_world.inverted().to_3x3() @ Vector((1, 0, 0))
    body.crazyspace_eval(graph, bpy.context.scene)
    try:
        for i in np.flatnonzero(abs(amount) > 0.00001):
            delta[i] += body.crazyspace_displacement_to_original(
                vertex_index=int(i), displacement=direction * float(amount[i])
            )
    finally:
        body.crazyspace_eval_clear()
