"""Press stations. The pivot-to-grip vector defines the initial direction of travel."""

from math import pi

from geometry import beam, box, chrome, cross, gun, path, rod, satin, sides, steel, turn
from hardware import bolt, chassis, grip, loaded, pad, pivot, seatpost
from machines import brace, drive, peg, stack, tower


def pressing_seat(x=0.163, back=0.19, z=0.493):
    seatpost(x, z)
    x0 = x + 0.18
    x1 = x0 + back
    pad((x0, 0, z + 0.091), (x1, 0, z + 0.851), 0.313, 0.105)
    beam((x0 + 0.062, 0, 0.075), (x0 + 0.062, 0, z + 0.167), 0.085, 0.087)
    beam((x0 + 0.073, 0, z + 0.091), (x1 + 0.073, 0, z + 0.814), 0.083, 0.08)
    bolt(x0 + 0.073, -0.045, z + 0.118)


def press_model(style, stacked):
    # Pivot X,Z and grip X,Z. For the same user facing -X, the tangent differs by model.
    px, pz, gx, gz, bk = {
        "level": (-0.143, 1.923, -0.193, 1.034, 0.101),
        "incline": (0.409, 1.973, -0.215, 1.133, 0.327),
        "decline": (-0.566, 1.952, -0.209, 1.012, 0.063),
        "shoulder": (0.56, 1.485, -0.174, 1.269, 0.152),
    }[style]
    shoulder = style == "shoulder"
    incline = style == "incline"
    slope = (px - gx) / (pz - gz)
    assert {
        "level": abs(slope) < 0.15,
        "incline": 0.5 < slope < 1,
        "decline": slope < -0.25,
        "shoulder": slope > 2.6,
    }[style]
    chassis(-0.641, 0.755, 1.359, 1.295)
    pressing_seat(0.109, bk, 0.499)
    for a in sides:
        y = a * 0.491
        box((0.052, y, 0.066), (1.412, 0.099, 0.083))
        if style == "decline":
            path([(0.709, y, 0.067), (0.675, y, 1.32), (0.267, y, pz), (px, y, pz)], 0.087, 0.095)
            brace(0.64, 1.245, px + 0.047, pz, y)
            brace(0.309, 0.066, 0.678, 0.681, y)
        elif incline:
            path([(0.659, y, 0.074), (0.637, y, 1.513), (px, y, pz)], 0.085, 0.104)
            brace(-0.268, 0.074, 0.579, 1.618, y)
        elif shoulder:
            path([(0.559, y, 0.06), (0.644, y, 1.107), (px, y, pz)], 0.085, 0.108)
            brace(-0.151, 0.074, 0.633, 1.129, y)
        else:
            path([(0.661, y, 0.073), (0.434, y, 1.443), (px, y, pz)], 0.088, 0.104)
            brace(-0.374, 0.067, 0.406, 1.44, y)
        pivot(px, y, pz, 0.179, 0.071)
        ay = a * 0.411
        midx = px + (gx - px) * 0.57
        midz = pz + (gz - pz) * 0.57
        bend = -0.106 if not shoulder else 0
        arm = [(px, ay, pz), (midx + bend, ay, midz + (0.119 if shoulder else 0.01)), (gx, ay, gz)]
        path(arm, 0.066, 0.076, satin, 0.011, "Press arm")
        bolt(gx, ay + a * 0.035, gz)
        # Short sockets end at the change in direction. Keep both gripping surfaces open.
        cross(gx, 0.393 * a, gz, 0.069, 0.026, gun, n="Handle spindle")
        grip((gx, 0.365 * a, gz), (gx - 0.012, 0.192 * a, gz), 0.018)
        if shoulder:
            rod((gx, 0.392 * a, gz), (gx - 0.059, 0.392 * a, gz - 0.008), 0.019, chrome, n="Front socket")
            grip((gx - 0.053, 0.392 * a, gz - 0.007), (gx - 0.209, 0.392 * a, gz - 0.026), 0.018)
        else:
            cross(gx - 0.012, 0.19 * a, gz, 0.047, 0.023, gun, "Grip elbow")
            grip((gx - 0.014, 0.19 * a, gz + 0.012), (gx - 0.039, 0.19 * a, gz + 0.162), 0.018)
        if stacked:
            if incline or style == "decline":
                # Independent stacks behind the arm bearings.
                X = 0.773
                Y = 0.736 * a
                with turn((X, Y, 0), (0, 0, 1), -pi / 2):
                    stack(X, Y, 1.854)
                beam((X, Y, 0.076), (0.698, y, 0.071), 0.086, 0.083)
                drive(px, 0.603 * a, pz, px, 0.458 * a, 0.106, positive=True)
                box(((X + px) / 2, 0.604 * a, 0.079), (X - px + 0.06, 0.096, 0.083), n="Return channel")
            elif a == 1:
                tower(0.118, 0.794, 1.737)
                drive(px, 0.584 * a, pz, 0.168, 0.463 * a, 0.114, positive=True)
        else:
            # The loaded end rises through the first part of the press.
            lx = min(px - 0.305, midx - 0.136) if not shoulder else -0.103
            lz = midz + 0.113 if not shoulder else gz + 0.294
            assert lx < px
            armX, _, armZ = arm[1]
            mount = (armX, ay, armZ)
            path([mount, (lx, ay, lz)], 0.074, 0.082, satin, 0.008, "Loading arm")
            cross(lx, 0.511 * a, lz, 0.25, 0.032, gun)
            loaded(lx, 0.642, lz, a, 1, 0.202)
            for z in [0.36, 0.837]:
                dx = 0.66
                cross(dx, y + a * 0.167, z, 0.359, 0.025, chrome, "Storage peg")
                link = {
                    "level": 0.661 - 0.227 * (z - 0.073) / 1.37,
                    "incline": 0.646,
                    "decline": 0.678,
                    "shoulder": 0.559 + 0.085 * (z - 0.06) / 1.047,
                }[style]
                if abs(dx - link) > 0.03:
                    beam((link, y, z), (0.683, y, z), 0.073, 0.061)
        for x in [-0.632, 0.743]:
            bolt(x, y + a * 0.049, 0.073)
    if stacked and not incline and style != "decline":
        # A single stack couples both arms through a transverse axle.
        cross(px, 0, pz, 0.956, 0.044, gun, "Link shaft")
    elif not shoulder:
        box((px + 0.052, 0, pz + 0.017), (0.069, 0.987, 0.064), steel, n="Crown")
    cross_x = {"level": 0.536, "incline": 0.652, "decline": 0.69, "shoulder": 0.629}[style]
    box((cross_x, 0, 0.856), (0.093, 1.028, 0.094), n="Rear crossmember")
    if not shoulder:
        # Low, rubber-faced initiation lever.
        pivot(-0.116, 0, 0.169, 0.098, 0.043)
        box((-0.119, 0, 0.115), (0.074, 0.076, 0.133))
        beam((-0.116, 0, 0.17), (-0.391, 0, 0.224), 0.036, 0.051, satin)
        peg(-0.394, 0, 0.224, 0.348)


