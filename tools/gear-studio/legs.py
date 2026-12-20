"""Seated presses and knee machines. Roller positions describe the unloaded pose."""

import math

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
    tube,
    vertical,
)
from hardware import bolt, chassis, grip, loaded, pad, pin, pivot, roller, seat, tread
from machines import drive, tower
from mathutils import Vector as V


def side_handles(x, z, y=0.296):
    cross(x, 0, z - 0.052, y * 2 + 0.012, 0.021, satin, "Handle mount")
    for a in sides:
        rod((x, y * a, z - 0.051), (x - 0.108, y * a, z + 0.138), 0.019, gun, n="Grip riser")
        cross(x - 0.108, y * a, z + 0.138, 0.054, 0.023, satin, "Handle socket")
        grip((x - 0.116, y * a, z + 0.138), (x - 0.312, y * a, z + 0.158), 0.018)


def press_seat(x, z):
    seat(x, 0, z, 0.434, 0.39, 0.091, 0.119, "Seat")
    pad((x + 0.179, 0, z + 0.042), (x + 0.451, 0, z + 0.806), 0.394, 0.117)
    beam((x + 0.247, 0, z - 0.036), (x + 0.523, 0, z + 0.757), 0.09, 0.091)
    box((x + 0.049, 0, z - 0.074), (0.53, 0.162, 0.078))
    side_handles(x + 0.065, z - 0.016, 0.271)


def seatedpress_pin():
    chassis(-0.914, 0.968, 1.008, 0.822)
    tower(-0.449, 0.697, 1.642, -0.77)
    for x in [-0.333, 0.903]:
        cross(x, 0, 0.194, 0.532, 0.046, gun)
        box((x, 0, 0.137), (0.109, 0.115, 0.131))
    for x in [0.045, 0.537]:
        box((x, 0, 0.389), (0.093, 0.523, 0.077))
    for a in sides:
        y = 0.23 * a
        for x in [-0.333, 0.903]:
            box((x, y, 0.243), (0.118, 0.08, 0.17), gun)
        rod((-0.355, y, 0.29), (0.915, y, 0.29), 0.029, chrome, 0.003, "Horizontal guide")
        tube((0.014, y, 0.29), (0.573, y, 0.29), 0.052, 0.03, satin, "Seat slider")
        for x in [0.045, 0.537]:
            box((x, y, 0.352), (0.084, 0.089, 0.13))
        beam((-0.901, y, 0.075), (-0.719, y, 0.741))
        beam((-0.416, 0, 0.082), (-0.738, y, 0.488))
    box((0.332, 0, 0.205), (0.101, 0.101, 0.242), gun)
    box((-0.148, 0, 0.114), (1.063, 0.087, 0.064), satin, n="Enclosed cable channel")
    tread(-0.676, 0, 0.638, 0.651, 0.641, 1.346, "Fixed leg plate", 0.074)
    press_seat(0.238, 0.499)
    pin(0.037, -0.282, 0.371)


def seatedpress_plate():
    # Independent forward-swinging pedals suspended from high front bearings.
    chassis(-0.969, 0.871, 1.146, 0.693)
    press_seat(0.323, 0.504)
    box((0.378, 0, 0.253), (0.109, 0.132, 0.366))
    beam((0.84, 0, 0.066), (0.52, 0, 0.402))
    for a in sides:
        y = 0.383 * a
        box((-0.598, y, 0.079), (0.809, 0.092, 0.085))
        beam((-0.957, y, 0.071), (-0.627, y, 1.428), 0.081, 0.084)
        beam((-0.212, y, 0.074), (-0.626, y, 1.431), 0.085, 0.085)
        pivot(-0.63, y, 1.419, 0.167, 0.062)
        Y = 0.325 * a
        path([(-0.63, Y, 1.416), (-0.872, Y, 0.921), (-0.81, Y, 0.619)], 0.069, 0.087, satin)
        tread(-0.765, 0.163 * a, 0.631, 0.578, 0.309, 1.331, "Suspended pedal", 0.068)
        cross(-0.834, 0.423 * a, 0.743, 0.251, 0.033, gun)
        loaded(-0.833, 0.57, 0.743, a, 1, 0.195)
        beam((-0.599, y, 0.074), (-0.375, 0, 0.071))
        box((-0.194, y, 0.039), (0.124, 0.116, 0.078), black)
    box((-0.614, 0, 1.408), (0.078, 0.798, 0.073))


