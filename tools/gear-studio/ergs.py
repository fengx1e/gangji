"""Air-resistance row and ski ergometers and vertical climbing station."""

from math import cos, pi, sin

from cardio import lcd, shell
from geometry import (
    beam,
    black,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    edge,
    gun,
    leather,
    lime,
    path,
    ribbon,
    rod,
    satin,
    sides,
    sphere,
    spindle,
    steel,
    tau,
    tube,
    turn,
    vertical,
    wood,
)
from hardware import base, bolt, grip, pin, pivot, pulley, tread


def flywheel(x, z, r):
    # Vented flywheel with an enclosed annular stator and a side damper.
    w = r * 0.414
    cross(x, 0, z, 2 * w, r * 0.937, dark, "Drum", 96, 0.021)
    for s in sides:
        y = s * w
        tube((x, y - 0.021, z), (x, y + 0.021, z), r, r * 0.807, shell, "Drum lip", 112, 0.011)
        cross(x, y, z, 0.043, r * 0.221, gun, "Air hub", 64, 0.008)
        cross(x, y + 0.022 * s, z, 0.012, r * 0.119, black, "Bearing cover")
        cross(x, y + 0.028 * s, z, 0.005, r * 0.065, lime, "Index dot")
        for j in range(9):
            circle(
                (x, y + s * 0.007, z), (0, 1, 0), r * (0.255 + j * 0.075), 0.0031, gun, "Intake ring", 80
            )
        for j in range(15):
            a = tau * j / 15
            rod(
                (x, y + 0.01 * s, z),
                (x + r * 0.838 * cos(a), y + 0.01 * s, z + r * 0.838 * sin(a)),
                0.003,
                steel,
                0.0007,
                "Grille",
            )
    for k in range(42):
        with turn((x, 0, z), (0, 1, 0), k * tau / 42):
            box((x, 0, z + r * 0.94), (r * 0.046, 2 * w - 0.031, 0.005), gun, 0.002, n="Damper vent")
    circle((x, 0, z), (0, 1, 0), r * 0.952, 0.011, satin, "Trim band", 96)
    rod(
        (x + r * 0.685, -w, z + r * 0.621),
        (x + 0.789 * r, -w - 0.043, z + 0.729 * r),
        0.012,
        black,
        0.003,
        "Damper lever",
    )


