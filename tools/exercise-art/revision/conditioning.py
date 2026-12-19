"""Synchronised jumps, skipping and double-pole skiing."""
from math import cos, pi

from bar_power import window
from batch_templates import unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from studio import update


def install_jack():
    import free_jumps

    def phase(self, u):
        t = u * 2 % 1
        open_ = window(u, 0.111, 0.396, 0.604, 0.889)
        return (open_, 0.086 * free_jumps.arc(t, 0.202, 0.798),
                16 * window(t, 0.148, 0.313, 0.687, 0.852),
                182 * window(u, 0.047, 0.444, 0.556, 0.953), 0)

    def arms(self, u):
        a = self.phase(u)[3]
        for side, _ in SIDES:
            self.p.set_clavicle(side, lift_deg=12 * window(a, 70, 168, 196, 210))
        update()
        length = 0.987 * (self.p.upper_arm_len + self.p.lower_arm_len)
        for side, s in SIDES:
            m = rot(-s * (14 + a), "Y")
            self.p.pose_arm_relaxed(side,
                                    self.joint("upperarm01", side) + m @ unit(0, -0.098, -1) * length,
                                    m @ unit(0.253 * s, 0.873, 0.013), m @ unit(-s, 0, 0))

    free_jumps.Jack.phase = phase
    free_jumps.Jack.arms = arms
    free_jumps.Jack.poses = (1, 23, 45)


def skip(self, u):
    t = self.cycles * u % 1
    self.phase = 2 * pi * t * (2 if self.double else 1)
    # Both under-foot passes of a double-under occur during the same flight.
    duration = 0.838 if self.double else 0.57
    x = (t - 0.5) * 2 / duration
    air = max(0, 1 - x * x)
    lift = air * (0.194 if self.double else 0.103)
    dip = 0.022 * max(0, cos(2 * pi * t))
    self.trunk((0, 0.019, 0.837 + lift - dip), 3)
    self.feet({k: Vector((s * 0.078, -0.033, 0.068 + lift)) for k, s in SIDES},
              {k: 16 * air for k, _ in SIDES}, 0.043, 0.031)


def ski(self, u):
    t = (u * self.cycles) % 1
    self.bend = window(t, 0.021, 0.375, 0.495, 0.975)
    self.drive = window(t, 0.077, 0.442, 0.521, 0.972)
    self.trunk((0, 0.023 + 0.099 * self.bend, 0.843 - 0.099 * self.bend),
               7 + 28 * self.bend, flex=4 * self.bend, head=-11 * self.bend)
    self.feet(self.ankles, {})


def install(ex, design):
    from series_cardio import Ski
    from series_locomotion import JumpRope
    if design["rig"] in ("single", "double"):
        JumpRope.place = skip
    elif design["rig"] == "pull":
        Ski.place = ski
    else:
        raise ValueError(ex.key)
