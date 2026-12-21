"""Reusable equipment assemblies and their grip/contact interfaces."""

from dataclasses import dataclass

from mathutils import Vector
from props import PropFactory

RADIUS = 0.0145
THICKNESS = 0.026


@dataclass
class Grip:
    target: object
    surface: object
    carrier: object


class Equipment:
    def __init__(self, scene):
        self.factory = PropFactory(scene)
        self.grips = {}
        self.cord = None

    def barbell(self, width):
        pf = self.factory
        bar = pf.empty("Free barbell")
        # X-aligned, verified analytic surfaces include the handle and plates.
        shaft = pf.cyl("Bar shaft", RADIUS, 1.62, rot=(0, 90, 0), parent=bar, bevel=0)
        for sign in (-1, 1):
            pf.cyl(
                f"Bar plate {sign}",
                0.132,
                0.048,
                (sign * 0.68, 0, 0),
                (0, 90, 0),
                mat="plate",
                parent=bar,
                segs=48,
            )
            pf.cyl(
                f"Bar collar {sign}",
                0.037,
                0.025,
                (sign * 0.72, 0, 0),
                (0, 90, 0),
                mat="accent",
                parent=bar,
            )
            side = "L" if sign > 0 else "R"
            target = pf.empty("Grip." + side, (sign * width / 2, 0, 0), parent=bar)
            self.grips[side] = Grip(target, shaft, bar)
        return bar

    def dumbbell(self, side, offset=0):
        pf = self.factory
        hold = pf.empty("Dumbbell." + side)
        shaft = pf.cyl(
            "Dumbbell grip." + side,
            RADIUS,
            0.118 + offset,
            (offset / 2, 0, 0),
            rot=(0, 90, 0),
            parent=hold,
            bevel=0,
        )
        for sign in (-1, 1):
            pf.cyl(
                f"Dumbbell head {side}.{sign}",
                0.049,
                0.057,
                (sign * 0.087 + max(sign, 0) * offset, 0, 0),
                (0, 90, 0),
                mat="plate",
                segs=8,
                parent=hold,
            )
            pf.cyl(
                f"Dumbbell end {side}.{sign}",
                0.024,
                0.004,
                (sign * 0.117 + max(sign, 0) * offset, 0, 0),
                (0, 90, 0),
                mat="steel",
                parent=hold,
            )
        target = pf.empty("Grip." + side, parent=hold)
        self.grips[side] = Grip(target, shaft, hold)
        return hold

    def goblet(self, overhead=False, opposing=False):
        """One vertical dumbbell with separate supports under the top bell."""
        pf = self.factory
        bell = pf.empty("Goblet dumbbell")
        half = 0.075 if opposing else 0.103
        pf.cyl("Goblet shaft", RADIUS, 2 * half - 0.029, parent=bell, mat="steel")
        upper = pf.cyl(
            "Goblet upper head",
            0.060,
            0.054,
            (0, 0, half),
            mat="plate",
            segs=12,
            parent=bell,
        )
        lower = pf.cyl(
            "Goblet lower head",
            0.044 if overhead else 0.060,
            0.054,
            (0, 0, -half),
            mat="plate",
            segs=12,
            parent=bell,
        )
        for side, sign in (("L", 1), ("R", -1)):
            socket = pf.empty(
                "Goblet palm " + side,
                (
                    sign * (0.077 if overhead else 0.071),
                    0,
                    (sign * half - 0.007) if opposing else 0.096,
                ),
                parent=bell,
            )
            self.grips[side] = Grip(
                socket, lower if opposing and sign < 0 else upper, bell
            )
        return bell

    def cable(self, side, pulley, facing_sign):
        pf = self.factory
        anchor = Vector(pulley)
        tower_origin = (anchor.x, anchor.y - 0.27, 0)
        _, stack, highest = pf.weight_stack_unit(
            "Cable tower", tower_origin, height=1.92
        )
        pf.cyl("Cable pulley", 0.055, 0.044, anchor, (0, 90, 0), mat="frame_mid")
        pf.box(
            "Pulley mount",
            (0.07, 0.25, 0.12),
            anchor + Vector((0, -0.13, 0)),
            mat="frame",
        )
        hold = pf.empty("Cable handle." + side)
        shaft = pf.cyl(
            "Cable grip." + side, RADIUS, 0.115, rot=(0, 90, 0), parent=hold, bevel=0
        )
        for sign in (-1, 1):
            pf.place_frame_bar(
                f"Handle bail {sign}",
                (sign * 0.065, 0, 0),
                (0, -facing_sign * 0.10, 0),
                0.007,
                parent=hold,
                mat="steel",
            )
        target = pf.empty("Grip." + side, parent=hold)
        tip = pf.empty("Handle swivel", (0, -facing_sign * 0.10, 0), parent=hold)
        self.cord = (
            anchor,
            tip,
            pf.tube_unit("Cable active"),
            highest,
            stack,
            pf.tube_unit("Cable tower return"),
            stack.location.z,
        )
        self.grips[side] = Grip(target, shaft, hold)

    def platform(self, height, center_y, size=(0.60, 0.39), center_x=0):
        pf = self.factory
        top = pf.pad(
            "Platform pad", (*size, 0.055), (center_x, center_y, height - 0.0275)
        )
        for side in (-1, 1):
            pf.box(
                f"Platform stand {side}",
                (0.085, 0.28, height - 0.055),
                (
                    center_x + side * min(0.21, size[0] / 2 - 0.05),
                    center_y,
                    (height - 0.055) / 2,
                ),
            )
        return top

    def chest_bench(self, on_surface, pitch):
        from math import radians

        from mathutils import Matrix

        pf = self.factory
        rot = Matrix.Rotation(radians(pitch - 90), 3, "X")
        pad = pf.pad(
            "Chest bench pad",
            (0.31, 0.34, 0.065),
            on_surface - rot @ Vector((0, 0, 0.0325)),
            rot=(pitch - 90, 0, 0),
        )
        center = pad.location
        for sign in (1,) if getattr(self, "cantilever", False) else (-1, 1):
            point = center + rot @ Vector((0, sign * 0.12, -0.05))
            pf.box(
                f"Chest bench support {sign}",
                (0.070, 0.073, point.z),
                (0, point.y, point.z / 2),
            )
            pf.box(
                f"Chest bench foot {sign}", (0.36, 0.065, 0.045), (0, point.y, 0.0225)
            )
        if getattr(self, "cantilever", False):
            self.curl_post = point.y
            pf.box("Chest runner", (0.086, 0.467, 0.053), (0, point.y - 0.063, 0.027))
            pf.box("Chest stabilizer", (0.56, 0.08, 0.046), (0, point.y - 0.272, 0.023))
        return pad


def orient_prop(obj, point, axis, normal):
    """Align holder X with the grip, Y toward the cable swivel."""
    from mathutils import Matrix

    axis = axis.normalized()
    normal = (normal - axis * axis.dot(normal)).normalized()
    rot = Matrix((axis, normal, axis.cross(normal))).transposed()
    obj.location = point
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = rot.to_quaternion()


def line(prop, a, b):
    delta = b - a
    prop.location = (a + b) / 2
    prop.rotation_mode = "QUATERNION"
    prop.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    prop.scale.z = delta.length


def high_pulldown(scene, poser, body, exercise):
    from pulldown import machine

    required = {
        "equipment": "cable",
        "body_setup": "seated",
        "grip": "pronated",
        "grip_width": "wide",
        "attachment": "lat_bar",
        "target": "upper_chest",
    }
    if (
        exercise.asset_group != "cables"
        or exercise.scene != "高位下拉机"
        or any(exercise.params.get(k) != v for k, v in required.items())
    ):
        raise ValueError(
            "This pulldown assembly currently implements the validated wide overhand station"
        )
    return machine(scene, PropFactory(scene), poser, body)
