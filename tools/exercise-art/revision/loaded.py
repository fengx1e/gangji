"""Plate-loaded machines retain distinct horns. No stack is added to split levers."""
from mathutils import Vector

from chassis import Seat, foot, rail, tube
from linear import box_beam, X, Z
from studio import update


def collar(pf, point, side, radius=0.062):
    p = Vector(point)
    pf.cyl("Bearing surround", radius, 0.088, p, (0, 90, 0), "frame_mid", bevel=0.008)
    for s in (-1, 1):
        pf.cyl("Bearing seal", radius * 0.81, 0.013, p + X * (s*0.046),
               (0, 90, 0), "rubber", bevel=0.003)
    pf.cyl("Retainer", 0.026, 0.026, p + X * (side * 0.065), (0, 90, 0), "steel")


def adjustable(pf, point, width=0.093):
    pf.box("Adjustment sleeve", (width, 0.103, 0.126), point, mat="frame_mid", bevel=0.016)
    pf.cyl("Lock spindle", 0.013, width+0.035, point, (0, 90, 0), "steel")
    for s in (-1, 1):
        pf.cyl("Index plunger", 0.023, 0.022, Vector(point) + X * (s*(width/2+0.025)),
               (0, 90, 0), "accent", bevel=0.004)


def stand(pf, x, y, top, back, pegs=False):
    """A braced upright that supports a bearing directly over its shoe."""
    root = Vector((x, y, 0.055))
    pivot = Vector((x, y, top))
    rear = Vector((x, back, 0.055))
    box_beam(pf, "Machine column", root, pivot, 0.086, 0.113)
    box_beam(pf, "Brace", rear, pivot - Z * (top * 0.32), 0.083, 0.081, "frame_mid")
    rail(pf, root.xy, rear.xy, 0.104)
    for pos in (root, rear):
        foot(pf, pos.x, pos.y)
    if pegs and top > 0.65:
        s = 1 if x >= 0 else -1
        p = root.lerp(pivot, 0.27)
        pf.cyl("Plate storage", 0.023, 0.199, p + X * (s * 0.117), (0, 90, 0), "steel")
        pf.cyl("Rubber ring", 0.042, 0.031, p + X * (s * 0.058), (0, 90, 0), "rubber")


def high_row(machine):
    pf = machine.pf
    # The high pivot is at the front. Knee rollers must be opposite the seat.
    for side, s in (("L", 1), ("R", -1)):
        p = machine.levers[side].anchor
        stand(pf, p.x+s*0.079, p.y, p.z, p.y+0.461, True)
        collar(pf, p, s)
        tube(pf, "Upright joint", [p, p + X * (s * 0.079)], 0.049)
    if machine.high:
        rail(pf, (-0.549, p.y), (0.549, p.y), 0.101)
        adjustable(pf, (0, -0.308, 0.374))
    else:
        # The horizontal row places the pivot above the feet. Join the
        # opposite ends of the stands below the seat instead.
        y = p.y + 0.461
        rail(pf, (-0.549, y), (0.549, y), 0.101)


def supported_elbow(machine):
    pf = machine.pf
    for k, s in (("L", 1), ("R", -1)):
        p = machine.levers[k].anchor
        collar(pf, p, s)
        x = p.x + s*0.069
        stand(pf, x, p.y, p.z, p.y+0.374)
        tube(pf, "Upper joint", [p, p + X * (s*0.069)], 0.039)
        foot(pf, x, p.y-0.377)
    rail(pf, (-x, 0.092), (x, 0.092), 0.101)


def over_shoulder(machine):
    pf = machine.pf
    p = machine.levers["central"].anchor
    for s in (-1, 1):
        hub = p + X*(s*0.422)
        collar(pf, hub, s)
        stand(pf, s*0.492, p.y, p.z, p.y+0.334)
        tube(pf, "Overhead bearing", [hub, hub + X*(s*0.07)], 0.039)
        foot(pf, s*0.492, -0.479)
    rail(pf, (-0.492, 0.139), (0.492, 0.139), 0.121)


