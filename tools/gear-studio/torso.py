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
    # Upright version with a lumbar cushion and two shoulder pads flanking the neck.
    chassis(-0.693, 0.674, 0.854, 0.972)
    seatpost(0.053, 0.526, width=0.399, depth=0.398)
    tower(0.146, 0.72, 1.739, 0.128)
    pad((0.273, 0, 0.593), (0.335, 0, 0.91), 0.332, 0.111, "Lumbar cushion")
    pad((0.341, 0, 0.936), (0.428, 0, 1.29), 0.326, 0.103, "Back pad")
    beam((0.37, 0, 0.079), (0.359, 0, 0.817))
    beam((0.332, 0, 0.684), (0.501, 0, 1.263))
    box((0.137, 0, 0.082), (0.094, 0.943, 0.088))
    px, pz = 0.146, 0.886
    for a in sides:
        y = 0.384 * a
        beam((0.138, y, 0.083), (px, y, pz), 0.075, 0.071)
        beam((0.65, y, 0.074), (px, y, pz), 0.071, 0.073)
        pivot(px, y, pz, 0.143, 0.054)
        yy = 0.324 * a
        path([(px, yy, pz), (0.074, yy, 1.146), (-0.026, yy, 1.22)], 0.06, 0.062, satin, n="Crunch arm")
        cross(-0.023, 0.261 * a, 1.221, 0.191, 0.021, gun, "Shoulder axle")
        roller(-0.023, 0.178 * a, 1.221, 0.14, 0.074, "Shoulder pad")
        rod((-0.022, yy, 1.22), (-0.235, 0.276 * a, 1.207), 0.019, satin, n="Handle support")
        grip((-0.232, 0.276 * a, 1.208), (-0.255, 0.249 * a, 1.012), 0.018)
    drive(px, 0.488, pz, 0.139, 0.37, 0.137)
    beam((-0.594, 0, 0.087), (-0.284, 0, 0.413))
    box((-0.418, 0, 0.224), (0.082, 0.081, 0.329), n="Foot post")
    cross(-0.418, 0, 0.228, 0.608, 0.02, gun, "Ankle axle")
    for s in sides:
        roller(-0.418, 0.165 * s, 0.228, 0.234, 0.067, "Ankle roller")
    box((-0.294, 0, 0.386), (0.164, 0.089, 0.073), n="Leg rail")
    beam((-0.252, 0, 0.381), (0.048, 0, 0.362), 0.066, 0.063)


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
        rod((0.031, 0.328 * s, 0.453), (0.031, 0.328 * s, 0.646), 0.019, satin, n="Grip riser")
        cross(0.031, 0.328 * s, 0.645, 0.056, 0.028, gun, "Grip base")
        grip((0.019, 0.328 * s, 0.645), (-0.201, 0.314 * s, 0.672), 0.018)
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
        drive(0.117, 0.465, 0.824, 0.108, 0.34, 0.143, positive=True)
    else:
        # Load horn on the forward side of the axis opposes rearward extension.
        cross(0.116, 0.444, 0.824, 0.12, 0.038, gun, "Lever hub")
        beam((0.116, 0.481, 0.824), (-0.286, 0.481, 0.537), 0.073, 0.071, satin)
        loaded(-0.283, 0.524, 0.543, 1, 2, 0.19, 0.326)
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
    # Carry the turning crosshead well above the user, with the chest brace ahead of the torso.
    box((0.604, 0, 0.886), (0.108, 0.112, 1.668))
    brace(0.278, 0.087, 0.604, 0.605, 0)
    box((0.338, 0, 1.666), (0.648, 0.11, 0.122))
    vertical(0.052, 0, 1.604, 0.203, 0.056, satin, "Shoulder pivot")
    vertical(0.052, 0, 1.585, 0.055, 0.139, gun, "Bearing plate")
    vertical(0.052, 0, 0.272, 0.393, 0.081, steel, "Rotating seat post")
    vertical(0.052, 0, 0.207, 0.169, 0.193, gun, "Lower gearbox")
    vertical(0.052, 0, 0.382, 0.049, 0.213, satin, "Range selector")
    vertical(0.052, 0, 0.383, 0.057, 0.167, steel, "Seat hub")
    for i in range(14):
        t = i * tau / 14
        vertical(0.052 + 0.188 * cos(t), 0.188 * sin(t), 0.408, 0.004, 0.008, black, "Stop hole", 24)
    seat(0.052, 0, 0.493, 0.398, 0.439, 0.093, n="Rotating seat")
    box((0.053, 0, 0.418), (0.109, 0.643, 0.061), n="Seat crosshead")
    # Both treads turn with the seat. The front tips stay clear of the
    # tower even at the end of a 45 degree twist.
    for s in sides:
        y = s * 0.221
        beam((0.049, y, 0.418), (-0.316, y, 0.191), 0.049, 0.056, n="Foot outrigger")
        box((-0.344, s * 0.154, 0.18), (0.064, 0.177, 0.047), gun, n="Foot tie")
        tread(-0.374, s * 0.131, 0.218, 0.294, 0.196, 0.052, "Foot rest", 0.042)
        box((-0.252, s * 0.131, 0.247), (0.021, 0.195, 0.066), black, n="Heel cup")
        beam((-0.266, y, 0.237), (-0.286, y, 0.459), 0.041, 0.044, satin, n="Shin stay")
        roller(-0.289, s * 0.148, 0.458, 0.168, 0.045, "Leg restraint")
    for s in sides:
        y = s * 0.303
        box((0.046, y, 0.541), (0.084, 0.061, 0.295))
        with turn((0.038, y, 0.659), (1, 0, 0), s * pi / 2):
            seat(0.038, y, 0.723, 0.267, 0.276, 0.094, n="Hip restraint")
    with turn((0.052, 0, 0), (0, 0, 1), -0.259):
        box((-0.077, 0, 1.54), (0.386, 0.086, 0.083), satin, n="Pivot arm")
        beam((-0.223, 0, 1.535), (-0.223, 0, 1.058), 0.057, 0.068, gun)
        box((-0.209, 0, 1.068), (0.068, 0.548, 0.065), satin, n="Chest rail")
        seat(-0.133, 0, 1.012, 0.275, 0.335, 0.115, pi / 2, "Chest stop")
        for s in sides:
            y = 0.253 * s
            rod((-0.209, y, 1.068), (-0.271, y, 1.178), 0.019, gun, n="Grip link")
            cross(-0.274, y, 1.176, 0.069, 0.023, satin, "Grip base")
            grip((-0.271, y, 1.177), (-0.314, y, 0.97), 0.018)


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
