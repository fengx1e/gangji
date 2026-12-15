"""Six-lane lap pool. The facility is a cutaway, not an image texture."""

from math import sin

from geometry import (
    blue,
    box,
    cord,
    cross,
    gun,
    lathe,
    material,
    meshpart,
    red,
    rod,
    satin,
    sides,
    vertical,
)


def water_surface():
    water = material("Pool water", (0.025, 0.487, 0.798), 0.115, 0.207, 3.11)
    tree = water.node_tree
    gloss = tree.nodes.get("Principled BSDF")
    bump = next(n for n in tree.nodes if n.type == "BUMP")
    bump.inputs["Strength"].default_value = 0.473
    bump.inputs["Distance"].default_value = 0.08
    # Mix a clear water surface with the reflection to retain the pool floor markings.
    mix = tree.nodes.new("ShaderNodeMixShader")
    glass = tree.nodes.new("ShaderNodeBsdfTransparent")
    glass.inputs["Color"].default_value = (0.289, 0.781, 0.998, 1)
    mix.inputs[0].default_value = 0.674
    tree.links.new(gloss.outputs[0], mix.inputs[1])
    tree.links.new(glass.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
    n = 152
    h = 86
    verts = [
        (
            -12.505 + 25.01 * i / n,
            -7.503 + 15.006 * j / h,
            1.67 + 0.017 * sin(0.36 * i + 0.52 * j) * sin(i * 0.191 - j * 0.278),
        )
        for j in range(h + 1)
        for i in range(n + 1)
    ]
    faces = [(i, i + 1, i + n + 2, i + n + 1) for i in range((n + 1) * h) if i % (n + 1) < n]
    meshpart("Water surface", verts, faces, water, smooth=True)


def pool():
    white = material("Pool coping", (0.586, 0.625, 0.692), 0.021, 0.585, 52)
    cyan = material("Aqua tile", (0.183, 0.541, 0.806), 0, 0.292)
    grout = material("Underwater grout", (0.167, 0.446, 0.664), 0, 0.443)
    stripe = material("Lane cobalt", (0.003, 0.015, 0.077), 0.074, 0.34)
    yellow = material("Lane marker", (0.992, 0.709, 0.009), 0.021, 0.408)
    line = material("Cobalt float", (0.004, 0.084, 0.451), 0, 0.41)
    shell = material("Outer fascia", (0.171, 0.287, 0.378), 0.131, 0.452)
    box((0, 0, 0.104), (27.946, 17.924, 0.208), shell, 0.089, n="Basin")
    box((0, 0, 0.224), (25.006, 15.009, 0.068), cyan, 0.012, n="Tile floor")
    for j in range(-24, 25):
        box((j * 0.5, 0, 0.258), (0.019, 15, 0.005), grout, 0.001, n="Tile edge")
    for j in range(-14, 15):
        box((0, j * 0.5, 0.258), (25, 0.019, 0.005), grout, 0.001, n="Tile edge")
    for s in sides:
        box((13.203 * s, 0, 0.945), (1.413, 17.823, 1.655), shell, 0.067, n="Short wall")
        box((0, 8.2 * s, 0.945), (25.07, 1.421, 1.655), shell, 0.067, n="Long wall")
        box((12.522 * s, 0, 1.034), (0.06, 15.05, 1.445), cyan, 0.008, n="End tile")
        box((0, 7.51 * s, 1.024), (25.06, 0.06, 1.494), cyan, 0.008, n="Side tile")
        box((13.237 * s, 0, 1.773), (1.491, 17.923, 0.109), white, 0.024, n="Deck")
        box((0, 8.221 * s, 1.773), (25.03, 1.49, 0.109), white, 0.024, n="Deck")
        for i in range(3):
            box((((12.62 + 0.042 * i) * s), 0, 1.827), (0.018, 15, 0.007), satin, 0.002, n="Gutter")
            box((0, (7.62 + 0.042 * i) * s, 1.827), (25, 0.018, 0.007), satin, 0.002, n="Gutter")
        # Two stainless-steel ladders, including their underwater steps.
        X = -8.53 * s
        for k in sides:
            x = X + 0.319 * k
            rail = cord(
                [
                    (x, 7.485 * s, 0.566),
                    (x, 7.174 * s, 0.566),
                    (x, 7.174 * s, 2.491),
                    (x, 7.954 * s, 2.485),
                    (x, 7.954 * s, 1.79),
                ],
                0.0215,
                gun,
                "Ladder rail",
                rounding=0.313,
                steps=16,
            )
            rail["contact_path"] = [x, 7.174 * s, 1.871, x, 7.174 * s, 2.137, 0.0215]
            vertical(x, 7.954 * s, 1.824, 0.098, 0.055, satin, "Flange")
        for z in [0.718, 1.056, 1.394, 1.721]:
            box((X, 7.179 * s, z), (0.656, 0.19, 0.054), satin, 0.021, n="Ladder rung")
    for j in range(6):
        y = (j - 2.5) * 2.5
        box((0, y, 0.266), (21, 0.258, 0.021), stripe, 0.005, n="Lane guide")
        for s in sides:
            box((s * 10.5, y, 0.266), (0.25, 1.079, 0.023), stripe, 0.005, n="Turn T")
            box((12.49 * s, y, 1.006), (0.056, 0.266, 1.476), stripe, 0.01, n="Wall guide")
            box((12.475 * s, y, 1.263), (0.044, 0.995, 0.211), stripe, 0.008, n="Touch mark")
        box((-12.912, y, 1.884), (0.721, 0.698, 0.118), satin, 0.034)
        box((-12.928, y, 2.099), (0.416, 0.408, 0.452), white, 0.056, 0.235, "Block post")
        box((-12.823, y, 2.359), (0.865, 0.701, 0.136), white, 0.045, 0.098, "Starting block")
        box((-12.823, y, 2.432), (0.823, 0.663, 0.043), line, 0.02, 0.098, "Grip surface")
        box((-13.1, y, 2.528), (0.123, 0.603, 0.219), blue, 0.031, -0.432, "Kick plate")
        for s in sides:
            rod((-12.501, y + s * 0.25, 2.334), (-12.45, y + s * 0.25, 2.032), 0.028, gun)
        cross(-12.454, y, 2.032, 0.573, 0.0185, gun, "Backstroke grip")
    for j in range(-2, 3):
        y = j * 2.5
        rod((-12.547, y, 1.676), (12.547, y, 1.676), 0.025, white, 0.009, "Lane rope")
        for i in range(25):
            c = red if i < 5 or i >= 20 else (yellow if abs(j) < 2 else line)
            if i in [5, 12, 19]:
                c = white
            # Six fluted floats occupy each metre, collected as one editable module.
            prof = []
            for p in range(6):
                z = p / 6 - 0.5
                prof.extend([(0.062, z), (0.105, z + 0.012), (0.105, z + 0.137), (0.063, z + 0.164)])
            prof.extend([(0.018, 0.499), (0.018, -0.5)])
            lathe((i - 12, y, 1.676), (1, 0, 0), prof, c, "Lane floats", 20)
    water_surface()
