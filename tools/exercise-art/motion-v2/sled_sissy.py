"""Anchored sissy squat with one cupped dumbbell carried at the sternum."""

from batch_templates import Dumbbells
from free_squats import CalfPad
from freebody import rot
from hand_grip import (
    CLOSED_GRIP_ANGLES_L,
    _palm_frame_in_wrist_local,
    apply_anatomical_grip,
)
from lever_frame import frame_station
from mathutils import Vector
from rigging import SIDES, wrist_goal
from studio import update


class Goblet(CalfPad):
    action = "squat"

    def setup(self):
        super().setup()
        self.shared = True
        self.bell = self.gear.goblet()
        self.bell.rotation_mode = "QUATERNION"
        self.grip_offsets = {}
        for side, _ in SIDES:
            angles = {
                bone: (
                    flex * (0.42 if bone.startswith("finger1") else 0.29),
                    roll * 0.6,
                    spread * 0.6,
                )
                for bone, (flex, roll, spread) in CLOSED_GRIP_ANGLES_L.items()
            }
            apply_anatomical_grip(self.rig, side, angles_override=angles)
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            self.grip_offsets[side] = c + v * 0.05 + w * 0.035
            self.goals[side] = wrist_goal(
                self.p, self.pf, side, self.gear.grips[side].target
            )

    def place(self, u):
        a = 6 + 67 * u
        knee = Vector(
            (
                0,
                -0.036 - 0.009 * u,
                self.ankles["L"].z + self.p.lower_leg_len - 0.00155 - 0.0009 * u,
            )
        )
        self.p.set_pelvis(
            knee + rot(-a) @ Vector((0, 0.0494, self.p.upper_leg_len - 0.0036)),
            pitch_deg=-a,
        )
        self.p.set_spine(head_pitch_deg=8 * u)
        self.feet(self.ankles, {}, 0.032, 0.028)

    def cup_pole(self, s):
        return self.rig.matrix_world.to_3x3().normalized() @ Vector(
            (s * 0.424, -0.29, -1)
        )

    def arms(self, u):
        mid = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        turn = self.rig.matrix_world.to_3x3().normalized()
        # Keep the bell close below the chin as the knees start to flex.
        # Ease it down the sternum as the trunk starts to recline.
        settling = 0.051 * max(0, 1 - u / 0.335) ** 2
        self.bell.location = mid + turn @ Vector((0, -0.248, -0.146 + settling))
        self.bell.rotation_quaternion = rot(-32 * u).to_quaternion()
        update()
        for side, s in SIDES:
            Dumbbells.cup(self, side, s)

    def sample(self, u):
        return super().sample(u) + [self.bell]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            contact["heel travel." + side] = (
                self.joint("foot", side) - self.ankles[side]
            ).length * 1000

    def camera(self, scene):
        frame_station(scene, (5, -1.97, 1.245), (0, 0.26, 0.834), 71)
