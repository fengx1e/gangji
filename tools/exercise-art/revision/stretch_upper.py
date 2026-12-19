"""Shoulder dislocates, overhead stretches and pass-through grips."""

from math import pi, sqrt, sin, cos
from series_mobility import Upper, SIDES, Vector, X, Y, Z, bent_leg, ease, rot, unit, update, window
from rigging import palm_rotation


def upper(recipe, design):
    action = design["rig"]
    setup, base, reach = Upper.configure, Upper.place, Upper.arms
    two = action in ("trap", "tricep", "wall", "side")
    if action in ("elastic", "dowel"):
        # A very wide shoulder arc can cross the shortest-path cut of the default
        # split humerus rotation. The unbroken elbow frame avoids that branch.
        import static_pose

        orient = static_pose._set_limb_segment_slerp

        def continuous(rig, names, a, b, start, end, blend0=0.0, blend1=1.0):
            if names[0].startswith("upperarm"):
                blend0 = 0.0
            return orient(rig, names, a, b, start, end, blend0, blend1)

        static_pose._set_limb_segment_slerp = continuous
    if two:
        design.pop("hold", None)

    def configure(self):
        if action == "couch":
            self.chair = False
            self.free_feet()
            self.pf.box("Wall", (0.696, 0.042, 1.146), (0, 0.214, 0.573), mat="frame_mid")
            pad = self.pf.pad("Knee pad", (0.417, 0.281, 0.042), (0.128, -0.048, 0.021))
            self.extra_contacts["rear knee"] = ("leg.L", pad)
            return
        setup(self)
        if two:
            self.balanced = tuple(window(i, 0, 19, 25, 44) - window(i, 45, 64, 70, 89) for i in range(90))
            if action == "wall":
                self.balanced = tuple(
                    window(i, 0, 22, 22, 44) - window(i, 45, 67, 67, 89) for i in range(90)
                )
            self.poses = (1, 23, 68)
        if action == "wall":
            self.free_feet()
        if action == "angel":
            for v in self.ankles.values():
                v.y = -0.119
        if action == "circles":
            self.poses = (1, 18, 34)

    def place(self, u):
        if action == "couch":
            self.trunk((-0.015, -0.278 + 0.074 * u, 0.419 + 0.013 * u), 23 * (1 - u), head=-8 * (1 - u))
            self.ankle_targets = {"R": Vector((-0.136, -0.641, 0.067)), "L": Vector((0.142, 0.003, 0.499))}
            bent_leg(self.p, "L", self.ankle_targets["L"], unit(0.041, -0.02, -1), 174)
            bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.131, -1, 0), 0)
        elif action == "wall":
            side = 1 if u >= 0 else -1
            yaw = 90 - side * 90 * min(abs(u) / 0.76, 1)
            twist = -side * 23 * ease(abs(u), 0.6, 1)
            self.trunk((0.028, 0.016, 0.839), 0, yaw=yaw, twist=twist)
            feet = {}
            for k, s in SIDES:
                goal = rot(yaw, "Z") @ Vector((s * 0.119, -0.019, 0.067)) + 0.028 * X
                goal.z += 0.036 * max(0, s * side * sin(abs(u) * pi / 0.62)) * (abs(u) < 0.62)
                feet[k] = goal
                bent_leg(
                    self.p, k, goal, rot(yaw, "Z") @ unit(0.064 * s, -1, 0), 0, s * yaw * pi / 180 + 0.087
                )
            self.ankle_targets = feet
        elif action in ("trap", "tricep", "side"):
            d = ease(abs(u), 0.51, 1)
            self.trunk(
                (0, 0.018, 0.854), 0, side=(25 * d * (1 if u >= 0 else -1) if action == "side" else 0)
            )
            self.feet(self.ankles, {})
            if action == "trap":
                for name in ("neck01", "neck02", "neck03", "head"):
                    self.p.pose[name].rotation_quaternion = rot(
                        7.8 * d * (1 if u >= 0 else -1), "Z"
                    ).to_quaternion()
            for k, s in SIDES:
                self.p.set_clavicle(k, (-6 if action == "trap" else 8) * d if u * s > 0 else 0, 0)
            update()
        elif action == "angel":
            self.trunk((0, 0.012, 0.853), 0, shrug=9 * u)
            self.feet(self.ankles, {})
        else:
            base(self, u)

    def arms(self, u):
        if action in ("dowel", "elastic"):
            return pass_through(self, u)
        if action == "circles":
            t = 1 - abs(2 * u - 1)
            q = 2 * pi * t
            mag = 0.33 + 1.05 * t
            for k, s in SIDES:
                f = unit(s, -mag * cos(q), mag * sin(q))
                self.sweep(k, f, unit(0.31 * s, 0.747, -0.838), face=-Z)
        elif action == "upper":
            for k, s in SIDES:
                self.brace(
                    k,
                    self.shoulders() + Vector((s * 0.052, -0.261 - 0.198 * u, -0.092 + 0.092 * u)),
                    unit(s, 0.06, -1),
                    unit(-s, 0.076, 0),
                    -Y,
                )
        elif action == "angel":
            for k, s in SIDES:
                self.open_arm(
                    k, s, rot(-s * (66 + 76 * u), "Y") @ (-Z), unit(s * (-0.211 + 0.502 * u), -0.028, 1), -Y
                )
        elif two:
            exchange(self, action, u, recipe)
        else:
            reach(self, u)

    Upper.configure, Upper.place, Upper.arms = configure, place, arms


