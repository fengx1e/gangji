"""One load, with either two enclosed cam inputs or a moving pulley."""
from math import atan2

from assemblies import line
from mathutils import Vector


def wire_error(obj, a, b):
    """Measure the ends of the evaluated scaled tube, in metres."""
    m = obj.matrix_world
    delta = m.to_3x3() @ Vector((0, 0, 0.5))
    return max((m.translation - delta - a).length, (m.translation + delta - b).length)


def tie(pf, a, b, width=0.078, z=0.036):
    """Weld a horizontal rectangular frame member between two floor points."""
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    part = pf.box("Base channel", ((dx * dx + dy * dy)**0.5 + 0.03, width, 0.058),
                  (x + dx / 2, y + dy / 2, z), bevel=0.007)
    part.rotation_euler.z = atan2(dy, dx)
    return part


class Tower:
    pitch = 0.041
    first = 0.106
    fixed = 6
    count = 13
    base = first + fixed * pitch
    stem = (count - fixed - 1) * pitch + 0.083

    def __init__(self, pf, xy, height, dock, differential=False):
        # Seated user looks down -Y. The broad stack face is always in the
        # YZ plane, pin pointing towards the seat, independent of the camera.
        self.xy = xy
        self.height = height
        yaw = 90 if xy[0] < 0 else -90
        self.root = root = pf.empty("Selector housing", (*xy, 0), (0, 0, yaw))
        self.root["selector_housing"] = True
        self.stack = pf.empty("Chosen plates", (0, 0, self.base), parent=root)
        self.stack["selector_carriage"] = True
        self.floor = pf.box("Stack shoe", (0.69, 0.22, 0.068), (0, 0, 0.048),
                            bevel=0.019, parent=root)
        tie(pf, xy, dock, 0.102, 0.073)
        # The curved, closed shell protects the guide rods. A recessed window
        # exposes the selector, the upper plates and their real lift.
        pf.box("Shield back", (0.635, 0.033, height - 0.142), (0, 0.089, height / 2),
               bevel=0.012, mat="grip", parent=root)
        for s in (-1, 1):
            pf.box("Isolator", (0.107, 0.217, 0.026), (s * 0.304, 0, 0.013),
                   mat="rubber", parent=root)
            pf.box("Side shell", (0.103, 0.229, height - 0.088),
                   (s * 0.302, 0, height * 0.5 - 0.021), bevel=0.039, parent=root)
            pf.box("Inset guard", (0.17, 0.027, height - 0.142),
                   (s * 0.201, -0.092, height / 2), bevel=0.012,
                   mat="frame_mid", parent=root)
            pf.box("Window edge", (0.014, 0.024, height - 0.212),
                   (s * 0.12, -0.102, height * 0.5 - 0.016),
                   mat="grip", bevel=0.006, parent=root)
            pf.cyl("Guide", 0.0105, height - 0.145, (s * 0.085, 0, height / 2),
                   mat="steel", parent=root)
            pf.cyl("Guide sleeve", 0.018, 0.036,
                   (s * 0.085, 0, self.stem - 0.052), mat="frame_mid", parent=self.stack)
        if differential:
            # Two leads descend through the throat above the floating wheel.
            for s in (-1, 1):
                pf.box("Split cowl", (0.268, 0.242, 0.108),
                       (s * 0.225, 0, height - 0.054), mat="frame_mid",
                       bevel=0.034, parent=root)
                pf.box("Fairlead trim", (0.224, 0.067, 0.108),
                       (0, s * 0.0875, height - 0.054), mat="frame_mid",
                       bevel=0.018, parent=root)
        else:
            pf.box("Rounded cowl", (0.718, 0.242, 0.108), (0, 0, height - 0.054),
                   mat="frame_mid", bevel=0.038, parent=root)
        pf.box("Pulley guard", (0.462, 0.033, 0.135), (0, -0.096, height - 0.148),
               mat="grip", bevel=0.012, parent=root)
        pf.box("Head inset", (0.264, 0.012, 0.055), (0, -0.11, height - 0.161),
               mat="frame_mid", bevel=0.005, parent=root)
        for dx, w in [(-0.034, 0.137), (0.081, 0.029)]:
            pf.box("Flush trim", (w, 0.005, 0.009), (dx, -0.118, height - 0.161),
                   mat="steel" if dx < 0 else "accent", bevel=0.002, parent=root)
        self.plates = []
        for i in range(self.count):
            fixed = i < self.fixed
            parent = root if fixed else self.stack
            z = self.first + i * self.pitch if fixed else (i - self.fixed) * self.pitch
            plate = pf.box("Selector leaf", (0.304, 0.143, self.pitch - 0.004),
                           (0, 0, z), mat="plate", bevel=0.006, parent=parent)
            self.plates.append(plate)
            pf.cyl("Pin socket", 0.009, 0.004, (0, -0.072, z),
                   (90, 0, 0), "rubber", parent=parent)
        pf.cyl("Lock shaft", 0.009, 0.123, (0, -0.06, 0), (90, 0, 0),
               "steel", parent=self.stack)
        self.pin = pf.cyl("Selector knob", 0.022, 0.032, (0, -0.126, 0),
                          (90, 0, 0), "accent", bevel=0.005, parent=self.stack)
        pf.cyl("Selector stem", 0.017, 0.078, (0, 0, self.stem - 0.037),
               mat="steel", parent=self.stack)
        self.differential = differential
        if differential:
            return
        # The return leg descends inside the right guard into the floor channel.
        r = 0.092
        self.head = Vector((*xy, height - 0.138))
        center = (r, 0, self.head.z)
        pf.cyl("Head sheave", r, 0.035, center, (90, 0, 0), "rubber", parent=root)
        pf.cyl("Sheave axle", 0.024, 0.070, center, (90, 0, 0), "steel", parent=root)
        pf.box("Sheave fork", (0.065, 0.054, 0.102),
               (r, 0.04, self.head.z + 0.041), mat="frame_mid", parent=root)
        pf.cyl("Enclosed return", 0.006, self.head.z - 0.04,
               (2 * r, 0, (self.head.z + 0.04) / 2), mat="cable", parent=root)
        self.draw = pf.tube_unit("Suspension", 0.006)

    def lift(self, amount):
        self.stack.location.z = self.base + amount
        if not self.differential:
            line(self.draw, self.head, Vector((*self.xy, self.stack.location.z + self.stem)))
            return [self.stack, self.draw]
        return [self.stack]

    def measured(self):
        return self.plates[self.fixed].matrix_world.translation.z - self.base

    def error(self, target):
        lift = self.measured()
        actual = self.stack.matrix_world.translation
        errors = [abs(lift - target), -lift, abs(self.pin.matrix_world.translation.z - actual.z),
                  (actual - Vector((*self.xy, self.base + lift))).length]
        for i, obj in enumerate(self.plates):
            expect = self.first + self.pitch * i + (lift if i >= self.fixed else 0)
            errors.append((obj.matrix_world.translation - Vector((*self.xy, expect))).length)
        high = actual + Vector((0, 0, self.stem))
        if self.differential:
            errors.append(high.z + 0.132 - self.height)
        else:
            errors.extend([wire_error(self.draw, self.head, high), high.z + 0.025 - self.head.z])
        return max(errors)

    def metrics(self):
        axis = self.root.matrix_world.to_3x3() @ Vector((0, -1, 0))
        inward = axis.x if self.xy[0] < 0 else -axis.x
        return {"pin_inward": round(inward, 7), "carriages": self.num_stacks, "offset_mm": round(1000 * self.xy[0], 2),
                "lift_mm": round(1000 * self.measured(), 3)}

    def inspect(self, scene):
        carriages = [o for o in scene.objects if o.get("selector_carriage") or "/ mover" in o.name]
        self.num_stacks = len(carriages)
        if carriages != [self.stack] or abs(self.xy[0]) < 0.55:
            raise ValueError("Expected one laterally offset selector carriage")
        if any(o.name.startswith(("Bumper", "Load sleeve")) for o in scene.objects):
            raise ValueError("Unexpected plate-loaded hardware")


