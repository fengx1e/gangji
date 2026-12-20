"""Webbing, hanging equipment, chains and suspension attachments."""

from math import cos, pi, sin, sqrt

from geometry import (
    black,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    edge,
    fabric,
    gun,
    leather,
    lime,
    material,
    ribbon,
    rod,
    satin,
    sides,
    turn,
    wood,
)
from mathutils import Vector as V


def buckle(p, w=0.052, h=0.061):
    x, y, z = p
    cord(
        [
            (x, y - w / 2, z - h / 2),
            (x, y - w / 2, z + h / 2),
            (x, y + w / 2, z + h / 2),
            (x, y + w / 2, z - h / 2),
        ],
        0.005,
        gun,
        "Buckle",
        True,
        0.009,
    )
    cross(x, y, z, w + 0.003, 0.007, satin, "Clamp bar")
    box((x - 0.006, y, z + 0.002), (0.016, w * 0.69, 0.024), dark, 0.004, n="Buckle tab")
    box((x - 0.014, y, z), (0.003, w * 0.42, 0.004), lime, 0.001, n="Latch mark")


def carabiner(p, w=0.044, h=0.088):
    x, y, z = p
    cord(
        [
            (x, y - w * 0.39, z + h * 0.5),
            (x, y + w * 0.47, z + h * 0.5),
            (x, y + w * 0.35, z - h * 0.48),
            (x, y - 0.12 * w, z - h * 0.5),
            (x, y - w * 0.52, z + 0.059 * h),
        ],
        0.005,
        gun,
        "Carabiner",
        True,
        0.022,
    )
    rod((x, y - w * 0.523, z + h * 0.037), (x, y - 0.305 * w, z - h * 0.278), 0.0067, gun, 0.001, "Gate")


def rings():
    for s in sides:
        y = 0.246 * s
        with turn((0, y, 0), (0, 0, 1), 0.174 * s):
            circle((0, y, 0.179), (1, 0, 0), 0.104, 0.0142, wood, "Birch ring", 144)
            for j in range(5):
                x = (j - 2) * 0.0038
                circle(
                    (x, y, 0.179),
                    (1, 0, 0),
                    0.104 + sqrt(0.01412**2 - x * x),
                    0.00042,
                    material_veneer,
                    "Lamination",
                    96,
                )
            arc = [(0.016 * cos(pi * i / 24), y, 0.283 - 0.016 * sin(pi * i / 24)) for i in range(25)]
            ribbon(
                [(0.016, y, 0.957)] + arc + [(-0.016, y, 0.957)],
                0.039,
                0.0048,
                black,
                (0, 1, 0),
                "Suspension strap",
            )
            buckle((-0.014, y, 0.532))
            ribbon(
                [(-0.015, y, 0.542), (-0.029, y, 0.437), (-0.023, y, 0.388)],
                0.038,
                0.0043,
                dark,
                n="Loose end",
            )
            for z in (0.86, 0.394):
                box((-0.003, y, z), (0.053, 0.046, 0.027), dark, 0.004, n="Keeper")
            for i in range(10):
                box(
                    (-0.018, y, 0.594 + 0.026 * i),
                    (0.002, 0.012 if i % 5 else 0.023, 0.0028),
                    satin,
                    0.0009,
                    n="Index mark",
                )
            # Folded return loop at the top.
            ribbon(
                [(0.016 * cos(pi * i / 24), y, 0.957 + 0.016 * sin(pi * i / 24)) for i in range(25)],
                0.039,
                0.0047,
                black,
                n="Top loop",
            )


material_veneer = material("Birch layers", (0.297, 0.137, 0.051), 0, 0.45)


def trx():
    ylw = material("Safety yellow webbing", (0.96, 0.65, 0.009), 0, 0.58, 733)
    carabiner((0, 0, 1.381), 0.055, 0.115)
    ribbon([(0, 0, 1.33), (0, 0, 1.194)], 0.039, 0.008, black, n="Anchor strap")
    circle((0, 0, 1.177), (1, 0, 0), 0.035, 0.008, gun, "Equaliser")
    box((0, 0, 1.253), (0.018, 0.057, 0.05), dark, 0.006)
    for s in sides:
        y = 0.258 * s
        # The main straps are adjustable and split below one common anchoring point.
        ribbon(
            [(0, 0.022 * s, 1.153), (0, 0.091 * s, 0.963), (0, 0.218 * s, 0.658), (0, y, 0.509)],
            0.039,
            0.005,
            black,
            n="Suspension strap",
        )
        with turn((0, 0.213 * s, 0.666), (1, 0, 0), s * 0.389):
            buckle((0, 0.213 * s, 0.666))
        ribbon(
            [(-0.004, 0.21 * s, 0.67), (-0.029, 0.243 * s, 0.531), (-0.022, 0.25 * s, 0.481)],
            0.036,
            0.004,
            ylw,
            n="Adjustment tab",
        )
        box((0, y, 0.51), (0.038, 0.063, 0.041), dark, 0.006)
        for j in range(4):
            z = 0.78 + 0.04 * j
            box((-0.003, s * (0.218 - (z - 0.658) * 0.416), z), (0.002, 0.026, 0.005), ylw, 0.001)
        with turn((0, y, 0.232), (0, 0, 1), 0.113 * s):
            # Lower loop under the grip is the foot cradle.
            left = y - 0.089
            right = y + 0.089
            ribbon(
                [(0, y, 0.511), (0, left, 0.33), (0, left, 0.311), (0, right, 0.311), (0, right, 0.33)],
                0.027,
                0.006,
                ylw,
                (1, 0, 0),
                "Handle sling",
                True,
            )
            pts = [(0, left, 0.332), (0, left, 0.195)]
            pts.extend(
                [
                    (
                        0.02 * sin(pi * i / 26),
                        y - 0.089 * cos(pi * i / 26),
                        0.191 - 0.077 * sin(pi * i / 26),
                    )
                    for i in range(27)
                ]
            )
            pts.extend([(0, right, 0.195), (0, right, 0.332)])
            ribbon(pts, 0.048, 0.006, black, (1, 0, 0), "Foot cradle")
            ribbon(pts[7:24], 0.06, 0.012, dark, (1, 0, 0), "Foot pad")
            cross(0, y, 0.314, 0.196, 0.018, black, "Hand grip")
            for a in sides:
                cross(0, y + 0.09 * a, 0.314, 0.013, 0.021, gun, "End cap")


