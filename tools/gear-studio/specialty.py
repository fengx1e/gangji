"""Machine-specific alternatives with different user positions and power trains."""

from math import pi

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    gun,
    leather,
    path,
    rod,
    satin,
    sides,
    spindle,
    steel,
    turn,
    vertical,
)
from hardware import (
    bolt,
    chassis,
    grip,
    loaded,
    pad,
    pivot,
    pulley,
    seat,
    seatpost,
    tread,
)
from machines import drive, stack
from mathutils import Vector as V


def tbar_pin():
    # Two sloped decks flank the bar. Pivot at the user's rear, cable at the far end.
    chassis(-0.742, 0.726, 0.726, 0.588)
    with turn((-0.843, 0, 0), (0, 0, 1), pi / 2):
        stack(-0.843, 0, 1.882, -1)
    box((-0.741, 0, 0.093), (0.253, 0.107, 0.086))
    box((0.727, 0, 0.146), (0.097, 0.317, 0.18))
    pivot(0.728, 0, 0.227, 0.267, 0.059)
    for s in sides:
        y = s * 0.189
        box((0.728, y, 0.151), (0.076, 0.07, 0.259))
        box((0.729, y, 0.227), (0.101, 0.083, 0.156))
        cross(0.724, y, 0.222, 0.164, 0.027, gun)
        bolt(0.724, 0.243 * s, 0.223)
        for x, z in [(-0.277, 0.255), (0.293, 0.184)]:
            box((x, 0.11 * s, 0.082), (0.088, 0.309, 0.077))
            box((x, y, 0.069 + z * 0.44), (0.076, 0.066, z * 0.85))
        tread(0.015, y, 0.239, 0.704, 0.205, 0.126, "Split footrest", 0.048)
    beam((0.724, 0, 0.229), (-0.498, 0, 0.342), 0.073, 0.074, n="Rowing lever")
    for y in (-0.036, 0.036):
        box((-0.561, y, 0.138), (0.084, 0.025, 0.12), gun, n="Pulley mount")
    box((-0.381, 0, 0.189), (0.059, 0.067, 0.194), n="Rest post")
    box((-0.381, 0, 0.282), (0.064, 0.077, 0.027), black, n="Arm stop")
    box((-0.496, 0, 0.309), (0.04, 0.043, 0.052), gun, n="Cable clevis")
    cross(-0.498, 0, 0.296, 0.058, 0.009, chrome, "Cable pin")
    pulley((-0.559, 0, 0.148), 0.065)
    cord(
        [(-0.496, 0, 0.34), (-0.496, 0, 0.128), (-0.533, 0, 0.086), (-0.745, 0, 0.084)],
        0.007,
        black,
        "Resistance cable",
        rounding=0.04,
    )
    box((-0.384, 0, 0.401), (0.076, 0.078, 0.153))
    cross(-0.389, 0, 0.467, 0.814, 0.02, gun, "T handle")
    for s in sides:
        grip((-0.389, 0.229 * s, 0.467), (-0.389, 0.442 * s, 0.467))
        grip((-0.384, 0.158 * s, 0.466), (-0.193, 0.144 * s, 0.467))


