"""Hinged lower-body & trunk machines, sliding presses, belts and assistance."""
from math import atan2

from mathutils import Vector
from assemblies import line
from lever_frame import frame_station
from selector import Tower, wire_error
from chassis import Seat, foot, rail, tube


def station(ex):
    if ex.asset_group == "bodyweight_rack":
        from rack_frame import rack_template
        base, mix = rack_template(ex), Assist
    elif ex.asset_group == "sled_station":
        from sled_frame import sled_template
        base, mix = sled_template(ex), Linear
    elif ex.asset_group == "lower_lever":
        from lower_station import lower_template
        base, mix = lower_template(ex), Pivot
    elif ex.asset_group == "lever_station":
        from lever_frame import machine_template
        base, mix = machine_template(ex), Pivot
    else:
        raise ValueError(ex.key)
    return type("Selector" + base.__name__, (mix, base), {})


class Sector:
    """A sector at the driven pivot. Its take-up follows the measured rotation."""
    def __init__(self, machine, tower, length, end):
        self.machine, self.tower = machine, tower
        self.draw = tower.draw
        self.crank = r = machine.levers["central"]
        self.length = length
        self.rest = None
        pf = machine.pf
        axis = r.axis
        if abs(axis.z) > 0.9:
            axis = -axis
            radial = Vector((1, 0, 0))
        else:
            axis = axis if tower.xy[0] > 0 else -axis
            radial = Vector((0, 0, 1))
        pt = Vector(end)
        for name, lo, hi, radius, mat in [
            ("Drive bush", 0, 0.096, 0.032, "steel"),
            ("Transmission", 0.043, 0.084, 0.081, "frame_mid"),
            ("End plate", 0.083, 0.092, 0.059, "frame"),
            ("Bolt head", 0.091, 0.099, 0.023, "steel")
        ]:
            pf.place_frame_bar(name, pt + axis * lo, pt + axis * hi, radius, mat, r.root)
        r.track(pf.place_frame_bar("Index screw", pt + axis * 0.091 + radial * 0.041,
                                  pt + axis * 0.097 + radial * 0.041, 0.008, "steel", r.root))

    def angle(self):
        r = self.crank
        q = r.root.matrix_world.to_quaternion()
        return 2 * atan2(Vector((q.x, q.y, q.z)).dot(r.axis), q.w)

    def distance(self):
        return self.length * self.angle() / self.crank.sweep

    def solve(self):
        return self.tower.lift(self.distance() - self.rest)

    def error(self):
        target = self.machine.progress("central", self.machine.stroke) * self.length
        return 1000 * max(self.tower.error(target), abs(self.distance() - target))

    def metrics(self):
        return {**self.tower.metrics(), "drive": "sector", "angle": self.angle(),
                "sweep": self.crank.sweep, "length_mm": 1000 * self.length,
                "progress": self.machine.progress("central", self.machine.stroke)}