def pass_through(self, u):
    # Keep a rigid stick and solve for the travel radius at the actual palm offset.
    f = rot(-26 - 300 * u) @ (-Z)
    half = 0.558
    sh = self.shoulders()
    reach = self.p.upper_arm_len + self.p.lower_arm_len - 0.0028
    delta = sh + half * X - self.joint("upperarm01", "L")
    offset = palm_rotation(self.rig, "L", X, f, 1) @ self.grip_offsets["L"]
    initial = delta - offset
    extent = sqrt(reach**2 - initial.length_squared + initial.dot(f) ** 2) - initial.dot(f)
    point = sh + extent * f
    self.rodbar.location = point
    if self.action == "elastic":
        self.rodbar.rotation_quaternion = Z.rotation_difference(X)
        self.rodbar.scale.z = 2 * half + 0.086
    for k, s in SIDES:
        self.attach(k, point + s * half * X, s * X, f, unit(s, -0.241, -0.214))


def exchange(self, action, u, recipe):
    sign = 1 if u >= 0 else -1
    working, other = ("L", "R") if sign > 0 else ("R", "L")
    d = abs(u)
    reach = min(1.0, d / 0.928)
    if action == "side":
        for k, s in SIDES:
            theta = 17 + 169 * d if s == sign else 17
            arc = rot(-s * theta, "Y")
            self.sweep(k, arc @ (-Z) - 0.07 * Y, unit(0, 0.98, -0.031), face=arc @ (-s * X))
    elif action == "wall":
        for k, s in SIDES:
            sh = self.joint("upperarm01", k)
            yaw = 90 - sign * 90 * min(d / 0.76, 1)
            q = min(d / 0.978, 1) if s == sign else 0
            facing = rot(yaw, "Z")
            axis = facing @ rot(-s * (13 + 77 * q), "Y")
            target = sh + axis @ unit(0, -0.148, -1) * (0.407 - 0.101 * sin(pi * q))
            target = target.lerp(
                Vector((0.647 - 0.016 * sin(pi * q), sh.y + 0.089 * sign, 1.283)), ease(q, 0.61, 1)
            )
            hand = facing @ rot(-s * (18 + 162 * q), "Y")
            self.brace(k, target, facing @ unit(0.09 * s, 0.955, -0.259), hand @ (-Z), hand @ (-s * X))
    elif action == "trap":
        head = self.joint("head")
        for k, s in SIDES:
            start = head + Vector((s * 0.302, -0.212, 0.134))
            end = (
                head + Vector((s * 0.481, -0.121, -0.373))
                if k == working
                else head + Vector((s * 0.016, -0.032, 0.151))
            )
            self.brace(
                k,
                start.lerp(end, reach) + (0.079 * sin(pi * reach) * Z if k == other else Vector((0, 0, 0))),
                unit(s, 0.124, 0.484 if k == other else 0.484 - 0.57 * reach),
                unit(-s, 0.043, -0.217 if k == other else -0.217 - 0.95 * reach),
                -Z,
            )
    else:
        for k, s in ((working, sign), (other, -sign)):
            sh = self.joint("upperarm01", k)
            start = Vector((0.085 * s, -0.036, 0.426))
            if k == working:
                # Lift the elbow before folding the forearm behind the head.
                arc = sin(pi * reach)
                end = Vector((-0.102 * s, 0.199, 0.131))
                wrist = sh + start.lerp(end, reach) + Vector((0.082 * s, 0.123, 0.057)) * arc
                self.brace(
                    k,
                    wrist,
                    unit((0.801 - 0.924 * reach) * s, -0.729 + 0.74 * reach, 1),
                    unit(-0.264 * s, 0.11 + 0.75 * arc + 0.53 * reach, 0.729 - 1.42 * reach),
                    -Z,
                )
            else:
                end = Vector((-0.269 * s, -0.036, 0.347))
                self.brace(
                    k,
                    sh + start.lerp(end, reach) + 0.025 * sin(pi * reach) * Z,
                    unit(0.801 * s, -0.729, 1),
                    unit(-s * (0.264 + 0.684 * reach), 0.110, 0.729 - 1.32 * reach),
                    -Z,
                )
