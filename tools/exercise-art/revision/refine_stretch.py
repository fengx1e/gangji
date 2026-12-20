"""Articulated stretching and balance, weight supported by real contact surfaces."""

from math import sin, pi, sqrt
from series_mobility import (
    Balance,
    Hip,
    Roller,
    SIDES,
    Vector,
    Y,
    Z,
    bell_curve,
    bent_leg,
    ease,
    rot,
    unit,
    update,
    window,
)


def install(ex, recipe, design):
    mode = design["params"]["pattern"]
    if mode == "balance":
        balance(recipe, design)
    elif mode == "upper":
        from stretch_upper import upper

        upper(recipe, design)
    elif mode == "roller":
        roller(recipe, design)
    else:
        seated_floor(recipe, design)


def reach_for_height(self, foot, side="L", length=0.808):
    hip = self.joint("upperleg01", side)
    height = foot.z + sqrt(length**2 - (foot.x - hip.x) ** 2 - (foot.y - hip.y) ** 2)
    self.rig.location.z += height - hip.z
    update()


def balance(recipe, design):
    setup, base, arms = Balance.configure, Balance.place, Balance.arms

    def configure(self):
        setup(self)
        if self.action == "touch":
            self.poses = (16, 46, 75)
            self.targets = []
            for i in range(3):
                offset = rot(90 * i, "Z") @ (-Y) * recipe.get("stride", 0.354)
                spot = Vector((0.143, -0.195, -0.001)) + offset
                self.targets.append(
                    self.pf.cyl("Toe mark", 0.056, 0.002, spot, mat="frame_mid", bevel=0.0004)
                )
        if self.action == "test":
            self.balanced = "circuit"
            self.poses = (1, 23, 68)
            for i in range(10):
                width = 0.104 if i % 5 == 0 else 0.052
                self.pf.box(
                    "Distance tick",
                    (width, 0.005, 0.002),
                    (0.306 - width * 0.5, self.wall + 0.023 + i * 0.02, 0.001),
                    mat="accent" if i == 5 else "frame_mid",
                    bevel=0.0005,
                )

    def place(self, u):
        a = self.action
        if self.roll:
            d = ease(u, 0.149, 1)
            self.trunk(
                (0, 0.024 + 0.115 * d, 0.859 + self.rise),
                (87 if self.tool == "db" else 81) * d,
                flex=(54 if self.tool == "db" else 47) * ease(u, 0.082, 0.918),
                head=32 * ease(u, 0, 0.323),
                forward=17 if self.tool == "bell" else 0,
            )
            width = 0.068 if self.tool == "db" else 0.117
            ankle = {k: Vector((s * width, -0.029, self.rise + 0.067)) for k, s in SIDES}
            reach_for_height(self, ankle["L"])
            self.feet(ankle, {}, 0.095, 0.055)
        elif a in ("calf", "soleus"):
            straight = a == "calf"
            rear = Vector((0.138, 0.216 if straight else 0.056, 0.067))
            self.trunk((0, -0.081 - 0.147 * u, 0.774 - 0.032 * u), 17 + 9 * u)
            reach_for_height(self, rear, length=0.808 if straight else 0.775 - 0.015 * u)
            self.feet({"L": rear, "R": Vector((-0.126, -0.428, 0.067))}, {}, 0.079, 0.029)
        elif a == "test":
            d = window(u, 0.02, 0.211, 0.273, 0.449) + window(u, 0.555, 0.716, 0.778, 0.966)
            step = ease(u, 0.421, 0.565) - ease(u, 0.925, 1)
            self.trunk(
                (
                    0,
                    -0.048 - 0.121 * d + 0.023 * step - 0.025 * step * d,
                    0.435 - 0.024 * d + 0.009 * sin(pi * d),
                ),
                9 + 6 * d,
            )
            self.feet(
                {
                    "L": Vector((0.156, -0.446 + 0.033 * step, 0.067 + 0.031 * bell_curve(step))),
                    "R": Vector((-0.154, 0.326, 0.125)),
                },
                {"R": 124},
            )
        elif a == "touch":
            from series_flow import toe_height

            phase = (u * 3) % 1
            extend = bell_curve(phase)
            direction = rot(90 * int(u * 3), "Z") @ (-Y)
            self.trunk((-0.062, 0.021 + 0.034 * extend, 0.822 - 0.07 * extend), 9 * extend)
            toe = 19
            target = (
                Vector((0.12, -0.047, 0.236 + (toe_height(toe) - 0.236) * extend))
                + direction * recipe.get("stride", 0.354) * extend
            )
            self.ankle_targets = {"L": target, "R": Vector((-0.105, -0.031, 0.067))}
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.127, -1, 0), 0)
            bent_leg(self.p, "L", target, unit(0.117, -1, 0.121), toe)
        elif a == "tandem":
            self.trunk((0, 0.033, 0.837), 0)
            self.feet(
                {k: Vector((s * 0.011, -0.025 - 0.116 * s, 0.067)) for k, s in SIDES}, {}, 0.109, 0.009
            )
        else:
            base(self, u)
            if a == "swing":
                ang = -66 + 111 * u
                hip = self.joint("upperleg01", "L")
                foot = hip + rot(ang) @ (-Z) * 0.804
                foot.z = max(foot.z, 0.105 + 0.121 * max(0, sin((ang + 8) * pi / 180)))
                self.ankle_targets["L"] = foot
                bent_leg(self.p, "L", foot, rot(ang) @ (-Y), ang + 12)

    def reach(self, u):
        if self.action == "tandem":
            for k, s in SIDES:
                self.sweep(k, unit(s, -0.107, -0.287 - 0.133 * s * sin(pi * u)))
        elif self.action in ("calf", "soleus", "test"):
            for k, s in SIDES:
                self.brace(
                    k,
                    (
                        s * (0.241 if self.action == "test" else 0.214),
                        self.wall + (0.067 if self.action == "test" else 0.076),
                        0.752 if self.action == "test" else 1.096,
                    ),
                    unit(s, 0.024, -1),
                    unit(0, -0.159, 1),
                    -Y,
                )
        else:
            arms(self, u)

    Balance.configure, Balance.place, Balance.arms = configure, place, reach


