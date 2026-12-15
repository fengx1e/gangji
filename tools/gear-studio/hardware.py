"""Standard commercial gym fittings. Model X is longitudinal, Y is transverse, Z is up."""

import math
from math import cos, pi, sin

from geometry import (
    black,
    box,
    chrome,
    circle,
    cross,
    dark,
    edge,
    gun,
    lathe,
    leather,
    lime,
    rod,
    satin,
    sides,
    spindle,
    steel,
    tube,
    unit,
)
from mathutils import Vector as V


def bolt(x, y, z, scale=1):
    cross(x, y, z, 0.006 * scale, 0.017 * scale, chrome, "Washer")
    cross(x, y, z, 0.015 * scale, 0.012 * scale, satin, "Hex fastener", 6, 0.001)


def base(x, w, y0=0):
    box((x, y0, 0.05), (0.09, w, 0.068), n="Stabilizer")
    for a in sides:
        y = y0 + a * (w * 0.5 - 0.035)
        box((x, y, 0.044), (0.105, 0.083, 0.088), black, 0.009, n="Foot")
        for xx in [-0.028, 0, 0.028]:
            box((x + xx, y, 0.012), (0.012, 0.084, 0.012), edge, 0.002, n="Foot rib")


def chassis(xmin, xmax, width=0.69, w2=None):
    base(xmin, width)
    base(xmax, w2 or width)
    box(((xmin + xmax) / 2, 0, 0.058), (xmax - xmin + 0.014, 0.096, 0.08), n="Spine")


def seat(x, y, z, w, l, h=0.08, ry=0, n="Pad"):
    # Positive face on the local Z axis, mounting board on the reverse.
    for shift, ins, dep, m, r in [
        (-h * 0.55, 0.022, 0.016, steel, 0.006),
        (-0.008, -0.001, 0.003, edge, 0.001),
        (0.0, 0.0, h, leather, 0.026),
    ]:
        box((x + shift * sin(ry), y, z + shift * cos(ry)), (w - ins, l - ins, dep), m, r, ry, n)


def pad(a, b, width=0.32, h=0.082, n="Backrest"):
    # A lower point to an upper point, working face in the -X direction.
    x, y, z = (V(a) + V(b)) / 2
    v = V(b) - V(a)
    seat(x, y, z, v.length, width, h, -math.atan2(v.z, v.x), n)


def roller(x, y, z, width=0.43, r=0.073, n="Roller"):
    cross(x, y, z, width + 0.028, 0.016, satin, "Roller axle")
    cross(x, y, z, width, r, leather, n, 64, r * 0.21)
    for a in sides:
        cross(x, y + a * (width / 2 - 0.012), z, 0.004, r * 1.002, edge, "Roller seam")
        cross(x, y + a * width / 2, z, 0.008, 0.62 * r, dark, "Roller cap")
        bolt(x, y + a * (width / 2 + 0.008), z, 0.82)


def pin(x, y, z):
    cross(x, y, z, 0.054, 0.012, chrome, "Adjuster")
    cross(x, y - 0.026, z, 0.028, 0.022, lime, "Lock pin", 32, 0.005)


def seatpost(x, z=0.507, level=0.057, y=0, width=0.345, depth=0.365):
    top = z - 0.078
    center = (top - level) * 0.74 + level
    box((x, y, (level + center) / 2), (0.088, 0.091, center - level), n="Seat column")
    box((x, y, center), (0.099, 0.102, 0.025), black, n="Collar")
    box((x, y, (top + center) / 2), (0.066, 0.066, top - center + 0.018), satin, n="Telescoping insert")
    for i in range(1, int((top - center - 0.005) / 0.027)):
        cross(x, y, center + i * 0.027, 0.067, 0.006, black, "Adjustment index")
    pin(x, y - 0.061, center - 0.047)
    box((x, y, top + 0.008), (depth * 0.78, 0.14, 0.052), n="Seat bracket")
    seat(x, y, z, depth, width, n="Seat")


