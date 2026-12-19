"""Benches, racks and bodyweight stations."""

from math import cos, radians as deg, sin, sqrt

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    edge,
    fabric,
    gun,
    lime,
    path,
    rod,
    satin,
    sides,
    spindle,
    steel,
    tube,
    vertical,
)
from hardware import (
    base,
    bolt,
    chassis,
    disk,
    grip,
    pad,
    pin,
    pivot,
    roller,
    seat,
    seatpost,
    tread,
)
from weights import bar


def bench():
    chassis(-0.47, 0.47, 0.47, 0.55)
    for a in sides:
        beam((a * 0.47, 0, 0.066), (a * 0.38, 0, 0.371), 0.074, 0.085)
        bolt(a * 0.449, -0.038, 0.13)
    box((0, 0, 0.343), (1.095, 0.083, 0.068))
    for x in [-0.38, 0.38]:
        box((x, 0, 0.364), (0.067, 0.26, 0.038))
    seat(0, 0, 0.423, 1.198, 0.317, 0.094, n="Flat pad")


def incline():
    # Rogue 3.0, depicted at 45 degrees on the back and 15 on the seat.
    chassis(-0.464, 0.91, 0.297, 0.624)
    beam((-0.464, 0, 0.069), (-0.127, 0, 0.342))
    beam((-0.127, 0, 0.342), (0.051, 0, 0.071))
    pivot(-0.127, 0, 0.342, 0.264)
    seat(-0.31, 0, 0.468, 0.324, 0.286, 0.085, deg(15), n="Seat")
    beam((-0.458, 0, 0.428), (-0.129, 0, 0.34), 0.074, 0.074)
    # Locate each ladder notch by solving for the foot of the same length strut.
    def stop(angle):
        x = -0.127 + 0.44 * cos(deg(angle))
        z = 0.342 + 0.44 * sin(deg(angle))
        return x + sqrt(0.663**2 - (z - 0.156)**2)

    for a in sides:
        y = a * 0.102
        beam((-0.127, y, 0.342), (0.53, y, 0.999), 0.046, 0.067)
        beam((0.184, y, 0.653), (stop(45), y, 0.156), 0.041, 0.042, satin)
        pivot(0.184, y, 0.653, 0.06, 0.032)
        box((0.476, 0.069 * a, 0.098), (0.996, 0.045, 0.07))
        for angle in (0, 15, 30, 37.5, 45, 52.5, 60, 67.5, 75, 85):
            box((stop(angle) + 0.031, a * 0.069, 0.146), (0.02, 0.044, 0.074),
                ry=deg(12), n="Incline stop")
        box((-0.226, y, 0.328), (0.208, 0.019, 0.096), ry=deg(14), n="Seat bracket")
        for j in (0, 15, 30):
            cross(-0.228, y, 0.299 + 0.102 * sin(deg(j)), 0.022, 0.008, black, "Seat setting")
        cross(0.949, a * 0.232, 0.066, 0.053, 0.061, black, "Transport wheel")
        bolt(0.949, a * 0.261, 0.066)
    cross(-0.228, 0, 0.325, 0.248, 0.012, chrome, "Seat lock")
    pin(-0.228, -0.123, 0.325)
    cross(stop(45), 0, 0.156, 0.294, 0.02, chrome, "Adjustment bar")
    for a in sides:
        cross(stop(45), 0.15 * a, 0.156, 0.014, 0.023, lime, "Release")
    pad((-0.169, 0, 0.417), (0.528, 0, 1.114), 0.286, 0.085)
    rod((-0.449, 0, 0.059), (-0.572, 0, 0.133), 0.016, gun)
    cross(-0.572, 0, 0.135, 0.25, 0.017, black, "Transport grip")