def ground(machine):
    pf = machine.pf
    for s in (-1, 1):
        p = machine.levers["L" if s > 0 else "R"].anchor
        stand(pf, s*0.498, p.y, p.z, p.y-0.316)
        foot(pf, s*0.498, -0.397)
        collar(pf, p, s)
    for y in (-0.28, 0.217):
        rail(pf, (-0.495, y), (0.495, y), 0.089)
    for s in (-1, 1):
        pf.box("Deck edging", (0.034, 0.621, 0.046),
               (s*0.325, -0.019, machine.floor - 0.023), mat="frame_mid", bevel=0.009)


def presses(machine):
    pf = machine.pf
    for side, s in (("L", 1), ("R", -1)):
        p = machine.levers[side].anchor
        x = p.x + s * 0.065
        back = p.y + (-0.437 if p.y > 0 else 0.39)
        stand(pf, x, p.y, p.z, back)
        collar(pf, p, s)
        foot(pf, x, -0.719)
    if machine.up or machine.flat:
        # Brace goes behind the back pad, behind the head on the lying bench.
        rail(pf, (-x, p.y), (x, p.y), 0.119)
        if machine.up:
            tube(pf, "Rear tie", [(-x, p.y, p.z * 0.728), (x, p.y, p.z * 0.728)], 0.049)
    else:
        rail(pf, (-x, 0.103), (x, 0.103), 0.116)


def supported(machine):
    pf = machine.pf
    p = machine.levers["central"].anchor
    # A triangulated pedestal supports a separate split foot deck and torso pad.
    collar(pf, p, 1)
    box_beam(pf, "Pivot block", Vector((0, p.y, 0.034)), p, 0.122, 0.116)
    for s in (-1, 1):
        foot(pf, s*0.253, p.y)
        foot(pf, s*0.254, -0.177)
        foot(pf, s*0.254, 0.089)
    for leg in tuple(pf.scene.objects):
        if leg.name.startswith("Saddle riser"):
            leg.scale.x *= 1.83
            leg.scale.y *= 1.83
    rail(pf, (0, 0), (0, p.y), 0.127)
    adjustable(pf, (0, p.y, max(0.148, 0.48*p.z)))


def calf_or_knee(machine):
    pf = machine.pf
    p = machine.levers["central"].anchor
    s = 1 if p.x > 0 else -1
    collar(pf, p, s)
    stand(pf, p.x, p.y, p.z, p.y+0.196 if p.y < 0 else p.y-0.192)
    rail(pf, (0, p.y), p.xy, 0.092)
    if getattr(machine, "bent", False):
        # The pelvis support is carried by the load arm. The two fixed uprights
        # carry the front grips and a second crossmember at floor level.
        rail(pf, (-0.228, -0.794), (0.228, -0.794), 0.092)
        for q in (-1, 1):
            stand(pf, q*0.228, -0.796, 0.682, -0.49)
            foot(pf, q*0.228, p.y)
    if machine.ex.key == "lyd_0519":
        rail(pf, (-0.515, p.y), (0.515, p.y), 0.131)
        for sign in (-1, 1):
            x = 0.498 * sign
            stand(pf, x, p.y, p.z, p.y-0.318)
            collar(pf, (x, p.y, p.z), sign)
            foot(pf, sign*0.315, -0.582)
        # Locking tab on the contact roller, following the selected hip pivot.
        if machine.belt:
            return
        pad = machine.pad
        pf.box("Waist buckle base", (0.144, 0.112, 0.028),
               pad.location + Z*(machine.radius+0.003), mat="rubber", bevel=0.012, parent=pad.parent)
        pf.box("Waist buckle", (0.086, 0.057, 0.014), pad.location+Z*(machine.radius+0.021),
               mat="frame_mid", bevel=0.005, parent=pad.parent)


def split_lat(machine):
    pf = machine.pf
    p = machine.levers["L"].anchor
    for sign in (-1, 1):
        x = sign * abs(p.x)
        foot(pf, x, p.y - 0.311)
        foot(pf, x, p.y + 0.764)
        stand(pf, x, p.y, p.z, p.y + 0.549)
    rail(pf, (-p.x, p.y), (p.x, p.y), 0.102)
    rail(pf, (0, p.y), (0, 0.107), 0.109)
    tube(pf, "Linking beam", [(-p.x, p.y, p.z-0.186), (p.x, p.y, p.z-0.186)], 0.044)


