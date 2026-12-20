"""Dedicated stations for the horizontal lying press and the high-row lever."""

from geometry import beam, black, box, chrome, cross, gun, path, rod, satin, sides
from hardware import bolt, chassis, grip, loaded, pin, pivot, roller, seat, seatpost
from machines import drive, stack


def lyingpress_plate():
    # Head toward +X. The centre of the bench stays open all the way to the two handles.
    chassis(-0.688, 0.863, 0.558, 1.167)
    seat(-0.088, 0, 0.426, 1.27, 0.302, 0.098, n="Lying bench")
    box((-0.074, 0, 0.34), (1.191, 0.089, 0.075))
    for x in (-0.647, 0.391):
        box((x, 0, 0.22), (0.084, 0.09, 0.311))
    box((0.113, 0, 0.061), (0.094, 1.102, 0.08), n="Cross tie")
    for a in sides:
        y = 0.47 * a
        box((0.476, y, 0.067), (0.897, 0.092, 0.094))
        box((0.081, y, 0.042), (0.119, 0.111, 0.083), black, n="Foot")
        beam((0.846, y, 0.073), (0.853, y, 0.914), 0.084, 0.089)
        beam((0.856, y, 0.745), (0.541, y, 0.076), 0.067, 0.075)
        pivot(0.852, y, 0.921, 0.19, 0.068)
        # The plate horn remains outboard, separated from the grip and the upper arm.
        yy = 0.398 * a
        path(
            [(0.851, yy, 0.921), (0.496, yy, 0.994), (0.116, yy, 0.863)],
            0.084,
            0.076,
            satin,
            n="Press arm",
        )
        cross(0.115, 0.492 * a, 0.863, 0.274, 0.035, gun, "Handle socket")
        loaded(0.115, 0.57, 0.863, a, 1, 0.199, 0.303)
        grip((0.116, 0.357 * a, 0.863), (0.145, 0.174 * a, 0.869), 0.018)
        box((0.119, y, 0.441), (0.078, 0.082, 0.722), n="Stop post")
        box((0.119, y, 0.812), (0.088, 0.086, 0.035), black, n="Lever rest")
        beam((0.116, y, 0.534), (0.351, y, 0.073), 0.057, 0.063)
        for z in (0.291, 0.598):
            cross(0.852, 0.625 * a, z, 0.311, 0.024, chrome, "Storage")
            cross(0.852, 0.525 * a, z, 0.038, 0.038, gun, "Collar")
    box((0.854, 0, 0.701), (0.076, 0.963, 0.087), n="Rear tie")


def high_row(stacked):
    # Seat faces forward (-X). Pull the independent arms from above the head to the chest.
    chassis(-0.967, 0.584, 1.193, 0.796)
    seatpost(0.314, 0.492, width=0.349, depth=0.366)
    beam((0.047, 0, 0.089), (-0.038, 0, 1.051))
    box((-0.001, 0, 1.038), (0.146, 0.089, 0.084), satin, n="Chest bracket")
    seat(0.091, 0, 1.038, 0.329, 0.224, 0.098, 1.505, "Chest support")
    pin(-0.012, -0.065, 0.899)
    box((0.006, 0, 0.651), (0.133, 0.072, 0.076), n="Pad support")
    for a in sides:
        roller(0.055, 0.147 * a, 0.658, 0.221, 0.073, "Thigh pad")
        cross(0.055, 0.041 * a, 0.658, 0.128, 0.019, gun, "Pad shaft")
    px, pz = -0.836, 1.468
    box((px, 0, 1.271), (0.091, 0.901, 0.073), n="Rear tie")
    box((-0.286, 0, 0.071), (0.093, 0.98, 0.096), n="Floor tie")
    for a in sides:
        y = 0.454 * a
        box((-0.574, y, 0.072), (0.867, 0.097, 0.081))
        beam((-0.967, y, 0.083), (px, y, pz), 0.096, 0.098)
        beam((-0.217, y, 0.072), (-0.871, y, 1.104), 0.078, 0.082)
        pivot(px, y, pz, 0.178 if stacked else 0.229, 0.064)
        mid = 0.375 * a
        path(
            [(px, mid, pz), (-0.482, mid, 1.795), (-0.156, 0.314 * a, 1.834)],
            0.076,
            0.077,
            satin,
            n="High row arm",
        )
        rod((-0.156, 0.314 * a, 1.836), (-0.146, 0.314 * a, 1.616), 0.023, gun, n="Handle drop")
        cross(-0.156, 0.314 * a, 1.833, 0.107, 0.039, gun, "Pivot socket")
        cross(-0.147, 0.314 * a, 1.616, 0.077, 0.032, gun, "Handle head")
        bolt(-0.147, 0.358 * a, 1.616)
        grip((-0.147, 0.281 * a, 1.617), (-0.119, 0.114 * a, 1.582), 0.018)
        if stacked:
            # A separate stack for each side preserves the single-arm movement.
            x = -1.338
            stack(x, y, 1.788, a, count=13)
            box((-1.092, y, 0.082), (0.549, 0.097, 0.079), n="Lower housing")
            beam((-1.117, y, 1.269), (-0.856, y, 1.269), 0.077, 0.07, n="Upper tie")
            drive(px, 0.579 * a, pz, -0.72, 0.457 * a, 0.123, positive=True)
            box((-0.768, 0.552 * a, 0.083), (0.126, 0.261, 0.09), n="Cable housing")
        else:
            beam((px, 0.559 * a, pz), (-1.132, 0.559 * a, 1.173), 0.073, 0.077, n="Resistance lever")
            loaded(-1.132, 0.603, 1.173, a, 1, 0.199)
            for z in (0.257, 0.741):
                x = -0.963 + 0.086 * (z - 0.087)
                cross(x, 0.612 * a, z, 0.345, 0.025, satin, "Storage")
                cross(x, 0.523 * a, z, 0.039, 0.043, gun, "Collar")


def highrow_plate():
    high_row(False)


def highrow_pin():
    high_row(True)
