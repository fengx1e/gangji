"""Free weights. Retain the authored joint and grip solvers and equipment colliders."""

from mathutils import Vector


def landmine():
    from bar_motion import LeverRow

    source = LeverRow.equipment

    def equipment(self):
        source(self)
        pf = self.pf
        pivot = self.pivot_at
        # The yoke is bolted to the floor. Only its socket and the bar rotate.
        for side in (-1, 1):
            pf.box(
                "Pivot cheek",
                (0.016, 0.111, 0.086),
                pivot + Vector((side * 0.068, 0, 0.016)),
                mat="frame_mid",
            )
            pf.cyl("Pivot pin", 0.018, 0.019, pivot + Vector((side * 0.081, 0, 0)), (0, 90, 0), mat="steel")
            for end in (-1, 1):
                pf.cyl(
                    "Anchor", 0.011, 0.007, pivot + Vector((side * 0.078, end * 0.101, -0.022)), mat="steel"
                )
        for name, r, length, y, mat in [
            ("Receiver", 0.041, 0.271, -0.137, "frame_mid"),
            ("Socket lip", 0.046, 0.021, -0.266, "steel"),
            ("Bushing", 0.026, 0.056, -0.30, "steel"),
        ]:
            pf.cyl(name, r, length, (0, y, 0), (90, 0, 0), mat, parent=self.bar)
        # A thick sleeve on the transverse row would change the hand radius.
        # Stop short of the grip to preserve contact with the shaft.
        plate = 1.385 if self.across else 1.921 if self.params.get("target") == "hip" else 1.804
        for sign in (-1, 1):
            pf.cyl(
                "Hub flange",
                0.060,
                0.008,
                (0, -plate + sign * 0.028, 0),
                (90, 0, 0),
                mat="steel",
                parent=self.bar,
            )
        width = 0.065 if self.params.get("target") == "hip" else 0.119
        pf.cyl(
            "Plate seat",
            0.027,
            width,
            (0, -plate + 0.021 + width / 2, 0),
            (90, 0, 0),
            mat="steel",
            parent=self.bar,
        )

    LeverRow.equipment = equipment


def bench_end():
    from bar_motion import BarRow

    def setup(self):
        self.lower = self.dead_stop = False
        # Stop the front edge just behind the heels. Feet straddle the pad.
        self.width = 0.201
        self.stand(53, 0.84, 0.145, 0.052)
        pf = self.pf
        pf.pad("Flat bench", (0.245, 1.164, 0.065), (0, 0.638, 0.4175))
        pf.box("Seat spine", (0.094, 1.074, 0.073), (0, 0.638, 0.349))
        for y in (0.277, 1.069):
            pf.box("Upright", (0.079, 0.088, 0.32), (0, y, 0.19))
            pf.box("Base", (0.487, 0.084, 0.044), (0, y, 0.023))
            for sign in (-1, 1):
                pf.box("Shoe", (0.061, 0.094, 0.05), (sign * 0.222, y, 0.025), mat="rubber")

    BarRow.setup = setup


def carry(recipe):
    from bar_carry import Carry

    source = Carry.stride

    def stride(self, u, sign):
        dy, dz = source(self, u, sign)
        return dy * recipe["stride"], dz

    Carry.stride = stride
    Carry.poses = (19, 35, 53)


def install(ex, recipe, design):
    op = recipe["tune"]
    if op == "pivot":
        landmine()
    elif op == "bench_end":
        bench_end()
    elif op == "carry":
        carry(recipe)
    elif op == "raise":
        from bar_carry import HexShrug

        # Show the setup in the animation, hold the tall phase long enough
        # to distinguish the vertical scapular movement from the pickup.
        base = HexShrug.sample

        def sample(self, u):
            src = (
                0.266 * u / 0.165
                if u < 0.165
                else (
                    0.266 + 0.468 * (u - 0.165) / 0.67 if u < 0.835 else 0.734 + 0.266 * (u - 0.835) / 0.165
                )
            )
            return base(self, src)

        HexShrug.sample = sample
        HexShrug.poses = (17, 34, 47)
    elif op == "pullover":
        from bar_overhead import Pullover

        base = Pullover.prepare

        def prepare(self):
            base(self)
            self.elbow = recipe["angle"]

        Pullover.prepare = prepare
    else:
        raise ValueError(op)
