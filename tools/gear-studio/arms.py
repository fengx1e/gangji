"""Elbow and shoulder isolation machines."""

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
    steel,
    turn,
    vertical,
)
from hardware import (
    base,
    bolt,
    chassis,
    grip,
    loaded,
    pad,
    pin,
    pivot,
    roller,
    seat,
    seatpost,
    tread,
)
from machines import brace, drive, pads, stack, tower


def elbow(stacked, extension):
    # The rotation axis is just outside the pad at the elbow. The start grips are
    # below the elbow for the curl, above it for the extension.
    chassis(-0.532, 0.513, 0.975, 0.597)
    seatpost(0.376, 0.518, width=0.337, depth=0.311)
    box((-0.161, 0, 0.465), (0.093, 0.083, 0.793))
    beam((-0.501, 0, 0.071), (-0.161, 0, 0.712))
    seat(-0.052, 0, 0.942, 0.434, 0.56, 0.101, -0.425, "Arm support")
    box((-0.025, 0, 0.867), (0.391, 0.204, 0.054), steel, 0.006, -0.425)
    beam((-0.163, 0, 0.69), (0.081, 0, 0.919))
    box((-0.204, 0, 0.721), (0.104, 0.738, 0.083))
    ex = -0.253
    ez = 0.922
    gx = -0.482 if extension else -0.521
    gz = 1.156 if extension else 0.757
    if stacked:
        tower(-0.268, 0.683, 1.67)
        drive(ex, 0.463, ez, -0.293, 0.332, 0.14)
    for a in sides:
        y = a * 0.339
        beam((-0.198, y, 0.713), (ex, y, ez), 0.054, 0.066)
        pivot(ex, y, ez, 0.139, 0.051)
        Y = 0.383 * a
        path([(ex, Y, ez), (gx, Y, gz)], 0.041, 0.052, satin, 0.007, "Elbow lever")
        bolt(gx, Y + a * 0.026, gz)
        cross(gx, a * 0.275, gz, 0.225, 0.016, gun, "Handle pivot")
        grip((gx, 0.223 * a, gz), (gx + 0.024, 0.082 * a, gz + (0.023 if extension else -0.018)))
        if not stacked:
            # Opposite weight lever for extension, same side for flexion.
            lx = 0.085 if extension else -0.586
            lz = 0.681 if extension else 0.547
            path([(ex, Y, ez), (lx, Y, lz)], 0.054, 0.059, steel, 0.008, "Weight lever")
            loaded(lx, 0.427, lz, a, 1, 0.16, 0.218)
            cross(ex, Y, ez, 0.065, 0.081, gun, "Pivot cover")
    if stacked:
        # Link both grips in front of the support. No axle through the training surface.
        cross(gx, 0, gz, 0.217, 0.011, chrome, "Grip bridge")


def curl_plate():
    elbow(False, False)


def curl_pin():
    elbow(True, False)


def extension_pin():
    elbow(True, True)


def extension_plate():
    elbow(False, True)


def dips_station(stacked):
    chassis(-0.541, 0.731, 0.703, 1.009)
    seatpost(-0.047, 0.482)
    box((-0.26, 0, 0.407), (0.058, 0.066, 0.666))
    pads(-0.256, 0.693, 0.479, 0.066)
    pin(-0.256, -0.046, 0.567)
    beam((0.178, 0, 0.08), (0.207, 0, 0.975))
    pad((0.121, 0, 0.587), (0.156, 0, 1.058), 0.256, 0.09)
    box((0.552, 0, 0.226), (0.107, 0.949, 0.086))
    box((0.554, 0, 0.144), (0.095, 0.103, 0.134))
    for a in sides:
        y = a * 0.346
        beam((0.718, y, 0.079), (0.514, y, 0.938), 0.08, 0.082)
        beam((0.551, y, 0.21), (0.513, y, 0.822), 0.065, 0.077)
        box((0.481, y, 0.911), (0.128, 0.088, 0.106))
        pivot(0.468, y, 0.919, 0.15, 0.057)
        path(
            [(0.476, y, 0.921), (0.094, y, 0.817), (-0.291, y, 0.842)], 0.049, 0.064, satin, n="Dip lever"
        )
        grip((-0.111, y, 0.887), (-0.338, y, 0.886), 0.021)
        for x in [-0.124, -0.289]:
            vertical(x, y, 0.866, 0.053, 0.016, gun)
        if not stacked:
            beam((0.465, y, 0.925), (0.882, y, 0.738), 0.061, 0.069)
            loaded(0.871, 0.386, 0.741, a, 1, 0.186)
        tread(-0.491, 0.141 * a, 0.113, 0.183, 0.167, 0.319)
        box((-0.496, 0.141 * a, 0.084), (0.09, 0.083, 0.075))
    cross(0.468, 0, 0.919, 0.842, 0.033, gun, "Dip spindle")
    if stacked:
        tower(0.394, 0.752, 1.735)
        drive(0.468, 0.492, 0.919, 0.491, 0.385, 0.151)


