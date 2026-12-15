"""Suspended hip flexion, with elbow supports, overhead or parallel bars."""

from assemblies import RADIUS
from bar_power import window
from batch_templates import unit
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import frame_camera, update
from variants import patch


class Elevation(Rack):
    def configure(self):
        p = self.params
        self.knees = p.get("leg_shape") == "bent_knee"
        self.chair = p.get("support") == "elbow_pad"
        self.hanging = p["body_setup"] == "hanging"
        self.ell = p.get("core_variant") == "l_sit"
        self.touch = p.get("target") == "bar"
        self.pike = p.get("core_variant") == "pike" or self.touch
        self.high = self.hanging and not (self.pike or self.ell or self.knees)
        if self.ell or any("停1秒" in text for text in self.ex.steps):
            self.balanced = tuple(
                window(i, 0, 26 if not self.ell else 20, 56 if not self.ell else 69, 89)
                for i in range(90)
            )
            self.poses = (1, 14 if not self.ell else 11, 37)
        if self.hanging:
            self.gap = 0.967
            self.compact = True
        if self.pike or self.high or self.suspended:
            self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")
        if self.chair:
            self.captain()
        elif self.hanging:
            self.overhead()
        else:
            self.dip_frame()
            if self.suspended:
                self.dumbbell()

    def dumbbell(self):
        self.load = self.pf.empty("Foot dumbbell")
        self.load.rotation_mode = "QUATERNION"
        shaft = self.pf.cyl("Shaft", RADIUS, 0.156, parent=self.load)
        for side, s in SIDES:
            self.extra_contacts["instep / shaft." + side] = ("foot." + side, shaft)
            self.pf.cyl(
                "End weight",
                0.069,
                0.06,
                (0, 0, s * 0.102),
                segs=10,
                mat="plate",
                parent=self.load,
            )
            self.pf.cyl(
                "End cap",
                0.031,
                0.006,
                (0, 0, s * 0.132),
                mat="steel",
                parent=self.load,
            )

    def sample(self, u):
        items = super().sample(u)
        if self.suspended:
            from freebody import rot

            frame = rot(7 - 89 * u)
            self.load.location = (
                self.ankle_targets["L"] + self.ankle_targets["R"]
            ) * 0.5 + frame @ Vector((0, -0.091, -0.007))
            self.load.rotation_quaternion = frame.to_quaternion()
            items.append(self.load)
            update()
        return items

    def support(self, u):
        self.trunk(-1 - 8 * u * u, -11, 4, 10 * u * u, 6)
        y = -0.024 + 0.067 * u
        self.align(0, y, self.height_for(0, y, reach=0.484, below=False))

    def captain(self):
        pf = self.pf
        for side, s in SIDES:
            point = (s * 0.261, -0.321, 1.227)
            rail = pf.cyl(
                "Vertical grip", RADIUS, 0.232, (point[0], point[1], point[2] - 0.044)
            )
            self.anchor(side, point, rail, unit(0, 0, -1), unit(0, -1, 0.026))
        self.place(0.0)
        self.arms(0.0)
        f = patch(self, "fore.L")
        top = float(f[:, 2].min()) + 0.001
        back = patch(self, "trunk")
        mid = back[
            (back[:, 2] > 1.184) & (back[:, 2] < 1.449) & (abs(back[:, 0]) < 0.136)
        ]
        pos = float(mid[:, 1].max()) - 0.001
        self.backrest = pf.box(
            "Back pad",
            (0.258, 0.065, 0.251),
            (0, pos + 0.0325, 1.316),
            mat="pad",
            bevel=0.015,
        )
        self.extra_contacts["shoulder blades / pad"] = ("trunk", self.backrest)
        pf.box("Crossmember", (0.579, 0.059, 0.127), (0, pos + 0.091, 1.318))
        pf.box("Base tie", (0.562, 0.058, 0.058), (0, pos + 0.091, 0.034))
        for side, s in SIDES:
            x = s * 0.261
            pf.box("Floor beam", (0.079, 0.956, 0.064), (x, -0.047, 0.032))
            pf.box("Post", (0.065, 0.068, 1.325), (x, pos + 0.091, 0.712))
            pf.box("Forearm rail", (0.06, 0.591, 0.052), (x, -0.059, top - 0.062))
            pf.box("Step", (0.136, 0.228, 0.047), (x, -0.07, 0.252), mat="rubber")
            pf.box("Step beam", (0.052, 0.361, 0.047), (x, 0.035, 0.21))
            pad = pf.box(
                "Forearm pad",
                (0.143, 0.282, 0.061),
                (x, -0.075, top - 0.03),
                mat="pad",
                bevel=0.011,
            )
            self.extra_contacts["forearm / pad." + side] = ("fore." + side, pad)
        update()

    def place(self, u):
        if self.chair:
            self.trunk(-11 * u * u, -7, 4, 13 * u * u, 7)
            self.align(0, 0.012, 1.452)
        elif self.hanging:
            pitch = (
                -29
                if self.touch
                else -48
                if self.pike
                else -35
                if self.high
                else -21
                if not self.ell
                else -7
            )
            self.trunk(-2 + pitch * u * u, 1, -4, -0.82 * pitch * u * u, 8 * u)
            y = (
                0.051
                + (
                    0.3011
                    if self.touch
                    else 0.366
                    if self.pike
                    else 0.296
                    if self.high
                    else 0.046
                )
                * u
                * u
            )
            self.align(0, y, self.height_for(0, y, reach=0.484))
        else:
            self.support(u)
        if self.knees:
            self.legs(4 + 114 * u, 8 + 101 * u, 0.057, 19)
        elif self.suspended:
            # Keep both insteps on the handle without drawing the knees together.
            self.legs(2 + 89 * u, 4, 0.04725, 5, knee_spread=0.204, toe_out=0.011)
        elif self.touch:
            self.legs(3 + 151 * u, 8, 0.058, 16 - 33 * u * u)
        elif self.high:
            self.legs(3 + 146 * u, 4, 0.057, 14 - 21 * u * u)
        elif self.pike:
            self.legs(3 + 155 * u, 4, 0.058, 32)
        else:
            self.legs(
                3
                + (
                    89
                    if self.ell and self.hanging
                    else 87
                    if self.ell
                    else 92
                    if self.chair
                    else 114
                )
                * u,
                4,
                0.056,
                (73 if self.hanging else 41) if self.ell else 21,
            )

    def arms(self, u):
        for side, s in SIDES:
            self.reach(
                side,
                unit(0.311 * s, 0.91, -1)
                if self.chair
                else unit(s, 0.18, -1.227)
                if self.hanging
                else unit(0.2 * s, 1, 0),
            )
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        super().measure(u, p, ids, patches, pen, contact)
        if self.suspended:
            for region in ("foot", "leg"):
                pen[f"loaded {region} pair"] = 1000 * patches[region + ".L"].overlap(
                    patches[region + ".R"]
                )
        if self.ell and self.hanging and u > 0.999999:
            import numpy as np

            for side, s in SIDES:
                ankle = np.asarray(self.joint("foot", side))
                verts = p[ids["foot." + side]]
                toe = verts[np.linalg.norm(verts - ankle, axis=1) > 0.18].mean(axis=0)
                contact["hip level / foot." + side] = 1000 * abs(
                    ankle[2] - self.joint("upperleg01", side).z
                )
                contact["toe alignment." + side] = 1000 * abs(toe[2] - ankle[2])
        if self.pike or self.high:
            for side, s in SIDES:
                for part in ("leg", "foot"):
                    k = part + "." + side
                    pen[k + " / head"] = 1000 * patches[k].overlap(patches["head"])
                if self.high and u > 0.99999:
                    gap = 1000 * signed(p[ids["foot." + side]], self.rail).min()
                    contact["foot outside upper zone." + side] = max(
                        0, gap - 88, 19 - gap
                    )
                if self.touch and u > 0.99999:
                    import numpy as np

                    surface = p[ids["foot." + side]]
                    distal = surface[
                        np.linalg.norm(
                            surface - np.array(self.joint("foot", side)), axis=1
                        )
                        > 0.168
                    ]
                    contact["toe / bar." + side] = 1000 * abs(
                        signed(distal, self.rail).min()
                    )

    def camera(self, scene):
        if self.chair:
            frame_camera(scene, (5.21, -4.8, 1.19), (0, -0.148, 0.912), 4.291, 71)
        elif self.hanging:
            frame_camera(
                scene,
                (4.411, -6.827, 1.164),
                (0, -0.081, 1.218 if self.pike or self.high else 1.12),
                6.331,
                68,
            )
        else:
            frame_camera(scene, (4.693, -4.1, 0.89), (0, -0.104, 1.079), 5.093, 70)
