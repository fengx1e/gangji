"""Functional training, mobility and conditioning equipment."""

from math import pi

from geometry import (
    amber,
    beam,
    black,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    gun,
    lathe,
    lime,
    material,
    rod,
    satin,
    sides,
    spindle,
    steel,
    tau,
    turn,
    vertical,
    wood,
)
from hardware import bolt, disk


def sled():
    # Low runners with upswept ends, removable handles and a vertical plate post.
    for s in sides:
        y = 0.345 * s
        box((0, y, 0.016), (1.051, 0.099, 0.032), black, 0.009, n="Skid")
        box((0, y, 0.056), (1.041, 0.089, 0.053), steel, n="Runner")
        for a in sides:
            box((0.555 * a, y, 0.048), (0.105, 0.099, 0.028), steel, 0.007, -0.519 * a, "Ski tip")
            v = 0.373 * a
            vertical(v, y, 0.11, 0.126, 0.039, steel, "Receiver")
            if a == 1:
                vertical(v, y, 0.593, 1.066, 0.023, satin, "Push pole")
                vertical(v, y, 0.959, 0.349, 0.024, dark, "Pole grip")
                vertical(v, y, 1.136, 0.021, 0.025, black, "End cap")
                vertical(v, y, 0.796, 0.013, 0.0243, lime, "Index mark")
                bolt(v, y + 0.039 * s, 0.129, 0.76)
            else:
                vertical(v, y, 0.174, 0.007, 0.025, black, "Receiver insert")
    for x in [-0.174, 0.174]:
        box((x, 0, 0.064), (0.089, 0.69, 0.066))
    box((0, 0, 0.101), (0.481, 0.61, 0.043), steel, 0.01, n="Load deck")
    vertical(0, 0, 0.352, 0.503, 0.0248, chrome, "Loading sleeve")
    vertical(0, 0, 0.597, 0.029, 0.025, dark, "Sleeve cap")
    vertical(0, 0, 0.121, 0.022, 0.12, gun, "Boss")
    for j in range(3):
        z = 0.157 + j * 0.05
        with turn((0, 0, z), (1, 0, 0), pi / 2):
            disk(0, 0, z, 1, 0.209)
    box((-0.383, 0, 0.068), (0.071, 0.665, 0.057))
    circle((-0.416, 0, 0.069), (0, 0, 1), 0.056, 0.012, satin, "Tow loop")


def tire():
    # Tractor tyre lying on its side; leave the centre visibly open.
    m = material("Tyre rubber", (0.011, 0.015, 0.02), 0.003, 0.588, 327)
    lathe(
        (0, 0, 0),
        (0, 0, 1),
        [
            (0.284, 0.017),
            (0.31, 0),
            (0.45, 0),
            (0.523, 0.021),
            (0.588, 0.073),
            (0.61, 0.123),
            (0.612, 0.318),
            (0.583, 0.374),
            (0.505, 0.409),
            (0.398, 0.422),
            (0.304, 0.418),
            (0.282, 0.407),
            (0.28, 0.383),
            (0.318, 0.376),
            (0.423, 0.375),
            (0.551, 0.331),
            (0.561, 0.109),
            (0.51, 0.061),
            (0.294, 0.047),
        ],
        m,
        "Tyre carcass",
        128,
        0.009,
    )
    for j in range(20):
        for s in sides:
            a = (j + (0.41 if s > 0 else 0)) * tau / 20
            with turn((0, 0, 0), (0, 0, 1), a):
                with turn((0.614, 0, 0.217 + 0.094 * s), (1, 0, 0), -0.654 * s):
                    box((0.614, 0, 0.217 + 0.094 * s), (0.078, 0.087, 0.229), m, 0.017, n="Chevron")
                box(
                    (0.556, 0.054, 0.216 + 0.154 * s),
                    (0.154, 0.097, 0.063),
                    m,
                    0.016,
                    s * 0.574,
                    "Shoulder lug",
                )
    for r, z in ((0.31, 0.417), (0.35, 0.418), (0.362, 0.418), (0.467, 0.415)):
        circle((0, 0, z), (0, 0, 1), r, 0.0047, dark, "Sidewall rib", 128)
    for j in range(42):
        with turn((0, 0, 0), (0, 0, 1), j * tau / 42):
            box((0.491, 0, 0.413), (0.036, 0.014, 0.006), dark, 0.003, 0.122, "Raised mark")


