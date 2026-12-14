"""Two constrained guide sleeves, a loaded crossbar and adjustable catch pins."""

from math import hypot, sqrt

from assemblies import RADIUS
from bar_motion import BarRig
from bar_power import window
from batch_templates import unit
from lever_frame import frame_station
from mathutils import Vector
from rigging import SIDES, palm_rotation
from studio import update


class Guided:
    """Build around the analytic path. Inspect the evaluated sliders in world space."""

    eye = (3.12, -4.77, 1.54)
    height = 2.115

    def __init__(self, scene, pose, body, ex):
        super().__init__(scene, pose, body, ex)
        self.sample(0.0)
        update()
        y = self.bar.location.y
        h = self.height
        pf = self.pf
        self.guides = {}
        self.sleeves = {}
        self.stop_z = 0.172
        for side, s in SIDES:
            x = s * 0.563
            pf.box("Smith foot", (0.095, 1.394, 0.06), (x, y, 0.03))
            for d in (-1, 1):
                pf.box(
                    "Foot bumper",
                    (0.108, 0.112, 0.03),
                    (x, y + 0.651 * d, 0.015),
                    mat="rubber",
                )
            pf.box(
                "Catch upright",
                (0.062, 0.072, h - 0.058),
                (x, y + 0.132, (h + 0.058) / 2),
            )
            pf.box("Guide cap", (0.089, 0.285, 0.067), (x, y + 0.061, h - 0.0335))
            self.guides[side] = pf.cyl("Steel guide", 0.014, h - 0.123, (x, y, h * 0.5))
            for i in range(15):
                pf.cyl(
                    "Catch pin",
                    0.009,
                    0.115,
                    (x, y + 0.092, 0.258 + i * 0.12),
                    (0, 90, 0),
                    mat="steel",
                )
            pf.cyl(
                "Stop buffer", 0.039, 0.037, (x, y, self.stop_z - 0.0185), mat="rubber"
            )
            pf.box(
                "Safety stop",
                (0.073, 0.186, 0.048),
                (x, y + 0.058, self.stop_z - 0.061),
                mat="frame_mid",
            )
            pf.cyl(
                "Stop lock",
                0.014,
                0.095,
                (x, y + 0.055, self.stop_z - 0.061),
                (0, 90, 0),
                mat="accent",
            )
            self.sleeves[side] = pf.cyl(
                "Guide bearing",
                0.036,
                0.157,
                (x, 0, 0),
                mat="frame_mid",
                parent=self.bar,
            )
            for z in [-0.069, 0.069]:
                pf.cyl(
                    "Bearing rim", 0.037, 0.012, (x, 0, z), mat="steel", parent=self.bar
                )
            pf.place_frame_bar(
                "Retracted hook",
                (x - s * 0.042, 0, 0),
                (x - s * 0.042, 0.048, 0.039),
                0.012,
                "frame_mid",
                parent=self.bar,
            )
            pf.place_frame_bar(
                "Hook tip",
                (x - s * 0.042, 0.048, 0.039),
                (x - s * 0.042, 0.064, 0.031),
                0.012,
                "frame_mid",
                parent=self.bar,
            )
        pf.box("Smith header", (1.106, 0.063, 0.067), (0, y + 0.132, h - 0.0335))
        self.sample(0.0)
        update()

    def sync_errors(self):
        result = {}
        z = []
        for side, _ in SIDES:
            point = self.sleeves[side].matrix_world.translation
            rail = self.guides[side].matrix_world.translation
            result["guide." + side] = 1000 * hypot(point.x - rail.x, point.y - rail.y)
            z.append(point.z)
        result["level"] = 1000 * abs(z[0] - z[1])
        result["stops"] = 1000 * max(
            0.0, self.stop_z + 0.0785 - min(z), max(z) + 0.0785 - (self.height - 0.067)
        )
        return result

    def camera(self, scene):
        frame_station(scene, self.eye, (0, self.bar.location.y, self.height * 0.5), 77)

    def extended_height(self, y, direction, scale=0.991):
        """Solve the bar height from reach length and the grip-to-wrist vector."""
        shift = (
            palm_rotation(self.rig, "L", self.axis("L"), direction, 1)
            @ self.offsets["L"]
        )
        sh = self.joint("upperarm01") + shift
        r = (self.p.upper_arm_len + self.p.lower_arm_len) * scale
        return sh.z + (-1 if direction.z < 0 else 1) * sqrt(
            r * r - (self.half - sh.x) ** 2 - (y - sh.y) ** 2
        )

    def pause(self):
        self.balanced = tuple(window(i, 0, 24, 54, 88) for i in range(90))
        self.poses = (1, 13, 38)