def decline():
    # Adjustable decline bench shown at -20 degrees, with a separate head cushion.
    base(-0.714, 0.715)
    base(0.668, 0.537)
    path([(-0.714, 0, 0.057), (-0.563, 0, 0.399), (-0.27, 0, 0.54),
          (0.668, 0, 0.057)], 0.081, 0.089)
    pivot(-0.27, 0, 0.54, 0.147)
    beam((-0.27, 0, 0.54), (-0.27, 0, 0.67), 0.062, 0.069)
    angle = deg(20)

    def rail(t):
        return (t * cos(angle), 0, 0.56 - t * sin(angle))

    beam(rail(-0.598), rail(0.709), 0.082, 0.077)
    for t, length, name in [(-0.068, 1.038, "Sloping pad"), (0.589, 0.241, "Head pad")]:
        x, _, z = rail(t)
        seat(x + 0.087 * sin(angle), 0, z + 0.087 * cos(angle), length, 0.333, 0.088, angle, name)

    # The detent sector rotates about the deck hinge, the pin stays on the base.
    def sector(degrees):
        return (-0.27 + 0.486 * cos(deg(degrees)), 0, 0.54 + 0.486 * sin(deg(degrees)))

    path([sector(d) for d in range(-2, -63, -4)], 0.046, 0.029, satin, 0.004, "Index arc", 0.003)
    for d in range(-17, -58, -10):
        x, _, z = sector(d)
        cross(x, 0, z, 0.048, 0.011, black, "Index hole")
    x, _, z = sector(-27)
    pin(x, -0.049, z)

    path([rail(-0.536), (-0.636, 0, 0.804), (-0.711, 0, 0.91)], 0.057, 0.064)
    beam((-0.711, 0, 0.91), (-0.921, 0, 0.662), 0.048, 0.061, satin)
    for x, z, name in [(-0.711, 0.91, "Knee roller"), (-0.921, 0.662, "Ankle roller")]:
        cross(x, 0, z, 0.475, 0.017, chrome, "Roller spindle")
        for a in sides:
            roller(x, a * 0.143, z, 0.193, 0.072, name)
    rod((-0.711, 0, 0.91), (-0.731, 0, 1.001), 0.015, chrome)
    grip((-0.731, 0, 0.997), (-0.764, 0, 1.144))
    for a in sides:
        cross(-0.755, a * 0.27, 0.054, 0.043, 0.053, black, "Transport wheel")
        bolt(-0.755, a * 0.294, 0.054)
    rod((0.664, 0, 0.063), (0.849, 0, 0.121), 0.016, gun)
    cross(0.849, 0, 0.121, 0.234, 0.017, black, "Transport grip")


def preacher():
    chassis(-0.461, 0.414, 0.793, 0.526)
    seatpost(0.365, 0.505, width=0.291, depth=0.298)
    beam((0.071, 0, 0.072), (-0.048, 0, 0.828), 0.073, 0.085)
    beam((0.07, 0, 0.072), (-0.428, 0, 0.426), 0.067, 0.072)
    beam((-0.414, 0, 0.417), (-0.1, 0, 0.798), 0.073, 0.059)
    box((-0.131, 0, 0.796), (0.318, 0.22, 0.065), steel, 0.005, -0.76)
    seat(-0.177, 0, 0.858, 0.454, 0.641, 0.1, -0.76, "Sloped arm pad")
    box((-0.459, 0, 0.49), (0.087, 0.762, 0.06))
    box((-0.459, 0, 0.287), (0.088, 0.081, 0.465))
    for a in sides:
        y = 0.346 * a
        box((-0.462, y, 0.552), (0.074, 0.063, 0.158))
        box((-0.514, y, 0.604), (0.149, 0.058, 0.035), satin)
        box((-0.583, y, 0.634), (0.023, 0.058, 0.079), gun)
        box((-0.516, y, 0.626), (0.11, 0.056, 0.012), black, n="Bar cradle")
        bolt(-0.462, y + 0.033 * a, 0.53)
    pin(0.005, -0.054, 0.488)


