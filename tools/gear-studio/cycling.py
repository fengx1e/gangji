"""Indoor spin, fan and road cycles. Negative X faces forward."""

import math
from math import cos, pi, sin

from cardio import belt_case, fan, lcd, pedals, saddle, shell
from geometry import (
    beam,
    black,
    box,
    circle,
    cord,
    cross,
    dark,
    gun,
    material,
    red,
    rod,
    satin,
    sides,
    steel,
    tau,
    tube,
    unit,
    vertical,
)
from hardware import base, chassis, grip, pin, pivot
from mathutils import Vector as V


def seat_column(x, base_z, top_x, z, wide):
    d = V((top_x, 0, z - 0.054)) - V((x, 0, base_z))
    p = V((x, 0, base_z))
    b = p + d * 0.695
    beam(p, b, 0.079, 0.066, steel, 0.012, "Seat tube")
    beam(b - unit(d) * 0.029, p + d, 0.058, 0.052, satin, 0.006, "Slide")
    box(b, (0.092, 0.077, 0.03), gun, 0.004, math.atan2(d.x, d.z), "Seat collar")
    for i in range(4):
        a = b + unit(d) * (0.028 * i + 0.021)
        cross(a.x, 0, a.z, 0.056, 0.005, black, "Height index", 24)
    pin(b.x, -0.054, b.z - 0.07)
    box((top_x, 0, z - 0.069), (0.267, 0.072, 0.054), gun, 0.012, n="Saddle slide")
    saddle(top_x, z, wide)


def bike():
    chassis(-0.512, 0.513, 0.566, 0.589)
    box((0.024, 0, 0.088), (1.073, 0.087, 0.063))
    for s in sides:
        cross(-0.567, 0.197 * s, 0.097, 0.036, 0.041, black, "Wheel")
        cross(-0.567, 0.197 * s, 0.097, 0.041, 0.023, gun, "Wheel hub")
        beam((-0.495, 0.197 * s, 0.066), (-0.567, 0.197 * s, 0.098), 0.021, 0.025)
    box((0.028, 0, 0.197), (0.091, 0.116, 0.244))
    cross(0.438, 0, 0.389, 0.113, 0.236, shell, "Rear flywheel", 112, 0.021)
    for s in sides:
        cross(0.438, s * 0.061, 0.389, 0.017, 0.198, black, "Drive cover", 104, 0.008)
        circle((0.438, s * 0.055, 0.389), (0, 1, 0), 0.211, 0.009, red, "Flywheel trim", 112)
    belt_case(0.008, 0.349, 0.186, 0.438, 0.389, 0.106, 0, 0.165)
    cross(0.008, 0, 0.349, 0.18, 0.114, black, "Crank housing", 96, 0.012)
    pedals(0.008, 0.349, 0.11, 0.169, -0.74, cage=True)
    beam((0.007, 0, 0.363), (-0.273, 0, 0.888), 0.145, 0.113, steel, 0.022, "Main beam")
    beam((-0.189, 0, 0.708), (0.119, 0, 0.812), 0.054, 0.06)
    seat_column(0.044, 0.461, 0.176, 0.993, 0.194)
    beam((-0.268, 0, 0.871), (-0.367, 0, 1.062), 0.069, 0.075, satin)
    box((-0.28, 0, 0.888), (0.155, 0.141, 0.053), shell, 0.008, -0.47)
    pin(-0.234, -0.086, 0.826)
    rod((-0.21, 0, 0.813), (-0.153, 0, 0.867), 0.014)
    rod((-0.172, 0, 0.851), (-0.142, 0, 0.879), 0.032, red, 0.009, "Resistance dial")
    box((-0.387, 0, 1.068), (0.229, 0.116, 0.069), steel, 0.016, n="Bar slide")
    cross(-0.31, 0, 1.118, 0.493, 0.018, gun, "Handlebar")
    for s in sides:
        y = s * 0.231
        cord(
            [(-0.309, y, 1.117), (-0.37, y, 1.118), (-0.427, y, 1.147)],
            0.018,
            gun,
            "Bar bend",
            rounding=0.027,
        )
        rod((-0.422, y, 1.144), (-0.592, y, 1.23), 0.02, black, 0.004, "Outer grip")
        rod((-0.582, y, 1.225), (-0.596, y, 1.232), 0.02, satin, 0.002, "Tip")
        rod((-0.311, 0.119 * s, 1.118), (-0.377, 0.113 * s, 1.119), 0.017, gun, n="Bar return")
        rod((-0.372, 0.113 * s, 1.119), (-0.533, 0.123 * s, 1.204), 0.018, black, 0.004, "Aero grip")
    beam((-0.454, 0, 1.058), (-0.503, 0, 1.173), 0.042, 0.045)
    lcd(-0.498, 0, 1.195, 0.148, 0.136, 0.646, True)


