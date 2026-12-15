"""Glute-ham, flexion, extension and axial-rotation stations."""

from math import cos, pi, sin

from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    edge,
    gun,
    leather,
    meshpart,
    path,
    rod,
    satin,
    sides,
    steel,
    tau,
    turn,
    vertical,
)
from hardware import (
    base,
    bolt,
    chassis,
    disk,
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
from machines import brace, drive, tower


def half_round(pos, r=0.213, w=0.255):
    # Padded semicircle extruded along Y. Keep the two halves separated.
    profile = [(-r, -0.032), (r, -0.032)] + [
        (r * cos(pi * i / 48), r * sin(pi * i / 48)) for i in range(49)
    ]
    k = len(profile)
    v = [(x, s * w / 2, z) for s in sides for x, z in profile]
    f = [tuple(range(k)), tuple(range(k * 2 - 1, k - 1, -1))]
    for i in range(k):
        j = (i + 1) % k
        f.append((i, i + k, j + k, j))
    meshpart("GHD cushion", v, f, leather, 0.016, pos)
    x, y, z = pos
    for s in sides:
        cord(
            [
                (
                    x + (r + 0.0005) * cos(pi * i / 48),
                    y + s * (w / 2 - 0.021),
                    z + (r + 0.0005) * sin(pi * i / 48),
                )
                for i in range(49)
            ],
            0.002,
            edge,
            "Piping",
        )


def ghd():
    # Feet at +X, abdomen at -X. Longitudinal carriage adjusts the foot span.
    base(-0.715, 1.041)
    base(0.705, 0.913)
    for s in sides:
        box((-0.016, s * 0.387, 0.072), (1.467, 0.063, 0.082))
    box((-0.291, 0, 0.406), (0.092, 0.091, 0.68))
    box((-0.291, 0, 0.076), (0.085, 0.848, 0.083))
    box((-0.303, 0, 0.717), (0.368, 0.583, 0.047))
    beam((-0.698, 0, 0.065), (-0.292, 0, 0.529))
    box((0.638, 0, 0.244), (0.087, 0.086, 0.346))
    box((0.254, 0, 0.407), (1.088, 0.103, 0.103))
    box((0.642, 0, 0.089), (0.112, 0.872, 0.067))
    for j in range(14):
        cross(0.028 + 0.053 * j, 0, 0.405, 0.106, 0.009, black, "Carriage stop")
    box((0.529, 0, 0.407), (0.179, 0.129, 0.126), gun, n="Foot carriage")
    pin(0.529, -0.082, 0.41)
    box((0.53, 0, 0.709), (0.083, 0.085, 0.64))
    box((0.573, 0, 1.01), (0.093, 0.116, 0.42), gun)
    box((0.538, 0, 1.01), (0.104, 0.141, 0.121))
    pin(0.539, -0.09, 1.01)
    tread(0.675, 0, 1.008, 0.465, 0.512, -pi / 2, "Foot stop", 0.048)
    for z in (0.908, 1.123):
        beam((0.678, 0, z), (0.416, 0, z), 0.066, 0.061)
        cross(0.42, 0, z, 0.514, 0.024, satin)
        for s in sides:
            roller(0.42, s * 0.145, z, 0.204, 0.066, "Ankle bolster")
    for s in sides:
        half_round((-0.303, s * 0.152, 0.764))
        rod((-0.219, s * 0.26, 0.713), (-0.214, s * 0.365, 0.713), 0.021, satin)
        grip((-0.212, s * 0.365, 0.713), (-0.452, s * 0.365, 0.748))
        box((0.703, s * 0.376, 0.128), (0.068, 0.07, 0.139))
        cross(0.704, s * 0.407, 0.168, 0.101, 0.056, black, "Transport wheel")
        bolt(0.703, s * 0.463, 0.168)
    tread(0.163, 0, 0.125, 0.245, 0.825, 0, "Step")


def crunch_pin():
    # Semi-recumbent version with overhead handles and ankle/foot roller.
    chassis(-0.741, 0.673, 0.821, 0.685)
    tower(-0.132, 0.622, 1.638)
    for y in [-0.307, 0.307]:
        box((-0.071, y, 0.474), (0.076, 0.071, 0.834))
        box((-0.07, y * 0.5, 0.085), (0.101, 0.377, 0.086))
        pivot(-0.074, y, 0.855, 0.114, 0.062)
        beam((-0.074, y, 0.85), (0.417, y, 0.935), 0.066, 0.061, satin, n="Crunch arm")
        beam((-0.068, y, 0.852), (-0.629, y, 0.243), 0.057, 0.061, satin, n="Ankle arm")
    drive(-0.073, 0.427, 0.852, -0.073, 0.307, 0.133)
    beam((0.62, 0, 0.066), (0.417, 0, 0.807))
    beam((-0.568, 0, 0.089), (-0.197, 0, 0.684))
    box((0.033, 0, 0.708), (0.829, 0.106, 0.097), steel)
    seat(-0.035, 0, 0.79, 0.412, 0.371, 0.083, -0.129, "Seat")
    seat(0.327, 0, 0.872, 0.306, 0.365, 0.09, -0.227, "Back pad")
    cross(0.424, 0, 0.941, 0.684, 0.03, satin, "Upper pivot bar")
    seat(0.39, 0, 1.009, 0.299, 0.24, 0.087, -0.208, "Head support")
    for s in sides:
        rod((0.299, 0.31 * s, 0.925), (0.212, 0.285 * s, 0.979), 0.017, gun)
        grip((0.212, 0.285 * s, 0.979), (0.158, 0.285 * s, 1.159))
    roller(-0.626, 0, 0.244, 0.554, 0.059, "Ankle roller")
    cross(-0.626, 0, 0.244, 0.67, 0.021, gun)
    seat(-0.388, 0, 0.544, 0.582, 0.404, 0.083, -0.813, "Thigh support")
    beam((-0.568, 0, 0.251), (-0.158, 0, 0.681), 0.081, 0.073)


def crunch_plate():
    # Independent plate-loaded knee and upper-torso levers.
    chassis(-0.716, 0.579, 1.178, 1.018)
    seatpost(-0.102, 0.617, width=0.424, depth=0.377)
    box((-0.11, 0, 0.265), (0.095, 0.814, 0.092))
    box((0.502, 0, 0.452), (0.098, 0.091, 0.822))
    beam((0.498, 0, 0.817), (0.176, 0, 0.809), 0.093, 0.081)
    pad((0.123, 0, 0.662), (0.161, 0, 0.922), 0.361, 0.092, "Lumbar cushion")
    pad((0.134, 0, 0.959), (0.263, 0, 1.365), 0.344, 0.109, "Moving back pad")
    cross(0.296, 0, 1.245, 0.847, 0.032, satin)
    for s in sides:
        y = s * 0.392
        path([(0.542, y, 0.063), (0.397, y, 0.701), (0.218, y, 1.012)], 0.084, 0.082)
        box((0.514, y, 0.08), (0.298, 0.105, 0.08))
        beam((-0.109, y, 0.272), (0.212, y, 0.975), 0.061, 0.068)
        pivot(0.216, y, 1, 0.158, 0.062)
        path([(0.349, y, 0.482), (0.215, y, 1.001), (0.295, y, 1.241)], 0.071, 0.068, satin)
        loaded(0.351, 0.439, 0.481, s, 1, 0.163, 0.255)
        beam((0.298, y, 1.244), (0.256, 0.191 * s, 1.314), 0.059, 0.055, gun)
        rod((0.251, 0.191 * s, 1.311), (0.108, 0.186 * s, 1.426), 0.018, satin)
        grip((0.114, 0.186 * s, 1.421), (-0.033, 0.18 * s, 1.559))
        pivot(-0.109, y, 0.269, 0.142)
        beam((-0.111, y, 0.268), (-0.576, y, 0.237), 0.06, 0.059, satin)
    cross(-0.573, 0, 0.239, 0.844, 0.029, gun, "Knee shaft")
    for s in sides:
        roller(-0.572, s * 0.166, 0.239, 0.287, 0.078, "Ankle bolster")


def lumbar(stacked):
    chassis(-0.688, 0.531, 0.762, 0.749)
    seat(0.041, 0, 0.553, 0.528, 0.456, 0.108, -0.083, "Seat")
    roller(0.297, 0, 0.694, 0.434, 0.084, "Lumbar bolster")
    box((0.088, 0, 0.465), (0.462, 0.109, 0.073))
    beam((0.497, 0, 0.062), (0.264, 0, 0.465))
    beam((-0.519, 0, 0.088), (-0.103, 0, 0.462))
    box((0.309, 0, 0.562), (0.074, 0.099, 0.248))
    cross(0.031, 0, 0.453, 0.727, 0.024)
    for s in sides:
        grip((0.031, s * 0.342, 0.457), (-0.173, s * 0.342, 0.519))
    beam((-0.686, 0, 0.078), (-0.612, 0, 0.307), 0.073, 0.064)
    tread(-0.569, 0, 0.286, 0.284, 0.528, 0.907)
    box((0.109, 0.344, 0.533), (0.098, 0.086, 0.966))
    box((0.111, 0.178, 0.085), (0.108, 0.412, 0.092))
    brace(0.49, 0.084, 0.111, 0.794, 0.342)
    box((0.405, 0.344, 0.087), (0.329, 0.103, 0.081))
    pivot(0.118, 0.343, 0.823, 0.133, 0.067)
    beam((0.115, 0.339, 0.821), (0.313, 0.337, 1.099), 0.067, 0.069, satin, n="Back lever")
    cross(0.312, 0.048, 1.101, 0.627, 0.032, satin, "Roller spindle")
    roller(0.312, 0, 1.101, 0.502, 0.083, "Moving back roller")
    if stacked:
        tower(0.202, 0.698, 1.576, 0.124)
        drive(0.117, 0.465, 0.824, 0.108, 0.34, 0.143)
    else:
        # Load horn on the forward side of the axis opposes rearward extension.
        beam((0.116, 0.354, 0.824), (-0.286, 0.384, 0.537), 0.073, 0.071, satin)
        loaded(-0.283, 0.423, 0.543, 1, 2, 0.19, 0.326)
        cross(0.119, 0.411, 0.823, 0.068, 0.137, gun, "Range cam")
        pivot(0.118, 0.413, 0.823, 0.071)
        pin(0.111, 0.316, 0.895)


def back_pin():
    lumbar(True)


def back_plate():
    lumbar(False)


def twist_pin():
    chassis(-0.444, 0.672, 0.883, 0.841)
    tower(0.117, 0.666, 1.622, 0.283)
    box((0.604, 0, 0.81), (0.108, 0.112, 1.512))
    brace(0.278, 0.087, 0.604, 0.605, 0)
    box((0.338, 0, 1.521), (0.626, 0.11, 0.123))
    vertical(0.052, 0, 1.482, 0.243, 0.056, satin, "Shoulder pivot")
    vertical(0.052, 0, 1.437, 0.055, 0.139, gun, "Bearing plate")
    vertical(0.052, 0, 0.272, 0.393, 0.081, steel, "Rotating seat post")
    vertical(0.052, 0, 0.207, 0.169, 0.193, gun, "Lower gearbox")
    vertical(0.052, 0, 0.382, 0.049, 0.213, satin, "Range selector")
    vertical(0.052, 0, 0.383, 0.057, 0.167, steel, "Seat hub")
    for i in range(14):
        t = i * tau / 14
        vertical(0.052 + 0.188 * cos(t), 0.188 * sin(t), 0.408, 0.004, 0.008, black, "Stop hole", 24)
    seat(0.052, 0, 0.493, 0.398, 0.439, 0.093, n="Rotating seat")
    box((0.053, 0, 0.418), (0.109, 0.643, 0.061))
    for s in sides:
        y = s * 0.303
        box((0.046, y, 0.541), (0.084, 0.061, 0.295))
        with turn((0.038, y, 0.659), (1, 0, 0), s * pi / 2):
            seat(0.038, y, 0.723, 0.267, 0.276, 0.094, n="Hip restraint")
    with turn((0.052, 0, 0), (0, 0, 1), -0.259):
        cross(0.05, 0, 1.378, 0.758, 0.043, satin, "Yoke")
        for s in sides:
            y = 0.283 * s
            beam((0.046, y, 1.376), (0.143, y, 1.265), 0.083, 0.068, satin)
            seat(0.078, y, 1.267, 0.211, 0.154, 0.176, pi, "Shoulder stop")
            rod((0.043, y, 1.369), (-0.119, y, 1.244), 0.017, gun)
            grip((-0.119, y, 1.245), (-0.12, y, 1.059))
        vertical(0.23, 0, 1.288, 0.221, 0.038, gun)
        box((0.139, 0, 1.369), (0.231, 0.058, 0.068))
        seat(0.182, 0, 1.123, 0.26, 0.193, 0.082, -pi / 2, "Upper brace")


def twist_plate():
    # Standing push/pull variant. The platform between the left and right arms remains open.
    for x in (-0.644, 0.644):
        base(x, 1.615)
    for s in sides:
        y = 0.652 * s
        box((0, y, 0.067), (1.36, 0.083, 0.085))
        # The two moving handles face each other across the user's body.
        with turn((0, 0, 0), (0, 0, 1), pi if s < 0 else 0):
            path(
                [(-0.56, 0.65, 0.068), (-0.238, 0.65, 0.491), (0.267, 0.65, 0.492), (0.592, 0.65, 0.072)],
                0.084,
                0.083,
            )
            beam((0.264, 0.65, 0.494), (0.136, 0.65, 0.764), 0.083, 0.082)
            pivot(0.132, 0.653, 0.766, 0.187, 0.067)
            path(
                [(-0.476, 0.664, 1.377), (0.128, 0.664, 0.77), (0.207, 0.664, 0.228)],
                0.09,
                0.075,
                satin,
                0.011,
                "Twist arm",
            )
            path(
                [(-0.472, 0.665, 1.368), (-0.359, 0.664, 0.631), (0.136, 0.664, 0.765)],
                0.062,
                0.067,
                satin,
            )
            beam((-0.36, 0.669, 0.631), (0.206, 0.664, 0.23), 0.063, 0.075, satin)
            loaded(-0.356, 0.729, 0.631, 1, 1, 0.194, 0.273)
            cross(0.209, 0.829, 0.245, 0.346, 0.024, chrome, "Lower sleeve")
            disk(0.209, 0.778, 0.245, 1, 0.156)
            box((0.207, 0.65, 0.153), (0.113, 0.107, 0.14))
            box((0.211, 0.65, 0.214), (0.124, 0.121, 0.044), black)
            rod((-0.464, 0.656, 1.366), (-0.246, 0.382, 1.388), 0.022, gun)
            grip((-0.249, 0.385, 1.387), (-0.187, 0.341, 1.589), 0.018)
            for p in (-0.486, -0.279, 0.288, 0.492):
                bolt(p, 0.695, 0.067, 1.24)
