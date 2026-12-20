"""Elbow and shoulder isolation machines."""

from math import cos, pi, sin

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
    # Curl and extension share the same seat, arm pad, elbow axle and lever radius.
    chassis(-0.51, 0.533, 0.958, 0.618)
    seatpost(0.238, 0.512, width=0.354, depth=0.317)
    beam((0.464, 0, 0.075), (0.478, 0, 0.856))
    pad((0.417, 0, 0.623), (0.435, 0, 0.918), 0.241, 0.09)
    box((-0.136, 0, 0.449), (0.093, 0.083, 0.755))
    beam((-0.481, 0, 0.071), (-0.136, 0, 0.691))
    seat(-0.042, 0, 0.907, 0.383, 0.565, 0.096, -0.411, "Arm support")
    box((-0.014, 0, 0.821), (0.343, 0.204, 0.054), steel, 0.006, -0.411)
    beam((-0.138, 0, 0.683), (0.075, 0, 0.889))
    box((-0.142, 0, 0.701), (0.104, 0.707, 0.083))
    ex, ez = -0.151, 0.947
    theta = 1.046 if extension else -0.423
    gx, gz = ex - 0.344 * cos(theta), ez + 0.344 * sin(theta)
    if stacked:
        tower(-0.152, 0.725, 1.662)
        drive(ex, 0.464, ez, -0.214, 0.323, 0.134, positive=not extension)
    for a in sides:
        y = a * 0.323
        beam((-0.142, y, 0.697), (ex, y, ez), 0.054, 0.062)
        pivot(ex, y, ez, 0.138, 0.049)
        Y = 0.381 * a
        cross(ex, 0.354 * a, ez, 0.019, 0.102, gun, "Angle selector")
        for i in range(9):
            t = -0.672 + 0.245 * i
            cross(ex - 0.083 * cos(t), 0.366 * a, ez + 0.083 * sin(t), 0.006, 0.007, satin, "Position")
        beam((ex, Y, ez), (gx, Y, gz), 0.045, 0.055, satin, 0.007, "Elbow lever")
        cross(ex, Y, ez, 0.086, 0.044, steel, "Pivot cover")
        bolt(ex, 0.429 * a, ez)
        pin(ex - 0.083 * cos(theta), Y - 0.035 if a < 0 else Y + 0.033, ez + 0.083 * sin(theta))
        # Each short stub terminates at its swivel. No axle passes through either hand.
        cross(gx, 0.322 * a, gz, 0.146, 0.016, chrome, "Handle pivot")
        cross(gx, 0.377 * a, gz, 0.061, 0.034, gun, "Swivel")
        bolt(gx, 0.412 * a, gz)
        cross(gx, 0.253 * a, gz, 0.036, 0.024, gun, "Swivel")
        grip((gx, 0.242 * a, gz), (gx + 0.021, 0.077 * a, gz + (0.019 if extension else -0.019)), 0.018)
        if not stacked:
            # Select the other side of the load arm when reversing the resistance.
            alpha = 0.76 if extension else -0.76
            lx, lz = ex + 0.487 * sin(alpha), ez - 0.487 * cos(alpha)
            beam((ex, 0.43 * a, ez), (lx, 0.43 * a, lz), 0.054, 0.059, steel, 0.008, "Weight lever")
            loaded(lx, 0.455, lz, a, 1, 0.158, 0.232)
            cross(ex, 0.447 * a, ez, 0.06, 0.061, gun, "Hub")
            bolt(ex, a * 0.48, ez)


def curl_plate():
    elbow(False, False)


def curl_pin():
    elbow(True, False)


def extension_pin():
    elbow(True, True)


def extension_plate():
    elbow(False, True)


def dips_station(stacked):
    # The seated user faces -X. The grips project forward from sockets beside the backrest.
    # Keep the thighs clear and leave the full underside of each grip open.
    chassis(-0.563, 0.791, 0.783, 1.052)
    seatpost(-0.034, 0.475, width=0.39, depth=0.391)
    beam((0.186, 0, 0.081), (0.292, 0, 1.22), 0.084, 0.086)
    pad((0.155, 0, 0.571), (0.223, 0, 1.203), 0.313, 0.114)
    box((0.521, 0, 0.187), (0.098, 0.863, 0.092))
    box((0.521, 0, 0.124), (0.106, 0.107, 0.123))
    px, pz = (0.525, 0.492) if stacked else (0.423, 0.934)
    cross(px, 0, pz, 0.88, 0.034, gun, "Dip spindle")
    for a in sides:
        y = 0.384 * a
        beam((0.773, y, 0.073), (px, y, pz), 0.081, 0.082)
        beam((0.518, y, 0.186), (px, y, pz), 0.069, 0.076)
        pivot(px, y, pz, 0.158, 0.057)
        # Same neutral grip orientation. The selectorized arm rises from a low rear bearing.
        start = (0.027, 0.282 * a, 0.785 if stacked else 0.849)
        if stacked:
            joint = (0.134, 0.326 * a, 0.688)
            tip = (-0.24, 0.274 * a, 0.883)
        else:
            joint = (0.175, 0.362 * a, 0.881)
            tip = (-0.248, 0.274 * a, 0.861)
            beam((px, y, pz), (0.861, y, 0.646), 0.069, 0.076)
            loaded(0.862, 0.432, 0.646, a, 1, 0.196)
            brace(0.526, 0.191, 0.815, 0.55, y, 0.056)
            box((0.814, y, 0.582), (0.077, 0.072, 0.099), gun, n="Rear stop")
            box((0.814, y, 0.638), (0.083, 0.076, 0.028), black, n="Rear buffer")
        path(
            [(px, y, pz), joint, (0.068, 0.319 * a, start[2] - 0.016 if stacked else start[2])],
            0.068,
            0.058,
            satin,
            n="Dip lever",
        )
        cross(
            0.063, 0.302 * a, start[2] - 0.013 if stacked else start[2], 0.097, 0.041, gun, "Dip socket"
        )
        bolt(0.063, 0.353 * a, start[2] - 0.013 if stacked else start[2], 0.8)
        rod(
            (0.076, 0.289 * a, start[2] - 0.024 if stacked else start[2]),
            tip,
            0.014,
            chrome,
            0.001,
            "Dip handle core",
        )
        rod(
            (0.043, 0.284 * a, start[2] - 0.005),
            (-0.002, 0.281 * a, start[2] + (0.011 if stacked else 0.002)),
            0.021,
            chrome,
            0.002,
            "Grip base",
        )
        grip(start, tip, 0.019)
        tread(-0.521, 0.144 * a, 0.137, 0.202, 0.192, 0.318)
        box((-0.527, 0.144 * a, 0.089), (0.103, 0.102, 0.083))
    if stacked:
        tower(0.382, 0.807, 1.693)
        drive(px, 0.503, pz, 0.498, 0.405, 0.142)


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
    z = 0.731 if shrug else 0.352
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
    if not stacked:
        tread(-0.205, 0, 0.093, 0.582, 0.609, 0, "Standing deck", 0.042)
        for x in (-0.459, 0.038):
            box((x, 0, 0.056), (0.079, 0.914, 0.069))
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
    tread(-0.352, 0, 0.082, 0.712, 0.551, 0, "Standing deck", 0.038)
    for x in (-0.589, -0.087):
        box((x, 0, 0.05), (0.083, 1.028, 0.069))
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