def air():
    base(-0.463, 0.712)
    base(0.578, 0.627)
    x = -0.406
    z = 0.461
    fan(x, z, 0.348, 0.192, 14)
    for s in sides:
        y = 0.131 * s
        beam((-0.466, y, 0.07), (x, y, z), 0.064, 0.074)
        beam((x, y, z), (0.162, y * 0.49, 0.305), 0.078, 0.047)
        cross(-0.484, 0.242 * s, 0.086, 0.044, 0.039, black, "Transport roller")
        cross(x, 0.155 * s, z, 0.116, 0.019, satin, "Fan axle")
        cross(x, 0.221 * s, z, 0.117, 0.023, dark, "Foot peg")
        rod((-0.391, y, 0.477), (-0.335, y, 0.824), 0.024, steel)
    cross(-0.334, 0, 0.822, 0.324, 0.021, gun)
    beam((-0.335, 0, 0.811), (-0.411, 0, 1.049), 0.045, 0.041)
    lcd(-0.418, 0, 1.076, 0.159, 0.192, 0.911, True)
    x0 = 0.173
    z0 = 0.322
    beam((0.176, 0, 0.305), (0.576, 0, 0.073), 0.084, 0.083)
    belt_case(-0.406, 0.461, 0.066, x0, z0, 0.153, -0.079, 0.056)
    cross(x0, 0, z0, 0.171, 0.144, steel, "Drive housing", 96, 0.017)
    seat_column(0.151, 0.346, 0.302, 0.964, 0.221)
    points = pedals(x0, z0, 0.128, 0.166, 1.024, cage=False)
    for s in sides:
        y = 0.158 * s
        X, Y, Z = points[s]
        # Link from the pedal crank to the lower end of the moving handle.
        rad = 0.201
        delta = math.hypot(X + 0.229, Z - 0.522)
        alpha = math.acos((delta * delta + rad * rad - 0.43**2) / (2 * delta * rad))
        angle = pi / 2 + math.atan2(Z - 0.522, X + 0.229) - alpha
        pivot(-0.229, y, 0.522, 0.097, 0.047)
        rod((-0.396, 0.131 * s, 0.52), (-0.229, y, 0.522), 0.035)
        end = (-0.229 + rad * sin(angle), y, 0.522 - rad * cos(angle))
        rod((X, Y + 0.023 * s, Z), end, 0.014, gun, 0.004, "Coupling rod")
        pivot(end[0], y, end[2], 0.057, 0.028)
        Xb = -0.229 - 0.331 * sin(angle)
        cord(
            [
                end,
                (-0.229, y, 0.522),
                (Xb, 0.231 * s, 0.847),
                (Xb - 0.026, 0.274 * s, 0.974),
                (Xb + 0.079, 0.296 * s, 1.122),
            ],
            0.022,
            steel,
            "Moving handle",
            rounding=0.061,
        )
        grip((Xb + 0.073, 0.296 * s, 1.119), (Xb + 0.202, 0.323 * s, 1.235), 0.0195)


def road_wheel(x, front):
    z = 0.344
    circle((x, 0, z), (0, 1, 0), 0.329, 0.015, black, "Road tyre", 128)
    tube((x, -0.012, z), (x, 0.012, z), 0.324, 0.293, steel, "Aero rim", 128, 0.002)
    for s in sides:
        circle((x, s * 0.012, z), (0, 1, 0), 0.32, 0.0017, satin, "Bead", 128)
        cross(x, s * 0.032, z, 0.004, 0.027, steel, "Flange")
    cross(x, 0, z, 0.13 if front else 0.171, 0.012, gun, "Hub shell")
    for j in range(24):
        a = tau * j / 24
        b = a + (-0.313 if j % 4 < 2 else 0.313)
        s = 1 if j % 2 else -1
        rod(
            (x + 0.021 * cos(b), s * 0.031, z + 0.021 * sin(b)),
            (x + 0.297 * cos(a), 0, z + 0.297 * sin(a)),
            0.00144,
            gun,
            0.0003,
            "Spoke",
            10,
        )
    # Disc on the non-drive side.
    y = -0.045
    tube((x, y - 0.002, z), (x, y + 0.002, z), 0.077, 0.059, satin, "Disc rotor", 72, 0.0007)
    for i in range(6):
        a = tau * i / 6
        rod((x, y, z), (x + 0.064 * cos(a), y, z + 0.064 * sin(a)), 0.004, satin, 0.0008, "Rotor spider")
    vertical(x, 0, z - 0.288, 0.032, 0.002, gun, "Valve", 16, 0.0004)


