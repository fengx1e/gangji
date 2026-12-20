"""Three calf raise stations with distinct foot, knee, shoulder and pelvic supports."""

from math import pi

from geometry import (
    beam,
    black,
    box,
    chrome,
    cross,
    edge,
    gun,
    rod,
    satin,
    sides,
    steel,
    turn,
)
from hardware import chassis, grip, loaded, pin, pivot, seat
from machines import brace, drive, stack


def toe_block(x):
    box((x, 0, 0.121), (0.105, 0.386, 0.103), steel, n="Raised step")
    box((x, 0, 0.17), (0.151, 0.525, 0.041), satin, 0.015, n="Toe block")
    for s in sides:
        y = s * 0.135
        box((x, y, 0.19), (0.148, 0.236, 0.024), black, 0.01, n="Tread pad")
        for j in range(9):
            box((x + (j - 4) * 0.015, y, 0.202), (0.007, 0.222, 0.004), edge, 0.001, n="Tread rib")


def standing(stacked):
    chassis(-0.485, 0.581, 0.967, 0.926)
    toe_block(-0.168)
    if stacked:
        stack(0.813, 0, 1.904)
        box((0.654, 0, 0.073), (0.422, 0.108, 0.086))
        beam((0.461, 0, 0.084), (0.461, 0, 1.853), 0.09, 0.09)
        box((0.57, 0, 1.844), (0.31, 0.145, 0.105))
        pivot(0.457, 0, 1.823, 0.228, 0.069)
        beam((0.459, 0, 1.824), (0.071, 0, 1.784), 0.106, 0.094, satin)
        # Cam and guarded belt are driven by the shoulder lever.
        drive(0.461, -0.209, 1.824, 0.461, 0, 0.133, positive=True)
        box((0.485, -0.148, 0.088), (0.126, 0.196, 0.079))
        cross(0.07, 0, 1.784, 0.522, 0.04, gun, "Front bridge")
    else:
        for s in sides:
            y = s * 0.316
            box((0.571, y, 0.956), (0.081, 0.081, 1.83))
            brace(0.288, 0.078, 0.57, 0.503, y, 0.057)
            pivot(0.57, y, 1.823, 0.131)
            beam((0.57, y, 1.823), (0.07, y, 1.784), 0.081, 0.087, satin, n="Shoulder lever")
            # A parallelogram carries both sleeves up with the shoulder beam.
            beam((0.27, y, 1.8), (0.27, y, 0.403), 0.069, 0.074, n="Load carrier")
            beam((0.566, y, 0.427), (0.273, y, 0.402), 0.057, 0.066, satin)
            for x, z in [(0.27, 1.8), (0.27, 0.404), (0.57, 0.429)]:
                pivot(x, y, z, 0.102, 0.038)
            loaded(0.267, 0.366, 0.405, s, 1, 0.186)
            box((0.235, y, 0.217), (0.078, 0.08, 0.276), steel, n="Lower stop")
            box((0.235, y, 0.36), (0.085, 0.084, 0.027), black)
            box((0.39, y, 0.083), (0.4, 0.101, 0.067))
        cross(0.567, 0, 1.617, 0.656, 0.041, gun)
        cross(0.07, 0, 1.784, 0.687, 0.041, gun, "Front bridge")
    for s in sides:
        y = s * 0.197
        # Fork the carrier before it reaches the shoulders, leaving the head corridor open.
        beam((0.069, y, 1.784), (-0.254, y, 1.748), 0.075, 0.069, satin, n="Shoulder fork")
        seat(-0.226, y, 1.661, 0.316, 0.143, 0.103, pi, "Shoulder cushion")
        box((-0.212, y, 1.725), (0.275, 0.123, 0.042))
        rod((-0.087, y, 1.738), (0.012, 0.238 * s, 1.637), 0.02, satin)
        grip((0.012, 0.238 * s, 1.639), (0.092, 0.241 * s, 1.478))


def calf_plate():
    standing(False)


def calf_pin():
    standing(True)


