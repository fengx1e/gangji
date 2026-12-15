"""Chest-supported T row with a free lever or a low cable return."""

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    gun,
    rod,
    satin,
    sides,
    steel,
)
from hardware import chassis, grip, loaded, pivot, pulley, seat, tread
from machines import stack


def row_station(stacked):
    # The chest support straddles the lever. Leave an open path from the pivot to the handle.
    chassis(-0.779, 0.968, 0.691, 0.744)
    box((0.955, 0, 0.141), (0.104, 0.34, 0.153), n="Hinge pedestal")
    pivot(0.955, 0, 0.221, 0.31, 0.053)
    for s in sides:
        y = 0.216 * s
        for x, z in [(0.504, 0.269), (0.838, 0.197)]:
            box((x, 0.129 * s, 0.075), (0.084, 0.308, 0.086))
            box((x, y, (z + 0.06) / 2), (0.075, 0.087, z - 0.034))
        tread(0.691, y, 0.249, 0.461, 0.225, 0.239, "Split footrest", 0.048)
        # A pair of independent uprights carries the sloped pad without obstructing the bar.
        yy = 0.109 * s
        box((0.298, yy, 0.065), (0.604, 0.082, 0.084), n="Side support")
        for x in (0.054, 0.396):
            box((x, 0.073 * s, 0.06), (0.087, 0.183, 0.081))
        beam((0.321, yy, 0.075), (-0.041, yy, 1.004), 0.063, 0.074)
        beam((0.049, yy, 0.075), (0.185, yy, 0.425), 0.061, 0.065)
        beam((0.094, yy, 0.874), (-0.193, yy, 1.133), 0.05, 0.062, n="Chest cradle")
    box((-0.048, 0, 1.006), (0.084, 0.267, 0.068))
    seat(-0.007, 0, 1.072, 0.473, 0.293, 0.094, 0.735, "Chest support")
    beam((0.956, 0, 0.222), (-0.726, 0, 0.496), 0.073, 0.084, steel, n="Rowing lever")
    box((-0.477, 0, 0.231), (0.079, 0.082, 0.358), n="Rest post")
    box((-0.477, 0, 0.404), (0.088, 0.083, 0.026), black, n="Arm stop")
    if stacked:
        stack(-1.114, 0, 1.842, -1)
        box((-0.954, 0, 0.078), (0.457, 0.113, 0.097), n="Lower housing")
        for y in (-0.036, 0.036):
            box((-0.757, y, 0.14), (0.083, 0.025, 0.14), gun, n="Pulley mount")
        box((-0.692, 0, 0.446), (0.048, 0.066, 0.059), gun, n="Cable clevis")
        cross(-0.692, 0, 0.436, 0.08, 0.011, chrome, "Cable pin")
        pulley((-0.757, 0, 0.172), 0.068)
        cord(
            [(-0.692, 0, 0.446), (-0.692, 0, 0.155), (-0.739, 0, 0.108), (-0.963, 0, 0.104)],
            0.007,
            black,
            "Resistance cable",
            rounding=0.043,
        )
    else:
        for a in sides:
            loaded(-0.705, 0.053, 0.495, a, 2, 0.19, 0.273)
    beam((-0.322, 0, 0.421), (-0.34, 0, 0.609), 0.064, 0.069, satin, n="T stem")
    cross(-0.341, 0, 0.61, 0.554, 0.025, gun, "T bar")
    for s in sides:
        cross(-0.341, 0.268 * s, 0.61, 0.062, 0.031, satin, "End fitting")
        grip((-0.341, 0.291 * s, 0.61), (-0.314, 0.49 * s, 0.614), 0.018)
        # Parallel handles face back toward the pad and are supported only at the far end.
        rod((-0.341, 0.191 * s, 0.61), (-0.303, 0.191 * s, 0.618), 0.022, satin, n="Grip base")
        grip((-0.309, 0.191 * s, 0.617), (-0.124, 0.189 * s, 0.655), 0.018)


def tbar_plate():
    row_station(False)


def tbar_pin():
    row_station(True)
