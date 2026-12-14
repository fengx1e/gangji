"""A shared two-hand stirrup for rotational chops and anti-rotation presses."""

from math import cos, pi, radians, sin

from assemblies import RADIUS, Grip, orient_prop
from batch_templates import bent_leg, unit
from cable_rig import Run, shackle
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES, palm_rotation
from studio import frame_camera, update


class Chop(PulleyBody):
    def config(self):
        self.still = self.ex.motion == "抗旋推"
        self.walk = "turn_feet_transfer" in self.params.get("modifiers", [])
        if self.walk:
            self.fixed["L"] = False
        self.level = self.params["pulley_position"]
        self.flat = self.level == "chest"
        self.low = self.level == "low"
        self.sep = 0.062
        w = 0.199 if self.still else 0.254
        self.ankles = {side: Vector((s * w, -0.029, 0.067)) for side, s in SIDES}
        if self.still:
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 22, 1, (89 - f) / 32)))
                for f in range(1, 91)
            )
            self.poses = (1, 12, 37)

    def construct(self):
        pf = self.pf
        self.obj = pf.empty("Shared D handle")
        rod = pf.cyl(
            "Cable grip.common",
            RADIUS,
            0.309,
            rot=(0, 90, 0),
            mat="rubber",
            parent=self.obj,
            bevel=0,
        )
        for side, s in SIDES:
            target = pf.empty("Palm." + side, (-s * self.sep, 0, 0), parent=self.obj)
            self.gear.grips[side] = Grip(target, rod, self.obj)
        height = (
            1.154
            if self.still
            else 1.86
            if self.level == "high"
            else 0.125
            if self.low
            else 1.219
        )
        eye = shackle(pf, self.obj, 0.151)
        self.runs["L"] = Run(
            pf,
            (0.764 if self.still else 1.144, -0.127 if self.still else -1.018, height),
            (1, 0, 0),
            "Tower",
            eye,
        )

    def place(self, u):
        swivel = 0 if self.still else 1 - 2 * u
        shift = -0.129 * u if self.walk else 0
        dip = 0.214 * (1 - u) ** 2 if self.low else 0
        self.p.set_pelvis(
            (shift, 0.04, 0.806 - dip), pitch_deg=5 + dip * 126, yaw_deg=25 * swivel
        )
        self.p.set_spine(twist_z_deg=27 * swivel, head_yaw_deg=8 * swivel)
        self.ankle_targets = self.ankles
        for side, s in SIDES:
            angle = 0.124 - 0.944 * u if self.walk and s == 1 else 0.124
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit(0.32 * swivel + s * 0.27, -1, 0),
                0,
                angle,
            )
            self.p.set_clavicle(side, 1, 18)
        update()

    def path(self, side, s, u):
        left = self.joint("upperarm01", "L")
        right = self.joint("upperarm01", "R")
        origin = (left + right) * 0.5
        lat = left - right
        forward = unit(lat.y, -lat.x, 0)
        up = unit(0, 0, 1)
        theta = radians(0 if self.flat else -65 + 105 * u if self.low else 29 - 85 * u)
        finger = forward * cos(theta) + up * sin(theta)
        axis = forward * sin(theta) - up * cos(theta)
        reach = (
            0.25 + 0.267 * u
            if self.still
            else 0.512
            if self.flat
            else 0.458 + 0.032 * sin(pi * u)
        )
        center = origin + finger * reach - axis * (s * self.sep)
        pole = lat.normalized() * s * 1.123 - up * 0.693 + forward * 0.149
        turn = palm_rotation(
            self.rig, side, axis, finger + lat.normalized() * (-s * 0.327), s
        )
        return center, axis, turn, pole

    def locate(self, u, paths):
        center = (paths["L"][0] + paths["R"][0]) / 2
        orient_prop(
            self.obj,
            center,
            paths["L"][1],
            (self.runs["L"].anchor - center).normalized()
            + unit(0, -0.75, 0) * (0.887 if self.still else 0.638),
        )
        return [self.obj]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for a, b in (("hand.L", "fore.R"), ("hand.R", "fore.L"), ("fore.L", "fore.R")):
            pen[a + " / " + b] = 1000 * patches[a].overlap(patches[b])

    def camera(self, scene):
        if self.still:
            frame_camera(
                scene, (3.02, -5.129, 2.094), (0.424, -0.165, 0.877), 4.858, 68
            )
        else:
            frame_camera(
                scene, (-0.931, -5.872, 1.852), (0.596, -0.399, 0.94), 5.468, 68
            )
