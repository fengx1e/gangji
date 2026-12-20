"""Machine-specific alternatives with different user positions and power trains."""

from math import pi

from geometry import (
    beam,
    black,
    box,
    chrome,
    cross,
    gun,
    path,
    rod,
    satin,
    sides,
    turn,
)
from hardware import (
    bolt,
    chassis,
    grip,
    pad,
    pivot,
    seatpost,
)
from machines import drive, stack


def shrug_pin():
    # Seated selectorized shrug. The hands lift two loops at hip level with straight arms.
    chassis(-0.582, 0.726, 0.893, 0.918)
    seatpost(-0.168, 0.483, width=0.399, depth=0.372)
    pad((0.032, 0, 0.596), (0.122, 0, 1.262), 0.33, 0.106)
    beam((0.095, 0, 0.085), (0.192, 0, 1.225), 0.091, 0.086)
    with turn((0.796, 0, 0), (0, 0, 1), -pi / 2):
        stack(0.796, 0, 1.716, -1)
    box((0.734, 0, 0.078), (0.264, 0.138, 0.086))
    beam((0.177, 0, 1.158), (0.658, 0, 1.24))
    box((0.663, 0, 1.24), (0.103, 0.518, 0.071), n="Back tie")
    for s in sides:
        box((0.728, 0.233 * s, 1.24), (0.136, 0.065, 0.071))
        bolt(0.723, 0.268 * s, 1.24)
    cross(0.427, 0, 0.398, 0.938, 0.029, gun, "Rear shaft")
    drive(0.427, 0.501, 0.398, 0.44, 0.393, 0.124, positive=True)
    for a in sides:
        y = 0.401 * a
        box((0.101, y, 0.072), (1.087, 0.073, 0.073))
        beam((0.612, y, 0.075), (0.428, y, 0.399), 0.072, 0.081)
        beam((0.112, y, 0.071), (0.428, y, 0.399), 0.076, 0.068)
        pivot(0.427, y, 0.398, 0.119, 0.056)
        path(
            [(0.427, y, 0.398), (0.058, y, 0.281), (-0.342, y, 0.281)],
            0.067,
            0.071,
            satin,
            n="Lifting arm",
        )
        box((-0.251, y, 0.168), (0.077, 0.078, 0.126))
        box((-0.251, y, 0.238), (0.081, 0.089, 0.025), black, n="Rest")
        for x in (-0.331, -0.016):
            rod((x, y, 0.279), (x, y, 0.524), 0.023, gun)
            rod((x, y, 0.519), (x, 0.299 * a, 0.519), 0.019, satin)
            bolt(x, 0.425 * a, 0.285)
        rod((-0.345, 0.299 * a, 0.519), (-0.003, 0.299 * a, 0.519), 0.014, chrome, 0.002, "Grip core")
        grip((-0.303, 0.299 * a, 0.519), (-0.044, 0.299 * a, 0.519), 0.018)