def press_plate():
    press_model("level", False)


def press_pin():
    # Life Fitness Insignia. The grips travel forwards from independent floor pivots.
    chassis(-0.197, 0.588, 0.703, 0.813)
    tower(0.129, 0.751, 1.548, join_x=-0.102)
    seatpost(0.105, 0.48, width=0.318, depth=0.34)
    path([(0.368, 0, 0.068), (0.368, 0, 0.51), (0.548, 0, 1.296)], 0.081, 0.085)
    pad((0.299, 0, 0.544), (0.457, 0, 1.218), 0.348, 0.108)
    pad((0.459, 0, 1.23), (0.502, 0, 1.412), 0.229, 0.099, "Headrest")
    beam((0.456, 0, 0.898), (0.355, 0.751, 0.898), 0.064, 0.073)
    # Keep the return below the knees, inside the transverse housing.
    box((-0.102, 0, 0.119), (0.14, 0.749, 0.102), gun, 0.021, n="Drive housing")
    for a in sides:
        y = a * 0.411
        beam((-0.102, 0.347 * a, 0.114), (0.588, 0.347 * a, 0.062), 0.074, 0.078)
        drive(-0.102, 0.326 * a, 0.139, axle_to=y, r=0.096)
        pivot(-0.102, y, 0.139, 0.086, 0.047)
        # Start behind the front edge of the seat. Slight rear rake keeps
        # the working tangent close to horizontal across the press stroke.
        arm = [(-0.102, y, 0.139), (0.097, y, 0.537), (0.109, y, 0.625),
               (0.103, y, 0.716), (0.055, y, 1.068)]
        path(arm, 0.064, 0.069, satin, 0.012, "Press arm", over=0.006)
        bolt(0.061, y + 0.034 * a, 1.036)
        cross(0.061, 0.373 * a, 1.036, 0.06, 0.024, chrome, n="Handle spindle")
        grip((0.061, 0.351 * a, 1.036), (0.05, 0.168 * a, 1.052), 0.019)


def upperpress_plate():
    press_model("incline", False)


def upperpress_pin():
    press_model("incline", True)


def lowerpress_plate():
    press_model("decline", False)


def lowerpress_pin():
    press_model("decline", True)


def shoulder_plate():
    press_model("shoulder", False)


def shoulder_pin():
    press_model("shoulder", True)
