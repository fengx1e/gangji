"""Guided presses, footplate coordinates and suspended plate carriages."""


import numpy as np
from batch_templates import bent_leg
from cable_rig import Run
from freebody import rot
from lever_resistance import horn
from lower_station import Lower
from mathutils import Vector
from qa_check import Patch, signed
from rigging import SIDES
from studio import update

X, Y, Z = (Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def sled_template(ex):
    action = ex.params["lower_variant"]
    if action in ("leg_press", "plantarflexion"):
        from sled_press import LegPress

        return LegPress
    if action in ("hack", "pendulum"):
        from sled_hack import Squat

        return Squat
    if action == "belt":
        from sled_belt import Belt

        return Belt
    if action == "sissy":
        from sled_sissy import Goblet

        return Goblet
    raise ValueError("Unsupported sled arrangement")


class Slide:
    """Drive a carrier as a rigid unit and check the actual rail and load markers."""

    def __init__(self, pf, shift, name):
        self.root = pf.empty(name)
        self.root.rotation_mode = "QUATERNION"
        self.shift = shift
        self.marks = []
        self.pf = pf

    def track(self, child):
        assert child.parent == self.root
        self.marks.append((child, child.location.copy()))
        return child

    def move(self, u):
        self.root.location = self.shift(u)
        return self.root

    def error(self, u):
        return 1000 * max(
            (child.matrix_world.translation - start - self.shift(u)).length
            for child, start in self.marks
        )

    def weights(self, start, sign, radius=0.175):
        self.track(horn(self.pf, self.root, start, sign, radius))


class PlateLift(Run):
    """A horizontal pull must raise a separate load, even with plates on horns."""

    def __init__(self, pf, anchor, away, title, eye, height):
        self.name = title
        self.anchor = Vector(anchor)
        self.eye = eye
        self.height = height
        self.base = 0.223
        self.suspension = 0.012
        self.rest = None
        center = self.anchor + Vector(away).normalized() * 0.255
        center.z = 0
        self.highest = center + Z * (height - 0.061)
        self.stack = pf.empty("Plate trolley", center + Z * self.base)
        self.draw = pf.tube_unit(title + " / loaded cable", 0.005)
        self.back = pf.tube_unit(title + " / suspended yoke", 0.005)
        self.weights = []
        pf.box("Load base", (0.38, 0.39, 0.054), center + Z * 0.027)
        pf.box("Lift head", (0.241, 0.097, 0.073), center + Z * (height - 0.044))
        pf.box("Lift truck", (0.229, 0.094, 0.143), parent=self.stack, mat="frame_mid")
        pf.box(
            "Eye stem", (0.035, 0.038, 0.329), Z * 0.164, parent=self.stack, mat="steel"
        )
        for s in (-1, 1):
            p = center + X * (s * 0.082)
            pf.cyl("Vertical lift guide", 0.016, height - 0.049, p + Z * height * 0.5)
            pf.cyl(
                "Linear bearing",
                0.029,
                0.171,
                X * (s * 0.082),
                parent=self.stack,
                mat="frame_mid",
            )
            self.weights.append(horn(pf, self.stack, X * (s * 0.111), s, 0.173))
        base = center + Z * self.anchor.z
        pf.place_frame_bar("Fairlead support", self.anchor, base, 0.026)
        pf.cyl("Foot sheave", 0.053, 0.038, self.anchor, (0, 90, 0), "rubber")
        pf.cyl("Head sheave", 0.047, 0.032, self.highest, (0, 90, 0), "rubber")
        pf.cyl(
            "Fairlead",
            0.019,
            height - 0.089,
            self.anchor + Z * (height * 0.5 - self.anchor.z),
        )
        pf.place_frame_bar(
            "Lift head return",
            self.highest,
            self.anchor + Z * (height - 0.061 - self.anchor.z),
            0.022,
        )

    def error(self):
        return max(
            super().error(),
            *(
                1000 * abs(w.matrix_world.translation.z - self.stack.location.z)
                for w in self.weights
            ),
        )


def planted(p, side, ankle, pole, normal_angle, yaw=0, tilt=0):
    """Rotate toes within the tread, not about the world up axis."""
    bent_leg(p, side, ankle, pole, normal_angle + tilt, 0)
    if tilt:
        # Extend the toes around their own metatarsal heads as the heel rises.
        # The primary contact stays on the ball, rather than rolling onto the tips.
        for idx in range(1, 6):
            name = f"toe{idx}-1." + side
            basis = p.bones[name].matrix_local.to_3x3()
            toe = p.pose[name]
            toe.rotation_mode = "QUATERNION"
            toe.rotation_quaternion = (
                basis.inverted() @ rot(-max(0, tilt) * 1.058) @ basis
            ).to_quaternion()
    if yaw:
        frame = rot(normal_angle) @ rot(yaw if side == "L" else -yaw, "Z") @ rot(tilt)
        name = "foot." + side
        inv = p.rig.matrix_world.inverted()
        m = (inv.to_3x3() @ frame @ p.bones[name].matrix_local.to_3x3()).to_4x4()
        m.translation = inv @ ankle
        p.pose[name].matrix = m
        update()


class Guided(Lower):
    def slide(self, shift):
        self.levers["central"] = Slide(self.pf, shift, "Rail carriage")
        return self.levers["central"]

    def suspend(self, eye, outlet, away, height=1.45):
        ctor = PlateLift if self.plate else Run
        self.runs["central"] = ctor(self.pf, outlet, away, "Rail lift", eye, height)

    def correct_fold(self, body, pose, u, delta):
        super().correct_fold(body, pose, u, delta)
        from sled_fold import hip_crease

        hip_crease(self, body, pose, delta)

    def plan_feet(self, angle):
        self.angle = angle
        self.face = rot(angle)
        self.push = -(self.face @ Z)
        self.up = -(self.face @ Y)
        self.calf = self.ex.motion == "支撑提踵"
        self.active = SIDES[:1] if self.single else SIDES
        self.lifts = []
        self.skin_patches = ("leg.L", "leg.R", "foot.L", "foot.R")

    def toe(self, u):
        return -12 + 36 * u if self.calf else 0.0

    def offset(self, u):
        """Point on the forefoot stays over the lip while the heel crosses its plane."""
        a = self.toe(u)
        bias = (
            float(np.interp(u, np.linspace(0, 1, len(self.lifts)), self.lifts))
            if self.calibrated
            else 0
        )
        return self.face @ (
            rot(a) @ Vector((0, 0.13 if self.calf else 0.155, 0.067)) + Z * bias
        )

    @property
    def calibrated(self):
        return len(self.lifts) == 13

    def tread(self, center, width, length, parent=None):
        origin = Vector(center) + self.push * 0.03
        self.plate_top = self.pf.box(
            "Foot platform",
            (width, length, 0.06),
            origin,
            (self.angle, 0, 0),
            "frame_mid",
            0.008,
            parent,
        )
        for s in (-1, 1):
            self.pf.box(
                "Plate rim",
                (0.018, length, 0.043),
                origin + X * s * (width / 2 + 0.005),
                (self.angle, 0, 0),
                "frame",
                parent=parent,
            )
        for side, _ in self.active:
            self.extra_contacts["tread." + side] = ("foot." + side, self.plate_top)
        return self.plate_top

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, s in self.active:
            leg = patches["leg." + side]
            other = "L" if side == "R" else "R"
            pen["leg / opposite." + side] = leg.overlap(patches["leg." + other]) * 1000
            # Remove only the shared hip seam before testing the thigh against the abdomen.
            hip = self.joint("upperleg01", side)
            axis = (self.joint("lowerleg01", side) - hip).normalized()
            far = ((leg.xyz - np.array(hip)) @ np.array(axis)) > 0.139
            distal = Patch(p, (leg.ids, leg.tri[far[leg.tri].all(axis=1)]))
            pen["distal leg / torso." + side] = distal.overlap(patches["trunk"]) * 1000
            pen["leg / head." + side] = leg.overlap(patches["head"]) * 1000
            for part in ("hand.", "fore.", "upper."):
                pen["leg / " + part + side] = leg.overlap(patches[part + side]) * 1000
            foot = p[ids["foot." + side]]
            ankle = self.joint("foot", side)
            span = (foot - np.array(ankle)) @ np.array(self.up)
            delta = signed(foot, self.plate_top)
            contact["forefoot." + side] = float(abs(delta[span > 0.09].min())) * 1000
            if not self.calf:
                contact["heel." + side] = float(abs(delta[span < 0.012].min())) * 1000
            else:
                edge = self.plate_top.matrix_world.translation
                margin = self.plate_top["half"][1] - (edge - ankle).dot(self.up)
                pen["heel over tread." + side] = max(0, 1000 * (margin + 0.035))
                tip = np.array([self.joint(f"toe{i}-1", side) for i in (1, 2, 3, 4, 5)])
                cover = (tip - np.array(edge)) @ np.array(self.up) + self.plate_top[
                    "half"
                ][1]
                pen["forefoot outside." + side] = max(
                    0.0, 1000 * (0.02 - float(cover.min()))
                )
                foot_name = "foot." + side
                frame = (
                    (
                        self.rig.matrix_world
                        @ self.p.pose[foot_name].matrix
                        @ self.p.bones[foot_name].matrix_local.inverted()
                    )
                    .to_3x3()
                    .normalized()
                )
                along = (foot - np.array(ankle)) @ np.array(frame @ (-Y))
                contact["metatarsal." + side] = 1000 * float(
                    abs(delta[(along >= 0.109) & (along <= 0.137)].min())
                )
        if self.single:
            contact["passive foot"] = (
                1000 * (self.joint("foot", "R") - self.ankles["R"]).length
            )

    def sync_errors(self):
        e = super().sync_errors()
        if "rocker.central" in e and isinstance(self.levers["central"], Slide):
            e["carriage"] = e.pop("rocker.central")
        return e
