"""Synchronous two-handed Y raise with a small fore/aft offset at the crossover."""

from math import sin, cos, radians
from cable_raise import Shoulder, unit


def install(recipe):
    def path(self, side, s, u):
        if not self.cross:
            raise ValueError("Crossed cable exercise expected")
        a = radians(-26 + 179 * u)
        b = a - 0.498 + 0.223 * u
        d = (1 - u) ** 3
        shift = recipe.get("stagger_grips", 0.63) * s
        upper = unit(s * sin(a), -0.671 + 0.289 * u * u - (0.414 + shift * 0.167) * d, -cos(a))
        fore = unit(s * sin(b), -0.832 + 0.315 * u * u - shift * 0.488 * d, -cos(b))
        return self.segments(side, s, upper, fore, unit(s * cos(a), -0.051, sin(a)))

    Shoulder.path = path
