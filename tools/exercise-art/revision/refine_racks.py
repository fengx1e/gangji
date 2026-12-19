"""Square steel pulling frame with paired bridges and separate neutral grip axes."""

from mathutils import Vector
from assemblies import RADIUS
from batch_templates import unit
from rigging import SIDES
from studio import update

from linear import box_beam


def parallel(self):
    """Use gusseted neutral handles cantilevered from a single front crossmember."""
    pf = self.pf
    z = self.height
    self.gap = 0.641
    self.frame(0.439)
    y0, y1 = -0.246, 0.109
    for y in (y0,):
        pf.box(
            "Pulling crossmember",
            (2 * self.gap + 0.068, 0.059, 0.067),
            (0, y, z),
            bevel=0.008,
            mat="frame_mid",
        )
        for s in (-1, 1):
            x = s * self.gap
            pf.box("Bridge end", (0.087, 0.092, 0.092), (x, y, z), bevel=0.011)
            pf.cyl("Bolt", 0.014, 0.105, (x, y, z), (0, 90, 0), mat="steel")
    for side, s in SIDES:
        x = s * self.span
        pf.box("Cantilever", (0.073, 0.234, 0.066), (s * self.gap, y0 * 0.5, z))
        pf.box("Handle bracket", (0.068, 0.092, 0.103), (x, y0, z - 0.016), mat="frame")
        pf.cyl("Bearing", 0.035, 0.106, (x, y0 + 0.052, z), (90, 0, 0), "steel")
        for end in (y0 + 0.115, y1):
            pf.cyl("Grip stop", 0.023, 0.017, (x, end, z), (90, 0, 0), "accent")
        grip = pf.cyl(
            "Neutral handle",
            RADIUS,
            y1 - y0 - 0.071,
            (x, (y1 + y0 + 0.073) * 0.5, z),
            rot=(90, 0, 0),
            mat="rubber",
        )
        self.anchor(side, (x, 0, z), grip, unit(0, -1, 0), unit(s * 0.044, 0, 1))
    self.rail = grip
    update()


def footings(t):
    pf = t.pf
    for post in list(pf.scene.objects):
        stem = post.name.split(".")[0]
        if stem not in ("Upright", "Support", "Post") or post.parent or post.dimensions.z < 0.55:
            continue
        x, y, _ = post.location
        sign = 1 if x > 0 else -1
        direction = -1 if y >= 0 else 1
        if stem == "Post":
            direction = -direction
        reach = 0.126 if stem == "Post" else 0.276
        box_beam(
            pf,
            "Gusset",
            Vector((x, y, 0.214)),
            Vector((x, y + reach * direction, 0.056)),
            0.043,
            0.05,
            "frame_mid",
        )
        pf.box("Foot socket", (0.087, 0.102, 0.143), (x, y, 0.126), bevel=0.009, mat="frame_mid")
        for h in (0.092, 0.153):
            pf.cyl("Mount bolt", 0.0135, 0.017, (x + sign * 0.044, y, h), (0, 90, 0), "steel")
        if stem == "Upright":
            for j in range(9):
                pf.cyl(
                    "Adjustment hole",
                    0.009,
                    0.004,
                    (x + sign * 0.035, y, 0.72 + 0.09 * j),
                    (0, 90, 0),
                    "rubber",
                )
            pf.box("Upright cap", (0.078, 0.087, 0.027), (x, y, t.height + 0.033), mat="rubber")
    update()


def install(ex, recipe, design):
    import rack_frame

    base = rack_frame.Rack
    original = base.setup

    def setup(t):
        original(t)
        footings(t)

    base.setup = setup
    if ex.key == "neutral-grip-pull-up":
        base.overhead = parallel

        def metrics(t, points, ids):
            return {"grips": {s: [list(t.handles[s][0]), list(t.handles[s][1])] for s, _ in SIDES}}

        base.sample_metrics = metrics
    if ex.key == "dead-hang":
        import rigging
        from math import sqrt

        height = base.height_for
        original_ik = rigging.solve_two_bone_ik

        def reach_ik(root, target, upper, fore, pole):
            # The general-purpose 2 mm reach reserve leaves a visible elbow
            # bend. Solve the near-extended triangle at its actual length.
            delta = target - root
            d = delta.length
            if d <= upper + fore - 0.002 or d >= upper + fore:
                return original_ik(root, target, upper, fore, pole)
            axis = delta / d
            direction = (pole - axis * pole.dot(axis)).normalized()
            length = (d * d + upper * upper - fore * fore) / (2 * d)
            return root + length * axis + direction * sqrt(max(0, upper * upper - length * length))

        rigging.solve_two_bone_ik = reach_ik

        def hanging(t, x, y, *args, **kw):
            kw["reach"] = (t.p.upper_arm_len + t.p.lower_arm_len) * 0.9993
            return height(t, x, y, *args, **kw)

        base.height_for = hanging
