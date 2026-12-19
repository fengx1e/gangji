"""One sprint interval. The camera follows the swimmer around the pool turn."""

from math import pi, cos
from series_pool import Cycle, Swim, STROKES, swim_arm, stroke_at
from series_rig import Vector, Y, Z, track, window, ease
from batch_templates import unit
from freebody import rot
from studio import update
from rigging import SIDES


def install(ex, recipe, design):
    def setup(self):
        Cycle.configure(self)
        self.poses = (9, 40, 68)
        self.lane = self.move(self.pf.empty("Tracking frame"))
        self.lane.rotation_mode = "QUATERNION"
        self.end = self.move(self.pf.empty("End of lane"))
        self.end.rotation_mode = "QUATERNION"
        for s in (-1, 1):
            x = 1.152 * s
            self.pf.cyl("Float line", 0.009, 2.37, (x, 0, 0.856), (90, 0, 0), mat="steel", parent=self.lane)
            for j in range(-7, 8):
                self.pf.cyl(
                    "Float",
                    0.021,
                    0.129,
                    (x, 0.156 * j, 0.856),
                    (90, 0, 0),
                    mat="frame_mid" if j % 4 else "steel",
                    segs=10,
                    parent=self.lane,
                )
        self.rim = self.pf.box(
            "Pool edge", (1.564, 0.063, 0.751), (0, -0.0315, 0.587), mat="frame_mid", parent=self.end
        )
        self.pf.box("Tile cap", (1.582, 0.091, 0.035), (0, -0.047, 0.976), mat="steel", parent=self.end)
        self.pf.box("Finish stripe", (0.106, 0.006, 0.522), (0, 0.001, 0.588), mat="grip", parent=self.end)
        self.pf.box("Finish cross", (0.389, 0.006, 0.085), (0, 0.001, 0.733), mat="grip", parent=self.end)

    def place(self, u):
        self.ankle_targets = {}
        self.turn = ease(u, 0.486, 0.707)
        self.pause = window(u, 0.258, 0.382, 0.519, 0.73)
        self.glide = window(u, 0.216, 0.342, 0.804, 0.951)
        water = 1 - self.glide
        t = 0.458 + track(u, [(0, 0), (0.335, 0.542), (0.721, 0.542), (1, 1)])
        w = 2 * pi * t
        self.trunk(
            (0, 0, 0.824 - 0.116 * self.pause),
            90 - 34 * self.pause,
            roll=water * 13 * cos(w - 1.305),
            head=-19 * self.pause,
            twist=-7 * water * cos(w - 1.305),
            shrug=5,
        )
        for k, s in SIDES:
            leg = window(u, 0.271, 0.532, 0.642, 0.797)
            thigh = rot(-97 * leg) @ unit(0.04 * s, 1, water * s * 0.152 * cos(3 * w) - 0.016)
            shin = rot(-15 * leg) @ unit(-0.063 * s, 1, water * s * 0.181 * cos(3 * w - 0.858) + 0.089)
            self.line_leg(
                k, thigh, shin, 157 + s * 7 * water * cos(3 * w - 0.858) - 76 * leg, 0.045, extra=-Z
            )

    def arms(self, u):
        from variants import patch

        left = track(
            u, [(0, 0.458), (0.34, 1), (0.402, 1.095), (0.479, 1.095), (0.651, 1), (0.713, 1), (1, 1.458)]
        )
        right = track(
            u, [(0, 0.958), (0.342, 1.5), (0.425, 1.5), (0.733, 1.957), (0.835, 1.957), (1, 1.958)]
        )
        for k, s in SIDES:
            swim_arm(self.p, k, s, stroke_at(STROKES["crawl"], left if s > 0 else right))
        update()
        rotation = rot(180 * self.turn, "Z")
        self.lane.rotation_quaternion = self.end.rotation_quaternion = rotation.to_quaternion()
        self.lane.location = rotation @ (Y * (0.178 * window(u, 0.261, 0.348, 0.692, 0.822)))
        # The lip and wall stop at the actual fingertips, then at the soles.
        # Collapse their visible span as the tracking camera leaves the end zone.
        gap = 0.394 * (1 - ease(u, 0.063, 0.337)) + 0.356 * ease(u, 0.817, 0.99)
        width = window(u, 0.03, 0.202, 0.864, 0.996)
        if u < 0.489:
            d = -float(patch(self, "hand.L")[:, 1].min()) + 0.003
            d = (1.115 + (d - 1.115) * ease(u, 0.241, 0.34)) + gap
        elif u < 0.71:
            from qa_check import geometry

            _, points = geometry(self.body)
            distance = float((points @ tuple(rotation @ (-Y))).max())
            d = max(
                distance + 0.012, track(u, [(0.489, 0.90), (0.54, 0.911), (0.625, 0.741), (0.71, 0.417)])
            )
        else:
            d = max(float(patch(self, "foot." + k)[:, 1].max()) for k, s in SIDES) + 0.003 + gap
        self.end.location = rotation @ (-Y * d)
        self.end.scale = (max(0.001, width), max(0.001, width), max(0.001, width))
        if not width:
            self.end.location = Vector((0, 0, 0.161))
            self.end.rotation_quaternion = rot(0).to_quaternion()

    Swim.configure, Swim.place, Swim.arms = setup, place, arms
