"""Independent alternating pulldown and overhead fly drives."""
from cable_rig import Run
from lever_resistance import horn
from mathutils import Vector
from rigging import SIDES


class HalfCarriage(Run):
    """The two top cams lift mirrored sliding horns, with no selector plates."""

    def __init__(self, pf, anchor, eye, side, sign, direction):
        self.name = "Plate lift." + side
        self.anchor = Vector(anchor)
        self.eye = eye
        self.height = anchor[2] + 0.11
        self.base = 0.302
        self.suspension = 0.012
        self.rest = None
        self.draw = pf.tube_unit(self.name + " / live cable", 0.006)
        self.back = pf.tube_unit(self.name + " / suspension", 0.005)
        x, y = sign*0.124, anchor[1] + 0.273*direction
        z = self.height - 0.089
        self.highest = Vector((x, y, z))
        self.stack = pf.empty(self.name + " / slide", (x, y, self.base))
        self.bumper = horn(pf, self.stack, (sign*0.11, 0, 0), sign, 0.181)
        pf.box("Yoke", (0.221, 0.107, 0.114), parent=self.stack, mat="frame_mid")
        pf.box("Cable tongue", (0.034, 0.037, 0.329), (0, 0, 0.163), parent=self.stack, mat="steel")
        for dx in (-0.069, 0.069):
            pf.cyl("Guide rail", 0.013, self.height-0.078, (x+dx, y, self.height/2), mat="steel")
            pf.cyl("Sleeve", 0.027, 0.174, (dx, 0, 0), parent=self.stack, mat="frame_mid")
        pf.box("Foot runner", (0.092, 0.462, 0.068), (x, y-0.136*direction, 0.036))
        pf.place_frame_bar("Overhead housing", anchor, self.highest, 0.042)
        pf.cyl("Cam guide", 0.055, 0.049, anchor, (0, 90, 0), "rubber")
        pf.cyl("Top pulley", 0.055, 0.038, self.highest, (0, 90, 0), "rubber")
        if sign == 1:
            pf.box("Slide head", (0.492, 0.122, 0.089), (0, y, z+0.051))
            pf.box("Foot", (0.48, 0.124, 0.092), (0, y, 0.047), mat="frame_mid")
            pf.box("Tie", (0.918, 0.092, 0.092), (0, anchor[1], z+0.023), mat="frame_mid")
            pf.box("Drive spine", (0.078, 0.079, z), (0, anchor[1], z/2))


def plate_fly(base):
    class Butterfly(base):
        def effort(self, key, s, plate, eye, outlet, away, **opts):
            r = self.levers[key]
            self.link(r, (0, 0, 0), eye, 0.026, "frame_mid")
            ring = self.pf.empty("Cable eye", eye, parent=r.root)
            self.pf.sphere("Knuckle", 0.026, eye, parent=r.root)
            r.track(ring)
            self.runs[key] = HalfCarriage(self.pf, outlet, ring, key, s, away[1])

    return Butterfly


def alternating(capture):
    from cable_lat import SplitLat
    from loaded import split_lat
    from pulley_body import PulleyBody

    class Alternating(SplitLat):
        def config(self):
            super().config()
            self.poses = (1, 23, 68)

        def construct(self):
            super().construct()
            split_lat(self)

        def path(self, side, s, u):
            return super().path(side, s, max(0, s*u))

        def locate(self, u, paths):
            return [self.levers[k].move(max(0, s*u)) for k, s in SIDES]

        def sync_errors(self):
            errors = PulleyBody.sync_errors(self)
            for k, s in SIDES:
                errors["rocker." + k] = self.levers[k].error(max(0, s*self.stroke))
            return errors

        def sample_metrics(self, p, ids):
            return {"gear": capture(self)}

    return Alternating