class Pivot(Seat):
    def construct(self):
        # Retain the calculated joint and pad positions. The old long runners
        # extended to the former remote load, clear of the new cabinet.
        pf = self.pf
        box = pf.box

        def support(name, size, loc=(0, 0, 0), *args, **kwargs):
            location = loc
            if name in ("Rail", "Foot base"):
                size = (0.094, 0.687, 0.066)
                location = (location[0], 0.039, 0.037)
            elif name == "Connector":
                size = (0.099, size[1] - 0.145, 0.067)
                location = (0, location[1] - 0.0725, 0.036)
            elif name == "Crossfoot":
                for s in (-1, 1):
                    foot(pf, s * (size[0] * 0.5 - 0.024), location[1])
            return box(name, size, location, *args, **kwargs)

        pf.box = support
        try:
            super().construct()
        finally:
            pf.box = box
        if getattr(self, "prone", False) or getattr(self, "kneeling", False):
            y = -0.734 if self.prone else -0.697
            for s in (-1, 1):
                foot(pf, s * 0.252, y)
                tube(pf, "Handle gusset", [(s * 0.248, y, 0.414), (0, y + 0.242, 0.047)], 0.025)
        if self.ex.motion in ("卷腹", "背伸", "直臂下压"):
            for m in pf.scene.objects:
                if m.name.startswith(("Rail", "Foot base")):
                    for y in (-0.283, 0.36):
                        foot(pf, m.location.x, y)

    def drive(self, pivot, sweep, arm=0.241, tower_y=None, radius=0.156):
        """Compound sloping support on the passive side of the roller shaft."""
        pf = self.pf
        p = Vector(pivot)
        r = self.rocker("central", p, sweep)
        self.hub(p)
        x, y, z = p
        sign = 1 if x > 0 else -1
        shoe = x + sign * 0.032
        rail(pf, (shoe, y - 0.157), (shoe, y + 0.153))
        rail(pf, (0, y), (shoe, y))
        foot(pf, shoe, y - 0.136)
        foot(pf, shoe, y + 0.135)
        tube(pf, "Roller support", [(shoe, y + 0.043, 0.048), (shoe, y, z * 0.746),
                                      (shoe, y, z)], 0.041)
        if z > 0.922:
            tube(pf, "Column brace", [(shoe, y - 0.251, 0.048),
                                       (shoe, y + 0.016, z * 0.501)], 0.031)
            rail(pf, (shoe, y), (shoe, y - 0.265))
        self.effort("central", sign)
        return r

    def effort(self, key, sign, *args, origin=(0, 0, 0), **kwargs):
        if key != "central" or self.plate:
            raise ValueError("Expected one central sector")
        r = self.levers[key]
        p = r.anchor + Vector(origin)
        x, y, z = p
        side = 1 if x > 0.24 else -1
        width = max(0.669, abs(x) + 0.286)
        dock = (x, y)
        length = min(0.335, max(0.164, abs(r.sweep) * 0.173))
        height = 1.327
        offset = min(0.337, max(-0.365, y))
        if self.ex.asset_group == "lever_station":
            if abs(r.axis.z) > 0.9:
                dock = (0, 0.02)
                offset = -0.103
            else:
                dock = (x - 0.065, y)
                offset = -0.19 if self.ex.motion == "背伸" else 0.104
        if self.ex.motion == "髋外展/内收":
            width, offset = 0.854, 0.091
            self.eye = (5.862, -2.639, 1.536) if self.out else (3.727, -5.676, 2.077)
        elif self.ex.motion in ("踝部屈伸", "耸肩") and z > 0.985:
            height, offset = 1.527, 0.334
        elif self.ex.motion == "臀推/桥":
            height, offset = 1.201, 0.199
        xy = (width * side, offset)
        self.tower = Tower(self.pf, xy, height, dock)
        if abs(x) > 0.28:
            # Solid upper link lands on the end pillar; keep the pin accessible.
            dock_y = offset + (0.281 if y > offset else -0.281)
            a = (x + side * 0.047, y, z * 0.718)
            b = (xy[0] - side * 0.085, dock_y, z * 0.718)
            tube(self.pf, "Pivot stay", [a, b], 0.034)
            self.pf.box("Stay socket", (0.078, 0.095, 0.127), b, bevel=0.021, mat="frame_mid")
        self.runs[key] = Sector(self, self.tower, length, origin)
        self.tower.inspect(self.pf.scene)

    def sample_metrics(self, p, ids):
        return self.runs["central"].metrics()