def shrug_pin():
    # Seated selectorized version, pads contact the forearms and upper shoulders.
    chassis(-0.446, 0.515, 0.592, 0.709)
    with turn((0.507, 0, 0), (0, 0, 1), pi / 2):
        stack(0.507, 0, 1.495, 1)
    seatpost(-0.256, 0.521, width=0.343, depth=0.307)
    beam((0.169, 0, 0.087), (-0.032, 0, 1.265), 0.078, 0.091)
    beam((0.466, 0, 1.354), (-0.022, 0, 1.236), 0.078, 0.092)
    box((0.401, 0, 1.362), (0.188, 0.131, 0.123))
    pad((-0.056, 0, 0.672), (-0.13, 0, 1.073), 0.246, 0.087, "Chest support")
    box((0.016, 0, 0.859), (0.156, 0.089, 0.113))
    drive(0.104, 0.228, 1.117, 0.146, 0, 0.101)
    cross(0.108, 0, 1.116, 0.583, 0.031, gun, "Upper shaft")
    beam((-0.021, 0, 1.145), (0.112, 0, 1.117), 0.072, 0.086)
    for s in sides:
        y = s * 0.284
        pivot(0.107, y, 1.118, 0.118)
        path(
            [
                (-0.328, y, 1.179),
                (-0.127, y, 1.25),
                (0.108, y, 1.115),
                (-0.013, y, 0.854),
                (-0.313, y, 0.847),
            ],
            0.053,
            0.065,
            satin,
            n="Shoulder arm",
        )
        seat(-0.261, 0.193 * s, 1.171, 0.249, 0.116, 0.096, pi + 0.17, "Shoulder block")
        cross(-0.25, 0.238 * s, 1.209, 0.133, 0.027, gun)
        seat(-0.236, y, 0.878, 0.341, 0.104, 0.137, n="Forearm pad")
        grip((-0.112, y, 0.882), (-0.074, y, 1.037), 0.015)


def reverse_plate():
    # Chest towards +X. Separate paired hanging pad/handle assemblies.
    chassis(-0.714, 0.713, 0.806, 1.147)
    seatpost(-0.526, 0.509, width=0.36, depth=0.315)
    beam((0.16, 0, 0.078), (-0.263, 0, 0.858))
    pad((-0.287, 0, 0.765), (-0.232, 0, 1.108), 0.207, 0.106, "Chest pad")
    box((-0.194, 0, 0.884), (0.19, 0.089, 0.084))
    box((0.625, 0, 0.798), (0.11, 0.117, 1.479))
    path([(0.622, 0, 1.491), (0.52, 0, 1.848), (-0.29, 0, 1.849)], 0.117, 0.12)
    beam((0.624, 0, 1.12), (0.211, 0, 1.851))
    box((-0.281, 0, 1.849), (0.119, 0.622, 0.084))
    box((0.424, 0, 0.084), (0.12, 1.001, 0.093))
    for s in sides:
        y = 0.224 * s
        vertical(-0.279, y, 1.844, 0.188, 0.047, gun, "Overhead pivot")
        vertical(-0.279, y, 1.895, 0.068, 0.079, satin, "Pivot cap")
        # Forearm pads straddle the chest pad, steel grips project towards the hands.
        path(
            [
                (-0.277, y, 1.78),
                (-0.113, 0.438 * s, 1.773),
                (-0.036, 0.474 * s, 1.507),
                (-0.029, 0.458 * s, 1.231),
            ],
            0.059,
            0.058,
            steel,
            0.007,
            "Fly arm",
        )
        vertical(-0.029, 0.459 * s, 1.263, 0.334, 0.071, leather, "Elbow roller")
        for z in [1.108, 1.425]:
            vertical(-0.029, 0.459 * s, z, 0.013, 0.063, gun, "End cap")
        rod((-0.036, 0.475 * s, 1.494), (0.078, 0.331 * s, 1.488), 0.019, satin)
        grip((0.079, 0.331 * s, 1.487), (0.069, 0.296 * s, 1.289))
        # Bellcrank, pushrod and short arm between overhead pivot and loading lever.
        beam((-0.273, y, 1.828), (-0.071, 0.144 * s, 1.825), 0.038, 0.049, satin)
        rod((-0.069, 0.144 * s, 1.824), (0.333, 0.326 * s, 1.858), 0.018, chrome, 0.002, "Tie rod")
        beam((0.337, 0.326 * s, 1.853), (0.235, 0.327 * s, 1.654), 0.061, 0.077, satin)
        cross(0.235, 0.185 * s, 1.654, 0.417, 0.042, gun)
        pivot(0.235, 0.338 * s, 1.654, 0.16, 0.066)
        box((0.43, 0.385 * s, 0.437), (0.094, 0.081, 0.767))
        beam((0.43, 0.385 * s, 0.733), (0.23, 0.324 * s, 1.655), 0.085, 0.074)
        path(
            [(0.231, 0.349 * s, 1.65), (0.146, 0.437 * s, 0.627), (0.364, 0.506 * s, 0.577)],
            0.066,
            0.077,
            satin,
            n="Weight lever",
        )
        loaded(0.364, 0.539, 0.577, s, 1, 0.177, 0.286)
        cross(0.629, 0.204 * s, 0.271, 0.456, 0.027, chrome, "Storage horn")
        box((0.438, 0.385 * s, 0.544), (0.124, 0.19, 0.073), black)


