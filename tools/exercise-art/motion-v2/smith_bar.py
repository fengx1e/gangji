"""Vertical stop positions come from arm reach and the loaded contact surface."""

from math import sqrt

from bar_accessories import Shrug, Upright
from bar_legs import humerus
from bar_lifts import Pull
from bar_motion import BarRig
from bar_press import Bench, Support
from bar_supports import Bridge
from batch_templates import unit
from freebody import FreeBody, flat_frame, spread_hand
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from smith_frame import Guided
from studio import update


class ChestPress(Guided, Bench):
    eye = (3.5, -5.28, 3.68)

    def prepare(self):
        super().prepare()
        if self.incline > 0:
            self.half = 0.318
        offset = (
            0.16
            if self.half < 0.23
            else 0.136
            if self.incline < 0
            else 0.121
            if self.incline > 0
            else 0.122
        )
        self.start_y = self.end_y = self.sh.y - offset
        if self.incline < 0:
            import bpy

            roller = bpy.context.scene.objects["Decline ankle pad"]
            roller.location = (0, -0.532, 0.465)
            self.pf.box("Ankle pad upright", (0.045, 0.041, 0.126), (0, -0.532, 0.402))
            self.extra_contacts.update(
                {"roller." + s: ("foot." + s, roller) for s, _ in SIDES}
            )

    def reach(self, side, ax, finger, pole):
        if self.incline > 0:
            pole.x *= 1.42
        super().reach(side, ax, finger, pole)


class HipDrive(Guided, Bridge):
    eye = (4.48, -4.24, 1.66)

    def setup(self):
        super().setup()
        self.pause()

    def load_y(self, u):
        return 0.009


class Hinge(Guided, Pull):
    def setup(self):
        super().setup()
        if self.sumo:
            self.half = 0.211

    eye = (3.72, -4.81, 1.4)

    def posture(self, u):
        return (65 if self.sumo else 79) * u, 0.009 + (
            0.194 if self.sumo else 0.212
        ) * u

    def sample(self, u):
        self.place(u)
        delta = self.joint("upperleg01") - self.ankles["L"]
        length = (self.p.upper_leg_len + self.p.lower_leg_len) * (
            0.96 if self.sumo else 0.984
        )
        self.rig.location.z += sqrt(length**2 - delta.x**2 - delta.y**2) - delta.z
        update()
        self.legs()
        y = -0.185
        finger = unit(0, -0.31 + 0.38 * u, -1)
        self.bar.location = (0, y, self.extended_height(y, finger, 0.995))
        for side, s in SIDES:
            self.reach(side, self.axis(side), finger, unit(1.3 * s, 1.0, 0.13))
        return [self.bar, *self.goals.values()]


class Elevation(Guided, Shrug):
    eye = (2.98, 4.72, 1.64)

    def setup(self):
        super().setup()
        self.pause()

    def sample(self, u):
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=-4 + 21 * u, forward_deg=2 - 5 * u)
        y = -0.219
        finger = unit(0, -0.35, -1)
        self.bar.location = (0, y, self.extended_height(y, finger, 0.997))
        for side, s in SIDES:
            self.reach(side, self.axis(side), finger, unit(0.86 * s, 1, 0.17))
        return [self.bar, *self.goals.values()]


class HighPull(Guided, Upright):
    eye = (2.44, -5.11, 1.51)

    def setup(self):
        super().setup()
        self.pause()

    def sample(self, u):
        sh = self.joint("upperarm01")
        y = sh.y - 0.243
        rest = self.extended_height(y, unit(0, -0.38, -1))
        self.bar.location = (0, y, rest + (sh.z - 0.047 - rest) * u)
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, -0.38 - 0.43 * u, -1 + 0.51 * u),
                unit(s, -0.32, 0.15 + 0.7 * u),
            )
        return [self.bar, *self.goals.values()]


