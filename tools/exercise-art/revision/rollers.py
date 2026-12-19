"""Pose the roller about its actual longitudinal axis and inspect contact on every frame."""
from math import degrees

from freebody import rot
from qa_check import signed
from series_rig import X, Z
from studio import update

RADIUS = 0.081


def install():
    from series_mobility import Roller

    setup, place, brace = Roller.configure, Roller.place, Roller.brace

    def configure(self):
        setup(self)
        self.inner = self.action == "inner"
        self.rest_center = None
        width = {"inner": 0.352, "calf": 0.286}.get(self.action, 0.464)
        for s in (-1, 1):
            self.pf.cyl("Bore", 0.034, 0.005, (s*width/2, 0, 0), (0, 90, 0), "rubber", parent=self.root)
            self.pf.box("Index stripe", (0.003, 0.009, 0.027), (s*(width/2+0.001), 0, 0.061),
                        mat="accent", bevel=0.001, parent=self.root)

    def roll(self, u):
        place(self, u)
        center = self.root.location
        if self.rest_center is None:
            self.rest_center = center.copy()
        offset = center - self.rest_center
        rotation = (offset.x if self.inner else -offset.y) / RADIUS
        self.root.rotation_quaternion = (
            rot(90 if self.inner else 0, "Z") @ rot(degrees(rotation), "X")
        ).to_quaternion()
        update()

    def metrics(self, p, ids):
        t = self.root.matrix_world
        zone, tool = self.extra_contacts["roller"]
        contact = float(signed(p[ids[zone]], tool).min())
        supports = {"outer": ("R",), "glute": ("L",)}.get(self.action, ("L","R"))
        return {"center": list(t.translation), "stripe": list(t.to_3x3() @ Z),
                "axis": list(t.to_3x3() @ X), "roller_gap_mm": contact*1000,
                "hands_mm": {k: 1000*float(p[ids["hand."+k], 2].min()) for k in supports}}
    def planted(self, side, wrist, pole, finger, face):
        if self.action == "calf":
            # A slightly wider hand stance avoids the dead centre of the
            # two-bone arm solve while keeping the anchor on the floor.
            wrist = (0.321 if side == "L" else -0.321, 0.495, 0.028)
        return brace(self, side, wrist, pole, finger, face)
    Roller.brace = planted
    Roller.configure = configure
    Roller.place = roll
    Roller.sample_metrics = metrics