def fly_plate():
    # Reclined pec fly. Two inclined pivot assemblies follow the line of the back.
    chassis(-0.908, 0.571, 0.673, 1.747)
    seatpost(-0.412, 0.416, width=0.342, depth=0.285)
    beam((-0.358, 0, 0.09), (0.219, 0, 1.194), 0.09, 0.095)
    beam((0.537, 0, 0.076), (0.131, 0, 0.985), 0.092, 0.084)
    cross(-0.9, 0, 0.196, 0.692, 0.023, gun, "Foot bar")
    box((-0.901, 0, 0.132), (0.069, 0.071, 0.149))
    for s in sides:
        grip((-0.9, s * 0.094, 0.197), (-0.901, s * 0.343, 0.197), 0.029)

    def support(u):
        return (-0.159 + u * 0.481, 0, 0.559 + u * 0.877)

    x, y, z = support(0)
    pad((x - 0.154, y, z - 0.098), (x - 0.036, 0, z + 0.121), 0.326, 0.102, "Lower back")
    box((-0.127, 0, 0.552), (0.282, 0.099, 0.085))
    box((0.072, 0, 0.94), (0.089, 0.343, 0.723), steel, 0.012, 0.501, "Back frame")
    for s in sides:
        for a, b in ((0.14, 0.47), (0.493, 0.805)):
            p, q = V(support(a)), V(support(b))
            d = V((-0.087, 0.094 * s, 0.017))
            pad(p + d, q + d, 0.172, 0.111, "Split cushion")
        beam((0.397, 0.812 * s, 0.084), (0.465, 0.832 * s, 0.596), 0.081, 0.073)
        box((0.429, 0.809 * s, 0.079), (0.384, 0.084, 0.083))
        beam((0.547, 0, 0.068), (0.466, 0.784 * s, 0.578), 0.071, 0.072)
        pivot(0.462, 0.832 * s, 0.588, 0.123, 0.053)
        path(
            [(0.453, 0.834 * s, 0.59), (0.114, 0.895 * s, 0.328), (-0.156, 0.848 * s, 0.539)],
            0.072,
            0.064,
            n="Load rocker",
        )
        loaded(0.114, 0.933, 0.328, s, 1, 0.18, 0.26)
        beam((0.17, 0, 0.94), (0.25, 0.251 * s, 0.896), 0.085, 0.098)
        axis = (0.481, 0, 0.877)
        spindle((0.217, s * 0.257, 0.898), axis, 0.28, 0.062, satin, n="Inclined pivot")
        spindle((0.217, s * 0.257, 0.898), axis, 0.187, 0.081, gun, n="Pivot hub")
        path(
            [(0.221, 0.257 * s, 0.898), (0.161, 0.581 * s, 0.874), (-0.072, 0.858 * s, 0.965)],
            0.065,
            0.08,
            satin,
            0.006,
            "Pec lever",
        )
        rod((-0.153, 0.847 * s, 0.537), (0.154, 0.584 * s, 0.879), 0.023, chrome, 0.002, "Linkage")
        pivot(0.154, 0.582 * s, 0.878, 0.117, 0.043)
        rod((-0.074, 0.851 * s, 0.961), (-0.18, 0.804 * s, 1.039), 0.023, gun)
        grip((-0.178, 0.804 * s, 1.04), (-0.342, 0.738 * s, 0.798), 0.02)
        grip((-0.078, 0.854 * s, 0.968), (-0.233, 0.744 * s, 0.91), 0.017)
