"""Shared selector stacks, supported cable returns, pivots and ergonomic fittings."""

from geometry import (
    beam,
    black,
    box,
    ceramic,
    chrome,
    circle,
    cord,
    cross,
    dark,
    group,
    gun,
    lime,
    rod,
    satin,
    sides,
    sphere,
    spindle,
    steel,
    vertical,
)
from hardware import bolt, grip, pivot, pulley, roller


def stack(x, y, height=1.74, face=-1, top=False, count=15):
    """Twin rails and exposed sliding plates. Exit to the left or down a protected return."""
    with group("02 | Weight stack"):
        box((x, y, 0.073), (0.561, 0.282, 0.104), steel, 0.024, n="Tower base")
        for a in sides:
            X = x + a * 0.233
            box((X, y, 0.03), (0.115, 0.289, 0.06), black, 0.009, n="Tower foot")
            box((X, y, height / 2), (0.071, 0.159, height - 0.104), steel, 0.027, n="Tower post")
            box((X + a * 0.028, y, height / 2), (0.028, 0.121, height - 0.241), gun, 0.013, n="Post trim")
            box((X, y, height - 0.108), (0.089, 0.179, 0.136), satin, 0.024, n="Shoulder")
            bolt(X, y + face * 0.091, height - 0.111)
            vertical(x + a * 0.126, y, height / 2, height - 0.129, 0.013, chrome, "Stack guide")
            vertical(x + a * 0.126, y, 0.149, 0.069, 0.025, black, "Rubber stop")
        box((x, y, height - 0.067), (0.538, 0.194, 0.129), steel, 0.037, n="Head shroud")
        box((x, y - face * 0.103, height / 2), (0.426, 0.023, height - 0.202), gun, 0.01, n="Rear guard")
        face_y = y + face * 0.077
        for i in range(count):
            z = 0.202 + 0.041 * i
            box((x, y, z), (0.36, 0.15, 0.039), dark, 0.006, n="Stack plate")
            cross(x, face_y, z, 0.008, 0.0085, black, "Pin hole", 24, 0.0006)
            box(
                (x + 0.12, face_y, z),
                (0.044, 0.003, 0.022),
                gun if i % 5 else satin,
                0.001,
                n="Stack index",
            )
            if i % 5 == 4:
                box(
                    (x + 0.119, face_y + face * 0.002, z),
                    (0.021, 0.002, 0.004),
                    ceramic,
                    0.0005,
                    n="Major tick",
                )
        pin_z = 0.202 + 0.041 * int(count * 0.62)
        cross(x, y + 0.029 * face, pin_z, 0.194, 0.007, chrome, "Selector pin")
        cross(x, y + 0.136 * face, pin_z, 0.052, 0.021, lime, "Selector grip", 40, 0.008)
        end = 0.204 + count * 0.041
        box((x, y, end), (0.358, 0.147, 0.046), satin, 0.008, n="Head plate")
        vertical(x, y, end + 0.046, 0.064, 0.019, chrome, "Stack clevis")
        cord(
            [
                (x, y + 0.147 * face, pin_z),
                (x - 0.109, y + 0.14 * face, pin_z - 0.105),
                (x - 0.189, y + 0.115 * face, pin_z - 0.036),
                (x - 0.187, y + 0.078 * face, end + 0.018),
                (x - 0.123, y + 0.068 * face, end + 0.018),
            ],
            0.0035,
            black,
            "Pin tether",
            rounding=0.067,
        )
        pulley((x - 0.074, y, height - 0.125), 0.078)
        cord(
            [
                (x, y, end + 0.068),
                (x, y, height - 0.126),
                (x - 0.018, y, height - 0.072),
                (x - 0.075, y, height - 0.053),
            ],
            0.006,
            black,
            "Lift cable",
            rounding=0.025,
        )
        if not top:
            cord(
                [
                    (x - 0.075, y, height - 0.053),
                    (x - 0.161, y, height - 0.053),
                    (x - 0.188, y, height - 0.131),
                    (x - 0.188, y, 0.079),
                ],
                0.006,
                black,
                "Return cable",
                rounding=0.035,
            )
            box(
                (x - 0.189, y, height * 0.505),
                (0.015, 0.076, height - 0.24),
                satin,
                0.01,
                n="Return guard",
            )
        return (x - 0.074, y, height - 0.053)


