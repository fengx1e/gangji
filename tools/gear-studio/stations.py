"""Upper body stations with a clear user bay and independent weight carriers."""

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
from hardware import base, chassis, grip, loaded, pad, pulley, seat, seatpost, tread
from machines import brace, guidepost, stack, tower


def assisted():
    # The sliding knee pad rides on its own guide rails, not the steel plates.
    base(-0.671, 1.155)
    base(0.473, 1.161)
    with turn((0.455, 0, 0), (0, 0, 1), -pi / 2):
        stack(0.455, 0, 2.276, -1, True)
    for a in sides:
        y = 0.397 * a
        box((-0.092, y, 0.063), (1.171, 0.092, 0.081))
        path([(0.46, y, 0.077), (0.453, y, 1.873), (0.163, y, 2.214), (-0.343, y, 2.214)], 0.086, 0.092)
        brace(-0.489, 0.068, 0.454, 0.915, y)
        box((-0.179, y, 0.719), (0.087, 0.076, 1.32))
        beam((-0.185, y, 1.365), (0.451, y, 1.365), 0.069, 0.083)
        beam((-0.179, y, 1.349), (-0.245, 0.304 * a, 1.348), 0.049, 0.049, satin)
        cross(-0.244, 0.307 * a, 1.348, 0.072, 0.031, gun, "Dip socket")
        grip((-0.259, 0.304 * a, 1.349), (-0.507, 0.283 * a, 1.349), 0.019)
        for i in range(2):
            X = -0.601 + i * 0.233
            Z = 0.261 + i * 0.235
            box((X, y, Z / 2), (0.082, 0.081, Z - 0.013))
            tread(X, y, Z, 0.221, 0.203, 0.04, n="Step")
        guidepost(0.108, a * 0.18, 0.063, 2.151)
        vertical(0.108, a * 0.18, 0.823, 0.285, 0.046, satin, "Knee carriage")
        box((-0.088, 0.18 * a, 0.769), (0.418, 0.062, 0.076))
        grip((-0.328, 0.41 * a, 2.217), (-0.338, 0.677 * a, 2.093))
    box((0.104, 0, 0.088), (0.085, 0.832, 0.092))
    box((0.102, 0, 2.16), (0.114, 0.886, 0.083))
    box((0.099, 0, 0.798), (0.099, 0.434, 0.075))
    seat(-0.236, 0, 0.848, 0.407, 0.432, 0.093, n="Assistance pad")
    box((0.172, 0, 2.207), (0.61, 0.106, 0.09))
    for x in [0.404, 0.147]:
        pulley((x, 0, 2.19), 0.053)
    cord(
        [(0.451, 0, 2.119), (0.451, 0, 2.237), (0.102, 0, 2.237), (0.102, 0, 0.786)],
        0.0065,
        black,
        "Assistance cable",
        rounding=0.054,
    )
    cord(
        [(-0.332, -0.685, 2.09), (-0.332, -0.41, 2.217), (-0.332, 0.41, 2.217), (-0.332, 0.685, 2.09)],
        0.017,
        gun,
        "Chin bar",
        rounding=0.048,
    )
    for a in sides:
        grip((-0.318, 0.234 * a, 2.216), (-0.489, 0.214 * a, 2.203))


def lateral_pin():
    chassis(-0.442, 0.583, 0.971, 0.871)
    seatpost(0.244, 0.501)
    box((-0.28, 0, 0.697), (0.095, 0.125, 1.26))
    box((-0.277, 0, 1.28), (0.122, 0.758, 0.123))
    box((-0.197, 0, 1.047), (0.167, 0.087, 0.293))
    seat(-0.085, 0, 1.051, 0.397, 0.203, 0.09, 1.548, "Chest pad")
    tower(-0.267, 0.614, 1.734)
    for a in sides:
        y = 0.263 * a
        spindle((-0.182, y, 1.27), (1, 0, 0), 0.35, 0.047, satin, n="Shoulder pivot")
        spindle((-0.027, y, 1.27), (1, 0, 0), 0.059, 0.087, gun, n="Shoulder hub")
        path(
            [(-0.031, y, 1.269), (-0.061, a * 0.405, 1.008), (0.124, a * 0.405, 0.942)],
            0.055,
            0.061,
            satin,
            0.007,
            n="Lateral arm",
        )
        rod((0.016, a * 0.406, 0.943), (0.266, a * 0.406, 0.943), 0.07, leather, 0.011, "Arm roller")
        rod((0.11, a * 0.404, 0.943), (-0.186, a * 0.323, 0.862), 0.016, gun)
        grip((-0.186, 0.323 * a, 0.862), (-0.221, 0.314 * a, 1.029), 0.0175)
        spindle((-0.355, y, 1.27), (1, 0, 0), 0.056, 0.153, steel, 0.006, "Range cam", 64)
        spindle((-0.387, y, 1.27), (1, 0, 0), 0.01, 0.093, satin, 0.004, "Range plate", 48)
        box((-0.352, y, 0.713), (0.066, 0.079, 1.123), steel, n="Belt guard")
        beam((-0.357, y, 0.154), (-0.357, 0, 0.074))
    brace(0.14, 0.075, -0.272, 0.649, 0)


def lateral_plate():
    # Back-supported variant. The user's shoulders lie on the longitudinal bearing axes.
    chassis(-0.576, 0.771, 0.766, 1.103)
    seatpost(-0.083, 0.491, width=0.372, depth=0.365)
    beam((0.164, 0, 0.074), (0.316, 0, 1.235))
    pad((0.156, 0, 0.573), (0.253, 0, 1.246), 0.289, 0.104)
    box((0.42, 0, 1.158), (0.116, 0.77, 0.093))
    box((0.355, 0, 1.147), (0.122, 0.132, 0.088))
    for a in sides:
        y = 0.228 * a
        beam((0.751, 0.361 * a, 0.066), (0.417, 0.324 * a, 1.156), 0.079, 0.084)
        beam((0.72, 0.363 * a, 0.071), (0.199, 0, 0.315))
        spindle((0.367, y, 1.16), (1, 0, 0), 0.375, 0.038, chrome, n="Shoulder pivot")
        spindle((0.219, y, 1.16), (1, 0, 0), 0.061, 0.073, gun, n="Shoulder hub")
        end = (0.066, 0.324 * a, 0.892)
        path([(0.218, y, 1.161), (0.146, 0.358 * a, 0.958), end], 0.061, 0.059, satin, n="Lateral arm")
        # The hand is ahead of the elbow, not directly under the bearing.
        rod((0.144, 0.322 * a, 0.907), (-0.122, 0.322 * a, 0.857), 0.071, leather, 0.014, "Arm roller")
        rod((-0.101, 0.322 * a, 0.862), (-0.293, 0.283 * a, 0.859), 0.019, gun, n="Grip support")
        cross(-0.284, 0.286 * a, 0.859, 0.06, 0.026, satin, "Handle elbow")
        grip((-0.291, 0.281 * a, 0.861), (-0.32, 0.27 * a, 1.022), 0.0175)
        path(
            [(0.518, y, 1.161), (0.529, 0.572 * a, 0.975), (0.538, 0.611 * a, 0.66)],
            0.065,
            0.073,
            n="Weight arm",
        )
        spindle((0.532, y, 1.16), (1, 0, 0), 0.067, 0.066, gun, n="Lever hub")
        with turn((0.541, 0.611 * a, 0.661), (0, 0, 1), -a * pi / 2):
            # Rotate the complete horn so the plate normal coincides with the bearing axis.
            loaded(0.541, 0.644, 0.661, a, 1, 0.172, 0.259)
