"""Soft goods and a low Nordic bench."""

from math import cos, pi, sin, sqrt

from geometry import (
    black,
    box,
    ceramic,
    circle,
    cord,
    cross,
    dark,
    edge,
    fabric,
    gun,
    lime,
    material,
    meshpart,
    ribbon,
    rod,
    satin,
    sides,
    tau,
    tube,
)
from hardware import bolt, chassis, pin, roller, seat, tread
from mathutils import Vector as V


def nordic():
    # Bench for Nordic curls. Feet are held behind the ankles, not between two GHD pads.
    chassis(-0.487, 0.496, 0.653, 0.643)
    for y in [-0.216, 0.216]:
        box((0.01, y, 0.076), (1.003, 0.062, 0.067))
        box((-0.106, y, 0.123), (0.73, 0.052, 0.06))
    box((-0.127, 0, 0.158), (0.761, 0.486, 0.04))
    seat(-0.131, 0, 0.219, 0.761, 0.496, 0.102, n="Kneeling pad")
    box((0.402, 0, 0.259), (0.093, 0.081, 0.363))
    box((0.401, 0, 0.386), (0.102, 0.094, 0.138), gun)
    box((0.391, 0, 0.26), (0.568, 0.077, 0.081))
    tread(0.316, 0, 0.283, 0.429, 0.484, -pi / 2, "Sole stop", 0.05)
    for z in [0.286, 0.316, 0.346, 0.376]:
        cross(0.402, 0, z, 0.1, 0.007, black, "Adjustment index")
    pin(0.397, -0.063, 0.364)
    box((0.327, 0, 0.483), (0.244, 0.081, 0.071))
    box((0.406, 0, 0.445), (0.063, 0.063, 0.136), satin)
    cross(0.218, 0, 0.476, 0.584, 0.023)
    for s in sides:
        roller(0.219, 0.146 * s, 0.477, 0.191, 0.074, "Heel bolster")
        cross(0.482, 0.262 * s, 0.096, 0.094, 0.059, black, "Wheel")
        bolt(0.482, 0.312 * s, 0.096)


def towel():
    cotton = material("Cotton terry", (0.022, 0.045, 0.082), 0, 0.91, 1396)
    seam = material("Cotton binding", (0.008, 0.019, 0.037), 0, 0.82, 780)

    # Fold back the near corner with a finite bend radius.
    # A low wave on the underside prevents the fold reading as rigid foam.
    def cloth(x, y):
        d = (x - y - 0.098) / sqrt(2)
        bend = 0.0098
        z = 0.0028 + 0.0004 * sin(38 * x + 9 * y)
        if d > 0:
            a = min(pi, d / bend)
            q = bend * sin(a) - max(0, d - pi * bend)
            x += (q - d) / sqrt(2)
            y -= (q - d) / sqrt(2)
            z += bend * (1 - cos(a))
            z += min(1, d / 0.054) * (0.006 * cos(68 * y + 11 * x) + 0.004 * sin(44 * x + 10 * y))
        return x, y, z

    n = 92
    verts = [
        cloth(-0.112 + 0.318 * i / n, -0.145 + 0.29 * j / n) for j in range(n + 1) for i in range(n + 1)
    ]
    faces = [(i, i + 1, i + n + 2, i + n + 1) for i in range((n + 1) * n) if i % (n + 1) < n]
    o = meshpart("Folded cotton", verts, faces, cotton, smooth=True)
    mod = o.modifiers.new("Pile", "SOLIDIFY")
    mod.thickness = 0.0046
    mod.offset = 0
    for s in sides:
        cord(
            [cloth(-0.112 + 0.318 * i / n, 0.145 * s) for i in range(n + 1)], 0.0026, seam, "Side binding"
        )
    for x in [0.151, 0.156, 0.162, 0.182, 0.186, 0.205]:
        cord([cloth(x, -0.145 + 0.29 * j / n) for j in range(n + 1)], 0.00295, seam, "End stripe")
    # In the rolled area each visible layer includes folded cloth underneath.
    pts = [(-0.111, 0, 0.004)]
    for i in range(1, 352):
        a = tau * i / 62
        r = 0.056 - 0.00129 * a
        pts.append((-0.111 - r * sin(a), 0, 0.06 - r * cos(a)))
    ribbon(pts, 0.29, 0.008, cotton, n="Rolled end")
    for s in sides:
        cord([(x, 0.145 * s, z) for x, y, z in pts], 0.0031, seam, "Hem")
    box((0.199, 0.144, 0.004), (0.017, 0.023, 0.0018), ceramic, 0.0007, n="Tag")


