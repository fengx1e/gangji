"""Rear drive elliptical and pendulum-suspended arc trainer."""

import math
from math import cos, sin, sqrt

from cardio import housing, lcd, shell
from geometry import (
    beam,
    black,
    box,
    chrome,
    cord,
    cross,
    dark,
    gun,
    path,
    rod,
    satin,
    sides,
    steel,
    turn,
    vertical,
)
from hardware import base, bolt, grip, pivot, tread


def long_pedal(x, y, z, tilt=0):
    with turn((x, y, z), (0, 1, 0), tilt):
        tread(x, y, z, 0.426, 0.194, 0, "Stride pedal", 0.044)
        for s in sides:
            box((x, y + 0.093 * s, z + 0.031), (0.417, 0.014, 0.048), shell, 0.006, n="Pedal edge")
        box((x - 0.201, y, z + 0.041), (0.024, 0.197, 0.079), shell, 0.009, n="Toe stop")


def elliptical():
    base(-0.791, 0.657)
    base(0.818, 0.673)
    box((0.01, 0, 0.099), (1.731, 0.223, 0.14), satin, 0.024, n="Low frame")
    cx = 0.578
    cz = 0.435
    cross(cx, 0, cz, 0.321, 0.338, shell, "Flywheel case", 112, 0.031)
    housing(
        [(0.272, 0.103), (0.986, 0.103), (0.953, 0.524), (0.794, 0.689), (0.486, 0.661), (0.306, 0.426)],
        0,
        0.294,
        shell,
        0.039,
        "Drive cowling",
    )
    cross(cx, 0, cz, 0.37, 0.245, gun, "Drive disc", 96, 0.017)
    cross(cx, 0, cz, 0.413, 0.111, dark, "Shaft cover", 80, 0.01)
    beam((-0.68, 0, 0.127), (-0.682, 0, 1.18), 0.125, 0.12, satin, 0.016, "Mast")
    box((-0.685, 0, 0.235), (0.161, 0.174, 0.147), dark, 0.032, n="Mast collar")
    hx = -0.652
    hz = 1.041
    cross(hx, 0, hz, 0.619, 0.069, shell, "Handle pivot")
    beam((-0.682, 0, 1.133), (-0.798, 0, 1.471), 0.109, 0.104, steel, 0.009)
    lcd(-0.785, 0, 1.483, 0.431, 0.314, 1.056)
    for s in sides:
        y = 0.252 * s
        X = cx + 0.194 * cos(0.509) * s
        Z = cz + 0.194 * sin(0.509) * s
        cross(X, y * 0.821, Z, 0.141, 0.035, chrome, "Crank pin")
        # Intersection of circles with fixed-length rocker and foot beam.
        dist = math.hypot(X - hx, Z - hz)
        a = math.atan2(Z - hz, X - hx) - math.acos((dist**2 + 0.796**2 - 1.257**2) / (2 * dist * 0.796))
        qx = hx + 0.796 * cos(a)
        qz = hz + 0.796 * sin(a)
        pivot(qx, y, qz, 0.107, 0.043)
        pivot(X, y, Z, 0.11, 0.042)
        beam((X, y, Z), (qx, y, qz), 0.066, 0.063, steel, 0.011, "Pedal beam")
        pitch = math.atan2(Z - qz, X - qx)
        xm = (qx + X) * 0.5
        zm = (qz + Z) * 0.5
        box((xm, y, zm + 0.032), (0.274, 0.136, 0.028), gun, 0.006, -pitch, "Pedal bracket")
        long_pedal(xm, y, zm + 0.057, -pitch)
        beam((qx, y, qz), (hx, y, hz), 0.057, 0.054, gun, 0.01, "Rocker")
        for j in (-1, 1):
            bolt(qx, y + j * 0.035, qz)
        pivot(hx, y, hz, 0.141, 0.078)
        xb = hx - 0.477 * cos(a)
        cord(
            [
                (hx, y, hz),
                (hx - 0.254 * cos(a), y * 1.039, hz + 0.222),
                (xb + 0.112, 0.29 * s, 1.457),
                (xb + 0.108, 0.293 * s, 1.481),
            ],
            0.019,
            shell,
            "Stride handle",
            rounding=0.104,
        )
        grip((xb + 0.109, 0.293 * s, 1.473), (xb + 0.071, 0.299 * s, 1.661), 0.02)
        cord(
            [
                (-0.683, 0, 1.14),
                (-0.64, 0.158 * s, 1.117),
                (-0.474, 0.174 * s, 1.176),
            ],
            0.018,
            gun,
            "Fixed handle support",
            rounding=0.072,
        )
        rod((-0.481, 0.174 * s, 1.171), (-0.473, 0.174 * s, 1.354), 0.019, dark, n="Fixed handgrip")
        rod((-0.479, 0.174 * s, 1.214), (-0.475, 0.174 * s, 1.308), 0.0197, satin, n="Heart rate sensor")