def wrist():
    cross(0, 0, 0.61, 0.478, 0.012, chrome, "Spindle")
    cross(0, 0, 0.61, 0.06, 0.027, dark, "Webbing drum")
    for a in sides:
        cross(0, a * 0.031, 0.61, 0.008, 0.055, gun, "Drum flange")
        cross(0, a * 0.141, 0.61, 0.204, 0.018, black, "Hand grip", 64, 0.005)
        cross(0, a * 0.24, 0.61, 0.013, 0.024, gun, "Butt")
        for j in range(13):
            cross(0, a * (0.068 + j * 0.012), 0.61, 0.003, 0.01825, dark, "Grip mark")
    # Show the actual unwound webbing from the small central spool.
    pts = [(-0.027, 0, 0.609), (-0.027, 0, 0.385), (-0.017, 0, 0.244), (0.019, 0, 0.142)]
    ribbon(pts, 0.043, 0.004, fabric, n="Loading strap")
    for y in [-0.016, 0.016]:
        cord([(x, y, z) for x, _, z in pts], 0.0013, edge, "Stitched edge")
    box((0.017, 0, 0.149), (0.014, 0.049, 0.033), black, 0.003, n="Stitched return")
    carabiner((0.018, 0, 0.093), 0.053, 0.099)


def belt_clip(side):
    """A D-shaped quick link tilted through the belt ring, with a hinged screw gate."""
    top = V((-0.019, side * 0.369, 0.024))
    along = V((-0.92, -0.392 * side, 0)).normalized()
    across = V((-0.392, 0.92 * side, -0.8)).normalized()

    def point(u, v):
        return top + along * u + across * v

    nose, hinge = point(0.031, -0.021), point(0.076, -0.012)
    cord([nose, point(0.004, -0.025), point(0.001, 0.025),
          point(0.097, 0.018), point(0.098, -0.012), hinge],
         0.0056, satin, "Belt clip", rounding=0.016)
    rod(hinge, nose, 0.0058, chrome, 0.001, "Gate")
    rod(hinge.lerp(nose, 0.31), hinge.lerp(nose, 0.87), 0.0083, gun, 0.001, "Gate lock")
    rod(hinge.lerp(nose, 0.77), hinge.lerp(nose, 0.86), 0.0085, lime, 0.001, "Gate index")
    rod(hinge - across * 0.008, hinge + across * 0.008, 0.0045, gun, 0.001, "Gate hinge")


def weight():
    # Flat lay of a padded dip belt and linked chain.
    box((0, 0, 0.016), (0.124, 0.462, 0.032), leather, 0.015, n="Lumbar padding")
    box((0, 0, 0.021), (0.077, 0.674, 0.017), fabric, 0.006, n="Outer belt")
    box((0, 0, 0.034), (0.103, 0.411, 0.009), fabric, 0.004, n="Reinforcement")
    for i in sides:
        for j in range(28):
            box((0.043 * i, (j - 13.5) * 0.0136, 0.038), (0.0016, 0.009, 0.002), edge, 0.0006, n="Stitch")
        y = 0.232 * i
        box((0, y, 0.027), (0.113, 0.037, 0.022), black, 0.005, n="Retainer")
        for j in range(5):
            box((0, i * (0.266 + 0.012 * j), 0.029), (0.071, 0.003, 0.003), gun, 0.001, n="Stitch")
        cord(
            [
                (-0.033, 0.321 * i, 0.02),
                (0.033, 0.321 * i, 0.02),
                (0.033, 0.362 * i, 0.02),
                (0, 0.387 * i, 0.016),
                (-0.033, 0.361 * i, 0.016),
            ],
            0.006,
            gun,
            "D ring",
            True,
            0.024,
        )
        belt_clip(i)
    radius = 0.427
    half = 0.884
    for k in range(25):
        a = (k - 12) * half / 12
        u = V((sin(a), cos(a), 0))
        v = V((cos(a), -sin(a), 0)) if k % 2 else V((0, 0, 1))
        center = V((-0.111 + radius * (cos(half) - cos(a)), radius * sin(a), 0.01235))
        pts = [center + u * i * 0.0189 + v * j * 0.0088 for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        cord(pts, 0.00345, gun, "Chain link", True, 0.0096)
