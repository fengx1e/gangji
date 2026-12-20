"""Open-centre pin-and-pipe power rack. Fixed rails follow the authored grip locations."""

from assemblies import Equipment, RADIUS


def frame(pf, x, front, rear, top, catch, hook=None, *, small=False):
    if rear - front < 0.52 or not 0 < catch < top:
        raise ValueError("Invalid rack dimensions")
    depth, center = rear - front, (front + rear) / 2
    for sign in (-1, 1):
        post = x * sign
        pf.box("Cage skid", (0.088, depth + 0.253, 0.048), (post, center, 0.027), mat="frame_mid")
        for y in (front, rear):
            pf.box("Cage upright", (0.056, 0.056, top - 0.039), (post, y, (top + 0.039) / 2))
            pf.box("Cage cap", (0.062, 0.061, 0.021), (post, y, top + 0.002), mat="rubber")
            pf.box("Pin block", (0.070, 0.073, 0.049), (post, y, catch - 0.025), mat="frame_mid")
            pf.cyl("Locking pin", 0.012, 0.085, (post, y, catch - 0.026), (0, 90, 0), mat="accent")
            # Short adjustment markers read clearly at 360 px without oversizing the uprights.
            for hole in range(-2, 3):
                z = catch + hole * 0.079
                if hole and 0.12 < z < top - 0.064:
                    pf.cyl(
                        "Adjustment bore", 0.009, 0.057, (post, y, z), (0, 90, 0), mat="grip", bevel=0.0006
                    )
        pf.box("Top side tie", (0.055, depth, 0.054), (post, center, top - 0.049))
        pf.box("Safety beam", (0.046, depth, 0.039), (post, center, catch - 0.020), mat="frame_mid")
        pf.box(
            "Safety liner",
            (0.043, depth - 0.042, 0.009),
            (post, center, catch - 0.0045),
            mat="pad",
            bevel=0.002,
        )
        if hook is not None:
            y, z, inward = hook
            if z < catch + 0.086 or z > top - 0.061:
                raise ValueError("Hook outside upright")
            pf.box(
                "J-cup saddle",
                (0.068, 0.121, 0.024),
                (post, y - 0.019 * inward, z - 0.012 - RADIUS),
                mat="frame_mid",
            )
            pf.box("J-cup lip", (0.066, 0.018, 0.051), (post, y + 0.035 * inward, z - 0.003), mat="accent")
            pf.box(
                "J-cup clip", (0.072, 0.068, 0.071), (post, y - 0.076 * inward, z - 0.021), mat="frame_mid"
            )
    pf.cyl("Top crossbar", 0.016, 2 * x, (0, front, top - 0.054), (0, 90, 0), mat="steel")
    pf.box("Header", (2 * x, 0.044, 0.049), (0, rear, top - 0.057))
    if not small:
        for sign in (-1, 1):
            pf.cyl("Storage horn", 0.022, 0.218, (sign * (x + 0.097), rear, 0.276), (0, 90, 0), mat="steel")
            pf.cyl(
                "Storage collar", 0.041, 0.025, (sign * (x + 0.042), rear, 0.276), (0, 90, 0), mat="rubber"
            )


def without_stands(pf, parts, create):
    original = pf.box

    def box(name, *args, **kwargs):
        if name not in parts:
            return original(name, *args, **kwargs)

    pf.box = box
    try:
        create()
    finally:
        pf.box = original


def suspended():
    from rack_frame import Rack

    base = Rack.overhead

    def overhead(self):
        if not self.seated:
            raise ValueError("Expected a supported crossbar")
        self.rack_span = 0.571
        without_stands(self.pf, {"Stand", "Base", "Hook", "Hook lip"}, lambda: base(self))
        h = self.height
        frame(
            self.pf, self.rack_span, -0.753, 0.076, max(1.725, h + 0.223), h - 0.227, (0, h, -1), small=True
        )

    Rack.overhead = overhead


def incline():
    from bench_press import Elevated

    base = Elevated.mount

    def mount(self):
        without_stands(self.pf, {"Pillar", "Foot"}, lambda: base(self))
        _, y, z = self.pf.scene.objects["Supported bar"].location
        frame(self.pf, 0.514, y - 0.716, y + 0.076, 1.853, z - 0.195, (y, z, -1), small=True)
        for s in (-1, 1):
            self.pf.cyl("Bar sleeve", 0.024, 0.193, (0.651 * s, y, z), (0, 90, 0))
            self.pf.cyl("Outer stop", 0.042, 0.033, (0.576 * s, y, z), (0, 90, 0), mat="frame_mid")

    Elevated.mount = mount


