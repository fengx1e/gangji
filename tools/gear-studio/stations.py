"""Upper body stations with a clear user bay and independent weight carriers."""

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
    rod,
    satin,
    sides,
    spindle,
    steel,
    turn,
    vertical,
)
from hardware import base, chassis, disk, grip, pulley, seat, seatpost, tread
from machines import brace, guidepost, peg, stack, tower


def fly_station(reverse_delt):
    chassis(-0.622, 0.559, 0.908, 0.812)
    offset = 0.795 if reverse_delt else 0.612
    tower(0.495, offset, 1.802)
    # Curved overhead boom over the seat, supported behind the fixed torso pad.
    path([(0.495, 0, 0.071), (0.504, 0, 1.733), (0.346, 0, 1.914), (-0.195, 0, 1.914)], 0.11, 0.125)
    box((0.495, offset / 2, 1.713), (0.106, offset + 0.06, 0.078))
    box((-0.149, 0, 1.935), (0.395, 0.733, 0.122), steel, 0.043, n="Overhead transmission")
    seatpost(-0.207, 0.519)
    seat(
        0.053 if not reverse_delt else 0.104,
        0,
        1.013,
        0.60 if not reverse_delt else 0.44,
        0.237,
        0.089,
        -1.451 if not reverse_delt else -1.663,
        "Torso pad",
    )
    for z in (0.857, 1.126):
        beam((0.09 if not reverse_delt else 0.146, 0, z), (0.503, 0, z), 0.077, 0.061)
    if reverse_delt:
        peg(0.276, 0, 0.203)
        box((0.284, 0, 0.14), (0.096, 0.071, 0.142))
    for a in sides:
        x = -0.151
        y = 0.188 * a
        vertical(x, y, 1.85, 0.141, 0.042, gun, "Overhead pivot")
        vertical(x, y, 1.853, 0.048, 0.157, satin, "Range cam", 64)
        vertical(x, y, 1.822, 0.031, 0.144, black, "Cam face")
        for j in range(8):
            theta = (j - 3) * 0.34
            vertical(
                x + 0.119 * cos(theta),
                y + 0.119 * sin(theta),
                1.805,
                0.005,
                0.009,
                satin,
                "Range index",
                16,
            )
        vertical(x, y, 1.776, 0.095, 0.055, gun, "Arm hinge")
        if reverse_delt:
            # User faces the pad, handles together ahead of the shoulders.
            X = 0.57
            Y = 0.231 * a
            path(
                [(x, y, 1.742), (0.19, a * 0.313, 1.742), (X, Y, 1.689), (X, Y, 1.214)],
                0.046,
                0.053,
                satin,
            )
            grip((X, Y, 1.226), (X, Y, 1.017))
            grip((X, Y, 1.224), (X, 0.452 * a, 1.224))
        else:
            # User sits with back to the pad. Elbow supports are out to either side.
            X = -0.413
            Y = 0.593 * a
            path(
                [(x, y, 1.742), (-0.162, a * 0.54, 1.742), (X, Y, 1.482), (X, Y, 0.963)],
                0.047,
                0.058,
                satin,
            )
            vertical(X, Y, 1.119, 0.267, 0.074, leather, "Forearm pad", 64, 0.016)
            rod((X, Y, 1.261), (-0.516, Y, 1.247), 0.013, gun)
            grip((-0.517, Y, 1.238), (-0.517, Y, 1.411))
        vertical(x + 0.026, y + 0.095 * a, 1.808, 0.092, 0.015, lime, "Range pin")


def fly_pin():
    fly_station(False)


def reverse_pin():
    fly_station(True)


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
        beam((-0.179, y, 1.349), (-0.464, y, 1.348), 0.049, 0.049, satin)
        grip((-0.335, y, 1.349), (-0.587, a * 0.354, 1.349), 0.021)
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
    seat(-0.189, 0, 0.848, 0.406, 0.432, 0.093, n="Assistance pad")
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


def lateral_machine(stacked):
    chassis(-0.442, 0.583, 0.971, 0.871)
    seatpost(0.244, 0.501)
    box((-0.28, 0, 0.697), (0.095, 0.125, 1.26))
    box((-0.277, 0, 1.28), (0.122, 0.758, 0.123))
    box((-0.197, 0, 1.047), (0.167, 0.087, 0.293))
    seat(-0.085, 0, 1.051, 0.397, 0.203, 0.09, 1.548, "Chest pad")
    if stacked:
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
        rod((0.11, a * 0.404, 0.943), (-0.225, a * 0.375, 0.797), 0.016, gun)
        grip((-0.225, 0.375 * a, 0.797), (-0.298, 0.375 * a, 0.96))
        if stacked:
            spindle((-0.355, y, 1.27), (1, 0, 0), 0.056, 0.153, steel, 0.006, "Range cam", 64)
            spindle((-0.387, y, 1.27), (1, 0, 0), 0.01, 0.093, satin, 0.004, "Range plate", 48)
            box((-0.352, y, 0.713), (0.066, 0.079, 1.123), steel, n="Belt guard")
            beam((-0.357, y, 0.154), (-0.357, 0, 0.074))
        else:
            # Pendulum weights turn about the same fore-aft axis as the elbow pads.
            path([(-0.344, y, 1.268), (-0.582, y, 0.963), (-0.618, y, 0.737)], 0.063, 0.069)
            rod((-0.614, y, 0.746), (-0.925, y, 0.746), 0.025, chrome, 0.002, "Loading sleeve")
            with turn((-0.712, y, 0.746), (0, 0, 1), pi / 2):
                disk(-0.712, y, 0.746, 1, 0.172)
                cross(-0.712, y - 0.046, 0.746, 0.043, 0.041, satin)
    brace(0.14, 0.075, -0.272, 0.649, 0)


def lateral_pin():
    lateral_machine(True)


def lateral_plate():
    lateral_machine(False)