def roman():
    # User faces the high split hip support, heels restrained at the low end.
    base(-0.439, 0.716)
    base(0.481, 0.519)
    box((0.011, 0, 0.056), (0.94, 0.081, 0.071))
    beam((0.472, 0, 0.054), (-0.24, 0, 0.763), 0.086, 0.089)
    beam((-0.438, 0, 0.072), (-0.028, 0, 0.552), 0.075, 0.079)
    beam((-0.228, 0, 0.749), (-0.391, 0, 0.908), 0.064, 0.064, satin)
    pin(-0.175, -0.056, 0.69)
    box((-0.355, 0, 0.874), (0.105, 0.444, 0.074), ry=0.781)
    for a in sides:
        seat(-0.391, a * 0.119, 0.924, 0.272, 0.2, 0.09, 0.781, "Hip pad")
        rod((-0.356, a * 0.199, 0.878), (-0.222, a * 0.279, 0.984), 0.017, satin)
        grip((-0.222, a * 0.279, 0.984), (-0.123, a * 0.308, 1.131))
        tread(0.485, a * 0.121, 0.127, 0.261, 0.17, -0.66)
    cross(0.503, 0, 0.097, 0.387, 0.018, gun)
    beam((0.495, 0, 0.108), (0.541, 0, 0.367), 0.064, 0.06)
    for a in sides:
        roller(0.535, 0.137 * a, 0.358, 0.204, 0.074, "Ankle roller")
    cross(0.536, 0, 0.358, 0.407, 0.016)


def pull():
    # Wall-mounted station, plate faces define the wall plane.
    for a in sides:
        y = 0.51 * a
        box((0.212, y, 0.21), (0.028, 0.101, 0.421), n="Wall mount")
        for z in [0.044, 0.377]:
            spindle((0.191, y, z), (1, 0, 0), 0.023, 0.013, satin, n="Anchor", s=6)
        beam((0.197, y, 0.313), (-0.319, y, 0.313), 0.048, 0.061)
        beam((0.196, y, 0.08), (-0.237, y, 0.31), 0.039, 0.046)
        bolt(-0.297, y + a * 0.029, 0.313)
        cross(-0.325, 0.377 * a, 0.311, 0.213, 0.018, black, "Wide grip")
    cross(-0.325, 0, 0.311, 1.305, 0.016, gun, "Pull-up bar")
    # Pairs of parallel hand positions inside the main rail for neutral pull-ups.
    cross(-0.079, 0, 0.313, 1.037, 0.019, gun, "Inner rail")
    for a in sides:
        rod((-0.322, 0.193 * a, 0.311), (-0.08, 0.193 * a, 0.313), 0.018, black, n="Parallel grip")
        rod((-0.321, 0.449 * a, 0.31), (-0.085, 0.312 * a, 0.313), 0.0165, gun, n="Angular grip")
    for a in sides:
        cross(-0.325, 0.614 * a, 0.311, 0.053, 0.017, satin)
        cross(-0.325, 0.583 * a, 0.311, 0.009, 0.018, lime)


def dip():
    # Each free-standing rail has its own pair of stabilizers.
    for a in sides:
        y = 0.334 * a
        for x in [-0.501, 0.501]:
            base(x, 0.522, y)
            box((x, y, 0.553), (0.062, 0.062, 0.958), steel, n="Post")
            box((x, y, 1.035), (0.063, 0.063, 0.009), black, n="Cap")
            for side in sides:
                box((x, y + side * 0.034, 0.13), (0.058, 0.009, 0.11), gun, n="Mounting plate")
                for z in (0.102, 0.156, 0.908, 0.968):
                    bolt(x, y + side * (0.039 if z < 0.2 else 0.032), z, 0.69)
        rod((-0.531, y, 0.334), (0.531, y, 0.334), 0.017, satin, 0.002, "Tie rod")
        rod((-0.541, y, 0.997), (0.541, y, 0.997), 0.022, steel, 0.003, "Parallel bar")
        rod((-0.331, y, 0.997), (0.331, y, 0.997), 0.0228, black, 0.002, "Grip")
        for i in sides:
            spindle((0.335 * i, y, 0.997), (1, 0, 0), 0.009, 0.023, lime)
            spindle((0.535 * i, y, 0.997), (1, 0, 0), 0.014, 0.024, gun)