def bicycle():
    paint = material("Graphite teal", (0.015, 0.118, 0.124), 0.631, 0.248)
    for x in (-0.526, 0.497):
        road_wheel(x, x < 0)
    BB = (0.089, 0, 0.274)
    top = (0.235, 0, 0.765)
    head = (-0.335, 0, 0.835)
    low = (-0.384, 0, 0.694)
    rod(BB, top, 0.023, paint, 0.009, "Seat tube")
    rod(BB, low, 0.029, paint, 0.009, "Down tube")
    rod(head, top, 0.019, paint, 0.007, "Top tube")
    rod(low, head, 0.03, paint, 0.005, "Head tube")
    rod((0.22, 0, 0.725), (0.295, 0, 0.94), 0.015, steel, 0.004, "Seatpost")
    saddle(0.295, 0.996, 0.151, 0.261)
    for s in sides:
        y = s * 0.073
        axle = (0.497, y, 0.344)
        rod(axle, (0.086, 0.035 * s, 0.274), 0.013, paint, 0.004, "Chainstay")
        rod(axle, (0.202, 0.016 * s, 0.655), 0.011, paint, 0.003, "Seatstay")
        rod((-0.526, 0.056 * s, 0.344), (-0.391, 0.021 * s, 0.681), 0.016, paint, 0.004, "Fork")
        rod((-0.391, 0.022 * s, 0.681), low, 0.023, paint, 0.004, "Fork crown")
        cross(-0.526, 0.058 * s, 0.344, 0.015, 0.015, black, "Dropout")
        cross(0.497, 0.072 * s, 0.344, 0.019, 0.016, black, "Dropout")
    for x in [-0.503, 0.459]:
        box((x, -0.047, 0.402), (0.044, 0.022, 0.043), gun, 0.009, n="Caliper")
    rod((-0.341, 0, 0.819), (-0.316, 0, 0.902), 0.018, gun, 0.005, "Steerer")
    rod((-0.316, 0, 0.895), (-0.424, 0, 0.907), 0.017, steel, 0.004, "Stem")
    cross(-0.424, 0, 0.906, 0.388, 0.014, black, "Handlebar")
    for s in sides:
        y = 0.195 * s
        cross(-0.424, 0.108 * s, 0.906, 0.124, 0.0149, dark, "Bar tape")
        cord(
            [
                (-0.424, 0.178 * s, 0.906),
                (-0.497, y, 0.913),
                (-0.563, y, 0.873),
                (-0.581, y, 0.812),
                (-0.516, y, 0.753),
                (-0.49, 0.199 * s, 0.748),
            ],
            0.0163,
            dark,
            "Drop",
            rounding=0.061,
            steps=11,
        )
        rod((-0.497, 0.198 * s, 0.75), (-0.349, 0.214 * s, 0.734), 0.0166, dark, 0.003, "Bar tape")
        rod((-0.527, y, 0.874), (-0.548, y, 0.94), 0.021, black, 0.014, "Brake hood")
        cord(
            [(-0.548, y, 0.9), (-0.599, y, 0.858), (-0.61, y, 0.781)],
            0.007,
            gun,
            "Brake lever",
            rounding=0.033,
        )
        cord(
            [
                (-0.524, y, 0.906),
                (-0.547, 0.11 * s, 0.929),
                (-0.476, 0.059 * s, 0.876),
                (-0.381, 0.023 * s, 0.764),
            ],
            0.002,
            black,
            "Brake line",
            rounding=0.047,
        )
    pedals(BB[0], BB[2], 0.082, 0.17, -0.812, road=True)
    cross(0.089, 0, 0.274, 0.094, 0.032, steel, "Bottom bracket")
    tube((0.089, 0.05, 0.274), (0.089, 0.056, 0.274), 0.104, 0.081, dark, "Chainring", 80)
    for k in range(5):
        a = k * tau / 5
        rod(
            (0.089, 0.052, 0.274),
            (0.089 + 0.088 * cos(a), 0.052, 0.274 + 0.088 * sin(a)),
            0.012,
            gun,
            0.003,
            "Spider",
        )
    for k in range(7):
        cross(
            0.497, 0.037 + 0.005 * k, 0.344, 0.004, 0.086 - k * 0.009, satin, "Rear sprocket", 64, 0.0007
        )
    rod((0.497, 0.071, 0.342), (0.534, 0.061, 0.265), 0.012, gun, 0.006, "Derailleur")
    rod((0.541, 0.06, 0.273), (0.478, 0.06, 0.202), 0.009, steel, 0.003, "Cage")
    for x, z in [(0.539, 0.271), (0.48, 0.205)]:
        cross(x, 0.059, z, 0.014, 0.023, dark, "Jockey wheel")
    track = []
    for j in range(27):
        a = pi * 0.5 + pi * j / 26
        track.append((0.089 + 0.104 * cos(a), 0.056, 0.274 + 0.104 * sin(a)))
    track.extend(
        [(0.486, 0.058, 0.182), (0.504, 0.058, 0.208), (0.516, 0.058, 0.271), (0.558, 0.058, 0.323)]
    )
    for j in range(14):
        a = j * pi / 26
        track.append((0.497 + 0.052 * cos(a), 0.057, 0.344 + 0.052 * sin(a)))
    cord(track, 0.0048, dark, "Chain", True, 0.005)
