"""Strapped ankle actions. The cuff follows the evaluated shin frame."""

from math import cos, degrees, pi, radians, sin

import numpy as np
from batch_templates import bent_leg, unit
from mathutils import Matrix, Vector
from pulley_body import PulleyBody
from qa_check import geometry, segmentation, signed
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Cuff(PulleyBody):
    def config(self):
        self.hands = ()
        self.fixed["L"] = False
        self.foot_floor["L"] = None

    def frame(self):
        a = self.joint("foot", "L")
        z = (self.joint("lowerleg01", "L") - a).normalized()
        x = unit(0, 1, 0).cross(z).normalized()
        return a + z * 0.069, Matrix((x, z.cross(x), z)).transposed()

    def construct(self):
        root = self.pf.empty("Ankle strap")
        root.rotation_mode = "QUATERNION"
        self.sleeve = root
        self.pieces = []
        facing = self.clasp()
        self.angles = [facing + 2 * pi * i / 16 for i in range(16)]
        self.directions = np.array([(cos(a), sin(a), 0.0) for a in self.angles])
        self.fit_cache = {}
        for i, a in enumerate(self.angles):
            self.pieces.append(
                self.pf.box(
                    "Ankle band",
                    (0.012, 0.028, 0.058),
                    (0, 0, 0),
                    (0, 0, degrees(a)),
                    mat="rubber",
                    bevel=0.003,
                    parent=root,
                )
            )
            if i == 0:
                self.ring = self.pf.box(
                    "D ring",
                    (0.021, 0.035, 0.029),
                    (0, 0, 0),
                    (0, 0, degrees(a)),
                    mat="steel",
                    parent=root,
                )
                eye = self.pf.empty("Ankle eye", (0.009, 0, 0), parent=self.ring)
        self.connect("L", eye)
        self.rests()

    def fit(self, u, center, turn):
        # Follow the cross section of the actual skinned shin, including ankle flexion.
        # Each padded face supports its tangent patch. The ring and cable eye move
        # with the outermost fastening rather than being attached to the leg joint.
        # PulleyBody first samples 11 poses before animation curves exist.
        # Interpolate these samples while binding. The bake temporarily hides
        # subdivision and the helper mask so it cannot measure the rendered skin.
        if len(self.fit_cache) == 11:
            i = min(9, max(0, int(u * 10)))
            frac = u * 10 - i
            return (1 - frac) * self.fit_cache[i] + frac * self.fit_cache[i + 1]
        key = round(u * 10)
        if key not in self.fit_cache:
            sub = self.body.modifiers["Subdivision"]
            previous, sub.levels = sub.levels, sub.render_levels
            try:
                mesh, pts = geometry(self.body)
                groups, _ = segmentation(self.body, mesh)
                near = np.concatenate([groups["leg.L"], groups["foot.L"]])
                q = (pts[near] - np.array(center)) @ np.array(turn)
                band = q[
                    (np.abs(q[:, 2]) < 0.029)
                    & (np.linalg.norm(q[:, :2], axis=1) < 0.11)
                ]
                h = np.max(band @ self.directions.T, axis=0)
                # Centre each pad between its two neighbours' tangent planes.
                shift = (np.roll(h, -1) - np.roll(h, 1)) / (2 * sin(2 * pi / len(h)))
                t = np.column_stack(
                    (
                        -self.directions[:, 1],
                        self.directions[:, 0],
                        self.directions[:, 2],
                    )
                )
                self.fit_cache[key] = (
                    self.directions * (h[:, None] + 0.0065) + t * shift[:, None]
                )
            finally:
                sub.levels = previous
        return self.fit_cache[key]

    def locate(self, u, paths):
        center, turn = self.frame()
        coords = self.fit(u, center, turn)
        self.sleeve.location = center
        self.sleeve.rotation_quaternion = turn.to_quaternion()
        for piece, pos in zip(self.pieces, coords, strict=True):
            piece.location = pos
        self.ring.location = coords[0] + self.directions[0] * 0.014
        return [self.sleeve, self.ring, *self.pieces]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        skin = np.concatenate([p[ids["leg.L"]], p[ids["foot.L"]]])
        low = skin[
            np.linalg.norm(skin - np.array(self.sleeve.location), axis=1) < 0.115
        ]
        contact["ankle strap"] = (
            abs(min(float(signed(low, o).min()) for o in self.pieces)) * 1000
        )
        for a, b in [("leg.L", "leg.R"), ("foot.L", "leg.R"), ("foot.L", "foot.R")]:
            pen[a + " / " + b] = patches[a].overlap(patches[b]) * 1000


