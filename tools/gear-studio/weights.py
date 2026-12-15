"""Free weights, handles and loading hardware."""

from math import cos, pi
from math import radians as deg

from geometry import (
    black,
    blue,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    edge,
    gun,
    lathe,
    leather,
    lime,
    path,
    rod,
    satin,
    sides,
    spindle,
    steel,
    tube,
    turn,
    unit,
    vertical,
)
from hardware import bolt, disk, grip, loaded, pivot
from mathutils import Vector as V


def db():
    for i in sides:
        x = i * 0.098
        with turn((x, 0, 0), (0, 0, 1), deg(-9)):
            z = 0.078
            cross(x, 0, z, 0.215, 0.0145, chrome, "Handle")
            cross(x, 0, z, 0.099, 0.0156, satin, "Knurling", 64, 0.001)
            for a in sides:
                cross(x, 0.062 * a, z, 0.013, 0.017, chrome)
                cross(x, 0.114 * a, z, 0.09, z / cos(pi / 6), dark, "Hex head", 6, 0.009)
                cross(x, 0.158 * a, z, 0.004, 0.059, black, "Inset", 6, 0.001)
                cross(x, 0.16 * a, z, 0.003, 0.046, edge, "Medallion", 6, 0.001)
                cross(x, 0.162 * a, z, 0.002, 0.039, dark, "Insert", 6, 0.0006)
                for dy in (0.046, 0.049, 0.052):
                    cross(x, a * dy, z, 0.001, 0.0159, gun, "Knurl band", 32, 0.0002)
                cross(x, a * 0.068, z, 0.006, 0.02, lime, "End stop")


def bar(x, z, r=0.0145, weight=False):
    cross(x, 0, z, 1.342, r, gun, "Bar")
    for a in sides:
        cross(x, a * 0.393, z, 0.515, r + 0.0006, gun, "Knurling")
        for d in [0.175, 0.407, 0.455, 0.622]:
            cross(x, d * a, z, 0.007, r + 0.0006, chrome, "Index mark")
        cross(x, a * 0.674, z, 0.033, 0.038, gun, "Collar")
        cross(x, a * 0.89, z, 0.419, 0.025, chrome, "Sleeve")
        cross(x, a * 1.098, z, 0.008, 0.022, gun, "End cap")
        cross(x, a * 1.102, z, 0.002, 0.015, lime, "Cap insert")
        if weight:
            disk(x, a * 0.714, z, a, 0.225)
            disk(x, a * 0.764, z, a, 0.19)
            cross(x, 0.808 * a, z, 0.035, 0.037, black, "Barbell clip")
            box((x - 0.033, a * 0.808, z + 0.018), (0.035, 0.029, 0.017), lime, 0.004, n="Clip latch")


def bb():
    bar(0, 0.225, weight=True)


def plate():
    for i in (-1, 1):
        # Two adjacent, independent discs, with central bores clear of the ground.
        y = i * 0.113
        with turn((0, y, 0), (1, 0, 0), pi / 2, delta=(i * 0.16, 0, 0.025)):
            disk(0, y, 0, 1, 0.155 if i < 0 else 0.207)
            circle((0, y + 0.022, 0), (0, 1, 0), 0.090, 0.002, lime if i < 0 else blue, "Size band")


def ez():
    p = [
        (0, -0.41, 0.026),
        (0, -0.323, 0.026),
        (-0.075, -0.219, 0.026),
        (0.015, -0.084, 0.026),
        (0.015, 0.084, 0.026),
        (-0.075, 0.219, 0.026),
        (0, 0.323, 0.026),
        (0, 0.41, 0.026),
    ]
    cord(p, 0.014, chrome, "Curled shaft", False, 0.016)
    for a in sides:
        cross(0, a * 0.412, 0.026, 0.029, 0.026, gun, "Collar")
        cross(0, a * 0.528, 0.026, 0.209, 0.0249, chrome, "Sleeve")
        cross(0, a * 0.634, 0.026, 0.006, 0.022, steel, "End plug")
        for idx in ([1, 2], [2, 3]):
            u = V(p[idx[0]])
            v = V(p[idx[1]])
            u.y *= a
            v.y *= a
            rod(u.lerp(v, 0.103), u.lerp(v, 0.897), 0.0146, satin, 0.001, "Angled knurl")


def kb():
    # Cast body, milled flat base, closed rounded bail with knurled-free handle.
    lathe(
        (0, 0, 0),
        (0, 0, 1),
        [
            (0.063, 0),
            (0.078, 0.018),
            (0.098, 0.064),
            (0.101, 0.097),
            (0.095, 0.134),
            (0.079, 0.16),
            (0.062, 0.174),
            (0.00001, 0.178),
            (0.00001, 0),
        ],
        dark,
        "Cast bell",
        96,
        0.006,
    )
    vertical(0, 0, 0.176, 0.004, 0.016, dark, "Casting top")
    cord(
        [
            (0, -0.063, 0.141),
            (0, -0.102, 0.219),
            (0, -0.085, 0.271),
            (0, 0.085, 0.271),
            (0, 0.102, 0.219),
            (0, 0.063, 0.141),
        ],
        0.0174,
        gun,
        "Kettlebell handle",
        False,
        0.056,
        12,
    )
    for a in sides:
        rod((0, 0.075 * a, 0.165), (0, 0.081 * a, 0.178), 0.0185, lime, 0.002, "Weight band")
    spindle((-0.098, 0, 0.088), (1, 0, 0), 0.006, 0.031, edge, 0.001, "Casting")
    spindle((-0.101, 0, 0.088), (1, 0, 0), 0.002, 0.026, dark, 0.001, "Casting")