def zip_pull(x, y, z, a):
    rod((x, y, z), (x - 0.013, y + 0.006 * a, z - 0.011), 0.003, gun, 0.0007, "Slider")
    cord(
        [
            (x - 0.011, y + 0.006 * a, z - 0.01),
            (x - 0.023, y + 0.011 * a, z - 0.043),
            (x - 0.012, y - 0.001 * a, z - 0.013),
        ],
        0.0021,
        black,
        "Pull loop",
    )
    rod(
        (x - 0.022, y + 0.011 * a, z - 0.04),
        (x - 0.026, y + 0.016 * a, z - 0.056),
        0.0036,
        lime,
        0.001,
        "Zip pull",
    )


def bag():
    canvas = material("Ripstop", (0.024, 0.032, 0.047), 0, 0.603, 720)
    nylon = material("Pocket shell", (0.039, 0.052, 0.071), 0, 0.54, 890)
    c = (0, 0, 0.237)
    box(c, (0.208, 0.307, 0.474), canvas, 0.089, n="Pack body")
    box((0.024, 0, 0.049), (0.213, 0.311, 0.098), dark, 0.046, n="Reinforced base")
    box((-0.072, 0, 0.227), (0.149, 0.286, 0.424), nylon, 0.073, n="Front pouch")
    box((-0.121, 0, 0.225), (0.065, 0.219, 0.325), fabric, 0.031, n="Outer pocket")

    # Curved zipper channels follow the rounded corners of the shell.
    def zipper(cx, cy, cz, r, w, low, high):
        points = []
        for a in sides:
            arc = []
            for i in range(19):
                t = (pi / 2) * i / 18
                y = cy + (w - cy) * cos(t)
                z = cz + (high - cz) * sin(t)
                x = cx - sqrt(max(0, r * r - (y - cy) ** 2 - (z - cz) ** 2))
                arc.append((x, a * y, z))
            if a < 0:
                points.append((arc[0][0], a * w, low))
            points.extend(arc if a < 0 else reversed(arc))
            if a > 0:
                points.append((arc[0][0], a * w, low))
        cord(points, 0.0043, black, "Zipper tape")
        cord([(x - 0.0035, y, z) for x, y, z in points], 0.0015, gun, "Teeth")

    zipper(-0.015, 0.064, 0.385, 0.089, 0.15, 0.097, 0.47)
    zipper(-0.0735, 0.07, 0.366, 0.073, 0.133, 0.137, 0.43)
    zipper(-0.1225, 0.0785, 0.3565, 0.031, 0.099, 0.192, 0.378)
    for j in range(5):
        z = 0.124 + j * 0.043
        box((-0.155, 0.061, z), (0.006, 0.017, 0.035), dark, 0.003, n="Daisy chain")
        box((-0.159, 0.061, z + 0.016), (0.005, 0.021, 0.006), black, 0.002, n="Webbing tack")
    box((-0.155, -0.027, 0.147), (0.006, 0.053, 0.018), dark, 0.003, n="Patch")
    for s in sides:
        y = 0.075 * s
        zip_pull(-0.109, 0.017 * s, 0.431, s)
        zip_pull(-0.146, 0.023 * s, 0.379, s)
        zip_pull(-0.039, 0.149 * s, 0.344, s)
        box((0.093, 0.067 * s, 0.249), (0.056, 0.106, 0.326), dark, 0.027, n="Back pad")
        strap = [
            (0.062, y, 0.435),
            (0.116, y, 0.47),
            (0.175, y, 0.449),
            (0.205, y, 0.391),
            (0.221, y, 0.302),
            (0.182, 0.109 * s, 0.194),
        ]
        smooth = [V(strap[0])]
        for k in range(1, len(strap) - 1):
            b = V(strap[k])
            a = (b + V(strap[k - 1])) * 0.5
            c = (b + V(strap[k + 1])) * 0.5
            smooth.extend(
                a * (1 - i / 8) ** 2 + 2 * b * (i / 8) * (1 - i / 8) + c * (i / 8) ** 2 for i in range(9)
            )
        smooth.append(V(strap[-1]))
        smooth = [p for k, p in enumerate(smooth) if k == 0 or (p - smooth[k - 1]).length > 1e-5]
        strap_part = ribbon(smooth, 0.059, 0.023, canvas, n="Shoulder strap")
        # Bound the padded webbing by a circular envelope including the reinforcement.
        strap_part["contact_path"] = [*smooth[17], *smooth[-5], 0.033]
        ribbon([(x + 0.008, y, z) for x, y, z in smooth[12:]], 0.039, 0.006, dark, n="Reinforcement")
        ribbon(
            [(0.187, 0.112 * s, 0.207), (0.141, 0.118 * s, 0.129), (0.06, 0.122 * s, 0.051)],
            0.029,
            0.006,
            dark,
            n="Adjustment strap",
        )
        box((0.171, 0.113 * s, 0.177), (0.023, 0.044, 0.031), black, 0.006, n="Buckle")
        box((-0.013, 0.15 * s, 0.127), (0.134, 0.046, 0.171), dark, 0.022, n="Stretch pocket")
        box((-0.011, 0.154 * s, 0.204), (0.136, 0.047, 0.022), fabric, 0.01, n="Pocket edge")
        for z in [0.103, 0.31]:
            ribbon(
                [
                    (-0.093, 0.131 * s, z),
                    (-0.059, 0.162 * s, z),
                    (0.06, 0.164 * s, z),
                    (0.091, 0.121 * s, z),
                ],
                0.025,
                0.006,
                dark,
                (0, 0, 1),
                "Side compression",
            )
            box((-0.028, 0.165 * s, z), (0.052, 0.017, 0.032), gun, 0.006, n="Side buckle")
            box((-0.019, 0.173 * s, z), (0.016, 0.004, 0.017), black, 0.002, n="Tongue")
    cord(
        [(0.038, -0.083, 0.45), (0.049, -0.078, 0.546), (0.049, 0.078, 0.546), (0.038, 0.083, 0.45)],
        0.013,
        fabric,
        "Lifting loop",
        rounding=0.023,
    )
    box((-0.154, 0, 0.079), (0.005, 0.071, 0.01), satin, 0.002, n="Reflector")