def dips_plate():
    dips_station(False)


def dips_pin():
    dips_station(True)


def pullover_machine(stacked):
    chassis(-0.451, 0.723, 0.817, 1.083)
    seatpost(0.027, 0.501)
    box((0.312, 0, 0.71), (0.083, 0.079, 1.25))
    seat(0.22, 0, 0.978, 0.843, 0.307, 0.104, -1.532, "Backrest")
    for z in [0.712, 1.267]:
        beam((0.262, 0, z), (0.325, 0, z))
    box((-0.19, 0, 0.404), (0.054, 0.064, 0.633))
    pads(-0.194, 0.707, 0.47, 0.058)
    box((0.49, 0, 0.082), (0.081, 0.974, 0.077))
    for a in sides:
        y = 0.398 * a
        beam((0.68, y, 0.069), (0.14, y, 1.164), 0.077, 0.089)
        beam((0.495, y, 0.081), (0.361, y, 0.717), 0.069, 0.068)
        pivot(0.134, y, 1.175, 0.153, 0.061)
        Y = a * 0.339
        path(
            [(0.137, Y, 1.171), (0.051, Y, 1.49), (-0.295, Y, 1.675)],
            0.048,
            0.061,
            satin,
            0.007,
            "Pullover arm",
        )
        roller(0.017, 0.268 * a, 1.483, 0.159, 0.069, "Elbow support")
        grip((-0.288, a * 0.287, 1.676), (-0.288, 0.118 * a, 1.676))
        if not stacked:
            path([(0.129, y, 1.175), (0.623, y, 0.988), (0.779, y, 0.684)], 0.074, 0.065)
            loaded(0.779, 0.441, 0.691, a)
    cross(-0.292, 0, 1.675, 0.687, 0.014, chrome, "Pullover bar")
    if stacked:
        tower(0.297, 0.711, 1.799)
        drive(0.134, 0.489, 1.175, 0.35, 0.39)
    else:
        box((0.343, 0, 0.763), (0.087, 0.859, 0.087))


def pullover_plate():
    pullover_machine(False)


def pullover_pin():
    pullover_machine(True)