def disk(x, y, z, a=1, r=0.184, h=0.048):
    """Moulded bumper with metal through bushing. The shaft does not intersect solid rubber."""
    axis = (0, a, 0)
    thick = h * 0.5
    inner = 0.026
    outer = 0.052
    lathe(
        (x, y, z),
        axis,
        [
            (r - 0.008, -thick),
            (r, -thick + 0.008),
            (r, thick - 0.008),
            (r - 0.008, thick),
            (r * 0.9, thick),
            (r * 0.88, thick - 0.003),
            (outer, thick - 0.003),
            (outer, -thick),
        ],
        dark,
        "Bumper",
        96,
        0.0014,
    )
    tube((x, y - h * 0.51, z), (x, y + h * 0.51, z), outer, inner, chrome, "Plate bushing", 64)
    for d in sides:
        circle((x, y + d * (thick - 0.004), z), (0, 1, 0), r * 0.889, 0.003, black, "Outer bead")
        circle((x, y + d * (thick - 0.004), z), (0, 1, 0), outer + 0.004, 0.004, edge, "Hub bead")
    for i in range(8):
        theta = pi * i / 4
        box(
            (x + r * 0.697 * cos(theta), y + a * (thick - 0.003), z + r * 0.697 * sin(theta)),
            (r * 0.22, 0.005, r * 0.041),
            edge,
            0.0019,
            -theta,
            "Bumper rib",
        )


def loaded(x, y, z, a, k=1, r=0.184, length=0.28):
    """Olympic loading horn, y is the absolute distance to the machine centreline."""
    if y < 0:
        raise ValueError(y)
    cross(x, a * (y + length / 2 - 0.012), z, length + 0.034, 0.0249, chrome, "Loading sleeve")
    cross(x, a * y, z, 0.044, 0.043, satin, "Shoulder")
    for i in range(k):
        disk(x, a * (y + 0.047 + 0.052 * i), z, a, r)
    cross(x, a * (y + length + 0.004), z, 0.01, 0.025, black, "End plug")
    cross(x, a * (y + length + 0.009), z, 0.003, 0.014, edge, "End plug recess")


def pivot(x, y, z, w=0.15, r=0.046):
    cross(x, y, z, w, r, gun, "Bearing")
    for a in sides:
        cross(x, y + a * w / 2, z, 0.012, r * 0.86, black, "Bearing seal")
        cross(x, y + a * (w / 2 + 0.007), z, 0.011, r * 0.55, satin, "Pivot hub")
        bolt(x, y + a * (w / 2 + 0.016), z)


def grip(a, z, r=0.017):
    v = V(z) - V(a)
    rod(a, z, r, black, 0.004, "Grip")
    rod(V(z) - unit(v) * 0.009, z, r + 0.0006, lime, 0.001, "Grip ring")
    rod(z, V(z) + unit(v) * 0.006, r, gun, 0.002, "End cap")


def tread(x, y, z, w, l, ry=0, n="Footplate", depth=0.036):
    """Upper face normal = (sin(ry), 0, cos(ry))."""

    def local(u, h):
        return (x + u * cos(ry) + h * sin(ry), y, z - u * sin(ry) + h * cos(ry))

    box((x, y, z), (w, l, depth), steel, 0.015, ry, n)
    box(local(0, depth * 0.51), (w - 0.018, l - 0.018, 0.009), dark, 0.004, ry, "Non-slip insert")
    count = max(3, int(w / 0.034))
    for i in range(count):
        box(
            local((i + 0.5 - count / 2) * (w - 0.026) / count, depth * 0.51 + 0.006),
            (0.009, l - 0.042, 0.005),
            edge,
            0.002,
            ry,
            "Tread",
        )


def pulley(pos, r=0.065, axis=(0, 1, 0)):
    u = unit(axis)
    spindle(pos, u, 0.032, r - 0.006, black, 0.002, "Sheave", 64)
    for a in sides:
        spindle(V(pos) + u * a * 0.011, u, 0.008, r, gun, 0.002, "Pulley rim", 64)
        spindle(V(pos) + u * a * 0.018, u, 0.012, r * 0.47, satin, 0.002, "Hub")
    spindle(pos, u, 0.077, 0.011, chrome, 0.002, "Pulley shaft")
