"""Standing geometry and closed-chain supports in the mat sequences."""

from math import pi, sin, sqrt
from series_flow import (
    Standing,
    Dog,
    SIDES,
    Vector,
    X,
    Y,
    Z,
    bent_leg,
    ease,
    rot,
    toe_height,
    unit,
    update,
    window,
)
from refine_stretch import reach_for_height


def install(ex, recipe, design):
    if design["params"]["pattern"] == "ground":
        from flow_ground import ground

        ground(recipe, design)
    elif design["params"]["pattern"] == "standing":
        standing(recipe, design)
    else:
        plank(recipe, design)


def fit_split(self, side, blend):
    """Set the two leg lengths jointly. Share the pelvis shift across both hips."""
    front, back = ("L", "R") if side > 0 else ("R", "L")
    a, b = (self.ankle_targets[k] - self.joint("upperleg01", k) for k in (front, back))
    # Radius of the front leg at a right-angle knee and a nearly straight rear leg.
    r, s = 0.574**2 - a.x**2, 0.808**2 - b.x**2
    a.x = b.x = 0.0
    delta = b - a
    along = (delta.length_squared + r - s) / (2 * delta.length)
    normal = delta.normalized()
    shift = a + along * normal + sqrt(r - along**2) * X.cross(normal)
    self.rig.location += blend * shift
    update()


def standing(recipe, design):
    paired = design["rig"] in ("warrior", "crescent")
    setup, base, arms = Standing.configure, Standing.place, Standing.arms
    if paired:
        design.pop("hold", None)

    def start(self):
        setup(self)
        if paired:
            self.balanced = tuple(window(i, 0, 19, 25, 44) - window(i, 45, 64, 70, 89) for i in range(90))
            self.poses = (1, 23, 68)

    def place(self, u):
        self.ankle_targets = {}
        if paired:
            rise = self.action == "crescent"
            turn = 51 if rise else 0
            extra = 0.082 if recipe.get("square_knee") else 0
            side = 1 if u >= 0 else -1
            step = ease(abs(u), 0.024, 0.754)
            lower = ease(abs(u), 0.425, 1)
            self.trunk(
                (0, -0.022 + (0.383 + extra) * step - 0.175 * lower, 0.852 - 0.096 * step),
                0,
                twist=-6 * lower * side if not rise else 0,
            )
            for k, s in SIDES:
                if s == side:
                    self.ankle_targets[k] = Vector((s * 0.145, -0.044, 0.067))
                else:
                    tilt = turn * step
                    self.ankle_targets[k] = Vector(
                        (
                            s * 0.145,
                            -0.044 + (0.962 + extra) * step,
                            toe_height(tilt) + 0.094 * sin(pi * step),
                        )
                    )
                    reach_for_height(self, self.ankle_targets[k], k, 0.806)
            from gait import lower_to_reach

            lower_to_reach(self, self.ankle_targets)
            if recipe.get("square_knee") and lower > 0.12:
                fit_split(self, side, ease(lower, 0.12, 1))
            for k, s in SIDES:
                tilt = 0 if s == side else turn * step
                yaw = 0.06 if s == side or rise else 0.061 + 0.733 * step
                bent_leg(self.p, k, self.ankle_targets[k], unit(0.094 * s, -1, 0.085), tilt, yaw)
        elif self.action == "revolve_lunge":
            self.trunk(
                (0, -0.138, 0.57),
                29 * u,
                flex=recipe.get("fold", 26) * u,
                twist=recipe.get("twist", 66) * u,
            )
            self.ankle_targets = {
                "L": Vector((0.151, -0.56, 0.067)),
                "R": Vector((-0.146, 0.493, toe_height(51))),
            }
            fit_split(self, 1, 1)
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.034, -1, 0.14), 0, 0.04)
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.061, -1, -0.837), 51, 0.075)
        elif self.action == "triangle":
            a = -34 * u
            # The two hips tilt over fixed feet. Solve the intersection of equal-radius
            # circles instead of lowering the pelvis independently of the leg lengths.
            feet = {k: Vector((s * 0.489, -0.04, 0.069)) for k, s in SIDES}
            self.trunk((0, 0.015, 0.754), 4 * u, a, side=43 * u, head=3, twist=-12 * u)
            hip = {k: self.joint("upperleg01", k) for k, s in SIDES}
            centers = {k: feet[k] - hip[k] for k, s in SIDES}
            along = centers["L"] - centers["R"]
            along.y = 0
            midpoint = (centers["L"] + centers["R"]) * 0.5
            lift = sqrt(0.806**2 - along.length_squared * 0.25 - midpoint.y**2)
            delta = midpoint + along.normalized().cross(Y) * lift
            delta.y = 0
            self.rig.location += delta
            for b in ("neck01", "neck02", "neck03", "head"):
                self.p.pose[b].rotation_quaternion = rot(14 * u, "Y").to_quaternion()
            update()
            self.ankle_targets = feet
            for k, s in SIDES:
                bent_leg(self.p, k, feet[k], unit(-0.93, -0.22, 0.25), 0, 1.483 if s < 0 else 0.088)
        else:
            base(self, u)
            left = Vector((0.099 - 0.124 * u, -0.066, 0.069 + 0.455 * u))
            self.ankle_targets["L"] = left
            right = self.ankle_targets["R"]
            reach_for_height(self, right, "R", 0.806)
            bent_leg(self.p, "R", right, unit(-0.061, -1, 0), 0, 0.071)
            bent_leg(self.p, "L", left, unit(1, -0.24, 0.014), 67 * u, 0.121 + 1.26 * u)

    def raise_arms(self, u):
        if self.action == "revolve_lunge":
            axis = (self.joint("upperarm01", "L") - self.joint("upperarm01", "R")).normalized()
            front = axis.cross(Z).normalized()
            q = ease(u, 0.08, 1)
            for k, s in SIDES:
                side_pole = unit(0.18, -recipe.get("tuck", 0.38), -1) if s < 0 else unit(0.28, 1, 0.51)
                pole = unit(s, 0.18, -0.6).lerp(side_pole, q)
                fingers = Z.lerp(unit(0.99, -0.06, 0.14), q)
                center = (
                    self.shoulders()
                    + front * (0.306 - recipe.get("prayer", 0.084) * q)
                    - Z * (0.151 - recipe.get("down", 0.105) * q)
                )
                self.brace(k, center + 0.034 * s * axis, pole, fingers, -axis * s)
        elif self.action == "tree":
            for k, s in SIDES:
                hand = self.shoulders() + Vector((s * 0.049, -0.215, -0.079))
                d = ease(u, 0, 0.94)
                hand.z += d * 0.493
                hand.y -= 0.095 * sin(pi * d)
                self.brace(k, hand, unit(s, 0.173, -0.465), Z, -s * X)
        elif self.action == "triangle":
            for k, s in SIDES:
                tr = rot(-89 * u, "Y")
                end = self.joint("upperarm01", k) + tr @ (s * 0.476 * X)
                if s < 0:
                    target = self.joint("lowerleg01", k) + Vector((0.036, -0.072, -0.118))
                    end = end.lerp(target, ease(u, 0.72, 1))
                self.brace(k, end, unit(s * 0.089, 0.92, -0.163), tr @ (s * X), tr @ (-Z))
        else:
            arms(self, abs(u))

    Standing.configure, Standing.place, Standing.arms = start, place, raise_arms


