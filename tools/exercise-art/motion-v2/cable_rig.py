"""Cable attachments, guide rails and independent stack measurements."""

from math import atan2, degrees, radians

from assemblies import RADIUS, Grip, line, orient_prop
from batch_templates import unit
from mathutils import Vector


class Run:
    """The measured distance from the outlet to a moving eye drives its stack."""

    def __init__(self, pf, anchor, away, title, eye, height=None):
        self.name = title
        self.anchor = Vector(anchor)
        self.eye = eye
        e = Vector(away).normalized()
        self.height = max(1.76, anchor[2] + 0.129) if height is None else height
        center = Vector((anchor[0], anchor[1], 0)) + e * 0.245
        yaw = degrees(atan2(e.x, -e.y))
        root, self.stack, self.highest = pf.weight_stack_unit(
            title, center, height=self.height, width=0.42
        )
        root.rotation_euler.z = radians(yaw)
        self.base = self.stack.location.z
        for dx in (-0.174, 0.174):
            pf.cyl(
                "Carriage rail",
                0.011,
                self.height - 0.055,
                (dx, 0.113, self.height * 0.5),
                parent=root,
                mat="steel",
            )
        pf.box(
            "Cable trolley",
            (0.141, 0.121, 0.162),
            (0, 0.146, anchor[2]),
            parent=root,
            mat="frame_mid",
        )
        pf.cyl(
            "Pulley rim",
            0.06,
            0.041,
            (0, 0.206, anchor[2]),
            (0, 90, 0),
            mat="rubber",
            parent=root,
        )
        pf.cyl(
            "Pulley axle",
            0.016,
            0.064,
            (0, 0.206, anchor[2]),
            (0, 90, 0),
            mat="steel",
            parent=root,
        )
        pf.cyl(
            "Stack pin",
            0.012,
            0.072,
            (0.087, 0.084, 0.04),
            (90, 0, 0),
            mat="steel",
            parent=self.stack,
        )
        self.draw = pf.tube_unit(title + " / loaded cable", 0.005)
        self.back = pf.tube_unit(title + " / suspended stack", 0.0045)
        self.suspension = 0.012
        self.rest = None

    def distance(self):
        return (self.eye.matrix_world.translation - self.anchor).length

    def solve(self):
        end = self.eye.matrix_world.translation
        span = (end - self.anchor).length
        self.stack.location.z = self.base + self.suspension + span - self.rest
        line(self.draw, self.anchor, end)
        high = self.highest
        line(self.back, high, Vector((high.x, high.y, self.stack.location.z + 0.326)))
        return self.stack, self.draw, self.back

    def error(self):
        top = self.stack.location.z + 0.36
        stroke = self.stack.location.z - self.base
        pose = self.draw.matrix_world
        z = pose.to_3x3() @ Vector((0, 0, 0.5))
        start = (pose.translation - z - self.anchor).length
        end = (pose.translation + z - self.eye.matrix_world.translation).length
        return 1000 * max(
            abs(stroke - self.suspension - (self.distance() - self.rest)),
            start,
            end,
            -stroke,
            top - self.height,
            0.0,
        )


def shackle(pf, holder, width=0.077):
    """The grip has a clear opening before the two returns meet the eye."""
    for sign in (-1, 1):
        end = Vector((sign * width, 0, 0))
        bend = Vector((sign * width, 0.067, 0))
        pf.place_frame_bar("Handle bail", end, bend, 0.006, mat="steel", parent=holder)
        pf.place_frame_bar(
            "Handle bail", bend, (0, 0.133, 0), 0.006, mat="steel", parent=holder
        )
    return pf.empty("Swivel", (0, 0.133, 0), parent=holder)


def d_grip(gear, side):
    pf = gear.factory
    obj = pf.empty("Stirrup." + side)
    grip = pf.cyl(
        "Cable grip." + side,
        RADIUS,
        0.16,
        rot=(0, 90, 0),
        mat="rubber",
        parent=obj,
        bevel=0,
    )
    gear.grips[side] = Grip(pf.empty("Webbing target." + side, parent=obj), grip, obj)
    return shackle(pf, obj)