def roller(recipe, design):
    base = Roller.place

    def place(self, u):
        base(self, u)
        if self.action == "back":
            ankle = {}
            for k, s in SIDES:
                y = -0.498 + 0.113 * (u - 0.5) + s * 0.155 * (u - 0.5)
                ankle[k] = Vector((s * 0.174, y, 0.067 + 0.059 * max(0, s * sin(2 * pi * u))))
            self.feet(ankle, {}, 0.142)

    Roller.place = place


def seated_floor(recipe, design):
    if design["rig"] == "child":
        kneel(recipe)
        return
    if design["rig"] == "hug":

        def gather(self, u):
            for k, s in SIDES:
                knee = self.joint("lowerleg01", k)
                reach = ease(u, 0.31, 1)
                wrist = knee + Vector(
                    (s * (recipe.get("support", 0.096) + 0.096 * (1 - reach)), 0.028, -0.014)
                )
                self.brace(k, wrist, unit(s, 0.07, -0.38), unit(-0.13 * s, -1, -0.37), unit(-s, 0.08, -0.1))

        Hip.arms = gather
    base = Hip.place

    def place(self, u):
        base(self, u)
        a = self.action
        if a == "wide":
            for k, s in SIDES:
                hip = self.joint("upperleg01", k)
                z = 0.072
                horizontal = sqrt(0.809**2 - (hip.z - z) ** 2)
                ankle = hip + unit(0.808 * s, -0.593, 0) * horizontal
                ankle.z = z
                self.ankle_targets[k] = ankle
                bent_leg(self.p, k, ankle, unit(0.025 * s, -0.053, 1), -72, 0.918)
        elif a == "worm":
            d = self.hinge * (1 - self.long)
            self.rig.location.z += 0.039 * d
            update()
            for k, s in SIDES:
                foot = self.ankle_targets[k]
                bent_leg(self.p, k, foot, unit(0.143 * s, -1, 0), 64 * self.long, 0.105)
        elif a in ("world", "spider"):
            for k, s in SIDES:
                if k == self.active:
                    continue
                hip = self.joint("upperleg01", k)
                ankle = self.ankle_targets[k]
                ankle.z = 0.191
                length = 0.809 if a == "world" else 0.809 - 0.058 * self.drop
                ankle.y = hip.y + sqrt(length**2 - (hip.z - ankle.z) ** 2 - (hip.x - ankle.x) ** 2)
                bent_leg(self.p, k, ankle, unit(0.087 * s, -0.734, -1), 70, 0.124)

    Hip.place = place


def kneel(recipe):
    """Build a fold around planted shins, solving the pelvis from leg lengths."""
    import rigging
    from math import radians

    bounds = rigging.bone_limits

    def folded_limits(pose, pushup):
        bounds(pose, pushup)
        # A passive kneeling fold needs more local flexion than a standing squat.
        for k, _ in SIDES:
            limit = pose.pose["lowerleg01." + k].constraints["MPFB local motion envelope"]
            limit.max_x = radians(159)

    rigging.bone_limits = folded_limits

    def configure(self):
        self.free_feet()
        self.pad = self.pf.pad("Knee mat", (0.793, 1.394, 0.012), (0, -0.012, -0.006))
        self.hands = "hips"

    def place(self, u):
        z = recipe.get("hip_end", 0.255) + 0.073 * (1 - u)
        a = recipe.get("fold", 57) - 13 * (1 - u)
        self.trunk((0, 0.35, z + 0.049), a, flex=recipe.get("round", 54), head=recipe.get("neck", -4))
        width = recipe.get("knees", 0.211)
        shin_z = recipe.get("knee_height", 0.059)
        feet = recipe.get("heels", 0.09)
        ankle_z = recipe.get("instep", 0.102)
        knee_y = 0.466 - sqrt(self.p.lower_leg_len**2 - (width - feet) ** 2 - (shin_z - ankle_z) ** 2)
        hip = self.joint("upperleg01", "L")
        self.rig.location.z += z - hip.z
        hip.z = z
        y = knee_y + sqrt(self.p.upper_leg_len**2 - (hip.x - width) ** 2 - (hip.z - shin_z) ** 2)
        self.rig.location.y += y - hip.y
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            foot = Vector((feet * s, 0.466, ankle_z))
            self.ankle_targets[k] = foot
            pole = Vector((width * s, knee_y, shin_z)) - self.joint("upperleg01", k)
            bent_leg(self.p, k, foot, pole.normalized(), 132, 0.016)

    def arms(self, u):
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            reach = self.p.upper_arm_len + self.p.lower_arm_len - 0.0025
            down = 0.054
            reach_y = sqrt(reach * reach - (sh.z - down) ** 2 - (sh.x - 0.225 * s) ** 2)
            end = Vector((s * 0.225, sh.y - reach_y, down))
            self.brace(k, end, unit(0.1 * s, 0.23, 0.86), unit(0.063 * s, -1, -0.214))

    Hip.configure, Hip.place, Hip.arms = configure, place, arms
