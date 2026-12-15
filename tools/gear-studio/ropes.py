"""Training ropes. Swept strands retain their lay around curves."""

from math import cos, pi, sin

from geometry import (
    black,
    circle,
    cord,
    dark,
    edge,
    gun,
    lime,
    material,
    rod,
    satin,
    sides,
    spindle,
    tau,
    unit,
    vertical,
)
from mathutils import Vector as V


def braid(points, r, m, trim, n):
    pts = list(map(V, points))
    edge = V((1, 0, 0))
    distance = 0
    wires = [[] for _ in range(3)]
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)])
        # Parallel-transport a reference direction along the centre line.
        if i == 0 and abs(edge.dot(d)) > 0.97:
            edge = V((0, 1, 0))
        edge = unit(edge - d.dot(edge) * d)
        other = unit(d.cross(edge))
        if i:
            distance += (p - pts[i - 1]).length
        a = distance * tau / (r * 4.24)
        for j in range(3):
            t = a + tau * j / 3
            wires[j].append(p + (edge * cos(t) + other * sin(t)) * (r * 0.447))
    strands = [cord(path, r * 0.565, trim if j == 2 else m, n) for j, path in enumerate(wires)]
    return strands


def rope():
    # The two pivoting ends secure one continuous, coated speed cable.
    track = material("Wire jacket", (0.083, 0.122, 0.163), 0.11, 0.35)
    pts = [(-0.109, -0.039, 0.014), (-0.129, -0.065, 0.011), (-0.132, -0.109, 0.007)]
    for i in range(465):
        t = i / 464
        a = -2.498 + t * (tau * 2 + 4.996)
        r = 0.167 - 0.018 * t
        pts.append((r * cos(a), r * sin(a), 0.0029 + 0.0024 * t))
    pts.extend([(-0.129, 0.071, 0.01), (-0.109, 0.039, 0.014)])
    cord(pts, 0.0026, track, "Speed cable", rounding=0.006)
    for s in sides:
        y = 0.039 * s
        a = (1, 0, 0)
        spindle((-0.011, y, 0.014), a, 0.169, 0.0091, dark, 0.004, "Speed handle")
        spindle((-0.089, y, 0.014), a, 0.034, 0.011, gun, 0.003, "Bearing")
        spindle((-0.106, y, 0.014), a, 0.017, 0.006, satin, 0.002, "Swivel")
        spindle((0.031, y, 0.014), a, 0.103, 0.0135, black, 0.004, "Handle grip")
        spindle((0.08, y, 0.014), a, 0.013, 0.014, gun, 0.002, "End knob")
        spindle((-0.019, y, 0.014), a, 0.004, 0.0136, lime, 0.001, "Index ring")
        for i in range(10):
            circle((-0.009 + i * 0.0084, y, 0.014), a, 0.0135, 0.00056, edge, "Grip rib", 32)


def battle():
    # Six turns are set down one on top of the other. Leave the lower tail free.
    m = material("Twisted nylon", (0.012, 0.015, 0.02), 0.08, 0.431, 830)
    trim = material("Poly braid", (0.022, 0.027, 0.034), 0.06, 0.441, 782)
    r = 0.0195

    def loop(t):
        h = 0.0198 + 0.03845 * max(0, t / tau - 0.092)
        return V((0.309 * sin(t), -0.253 * cos(t), h))

    pts = [V((-0.414 + 0.006 * i, -0.253, 0.0198)) for i in range(69)]
    pts.extend(loop(i * tau / 288) for i in range(6 * 288 + 14))
    # Raise the exiting tail gradually above the coil so its free end can be held.
    for j in range(51):
        pts[-51 + j].z += 0.045 * (1 - cos(pi * j / 50)) / 2
    braid(pts, r, m, trim, "Battle rope strand")
    end = pts[-1]
    d = unit(end - pts[-3])
    for p, q in [(pts[0], V((-1, 0, 0))), (end, d)]:
        rod(p - q * 0.009, p + q * 0.174, 0.0208, black, 0.004, "Shrink grip")
        rod(p + q * 0.002, p + q * 0.023, 0.0213, gun, 0.001, "Grip collar")
        rod(p + q * 0.155, p + q * 0.16, 0.0214, lime, 0.001, "Index stripe")
        rod(p + q * 0.17, p + q * 0.179, 0.0213, dark, 0.002, "Grip end")


def climb():
    hemp = material("Hemp", (0.348, 0.19, 0.077), 0, 0.774, 652)
    golden = material("Natural fibre", (0.487, 0.285, 0.119), 0, 0.729, 576)
    # Extended length with the last few turns pooled at the foot of the rope.
    pts = [V((-0.18, 0, 1.482 - i * 0.006)) for i in range(218)]
    start = pts[-1]
    for i in range(1, 38):
        a = pi * 0.5 * i / 37
        pts.append(V((-0.18, 0.161 * (1 - cos(a)), start.z - 0.161 * sin(a))))
    for i in range(1, 546):
        a = i * tau / 223
        r = 0.178 + 0.049 * a / tau
        pts.append(V((-0.18 + r * (1 - cos(a)) - 0.046 * a / tau, 0.161 + r * sin(a), 0.019)))
    strands = braid(pts, 0.0187, hemp, golden, "Climbing strand")
    strands[0]["contact_path"] = [*pts[47], *pts[128], 0.0187]
    vertical(-0.18, 0, 1.476, 0.136, 0.0215, black, "Whipping")
    vertical(-0.18, 0, 1.534, 0.024, 0.0225, gun, "Crimp collar")
    cord(
        [
            (-0.18, -0.012, 1.515),
            (-0.18, -0.047, 1.628),
            (-0.18, 0, 1.666),
            (-0.18, 0.047, 1.628),
            (-0.18, 0.012, 1.515),
        ],
        0.012,
        hemp,
        "Eye splice",
        rounding=0.062,
    )
    p = pts[-1]
    d = unit(p - pts[-4])
    rod(p - d * 0.009, p + d * 0.123, 0.019, black, 0.002, "End wrap")
