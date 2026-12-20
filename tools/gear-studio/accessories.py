"""Handheld, floor and recovery equipment, in metres."""

from math import cos, pi, sin

from geometry import (
    black,
    blue,
    box,
    chrome,
    circle,
    cord,
    cross,
    dark,
    edge,
    gun,
    lathe,
    lime,
    material,
    meshpart,
    ribbon,
    rod,
    sides,
    sphere,
    spindle,
    steel,
    tau,
    tube,
    turn,
    vertical,
    wood,
)


def band():
    # Continuous loops: flat elastomer strips, not hollow resistance tubes.
    # Long resistance loop and two short hip loops, shown at the same scale.
    for sx, sy, w, thickness, m in (
        (0.421, 0.226, 0.044, 0.0046, black),
        (0.124, 0.063, 0.05, 0.002, blue),
        (0.094, 0.047, 0.05, 0.0015, lime),
    ):
        points = []
        for i in range(165):
            a = i * tau / 165
            x = sx * (cos(a) + 0.073 * sin(2 * a))
            y = sy * (sin(a) + 0.074 * cos(3 * a))
            points.append((x, y, w / 2))
        ribbon(points, w, thickness, m, (0, 0, 1), "Loop band", True)


def wheel():
    r = 0.093
    cross(0, 0, r, 0.378, 0.009, chrome, "Axle")
    cross(0, 0, r, 0.096, 0.022, gun, "Spoke carrier")
    lathe(
        (0, 0, r),
        (0, 1, 0),
        [
            (0.086, -0.043),
            (0.091, -0.037),
            (0.091, 0.037),
            (0.086, 0.043),
            (0.078, 0.043),
            (0.075, 0.039),
            (0.075, -0.039),
            (0.078, -0.043),
        ],
        black,
        "Tyre",
        112,
        0.0013,
    )
    tube((0, -0.034, r), (0, 0.034, r), 0.079, 0.069, steel, "Wheel rim", 96, 0.002)
    for k in range(3):
        a = (k + 0.25) * tau / 3
        rod(
            (0.014 * cos(a), 0, r + 0.014 * sin(a)),
            (0.074 * cos(a), 0, r + 0.074 * sin(a)),
            0.0145,
            steel,
            0.002,
            "Spoke",
        )
    for i in range(60):
        a = i * tau / 60
        for j in (-1, 0, 1):
            b = a + 0.035 * (j % 2)
            box(
                (0.091 * cos(b), j * 0.024, r + 0.091 * sin(b)),
                (0.005, 0.021, 0.007),
                dark,
                0.0014,
                -b,
                "Tyre lug",
            )
    for s in sides:
        cross(0, 0.055 * s, r, 0.017, 0.016, chrome, "Bushing")
        cross(0, 0.126 * s, r, 0.134, 0.0165, black, "Grip", 64, 0.004)
        for j in range(15):
            circle((0, (0.071 + 0.0076 * j) * s, r), (0, 1, 0), 0.0165, 0.00056, edge, "Grip rib", 36)
        cross(0, 0.187 * s, r, 0.009, 0.0179, dark, "Grip butt")
        cross(0, 0.064 * s, r, 0.004, 0.017, gun, "Collar")


def ball():
    m = material("Satin blue PVC", (0.029, 0.166, 0.368), 0.085, 0.423, 360)
    r = 0.325
    with turn((0, 0, r), (1, 1, 0), 0.319):
        sphere((0, 0, r), r, m, "Gym ball", 144)
        for k in range(-19, 20):
            a = 0.066 * k
            circle(
                (0, 0, r + r * sin(a)),
                (0, 0, 1),
                r * cos(a) - 0.00028,
                0.00193 if k % 6 == 0 else 0.00135,
                m,
                "Moulded rib",
                128,
            )
        vertical(0, 0, 2 * r - 0.001, 0.007, 0.012, gun, "Valve")
        vertical(0, 0, 2 * r + 0.002, 0.003, 0.008, dark, "Plug")


