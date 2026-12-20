"""Folded fabric on the existing grip, foot and plate carriers. Units are metres."""

from props import _make_mat


def fabric(pf):
    pf.mats["cloth"] = _make_mat("Training / folded cotton", (0.018, 0.345, 0.63, 1), 0.88, spec=0.13)
    pf.mats["selvage"] = _make_mat("Training / woven band", (0.76, 0.905, 0.935, 1), 0.91, spec=0.11)


def tint(pf, obj, material="cloth"):
    obj.data.materials[0] = pf.mats[material]


def pleat(pf, obj, width, a, b):
    """Stay clear of the palm. Input offsets follow the tension axis before scaling."""
    tint(pf, obj)
    for sign in (-1, 1):
        pf.box(
            "Towel fold",
            (width * 0.55, 0.021, b - a),
            (width * 0.229 * sign, 0, (a + b) * 0.5),
            (0, 0, sign * 17),
            mat="cloth",
            bevel=0.006,
            parent=obj,
        )
    for at, length in ((0.164, 0.055), (0.256, 0.027)):
        pf.box(
            "Towel woven border",
            (width, 0.034, (b - a) * length),
            (0, 0, a + (b - a) * at),
            mat="selvage",
            bevel=0.003,
            parent=obj,
        )


def suspension(self):
    pf = self.pf
    if self.row:
        for obj in self.straps.values():
            pleat(pf, obj, 0.079, -0.135, 0.035)
        return
    for obj in list(pf.scene.objects):
        part = obj.name.split(".")[0]
        if part in ("Fold", "Drape", "Twisted towel", "Hem", "Stripe"):
            tint(pf, obj, "selvage" if part == "Stripe" else "cloth")
            if part in ("Fold", "Drape"):
                obj.scale.x = 1.36
            elif part in ("Hem", "Stripe"):
                obj.scale.x = 1.27
            if part == "Drape":
                pf.box(
                    "Towel woven border",
                    (0.084, 0.019, 0.014),
                    (0, 0, -0.029),
                    mat="selvage",
                    bevel=0.002,
                    parent=obj,
                )


def slide(self):
    pf = self.pf
    tint(pf, self.towel)
    for sign in (-1, 1):
        for x, width in ((0.187, 0.015), (0.201, 0.006)):
            pf.box(
                "Towel stitched edge",
                (width, 0.172, 0.0225),
                (sign * x, 0, 0),
                mat="selvage",
                bevel=0.003,
                parent=self.towel,
            )


def load(self):
    pf = self.pf
    if self.action == "isometric":
        for obj in self.ties.values():
            pleat(pf, obj, 0.055, -0.379, 0.242)
        tint(pf, self.under)
    elif self.action == "neck":
        for obj in self.load.children:
            if obj.name.startswith("Folded towel"):
                tint(pf, obj)
            if obj.name.startswith("Fold binding"):
                tint(pf, obj, "selvage")
    else:
        raise ValueError("Missing towel contact")


def constant_row(rig):
    from mathutils import Vector
    from rigging import SIDES

    base = rig.place

    def place(self, u):
        base(self, u)
        for side, s in SIDES:
            top = Vector((s * 0.132, -0.472, 2.101))
            _, axis, offset, turn = self.handles[side]
            pos = top + axis * 0.969
            strap = self.straps[side]
            strap.location = top + axis * ((0.969 + 0.144) / 2)
            strap.scale.z = (0.969 + 0.144) / 0.27
            self.handles[side] = pos, axis, offset, turn
            self.gear.grips[side].target.location = pos

    rig.place = place


def isometric(rig):
    from series_props import Vector, unit, SIDES, X, line
    from math import sqrt

    def arms(self, u):
        toe = self.joint("foot", "L") + Vector((0, -0.127, 0.091))
        for k, s in SIDES:
            start = toe + 0.064 * s * X
            x, z = 0.052 + s * 0.184 - start.x, 0.171 + 0.049 * u
            point = start + Vector((x, sqrt(0.64**2 - x * x - z * z), z))
            direction = (start - point).normalized()
            line(self.ties[k], start, point - 0.058 * direction)
            self.attach(k, point, direction, unit(0, -0.516, 1), unit(s * 0.513, 0.62, -1))
        line(self.under, toe - 0.064 * X, toe + 0.064 * X)

    rig.arms = arms


def install(design):
    from series_weights import Towel
    from series_props import Sliding, Load

    kind = design["rig"]
    if kind in ("row", "hang") and design["family"] == "weights":
        rig, decorate = Towel, suspension
    elif kind in ("isometric", "neck") and design["family"] == "props":
        rig, decorate = Load, load
    elif kind == "curl" and design["params"].get("towel"):
        rig, decorate = Sliding, slide
    else:
        raise ValueError("Unsupported towel assembly")
    if kind == "row":
        constant_row(rig)
    elif kind == "isometric":
        isometric(rig)
    base = rig.configure

    def configure(self):
        base(self)
        fabric(self.pf)
        decorate(self)

    rig.configure = configure
