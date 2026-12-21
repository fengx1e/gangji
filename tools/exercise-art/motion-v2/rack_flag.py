"""Two fixed rungs. Shoulder centre is the intersection of two reach spheres."""

from math import cos, radians, sin, sqrt

from assemblies import RADIUS
from bar_power import window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import frame_camera, update


class Flag(Rack):
    def configure(self):
        pf = self.pf
        self.mid = 0.821
        for y in (-0.419, 0.419):
            pf.box("Stall bar upright", (0.063, 0.069, 1.898), (0, y, 0.949))
            pf.box("Stabilizer", (0.948, 0.089, 0.067), (0.194, y, 0.0335))
            pf.place_frame_bar(
                "Support", (0.317, y, 0.053), (0, y, 0.464), 0.018, "frame_mid"
            )
        for k in (-3, -2, -1, 0, 1, 2, 3):
            z = self.mid + k * 0.234
            rail = pf.cyl("Stall bar", RADIUS, 0.872, (0, 0, z), (90, 0, 0))
            if abs(k) == 2:
                s = k // 2
                self.anchor(
                    "L" if s > 0 else "R",
                    (0, 0, z),
                    rail,
                    unit(0, -1, 0),
                    unit(-1, 0, s * 0.67),
                )
        self.balanced = tuple(window(i, 0, 24, 61, 89) for i in range(90))
        self.poses = (1, 13, 33)
        self.correction_times = (0.77, 0.824, 0.872, 0.921, 0.96, 0.985)
        self.skin_patches = ("foot.L", "foot.R", "leg.L", "leg.R")

    def place(self, u):
        roll = -48 - 42 * u
        self.trunk(0, -3, 0, roll=roll)
        self.p.set_clavicle("L", 20 - 20 * u, -2)
        center = self.shoulders()
        y = 0.027
        radii = []
        reference = []
        for side, s in SIDES:
            end = self.wrist(side) - self.joint("upperarm01", side) + center
            radii.append(0.4838**2 - (y - end.y) ** 2)
            end.y = y
            reference.append(end)
        a, b = reference
        delta = a - b
        length = delta.length
        normal = unit(delta.z, 0, -delta.x)
        t = (radii[1] - radii[0] + length * length) / (2 * length)
        pos = b + t * delta.normalized() + normal * sqrt(max(0, radii[1] - t * t))
        self.align(*pos)
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            angle = radians(12 + 78 * u)
            direct = Vector((sin(angle), 0, -cos(angle)))
            v = Vector((cos(angle), 0, sin(angle))) * s * (0.087 - 0.15 * u * u * u)
            length = min(
                0.809,
                sqrt(
                    max(
                        0.01,
                        ((hip.z - 0.067 + v.z - 0.164 * u) / max(0.01, cos(angle))) ** 2
                        + v.length_squared,
                    )
                ),
            )
            ankle = (
                hip + direct * sqrt(max(0.01, length * length - v.length_squared)) + v
            )
            self.ankle_targets[side] = ankle
            bent_leg(
                self.p,
                side,
                ankle,
                unit(
                    0.392 * s * (1 - u),
                    -1,
                    0.297 * s * u * (1 - u) + 0.104 * s * u - 0.532 * s * u**4,
                ),
                19 * u,
                0.038,
            )
            key = "foot." + side
            inv = self.rig.matrix_world.inverted()
            basis = rot(-90 * u, "Y") @ rot(65 * u)
            mat = (
                inv.to_3x3() @ basis @ self.p.bones[key].matrix_local.to_3x3()
            ).to_4x4()
            mat.translation = inv @ ankle
            self.p.pose[key].matrix = mat
            update()

    def arms(self, u):
        for side, s in SIDES:
            self.reach(side, unit(0.205, 0.876, s * 0.137))
        update()

    def correct_fold(self, body, pose, u, delta):
        super().correct_fold(body, pose, u, delta)
        if u < 0.67:
            return
        # Compression on the medial side of each thigh as the feet meet.
        # Work on connected skin in the local plane of the leg pair.
        import bpy
        import numpy as np
        from corrective import ramp

        graph = bpy.context.evaluated_depsgraph_get()
        verts = body.data.vertices
        if not hasattr(self, "inner"):
            weights = {
                g.index: (1 if g.name.endswith(".L") else -1)
                for g in body.vertex_groups
                if g.name.startswith(("upperleg", "lowerleg"))
                and g.name.endswith((".L", ".R"))
            }
            self.inner = np.array(
                [
                    sum(weights.get(w.group, 0) * w.weight for w in v.groups)
                    for v in verts
                ]
            )
        co = np.empty((len(verts), 3), np.float32)
        body.evaluated_get(graph).data.vertices.foreach_get("co", co.ravel())
        m = np.array(body.matrix_world)
        hips = (self.joint("upperleg01", "L") + self.joint("upperleg01", "R")) * 0.5
        relative = co @ m[:3, :3].T + m[:3, 3] - np.array(hips)
        angle = radians(12 + 78 * u)
        normal = Vector((cos(angle), 0, sin(angle)))
        along = relative @ np.array([sin(angle), 0, -cos(angle)])
        depth = relative @ np.array(normal)
        sign = np.sign(self.inner)
        mask = (
            ramp(0.024, 0.054, along)
            * ramp(0.66, 0.59, along)
            * ramp(0.08, 0.41, abs(self.inner))
        )
        offset = mask * sign * np.clip(0.0026 - sign * depth, 0, 0.043)
        direction = body.matrix_world.inverted().to_3x3() @ normal
        body.crazyspace_eval(graph, bpy.context.scene)
        try:
            for i in np.flatnonzero(abs(offset) > 0.000001):
                delta[i] += body.crazyspace_displacement_to_original(
                    vertex_index=int(i), displacement=direction * float(offset[i])
                )
        finally:
            body.crazyspace_eval_clear()

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for part in ("leg", "foot"):
            pen[part + "s"] = 1000 * patches[part + ".L"].overlap(patches[part + ".R"])
        for side, s in SIDES:
            if u < 0.00001:
                contact["floor / foot." + side] = 1000 * abs(
                    p[ids["foot." + side], 2].min()
                )
        if u > 0.99999:
            for part in ("foot", "leg"):
                a, b = patches[part + ".L"].xyz, patches[part + ".R"].xyz
                if part == "leg":
                    point = self.joint("lowerleg01", "L")
                    a = a[abs(a[:, 0] - point.x) < 0.173]
                    b = b[abs(b[:, 0] - point.x) < 0.173]
                contact[part + " closure"] = 1000 * abs(a[:, 2].min() - b[:, 2].max())
            for part in ("upperleg01", "foot"):
                mid = (self.joint(part, "L") + self.joint(part, "R")) * 0.5
                contact["level / " + part] = 1000 * abs(mid.z - self.shoulders().z)

    def camera(self, scene):
        frame_camera(scene, (1.72, -6.46, 1.117), (0.761, 0, 0.925), 4.77, 69)