def tower(x, y, height=1.74, join_x=None, face=-1):
    """The enclosed lower belt runs through the plinth to the drive cam."""
    stack(x, y, height, face)
    X = join_x if join_x is not None else x
    if abs(x - X) > 0.02:
        beam((x, y, 0.079), (X, y, 0.079), 0.098, 0.094, n="Lower housing")
    if abs(y) > 0.025:
        beam((X, y, 0.076), (X, 0, 0.076), 0.104, 0.094, n="Lower housing")


def drive(x, y, z, anchor_x=None, axle_to=0, r=0.129, *, positive=False):
    """Oppose the working rotation about Y, then return through a covered floor channel.

    With a downward pull the sign of torque about the axle is the sign
    of the horizontal offset. A positive-Y effort needs the -X tangent.
    """
    from math import cos, pi, sin

    side = -1 if positive else 1
    cross(x, y, z, 0.043, r, steel, "Drive cam", 72, 0.006)
    for a in sides:
        cross(x, y + a * 0.02, z, 0.009, r * 1.022, gun, "Cam flange", 72)
        cross(x, y + a * 0.026, z, 0.011, r * 0.731, dark, "Cam inset", 64)
    pivot(x, y, z, 0.081, 0.042)
    if abs(axle_to - y) > 0.011:
        cross(x, (y + axle_to) * 0.5, z, abs(axle_to - y) + 0.014, 0.023, satin, "Camshaft")
    if z < 0.34:
        return
    tangent = x + side * r
    X = tangent - side * 0.066
    pulley((X, y, 0.172), 0.066)
    box((X, y, 0.109), (0.166, 0.084, 0.102), gun, 0.013, n="Belt cover")
    cord(
        [(tangent, y, z)] + [
            (X + side * 0.066 * cos(i * pi / 24), y, 0.172 - 0.066 * sin(i * pi / 24))
            for i in range(13)
        ],
        0.009,
        black,
        "Transmission",
    )
    dst = x if anchor_x is None else anchor_x
    if abs(dst - X) > 0.015:
        beam((X, y, 0.075), (dst, y, 0.075), 0.072, 0.061, n="Lower housing")
    if abs(y) > 0.015:
        beam((dst, y, 0.075), (dst, 0, 0.075), 0.073, 0.065, n="Lower housing")


def guidepost(x, y, low, high, with_holes=False):
    vertical(x, y, (low + high) * 0.5, high - low, 0.023, chrome, "Guide rail")
    if with_holes:
        for i in range(1, int((high - low) / 0.089)):
            spindle(
                (x - 0.022, y, low + i * 0.089),
                (1, 0, 0),
                0.004,
                0.006,
                black,
                0.001,
                "Adjustment index",
                20,
            )


def overbar(x, y, z, width=1.195):
    length = width * 0.5
    rod((x, y - 0.32, z), (x, y + 0.32, z), 0.015, satin, 0.003, "Lat bar")
    for a in sides:
        cross(x, y + a * 0.193, z, 0.186, 0.0158, gun, "Inner knurl")
        tip = (x, y + a * length, z - 0.116)
        rod((x, y + 0.31 * a, z), tip, 0.015, chrome)
        grip((x, y + 0.364 * a, z - 0.021), tip, 0.018)
    cross(x, y, z, 0.09, 0.022, gun, "Bar centre")
    circle((x, y, z + 0.034), (1, 0, 0), 0.024, 0.006, chrome, "Link", 32)


def hook(x, y, z):
    sphere((x, y, z + 0.096), 0.027, black, "Cable stop")
    vertical(x, y, z + 0.069, 0.068, 0.008, chrome, "Swivel")
    circle((x, y, z + 0.028), (0, 1, 0), 0.024, 0.006, chrome, "Snap link", 32)


def peg(x, y, z, width=0.42):
    cross(x, y, z, width, 0.026, steel, "Support tube")
    for a in sides:
        cross(x, y + width * 0.33 * a, z, width * 0.31, 0.034, black, "Foot grip")


def brace(x1, z1, x2, z2, y, width=0.071):
    beam((x1, y, z1), (x2, y, z2), width, width + 0.008, n="Brace")
    bolt(x2, y + (0.5 * width if y > 0 else -0.5 * width), z2)


def pads(x, z, width=0.49, r=0.083):
    cross(x, 0, z, width, 0.017, chrome, "Pad spindle")
    for a in sides:
        roller(x, width * 0.272 * a, z, width * 0.408, r, "Thigh restraint")


def detail_pin():
    stack(0, 0, 1.105, count=12)