def belt(machine):
    pf = machine.pf
    p = machine.runs["central"].highest
    for s in (-1, 1):
        x = 0.317 * s
        stand(pf, x, p.y, p.z, p.y-0.283)
        foot(pf, s*0.302, 0.272)
        tube(pf, "Handle support", [(s*0.279, -0.791, 0.045), (s*0.273, -0.472, 0.718)], 0.027)
    tube(pf, "Top suspension", [(-0.317, p.y, p.z), (0.317, p.y, p.z)], 0.047)
    rail(pf, (-0.317, p.y), (0.317, p.y), 0.101)


def ghd(machine):
    pf = machine.pf
    cradle = next(o for o in pf.scene.objects if o.name == "Cradle")
    rear = next(o for o in pf.scene.objects if o.name == "Rear upright")
    y = rear.location.y
    a = cradle.location.copy() - Z*0.046
    b = Vector((0, y, a.z))
    box_beam(pf, "Adjustable chassis", a, b, 0.114, 0.081)
    adjustable(pf, a.lerp(b, 0.66), 0.132)
    for s in (-1, 1):
        tube(pf, "Front knee support", [(s*0.287, -0.257, 0.037), a + X*(0.16*s)], 0.036)
        foot(pf, s*0.287, -0.257)
        foot(pf, s*0.285, y+0.051)
    for y0 in (-0.257, y+0.051):
        rail(pf, (-0.299, y0), (0.299, y0))
    for i in range(6):
        pf.cyl("Reach setting", 0.007, 0.117, a.lerp(b, 0.18+0.069*i), (0, 90, 0), "grip")


def install(ex, recipe):
    import lever_frame
    import lower_station
    import rear_frame
    import pulley_body
    import sled_frame

    module, attr = {
        "lever_station": (lever_frame, "machine_template"),
        "lower_lever": (lower_station, "lower_template"),
        "posterior_support": (rear_frame, "posterior_template"),
        "cables": (pulley_body, "cable_constructor"),
        "sled_station": (sled_frame, "sled_template"),
    }[ex.asset_group]
    if recipe["design"] == "row":
        from equipment import install_iso_row
        install_iso_row(ex, recipe)
    base = getattr(module, attr)(ex)
    if recipe["design"] in ("press", "high", "legs", "wide", "elbow", "pull_over", "over_row"):
        class Upholstered(Seat, base):
            pass
        base = Upholstered

    class Machine(base):
        def construct(self):
            super().construct()
            if recipe["design"] != "ghd" and not self.plate:
                raise ValueError("Unexpected resistance for a plate machine")
            decorate = {"high": high_row, "dead": ground, "press": presses, "supported": supported,
                        "legs": calf_or_knee, "wide": split_lat, "belt": belt, "ghd": ghd,
                        "over_row": high_row, "elbow": supported_elbow, "pull_over": over_shoulder}
            if recipe["design"] != "row":
                decorate[recipe["design"]](self)
            update()
            self.loads = {}
            for k, lever in getattr(self, "levers", {}).items():
                for obj, _ in lever.marks:
                    if obj.name.startswith("Bumper"):
                        self.loads[k + "/" + obj.name] = lever.anchor, obj
            if recipe["design"] == "belt":
                self.loads = {"central/" + w.name: (None, w) for w in self.runs["central"].weights}
            if recipe["design"] != "ghd" and not self.loads:
                raise ValueError("No plate loads were tracked")

        def sample_metrics(self, points, ids):
            old = getattr(super(), "sample_metrics", None)
            metrics = old(points, ids) if old else {}
            return {**metrics, "loads": {k: [list(a) if a is not None else None,
                                               list(w.matrix_world.translation)]
                                          for k, (a, w) in self.loads.items()}}
    setattr(module, attr, lambda _: Machine)
