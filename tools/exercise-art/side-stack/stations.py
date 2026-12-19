"""Selectorized variants; preserve the motion-v2 pose and handle solvers."""
from assemblies import Grip, RADIUS
from batch_templates import unit
from freebody import rot
from cable_lat import SplitLat
from lever_elbow import Elbow
from lever_fly import Butterfly
from lever_frame import frame_station, grip_center
from lever_press import Press
from lever_raise import Lateral
from lever_resistance import Rocker, side_pivot
from lever_rows import Row
from mathutils import Vector
from rigging import SIDES, palm_rotation

from selector import CamDrive, Tower, tie
from chassis import Seat, foot, rail, tube
from press_row import PressFrame, RowFrame


class Shared(Seat):
    def effort(self, key, *args, **kwargs):
        # Existing grip links remain on the two rocker roots. The bilateral
        # cable sockets and their towers are replaced at the pivot bearings.
        if self.plate or key not in self.levers:
            raise ValueError("Not a selectorized rocker")

    def construct(self):
        if self.plate:
            raise ValueError("This renderer never replaces a plate-loaded variant")
        self.build_chassis()
        if self.runs or set(self.levers) != {"L", "R"}:
            raise ValueError("Unexpected load path")
        xy, height, dock, stroke, self.view = self.layout_stack()
        self.tower = Tower(self.pf, xy, height, dock)
        self.drive = CamDrive(self, self.tower, stroke)
        self.runs["shared"] = self.drive
        self.tower.inspect(self.pf.scene)

    def build_chassis(self):
        super().construct()

    def camera(self, scene):
        frame_station(scene, self.view, (0, -0.12, 0.84), 78)

    def sample_metrics(self, p, ids):
        return {**self.tower.metrics(), "inputs": self.drive.inputs(), "drive": "cam",
                "full_lift_mm": 1000 * self.drive.stroke}


class SidePress(Shared, PressFrame):
    pass


class SideRow(Shared, RowFrame):
    pass


class SideElbow(Shared, Elbow):
    def configure(self):
        super().configure()
        if self.preacher:
            self.slant = 41
            self.upper = rot(-self.slant) @ unit(0, 0, -1)
            self.normal = rot(-self.slant) @ unit(0, 1, 0)

    def place(self, u):
        if self.preacher:
            self.sit(u, 12, -1, 3)
        else:
            super().place(u)

    def mount_pad(self, side, s, sh, pivot):
        super().mount_pad(side, s, sh, pivot)
        if not self.preacher or s < 0:
            return
        # The sternum sits between the two triceps rests. Extend the pad
        # across the narrower region below the elbows, clear of the ribs.
        rest = self.extra_contacts["elbow." + side][1]
        center = rest.location + Vector((0, -0.079, -0.073))
        center.x = 0
        self.pf.pad("Preacher bridge", (0.595, 0.05, 0.114), center, (-52, 0, 0))
        self.pf.box("Preacher pedestal", (0.051, 0.06, center.z - 0.026),
                    (0, center.y + 0.019, center.z / 2 - 0.003))
        tie(self.pf, (0, 0.056), (0, center.y + 0.019), 0.057)

    def build_chassis(self):
        from math import radians
        from rigging import solve
        from studio import update

        skin = self.cushion()
        pf = self.pf
        if not self.preacher:
            self.rest(skin=skin)
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            elbow = sh + self.line(s) * self.p.upper_arm_len
            self.joints[side] = elbow
            pivot = Vector((s * 0.408, elbow.y, elbow.z))
            r = self.rocker(side, pivot, radians(-self.range))
            self.hub(pivot)
            point, _, turn, pole = self.path(side, s, 0)
            solve(self.p, side, elbow + (rot(-self.start) @ self.upper) * self.p.lower_arm_len,
                  turn, pole)
            update()
            end = self.handle(r, side, s, point)
            self.sweep_arm(r, end, -0.024)
            self.mount_pad(side, s, sh, pivot)
            # The arms and elbow pads share this cradle. Attach the axle at
            # elbow height, without a separate full-height tower on each side.
            x = 0.477 * s
            tube(pf, "Elbow cradle", [(x, elbow.y, elbow.z),
                                      (x, elbow.y, elbow.z - 0.164),
                                      (0.381 * s, 0.002, 0.149), (0.355 * s, 0.031, 0.055)],
                 0.042)
            rail(pf, (s * 0.36, 0.032), (s * 0.353, elbow.y - 0.106))
            rail(pf, (s * 0.356, 0.033), (0, 0.033))
            foot(pf, s * 0.353, elbow.y - 0.095)
        if self.preacher:
            tube(pf, "Bolster bridge", [(-0.477, elbow.y, elbow.z - 0.161),
                                        (-0.656, elbow.y, elbow.z - 0.161)], 0.034)
        else:
            self.tie_in(-0.652, self.post, 0.695, 0.048)

    def layout_stack(self):
        return (-0.745, -0.231), 1.347, (-0.353, -0.217), 0.239, (5.52, -4.38, 2.016)