def rower():
    x = -0.898
    z = 0.583
    flywheel(x, z, 0.252)
    base(-0.971, 0.626)
    base(1.176, 0.401)
    beam((1.172, 0, 0.073), (1.198, 0, 0.266), 0.049, 0.097)
    box((0.592, 0, 0.272), (1.296, 0.077, 0.101), steel, 0.013, n="Monorail")
    box((0.592, 0, 0.325), (1.287, 0.063, 0.011), satin, 0.003, n="Track")
    box((1.221, 0, 0.305), (0.063, 0.086, 0.11), black, 0.011, n="Stop")
    for s in sides:
        y = s * 0.113
        beam((-0.965, y, 0.077), (-1.042, y, 0.423), 0.034, 0.029)
        beam((-0.966, y, 0.077), (-0.62, y, 0.461), 0.029, 0.027)
        cross(-1.009, 0.27 * s, 0.076, 0.044, 0.043, black, "Caster")
        bolt(-1.013, 0.296 * s, 0.074)
    cross(-0.62, 0, 0.465, 0.267, 0.028, gun, "Front trunnion")
    beam((-0.652, 0, 0.509), (-0.03, 0, 0.279), 0.112, 0.089, n="Chain housing")
    box((-0.639, 0, 0.552), (0.1, 0.079, 0.214))
    box((-0.062, 0, 0.287), (0.159, 0.226, 0.129), shell, 0.033, n="Hinge")
    pivot(-0.108, 0, 0.293, 0.342, 0.058)
    # Inclined heel cups and straps, independent left and right.
    for s in sides:
        y = s * 0.143
        with turn((-0.101, y, 0.296), (0, 1, 0), 0.769):
            box((-0.101, y, 0.296), (0.343, 0.124, 0.033), black, 0.015, n="Foot stretcher")
            for i in range(7):
                box((-0.22 + i * 0.037, y, 0.315), (0.012, 0.12, 0.009), edge, 0.004, n="Sole rib")
            box((0.059, y, 0.332), (0.021, 0.122, 0.074), dark, 0.008, n="Heel cup")
            for k in sides:
                box((0.024, y + k * 0.058, 0.329), (0.092, 0.012, 0.063), dark, 0.005, n="Heel side")
            ribbon(
                [
                    (-0.143, y - 0.056, 0.301),
                    (-0.143, y - 0.059, 0.378),
                    (-0.143, y - 0.03, 0.401),
                    (-0.143, y + 0.032, 0.401),
                    (-0.143, y + 0.059, 0.375),
                    (-0.143, y + 0.056, 0.308),
                ],
                0.033,
                0.006,
                leather,
                (1, 0, 0),
                "Instep strap",
            )
            box((-0.143, y + s * 0.061, 0.347), (0.046, 0.012, 0.033), gun, n="Buckle")
    box((0.497, 0, 0.344), (0.184, 0.135, 0.052), steel, 0.011, n="Seat carriage")
    for s in sides:
        for X in [0.421, 0.577]:
            cross(X, 0.052 * s, 0.316, 0.028, 0.025, gun, "Seat wheel")
    box((0.5, 0, 0.394), (0.233, 0.324, 0.073), leather, 0.036, n="Sliding seat")
    for s in sides:
        sphere((0.521, 0.081 * s, 0.413), (0.09, 0.071, 0.022), leather, "Seat pad")
    beam((-0.642, 0, 0.622), (-0.562, 0, 0.881), 0.046, 0.056, gun)
    pivot(-0.638, 0, 0.651, 0.118, 0.038)
    lcd(-0.556, 0, 0.884, 0.144, 0.164, 1.236, True)
    cross(-0.491, 0, 0.575, 0.135, 0.017, satin, "Pull handle")
    cord([(-0.669, 0, 0.563), (-0.49, 0, 0.574)], 0.006, chrome, "Draw chain")
    for s in sides:
        grip((-0.491, 0.061 * s, 0.575), (-0.466, 0.243 * s, 0.577), 0.018)
        beam((-0.558, 0.051 * s, 0.484), (-0.499, 0.051 * s, 0.569), 0.03, 0.026, n="Handle cradle")


def ski():
    box((0.089, 0, 0.025), (1.341, 0.664, 0.05), wood, 0.024, n="Base board")
    box((0.089, 0, 0.048), (1.328, 0.65, 0.015), dark, 0.007, n="Standing mat")
    box((-0.463, 0, 0.101), (0.165, 0.543, 0.131), n="Foot bracket")
    box((-0.461, 0, 0.752), (0.154, 0.159, 1.421), steel, 0.024, n="Main column")
    box((-0.386, 0, 0.804), (0.034, 0.145, 0.889), shell, 0.017, n="Face panel")
    with turn((-0.298, 0, 0.365), (0, 0, 1), pi / 2):
        flywheel(-0.298, 0.365, 0.251)
    for s in sides:
        y = s * 0.255
        cord(
            [(0.576, y, 0.06), (-0.444, y, 0.883), (-0.534, y, 0.918), (-0.535, 0.051 * s, 0.918)],
            0.02,
            steel,
            "Outrigger",
            rounding=0.077,
        )
        box((0.572, y, 0.067), (0.111, 0.057, 0.035), steel, n="Brace foot")
        cross(-0.601, y, 0.069, 0.048, 0.058, black, "Wheel")
        beam((-0.473, y, 0.124), (-0.603, y, 0.075), 0.04, 0.047)
        path(
            [(-0.458, 0.057 * s, 1.217), (-0.45, 0.249 * s, 2.134), (-0.286, 0.257 * s, 2.13)],
            0.072,
            0.059,
            steel,
            0.009,
            "Ski arm",
        )
        pulley((-0.283, y, 2.137), 0.039)
        cord(
            [(-0.35, y, 2.158), (-0.291, y, 2.172), (-0.25, y, 2.152), (-0.201, y, 1.979)],
            0.004,
            black,
            "Ski cord",
            rounding=0.03,
        )
        rod((-0.201, y, 1.982), (-0.173, y, 1.847), 0.021, lime, 0.008, "Ski grip")
        spindle((-0.174, y, 1.849), (-0.028, 0, 0.132), 0.018, 0.041, dark, 0.004, "Palm stop")
        cross(-0.251, y, 2.118, 0.053, 0.029, gun, "Fairlead")
        cord([(-0.423, 0.042 * s, 1.168), (-0.419, 0.215 * s, 2.06)], 0.004, black, "Upper cable")
    beam((-0.383, 0, 1.168), (-0.21, 0, 1.169), 0.064, 0.052)
    lcd(-0.206, 0, 1.166, 0.159, 0.181, 1.421, True)


