"""Hip adduction, abduction, glute drives and hip extension stations."""

from math import cos, pi, sin

from geometry import (
    beam,
    black,
    box,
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
        rod((0.296, 0.308 * a, 0.443), (0.295, 0.308 * a, 0.578), 0.019, satin, n="Support riser")
        cross(0.295, 0.308 * a, 0.58, 0.062, 0.028, gun, "Socket")
        grip((0.279, 0.308 * a, 0.58), (0.097, 0.292 * a, 0.608), 0.018)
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
        # Raising the front of the hip arm turns it about +Y. A belt on
        # the front tangent opposes the hip instead of helping it.
        drive(0.607, 0.543, 0.709, 0.303, 0.43, 0.118, positive=True)
        # Side trunnions leave the pivoting shoulder cradle unobstructed.
        for s in sides:
            cross(0.607, s * 0.414, 0.709, 0.147, 0.031, gun, "Hip spindle")
        seat(0.063, 0, 0.34, 0.346, 0.422, 0.081, n="Start pad")
        box((0.093, 0, 0.252), (0.267, 0.157, 0.121))
        box((0.113, 0, 0.143), (0.097, 0.939, 0.124), n="Seat crossmember")
        # A short rocker supports the shoulder blades. Its axle is independent
        # of the long resistance arm, leaving the lower back free at the top.
        seat(0.471, 0, 0.669, 0.384, 0.464, 0.098, -0.356, "Shoulder cradle")
        box((0.504, 0, 0.577), (0.334, 0.245, 0.085), satin, 0.018, -0.356, "Cradle frame")
        pivot(0.505, 0, 0.55, 0.352, 0.052)
        for s in sides:
            beam((0.407, s * 0.134, 0.155), (0.506, s * 0.134, 0.55), 0.062, 0.076, n="Bearing support")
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


def kickback(stacked):
    chassis(-0.713, 0.733, 0.788, 0.961)
    beam((-0.658, 0, 0.066), (-0.543, 0, 1.057))
    box((-0.499, 0, 1.044), (0.196, 0.517, 0.084))
    for a in sides:
        seat(-0.485, 0.171 * a, 1.122, 0.329, 0.151, 0.088, n="Elbow pad")
        rod((-0.572, 0.199 * a, 1.038), (-0.721, 0.194 * a, 1.145), 0.018, gun, n="Armrest bracket")
        cross(-0.721, 0.194 * a, 1.145, 0.057, 0.026, satin, "Socket")
        grip((-0.721, 0.194 * a, 1.148), (-0.769, 0.194 * a, 1.332), 0.0175)
    beam((-0.479, 0, 0.077), (-0.042, 0.118, 0.577))
    box((-0.046, 0.132, 0.574), (0.278, 0.291, 0.081))
    box((-0.044, 0.121, 0.083), (0.098, 0.332, 0.092))
    box((-0.044, 0.161, 0.328), (0.097, 0.11, 0.461))
    seat(-0.038, 0.146, 0.652, 0.337, 0.26, 0.087, n="Knee pad")
    # Place the hip bearing outboard on the working side. No axle across the user's pelvis.
    box((0.122, -0.193, 0.092), (0.098, 0.55, 0.098))
    box((0.413, -0.438, 0.083), (0.682, 0.085, 0.089))
    px, pz = 0.031, 1.049
    beam((0.128, -0.438, 0.101), (px, -0.438, pz))
    beam((0.721, -0.438, 0.079), (0.075, -0.438, 0.711))
    pivot(px, -0.438, pz, 0.183, 0.059)
    path(
        [(px, -0.359, pz), (0.345, -0.359, 0.592), (0.434, -0.359, 0.514), (0.434, -0.153, 0.514)],
        0.073,
        0.072,
        satin,
        n="Kick lever",
    )
    tread(0.415, -0.152, 0.519, 0.316, 0.201, -1.224, "Kick plate")
    tread(-0.028, -0.194, 0.165, 0.374, 0.211, 0, "Step")
    box((-0.034, -0.119, 0.092), (0.195, 0.251, 0.12))
    if stacked:
        tower(0.34, -0.792, 1.659, 0.146, face=1)
        drive(px, -0.543, pz, 0.148, -0.442, 0.129)
    else:
        beam((px, -0.515, pz), (0.561, -0.515, 0.795), 0.072, 0.073, n="Weight arm")
        loaded(0.561, 0.564, 0.795, -1, 1, 0.181)


def kickback_plate():
    kickback(False)


def kickback_pin():
    kickback(True)