class SmithRow(Guided, BarRig):
    eye = (3.37, 4.8, 1.83)

    def setup(self):
        from upper import FreeUpper

        self.low = self.params["target"] == "lower_abdomen"
        self.supported = self.params.get("support") == "bench_chest"
        self.pause()
        if self.low:
            self.half = 0.242
        if self.supported:
            self.stand(60, 0.79, 0.14, 0.438)
            self.gear.cantilever = True
            self.chest_pad = FreeUpper.bench(self)
            self.track = self.joint("upperarm01").y + 0.026
        else:
            self.stand(45 if self.low else 56, 0.827, 0.145, 0.055)
            self.track = -0.144 if self.low else -0.229
        self.p.set_spine(head_pitch_deg=-9)

    def sample(self, u):
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=0, forward_deg=4 - 10 * u)
        sh = self.joint("upperarm01")
        y = self.track
        if not hasattr(self, "bottom"):
            self.bottom = self.extended_height(y, unit(0, -0.14, -1))
            self.top = sh.z - (0.242 if self.low else 0.186)
            if self.supported:
                update()
                pad = self.chest_pad
                n = pad.matrix_world.to_3x3() @ Vector((0, 0, 1))
                self.top = (
                    pad.location.z
                    - ((y - pad.location.y) * n.y + 0.0325 + RADIUS + 0.004) / n.z
                )
        self.bar.location = (0, y, self.bottom + (self.top - self.bottom) * u)
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                unit(0, -0.14 - (0.94 if self.low else 0.66) * u, -1),
                unit((0.49 - 0.19 * u if self.low else 0.49) * s, 1, 0.32),
            )
            if self.low:
                from bar_legs import humerus

                humerus(self.p, side, 22 * s, fore=True)
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        if not self.supported and u > 0.999:
            import numpy as np

            skin = p[ids["trunk"]]
            contact["shaft / abdomen"] = 1000 * abs(
                np.linalg.norm(
                    skin[:, 1:] - np.array(self.bar.location)[1:], axis=1
                ).min()
                - RADIUS
            )
        if self.supported:
            pad = self.chest_pad
            n = pad.matrix_world.to_3x3() @ Vector((0, 0, 1))
            gap = 1000 * (
                (pad.location - self.bar.matrix_world.translation).dot(n)
                - 0.0325
                - RADIUS
            )
            pen["shaft / bench"] = max(0, -gap)
            if u > 0.999:
                contact["shaft / bench"] = abs(gap)


def smith_template(ex):
    from smith_bar import (
        ChestPress,
        Elevation,
        HighPull,
        Hinge,
        HipDrive,
        ShoulderPress,
        SidePress,
    )
    from smith_legs import HeelLift, Split, Squat

    if ex.params.get("lower_variant") == "good_morning":
        return Squat
    return {
        "划船": SmithRow,
        "弓步/分腿蹲": Split,
        "深蹲": Squat,
        "踝部屈伸": HeelLift,
        "髋铰链": Hinge,
        "卧姿推举": ChestPress,
        "臀推/桥": HipDrive,
        "耸肩": Elevation,
        "直立划船": HighPull,
        "过头推举": SidePress
        if ex.params.get("limb_mode") == "unilateral"
        else ShoulderPress,
    }.get(ex.motion)