def trap():
    with turn((0, 0, 0), (1, 0, 0), 0, (0, 0, 0.008)):
        hex_bar()


def hex_bar():
    # Closed diamond frame and a pair of raised neutral handles above low handles.
    for a in sides:
        y = 0.649 * a
        path(
            [
                (-0.305, 0, 0.03),
                (-0.305, a * 0.267, 0.03),
                (0, y, 0.03),
                (0.305, a * 0.267, 0.03),
                (0.305, 0, 0.03),
            ],
            0.047,
            0.048,
            steel,
            0.006,
            over=0.011,
        )
        box((0, y, 0.03), (0.086, 0.089, 0.058), steel, n="Yoke")
        cross(0, a * 0.861, 0.03, 0.398, 0.025, steel, "Sleeve")
        cross(0, a * 0.694, 0.03, 0.026, 0.038, black, "Collar")
        cross(0, a * 1.06, 0.03, 0.006, 0.021, satin, "End plug")
        y = 0.323 * a
        rod((-0.266, y, 0.03), (0.266, y, 0.03), 0.016, gun, 0.002, "Neutral grip")
        cord(
            [(-0.19, y, 0.03), (-0.118, y, 0.146), (0.118, y, 0.146), (0.19, y, 0.03)],
            0.016,
            gun,
            "High grip",
            False,
            0.044,
        )
        for z in [0.03, 0.146]:
            rod((-0.081, y, z), (0.081, y, z), 0.0166, satin, 0.001, "Knurl")
            for sign in sides:
                spindle((sign * 0.085, y, z), (1, 0, 0), 0.006, 0.0168, lime)
        for t in sides:
            box((0.248 * t, y, 0.03), (0.049, 0.06, 0.047), steel)


def safety():
    with turn((-0.064, 0, 0.032), (0, 1, 0), -0.128):
        padded_bar()


def padded_bar():
    cross(0, 0, 0.184, 1.22, 0.019, gun, "Cambered bar")
    cross(0, 0, 0.184, 0.448, 0.071, leather, "Neck pad", 64, 0.014)
    for a in sides:
        rod((0, a * 0.599, 0.184), (-0.064, a * 0.714, 0.032), 0.021, gun, 0.003, "Camber")
        cross(-0.064, a * 0.888, 0.032, 0.37, 0.025, chrome, "Sleeve")
        cross(-0.064, a * 0.724, 0.032, 0.025, 0.032, steel, "Collar")
        rod((0, a * 0.163, 0.185), (-0.489, a * 0.163, 0.08), 0.016, satin, 0.002, "Handle rod")
        rod(
            (-0.011, a * 0.163, 0.183),
            (-0.278, a * 0.163, 0.125),
            0.065,
            leather,
            0.013,
            "Shoulder bolster",
        )
        grip((-0.335, a * 0.163, 0.113), (-0.496, a * 0.163, 0.078), 0.021)


def landmine():
    # Compact floor pivot, distinct vertical swivel, horizontal yaw pin and open receiver.
    box((0.116, 0, 0.013), (0.37, 0.29, 0.026), steel, 0.011, n="Anchor plate")
    for a in sides:
        for i in [-0.03, 0.259]:
            vertical(i, a * 0.109, 0.03, 0.014, 0.017, satin, "Washer")
            vertical(i, a * 0.109, 0.04, 0.014, 0.012, gun, "Nut", 6)
    vertical(0.191, 0, 0.061, 0.074, 0.057, gun, "Swivel")
    vertical(0.191, 0, 0.048, 0.006, 0.058, lime, "Swivel ring")
    box((0.191, 0, 0.098), (0.115, 0.154, 0.025))
    for a in sides:
        box((0.191, 0.063 * a, 0.142), (0.102, 0.026, 0.107), r=0.012, n="Yoke")
        bolt(0.191, 0.081 * a, 0.155)
    pivot(0.191, 0, 0.155, 0.145, 0.041)
    axis = unit((-1, 0, 0.51))
    origin = V((0.191, 0, 0.155))
    rod(origin, origin + axis * 0.099, 0.024, satin, 0.001, "Neck")
    rod(origin + axis * 0.072, origin + axis * 0.094, 0.034, gun, 0.002, "Socket base")
    tube(origin + axis * 0.079, origin + axis * 0.463, 0.035, 0.0275, steel, "Open sleeve", 64)
    tube(origin + axis * 0.45, origin + axis * 0.465, 0.036, 0.027, satin, "Mouth", 64)
    tube(origin + axis * 0.441, origin + axis * 0.451, 0.036, 0.028, lime, "Marker", 64)


def detail_plate():
    box((0, 0, 0.28), (0.112, 0.101, 0.56), steel, 0.013, n="Moving arm")
    bolt(0, -0.052, 0.091)
    loaded(0, 0.061, 0.361, -1, 2, 0.197)