def plank(recipe, design):
    base = Dog.place

    def place(self, u):
        if self.action == "crow":
            self.ankle_targets = {}
            self.raise_arms = self.rise = self.extra = self.dog = 0
            self.trunk((0, 0.188 - 0.163 * u, 0.508 + 0.162 * u), 48 + 19 * u, flex=73, head=-48 - 4 * u)
            for k, s in SIDES:
                q = ease(u, 0.255 if s > 0 else 0.565, 0.64 if s > 0 else 0.962)
                foot = Vector((s * 0.137, 0.214 + 0.047 * q, 0.191 + 0.19 * q))
                bent_leg(self.p, k, foot, unit(0.506 * s, -1, -0.348), 69 + 57 * q, 0.063)
                self.ankle_targets[k] = foot
            return
        base(self, u)
        d = self.dog
        for k, s in SIDES:
            if self.action == "three" and s > 0:
                continue
            hip = self.joint("upperleg01", k)
            toe = self.ankle_targets[k]
            theta = 72 - 70 * d
            z = toe_height(theta)
            if d <= 0.29 and self.action in ("dolphin", "dog"):
                continue
            t = ease(d, 0.292, 0.972) if self.action in ("dolphin", "dog") else 1
            z0 = toe_height(72 - 59 * d)
            z = z0 + (z - z0) * t
            goal = hip.y + sqrt(max(0.001, 0.809**2 - (hip.z - z) ** 2 - (hip.x - toe.x) ** 2))
            toe.y += t * (goal - toe.y)
            toe.z = z
            bent_leg(self.p, k, toe, unit(s * 0.054, -0.651 * d - 0.155, -1), 72 - (59 + 11 * t) * d, 0.038)

    Dog.place = place
