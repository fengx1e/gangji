"""Plank line and measured hand/foot support for bench and paired blocks."""

from assemblies import RADIUS, THICKNESS, Grip
from batch_templates import unit
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Vector
from push_floor import Press
from rigging import SIDES, palm_rotation, solve, wrist_goal
from studio import frame_camera, update
from variants import patch


class Elevated(Press):
    def setup(self):
        self.depth = self.params.get("rep_range") == "deep"
        self.block = any("矮箱" in v for v in self.ex.steps)
        self.feet_up = self.params["support"] == "elevated_feet"
        self.rail = self.params["grip"] == "supinated"
        self.hand_z = (
            0
            if self.feet_up
            else 0.166
            if self.depth and self.block
            else 0.109
            if self.depth
            else 0.426
        )
        self.base_z = 0.303 if self.feet_up else 0
        self.extra_contacts = {}
        super().setup()
        if self.feet_up:
            top = self.gear.platform(self.base_z, self.toe - 0.105, (0.545, 0.349))
            for side, s in SIDES:
                self.foot_floor[side] = self.base_z
                self.extra_contacts["toes on bench." + side] = ("foot." + side, top)
        if self.rail:
            self.open_palm = False
            self.mount()
        elif self.depth:
            for side, s in SIDES:
                if self.block:
                    pad = self.pf.pad(
                        "Low stool",
                        (0.216, 0.308, self.hand_z),
                        (s * self.width, self.y - 0.052, self.hand_z / 2),
                    )
                else:
                    pad = self.pf.pad(
                        "Riser",
                        (0.187, 0.291, 0.037),
                        (s * self.width, self.y - 0.061, self.hand_z - 0.0185),
                    )
                    self.pf.box(
                        "Step base",
                        (0.224, 0.291, self.hand_z - 0.037),
                        (s * self.width, self.y - 0.061, (self.hand_z - 0.037) / 2),
                        mat="frame",
                    )
                self.extra_contacts["riser." + side] = ("hand." + side, pad)
        elif not self.feet_up:
            self.deck = self.gear.platform(self.hand_z, self.y - 0.116, (0.895, 0.327))
            for side, s in SIDES:
                self.extra_contacts["bench palm." + side] = ("hand." + side, self.deck)

    def calibrate(self):
        self.sep = 0.055 if not self.feet_up else 0.076
        self.measure_span()
        self.high += self.hand_z
        self.ankle += self.base_z
        self.width = (
            0.181
            if self.narrow
            else 0.31
            if self.grip == "wide" or self.depth
            else 0.239
        )
        self.pole = (
            0.562
            if self.narrow
            else 1.26
            if self.depth
            else 1.247
            if self.grip == "wide"
            else 0.906
        )
        self.offset = (
            -0.066
            if self.narrow
            else 0.029
            if self.depth
            else 0.047
            if self.feet_up
            else -0.115
        )
        self.bottom = self.hand_z + (
            0.131 if self.depth else 0.177 if self.feet_up else 0.232
        )
        if self.rail:
            self.width = 0.218
            self.high = 0.789
            self.offset = -0.149
            self.bottom = 1.024
        for _ in range(2):
            self.geometry()
            self.place(0.0)
            if not self.rail:
                self.arms(0.0)
                self.high += (
                    self.hand_z + 0.0005 - float(patch(self, "hand.L")[:, 2].min())
                )
            self.ankle += (
                self.base_z + 0.0006 - float(patch(self, "foot.L")[:, 2].min())
            )
        self.geometry()

    def mount(self):
        pf = self.pf
        self.turns = {}
        self.wrists = {}
        for side, s in SIDES:
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
            turn = palm_rotation(self.rig, side, unit(-s, 0, 0), unit(0, -0.729, -1), s)
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            position = Vector((s * self.width, self.y, self.high))
            point = position + turn @ (c + v * 0.004 + w * (RADIUS + THICKNESS))
            if s > 0:
                holder = pf.empty("Supported bar", (0, point.y, point.z))
                rod = pf.cyl("Fixed grip", RADIUS, 1.112, rot=(0, 90, 0), parent=holder)
                for sign in (-1, 1):
                    pf.box(
                        "Pillar",
                        (0.064, 0.064, point.z + 0.094),
                        (sign * 0.512, point.y, point.z * 0.5 + 0.047),
                    )
                    pf.box(
                        "Foot", (0.112, 0.525, 0.043), (sign * 0.512, point.y, 0.022)
                    )
            target = pf.empty("Fixed mark." + side, (point.x, 0, 0), parent=holder)
            self.gear.grips[side] = Grip(target, rod, holder)
            self.goals[side] = wrist_goal(self.p, pf, side, target)
            self.turns[side] = turn
            self.wrists[side] = position
        update()

    def arms(self, u):
        if not self.rail:
            return super().arms(u)
        for side, s in SIDES:
            wrist = self.wrists[side]
            turn = self.turns[side]
            solve(self.p, side, wrist, turn, unit(s * 0.493, 1, 0.063))
            goal = self.goals[side]
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = turn.to_quaternion()
            goal.location = (
                wrist - self.gear.grips[side].target.matrix_world.translation
            )
        update()

    def measure(self, u, p, ids, patches, pen, contact):
        if self.rail:
            return
        for side, s in SIDES:
            hand = p[ids["hand." + side]]
            contact["palm." + side] = abs(float(hand[:, 2].min()) - self.hand_z) * 1000
        if self.depth and u > 0.9999:
            contact["torso under palms"] = (
                max(0, float(p[ids["trunk"], 2].min() - self.hand_z + 0.023)) * 1000
            )

    def camera(self, scene):
        frame_camera(
            scene,
            (5.211, -3.291, 1.868),
            (0, 0.069, 0.655 if self.rail else 0.484 if self.hand_z > 0.29 else 0.376),
            4.053 if self.rail else 3.839,
            68,
        )