class ShoulderPress(Guided, Support):
    eye = (3.53, -4.62, 1.58)

    def setup(self):
        self.back = self.params.get("support") == "bench_back"
        super().setup()
        self.half = 0.335
        self.p.set_spine(head_pitch_deg=-5 if not self.back else 0)

    def place(self, u):
        if not self.back:
            for side, s in SIDES:
                self.ankles[side].x = s * 0.232
        super().place(u)

    def seat(self):
        import bpy

        super().seat()
        cushion = bpy.context.scene.objects["Seat cushion"]
        self.extra_contacts["pelvis / bench"] = ("trunk", cushion)
        if not self.back:
            cushion.scale.y *= 2.8
            cushion.location.y += 0.27
            self.pf.box(
                "Bench extension",
                (0.071, 0.676, 0.05),
                (0, 0.439, cushion.location.z - 0.051),
            )
            self.pf.box(
                "Bench leg",
                (0.071, 0.071, cushion.location.z - 0.061),
                (0, 0.754, (cushion.location.z - 0.061) / 2),
            )

    def sample(self, u):
        sh = self.joint("upperarm01")
        y = sh.y - (0.169 if self.back else 0.197)
        top = self.extended_height(y, unit(0, 0, 1), 0.994)
        low = sh.z + (0.174 if self.back else 0.105)
        self.bar.location = (0, y, top + u * (low - top))
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, 0.1 * u, 1),
                unit(s * 1.27, -0.08 - 1.18 * u, -1),
            )
            humerus(self.p, side, 24 * u * s)
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        gap = min(
            float(signed(p[ids["head"]], o).min())
            for o in self.bar.children
            if o.name.startswith("Bar shaft")
        )
        pen["face margin"] = 1000 * max(0, 0.035 - gap)


class SidePress(Guided, BarRig):
    """Transverse seat. The pressing arm lies directly under the centre grip."""

    eye = (-2.1, 5, 1.52)
    skin_patches = ("leg.R",)

    def setup(self):
        from freebody import rot
        from variants import patch

        self.half = 0.087
        self.p.set_pelvis((-0.125, 0, 0.535), yaw_deg=90)
        for side, s in SIDES:
            self.p.pose_leg(
                side, (0.296, 0.146 * s, 0.067), (1, 0.11 * s, 0.03), (1, 0.09 * s, 0)
            )
        pts = patch(self, "trunk")
        z = float(pts[:, 2].min() - 0.001)
        seat = self.pf.pad("Cross bench", (0.324, 0.965, 0.064), (-0.202, 0, z - 0.032))
        self.extra_contacts["pelvis / seat"] = ("trunk", seat)
        for s in [-1, 1]:
            self.pf.box(
                "Bench leg",
                (0.065, 0.065, z - 0.062),
                (-0.202, s * 0.351, (z - 0.062) * 0.5),
            )
            self.pf.box("Bench foot", (0.39, 0.082, 0.046), (-0.202, s * 0.351, 0.023))
        self.pf.box("Bench frame", (0.065, 0.821, 0.046), (-0.202, 0, z - 0.087))
        spread_hand(self.p, "R", -1)
        mat = rot(90, "Z") @ flat_frame(-1)
        FreeBody.palm(
            self,
            "R",
            Vector((0.075, -0.136, 0.65)),
            unit(-0.69, -1, 0),
            mat @ unit(0, -1, 0),
            mat @ unit(0, 0, -1),
        )

    def equipment(self):
        super().equipment()
        del self.gear.grips["R"]

    def sample(self, u):
        sh = self.joint("upperarm01")
        y = sh.y + 0.153
        top = self.extended_height(y, unit(0, -0.05, 1), 0.992)
        low = sh.z + 0.112
        self.bar.location = (0, y, low + u * (top - low))
        self.reach("L", self.axis("L"), unit(0, -0.05, 1), unit(1.3, 1.72, -1))
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        ShoulderPress.measure(self, u, p, ids, patches, pen, contact)
        pen["hand / thigh"] = 1000 * patches["hand.R"].overlap(patches["leg.R"])
        contact["hand / thigh"] = 1000 * min(
            patches["leg.R"].bvh.find_nearest(v)[3] for v in p[ids["hand.R"]][::32]
        )
