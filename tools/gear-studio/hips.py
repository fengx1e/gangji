"""Hip adduction, abduction, glute drives and hip extension stations."""

from math import cos, pi, sin

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    gun,
    leather,
    lime,
    path,
    ribbon,
    rod,
    satin,
    sides,
    steel,
    tube,
    turn,
    vertical,
)
from hardware import base, chassis, grip, loaded, pad, pivot, roller, seat, tread
from machines import brace, drive, stack, tower


def ab_machine(inner, stacked):
    chassis(-0.603, 0.736, 1.121, 0.814)
    if stacked:
        with turn((-0.856, 0, 0), (0, 0, 1), pi / 2):
            stack(-0.856, 0, 1.42, -1, count=13)
        box((-0.706, 0, 0.072), (0.365, 0.141, 0.094))
    seat(0.291, 0, 0.531, 0.427, 0.425, 0.097, n="Seat")
    pad((0.481, 0, 0.59), (0.675, 0, 1.259), 0.344, 0.106)
    beam((0.701, 0, 0.074), (0.537, 0, 0.602))
    beam((0.549, 0, 0.554), (0.745, 0, 1.226))
    box((0.313, 0, 0.441), (0.504, 0.402, 0.087))
    box((0.296, 0, 0.21), (0.126, 0.111, 0.307))
    box((0.331, 0, 0.217), (0.336, 0.431, 0.107), n="Gearbox")
    cross(0.296, 0, 0.443, 0.696, 0.026, gun)
    for a in sides:
        grip((0.298, 0.313 * a, 0.451), (0.128, 0.31 * a, 0.501))
        x = 0.209
        y = 0.106 * a
        vertical(x, y, 0.32, 0.253, 0.048, satin, "Vertical pivot")
        vertical(x, y, 0.341, 0.061, 0.103, gun, "Range disc")
        for j in range(6):
            theta = j * 0.43
            vertical(
                x + 0.085 * cos(theta),
                y + 0.085 * sin(theta),
                0.372,
                0.005,
                0.006,
                black,
                "Stop hole",
                16,
            )
        sy = -a if inner else a
        # Rotate the entire leg support about the vertical axis under the seat.
        with turn((x, y, 0), (0, 0, 1), -a * (0.64 if inner else 0.115)):
            beam((x, y, 0.339), (-0.313, y, 0.34), 0.074, 0.058, satin, n="Thigh lever")
            X = -0.262
            Y = y + sy * 0.074
            box((X, y + sy * 0.038, 0.351), (0.074, 0.146, 0.061))
            box((X, Y, 0.489), (0.052, 0.057, 0.327), satin, n="Pad post")
            with turn((X, Y, 0.64), (1, 0, 0), sy * pi / 2):
                seat(X, Y, 0.696, 0.196, 0.276, 0.083, 0, "Inner contact" if inner else "Outer contact")
            # Offset towards the user's foot, not through the pad.
            beam((-0.256, y, 0.32), (-0.47, y, 0.208), 0.044, 0.053)
            tread(-0.477, y, 0.218, 0.156, 0.161, 0.464)
            cross(X, Y, 0.443, 0.083, 0.016, gun)
            cross(X, Y + sy * 0.046, 0.443, 0.022, 0.022, lime, "Reversing pin")
        if not stacked:
            # Pivoting rear carriage coupled to the rotary arms through the low transmission.
            y1 = 0.304 * a
            box((0.458, y1, 0.197), (0.071, 0.077, 0.306))
            box((0.454, y1, 0.066), (0.571, 0.083, 0.074))
            pivot(0.457, y1, 0.304, 0.139)
            beam((0.455, y1, 0.304), (0.81, y1, 0.328), 0.065, 0.065)
            loaded(0.805, 0.352, 0.329, a, 1, 0.17, 0.264)
    if stacked:
        box((-0.17, 0, 0.139), (0.948, 0.101, 0.094), gun, n="Lower housing")
        vertical(0.25, 0, 0.187, 0.05, 0.142, steel, "Transmission cam")
    else:
        cross(0.454, 0, 0.304, 0.625, 0.03, gun, "Coupling")