def knee_station(curl, stacked):
    chassis(-0.479, 0.699, 1.023, 0.93 if curl and not stacked else 0.665)
    # The seat has a free front edge. Only the external yoke crosses below the knees.
    box((0.125 if curl else 0.105, 0, 0.302), (0.094, 0.113, 0.491))
    box((0.102, 0, 0.552), (0.536, 0.185, 0.085), ry=0.088)
    seat(0.084, 0, 0.631, 0.481, 0.396, 0.094, 0.088, "Seat")
    pad((0.313, 0, 0.704), (0.533, 0, 1.371), 0.345, 0.101)
    beam((0.366, 0, 0.601), (0.602, 0, 1.344))
    beam((0.668, 0, 0.079), (0.366, 0, 0.665))
    side_handles(0.279, 0.571)
    if curl:
        # Support the bearings from under the SEAT. The roller must travel
        # under the knees, across the full width between the two levers.
        box((0.107, 0, 0.494), (0.085, 0.562, 0.076), n="Cantilever base")
        beam((0.365, 0, 0.067), (0.128, 0, 0.47), n="Seat brace")
    else:
        box((-0.182, 0, 0.306), (0.078, 0.647, 0.084))
        beam((-0.408, 0, 0.064), (-0.187, 0, 0.321))
    px = -0.222
    pz = 0.714
    rx, rz = (-0.697, 0.552) if curl else (-0.381, 0.297)
    # Extension presents the pad in front of the shin. A seated curl supports
    # the ankle from below and has a separate upper restraint.
    if curl:
        box((-0.116, 0.249, 0.738), (0.052, 0.058, 0.269), satin, n="Restraint column")
        pin(-0.116, 0.224, 0.679)
        cross(-0.115, 0.069, 0.857, 0.433, 0.021, gun)
        roller(-0.115, 0, 0.856, 0.42, 0.065, "Thigh restraint")
        for a in sides:
            vertical(-0.119, a * 0.184, 0.925, 0.094, 0.016, chrome)
            grip((-0.119, a * 0.184, 0.964), (0.021, a * 0.184, 1.057))
    if stacked:
        tower(0.114 if curl else -0.099, 0.732 if curl else 0.647, 1.615)
        drive(px, 0.47 if curl else 0.443, pz, 0.125 if curl else -0.325, 0.311, 0.166, positive=not curl)
    for a in sides:
        y = a * 0.292
        if curl:
            beam((0.116, 0.242 * a, 0.49), (px, 0.242 * a, pz), 0.058, 0.074, n="Cantilever")
            pivot(px, a * (0.302 if stacked else 0.33), pz, 0.185 if stacked else 0.244, 0.056)
        else:
            beam((-0.185, y, 0.313), (px, y, pz), 0.058, 0.071)
            pivot(px, y, pz, 0.135, 0.056)
        Y = (0.363 if curl else 0.337) * a
        beam((px, Y, pz), (rx, Y, rz), 0.053, 0.074, satin, n="Knee lever")
        bolt(rx, Y + a * 0.029, rz)
        if not stacked:
            # Split rollers allow left and right legs to pivot independently.
            roller(rx, 0.125 * a, rz, 0.212, 0.078, "Ankle pad" if curl else "Shin pad")
            cross(rx, a * 0.253, rz, 0.225 if curl else 0.193, 0.026, gun, "Split spindle")
            lx = 0.093 if curl else -0.531
            lz = 0.319 if curl else 0.387
            if curl:
                beam((px, a * 0.421, pz), (lx, a * 0.421, lz), 0.057, 0.067, n="Curl load arm")
            else:
                beam((rx, Y, rz), (lx, Y, lz), 0.061, 0.069)
            loaded(lx, 0.472 if curl else 0.391, lz, a, 1, 0.167, 0.249)
    if stacked:
        roller(rx, 0, rz, 0.489, 0.082, "Ankle pad" if curl else "Shin pad")
        cross(rx, 0, rz, 0.737 if curl else 0.686, 0.018, gun, "Roller spindle")


def quad_plate():
    knee_station(False, False)


def quad_pin():
    knee_station(False, True)


def seatedcurl_plate():
    knee_station(True, False)


def seatedcurl_pin():
    knee_station(True, True)


