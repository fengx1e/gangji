"""One reversible overhead pec / rear-delt machine in two selectable start positions."""

from math import cos, sin

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    gun,
    lime,
    path,
    rod,
    satin,
    sides,
    steel,
    tube,
    turn,
    vertical,
)
from hardware import chassis, grip, loaded, pad, pulley, seatpost
from machines import stack


def resistance(stacked):
    # Rear pulley sends both overhead cams to a common resistance carriage.
    x = 0.819
    if stacked:
        stack(x, 0, 1.875, -1, top=True)
        box((0.732, 0, 1.835), (0.252, 0.164, 0.094), n="Pulley housing")
    else:
        box((x, 0, 0.109), (0.142, 0.505, 0.123), steel, 0.009, n="Guide block")
        for a in sides:
            y = 0.124 * a
            vertical(x, y, 0.998, 1.764, 0.016, chrome, "Slide rail")
            vertical(x, y, 0.195, 0.062, 0.035, black, "Stop")
            tube((x, y, 0.232), (x, y, 0.469), 0.034, 0.0162, satin, "Bushing")
            cross(x, 0.202 * a, 0.346, 0.135, 0.039, steel, "Carriage bar")
            loaded(x, 0.257, 0.346, a, 1, 0.181, 0.278)
        box((x, 0, 0.35), (0.086, 0.345, 0.106), n="Lift carriage")
        box((x, 0, 1.836), (0.126, 0.394, 0.089), n="Top support")
        vertical(x, 0, 0.438, 0.092, 0.024, satin, "Cable eye")
        pulley((x - 0.069, 0, 1.762), 0.072)
        cord(
            [(x, 0, 0.46), (x, 0, 1.757), (x - 0.014, 0, 1.797), (x - 0.059, 0, 1.83), (0.648, 0, 1.83)],
            0.006,
            black,
            "Lift cable",
            rounding=0.018,
        )
    box((0.447, 0, 1.833), (0.697, 0.132, 0.099), n="Overhead transmission")


def fly_machine(stacked, reverse):
    chassis(-0.514, 0.829, 0.813, 0.762)
    seatpost(-0.193, 0.517, width=0.33, depth=0.394)
    # Short, nearly vertical pad for the back when facing out and the chest when facing in.
    pad((0.061, 0, 0.584), (0.094, 0, 1.261), 0.248, 0.101, "Torso support")
    path([(0.198, 0, 0.054), (0.161, 0, 1.646), (0.088, 0, 1.831)], 0.101, 0.097)
    beam((0.447, 0, 0.076), (0.184, 0, 0.68))
    for z in (0.721, 1.134):
        box((0.142, 0, z), (0.104, 0.132, 0.071), n="Pad bracket")
    resistance(stacked)
    x = -0.143
    box((0.012, 0, 1.834), (0.353, 0.149, 0.117), n="Head joint")
    box((x, 0, 1.856), (0.245, 0.599, 0.078), steel, 0.032, n="Bridge")
    for a in sides:
        y = 0.18 * a
        vertical(x, y, 1.8, 0.192, 0.043, satin, "Turntable")
        vertical(x, y, 1.8, 0.029, 0.148, gun, "Overhead cam")
        vertical(x, y, 1.778, 0.021, 0.145, satin, "Start disc")
        vertical(x, y, 1.904, 0.027, 0.052, gun, "Spindle cap")
        vertical(x, y, 1.922, 0.015, 0.026, chrome, "Lock nut", 6)
        for i in range(15):
            t = -0.6 + i * 0.233
            vertical(
                x + 0.122 * cos(t),
                y + a * 0.122 * sin(t),
                1.766,
                0.004,
                0.007,
                black,
                "Index position",
                16,
            )
        # The assembly rotates rigidly. Its bearing, wrap and handle radius stay fixed.
        with turn((x, y, 0), (0, 0, 1), a * (0.099 if reverse else 1.73)):
            path(
                [(x, y, 1.727), (x + 0.438, y, 1.727), (x + 0.588, y, 1.626), (x + 0.588, y, 1.322)],
                0.069,
                0.067,
                steel,
                0.012,
                "Pec arm",
            )
            vertical(x, y, 1.722, 0.079, 0.061, gun, "Arm joint")
            vertical(x + 0.122, y, 1.72, 0.114, 0.013, chrome, "Range lock")
            vertical(x + 0.122, y, 1.656, 0.029, 0.024, lime, "Mode selector")
            vertical(x + 0.588, y, 1.32, 0.081, 0.047, gun, "Handle socket")
            cross(x + 0.588, y, 1.32, 0.121, 0.022, satin, "Joint")
            # Open-bottom L handle gives a vertical and a transverse gripping option.
            vertical(x + 0.588, y, 1.162, 0.33, 0.019, chrome, "Lower post")
            vertical(x + 0.588, y, 1.003, 0.067, 0.028, satin, "Elbow")
            grip((x + 0.588, y, 1.274), (x + 0.588, y, 1.044), 0.02)
            rod((x + 0.588, y, 1.001), (x + 0.527, y, 1.001), 0.018, chrome, 0.002, "Grip base")
            grip((x + 0.533, y, 1.001), (x + 0.364, y, 1.001), 0.0185)


def fly_pin():
    fly_machine(True, False)


def reverse_pin():
    fly_machine(True, True)


def fly_plate():
    fly_machine(False, False)


def reverse_plate():
    fly_machine(False, True)
