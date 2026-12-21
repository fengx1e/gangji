"""A measured rigid rocker and its optional plate horn. Lengths in metres."""

from math import atan2

from mathutils import Matrix, Vector


def side_pivot(y, top, bottom):
    """Solve for the height shared by two endpoints of a fixed-radius arc."""
    _, a, z = top
    _, b, w = bottom
    height = ((a - y) ** 2 - (b - y) ** 2 + z * z - w * w) / (2 * (z - w))
    sweep = atan2(w - height, b - y) - atan2(z - height, a - y)
    return height, sweep


def horn(pf, parent, start, sign, radius=0.163, count=2):
    x, y, z = start

    def loc(distance):
        return (x + sign * distance, y, z)

    pf.cyl("Load sleeve", 0.024, 0.244, loc(0.117), (0, 90, 0), "steel", parent=parent)
    pf.cyl(
        "Inside collar",
        0.038,
        0.033,
        loc(0.042),
        (0, 90, 0),
        "frame_mid",
        parent=parent,
    )
    for i in range(count):
        outer = 0.103 + 0.046 * i
        disc = pf.cyl(
            "Bumper",
            radius,
            0.044,
            loc(outer - 0.022),
            (0, 90, 0),
            "plate",
            48,
            0.004,
            parent,
        )
        pf.cyl(
            "Raised rim",
            radius * 0.864,
            0.006,
            loc(outer),
            (0, 90, 0),
            "rubber",
            48,
            0.002,
            parent,
        )
    pf.cyl(
        "Metal hub",
        0.048,
        0.013,
        loc(outer + 0.005),
        (0, 90, 0),
        "steel",
        parent=parent,
    )
    pf.cyl(
        "Latch", 0.032, 0.022, loc(outer + 0.021), (0, 90, 0), "accent", parent=parent
    )
    return disc


class Rocker:
    def __init__(self, pf, point, axis, sweep, name):
        self.anchor = Vector(point)
        self.axis = Vector(axis).normalized()
        self.sweep = sweep
        self.root = pf.empty(name, point)
        self.root.rotation_mode = "QUATERNION"
        self.marks = []
        self.pf = pf
        self.move(0.0)

    def radial(self, u):
        return Matrix.Rotation(self.sweep * u, 3, self.axis)

    def world(self, u, pt):
        return self.anchor + self.radial(u) @ Vector(pt)

    def plate(self, pt, s, radius=0.163):
        self.track(horn(self.pf, self.root, pt, s, radius))

    def track(self, child):
        assert child.parent == self.root
        self.marks.append((child, child.location.copy()))

    def move(self, u):
        self.root.rotation_quaternion = self.radial(u).to_quaternion()
        return self.root

    def error(self, progress):
        """Check evaluated world positions, also detecting slip along a sleeve."""
        return 1000 * max(
            (obj.matrix_world.translation - self.world(progress, point)).length
            for obj, point in self.marks
        )