def captain():
    base(0.407, 1.02)
    base(-0.522, 0.989)
    for a in sides:
        y = 0.323 * a
        box((-0.045, y, 0.056), (0.955, 0.094, 0.076))
        path([(0.4, y, 0.07), (0.186, y, 1.203), (0.234, y, 2.061)], 0.071, 0.074)
        beam((-0.249, y, 0.082), (0.238, y, 0.801), 0.073, 0.078)
        beam((0.187, y, 1.213), (-0.492, y, 1.213), 0.061, 0.067)
        seat(-0.181, y, 1.283, 0.417, 0.14, 0.067, 0, "Elbow pad")
        rod((-0.435, y, 1.213), (-0.435, y, 1.455), 0.017)
        grip((-0.435, y, 1.302), (-0.435, y, 1.467))
        grip((-0.49, y, 1.213), (-0.65, y, 1.213), 0.021)
        box((-0.045, y, 0.184), (0.088, 0.072, 0.205))
        tread(-0.062, y, 0.297, 0.261, 0.167)
        beam((0.237, y, 2.056), (-0.111, y, 2.143), 0.066, 0.065)
        grip((-0.116, a * 0.44, 2.156), (-0.116, a * 0.651, 2.069))
        bolt(0.191, y + a * 0.038, 1.206)
    box((0.184, 0, 1.211), (0.076, 0.699, 0.092))
    box((0.207, 0, 1.55), (0.065, 0.691, 0.067))
    box((0.135, 0, 1.357), (0.081, 0.128, 0.485))
    seat(0.069, 0, 1.364, 0.519, 0.344, 0.088, -1.535, "Back pad")
    cord(
        [(-0.116, -0.67, 2.061), (-0.116, -0.435, 2.157), (-0.116, 0.435, 2.157), (-0.116, 0.67, 2.061)],
        0.016,
        gun,
        "Overhead bar",
        rounding=0.026,
    )


def jump_box():
    box((0, 0, 0.304), (0.762, 0.508, 0.608), fabric, 0.038, n="Foam core")
    for z in [0.038, 0.57]:
        cord(
            [(x, y, z) for x, y in ((-0.378, -0.251), (0.378, -0.251), (0.378, 0.251), (-0.378, 0.251))],
            0.006,
            edge,
            "Piping",
            True,
            0.046,
        )
    for a in sides:
        box((a * 0.381, 0, 0.319), (0.011, 0.265, 0.071), black, 0.006, n="Pocket")
        for b in sides:
            rod(
                (a * 0.379, 0.114 * b, 0.319),
                (a * 0.445, 0.091 * b, 0.319),
                0.013,
                black,
                n="Strap return",
            )
            box((a * 0.387, 0.114 * b, 0.319), (0.019, 0.035, 0.064), gun, n="Strap anchor")
        cross(a * 0.443, 0, 0.319, 0.186, 0.0155, edge, "Carry strap")
    for x in [-0.339, 0.339]:
        box((x, 0, 0.608), (0.018, 0.41, 0.003), lime, 0.001, n="Landing guide")


def rack():
    # Four-post rack, separate bar supported by the two J-cups.
    for a in sides:
        y = 0.515 * a
        box((0, y, 0.059), (1.606, 0.102, 0.092))
        for s in sides:
            x = 0.502 * s
            box((0.753 * s, y, 0.051), (0.133, 0.123, 0.102), black)
            box((x, y, 1.16), (0.085, 0.085, 2.206), n="Rack post")
            box((x, y, 2.26), (0.089, 0.089, 0.019), gun)
            box((x, y, 0.147), (0.119, 0.109, 0.186), steel, 0.011, n="Foot collar")
            for z in [0.11, 0.181]:
                bolt(x, y + 0.056 * a, z)
            for i in range(22):
                z = 0.318 + i * 0.08
                spindle((x - 0.042, y, z), (1, 0, 0), 0.004, 0.013, black, 0.0007, "Index hole", 24)
                cross(x, y + 0.042 * a, z, 0.004, 0.013, black, "Index hole", 24, 0.0007)
            box((x, y, 0.744), (0.099, 0.099, 0.107), satin, n="Spotter receiver")
            bolt(x, y + 0.051 * a, 0.745)
            box((x, y, 2.145), (0.105, 0.103, 0.171))
            for z in [2.104, 2.185]:
                bolt(x, y + 0.053 * a, z)
        box((0, y, 0.743), (0.986, 0.063, 0.068), n="Safety rail")
        box((0, y, 0.78), (0.868, 0.065, 0.015), black, n="Rail pad")
        box((0, y, 2.164), (0.993, 0.072, 0.094))
        box((-0.505, y, 1.305), (0.112, 0.105, 0.16), satin, n="J-cup")
        box((-0.598, y, 1.271), (0.124, 0.085, 0.031), steel)
        box((-0.651, y, 1.297), (0.028, 0.084, 0.081), gun)
        box((-0.602, y, 1.291), (0.077, 0.084, 0.013), black, n="Bar rest")
        pin(-0.495, y - 0.059, 1.316)
        for z in [0.374, 0.97]:
            cross(0.5, a * 0.684, z, 0.32, 0.024, satin, "Storage peg")
            cross(0.5, 0.593 * a, z, 0.068, 0.039, gun, "Rack spacer")
            disk(0.5, a * 0.652, z, a, 0.184)
    box((0.502, 0, 0.069), (0.086, 1.03, 0.083))
    box((0.502, 0, 2.15), (0.085, 1.04, 0.122))
    cross(-0.502, 0, 2.152, 1.044, 0.021, gun, "Top rail")
    bar(-0.601, 1.312)


