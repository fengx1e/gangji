"""Floor pick-up, stable rack, two tracked steps, controlled lowering."""

from math import sin, pi
from gait import lower_to_reach
from series_bells import Accessory, Ballistic, SIDES, Vector, Z, bell_curve, ease, unit


def opposite_obliques():
    import studio

    original = studio.material

    def material(body, exercise, side="both"):
        original(body, exercise, side)
        if exercise.key != "kettlebell-suitcase-carry" or side not in ("L", "R"):
            raise ValueError("Contralateral brace needs one loaded arm")
        tree = body.data.materials[0].node_tree
        pack, ch = divmod(studio.body_v3.FINE_IDX["obliques"], 3)
        tex = next(
            n
            for n in tree.nodes
            if n.type == "TEX_IMAGE" and n.image and n.image.name == f"v3_region_pack_{pack}"
        )
        multiply = tex.outputs["Color"].links[0].to_node.outputs[ch].links[0].to_node
        value = multiply.inputs[1].links[0].from_node.inputs["Value"].links[0].from_socket
        node = tree.nodes.new("ShaderNodeMapRange")
        node.label = "Contralateral anti-lateral flexion"
        node.inputs["To Min"].default_value = float(side == "L")
        node.inputs["To Max"].default_value = float(side == "R")
        tree.links.new(value, node.inputs["Value"])
        tree.links.new(node.outputs["Result"], multiply.inputs[1])

    studio.material = material


def install(recipe, design):
    overhead = design["rig"] == "overhead"
    if not overhead:
        opposite_obliques()
    design["poses"] = [1, 21, 43] if overhead else [1, 34, 54]
    base = Accessory.initialize

    def init(self):
        base(self)
        self.snatch = self.press = self.jerk = self.high = self.swing = False
        self.dead = overhead
        self.drive = True
        self.poses = tuple(design["poses"])

        if overhead:
            self.correction_times = tuple(min(j, 89 - j) / 89 for j in range(17, 26)) + tuple(
                (89 - j) / 89 for j in range(17, 26)
            )

    def place(self, u):
        walk = ease(u, 0.398, 0.602) if overhead else ease(u, 0.221, 0.779)
        turns = min(u, 1 - u)
        self.t = min(1.0, turns / 0.269) if overhead else ease(turns, 0, 0.187)
        self.throw = min(max((turns - 0.269) / 0.144, 0), 1) if overhead else 0
        self.hike = 0
        d = 1 - ease(self.t, 0, 0.58) if overhead else 1 - self.t
        foot = {}
        for k, s in SIDES:
            # A short double-support interval separates the contacts.
            f = ease(walk, 0.012, 0.49) if s > 0 else ease(walk, 0.51, 0.988)
            rise = bell_curve(f)
            fore = 0.192 * sin(2 * pi * walk)
            foot[k] = Vector((0.213 * s if overhead else 0.12 * s, -0.034 - s * fore, 0.067 + 0.098 * rise))
        self.ankles = foot
        if overhead:
            if self.t < 1:
                Ballistic.place(self, self.t)
                if self.grasp == "pair":
                    self.rig.location.z -= 0.013 * (1 - ease(self.t, 0, 0.233))
                    from studio import update

                    update()
                    self.feet(foot, {}, 0.888, 0.3)
                return
            self.trunk((0, 0.022, 0.847), shrug=8 * self.throw)
        else:
            self.trunk((0, 0.011 + 0.152 * d, 0.845 - 0.302 * d), 49 * d, flex=22 * d, head=-10 * d)
        lower_to_reach(self, foot)
        self.feet(foot, {}, 0.888 if overhead else 0.431, 0.30 if overhead else 0.148)

    def each(self, k, s, u):
        if k not in self.tools:
            self.loose(k, s, "sides")
        elif overhead:
            if self.t < 1:
                self.action = "dead"
                Ballistic.each(self, k, s, u)
                self.action = "overhead"
            else:
                self.rack(k, s, self.throw)
        else:
            d = 1 - self.t
            from mathutils import Vector
            from series_rig import along
            from series_bells import Y

            shoulder = self.joint("upperarm01", k)
            pos = shoulder + Vector((s * 0.171, -0.046 + 0.129 * d, -0.526))
            pos.z += 0.112 * d
            self.attach(k, pos, Y, -Z, unit(s, 0.47, -0.44))
            along(self.tools[k], pos, Y, -Z)

    def measure(self, u, p, ids, patches, pen, contact):
        contact["support foot"] = min(abs(float(p[ids["foot." + k], 2].min()) * 1000) for k, _ in SIDES)
        for k, obj in self.tools.items():
            shoe = next(o for o in obj.children if o.name.startswith("Kettlebell base"))
            z = min((shoe.matrix_world @ v.co).z for v in shoe.data.vertices)
            pen["bell / floor." + k] = max(0, -z * 1000)
            if u < 0.0001 or u > 0.9999:
                contact["bell / floor." + k] = abs(z * 1000)

    Accessory.initialize, Accessory.place, Accessory.each, Accessory.measure = init, place, each, measure