def climber():
    # The rail leans away from the user. Hands and feet move on laterally separated carriages.
    for s in sides:
        rod((-0.101, 0, 0.051), (0.236, s * 0.526, 0.057), 0.04, steel, 0.009, "Front stabilizer")
        rod((-0.091, 0, 0.053), (-0.503, s * 0.292, 0.054), 0.037, steel, 0.012, "Rear stabilizer")
        for x, y in [(0.236, 0.526), (-0.503, 0.292)]:
            vertical(x, y * s, 0.032, 0.064, 0.052, black, "Rubber foot")
        beam((-0.49, 0.291 * s, 0.064), (-0.071, 0.049 * s, 0.507), 0.043, 0.045)
    with turn((0, 0, 0.07), (0, 1, 0), -0.091):
        box((-0.056, 0, 1.173), (0.15, 0.156, 2.271), steel, 0.018, n="Climbing tower")
        box((0.019, 0, 1.182), (0.016, 0.079, 1.902), shell, 0.008, n="Belt cover")
        for s in sides:
            y = 0.098 * s
            box((-0.035, y, 1.179), (0.092, 0.049, 2.107), gun, 0.009, n="Slide")
            vertical(-0.027, y, 1.19, 2.103, 0.017, satin, "Guide rail")
            z = 0.382 + s * 0.161
            box((-0.021, y, z), (0.124, 0.073, 0.157), n="Lower carriage")
            box((0.03, 0.17 * s, z), (0.081, 0.205, 0.052), gun, n="Pedal stem")
            with turn((0.073, 0.233 * s, z), (0, 1, 0), 0.091):
                tread(0.073, 0.233 * s, z + 0.027, 0.257, 0.149, 0, "Climbing pedal")
                ribbon(
                    [
                        (0.049, 0.233 * s + v, z + h)
                        for v, h in [
                            (-0.067, 0.029),
                            (-0.071, 0.119),
                            (-0.04, 0.143),
                            (0.04, 0.143),
                            (0.071, 0.119),
                            (0.067, 0.029),
                        ]
                    ],
                    0.042,
                    0.006,
                    black,
                    (1, 0, 0),
                    "Foot strap",
                )
            Z = 1.831 - s * 0.161
            box((-0.035, y, Z), (0.119, 0.079, 0.162), shell, 0.011, n="Upper carriage")
            cross(-0.024, 0.131 * s, Z, 0.149, 0.019, satin, "Handle stem")
            grip((-0.024, 0.146 * s, Z), (-0.024, 0.334 * s, Z), 0.021)
            cord(
                [
                    (-0.101, 0, 1.318),
                    (-0.132, 0.27 * s, 1.297),
                    (0.045, 0.409 * s, 1.201),
                ],
                0.019,
                gun,
                "Fixed side rail",
                rounding=0.071,
            )
            rod((0.041, 0.407 * s, 1.203), (0.302, 0.453 * s, 1.196), 0.021, dark, n="Fixed side grip")
            pin(-0.022, y - 0.022, Z - 0.036)
        box((-0.044, 0, 2.283), (0.198, 0.191, 0.125), dark, 0.026, n="Top guard")
        lcd(0.058, 0, 2.218, 0.229, 0.212, 1.724, True)