def bar(gear, half, parallel=False):
    pf = gear.factory
    root = pf.empty("V handle" if parallel else "Crossbar")
    if not parallel:
        rod = pf.cyl(
            "Cable grip", RADIUS, 2 * half + 0.16, rot=(0, 90, 0), parent=root, bevel=0
        )
    for side, s in (("L", 1), ("R", -1)):
        if parallel:
            rod = pf.cyl(
                "Cable grip." + side,
                RADIUS,
                0.158,
                (s * half, 0, 0),
                parent=root,
                bevel=0,
                mat="rubber",
            )
            for top in [-1, 1]:
                p = (s * half, 0, top * 0.076)
                q = (s * half, 0.058, top * 0.076)
                pf.place_frame_bar("Handle bail", p, q, 0.007, mat="steel", parent=root)
                pf.place_frame_bar(
                    "Handle bail", q, (0, 0.138, 0), 0.007, mat="steel", parent=root
                )
        else:
            pf.cyl(
                "Handle cap",
                0.019,
                0.016,
                (s * (half + 0.076), 0, 0),
                (0, 90, 0),
                mat="rubber",
                parent=root,
            )
        grip = pf.empty("Bar target." + side, (s * half, 0, 0), parent=root)
        gear.grips[side] = Grip(grip, rod, root)
    if not parallel:
        pf.cyl(
            "Bar swivel",
            0.018,
            0.05,
            (0, 0.019, 0),
            (90, 0, 0),
            mat="frame_mid",
            parent=root,
        )
    return pf.empty("Bar eye", (0, 0.138 if parallel else 0.042, 0), parent=root)


class Braid:
    """Two equal-length rope tails with independent hand frames and a shared eye."""

    def __init__(self, gear, hands, direction=1, span=0.302):
        self.hands = hands
        self.tail = {}
        self.direction = direction
        self.span = span
        pf = gear.factory
        self.eye = pf.empty("Rope ferrule")
        pf.cyl("Rope ring", 0.022, 0.042, mat="steel", parent=self.eye)
        for side, s in hands:
            obj = pf.empty("Rope end." + side)
            part = pf.cyl(
                "Cable grip." + side,
                RADIUS,
                0.157,
                rot=(0, 90, 0),
                mat="rubber",
                parent=obj,
                bevel=0,
            )
            pf.cyl(
                "Rope stop." + side,
                0.028,
                0.029,
                (-0.079 * direction, 0, 0),
                (0, 90, 0),
                mat="rubber",
                parent=obj,
                bevel=0.005,
            )
            pf.cyl(
                "Rope end plug",
                0.016,
                0.005,
                (-0.094 * direction, 0, 0),
                (0, 90, 0),
                mat="steel",
                parent=obj,
            )
            gear.grips[side] = Grip(
                pf.empty("Rope target." + side, parent=obj), part, obj
            )
            self.tail[side] = pf.tube_unit("Rope tail." + side, 0.012, "rubber")
        self.gear = gear

    def locate(self, anchor, paths):
        objs = [self.eye]
        tips = []
        for side, (center, axis, turn, pole) in paths.items():
            obj = self.gear.grips[side].carrier
            ref = unit(0, 0, 1) if abs(axis.z) < 0.92 else unit(0, 1, 0)
            orient_prop(obj, center, axis, ref)
            objs.append(obj)
            tips.append(center + axis.normalized() * (0.076 * self.direction))
        mid = (tips[0] + tips[-1]) * 0.5
        across = tips[0] - mid
        lead = anchor - mid
        if across.length > 0.00001:
            lead -= across.normalized() * lead.dot(across.normalized())
        if self.span <= across.length:
            raise ValueError("Rope ends out of reach")
        eye = mid + lead.normalized() * (self.span**2 - across.length_squared) ** 0.5
        self.eye.location = eye
        for (side, _), tip in zip(self.hands, tips, strict=True):
            line(self.tail[side], tip, eye)
            objs.append(self.tail[side])
        return objs

    def error(self):
        err = 0.0
        for side, _ in self.hands:
            obj = self.gear.grips[side].carrier
            tip = obj.matrix_world @ Vector((0.076 * self.direction, 0, 0))
            m = self.tail[side].matrix_world
            z = m.to_3x3() @ Vector((0, 0, 0.5))
            err = max(
                err,
                (m.translation - z - tip).length,
                (m.translation + z - self.eye.matrix_world.translation).length,
                abs(2 * z.length - self.span),
            )
        return 1000 * err


def skin_crossings(body, template):
    """Check cable centerlines too. A thin tube can miss every sampled vertex."""
    import bpy

    mesh = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv = mesh.matrix_world.inverted()
    lines = [run.draw for run in template.runs.values()]
    if getattr(template, "rope", None):
        lines.extend(template.rope.tail.values())
    hits = {}
    for item in lines:
        mat = inv @ item.matrix_world
        start, end = mat @ Vector((0, 0, -0.5)), mat @ Vector((0, 0, 0.5))
        ray = end - start
        hit, point, _, _ = mesh.ray_cast(start, ray.normalized(), distance=ray.length)
        if hit:
            hits[item.name] = list(mesh.matrix_world @ point)
    return hits
