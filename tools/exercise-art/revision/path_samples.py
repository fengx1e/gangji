"""Read back world-space rig, skin and equipment positions during the normal 90-frame check."""

from math import hypot


def rack_measure(template, recipe):
    from assemblies import RADIUS

    pf = template.pf
    kind = recipe["cage"]
    fixed = kind in ("fixed", "incline")
    objects = list(pf.scene.objects)
    rails = [o for o in objects if o.name.startswith("Safety liner")]
    posts = [o for o in objects if o.name.startswith("Cage upright")]
    hooks = [o for o in objects if o.name.startswith("J-cup saddle")]
    if len(rails) != 2 or len(posts) != (2 if kind == "bench" else 4) or len(hooks) != 2:
        raise ValueError("Missing rack parts")
    shaft = (
        (pf.scene.objects["Supported bar"] if kind == "incline" else template.rail)
        if fixed
        else template.bar
    )
    solids = [
        o
        for o in objects
        if o.name.startswith(
            (
                "Cage upright",
                "Top side tie",
                "J-cup",
                "Safety beam",
                "Safety liner",
                "Header",
                "Safety stop",
                "Cage cap",
                "Spotter sleeve",
            )
        )
    ]
    if kind == "bench":
        sleeves = [o for o in objects if o.name.startswith("Bar sleeve")]
        if len(sleeves) != 2:
            raise ValueError("Missing Olympic sleeves")
        inner = min(abs(o.location.x) - 0.5 * o.dimensions.x for o in sleeves)
        edge = max(abs(o.location.x) + o["half"][0] for o in solids)
        if inner - edge < 0.015:
            raise ValueError("Not enough space between plate and bench supports")
    old = getattr(template, "measure", None)

    def check(u, p, ids, patches, pen, contact):
        if old:
            old(u, p, ids, patches, pen, contact)
        pos = shaft.matrix_world.translation
        if fixed:
            for i, hook in enumerate(hooks):
                gap = abs(pos.z - RADIUS - hook.location.z - hook["half"][2])
                offset = max(0, abs(pos.y - hook.location.y) - hook["half"][1] + RADIUS)
                contact["bar / J-cup " + str(i)] = hypot(gap, offset) * 1000
        else:
            # Each loaded bar is horizontal. Its centreline spans both uprights.
            if abs(shaft.matrix_world[2][0]) > 0.001 or abs(shaft.matrix_world[1][0]) > 0.001:
                raise ValueError("Unexpected bar tilt")
            gap = min(
                hypot(
                    max(abs(o.location.y - pos.y) - o["half"][1], 0),
                    max(abs(o.location.z - pos.z) - o["half"][2], 0),
                )
                for o in solids
            )
            pen["shaft / cage"] = max(0, RADIUS - gap) * 1000
            if kind == "pin" and "shaft / rack" in contact:
                for i, rail in enumerate(rails):
                    dy = max(abs(pos.y - rail.location.y) - rail["half"][1], 0)
                    dz = pos.z - rail.location.z - rail["half"][2] - RADIUS
                    contact["bar / safety " + str(i)] = hypot(dy, dz) * 1000

    template.measure = check


def capture(template, pose, recipe):
    old = getattr(template, "sample_metrics", None)

    def read(p, ids):
        extra = old(p, ids) if old else {}
        trace = {}
        for side in ("L", "R"):
            coords = [
                list(pose.bone_world_head(b + "." + side))
                for b in ("upperarm01", "lowerarm01", "wrist", "upperleg01", "lowerleg01", "foot")
            ]
            foot = p[ids["foot." + side]]
            coords.append(float(foot[:, 2].min() * 1000))
            coords.append(float(p[ids["hand." + side]][:, 2].min() * 1000))
            trace[side] = coords
        if getattr(template, "bar", None):
            trace["bar"] = list(template.bar.matrix_world.translation)
        if recipe.get("cloth"):
            rods = getattr(template, "ties", None) or getattr(template, "straps", None)
            if rods:
                trace["cloth_mm"] = {k: round(2000 * o["half"][2] * o.scale.z, 3) for k, o in rods.items()}
        extra["world"] = trace
        return extra

    template.sample_metrics = read


def install(recipe):
    import upper
    import checks

    original = checks.check

    def check(scene, pose, body, control, template, out, **kw):
        if recipe.get("cage"):
            rack_measure(template, recipe)
        if recipe.get("sample_path"):
            capture(template, pose, recipe)
        return original(scene, pose, body, control, template, out, **kw)

    checks.check = upper.check = check