def med():
    r = 0.121
    m = material("Pebbled elastomer", (0.016, 0.017, 0.022), 0, 0.62, 410)
    trim = material("Textured red rubber", (0.48, 0.027, 0.014), 0.03, 0.54, 500)
    sphere((0, 0, r), r, m, "Medicine ball", 144)

    # Curved panel seams follow the sphere. No flat decals or maps.
    def point(a, b, radius):
        lat = b + 0.13 * sin(2 * a) * cos(b)
        return (radius * cos(a) * cos(lat), radius * sin(a) * cos(lat), r + radius * sin(lat))

    with turn((0, 0, r), (1, 0.4, 0), -0.622):
        for s in sides:
            verts = []
            faces = []
            m1 = 128
            for j in range(7):
                b = (0.115 + 0.051 * j) * s
                for i in range(m1):
                    a = tau * i / m1
                    verts.append(point(a, b, r + 0.00095))
                    if j:
                        ii = (i + 1) % m1
                        ring = j * m1
                        quad = (ring + i - m1, ring + ii - m1, ring + ii, ring + i)
                        faces.append(quad if s > 0 else tuple(reversed(quad)))
            o = meshpart("Red grip panel", verts, faces, trim, smooth=True)
            o.modifiers.new("Inset", "SOLIDIFY").thickness = 0.0025
            for b in (0.116, 0.422):
                cord([point(i * tau / 144, s * b, r) for i in range(144)], 0.0019, black, "Seam", True)
        for i in range(5):
            a = tau * i / 5
            cord([point(a, 0.426 + j * 0.018, r) for j in range(64)], 0.0013, edge, "Cap seam")
            cord([point(a, -0.426 - j * 0.018, r) for j in range(64)], 0.0013, edge, "Cap seam")
        vertical(0, 0, 2 * r - 0.0005, 0.003, 0.017, dark, "Valve cover")
        vertical(0, 0, 2 * r + 0.0006, 0.001, 0.006, black, "Valve")


def massage():
    cork = material("Natural cork", (0.54, 0.29, 0.098), 0, 0.75, 460)
    t = cork.node_tree
    noise = next(n for n in t.nodes if n.type == "TEX_NOISE")
    noise.inputs["Scale"].default_value = 512
    ramp = t.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.292
    ramp.color_ramp.elements[0].color = (0.101, 0.028, 0.004, 1)
    ramp.color_ramp.elements[1].position = 0.628
    ramp.color_ramp.elements[1].color = (0.714, 0.415, 0.173, 1)
    t.links.new(noise.outputs["Fac"], ramp.inputs[0])
    t.links.new(ramp.outputs["Color"], t.nodes.get("Principled BSDF").inputs["Base Color"])
    sphere((0, 0, 0.04), 0.04, cork, "Massage ball", 104)


def stick():
    # Rounded ends with no plate sleeves.
    rod((-0.582, 0, 0.017), (0.582, 0, 0.017), 0.017, wood, 0.003, "Mobility dowel")
    for s in sides:
        sphere((s * 0.579, 0, 0.017), 0.01698, wood, "Rounded end")
        for x in (0.449, 0.459):
            spindle((s * x, 0, 0.017), (1, 0, 0), 0.003, 0.01725, gun, 0.0004, "Hand mark")


def slide():
    basecolor = material("Sliding shell", (0.019, 0.147, 0.361), 0.05, 0.239)
    for s in sides:
        x = s * 0.105
        # Flip one complete disc to expose the two different surfaces.
        with turn((x, 0, 0.007), (0, 1, 0), pi if s == 1 else 0):
            vertical(x, 0, 0.0055, 0.011, 0.091, basecolor, "Slider disc", 112, 0.0048)
            vertical(x, 0, 0.011, 0.006, 0.079, dark, "Foam face", 96, 0.002)
            circle((x, 0, 0.011), (0, 0, 1), 0.082, 0.0016, blue, "Outer lip", 96)
            for k in range(3):
                circle((x, 0, 0.014), (0, 0, 1), 0.044 + 0.01 * k, 0.0008, edge, "Foam texture", 72)


def foam():
    # Short 18 x 6 inch EPP roller. Solid end faces with a shallow mould line.
    m = material("Expanded foam", (0.042, 0.055, 0.068), 0.0, 0.78, 315)
    tree = m.node_tree
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    low, high = ramp.color_ramp.elements
    low.position, low.color = 0.43, (0.024, 0.028, 0.035, 1)
    high.position, high.color = 0.61, (0.051, 0.059, 0.068, 1)
    noise = next(node for node in tree.nodes if node.type == "TEX_NOISE")
    tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], tree.nodes["Principled BSDF"].inputs["Base Color"])
    cross(0, 0, 0.0762, 0.4572, 0.0762, m, "Foam body", 128, 0.005)
    for a in sides:
        circle((0, a * 0.2284, 0.0762), (0, 1, 0), 0.067, 0.00075, m, "Mould seam", 112)
