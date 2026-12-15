"""Shared cardio console, low profile stands, pedals and sprung saddles."""

import math
from math import cos, sin

from geometry import (
    amber,
    black,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    glass,
    gun,
    leather,
    lime,
    material,
    meshpart,
    red,
    ribbon,
    rod,
    satin,
    sides,
    steel,
    tau,
    turn,
    vertical,
)
from hardware import bolt

screen_blue = material("LCD | cool white", (0.24, 0.608, 0.845), 0.08, 0.31, glow=0.56)
screen_dim = material("LCD | blue-grey", (0.064, 0.154, 0.212), 0.17, 0.247, glow=0.26)
shell = material("ABS | graphite", (0.029, 0.034, 0.041), 0.04, 0.371, 332)
accent = material("Accent | cobalt", (0.016, 0.092, 0.321), 0.211, 0.339)


def housing(profile, y, width, m=shell, r=0.021, n="Housing"):
    """Rounded XZ side profile extruded over the transverse axis."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(profile, profile[1:] + profile[:1])) < 0:
        profile = profile[::-1]
    k = len(profile)
    v = [(x, y + s * width / 2, z) for s in sides for x, z in profile]
    f = [tuple(range(k)), tuple(range(k * 2 - 1, k - 1, -1))]
    for i in range(k):
        j = (i + 1) % k
        f.append((i, i + k, j + k, j))
    return meshpart(n, v, f, m, r)


def lcd(x, y, z, w=0.407, h=0.307, ry=0.995, compact=False):
    # Screen local +Z points towards the user, not the far end of the machine.
    d = min(0.078, 0.205 * w)
    with turn((x, y, z), (0, 1, 0), ry):
        box((x, y, z), (h, w, d), shell, 0.038, n="Console")
        box(
            (x - 0.064 * h, y, z + d * 0.468),
            (0.735 * h, 0.884 * w, 0.013),
            glass,
            0.006,
            n="Display glass",
        )
        for j in range(3):
            Y = y + (j - 1) * 0.261 * w
            box(
                (x - 0.288 * h, Y, z + d * 0.468 + 0.007),
                (0.033 * h, 0.141 * w, 0.002),
                screen_blue,
                0.001,
                n="Telemetry",
            )
        if not compact:
            for j, r in enumerate([2, 3, 4, 5, 4, 3, 1, 3, 5, 6, 7, 6, 4, 3]):
                dh = r * h * 0.031
                box(
                    (x + 0.126 * h - dh / 2, y + (0.049 * j - 0.317) * w, z + d * 0.468 + 0.007),
                    (dh, 0.036 * w, 0.002),
                    screen_dim if j > 8 else screen_blue,
                    0.0009,
                    n="Profile",
                )
            box(
                (x + 0.206 * h, y, z + d * 0.469 + 0.007),
                (0.018 * h, 0.711 * w, 0.002),
                screen_dim,
                0.0007,
                n="Readout",
            )
        else:
            for j in range(3):
                box(
                    (x - 0.07 * h + 0.11 * j * h, y, z + d * 0.468 + 0.007),
                    (0.042 * h, (0.58 - 0.12 * j) * w, 0.002),
                    screen_dim,
                    0.001,
                    n="Readout",
                )
        for j, m in enumerate((gun, gun, lime, red, gun)):
            vertical(
                x + 0.384 * h,
                y + 0.134 * (j - 2) * w,
                z + d * 0.46,
                0.008,
                w * 0.042,
                m,
                "Console key",
                24,
                0.001,
            )


def saddle(x, z, width=0.173, depth=0.249):
    # Vary both the thickness and the width along the saddle nose.
    profiles = [
        (-0.53, 0.083, 0.014),
        (-0.474, 0.111, 0.017),
        (-0.204, 0.144, 0.019),
        (0.017, 0.33, 0.025),
        (0.242, 0.496, 0.032),
        (0.361, 0.485, 0.033),
        (0.46, 0.302, 0.026),
        (0.474, 0.095, 0.018),
    ]
    v = []
    f = []
    for i, (u, r, h) in enumerate(profiles):
        for j in range(40):
            a = tau * j / 40
            v.append((x + u * depth, width * r * cos(a), z + 0.009 * u + h * sin(a)))
            if i:
                k = i * 40 + j
                l = i * 40 + (j + 1) % 40
                f.append((k - 40, l - 40, l, k))
    f.extend([tuple(range(39, -1, -1)), tuple(range(len(v) - 40, len(v)))])
    ob = meshpart("Saddle", v, f, leather, smooth=True)
    mod = ob.modifiers.new("Sculpted saddle", "SUBSURF")
    mod.levels = 2
    mod.render_levels = 2
    for s in sides:
        cord(
            [
                (x - 0.088, 0.012 * s, z - 0.009),
                (x - 0.048, 0.02 * s, z - 0.046),
                (x + 0.068, 0.018 * s, z - 0.045),
                (x + 0.082, width * 0.293 * s, z - 0.006),
            ],
            0.006,
            gun,
            "Saddle rail",
            rounding=0.016,
        )
    box((x, 0, z - 0.053), (0.066, 0.065, 0.028), satin, n="Clamp")
    bolt(x, -0.033, z - 0.053, 0.76)


def pedals(x, z, offset=0.088, r=0.168, phase=0.992, cage=False, road=False):
    cross(x, 0, z, offset * 2 + 0.042, 0.016, chrome, "Crank axle")
    points = {}
    for s in sides:
        y = offset * s
        # Viewed from the flank, the crank arms oppose one another by 180 degrees.
        X = x + r * cos(phase) * s
        Z = z + r * sin(phase) * s
        cross(x, y, z, 0.031, 0.03, gun, "Crank hub")
        rod((x, y, z), (X, y, Z), 0.0155, steel, 0.009, "Crank arm")
        cross(X, y + s * 0.054, Z, 0.136, 0.0095, chrome, "Pedal spindle")
        points[s] = (X, y, Z)
        Y = y + s * 0.072
        box((X, Y, Z), (0.084 if road else 0.101, 0.096, 0.022), dark, 0.008, n="Pedal")
        for i in [-1, 0, 1]:
            box((X + 0.029 * i, Y, Z + 0.011), (0.012, 0.089, 0.005), satin, 0.002, n="Cleat")
        for t in sides:
            box(
                (X + (0.041 if road else 0.05) * t, Y, Z),
                (0.004, 0.06, 0.008),
                amber,
                0.002,
                n="Reflector",
            )
        if cage:
            ribbon(
                [
                    (X, Y - 0.043, Z),
                    (X - 0.031, Y - 0.047, Z + 0.043),
                    (X - 0.06, Y - 0.03, Z + 0.062),
                    (X - 0.068, Y, Z + 0.067),
                    (X - 0.06, Y + 0.03, Z + 0.062),
                    (X - 0.031, Y + 0.047, Z + 0.043),
                    (X, Y + 0.043, Z),
                ],
                0.019,
                0.006,
                black,
                (1, 0, 0),
                "Toe strap",
            )
            rod((X - 0.045, Y, Z), (X - 0.064, Y, Z + 0.061), 0.006, black, 0.002, "Toe clip")
    return points


def belt_case(x1, z1, r1, x2, z2, r2, y=0, w=0.113, m=shell):
    # Tangent envelope of a drive belt between wheels of different diameters.
    d = math.hypot(x2 - x1, z2 - z1)
    angle = math.atan2(z2 - z1, x2 - x1)
    theta = math.acos((r1 - r2) / d)
    profile = []
    for x, z, r, start, stop in [(x1, z1, r1, theta, tau - theta), (x2, z2, r2, -theta, theta)]:
        for j in range(22):
            a = angle + start + (stop - start) * j / 21
            profile.append((x + r * cos(a), z + r * sin(a)))
    housing(profile, y, w, m, 0.006, "Belt guard")


def fan(x, z, r, width, count=14):
    # Cross flow wheel, blades, perimeter grille and a centre hub on both sides.
    h = width / 2
    cross(x, 0, z, width + 0.069, r * 0.123, gun, "Rotor hub")
    for i in range(count):
        with turn((x, 0, z), (0, 1, 0), i * tau / count):
            rod((x, 0, z + r * 0.099), (x, 0, z + r * 0.762), 0.0075, gun, 0.002, "Spoke")
            box((x, 0, z + 0.721 * r), (0.017, width * 0.773, r * 0.405), dark, 0.005, n="Fan blade")
    for s in sides:
        y = h * s
        for j in range(8):
            circle((x, y, z), (0, 1, 0), r * (0.231 + 0.107 * j), 0.0028, gun, "Wire guard", 96)
        cross(x, y, z, 0.024, r * 0.226, shell, "Rotor cover", 80, 0.009)
        for j in range(24):
            a = tau * j / 24
            rod(
                (x + r * 0.178 * cos(a), y, z + r * 0.178 * sin(a)),
                (x + r * 0.977 * cos(a), y, z + r * 0.977 * sin(a)),
                0.0025,
                steel,
                0.0006,
                "Grille wire",
                12,
            )
        circle((x, y, z), (0, 1, 0), r * 0.982, 0.009, dark, "Guard rim", 96)
    for j in range(6):
        circle((x, (j / 5 - 0.5) * width, z), (0, 1, 0), r * 0.987, 0.003, gun, "Outer wire", 96)
    for j in range(40):
        a = j * tau / 40
        cross(
            x + r * 0.987 * cos(a), 0, z + r * 0.987 * sin(a), width, 0.0024, steel, "Rim bar", 12, 0.0008
        )