def install(ex, recipe):
    kind = recipe["cage"]
    if kind == "bench":
        return bench_support()
    if kind == "fixed":
        return suspended()
    if kind == "incline":
        return incline()
    if kind == "pin":
        import bar_lifts

        bar_lifts.supports = lambda pf, z: frame(pf, 0.515, -0.61, 0.242, 1.782, z, (-0.534, 1.187, 1))
        return
    if kind not in ("shoulders", "waist", "back", "overhead"):
        raise ValueError(kind)
    base = Equipment.__init__

    def equip(self, scene):
        base(self, scene)
        z = recipe.get("safety", 0.525 if kind in ("waist", "back") else 0.71)
        h = recipe.get("peg", 0.728 if kind == "back" else 0.959 if kind == "waist" else 1.243)
        left, right = recipe.get("posts", (-0.563, 0.483) if kind != "back" else (-0.273, 0.712))
        hook = (right - 0.076, h, -1) if kind == "back" else (left + 0.076, h, 1)
        frame(self.factory, 0.551, left, right, 2.226 if kind == "overhead" else 1.922, z, hook)

    Equipment.__init__ = equip


def bench_support():
    """Fit a low combo rack to the calibrated press, without changing the lifter."""
    from bar_press import Bench

    base = Bench.calibrate

    def calibrated(t):
        base(t)
        if t.floor_back or t.ez or t.jm:
            raise ValueError("Expected an Olympic straight bar on a bench")
        pf = t.pf
        # +Y is the head end on all these benches. The upper rests are behind
        # lockout. Set spotters relative to chest height, even on a Spoto press.
        rear = max(t.start_y, t.end_y) + 0.239
        cup = t.start_z - 0.092
        safety = t.end_z - RADIUS - 0.026 - (0.044 if t.spoto else 0.0)
        span = 0.557
        reach = max(0.51, rear - min(t.start_y, t.end_y) + 0.100)
        if not 0.45 < safety < cup - 0.16 or reach > 0.625:
            raise ValueError("Unexpected rack fit")
        for s in (-1, 1):
            x = span * s
            pf.box(
                "Cage skid",
                (0.079, reach + 0.368, 0.051),
                (x, rear - reach / 2 + 0.044, 0.026),
                mat="frame_mid",
            )
            for y in (rear - reach - 0.093, rear + 0.175):
                pf.box("Rubber foot", (0.113, 0.115, 0.037), (x, y, 0.02), mat="rubber")
            pf.box("Cage upright", (0.063, 0.065, cup + 0.038), (x, rear, (cup + 0.038) / 2))
            pf.box("Cage cap", (0.069, 0.068, 0.017), (x, rear, cup + 0.046), mat="rubber")
            for i in (-2, -1, 1, 2):
                pf.cyl(
                    "Adjustment bore",
                    0.008,
                    0.065,
                    (x, rear, safety + i * 0.065),
                    (0, 90, 0),
                    mat="grip",
                    bevel=0.0006,
                )
            pf.box("Spotter sleeve", (0.078, 0.084, 0.091), (x, rear, safety - 0.046), mat="frame_mid")
            pf.cyl("Locking pin", 0.012, 0.098, (x, rear, safety - 0.041), (0, 90, 0), mat="accent")
            pf.box(
                "Safety beam", (0.05, reach, 0.042), (x, rear - reach / 2, safety - 0.029), mat="frame_mid"
            )
            pf.box(
                "Safety liner",
                (0.047, reach - 0.03, 0.009),
                (x, rear - reach / 2, safety - 0.0045),
                mat="pad",
                bevel=0.002,
            )
            pf.box("Safety stop", (0.054, 0.018, 0.073), (x, rear - reach, safety - 0.01), mat="frame_mid")
            pf.box("J-cup clip", (0.077, 0.079, 0.079), (x, rear, cup - 0.015), mat="frame_mid")
            pf.box(
                "J-cup saddle",
                (0.073, 0.112, 0.023),
                (x, rear - 0.074, cup - RADIUS - 0.0115),
                mat="frame_mid",
            )
            pf.box("J-cup lip", (0.063, 0.017, 0.050), (x, rear - 0.124, cup - 0.004), mat="accent")
        pf.box("Rack base tie", (2 * span, 0.067, 0.047), (0, rear + 0.168, 0.027), mat="frame_mid")

    Bench.calibrate = calibrated
