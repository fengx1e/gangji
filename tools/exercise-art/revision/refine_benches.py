"""Fit bench supports against the evaluated hands and lumbar contact surfaces."""

from mathutils import Vector
from batch_templates import unit
from freebody import spread_hand, flat_frame, rot
from qa_check import signed
from rigging import SIDES, palm_rotation, solve
from studio import update
from variants import patch


def edge_support():
    import bench_long
    from bench_long import Seated

    pad = bench_long.support
    bench_long.support = lambda t, h, w, a, b: pad(t, h, 0.468, a, b)

    def handles(t, y, h, x, depth=None):
        t.open_palm = True
        t.extra_contacts = {}
        for side, s in SIDES:
            spread_hand(t.p, side, s)
            t.extra_contacts["hand on edge." + side] = ("hand." + side, t.chest_pad)
        t.edge_z = t.height + 0.03

    def arms(t, u):
        for side, s in SIDES:
            m = rot(s * 17, "Z") @ flat_frame(s, 12)
            t.palm(
                side,
                (s * 0.226, 0.012, t.edge_z),
                unit(s * 1.91, 0.84, -0.064),
                m @ unit(0, -1, 0),
                m @ unit(0, 0, -1),
                True,
            )

    original = Seated.setup

    def setup(t):
        original(t)
        for _ in range(3):
            t.place(0)
            t.arms(0)
            t.edge_z += 0.0003 - float(signed(patch(t, "hand.L"), t.chest_pad).min())

    Seated.handles = handles
    Seated.arms = arms
    Seated.setup = setup


def prone_grip():
    from ankle import Pinch

    setup, swing = Pinch.__init__, Pinch.sample

    def sample(t, u):
        result = swing(t, u)
        if not hasattr(t, "edge_x"):
            return result
        for side, s in SIDES:
            m = rot(s * 79, "Y") @ rot(11) @ flat_frame(s, -5)
            finger, face = m @ unit(0, -1, 0), m @ unit(0, 0, -1)
            turn = palm_rotation(t.p.rig, side, finger.cross(face) * s, finger, s)
            goal = Vector((s * t.edge_x, -0.472, t.hand_height))
            solve(t.p, side, goal, turn, unit(1.18 * s, 0.71, -0.35))
        update()
        return result

    def install(t, *args):
        setup(t, *args)
        t.edge_x = 0.222
        t.hand_height = t.chest_pad.location.z + 0.019
        for side, s in SIDES:
            spread_hand(t.p, side, s)
            t.extra_contacts["palm." + side] = ("hand." + side, t.chest_pad)
        for _ in range(3):
            sample(t, 0)
            t.edge_x += 0.0006 - float(signed(patch(t, "hand.L"), t.chest_pad).min())

    Pinch.__init__, Pinch.sample = install, sample


def install(ex, recipe, design):
    key = ex.key
    if key == "single-arm-incline-lateral-raise":
        side_bench(recipe)
    elif key == "lyd_0380":
        edge_support()
    elif key == "dumbbell-leg-curl":
        prone_grip()
    elif key == "bench-dips":
        from bench_hold import Dip

        def arms(t, u):
            for side, s in SIDES:
                m = flat_frame(s, 2)
                t.palm(
                    side,
                    (s * 0.261, 0.058, t.h + t.pad),
                    unit(s * 0.761, 1, 0.046),
                    m @ unit(0, -1, 0),
                    m @ unit(0, 0, -1),
                    True,
                )

        Dip.arms = arms
    elif key == "lyd_0381":
        from bench_long import Hollow

        base, spine = Hollow.place, Hollow.spine

        def raise_legs(t, u):
            base(t, u * (1 + 0.58 * u))

        def hold(t, u):
            spine(t, min(1, u))

        Hollow.place, Hollow.spine = raise_legs, hold
    elif key == "neck-extension":
        from bench_long import Prone

        base = Prone.place

        def neck(t, u):
            base(t, 0.25 + 0.69 * u)

        Prone.place = neck
    else:
        raise ValueError(key)


def side_bench(recipe):
    from supported import Side
    from linear import box_beam

    src = Side.setup

    def setup(t):
        src(t)
        pf = t.pf
        pad = t.chest_pad
        start = pad.matrix_world @ Vector((0.351, 0, -0.105))
        end = pad.matrix_world @ Vector((-0.466, 0, -0.105))
        mount = Vector((start.x, 0, 0.058))
        x = end.x - 0.06
        box_beam(pf, "Base spine", mount, Vector((x, 0, 0.058)), 0.072, 0.069)
        for xx in (x, start.x):
            pf.box("Base crossbar", (0.082, 0.557, 0.058), (xx, 0, 0.029))
            for s in (-1, 1):
                pf.box("Foot", (0.094, 0.074, 0.069), (xx, s * 0.258, 0.0345), mat="rubber")
        brace = end.lerp(start, 0.33)
        box_beam(pf, "Angled support", Vector((end.x + 0.047, 0, 0.062)), brace, 0.056, 0.053)
        for v in (brace, start):
            pf.cyl("Back pad pin", 0.038, 0.178, v, (90, 0, 0), mat="steel")
            pf.cyl("Cap", 0.027, 0.013, v + Vector((0, -0.09, 0)), (90, 0, 0), mat="rubber")

    Side.setup = setup