def adduct_pin():
    ab_machine(True, True)


def abduct_pin():
    ab_machine(False, True)


def adduct_plate():
    ab_machine(True, False)


def abduct_plate():
    ab_machine(False, False)


def drive_station(stacked):
    # User shoulders rest at +X, feet at -X. The padded restraint crosses the pelvis.
    base(-0.795, 1.086)
    base(0.694, 1.182)
    for a in sides:
        y = 0.43 * a
        box((-0.055, y, 0.072), (1.581, 0.094, 0.088))
        beam((-0.782, y, 0.074), (-0.687, y, 0.255), 0.067, 0.068)
        beam((-0.214, y, 0.076), (-0.295, y, 0.308), 0.072, 0.076)
        box((0.612, y, 0.399), (0.087, 0.094, 0.664))
        brace(0.201, 0.077, 0.606, 0.642, y)
        pivot(0.607, y, 0.709, 0.151, 0.059)
        path(
            [(0.603, y, 0.713), (0.123, y, 0.628), (-0.031, y, 0.636)],
            0.062,
            0.069,
            satin,
            0.007,
            "Hip arm",
        )
        grip((0.149, y, 0.638), (0.061, y, 0.856))
        if not stacked:
            loaded(0.102, 0.464, 0.646, a, 2, 0.195)
    tread(-0.496, 0, 0.293, 0.584, 0.936, -0.145, "Heel platform", 0.06)
    box((0.393, 0, 0.141), (0.112, 0.902, 0.147))
    if stacked:
        tower(0.041, 0.739, 1.482, 0.303)
        drive(0.607, 0.543, 0.709, 0.466, 0.43, 0.118)
        cross(0.602, 0, 0.707, 0.917, 0.031, gun, "Hip spindle")
        seat(0.063, 0, 0.34, 0.346, 0.422, 0.081, n="Start pad")
        box((0.093, 0, 0.252), (0.267, 0.157, 0.121))
        box((0.113, 0, 0.17), (0.097, 0.939, 0.098))
        pad((0.221, 0, 0.361), (0.615, 0, 0.946), 0.393, 0.095)
        beam((0.279, 0, 0.299), (0.707, 0, 0.914), 0.085, 0.108)
        beam((0.434, 0, 0.207), (0.572, 0, 0.681))
        roller(-0.044, 0, 0.637, 0.627, 0.084, "Hip restraint")
        cross(-0.044, 0, 0.637, 0.906, 0.023)
    else:
        box((0.519, 0, 0.396), (0.099, 0.113, 0.544))
        box((0.522, 0, 0.168), (0.106, 0.943, 0.129))
        seat(0.504, 0, 0.686, 0.261, 0.559, 0.109, n="Shoulder bench")
        box((0.509, 0, 0.609), (0.138, 0.39, 0.078))
        box((0.115, 0, 0.173), (0.173, 0.94, 0.081))
        box((0.117, 0, 0.285), (0.121, 0.127, 0.196))
        seat(0.091, 0, 0.401, 0.339, 0.422, 0.086, n="Start pad")
        ribbon(
            [
                (-0.025, -0.436, 0.636),
                (-0.025, -0.187, 0.588),
                (-0.025, 0, 0.566),
                (-0.025, 0.187, 0.588),
                (-0.025, 0.436, 0.636),
            ],
            0.165,
            0.032,
            leather,
            (1, 0, 0),
            "Hip belt",
        )
        for a in sides:
            cross(-0.026, 0.383 * a, 0.63, 0.127, 0.025, gun, "Belt mount")
            box((-0.024, 0.334 * a, 0.613), (0.162, 0.044, 0.05), satin, n="Buckle")


def hip_plate():
    drive_station(False)


