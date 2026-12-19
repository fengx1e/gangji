"""Reusable seat, load-bearing connections and articulated handle arms, in metres."""
from mathutils import Vector
from variants import patch

from selector import tie


def foot(pf, x, y):
    pf.cyl("Floor isolator", 0.078, 0.029, (x, y, 0.0145), mat="rubber", bevel=0.008)
    pf.cyl("Foot boss", 0.058, 0.023, (x, y, 0.034), mat="frame_mid")


def rail(pf, start, end, width=0.103):
    return tie(pf, start, end, width, 0.053)


def tube(pf, name, points, radius=0.038, mat="frame", parent=None):
    for a, b in zip(points, points[1:]):
        pf.place_frame_bar(name, a, b, radius, mat, parent)
    for p in points[1:-1]:
        pf.sphere(name + " bend", radius, p, mat, parent)


class Seat:
    def seat_at(self, position, size):
        pf = self.pf
        x, y, z = position
        a, b = size
        self.seat = pf.pad("Upholstered seat", (a, b, 0.068), (x, y, z - 0.034))
        self.extra_contacts["pelvis / seat"] = ("trunk", self.seat)
        pf.box("Seat pan", (a - 0.026, b - 0.023, 0.029), (x, y, z - 0.077),
               mat="frame_mid", bevel=0.012)
        pf.box("Saddle", (0.148, 0.189, 0.043), (x, y, z - 0.106), bevel=0.014)
        pf.box("Seat slide", (0.079, 0.094, 0.136), (x, y, z - 0.174),
               mat="steel", bevel=0.012)
        height = z - 0.234
        pf.box("Pedestal", (0.132, 0.158, height), (x, y, 0.051 + height / 2), bevel=0.028)
        pf.box("Post cuff", (0.144, 0.17, 0.045), (x, y, height + 0.036),
               mat="frame_mid", bevel=0.015)
        for i in range(2):
            pf.cyl("Index", 0.005, 0.084, (x, y, z - 0.139 - 0.021 * i),
                   (0, 90, 0), "rubber")
        pf.cyl("Seat release", 0.014, 0.19, (x, y, height + 0.003), (0, 90, 0))
        for s in (-1, 1):
            pf.cyl("Seat knob", 0.024, 0.035, (x + s * 0.098, y, height + 0.003),
                   (0, 90, 0), "accent", bevel=0.007)
        rail(pf, (0, -0.105), (0, 0.158), 0.148)
        rail(pf, (-0.203, 0.133), (0.203, 0.133))
        for s in (-1, 1):
            foot(pf, s * 0.202, 0.133)

    def rest(self, front=False, z=0.834, width=0.214, length=0.236, skin=None):
        if skin is None:
            skin = patch(self, "trunk")
        pf = self.pf
        if not front:
            width, length = 0.254, 0.445
            z = 0.808
        s = -1 if front else 1
        band = skin[(abs(skin[:, 0]) < width / 2) & (abs(skin[:, 2] - z) < length / 2)]
        y = s * (float((s * band[:, 1]).max()) + 0.035)
        self.chest_pad = pf.pad("Torso rest", (width, 0.068, length), (0, y, z))
        pf.box("Back plate", (width - 0.018, 0.025, length - 0.015),
               (0, y + s * 0.042, z), mat="frame_mid", bevel=0.011)
        post = y + s * (0.176 if front else 0.093)
        self.post = post
        if front:
            pf.box("Reach adjuster", (0.055, 0.193, 0.071), (0, y - 0.131, z),
                   mat="steel", bevel=0.008)
            pf.box("Chest sleeve", (0.088, 0.132, 0.105), (0, post, z), bevel=0.019)
            pf.cyl("Reach lock", 0.019, 0.115, (0, post, z + 0.017), (0, 90, 0), "accent")
            tube(pf, "Chest column", [(0, post - 0.124, 0.059),
                                       (0, post, z - 0.172), (0, post, z)], 0.046)
            rail(pf, (0, post - 0.16), (0, 0.01))
        else:
            pf.box("Chair spine", (0.104, 0.084, 0.952), (0, post, 0.539), bevel=0.024)
            rail(pf, (0, 0.023), (0, post), 0.124)
            if getattr(self, "up", False) or getattr(self, "action", None):
                head = patch(self, "head")
                q = max(float(head[:, 1].max()) + 0.049, y + 0.006)
                pf.pad("Head pad", (0.204, 0.075, 0.208), (0, q, 1.141))
                pf.box("Head plate", (0.185, 0.026, 0.199), (0, q + 0.047, 1.141),
                       mat="frame_mid", bevel=0.011)
                tube(pf, "Head slide", [(0, post, 0.961), (0, post, 1.015),
                                         (0, q + 0.079, 1.11), (0, q + 0.079, 1.18)], 0.029)
        return post

    def tie_in(self, x, y, z, end_y):
        """Join the selector cabinet to the frame behind or ahead of the user."""
        pf = self.pf
        tube(pf, "Load bridge", [(0, y, z), (0.42 * x, y, z),
                                  (0.87 * x, end_y, z), (x, end_y, z)], 0.04)
        pf.box("Upper cleat", (0.075, 0.104, 0.139), (x, end_y, z),
               mat="frame_mid", bevel=0.019)

    def low_mount(self, c):
        pf = self.pf
        x, y, z = c
        s = 1 if x > 0 else -1
        px = x + s * 0.065
        pf.box("Pillow block", (0.078, 0.117, z + 0.014),
               (px, y, (z + 0.014) * 0.5 + 0.04), bevel=0.027)
        pf.cyl("Spindle sleeve", 0.062, 0.078, (px, y, z), (0, 90, 0), "frame")
        # Two short forks leave both foot positions open. The rear tie is
        # under the seat. No floor member crosses the user's shoe envelope.
        rail(pf, (px, y - 0.063), (px, y + 0.077))
        foot(pf, px, y)
        rail(pf, (px, y + 0.031), (s * 0.33, 0.125), 0.088)
        rail(pf, (s * 0.33, 0.125), (0, 0.133), 0.108)
        if y < -0.664:
            tube(pf, "Front gusset", [(px, y, z * 0.78), (px, y + 0.151, 0.062)], 0.03)

    def sweep_arm(self, rocker, end, forward=-0.087):
        """Bent tube. All intermediate points are in the bearing's rigid frame."""
        pf = self.pf
        tip = Vector((0, end.y, end.z))
        bend = Vector((0, forward, 0))
        tube(pf, "Lever", [Vector((0, 0, 0)), tip * 0.46 + bend,
                           tip * 0.80 + 0.74 * bend, tip], 0.034, "frame", rocker.root)
        self.link(rocker, tip, end, 0.016, "steel")
        pf.cyl("Grip knuckle", 0.042, 0.073, tip, (0, 90, 0), "frame_mid",
               bevel=0.012, parent=rocker.root)
        s = 1 if rocker.anchor.x > 0 else -1
        pf.cyl("Knuckle cap", 0.024, 0.011, tip + Vector((s * 0.037, 0, 0)),
               (0, 90, 0), "steel", parent=rocker.root)
