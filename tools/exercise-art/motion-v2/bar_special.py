"""Squat supports with fixed floor anchors and alternative bar geometries."""

import numpy as np
from assemblies import RADIUS, Grip
from bar_legs import BarSquat
from bar_motion import X, Z, plate
from batch_templates import bent_leg, unit
from hand_grip import apply_anatomical_grip
from mathutils import Vector
from qa_check import signed
from rigging import SIDES, palm_rotation, solve
from studio import frame_camera
from variants import patch


def stretch(obj, a, b):
    d = b - a
    obj.location = (a + b) * 0.5
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Z.rotation_difference(d.normalized())
    obj.scale.z = d.length


class SpecialSquat(BarSquat):
    def leg_setup(self):
        self.box = self.params.get("foot_contact") == "step"
        self.zercher = self.load == "zercher"
        self.safety = self.params["equipment"] == "safety_squat_bar"
        self.banded = "弹力带" in "".join(self.ex.steps)
        super().leg_setup()
        if self.box:
            self.place(1)
            pts = np.concatenate([patch(self, k) for k in ("trunk", "leg.L", "leg.R")])
            height = float(pts[pts[:, 1] > 0.127, 2].min()) - 0.001
            self.seat = self.gear.platform(height, 0.323, (0.632, 0.392))
            for side, s in SIDES:
                x = s * 0.54
                self.pf.box("Squat stand", (0.077, 0.077, 1.56), (x, -0.474, 0.81))
                self.pf.box("Foot rail", (0.096, 1.08, 0.052), (x, -0.223, 0.026))
                self.pf.box(
                    "Bar support",
                    (0.064, 0.152, 0.041),
                    (x, -0.392, 1.198),
                    mat="accent",
                )
                self.pf.box(
                    "Catch lip", (0.064, 0.027, 0.065), (x, -0.326, 1.22), mat="accent"
                )
                self.pf.place_frame_bar(
                    "Gusset", (x, -0.457, 0.235), (x, -0.225, 0.049), 0.024, "frame"
                )
            self.pf.box("Rack tie", (1.10, 0.065, 0.052), (0, -0.707, 0.026))
        if self.banded:
            self.bands = {}
            for side, s in SIDES:
                x = s * 0.57
                self.pf.box("Rack base", (0.104, 0.71, 0.053), (x, 0, 0.0265))
                self.pf.box("Squat post", (0.06, 0.06, 1.31), (x, -0.306, 0.655))
                a = Vector((x, 0.047, 0.069))
                self.pf.cyl("Band pin", 0.022, 0.13, a, (0, 90, 0), mat="accent")
                self.bands[side] = (
                    a,
                    self.pf.cyl("Band", 0.0115, 1, mat="accent", bevel=0),
                )

    def place(self, u):
        if self.box or self.zercher:
            x = 0.03 + (0.318 if self.box else 0.149) * u
            self.p.set_pelvis(
                (0, x, 0.853 - (0.374 if self.box else 0.368) * u),
                pitch_deg=(25 if self.box else 13) * u,
            )
            self.p.set_spine(head_pitch_deg=-9 * u)
            for side, s in SIDES:
                bent_leg(
                    self.p, side, self.ankles[side], unit(0.64 * s, -1, 0), 0, 0.35
                )
        else:
            super().place(u)

    def equipment(self):
        if self.safety:
            self.bar = self.pf.empty("Safety bar")
            self.bar.rotation_mode = "QUATERNION"
            self.pf.cyl(
                "Bar shaft", RADIUS, 1.08, (0, 0, 0), (0, 90, 0), parent=self.bar
            )
            self.pf.cyl(
                "Yoke cushion",
                0.035,
                0.396,
                (0, 0, 0),
                (0, 90, 0),
                mat="pad",
                parent=self.bar,
            )
            self.shoulders = {}
            self.axes = {}
            for side, s in SIDES:
                x = s * 0.139
                self.pf.place_frame_bar(
                    "Yoke",
                    (0.536 * s, 0, 0),
                    (0.566 * s, -0.042, -0.115),
                    0.023,
                    "frame",
                    self.bar,
                )
                self.pf.cyl(
                    "Bar sleeve",
                    0.021,
                    0.254,
                    (0.68 * s, -0.042, -0.115),
                    (0, 90, 0),
                    parent=self.bar,
                )
                temp = self.pf.empty(
                    "Offset weight", (0, -0.042, -0.115), parent=self.bar
                )
                plate(self.pf, temp, s, 0.655, 0.153)
                self.shoulders[side] = self.pf.place_frame_bar(
                    "Shoulder pad", (x, 0, 0), (x, -0.19, 0), 0.034, "pad", self.bar
                )
                handle = self.pf.place_frame_bar(
                    "Yoke handle",
                    (x, -0.273, 0),
                    (x, -0.409, -0.176),
                    RADIUS,
                    "grip",
                    self.bar,
                )
                self.pf.place_frame_bar(
                    "Yoke link", (x, -0.18, 0), (x, -0.273, 0), 0.014, "frame", self.bar
                )
                self.axes[side] = unit(0, -0.136, -0.176)
                self.gear.grips[side] = Grip(
                    self.pf.empty("Grip." + side, handle.location, parent=self.bar),
                    handle,
                    self.bar,
                )
        else:
            super().equipment()
            if self.zercher:
                # Load is borne in both elbow creases. The hands meet above the bar.
                for side, s in SIDES:
                    apply_anatomical_grip(self.rig, side, 0.007, style="pulldown")
                self.gear.grips.clear()

    def rack(self, u):
        if not (self.safety or self.zercher):
            objects = super().rack(u)
            if self.banded:
                for side, s in SIDES:
                    a, strap = self.bands[side]
                    stretch(strap, a, self.bar.location + X * a.x)
                    objects.append(strap)
            return objects
        basis = self.rig.matrix_world.to_3x3().normalized()
        center = 0.5 * (self.joint("upperarm01") + self.joint("upperarm01", "R"))
        if self.safety:
            self.bar.rotation_quaternion = basis.to_quaternion()
            self.bar.location = center + basis @ Vector((0, 0.094, 0.113))
            for side, s in SIDES:
                self.reach(
                    side,
                    basis @ self.axes[side],
                    basis @ unit(0, -1, 0.65),
                    basis @ unit(0.78 * s, 0.05, -1),
                )
            return [self.bar, *self.goals.values()]
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            arm = basis @ unit(0.135 * s, -0.885, -1)
            mid = sh + arm * self.p.upper_arm_len
            fore = basis @ unit(-s * 0.719, -0.42, 0.91)
            wrist = mid + fore * self.p.lower_arm_len
            rot = palm_rotation(self.rig, side, basis @ unit(0, -1, -0.49), fore, s)
            solve(self.p, side, wrist, rot, arm)
        self.bar.location = center + basis @ Vector((0, -0.155, -0.069))
        return [self.bar]

    def measure(self, u, p, ids, patches, pen, contact):
        if self.safety:
            for side, s in SIDES:
                contact["front pad / shoulder." + side] = (
                    abs(float(signed(p[ids["trunk"]], self.shoulders[side]).min()))
                    * 1000
                )
        elif self.zercher:
            axis = np.array(self.bar.location)[1:]
            for side, s in SIDES:
                for tag in ("upper.", "fore."):
                    pts = p[ids[tag + side]]
                    contact["elbow / shaft." + tag + side] = (
                        float(
                            abs(
                                np.linalg.norm(pts[:, 1:] - axis, axis=1).min() - RADIUS
                            )
                        )
                        * 1000
                    )
            pen["hands"] = patches["hand.L"].overlap(patches["hand.R"]) * 1000
            contact["hands"] = 1000 * min(
                patches["hand.L"].bvh.find_nearest(v)[3] for v in p[ids["hand.R"]][::15]
            )
        else:
            super().measure(u, p, ids, patches, pen, contact)
        if self.box and u > 0.999:
            contact["seat / hips"] = (
                abs(
                    min(
                        float(signed(p[ids[k]], self.seat).min())
                        for k in ("trunk", "leg.L", "leg.R")
                    )
                )
                * 1000
            )
        if self.banded:
            for side, (a, band) in self.bands.items():
                contact["band / bar." + side] = (
                    band.matrix_world @ Vector((0, 0, 0.5))
                    - self.bar.location
                    - X * a.x
                ).length * 1000
                contact["band / pin." + side] = (
                    band.matrix_world @ Vector((0, 0, -0.5)) - a
                ).length * 1000

    def camera(self, scene):
        if self.box:
            frame_camera(scene, (5.68, -1.74, 1.3), (0, -0.067, 0.86), 4.45, 66)
        elif self.banded:
            frame_camera(scene, (2.35, -4.3, 1.42), (0, 0, 0.86), 4.5, 65)
        else:
            super().camera(scene)