class SideFly(Shared, Butterfly):
    def path(self, side, s, u):
        if not self.reverse:
            return super().path(side, s, u)
        # The instructions allow both grips. Use the vertical handle option.
        if not any("对握" in t for t in self.ex.steps):
            raise ValueError("No neutral grip option")
        a = rot((self.start + self.sweep * u) * s, "Z")
        pole = a @ unit(0.227 * s, -1, -0.168)
        fore = a @ unit(-0.177 * s, -1, 0.138)
        wrist = self.joint("upperarm01", side) + self.p.upper_arm_len * pole + self.p.lower_arm_len * fore
        axis = unit(0, 0, -1)
        turn = palm_rotation(self.rig, side, axis, fore, s)
        return grip_center(self.rig, side, wrist, turn), axis, turn, pole

    def handle(self, r, side, s, point, axis):
        end = super().handle(r, side, s, point, axis)
        return point - r.anchor - axis * 0.088 if self.reverse else end

    def sample_metrics(self, p, ids):
        return {**super().sample_metrics(p, ids), "installed_grip": "neutral"}

    def build_chassis(self):
        from math import radians

        pf = self.pf
        self.rest(self.reverse, skin=self.cushion(), z=0.833, length=0.248)
        y = -0.895 if self.reverse else 0.337
        rail(pf, (0, 0.021), (0, y), 0.128)
        rail(pf, (-0.292, y), (0.292, y), 0.121)
        for s in (-1, 1):
            foot(pf, s * 0.29, y)
        pf.box("Fly mast", (0.142, 0.129, 1.504), (0, y, 0.802), bevel=0.043)
        # Single upright supports a cantilevered yoke. The shoulder bearings
        # stay coaxial with the handle arcs on the two sides.
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            pivot = Vector((sh.x, sh.y, 1.441))
            sweep = radians(self.sweep * s * (1 if self.reverse else -1))
            r = self.rocker(side, pivot, sweep, (0, 0, 1))
            tube(pf, "Cantilever", [(0, y, 1.487), (s * 0.146, y * 0.7, 1.541),
                                     (sh.x, sh.y, 1.541)], 0.044)
            pf.cyl("Swivel post", 0.057, 0.123, (sh.x, sh.y, pivot.z + 0.061))
            pf.cyl("Bearing", 0.072, 0.036, (sh.x, sh.y, pivot.z + 0.025), mat="frame_mid")
            point, axis, _, _ = self.path(side, s, 0)
            self.handle(r, side, s, point, axis)
            end = point - pivot - axis * 0.088
            reach = Vector((end.x, end.y, 0))
            tube(pf, "Fly lever", [(0, 0, 0), reach * 0.88,
                                    reach + Vector((0, 0, -0.06)), end + Vector((0, 0, 0.071))], 0.031, "frame", r.root)
            self.link(r, end + Vector((0, 0, 0.105)), end, 0.018, "steel")
            pf.cyl("Handle cuff", 0.026, 0.036, end + Vector((0, 0, 0.064)),
                   mat="frame_mid", parent=r.root)
        if self.reverse:
            tube(pf, "Mast support", [(0, self.post - 0.087, 0.347), (0, y, 0.384)])
            self.tie_in(-0.917, y, 0.365, -0.415)
        else:
            tube(pf, "Spine tie", [(0, self.post, 0.563), (0, y, 0.563)])
            self.tie_in(-0.917, y, 0.628, 0.148)

    def layout_stack(self):
        # The outer limits of both moving handles must clear the guard.
        if self.reverse:
            return (-1.014, -0.156), 1.383, (-0.28, -0.895), 0.258, (3.52, 6.305, 2.32)
        return (-1.014, -0.109), 1.383, (-0.28, 0.337), 0.258, (3.67, -6.19, 2.36)