def donkey(stacked):
    chassis(-0.935, 0.811, 0.666, 1.015)
    toe_block(-0.142)
    # Forearm pads are fixed. Only the short, height-adjustable hip support moves.
    for s in sides:
        y = 0.21 * s
        beam((-0.888, y, 0.051), (-0.761, y, 0.963), 0.063, 0.074)
        box((-0.772, y, 0.934), (0.294, 0.118, 0.05))
        seat(-0.782, y, 1.003, 0.354, 0.164, 0.096, 0.09, "Forearm pad")
        rod((-0.872, y, 0.94), (-1.015, y, 0.958), 0.018, gun)
        grip((-1.013, y, 0.954), (-1.062, y, 1.151))
    cross(-0.764, 0, 0.939, 0.462, 0.031, gun)
    if stacked:
        stack(0.713, 0, 1.691)
        box((0.449, 0, 0.746), (0.11, 0.11, 1.424))
        box((0.467, 0, 1.437), (0.144, 0.359, 0.117))
        drive(0.449, -0.199, 1.438, 0.449, 0, 0.121, positive=True)
        pivot(0.449, 0, 1.438, 0.276, 0.065)
        beam((0.455, 0, 1.439), (-0.048, 0, 1.409), 0.118, 0.099, satin)
        beam((0.442, 0, 0.074), (0.149, 0, 0.543), 0.067, 0.075)
        beam((0.167, 0, 0.513), (0.442, 0, 0.515), 0.064, 0.065)
    else:
        for s in sides:
            y = 0.224 * s
            box((0.607, y, 0.081), (0.531, 0.09, 0.092))
            box((0.439, y, 0.77), (0.084, 0.088, 1.421))
            brace(0.797, 0.081, 0.439, 1.167, y)
            pivot(0.443, y, 1.443, 0.144, 0.066)
            beam((0.443, y, 1.443), (-0.048, y, 1.41), 0.071, 0.073, satin)
            beam((0.437, y, 1.434), (0.279, y, 0.749), 0.071, 0.074, satin)
            loaded(0.279, 0.268, 0.748, s, 1, 0.194, 0.322)
            for z in [0.3, 0.915]:
                cross(0.815, 0.368 * s, z, 0.312, 0.023, chrome, "Storage peg")
            box((0.814, y, 0.569), (0.07, 0.075, 0.991))
            beam((0.814, y, 1.052), (0.444, y, 1.44), 0.065, 0.076)
        cross(0.445, 0, 1.441, 0.559, 0.042, satin)
        cross(-0.044, 0, 1.414, 0.539, 0.039, gun)
    box((-0.052, 0, 1.429), (0.087, 0.091, 0.239))
    box((-0.052, 0, 1.405), (0.061, 0.063, 0.336), satin, n="Height slide")
    for j in range(4):
        cross(-0.052, 0, 1.255 + 0.027 * j, 0.065, 0.006, black)
    pin(-0.052, -0.064, 1.349)
    pivot(-0.05, 0, 1.237, 0.217, 0.041)
    box((-0.097, 0, 1.213), (0.247, 0.213, 0.043))
    seat(-0.117, 0, 1.136, 0.264, 0.403, 0.109, pi - 0.119, "Pelvic pad")


def donkey_pin():
    donkey(True)


def donkey_plate():
    donkey(False)


def seatcalf_pin():
    chassis(-0.553, 0.643, 0.616, 0.642)
    with turn((-0.757, 0, 0), (0, 0, 1), pi / 2):
        stack(-0.757, 0, 1.381, -1, count=13)
    box((-0.629, 0, 0.073), (0.298, 0.121, 0.087))
    beam((0.599, 0, 0.073), (0.394, 0, 0.487), 0.086, 0.097)
    box((0.422, 0, 0.439), (0.291, 0.091, 0.069))
    seat(0.431, 0, 0.518, 0.32, 0.318, 0.09, -0.098, "Seat")
    box((0.228, 0, 0.24), (0.096, 0.109, 0.368))
    pivot(0.224, 0, 0.402, 0.308, 0.059)
    drive(0.224, 0.255, 0.402, 0.215, 0.123, 0.092, positive=True)
    beam((0.224, 0, 0.405), (-0.15, 0, 0.353), 0.077, 0.076, satin, n="Knee lever")
    beam((-0.144, 0, 0.349), (-0.195, 0, 0.64), 0.068, 0.074)
    beam((-0.183, 0, 0.582), (-0.218, 0, 0.806), 0.059, 0.056, satin)
    pin(-0.183, -0.051, 0.582)
    cross(-0.217, 0, 0.813, 0.403, 0.034, gun)
    for s in sides:
        y = 0.141 * s
        box((-0.213, y, 0.799), (0.167, 0.124, 0.038))
        seat(-0.211, y, 0.726, 0.207, 0.147, 0.111, pi, "Knee restraint")
        grip((-0.208, y, 0.81), (-0.258, y, 1.004))
    toe_block(-0.227)