def ground_lift(stacked=False):
    shrug = not stacked
    # Open training bay. The user stands between the levers; no crossbar across the feet.
    back = 0.754
    z = 0.631 if shrug else 0.352
    base(back, 1.163)
    for a in sides:
        y = 0.442 * a
        box((0.115, y, 0.066), (1.425, 0.097, 0.086))
        box((-0.557, y, 0.045), (0.153, 0.122, 0.09), black, n="Foot")
        box((0.652, y, (z + 0.09) * 0.5), (0.085, 0.082, z - 0.043))
        brace(0.179, 0.079, 0.658, z - 0.053, y)
        pivot(0.653, y, z, 0.151, 0.059)
        box((-0.279, y, (z - 0.013) * 0.5), (0.069, 0.074, z - 0.105))
        box((-0.279, y, z - 0.05), (0.093, 0.085, 0.031), black, n="Rest")
        beam((0.658, y, z), (-0.48, y, z), 0.079, 0.071, satin, n="Lift arm")
        X = -0.255 if shrug else -0.305
        for x in [X - 0.113, X + 0.113]:
            rod((x, y, z), (x, 0.317 * a, z + 0.094), 0.014, gun)
        grip((X - 0.127, 0.318 * a, z + 0.094), (X + 0.127, 0.318 * a, z + 0.094))
        if not stacked:
            loaded(-0.401, 0.488, z, a, 2, 0.19)
        if shrug:
            rod((-0.416, y, z), (-0.416, 0.351 * a, z + 0.178), 0.016, gun)
            grip((-0.416, 0.356 * a, z + 0.174), (-0.416, 0.227 * a, z + 0.189))
            cross(0.653, 0.612 * a, 0.247, 0.367, 0.024, satin, "Storage")
    cross(0.653, 0, z, 0.891, 0.029, gun, "Rear hinge")
    if stacked:
        with turn((0.934, 0, 0), (0, 0, 1), -pi / 2):
            stack(0.934, 0, 1.535)
        box((0.831, 0, 0.068), (0.301, 0.134, 0.081))
        drive(0.653, 0.507, z, 0.75, 0.466, 0.11)
        tread(-0.211, 0, 0.112, 0.697, 0.663)
        for x in [-0.445, 0.077]:
            box((x, 0, 0.072), (0.061, 0.948, 0.079))


def shrug_plate():
    ground_lift()


def hinge_plate():
    # Dual-height triangular arms. Only sleeves moving with these arms carry the load.
    cross(0.664, 0, 0.764, 1.115, 0.034, gun, "Rear hinge")
    box((0.659, 0, 0.089), (0.103, 1.121, 0.097), n="Rear crossmember")
    box((0.605, 0, 0.433), (0.062, 1.026, 0.067), n="Frame tie")
    for a in sides:
        y = 0.499 * a
        arm = 0.392 * a
        box((0.012, y, 0.083), (1.522, 0.096, 0.114))
        for x in (-0.731, 0.742):
            vertical(x, y, 0.087, 0.144, 0.063, gun, "Post cap")
            vertical(x, y, 0.014, 0.028, 0.093, black, "Foot")
        box((0.664, y, 0.427), (0.098, 0.089, 0.693))
        beam((0.661, y, 0.606), (-0.213, y, 0.095), 0.084, 0.085)
        pivot(0.664, y, 0.764, 0.111, 0.064)
        pivot(0.664, arm, 0.764, 0.082, 0.058)
        for x, z in [(0.663, 0.517), (0.062, 0.256)]:
            cross(x, 0.642 * a, z, 0.284, 0.025, satin, "Storage")
            cross(x, 0.557 * a, z, 0.04, 0.034, black, "Storage collar")
            cross(x, 0.784 * a, z, 0.011, 0.025, gun, "End plug")
        beam((0.664, arm, 0.764), (-0.354, arm, 0.331), 0.073, 0.068, satin, n="Lift arm")
        beam((0.664, arm, 0.764), (-0.193, arm, 0.844), 0.063, 0.066, satin)
        beam((-0.193, arm, 0.844), (-0.354, arm, 0.331), 0.079, 0.077, satin)
        # Stop contacts the lever inboard of the lower loading sleeve.
        box((-0.333, 0.438 * a, 0.095), (0.103, 0.157, 0.074), gun, n="Stop base")
        box((-0.333, arm, 0.193), (0.074, 0.075, 0.157), gun, n="Stop support")
        box((-0.333, arm, 0.283), (0.074, 0.081, 0.038), black, n="Rest")
        for x, z, plates in [(-0.354, 0.331, 2), (-0.193, 0.844, 0)]:
            loaded(x, 0.438, z, a, plates, 0.179, 0.275)
            cross(x, 0.361 * a, z, 0.098, 0.038, gun, "Handle mount")
            rod((x, arm, z), (x - 0.342, 0.318 * a, z - 0.139), 0.015, chrome, 0.002, "Handle bar")
            grip((x - 0.134, 0.363 * a, z - 0.054), (x - 0.341, 0.318 * a, z - 0.139), 0.0175)


def hinge_pin():
    ground_lift(stacked=True)