def prone(stacked):
    chassis(-0.836, 0.511, 0.752, 1.09)
    # Two slopes meet under the hips, with the shin free to bend after the short pad.
    A = (-0.852, 0, 0.625)
    B = (-0.073, 0, 0.771)
    C = (0.409, 0, 0.642)
    for p, q in [(A, B), (B, C)]:
        d = V(q) - V(p)
        v = (V(p) + V(q)) * 0.5
        seat(*v, d.length - 0.014, 0.419, 0.102, -math.atan2(d.z, d.x), "Prone pad")
        beam(V(p) - V((0, 0, 0.088)), V(q) - V((0, 0, 0.088)), 0.119, 0.096)
    for x, z in [(-0.754, 0.552), (0.268, 0.595)]:
        box((x, 0, z * 0.5 + 0.038), (0.09, 0.113, z - 0.037))
    cross(-0.743, 0, 0.519, 0.661, 0.018, satin)
    for a in sides:
        grip((-0.745, a * 0.321, 0.52), (-0.912, a * 0.321, 0.37))
    px = 0.423
    pz = 0.69
    box((0.407, 0, 0.319), (0.083, 0.683, 0.078))
    beam((0.478, 0, 0.076), (0.388, 0, 0.355))
    if stacked:
        tower(0.241, 0.699, 1.57)
        drive(px, 0.445, pz, 0.446, 0.315, 0.141)
    for a in sides:
        y = 0.305 * a
        beam((0.407, y, 0.317), (px, y, pz), 0.054, 0.069)
        pivot(px, y, pz, 0.144, 0.055)
        path([(px, y, pz), (0.668, y, 0.798), (0.884, y, 0.768)], 0.054, 0.065, satin, n="Prone lever")
        if not stacked:
            beam((px, y, pz), (0.741, y, 0.392), 0.051, 0.058)
            loaded(0.741, 0.349, 0.394, a, 1, 0.177)
            roller(0.885, 0.133 * a, 0.766, 0.219, 0.067, "Ankle pad")
            cross(0.885, 0.253 * a, 0.766, 0.145, 0.022)
    if stacked:
        roller(0.885, 0, 0.766, 0.479, 0.079, "Ankle pad")
        cross(0.885, 0, 0.766, 0.621, 0.017)


def lyingcurl_plate():
    prone(False)


def lyingcurl_pin():
    prone(True)


def kneeling(stacked):
    chassis(-0.678, 0.546, 0.76, 0.944)
    beam((-0.657, 0, 0.086), (-0.604, 0, 1.011), 0.087, 0.088)
    beam((0.034, 0, 0.072), (-0.519, 0, 0.954))
    box((-0.498, 0, 0.975), (0.371, 0.178, 0.088))
    seat(-0.502, 0, 1.056, 0.441, 0.497, 0.096, 0.098, "Forearm bench")
    cross(-0.651, 0, 0.973, 0.448, 0.018)
    box((0.25, 0, 0.302), (0.079, 0.646, 0.068))
    box((0.256, 0, 0.22), (0.089, 0.099, 0.297))
    if stacked:
        tower(0.088, 0.697, 1.568)
        drive(0.282, 0.441, 0.684, 0.409, 0.299, 0.128)
    for a in sides:
        y = 0.299 * a
        rod((-0.651, 0.204 * a, 0.973), (-0.794, 0.202 * a, 1.047), 0.018, gun, n="Low return")
        cross(-0.794, 0.202 * a, 1.047, 0.045, 0.024, satin, "Handle elbow")
        grip((-0.794, 0.202 * a, 1.049), (-0.83, 0.199 * a, 1.237), 0.018)
        box((0.25, y, 0.49), (0.067, 0.068, 0.413))
        pivot(0.282, y, 0.684, 0.143, 0.048)
        # Independent knee supports leave room for the opposite leg to sweep behind.
        box((0.182, 0.131 * a, 0.398), (0.068, 0.062, 0.212))
        box((0.182, 0.131 * a, 0.486), (0.271, 0.093, 0.05))
        seat(0.181, 0.132 * a, 0.541, 0.292, 0.228, 0.083, n="Knee rest")
        beam((0.282, y, 0.684), (0.654, y, 0.413), 0.052, 0.058, satin)
        roller(0.653, 0.139 * a, 0.411, 0.206, 0.068, "Curl roller")
        cross(0.653, 0.26 * a, 0.411, 0.129, 0.021)
        if not stacked:
            loaded(0.652, 0.346, 0.413, a, 1, 0.166, 0.234)
    if stacked:
        cross(0.654, 0, 0.412, 0.611, 0.017, gun, "Roller spindle")


def kneelcurl_plate():
    kneeling(False)


def kneelcurl_pin():
    kneeling(True)
