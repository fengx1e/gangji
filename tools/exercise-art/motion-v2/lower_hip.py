"""Hip thrust with a pivoting thoracic rest and either belt or padded lap arm."""

from itertools import pairwise
from math import radians

import numpy as np
from batch_templates import bent_leg, unit
from freebody import rot
from lower_station import Lower, tangent_z
from mathutils import Vector
from rigging import SIDES
from studio import update


class Thrust(Lower):
    def init_pose(self):
        self.belt = "pin_plate" in self.params.get("modifiers", [])
        self.eye = (5, -2.9, 0.62) if self.belt else (5, -1.82, 0.461)
        self.fixed = dict.fromkeys(self.fixed, True)
        self.pivot = Vector((0, 0.403, 0.62))
        self.ankles = {side: Vector((s * 0.145, -0.42, 0.235)) for side, s in SIDES}
        plate = self.gear.platform(0.168, -0.507, (0.54, 0.393))
        for side, s in SIDES:
            self.extra_contacts["footplate." + side] = ("foot." + side, plate)
        self.place(0)
        pts = self.skin("trunk")
        relative = (pts - np.array(self.pivot)) @ np.array(self.basis)
        band = relative[(abs(relative[:, 0]) < 0.129) & (abs(relative[:, 2]) < 0.145)]
        y = float(band[:, 1].max()) + 0.0356
        self.cradle = self.pf.empty("Thoracic pivot", self.pivot)
        self.cradle.rotation_mode = "QUATERNION"
        self.chest_pad = self.pf.pad(
            "Thoracic pad", (0.257, 0.071, 0.288), (0, y, 0), parent=self.cradle
        )
        pf = self.pf
        for s in [-1, 1]:
            center = Vector((s * 0.108, 0.257, 0))
            pf.place_frame_bar(
                "Seat runner",
                (s * 0.108, y + 0.03, 0),
                center,
                0.026,
                parent=self.cradle,
            )
            # Short circular guideways allow a virtual pivot inside the torso.
            path = [self.pivot + rot(a) @ center for a in range(-98, -20, 6)]
            for a, b in pairwise(path):
                pf.place_frame_bar("Curved seat track", a, b, 0.021)
            post = path[len(path) // 2]
            pf.box("Rear post", (0.055, 0.069, post.z), (post.x, post.y, post.z * 0.5))
            pf.box("Chassis", (0.058, 1.285, 0.061), (s * 0.317, -0.007, 0.031))
        pf.box("Rear crossrail", (0.699, 0.062, 0.044), (0, post.y, 0.022))
        pf.box("Base tie", (0.699, 0.064, 0.042), (0, -0.552, 0.021))
        self.radius = 0.036 if self.belt else 0.068

    def place(self, u):
        self.basis = rot(-36 - 54 * u)
        self.p.set_pelvis(
            self.pivot - self.basis @ Vector((0, 0, 0.408)), pitch_deg=-36 - 54 * u
        )
        self.p.set_spine(head_pitch_deg=11)
        for side, s in SIDES:
            bent_leg(self.p, side, self.ankles[side], unit(s * 0.08, -0.12, 1), 0)
        if hasattr(self, "cradle"):
            self.cradle.rotation_quaternion = self.basis.to_quaternion()
        update()

    def lap_surface(self):
        p = self.skin("trunk", "leg.L", "leg.R")
        return p[abs(p[:, 0]) < 0.213]

    def construct(self):
        y = 0.011
        z = tangent_z(self.lap_surface(), y, self.radius)
        pivot = Vector((-0.537, 0.638, 0.667))
        local = Vector((0, y, z)) - pivot
        turns = [0]
        times = np.linspace(0, 1, 13)
        for u in times[1:]:
            self.place(float(u))
            p = self.lap_surface()
            lo, hi = -42.0, 7.0
            for _ in range(16):
                angle = (lo + hi) * 0.5
                c = pivot + rot(angle) @ local
                if c.z > tangent_z(p, c.y, self.radius):
                    lo = angle
                else:
                    hi = angle
            turns.append(radians(angle))
        self.travel_curve = times, np.array(turns) / turns[-1]
        self.place(0)
        r = self.drive(pivot, turns[-1], 0.614)
        self.pad = self.roller(
            r,
            (0, y, z),
            0.431,
            self.radius,
            "Lap belt" if self.belt else "Hip pad",
            False,
        )
        for side, s in SIDES:
            base = Vector((s * 0.498, pivot.y, pivot.z)) - pivot
            arm = Vector((s * 0.498, y, z)) - pivot
            self.link(r, base, arm, 0.026)
            grip_end = self.handle(r, side, s, (s * 0.298, y, z))
            self.link(r, arm, grip_end, 0.015, "steel")
            self.pf.box(
                "Lap frame", (0.071, 0.092, 0.667), (s * 0.498, pivot.y, 0.3335)
            )
            self.pf.box("Lap base", (0.078, 0.531, 0.052), (s * 0.498, 0.483, 0.026))
            self.pf.cyl(
                "Side bearing", 0.03, 0.112, (s * 0.498, pivot.y, pivot.z), (0, 90, 0)
            )
        if self.belt:
            self.pf.box(
                "Woven lap strap",
                (0.405, 0.066, 0.022),
                local + Vector((0, 0, 0.021)),
                mat="rubber",
                parent=r.root,
            )
            self.pf.box(
                "Quick buckle",
                (0.069, 0.063, 0.022),
                local + Vector((0, 0, 0.039)),
                mat="steel",
                parent=r.root,
            )
            self.pf.box(
                "Belt clasp",
                (0.046, 0.037, 0.018),
                local + Vector((0, 0, 0.05)),
                mat="accent",
                parent=r.root,
            )

    def path(self, side, s, u):
        from rigging import palm_rotation

        axis = unit(s, 0, 0)
        turn = palm_rotation(self.rig, side, axis, unit(0, -1, -0.38), s)
        return None, axis, turn, unit(0.98 * s, 0.18, 0.37)

    def locate(self, u, paths):
        return [self.cradle, *super().locate(u, paths)]

    def measure(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        super().measure(u, p, ids, patches, pen, contact)
        pts = p[np.concatenate([ids[k] for k in ("leg.L", "leg.R", "trunk")])]
        contact["hip load"] = 1000 * abs(float(signed(pts, self.pad).min()))
        off = self.pad.matrix_world.translation.y - self.joint("upperleg01", "L").y
        contact["hip crease"] = 1000 * max(0.0, off - 0.048, -0.123 - off)