def hip_pin():
    drive_station(True)


def kickback_plate():
    chassis(-0.691, 0.661, 0.748, 0.939)
    beam((-0.638, 0, 0.069), (-0.543, 0, 1.124))
    box((-0.473, 0, 1.044), (0.207, 0.52, 0.089))
    for a in sides:
        seat(-0.441, 0.173 * a, 1.124, 0.355, 0.148, 0.084, n="Elbow pad")
        rod((-0.521, 0.211 * a, 1.036), (-0.624, 0.265 * a, 1.193), 0.017, gun)
        grip((-0.62, 0.264 * a, 1.188), (-0.69, 0.265 * a, 1.343))
    beam((-0.509, 0, 0.09), (-0.007, 0, 0.588))
    box((-0.077, 0, 0.583), (0.274, 0.611, 0.086))
    seat(-0.085, 0.164, 0.657, 0.343, 0.236, 0.081, n="Knee pad")
    box((0.181, 0, 0.281), (0.088, 0.948, 0.088))
    box((0.181, 0, 0.166), (0.096, 0.116, 0.259))
    for a in sides:
        y = 0.376 * a
        beam((0.181, y, 0.281), (0.214, y, 1.042))
        beam((0.661, y, 0.074), (0.207, y, 0.918))
        pivot(0.212, y, 1.043, 0.159, 0.058)
    cross(0.212, 0, 1.043, 0.887, 0.039, gun, "Glute pivot")
    path([(0.21, -0.35, 1.044), (0.522, -0.352, 0.426), (0.563, -0.169, 0.391)], 0.073, 0.082, satin)
    tread(0.56, -0.143, 0.419, 0.326, 0.209, -1.23, "Kick plate")
    beam((0.214, 0.34, 1.042), (0.663, 0.35, 0.579))
    loaded(0.661, 0.401, 0.582, 1, 1, 0.175)
    tread(0.049, -0.197, 0.129, 0.374, 0.219, 0, "Step")
    box((0.05, -0.119, 0.086), (0.196, 0.258, 0.065))
    # The plate horn follows the opposite side lever, clear of the moving foot.


def kickback_pin():
    # Standing linear glute press, no kneeling platform.
    chassis(-0.807, 0.724, 0.797, 0.737)
    tower(-0.129, 0.607, 1.652)
    path([(-0.793, 0, 0.084), (-0.766, 0, 0.934), (-0.543, 0, 1.322)])
    seat(-0.517, 0, 1.216, 0.403, 0.303, 0.106, 1.245, "Chest pad")
    cross(-0.722, 0, 0.998, 0.726, 0.024)
    for a in sides:
        grip((-0.711, 0.346 * a, 1.006), (-0.642, 0.343 * a, 1.258))
    for x in [-0.618, 0.709]:
        box((x, -0.201, 0.213), (0.076, 0.067, 0.352))
        box((x, -0.109, 0.12), (0.086, 0.254, 0.101))
        box((x, -0.201, 0.321), (0.079, 0.182, 0.114))
    for y in [-0.26, -0.144]:
        rod((-0.623, y, 0.329), (0.71, y, 0.329), 0.016, chrome, 0.002, "Linear guide")
        tube((0.066, y, 0.329), (0.354, y, 0.329), 0.036, 0.0165, satin, "Sliding bearing")
    box((0.201, -0.204, 0.379), (0.17, 0.219, 0.084))
    tread(0.188, -0.201, 0.517, 0.281, 0.201, -1.422, "Kick plate")
    cord(
        [(0.105, -0.203, 0.374), (-0.608, -0.203, 0.374), (-0.608, -0.203, 0.125)],
        0.006,
        black,
        "Slide cable",
        rounding=0.045,
    )
    tread(-0.168, 0.098, 0.176, 0.394, 0.216, 0, "Standing step")
    box((-0.168, 0.052, 0.124), (0.278, 0.152, 0.098))