def add_cam(pf, rocker, s):
    """A rotating flange and witness screw on the outer end of a bearing."""
    if abs(rocker.axis.z) > 0.9:
        axis, arm, depth = Vector((0, 0, 1)), Vector((s, 0, 0)), 0.130
    elif abs(rocker.axis.y) > 0.9:
        axis, arm, depth = Vector((0, 1, 0)), Vector((0, 0, -1)), 0.170
    else:
        axis, arm, depth = Vector((s, 0, 0)), Vector((0, 0, 1)), 0.106
    r = min(0.082, rocker.anchor.z - 0.009)
    for name, a, b, radius, mat in (
        ("Hub extension", 0, depth, 0.027, "steel"),
        ("Drive drum", depth - 0.009, depth + 0.027, r, "frame_mid"),
        ("Drive face", depth + 0.026, depth + 0.032, r * 0.74, "frame"),
        ("Axle plug", depth + 0.031, depth + 0.038, 0.019, "steel"),
    ):
        pf.place_frame_bar(name, a * axis, b * axis, radius, mat, rocker.root)
    mark = pf.place_frame_bar("Cam witness", (depth + 0.031) * axis + arm * (r * 0.56),
                              (depth + 0.037) * axis + arm * (r * 0.56),
                              0.008, "steel", rocker.root)
    rocker.track(mark)


class CamDrive:
    """One take-up per machine. Sealed reduction and return inside the chassis."""
    def __init__(self, machine, tower, stroke):
        self.machine = machine
        self.tower = tower
        self.draw = tower.draw
        self.rest = None
        self.stroke = stroke
        self.active = tuple(k for k in machine.levers if k == "L" or not machine.one)
        for key, r in machine.levers.items():
            add_cam(machine.pf, r, 1 if key == "L" else -1)

    def inputs(self):
        progress = {}
        for key, rocker in self.machine.levers.items():
            q = rocker.root.matrix_world.to_quaternion()
            angle = 2 * atan2(Vector((q.x, q.y, q.z)).dot(rocker.axis), q.w)
            progress[key] = angle / rocker.sweep
        return progress

    def distance(self):
        values = self.inputs()
        return self.stroke * sum(values[k] for k in self.active) / len(self.active)

    def solve(self):
        return self.tower.lift(self.distance() - self.rest)

    def error(self):
        # Compare evaluated plate and cable endpoints with the independent rep control.
        errors = [self.tower.error(self.machine.stroke * self.stroke)]
        for key, value in self.inputs().items():
            expected = self.machine.stroke if key in self.active else 0
            errors.append(abs(value - expected) * self.stroke)
        return 1000 * max(errors)
