"""Anchor a folded elastic directly in the hands, with no rigid D-handles."""
from math import radians, sin, cos

from assemblies import RADIUS
from batch_templates import unit
from rigging import SIDES
from series_bands import Handles, elastic, eyelet


def direct(self):
    elastic(self.pf)
    self.sticks, self.webbing, self.ties, self.extra = {}, {}, {}, {}
    self.one = self.common = self.grounded = self.across = False
    anchors = {"kneel": (-0.916, 1.958), "pullover": (-1.217, 2.103), "down": (-1.15, 2.122)}
    self.pin = eyelet(self.pf, 0, *anchors[self.action])
    if self.action == "kneel":
        self.free_feet()
        self.pf.pad("Knee mat", (0.722, 0.819, 0.019), (0, 0.227, -0.009))
    for k, _ in SIDES:
        self.ties[k] = self.rod("Band", 0.0085, "elastic")
        handle = self.pf.cyl("Folded elastic", RADIUS, 0.155, mat="elastic")
        self.sticks[k] = self.move(handle)
        self.grip(k, handle)


def internal(self, k, s, u):
    # Same joint axis as the external rotation exercise; tension is applied
    # from the exercising side and the arc runs inwards.
    a = radians(38 - 77 * u)
    arm = unit(-0.094, -0.152, -1)
    fore = unit(sin(a), -cos(a), -0.094 * sin(a) + 0.152 * cos(a))
    return self.fk(k, s, arm, fore, axis=unit(0, 0, -1))


def install(ex, design):
    if design["rig"] == "internal":
        Handles.limb = internal
    elif design["rig"] in ("pullover", "down", "kneel"):
        Handles.configure = direct
        if design["rig"] == "pullover":
            def hinge(self, u):
                self.trunk((0, 0.113, 0.825), 19, head=-6)
                self.feet(self.ankles, {})
            Handles.place = hinge
    else:
        raise ValueError(ex.key)
