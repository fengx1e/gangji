"""Commercial low-pivot pressing and rowing frames, overhead and dip exceptions."""
from batch_templates import unit
from lever_frame import side_arc
from lever_press import Press
from lever_rows import Row
from mathutils import Vector
from rigging import SIDES

from chassis import foot, rail, tube


def low_axis(a, b, height):
    offset = (0.5 * (a.z + b.z) - height) * (b - a).length / (a.y - b.y)
    return side_arc(a, b, offset)


class PressFrame(Press):
    def construct(self):
        if self.flat:
            raise ValueError("This seat does not support a supine press")
        pf = self.pf
        self.rest(skin=self.cushion())
        span, y, z, top_y, top_z, offset = self.travel()
        if self.layout == "incline":
            y, z, top_y, top_z = -0.235, 0.922, -0.576, 1.139
        for side, s in SIDES:
            a = Vector((s * span, y, z))
            b = Vector((s * span, top_y, top_z))
            if self.up or self.dip:
                pivot, theta = side_arc(a, b, offset)
            else:
                pivot, theta = low_axis(a, b, 0.189 if self.layout == "incline" else 0.139)
            x = s * (0.482 if self.up else 0.442)
            pivot.x = x
            r = self.rocker(side, pivot, theta)
            self.hub(pivot)
            if self.up:
                if s > 0:
                    self.shoulder_beam(x, pivot.y, pivot.z)
            elif self.dip:
                self.dip_brace(pivot, s)
            else:
                self.low_mount(pivot)
            axis = (unit(0, 1, 0) if self.dip else unit(0, -1, 0)
                    if self.up and self.neutral else unit(0, 0, -1)
                    if self.neutral else unit(1, 0, 0))
            end = self.handle(r, side, s, a, axis, self.neutral)
            if self.up or self.dip:
                tip = Vector((0, end.y, end.z))
                tube(pf, "Rising arm", [(0, 0, 0), tip * 0.53 + Vector((0, 0, 0.119)),
                                        tip], 0.034, "frame", r.root)
                self.link(r, tip, end, 0.017, "steel")
                pf.cyl("End bearing", 0.04, 0.073, tip, (0, 90, 0), "frame_mid",
                       bevel=0.008, parent=r.root)
            else:
                self.sweep_arm(r, end, -0.116 if self.layout != "decline" else -0.075)
        if self.one:
            self.seat_handle()

    def shoulder_beam(self, x, y, z):
        pf = self.pf
        rail(pf, (0, 0.116), (0, y + 0.047), 0.161)
        foot(pf, 0, y)
        tube(pf, "Shoulder mast", [(0, y, 0.056), (0, y - 0.071, z * 0.43),
                                    (0, y, z)], 0.065)
        tube(pf, "Shoulder yoke", [(-x, y, z), (x, y, z)], 0.056)
        for s in (-1, 1):
            tube(pf, "Mast gusset", [(0, y - 0.031, z - 0.317),
                                      (s * 0.247, y, z)], 0.036)
        tube(pf, "Spine tie", [(0, self.post, 0.86), (0, y, 0.86)], 0.046)

    def dip_brace(self, pivot, s):
        pf = self.pf
        x, y, z = pivot
        outer = x + s * 0.064
        tube(pf, "Dip strut", [(outer, y, z), (outer, y + 0.175, 0.087),
                                (outer, y + 0.313, 0.055)], 0.041)
        rail(pf, (outer, y - 0.032), (outer, y + 0.292))
        foot(pf, outer, y)
        if s > 0:
            rail(pf, (-outer, y + 0.06), (outer, y + 0.06))
            rail(pf, (0, y), (0, 0), 0.118)

    def layout_stack(self):
        sign = 1 if self.one else -1
        x = 0.776 * sign
        if self.up:
            self.tie_in(sign * 0.68, self.post, 0.73, 0.161)
            return (x, -0.094), 1.442, (0.12 * sign, 0.129), 0.29, (-3.81 * sign, -6.29, 1.845)
        if self.dip:
            self.tie_in(-0.659, self.post, 0.659, 0.059)
            return (-0.752, -0.205), 1.327, (0, 0.135), 0.252, (5.55, -4.79, 1.93)
        self.tie_in(0.659 * sign, self.post, 0.752, 0.028)
        return (0.749 * sign, -0.242), 1.389, (0.287 * sign, 0.126), 0.244, (
            -4.52 * sign, -5.51, 2.081)


class RowFrame(Row):
    def construct(self):
        if self.high or self.one:
            raise ValueError("Expected two-handed chest-supported row")
        self.rest(True, skin=self.cushion())
        for side, s in SIDES:
            a = Vector((self.span * s, -0.628, 0.832))
            b = Vector((a.x, -0.196 if self.low else -0.211, 0.738 if self.low else 0.832))
            pivot, theta = low_axis(a, b, 0.153)
            pivot.x = 0.434 * s
            r = self.rocker(side, pivot, theta)
            self.hub(pivot)
            self.low_mount(pivot)
            grip = unit(0, 0, -1) if self.neutral else unit(1, 0, 0)
            end = self.handle(r, side, s, a, grip, self.neutral)
            self.sweep_arm(r, end, -0.119)

    def layout_stack(self):
        # Continue the central keel beyond the toes. The transverse tube
        # returns along the outside of the foot, below the moving lever.
        rail(self.pf, (0, self.post - 0.092), (0, -0.678))
        rail(self.pf, (0, -0.678), (-0.566, -0.678))
        rail(self.pf, (-0.566, -0.678), (-0.737, -0.426))
        foot(self.pf, 0, -0.678)
        return (-0.737, -0.163), 1.366, (-0.402, -0.158), 0.273, (5.365, 4.535, 2.128)