def hammer():
    # Blunt rectangular gym implement, as shown in the functional conditioning range.
    box((0.414, 0, 0.045), (0.098, 0.212, 0.09), steel, 0.015, n="Training head")
    for s in sides:
        box((0.414, 0.104 * s, 0.045), (0.081, 0.017, 0.078), dark, 0.007, n="Flat end")
    rod((-0.535, 0, 0.019), (0.403, 0, 0.045), 0.016, steel, 0.006, "Handle")
    rod((-0.535, 0, 0.019), (-0.253, 0, 0.0268), 0.0193, black, 0.004, "Knurl")
    for x in (-0.505, -0.494, -0.276, -0.265):
        spindle(
            (x, 0, 0.019 + 0.0277 * (x + 0.535)), (1, 0, 0.0277), 0.006, 0.0196, gun, 0.002, "Grip ring"
        )
    vertical(0.414, 0, 0.09, 0.006, 0.023, satin, "Plug")


def ladder():
    yellow = material("Orange rungs", (0.891, 0.252, 0.005), 0.009, 0.416)
    for s in sides:
        y = s * 0.204
        box((0, y, 0.003), (3.263, 0.037, 0.006), black, 0.002, n="Side strap")
        for a in sides:
            box((a * 1.605, y, 0.007), (0.081, 0.046, 0.014), dark, 0.003, n="Buckle")
            box((a * 1.604, y, 0.014), (0.031, 0.021, 0.003), satin, 0.001, n="Lock")
    for k in range(10):
        x = (k - 4.5) * 0.331
        box((x, 0, 0.01), (0.05, 0.471, 0.009), yellow, 0.004, n="Rung")
        for s in sides:
            box((x, s * 0.204, 0.015), (0.054, 0.036, 0.012), dark, 0.003, n="Webbing return")
            vertical(x, s * 0.205, 0.022, 0.003, 0.008, satin, "Rivet", 24)
            box((x, s * 0.113, 0.015), (0.005, 0.103, 0.002), amber, 0.0007, n="Mark")


def wallbars():
    for s in sides:
        y = 0.421 * s
        box((0.072, y, 1.136), (0.086, 0.077, 2.274), steel, 0.009, n="Rail")
        for j in range(12):
            z = 0.123 + j * 0.18
            cross(0.072, y, z, 0.081, 0.029, dark, "Socket")
            bolt(0.072, y + s * 0.045, z, 0.89)
        for z in (0.183, 1.202, 2.149):
            box((0.164, y, z), (0.191, 0.069, 0.067))
            box((0.247, y, z), (0.021, 0.115, 0.192), gun, 0.007, n="Wall flange")
            for zz in (z - 0.063, z + 0.063):
                spindle((0.229, y, zz), (1, 0, 0), 0.018, 0.012, satin, n="Fastener", s=6)
        beam((0.088, y, 2.236), (-0.234, y, 2.276), 0.069, 0.071)
        beam((0.081, y, 2.027), (-0.13, y, 2.263), 0.041, 0.048)
        cross(-0.209, y, 2.269, 0.107, 0.031, gun, "Upper socket")
    for j in range(12):
        cross(0.072, 0, 0.123 + j * 0.18, 0.849, 0.019, wood, "Wood rung")
    cross(-0.209, 0, 2.269, 0.873, 0.02, wood, "Offset top rung")


def hurdle():
    # One unbroken bent tube per hurdle, including low return feet.
    m = material("Safety orange", (0.85, 0.171, 0.004), 0, 0.387)
    for j in range(3):
        x = (j - 1) * 0.392
        points = [
            (x + 0.166, -0.261, 0.013),
            (x - 0.128, -0.261, 0.013),
            (x - 0.068, -0.261, 0.251),
            (x - 0.068, 0.261, 0.251),
            (x - 0.128, 0.261, 0.013),
            (x + 0.166, 0.261, 0.013),
        ]
        cord(points, 0.013, m, "Agility hurdle", rounding=0.068, steps=13)
        for s in sides:
            spindle((x + 0.139, s * 0.261, 0.014), (1, 0, 0), 0.055, 0.014, black, 0.003, "Foot tip")
            cross(x - 0.068, s * 0.197, 0.251, 0.038, 0.0135, dark, "Band")