class SideRaise(Shared, Lateral):
    def build_chassis(self):
        from math import radians
        from rigging import solve
        from studio import update

        if self.one or not self.standing:
            raise ValueError("Expected bilateral standing raise")
        pf = self.pf
        self.post = 0.332
        rail(pf, (-0.357, 0.355), (0.357, 0.355))
        pf.box("Adjustable mast", (0.134, 0.121, 0.818), (0, self.post, 0.461), bevel=0.032)
        pf.box("Height slide", (0.084, 0.068, 0.257), (0, self.post, 0.91),
               bevel=0.017, mat="steel")
        pf.box("Height collar", (0.153, 0.133, 0.061), (0, self.post, 0.852), mat="frame_mid")
        pf.cyl("Height pin", 0.024, 0.197, (0, self.post, 0.80), (0, 90, 0), "accent")
        for side, s in SIDES:
            sh = self.joint("upperarm01", side)
            self.joints[side] = sh
            pivot = Vector((sh.x, 0.206, sh.z))
            r = self.rocker(side, pivot, -s * radians(90 - self.opening), (0, 1, 0))
            foot(pf, 0.357 * s, 0.355)
            foot(pf, 0.357 * s, -0.31)
            rail(pf, (s * 0.357, 0.355), (s * 0.357, -0.31))
            tube(pf, "Shoulder fork", [(0, self.post, 1.007), (sh.x, 0.315, sh.z - 0.13),
                                       (sh.x, 0.315, sh.z)], 0.045)
            pf.cyl("Bushing", 0.056, 0.131, (sh.x, 0.273, sh.z), (90, 0, 0), "frame_mid")
            pf.cyl("Pivot bolt", 0.024, 0.196, (sh.x, 0.246, sh.z), (90, 0, 0))
            point, axis, turn, pole = self.path(side, s, 0.0)
            elbow = sh + self.p.upper_arm_len * pole
            solve(self.p, side, elbow + self.p.lower_arm_len * unit(0, -1, 0), turn, pole)
            update()
            self.handle(r, side, s, point, axis)
            pad, normal = self.support(r, side, s, sh, pole)
            outside = pad + normal * 0.044
            link = outside.copy()
            link.y = 0
            tube(pf, "Pad carrier", [(0, 0, 0), link, outside], 0.027, "frame", r.root)
            tip = point - pivot + axis * 0.089
            self.link(r, outside, tip, 0.017, "steel")
        self.tie_in(-0.676, self.post, 0.579, 0.099)

    def layout_stack(self):
        return (-0.766, -0.154), 1.352, (-0.357, -0.148), 0.239, (3.21, -6.67, 1.887)


class PulldownFrame(SplitLat):
    """Keep the original handle arc and fit closed drums instead of two leads."""
    def construct(self):
        self.pads()
        pf = self.pf
        y = -0.858
        top = Vector((self.span, -0.131, 1.499))
        bottom = Vector((self.span, -0.203, 0.985))
        z, theta = side_pivot(y, top, bottom)
        rail(pf, (-0.415, y), (0.415, y), 0.133)
        pf.box("Lat column", (0.154, 0.131, z), (0, y, z * 0.5 + 0.023), bevel=0.045)
        tube(pf, "Crosshead", [(-0.51, y, z), (0.51, y, z)], 0.056)
        self.tie_in(-0.689, y, 0.679, -0.645)
        for side, s in SIDES:
            x = s * 0.513
            pivot = (x, y, z)
            lever = Rocker(pf, pivot, (1, 0, 0), theta, "Iso arm." + side)
            self.levers[side] = lever
            root = lever.root
            foot(pf, s * 0.408, y)
            tube(pf, "Crosshead brace", [(0, y, z - 0.385), (x * 0.663, y, z)], 0.039)
            pf.cyl("Pivot", 0.067, 0.146, pivot, (0, 90, 0), "frame_mid")
            arm = Vector((0, top.y - y, top.z - z))
            tube(pf, "Pull arm", [(0, 0, 0), arm * 0.45 + Vector((0, 0, 0.113)),
                                  arm], 0.037, "frame", root)
            pf.cyl("Knuckle", 0.039, 0.063, arm, (0, 90, 0), "frame_mid", parent=root)
            point = arm + Vector((s * self.span - x, 0, 0))
            target = pf.empty("Wide grip." + side, point, parent=root)
            handle = pf.cyl("Cable grip." + side, RADIUS, 0.288,
                            arm + Vector((-s * 0.138, 0, 0)), (0, 90, 0),
                            "grip", parent=root)
            self.gear.grips[side] = Grip(target, handle, root)
            lever.track(target)


class SideSplit(Shared, PulldownFrame):
    def layout_stack(self):
        return (-0.787, -0.377), 1.39, (-0.398, -0.858), 0.308, (3.24, 6.66, 2.031)


SELECTORS = {Press: SidePress, Row: SideRow, Elbow: SideElbow, Butterfly: SideFly,
             Lateral: SideRaise, SplitLat: SideSplit}
