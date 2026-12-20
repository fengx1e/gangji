"""Commercial cable columns. All points are in metres relative to the actual lead."""
from math import atan2, degrees, radians, cos, sin

from assemblies import line
from mathutils import Vector
from studio import update

from chassis import Seat, rail, tube
from selector import Tower, wire_error

Z = Vector((0, 0, 1))


class Column:
    """Fixed exit at the prescribed height and independent, measured take-up."""

    def __init__(self, pf, anchor, away, title, eye, dual, row=False, floor=False, stagger=0, height=0):
        self.name = title
        self.anchor, self.eye = Vector(anchor), eye
        self.dual = dual
        self.rest = None
        self.suspension = 0.012
        self.ratio = 0.5 if dual else 1.0
        # +Y of the housing points away from the athlete. Put the adjustable
        # upright near one edge to keep the pin and weight markings visible.
        e = self.away = Vector((away[0], away[1], 0)).normalized()
        side = Vector((e.y, -e.x, 0))
        foot = self.anchor.copy()
        foot.z = 0
        hand = -1 if abs(e.x) > 0.5 and e.x > 0 else 1
        if dual and abs(e.y) > 0.5:
            hand = -1 if anchor[0] > 0 else 1
        if stagger and not dual and not floor and abs(e.y) > 0.9:
            hand = 1 if e.y > 0 else -1
        else:
            stagger = 0
        if floor:
            hand = 0
            center = Vector((0, -0.653, 0))
        else:
            center = foot + e * (0.46 if stagger else 0.367) + side * ((0.217 if stagger else 0.156) * hand)
        yaw = atan2(-e.x, e.y)
        z = self.anchor.z
        h = self.height = max(2.24 if dual else 1.649 if row else 1.935, z + 0.179, height)
        xy = center.xy
        self.top = center + Z * h
        self.tower = t = Tower(pf, xy, h, (foot + e * 0.092).xy, differential=dual)
        # Face the weight window into the working bay, while the carriage
        # stays square to its rail. Mirror the two cabinets on a crossover.
        angle = yaw + radians(24 * e.x) if not floor else yaw
        if stagger:
            angle += radians(stagger * hand)
        t.root.rotation_euler.z = angle
        t.root.scale.x = 0.659 if floor else 0.757
        self.stack = t.stack
        self.base = t.base
        self.draw = pf.tube_unit(title + " / free cable", 0.005)
        frame = pf.empty("Adjustable cable rail", foot, (0, 0, degrees(yaw)))
        self.frame = frame
        self.deck = center
        # Split return leg on an actual moving pulley, two lengths of cable
        # changing for each unit of plate travel on a crossover.
        if dual:
            self.return_lines = {}
            for s in (-1, 1):
                self.return_lines[s] = pf.tube_unit("Moving sheave leg", 0.0045)
                pf.cyl("Floating fork", 0.012, 0.097,
                       (0, s * 0.032, t.stem + 0.012), mat="frame", parent=t.stack)
            pf.cyl("Moving sheave", 0.067, 0.046, (0, 0, t.stem + 0.055),
                   (90, 0, 0), "rubber", parent=t.stack)
            pf.cyl("Moving sheave axle", 0.019, 0.079, (0, 0, t.stem + 0.055),
                   (90, 0, 0), "steel", parent=t.stack)
            pf.box("Head block", (0.293, 0.151, 0.11), (0, 0, h - 0.057),
                   mat="frame_mid", bevel=0.021, parent=t.root)
            self.lead = Vector((cos(angle), sin(angle), 0)) * (0.067 * t.root.scale.x)
        if floor:
            tube(pf, "Offset pulley mount", [(0, -0.653, h - 0.064),
                                             (self.anchor.x, -0.653, h - 0.064),
                                             (self.anchor.x, self.anchor.y - 0.147, h - 0.064)],
                 0.035)
        for height in (0.048, h - 0.057):
            if stagger:
                tube(pf, "Chase", [foot + e * 0.147 + Z * height, center + Z * height], 0.05)
            else:
                pf.box("Return bridge", (0.112, 0.317, 0.089), (0, 0.253, height),
                       mat="frame", bevel=0.017, parent=frame)
        pf.box("Adjustment guide", (0.064, 0.061, h - 0.099), (0, 0.147, h / 2),
               mat="steel", bevel=0.008, parent=frame)
        for i in range(15):
            pf.cyl("Pin hole", 0.007, 0.007, (0, 0.116, 0.159 + i * (h - 0.312) / 14),
                   (90, 0, 0), "grip", parent=frame)
        # The floor-pull adapter uses the names below to move its trolley.
        pf.box("Cable trolley", (0.136, 0.132, 0.154), (0, 0.14, z), mat="frame_mid",
               bevel=0.029, parent=frame)
        pf.cyl("Pulley rim", 0.051, 0.055, (0, 0.044, z), (0, 90, 0), "rubber", parent=frame)
        pf.cyl("Pulley axle", 0.017, 0.125, (0, 0.044, z), (0, 90, 0), "steel", parent=frame)
        if not floor:
            for s in (-1, 1):
                pf.box("Pulley cheek", (0.014, 0.11, 0.075), (0.04 * s, 0.075, z),
                       (0, 0, 0), "frame", 0.006, parent=frame)
            pf.cyl("Trolley lock", 0.019, 0.017, (-hand * 0.075, 0.133, z + 0.025),
                   (0, 90, 0), "accent", parent=frame)
            length, offset = (0.712, 0.406) if stagger else (0.479, 0.301)
            pf.box("Landing", (0.601, length, 0.057), (hand * 0.119, offset, 0.035),
                   mat="frame", bevel=0.024, parent=frame)
            for s in (-1, 1):
                pf.box("Skid", (0.103, length + 0.021, 0.035), (hand * 0.119 + s * 0.257, offset, 0.018),
                       mat="rubber", bevel=0.012, parent=frame)
                if stagger:
                    continue
                pf.place_frame_bar("Rear gusset", (hand * 0.13 + 0.199 * s, 0.509, 0.048),
                                   (hand * 0.13 + 0.199 * s, 0.415, 0.454), 0.025, "frame", frame)

    def distance(self):
        return (self.eye.matrix_world.translation - self.anchor).length

    def lines(self, amount):
        for s, obj in self.return_lines.items():
            top = self.top - 0.063 * Z + s * self.lead
            end = self.deck + s * self.lead + Z * (self.base + amount + self.tower.stem + 0.055)
            yield obj, top, end

    def solve(self):
        line(self.draw, self.anchor, self.eye.matrix_world.translation)
        shift = self.suspension + self.ratio * (self.distance() - self.rest)
        parts = self.tower.lift(shift)
        if self.dual:
            for obj, a, b in self.lines(shift):
                line(obj, a, b)
                parts.append(obj)
        return [*parts, self.draw]

    def error(self):
        target = self.suspension + self.ratio * (self.distance() - self.rest)
        errors = [wire_error(self.draw, self.anchor, self.eye.matrix_world.translation),
                  self.tower.error(target)]
        if self.dual:
            errors.extend(wire_error(obj, a, b) for obj, a, b in self.lines(self.tower.measured()))
        return 1000 * max(errors)

    def metrics(self):
        return {"exit": list(self.anchor), "eye": list(self.eye.matrix_world.translation),
                "lift": self.tower.measured(), "ratio": self.ratio,
                "pin": list(self.tower.pin.matrix_world.translation)}