class Routed:
    """Measure the changing exposed lead. All fixed redirects lie on the frame."""
    def __init__(self, machine, anchor, eye, tower, ratio, kind):
        self.machine, self.tower = machine, tower
        self.anchor = Vector(anchor)
        self.eye, self.ratio, self.kind = eye, ratio, kind
        self.rest, self.suspension = None, 0.014
        self.draw = machine.pf.tube_unit("Carriage lead", 0.005)
        tower.inspect(machine.pf.scene)

    def distance(self):
        return (self.eye.matrix_world.translation - self.anchor).length

    def solve(self):
        line(self.draw, self.anchor, self.eye.matrix_world.translation)
        load = (self.distance() - self.rest) * self.ratio + self.suspension
        return [self.draw, *self.tower.lift(load)]

    def error(self):
        target = (self.distance() - self.rest) * self.ratio + self.suspension
        return 1000 * max(self.tower.error(target),
                          wire_error(self.draw, self.anchor, self.eye.matrix_world.translation))

    def metrics(self):
        return {**self.tower.metrics(), "drive": self.kind,
                "eye_mm": [1000 * v for v in self.eye.matrix_world.translation],
                "guide_mm": [1000 * v for v in self.anchor], "ratio": self.ratio,
                "rest_mm": self.rest * 1000, "bias_mm": 1000 * self.suspension}


class Linear(Seat):
    def construct(self):
        if self.ex.params.get("lower_variant") != "belt":
            return super().construct()
        import sled_belt

        def belt(pf, outlet, away, title, eye, height):
            tower = Tower(pf, (-0.758, -0.622), 1.459, (-0.327, -1.072))
            tube(pf, "Under-deck conduit", [outlet, (-0.35, outlet.y, outlet.z),
                                          (-0.677, outlet.y, outlet.z)], 0.026, "frame_mid")
            pf.cyl("Belt redirect", 0.047, 0.044, outlet, mat="frame_mid")
            return Routed(self, outlet, eye, tower, 0.63, "belt")

        saved = sled_belt.Run
        sled_belt.Run = belt
        try:
            super().construct()
        finally:
            sled_belt.Run = saved

    def suspend(self, eye, outlet, away, height=1.45):
        pf = self.pf
        ox, oy, oz = outlet
        if self.flat:
            xy = (-0.728, -0.492 if self.chair_moves else -0.349)
            position = (ox, oy)
            dock = (0, -0.921 if self.chair_moves else 0.37)
        else:
            xy = (-0.867, -0.284)
            position = (ox - 0.225, oy)
            dock = position
        tower = Tower(pf, xy, 1.375, dock)
        pf.cyl("Lead pulley", 0.046, 0.048, outlet, (0, 90, 0), "rubber")
        pf.cyl("Guide boss", 0.023, 0.079, outlet, (0, 90, 0), "steel")
        tube(pf, "Guide support", [(*position, 0.04), (ox + 0.028, oy, oz)], 0.027)
        tube(pf, "Sealed return", [(*position, 0.064), (xy[0], xy[1], 0.064)], 0.026, "frame_mid")
        self.runs["central"] = Routed(self, outlet, eye, tower, 1 if self.calf else 0.69, "slide")

    def sample_metrics(self, p, ids):
        return self.runs["central"].metrics()


class Assist:
    def assist(self, dip=False):
        import rack_assist

        def counterweight(pf, anchor, away, title, eye):
            x, y, z = anchor
            # Cover the lower carriage; carry the fixed return over the near guide.
            xy = (-0.751, -0.318)
            self.tower = Tower(pf, xy, 1.485, (-0.398, -0.679))
            pf.box("Counterweight mast", (0.113, 0.112, z), (0, y - 0.149, z / 2),
                   bevel=0.023)
            tube(pf, "Assistance bridge", [(0, y, z), (0, y - 0.143, z),
                                          (xy[0], y - 0.143, z),
                                          (xy[0], y - 0.143, 1.457)], 0.043)
            pf.cyl("Carriage sheave", 0.047, 0.043, anchor, (0, 90, 0), "rubber")
            return Routed(self, anchor, eye, self.tower, 1.0, "counterweight")

        saved = rack_assist.Run
        rack_assist.Run = counterweight
        try:
            super().assist(dip)
        finally:
            rack_assist.Run = saved

    def camera(self, scene):
        frame_station(scene, (3.34, 6.833, 2.148), (0, 0.02, 1.115), 73)

    def sample_metrics(self, p, ids):
        return self.carriage.run.metrics()