def smith():
    for a in sides:
        y = 0.573 * a
        box((0, y, 0.062), (1.394, 0.098, 0.092))
        for s in sides:
            box((s * 0.646, y, 0.051), (0.122, 0.121, 0.102), black)
        box((-0.112, y, 1.149), (0.146, 0.093, 0.116), gun, n="Sliding yoke")
        box((0.165, y, 1.18), (0.125, 0.086, 2.21), n="Hook rail")
        path([(0.598, y, 0.066), (0.578, y, 1.49), (0.162, y, 2.252)], 0.089, 0.087)
        box((0.108, y, 2.236), (0.448, 0.151, 0.152), steel, 0.03, n="Headstock")
        box((-0.048, y, 0.16), (0.237, 0.122, 0.116), steel, n="Guide foot")
        vertical(-0.057, y, 1.187, 2.044, 0.024, chrome, "Vertical guide")
        tube((-0.057, y, 0.218), (-0.057, y, 0.341), 0.038, 0.0243, black, "Guide bumper")
        for z in [0.407 + i * 0.105 for i in range(17)]:
            cross(0.104, y - 0.043 * a, z, 0.134, 0.013, gun, "Catch peg")
            cross(0.104, y - 0.112 * a, z, 0.011, 0.019, chrome)
        box((-0.057, y, 0.6), (0.121, 0.104, 0.086), satin, n="Stop")
        cross(-0.058, y + a * 0.061, 0.597, 0.048, 0.019, lime, "Limit pin")
        for z in [1.001, 1.316]:
            tube((-0.057, y, z - 0.071), (-0.057, y, z + 0.071), 0.054, 0.0241, satin, "Linear bearing")
            bolt(-0.057, y + a * 0.054, z)
        box((-0.092, y, 1.153), (0.061, 0.086, 0.38), steel, n="Bar carriage")
        # Rotating hook is on the inner face of the carriage, not through the post.
        path(
            [(-0.139, y - 0.074 * a, 1.147), (0.104, y - 0.074 * a, 1.177), (0.139, y - 0.074 * a, 1.14)],
            0.026,
            0.035,
            satin,
            0.004,
        )
        for z in [0.39, 0.89, 1.39]:
            cross(0.586, a * 0.727, z, 0.314, 0.025, satin, "Storage peg")
            if z < 1:
                disk(0.586, a * 0.649, z, a, 0.17 if z < 0.8 else 0.14)
        for x, z in [(0.165, 0.13), (0.553, 0.158), (0.164, 2.24)]:
            bolt(x, y + 0.048 * a, z)
    box((0.589, 0, 0.08), (0.089, 1.144, 0.089))
    cord(
        [(0.165, -0.589, 2.23), (0.165, -0.346, 2.33), (0.165, 0.346, 2.33), (0.165, 0.589, 2.23)],
        0.047,
        steel,
        "Top arch",
        False,
        0.15,
    )
    box((0.525, 0, 1.545), (0.079, 1.139, 0.085))
    bar(-0.139, 1.147)