class StandingHip(Cuff):
    def config(self):
        super().config()
        self.inward = self.params["lower_variant"] == "adduction"
        self.front = "cable_in_front" in self.params.get("modifiers", [])
        self.mast = 1 if self.inward else -1
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.ankles["R"] = Vector((-0.126 if self.inward else -0.163, -0.024, 0.067))

    def clasp(self):
        return 0 if self.inward else pi + 0.13 if self.front else pi - 0.14

    def outlet(self, side):
        return (
            self.mast * 0.692,
            -0.304 if self.front or self.inward else 0.192,
            0.157,
        ), (self.mast, 0, 0)

    def rests(self):
        self.hold = "L" if self.inward else "R"
        pos = self.runs["L"].anchor
        self.post_grip(
            self.hold,
            (self.mast * 0.514 if self.inward else self.mast * 0.561, -0.155, 1.109),
            (self.mast * 0.824, pos.y + (0.174 if pos.y < 0 else -0.174)),
        )

    def free_arm(self, u):
        self.brace_post()
        if self.inward:
            self.loose("R", -1, "hips")
        else:
            self.loose("L", 1, "hips")

    def place(self, u):
        self.p.set_pelvis(
            (
                -0.073 if self.inward else -0.044,
                0.011,
                0.853 if self.front or self.inward else 0.870,
            )
        )
        angle = radians(32 - 48 * u if self.inward else 2 + 38 * u)
        direction = unit(
            sin(angle),
            -0.281 - 0.232 * u if self.inward else -0.224 if self.front else 0.079,
            -cos(angle),
        )
        length = (self.p.upper_leg_len + self.p.lower_leg_len) * (
            0.988 if self.front or self.inward else 0.992
        )
        self.ankles["L"] = self.joint("upperleg01", "L") + direction * length
        self.ankle_targets = self.ankles
        for side, s in SIDES:
            lead = side == "L" and not self.front and not self.inward
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit((0.494 if self.inward else 0.094) * s, -1, 0),
                10 * u if lead else 0,
                -0.253 * u if lead else 0.046,
            )
        update()

    def camera(self, scene):
        frame_camera(
            scene,
            (1.836 if self.inward else 2.149, -5.796 if self.inward else 5.882, 1.496),
            (0.282 if self.inward else -0.197, -0.049, 0.881),
            4.605,
            68,
        )


class Kick(Cuff):
    def config(self):
        super().config()
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        self.bench = self.params.get("support") == "bench_knee"
        if self.bench:
            self.foot_floor["R"] = None
            self.open_palm = True
            from freebody import spread_hand

            for side, s in SIDES:
                spread_hand(self.p, side, s)
            self.deck = 0.449
            self.level = 0.944
            self.toe = 0.531
            for _ in range(3):
                self.place(0.0)
                self.level += (
                    self.deck + 0.0008 - float(patch(self, "leg.R")[:, 2].min())
                )
                self.toe += (
                    self.deck + 0.0009 - float(patch(self, "foot.R")[:, 2].min())
                )
        else:
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 23, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 39)
            self.ankles["R"] = Vector((-0.134, -0.057, 0.067))

    def frame(self):
        a = self.joint("foot", "L")
        z = (self.joint("lowerleg01", "L") - a).normalized()
        y = z.cross(unit(1, 0, 0)).normalized()
        return a + z * 0.069, Matrix((y.cross(z), y, z)).transposed()

    def clasp(self):
        return -0.867 if self.bench else -1.572

    def outlet(self, side):
        if self.bench:
            return (0.519, -1.052, 0.118), (0, -1, 0)
        return (0.14, -0.868, 0.144), (0, -1, 0)

    def rests(self):
        if self.bench:
            self.seat = self.pf.pad(
                "Support bench",
                (0.411, 1.186, 0.064),
                (-0.021, -0.109, self.deck - 0.032),
            )
            for y in (-0.579, 0.309):
                self.pf.box("Bench leg", (0.071, 0.084, 0.4), (0, y, 0.213))
                self.pf.box("Cross foot", (0.47, 0.094, 0.041), (0, y, 0.022))
            for reg in ("leg.R", "hand.L", "hand.R", "foot.R"):
                self.extra_contacts["deck / " + reg] = (reg, self.seat)
        else:
            self.posts = []
            for side, s in SIDES:
                self.post_grip(
                    side,
                    (s * 0.221, -0.678, 1.093),
                    (0.14 + s * 0.159, -0.965),
                    upright=True,
                )
                self.posts.append(self.brace)

    def place(self, u):
        if self.bench:
            self.p.set_pelvis((0, 0.016, self.level), pitch_deg=79)
            self.p.set_spine(head_pitch_deg=-11)
            hip = self.joint("upperleg01", "R")
            start = hip.z - self.p.upper_leg_len
            self.ankles["R"] = Vector(
                (
                    hip.x,
                    hip.y + (self.p.lower_leg_len**2 - (self.toe - start) ** 2) ** 0.5,
                    self.toe,
                )
            )
            bent_leg(self.p, "R", self.ankles["R"], unit(0, 0, -1), 178, 0.046)
        else:
            self.p.set_pelvis((-0.031, 0.018, 0.885), pitch_deg=22)
            self.p.set_spine(head_pitch_deg=-16)
            bent_leg(self.p, "R", self.ankles["R"], unit(-0.14, -1, 0), 0, 0.104)
        theta = radians(12 + 80 * u if self.bench else -3 + 53 * u)
        vec = unit(0.322 if self.bench else 0.097, sin(theta), -cos(theta))
        self.ankles["L"] = self.joint("upperleg01", "L") + vec * (
            self.p.upper_leg_len + self.p.lower_leg_len
        ) * (0.989 if self.bench else 0.987)
        bent_leg(
            self.p,
            "L",
            self.ankles["L"],
            unit(0.01, -cos(theta), -sin(theta)),
            8 + 83 * u if self.bench else 43 * u * u,
            0.021,
        )
        self.ankle_targets = self.ankles

    def free_arm(self, u):
        if self.bench:
            from freebody import flat_frame

            for side, s in SIDES:
                m = flat_frame(s, 2)
                self.palm(
                    side,
                    Vector((s * 0.169, -0.428, self.deck + 0.0274)),
                    unit(s * 0.82, 1, 0),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )
        else:
            for p in self.posts:
                self.brace = p
                self.brace_post()

    def camera(self, scene):
        if self.bench:
            frame_camera(scene, (5.426, 2.571, 2.026), (0.157, -0.307, 0.85), 6.222, 70)
        else:
            frame_camera(scene, (5.357, 3.637, 1.618), (0, -0.33, 0.841), 5.115, 68)