def sand():
    # Filled cylinder with a stitched cap and lifting handles on load-bearing bands.
    outer = material("Filled canvas", (0.212, 0.036, 0.019), 0, 0.625, 470)
    z = 0.133
    cross(0, 0, z, 0.586, 0.127, outer, "Sandbag", 96, 0.046)
    for s in sides:
        y = 0.178 * s
        cross(0, 0.286 * s, z, 0.026, 0.105, dark, "End panel", 64, 0.009)
        circle((0, 0.29 * s, z), (0, 1, 0), 0.099, 0.009, black, "Piping")
        tube((0, y - 0.031, z), (0, y + 0.031, z), 0.133, 0.125, black, "Load band", 96, 0.003)
        for d in sides:
            circle((0, y + 0.026 * d, z), (0, 1, 0), 0.132, 0.0014, edge, "Seam")
        ribbon(
            [(-0.093, y, 0.215), (-0.081, y, 0.337), (0.081, y, 0.337), (0.093, y, 0.215)],
            0.029,
            0.008,
            dark,
            n="Handle strap",
        )
        rod((-0.075, y, 0.337), (0.075, y, 0.337), 0.0168, black, 0.005, "Grip")
        ribbon(
            [
                (-0.071, 0.284 * s, z),
                (-0.078, 0.374 * s, z),
                (0.078, 0.374 * s, z),
                (0.071, 0.284 * s, z),
            ],
            0.027,
            0.008,
            dark,
            (0, 0, 1),
            "End loop",
        )
        rod((-0.073, 0.374 * s, z), (0.073, 0.374 * s, z), 0.0165, black, 0.004, "End handle")
    for a in sides:
        ribbon(
            [
                (0.108 * a, -0.18, 0.19),
                (0.186 * a, -0.091, 0.2),
                (0.186 * a, 0.091, 0.2),
                (0.108 * a, 0.18, 0.19),
            ],
            0.026,
            0.008,
            dark,
            (0, 0, 1),
            "Side loop",
        )
        cross(0.186 * a, 0, 0.20, 0.165, 0.016, black, "Side grip")