def arc():
    # Front resistance unit drives twin hanging arms. The foot platforms stay horizontal.
    base(-0.896, 0.439)
    cross(-0.641, 0, 0.666, 0.374, 0.375, steel, "Drive housing", 112, 0.031)
    housing(
        [
            (-0.828, 0.067),
            (-0.448, 0.084),
            (-0.281, 0.657),
            (-0.46, 0.94),
            (-0.739, 0.899),
            (-0.93, 0.522),
        ],
        0,
        0.312,
        steel,
        0.053,
        "Lower case",
    )
    beam((-0.897, 0, 0.073), (-0.75, 0, 0.427), 0.105, 0.158)
    beam((-0.581, 0, 0.943), (-0.856, 0, 1.287), 0.161, 0.129, satin, 0.02, "Console column")
    box((-0.743, 0, 1.273), (0.343, 0.513, 0.109), shell, 0.047, n="Tray")
    beam((-0.807, 0, 1.282), (-0.86, 0, 1.522), 0.084, 0.081)
    lcd(-0.866, 0, 1.543, 0.461, 0.377, 1.017)
    hx = -0.471
    hz = 1.015
    cross(hx, 0, hz, 0.692, 0.054, gun, "Handle pivot")
    beam((-0.626, 0, 0.899), (hx, 0, hz), 0.095, 0.109)
    for s in sides:
        y = 0.343 * s
        # Exterior arched frame and rear ground leg.
        xbase = 0.896
        box((xbase, y, 0.032), (0.18, 0.124, 0.064), dark, 0.029, n="Rear foot")
        vertical(-0.946, y, 0.052, 0.103, 0.064, black, "Front foot")
        path(
            [
                (-0.946, y, 0.065),
                (-0.797, y, 0.498),
                (-0.528, y, 0.864),
                (-0.229, y, 1.061),
                (0.12, y, 1.143),
                (0.237, y, 1.147),
            ],
            0.102,
            0.088,
            satin,
            0.014,
            "Arch",
        )
        beam((0.897, y, 0.058), (0.166, y, 1.135), 0.094, 0.091, satin, 0.014, "Rear support")
        box((0.388, y, 1.151), (0.806, 0.117, 0.118), shell, 0.037, n="Pendulum beam")
        box((0.391, y, 1.208), (0.705, 0.116, 0.016), gun, 0.008, n="Top trim")
        cross(-0.643, s * 0.254, 0.664, 0.248, 0.086, shell, "Stator")
        # Both suspended links have the same length and angle on a given side.
        dx = s * 0.213
        zfoot = 1.147 - sqrt(0.861**2 - dx**2)
        yi = s * 0.244
        for a in [-0.002, 0.48]:
            x = 0.197 + a
            pivot(x, y, 1.147, 0.119, 0.044)
            cross(x, 0.291 * s, 1.147, 0.143, 0.031, satin, "Upper joint")
            beam((x, yi, 1.147), (x + dx, yi, zfoot), 0.061, 0.062, steel, 0.011, "Suspended link")
            pivot(x + dx, yi, zfoot, 0.098, 0.045)
        box((0.436 + dx, yi, zfoot), (0.496, 0.061, 0.059), gun, n="Foot link")
        long_pedal(0.437 + dx, yi - 0.044 * s, zfoot + 0.052)
        # Equal pickup radii preserve the length of the tie through the
        # complete arc. The input crank and rod run in front of the wheel.
        k = 0.218 / 0.861
        X, Z = -0.643 + k * dx, 0.664 + k * (zfoot - 1.147)
        px, pz = 0.195 + k * dx, 1.147 + k * (zfoot - 1.147)
        cross(-0.643, 0.245 * s, 0.664, 0.158, 0.042, gun, "Input shaft")
        beam((-0.643, yi, 0.664), (X, yi, Z), 0.052, 0.068, gun, n="Input crank")
        cross(X, s * 0.259, Z, 0.091, 0.027, chrome, "Crank axle")
        pivot(X, yi, Z, 0.077, 0.041)
        beam((X, 0.28 * s, Z), (px, 0.28 * s, pz), 0.026, 0.043,
             satin, 0.005, "Connecting link")
        pivot(px, yi, pz, 0.113, 0.041)
        pivot(hx, y, hz, 0.129, 0.057)
        beam((hx, y, hz), (-0.643, y, 0.664), 0.059, 0.082, gun, n="Handle drive")
        # Life Fitness / Cybex Same Side Forward, matching the animated rig.
        Xh = hx + 0.425 * dx
        handle = cord(
            [
                (hx, y, hz),
                (Xh, 0.294 * s, 1.366),
                (Xh - 0.019, 0.276 * s, 1.626),
                (Xh + 0.027, 0.262 * s, 1.722),
                (Xh + 0.116, 0.261 * s, 1.718),
                (Xh + 0.147, 0.253 * s, 1.638),
            ],
            0.019,
            dark,
            "Arc grip",
            rounding=0.071,
        )
        handle["contact_path"] = [Xh - 0.0049, 0.28936 * s, 1.433, Xh - 0.017, 0.27787 * s, 1.599, 0.019]
        rod(
            (Xh - 0.0084, 0.28604 * s, 1.481),
            (Xh - 0.01564, 0.27919 * s, 1.58),
            0.0195,
            satin,
            0.007,
            "Pulse sensor",
        )
        vertical(-0.703, s * 0.175, 1.312, 0.046, 0.056, black, "Cup holder")
