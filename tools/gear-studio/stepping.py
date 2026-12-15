"""Running belt, rotating staircase and vertical climber."""

from math import cos, pi, sin

from cardio import housing, lcd, shell
from geometry import (
    amber,
    beam,
    black,
    box,
    cord,
    cross,
    dark,
    edge,
    gun,
    lime,
    material,
    red,
    ribbon,
    rod,
    satin,
    sides,
    steel,
    tube,
    vertical,
)
from hardware import base, bolt, tread


def shelf(x, z, stair=False):
    # Console shelf, two cup recesses, start/stop pad and control bridge.
    box((x, 0, z), (0.282, 0.828, 0.094), shell, 0.041, n="Shelf")
    for s in sides:
        y = s * 0.324
        tube((x, y, z + 0.037), (x, y, z + 0.105), 0.074, 0.059, dark, "Cup well", 64, 0.005)
        vertical(x, y, z + 0.048, 0.008, 0.061, black, "Well base")
        box((x + 0.136, y, z + 0.016), (0.064, 0.152, 0.069), steel, 0.027, n="Bridge")
    box((x - 0.05, 0, z + 0.078), (0.101, 0.411, 0.144), gun, 0.019, -0.255, n="Console mount")
    lcd(x - 0.087, 0, z + 0.23, 0.485, 0.349, 1.076)
    box((x + 0.119, 0, z + 0.039), (0.122, 0.39, 0.067), shell, 0.014, n="Control bezel")
    box((x + 0.128, 0, z + 0.079), (0.114, 0.396, 0.054), dark, 0.02, 0.494, n="Quick controls")
    for i, m in enumerate([satin, satin, lime, gun, red, satin, satin]):
        box((x + 0.128, (i - 3) * 0.048, z + 0.104), (0.032, 0.034, 0.011), m, 0.005, 0.494, "Switch")
    if not stair:
        box((x + 0.195, 0, z + 0.046), (0.052, 0.08, 0.025), red, 0.007, n="Emergency key")
        cord(
            [
                (x + 0.195, 0, z + 0.048),
                (x + 0.228, 0, z - 0.018),
                (x + 0.235, 0.041, z - 0.112),
                (x + 0.213, 0.123, z - 0.13),
            ],
            0.004,
            red,
            "Tether",
            rounding=0.028,
        )
        box((x + 0.213, 0.129, z - 0.131), (0.027, 0.041, 0.016), red, n="Clip")


def treadmill():
    # Belt wraps around two horizontal drums, leaving lateral stationary foot rails free.
    for x in [-0.853, 0.909]:
        cross(x, 0, 0.144, 0.717, 0.057, gun, "Belt drum")
        for s in sides:
            y = 0.329 * s
            vertical(x, y, 0.051, 0.093, 0.041, steel, "Adjustable foot")
            vertical(x, y, 0.012, 0.024, 0.054, black, "Floor pad")
    belt = []
    for x, a in ((0.913, 0), (-0.851, pi)):
        for j in range(33):
            t = a + pi * (j / 32 - 0.5)
            belt.append((x + 0.06 * cos(t), 0, 0.144 + 0.06 * sin(t)))
    mat = material("Woven running surface", (0.018, 0.021, 0.029), 0.04, 0.63, 1840)
    ribbon(belt, 0.574, 0.007, mat, (0, 1, 0), "Running belt", True)
    box((0.026, 0, 0.145), (1.697, 0.669, 0.069), dark, 0.019, n="Deck")
    for s in sides:
        y = s * 0.36
        box((0, y, 0.146), (2.103, 0.132, 0.153), steel, 0.029, n="Deck rail")
        box((0.171, y, 0.221), (1.691, 0.123, 0.018), black, 0.007, n="Foot strip")
        box((0.963, y, 0.168), (0.172, 0.144, 0.125), shell, 0.026, n="Rear cap")
        for i in range(7):
            box((0.194, y + (i - 3) * 0.014, 0.23), (1.496, 0.005, 0.004), edge, 0.001, n="Strip rib")
        box((0.174, y - 0.056 * s, 0.231), (1.613, 0.009, 0.003), amber, 0.001, n="Belt border")
        beam((-0.614, y, 0.221), (-0.72, y, 1.157), 0.096, 0.091, satin, 0.019, "Console support")
        box((-0.624, y, 0.259), (0.131, 0.131, 0.177), shell, 0.024, 0.093, "Stanchion boot")
        cross(-0.91, s * 0.433, 0.113, 0.042, 0.069, black, "Front wheel")
        bolt(-0.91, 0.455 * s, 0.113, 1.3)
        cord(
            [(-0.694, y, 1.167), (-0.493, y, 1.197), (-0.333, y, 1.188), (-0.109, y, 1.138)],
            0.021,
            shell,
            "Side handrail",
            rounding=0.088,
        )
        rod((-0.412, y, 1.198), (-0.312, y, 1.181), 0.0214, satin, 0.004, "Pulse sensor")
        rod((-0.116, y, 1.139), (-0.094, y, 1.135), 0.0213, black, 0.004, "Handle tip")
    housing(
        [
            (-1.053, 0.125),
            (-0.714, 0.125),
            (-0.523, 0.206),
            (-0.611, 0.296),
            (-0.885, 0.341),
            (-1.039, 0.3),
        ],
        0,
        0.701,
        shell,
        0.038,
        "Motor hood",
    )
    for j in range(8):
        box((-0.949, j * 0.074 - 0.259, 0.3239), (0.102, 0.008, 0.005), dark, 0.002, -0.252, "Vent")
    cross(-0.476, 0, 1.19, 0.728, 0.017, gun, "Front grip")
    for s in sides:
        cross(-0.476, 0.211 * s, 1.19, 0.16, 0.019, dark, "Pulse grip")
    shelf(-0.708, 1.174)


