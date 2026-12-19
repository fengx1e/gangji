"""Alternating seated pulls. One continuous line around a travelling sheave."""
from mathutils import Quaternion, Vector

from assemblies import line
from cable_lat import Lat
from chassis import Seat, foot, rail, tube
from cable_rig import d_grip
from lever_frame import frame_station
from rigging import SIDES
from selector import Tower, wire_error


class Lead:
    def __init__(self, rig, side, sign):
        self.rig = rig
        self.side = side
        self.sign = sign
        self.rest = None
        pf = rig.pf
        self.eye = d_grip(rig.gear, side)
        x, y, z = self.anchor = Vector((sign * rig.span, rig.line_y, 2.111))
        lane = rig.mast_y + sign * rig.radius
        high = z + 0.05
        self.guide = Vector((rig.cx, lane, z))
        head = (x, y - 0.05, z)
        rim = (rig.cx - 0.05, lane, z)
        for at, rot in ((head, (0, 90, 0)), (rim, (90, 0, 0))):
            pf.cyl("Redirect", 0.05, 0.036, at, rot, "rubber")
            pf.cyl("Sheave pin", 0.016, 0.085, at, rot, "steel")
        pf.box("Overhead beam", (0.075, y - rig.mast_y + 0.046, 0.073),
               (x, (y + rig.mast_y) / 2 - 0.025, high + 0.047), bevel=0.012)
        for s in (-1, 1):
            pf.box("Outlet fork", (0.014, 0.06, 0.123),
                   (x + s * 0.027, y - 0.05, z + 0.04), bevel=0.006)
        # Two nonintersecting routes at the rear. L is the nearer turn.
        turn = (x, lane, high)
        pf.place_frame_bar("Upper lead", (x, head[1], high), turn, 0.005, "cable")
        pf.place_frame_bar("Transfer lead", turn, (rim[0], lane, high), 0.005, "cable")
        pf.cyl("Corner fairlead", 0.035, 0.032, turn, mat="rubber")
        self.draw = pf.tube_unit("Stirrup lead." + side, 0.005)
        self.return_line = pf.tube_unit("Differential lead." + side, 0.005)

    def distance(self):
        return (self.eye.matrix_world.translation - self.anchor).length

    def delta(self):
        return self.distance() - self.rest

    def tangent(self, lift):
        p = self.guide.copy()
        p.z = self.rig.tower.base + lift + self.rig.axle_height
        return p

    def solve(self):
        lift, turn = self.rig.displacement()
        line(self.draw, self.anchor, self.eye.matrix_world.translation)
        line(self.return_line, self.guide, self.tangent(lift))
        moving = [self.draw, self.return_line]
        if self.side == "L":
            moving.extend(self.rig.tower.lift(lift))
            self.rig.wheel.rotation_quaternion = Quaternion((1, 0, 0), turn)
            moving.append(self.rig.wheel)
        return moving

    def error(self):
        tower = self.rig.tower
        end = self.eye.matrix_world.translation
        ratio_error = abs(sum(v.delta() for v in self.rig.runs.values()) - 2 * tower.measured())
        tangent = self.rig.wheel.matrix_world.translation + Vector((0, self.sign * self.rig.radius, 0))
        return 1000 * max(wire_error(self.draw, self.anchor, end), ratio_error,
                          wire_error(self.return_line, self.guide, tangent),
                          tower.error(self.rig.displacement()[0]))


class Alternating(Seat, Lat):
    cx = 0.866
    mast_y = -0.674
    radius = 0.055
    axle_height = Tower.stem + 0.067

    def construct(self):
        self.pads()
        pf = self.pf
        y = self.mast_y
        rail(pf, (-0.346, y), (0.423, y), 0.123)
        foot(pf, -0.34, y)
        tube(pf, "Mast tie", [(0, y, 0.611), (self.cx - 0.093, y - 0.25, 0.639)], 0.041)
        pf.box("Center mast", (0.099, 0.098, 2.176), (0, y, 1.108), bevel=0.016)
        pf.box("Overhead cross beam", (1.323, 0.187, 0.084), (0.295, y, 2.211), bevel=0.012)
        pf.box("Transfer fork", (0.1, 0.032, 0.151), (self.cx - 0.05, y, 2.142))
        tube(pf, "Transfer brace", [(0, y, 1.652), (self.cx * 0.56, y, 2.192)], 0.041)
        for sign in (-1, 1):
            pf.cyl("Return conduit", 0.017, 0.446, (self.cx, y + sign * self.radius, 1.633),
                   mat="frame_mid")
        self.tower = Tower(pf, (self.cx, y), 1.417, (0.413, y), differential=True)
        # Isolate the world-X axle from the selector's quarter turn.
        saddle = pf.empty("Sheave saddle", rot=(0, 0, 90), parent=self.tower.stack)
        self.wheel = pf.empty("Traveling sheave", (0, 0, self.axle_height), parent=saddle)
        self.wheel.rotation_mode = "QUATERNION"
        pf.cyl("Floating wheel", self.radius, 0.032, rot=(0, 90, 0),
               mat="rubber", parent=self.wheel)
        pf.cyl("Float axle", 0.015, 0.079, rot=(0, 90, 0), parent=self.wheel)
        pf.cyl("Float witness", 0.008, 0.037, (0, 0, 0.036), (0, 90, 0),
               mat="steel", parent=self.wheel)
        for s in (-1, 1):
            pf.place_frame_bar("Sheave hanger", (s * 0.029, 0, self.axle_height),
                               (0, 0, self.axle_height - 0.081), 0.009,
                               "frame_mid", saddle)
        self.runs = {side: Lead(self, side, s) for side, s in SIDES}
        self.tower.inspect(pf.scene)

    def displacement(self):
        left, right = self.runs["L"].delta(), self.runs["R"].delta()
        return (left + right) / 2, (left - right) / (2 * self.radius)

    def sample_metrics(self, p, ids):
        return {**self.tower.metrics(), "drive": "differential",
                "lead_mm": {k: round(run.delta() * 1000, 4) for k, run in self.runs.items()}}

    def camera(self, scene):
        frame_station(scene, (-1.735, 6.65, 2.163), (0, -0.382, 1.084), 79)