def bridge(pf, runs):
    a, b = (runs[k].top.copy() for k in ("L", "R"))
    if (a - b).length < 0.52:
        raise ValueError("Overlapping columns")
    if abs(a.z - b.z) > 0.01:
        raise ValueError("Unequal crossover height")
    # Raised lintel with two corner brackets. The middle remains clear of
    # the user's arms, even for overhead presses and Y raises.
    for x, y in ((a, b), (b, a)):
        pf.box("Bridge shoe", (0.186, 0.156, 0.17), x, mat="frame_mid", bevel=0.03)
        start = x - 0.25 * Z
        end = x.lerp(y, min(0.15, 0.324 / (a - b).length))
        tube(pf, "Bridge brace", [start, end + Z * 0.038], 0.032)
    top = pf.place_frame_bar("Crosshead", a+0.046*Z, b+0.046*Z, 0.06, "frame")
    top["crossover_bridge"] = True
    return top


def install(ex, recipe):
    import cable_turn
    import pulley_body
    from batch_templates import unit
    base = pulley_body.cable_constructor(ex)
    count = int(recipe["columns"])
    dual = count == 2
    if count not in (1, 2):
        raise ValueError("Use one column or a two-column crossover")
    special = ex.key == "floor-seated-underhand-single-arm-pulldown"
    row = ex.motion == "划船" and ex.params.get("body_setup") == "seated"

    from cable_pose import CablePose

    class Frame(Seat, CablePose, base):
        equal_reach = recipe.get("equal_reach",False)

        def setup(self):
            def column(pf, anchor, away, title, eye, *args, **kw):
                return Column(pf, anchor, away, title, eye, dual, row, special, recipe.get('stagger', 0),
                              recipe.get('tower_height',0))

            run, turn = pulley_body.Run, cable_turn.Run
            pulley_body.Run = cable_turn.Run = column
            try:
                super().setup()
            finally:
                pulley_body.Run, cable_turn.Run = run, turn
            if len(self.runs) != count or not all(isinstance(r, Column) for r in self.runs.values()):
                raise ValueError("Incorrect number of load paths")
            if dual:
                bridge(self.pf, self.runs)
            elif row and getattr(self, "foots", False):
                anchor = self.runs["L"].anchor
                rail(self.pf, (0, -0.875), (anchor.x, anchor.y-0.32))
            self.carriages = sum(bool(o.get("selector_carriage")) or "/ mover" in o.name for o in self.pf.scene.objects)
            self.beams = sum(bool(o.get("crossover_bridge")) for o in self.pf.scene.objects)
            if self.carriages != count or self.beams != int(dual):
                raise ValueError("Unconnected or duplicate load")
            update()

        def construct(self):
            if special:
                # Preserve the previously approved thumb-down post grip and
                # neutral cable grip. The bracket position is already offset.
                pulley_body.PulleyBody.construct(self)
                self.post_grip("R", (-0.123, -0.452, 0.54), (-0.174, -0.54),
                               axis=unit(0, 0, 1), upright=True)
                for height in (0.07, 1.695):
                    tube(self.pf, "Support bracket", [(-0.174, -0.54, height), (-0.174, -0.649, height)], 0.024)
            else:
                super().construct()
                if recipe.get("pad_frame"):
                    support_frame(self)

        def outlet(self, side):
            if special:
                return (0.19, -0.263, 1.944), (0, -1, 0)
            a, e = super().outlet(side)
            if ex.key == "machine-face-pulls":
                a = (*a[:2], 1.574)
            return a, e

        def sample_metrics(self, points, ids):
            old = getattr(super(), "sample_metrics", None)
            return {**(old(points, ids) if old else {}), "carriages": self.carriages, "bridges": self.beams,
                    "leads": {k: run.metrics() for k, run in self.runs.items()}}
    pulley_body.cable_constructor = lambda _: Frame


def support_frame(self):
    """Expose the backing and height adjuster underneath the inclined pad."""
    from freebody import rot

    frame = rot(30)
    face = self.chest_pad.location
    pf = self.pf
    pf.box(
        "Chest backplate",
        (0.227, 0.024, 0.233),
        face - frame @ Vector((0, 0.043, 0)),
        (30, 0, 0),
        mat="frame_mid",
        bevel=0.009,
    )
    center = face - frame @ Vector((0, 0.059, 0.056))
    mount = center - 0.114 * Z
    pf.box("Slide sleeve", (0.081, 0.085, 0.128), mount, mat="frame_mid", bevel=0.012)
    pf.box("Set pin", (0.117, 0.034, 0.026), mount, mat="accent", bevel=0.009)