def stairs():
    base(-0.611, 0.849)
    base(0.634, 0.859)
    box((0, 0, 0.096), (1.447, 0.766, 0.144), shell, 0.046, n="Chassis")
    # The stair loop has separate horizontal treads and vertical risers.
    for i in range(5):
        x = 0.566 - 0.253 * i
        z = 0.271 + i * 0.196
        tread(x, 0, z, 0.257, 0.579, 0, "Moving step", 0.041)
        box((x + 0.12, 0, z - 0.097), (0.032, 0.572, 0.204), shell, 0.007, n="Riser")
        box((x + 0.107, 0, z + 0.03), (0.019, 0.562, 0.01), amber, 0.003, n="Tread edge")
        for s in sides:
            cross(x, 0.32 * s, z - 0.024, 0.112, 0.025, gun, "Stair axle")
    housing(
        [(-0.767, 0.13), (-0.449, 0.129), (-0.436, 1.064), (-0.581, 1.188), (-0.727, 1.171)],
        0,
        0.636,
        steel,
        0.042,
        "Return cover",
    )
    profile = [
        (-0.76, 0.058),
        (0.503, 0.058),
        (0.693, 0.113),
        (0.761, 0.247),
        (0.743, 0.387),
        (-0.28, 1.172),
        (-0.589, 1.231),
        (-0.74, 1.146),
    ]
    for s in sides:
        y = 0.356 * s
        housing(profile, y, 0.126, shell, 0.041, "Stair skirt")
        housing(
            [(-0.72, 0.236), (-0.702, 0.923), (0.502, 0.22), (0.334, 0.134), (-0.615, 0.128)],
            y + 0.059 * s,
            0.015,
            steel,
            0.006,
            "Side cover",
        )
        cord(
            [
                (-0.718, y + 0.065 * s, 0.966),
                (-0.206, y + 0.065 * s, 0.725),
                (0.381, y + 0.065 * s, 0.407),
            ],
            0.008,
            gun,
            "Trim",
            rounding=0.239,
        )
        box((0.584, y, 0.496), (0.086, 0.083, 0.699), satin, 0.018, 0.068, "Rear post")
        cord(
            [
                (0.609, y, 0.744),
                (0.629, y, 1.077),
                (0.482, y, 1.191),
                (-0.317, y, 1.785),
                (-0.437, y, 1.79),
                (-0.551, y, 1.754),
            ],
            0.021,
            dark,
            "Inclined handrail",
            rounding=0.123,
        )
        box((0.606, y, 0.797), (0.089, 0.086, 0.127), dark, 0.016, n="Socket")
        rod((-0.227, y, 1.717), (-0.109, y, 1.629), 0.0217, satin, 0.003, "Grip sensor")
    beam((-0.604, 0, 1.137), (-0.659, 0, 1.741), 0.137, 0.169, satin, 0.024, "Console mast")
    shelf(-0.634, 1.761, True)
    cross(-0.41, 0, 1.787, 0.741, 0.02, dark, "Step crossbar")
