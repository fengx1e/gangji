"""Pose-space elbow crease correction. Only the motion copy receives these keys."""

import bpy
import numpy as np
from mathutils import Vector


def bend_space(joints):
    shoulder, elbow, wrist = np.array(joints)
    arm = shoulder - elbow
    fore = wrist - elbow
    arm /= np.linalg.norm(arm)
    fore /= np.linalg.norm(fore)
    bisector = arm + fore
    bisector /= np.linalg.norm(bisector)
    across = fore - arm
    across /= np.linalg.norm(across)
    return elbow, np.stack([bisector, across, np.cross(bisector, across)])


def ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def elbow_delta(body, poser):
    # Compare the signed distance to the fold plane before and after skinning.
    # A point from one side of the elbow must not fold past the opposite side.
    graph = bpy.context.evaluated_depsgraph_get()
    raw = np.empty((len(body.data.vertices), 3), np.float32)
    posed = np.empty_like(raw)
    body.data.vertices.foreach_get("co", raw.ravel())
    body.evaluated_get(graph).data.vertices.foreach_get("co", posed.ravel())
    correction = np.zeros_like(raw)
    body.crazyspace_eval(graph, bpy.context.scene)
    try:
        for side in ("L", "R"):
            names = [prefix + "." + side for prefix in ("upperarm01", "lowerarm01", "wrist")]
            ref, rest_basis = bend_space([poser.bones[n].head_local for n in names])
            cur, basis = bend_space([poser.pose[n].head for n in names])
            x0, t, z0 = ((raw - ref) @ rest_basis.T).T
            _x, y, z = ((posed - cur) @ basis.T).T
            envelope = ramp(0.005, 0.033, x0) * ramp(0.205, 0.147, abs(t)) * ramp(0.085, 0.046, abs(z0))
            # Smooth compression on the inner fold with a small lateral spread.
            sign = np.sign(t)
            gap = 0.0028 * np.tanh(abs(t) / 0.011) + 0.017 * abs(t)
            depth = gap - y * sign
            push = 0.5 * (depth + np.sqrt(depth * depth + 0.000004)) * envelope
            delta = np.stack([-0.18 * push, sign * push, 0.18 * push * np.tanh(z / 0.023)], axis=1) @ basis
            for i in np.flatnonzero(push > 1e-5):
                correction[i] = body.crazyspace_displacement_to_original(
                    vertex_index=int(i), displacement=Vector(delta[i])
                )
    finally:
        body.crazyspace_eval_clear()
    return correction


def add_elbow_keys(body, control, shapes, drive):
    basis = body.shape_key_add(name="Basis", from_mix=False)
    co = np.empty((len(basis.data), 3), np.float32)
    basis.data.foreach_get("co", co.ravel())
    for u, delta in shapes.items():
        key = body.shape_key_add(name=f"Elbow relief {u:.3f}", from_mix=False)
        key.data.foreach_set("co", (co + delta).ravel())
        drive(key, "value", None, control, table=[(0.0, 0.0)] + [(k, float(k == u)) for k in shapes])
