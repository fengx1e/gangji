"""Kettlebells: independent loads, horns, two-hand swings and front racks."""

from math import cos, pi, radians, sin, sqrt

from assemblies import RADIUS
from bar_power import ease, window
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_rig import Rig, X, Y, Z, along, bell_curve, track
from studio import update


def kettlebell(rig, name, wide=False):
    """Local origin at the handle crown. A flat shoe carries the load."""
    pf = rig.pf
    carrier = rig.move(pf.empty(name))
    carrier.rotation_mode = "QUATERNION"
    half = 0.104 if wide else 0.076
    radius = 0.092 if wide else 0.086
    pf.sphere("Cast iron", radius, (0, 0, -0.169), mat="plate", parent=carrier)
    pf.cyl(
        "Kettlebell base", 0.053, 0.019, (0, 0, -0.248), mat="frame_mid", parent=carrier
    )
    crown = pf.cyl(
        "Handle", RADIUS, 2 * half, (0, 0, 0), (0, 90, 0), mat="steel", parent=carrier
    )
    horns = {}
    for side, s in SIDES:
        a = Vector((s * half, 0, 0))
        b = Vector((s * (half + 0.011), 0, -0.021))
        c = Vector((s * (half - 0.018), 0, -0.113))
        pf.place_frame_bar("Horn bend", a, b, RADIUS, "steel", carrier)
        pf.sphere("Bend", RADIUS, a, mat="steel", parent=carrier)
        pf.sphere("Bend", RADIUS, b, mat="steel", parent=carrier)
        horns[side] = pf.place_frame_bar("Handle leg", b, c, RADIUS, "steel", carrier)
        pf.place_frame_bar("Lug", c, (s * 0.045, 0, -0.131), 0.021, "accent", carrier)
        pf.cyl(
            "Band",
            0.016,
            0.012,
            (s * (half - 0.025), 0, 0),
            (0, 90, 0),
            mat="accent",
            parent=carrier,
        )
        pf.cyl(
            "Badge",
            0.031,
            0.005,
            (0, s * (radius - 0.002), -0.167),
            (90, 0, 0),
            mat="accent",
            parent=carrier,
        )
    return carrier, crown, horns


class BellRig(Rig):
    def configure(self):
        self.grasp = self.params["grasp"]
        self.common = self.grasp in ("horns", "crown", "cup")
        self.tools = {}
        self.initialize()
        if self.common:
            root, crown, horns = kettlebell(self, "Shared bell", True)
            self.tools["C"] = root
            if self.grasp == "cup":
                from hand_grip import CLOSED_GRIP_ANGLES_L, apply_anatomical_grip

                sphere = next(
                    o for o in root.children if o.name.startswith("Cast iron")
                )
                for k, s in SIDES:
                    angles = {
                        bone: (a * 0.299, b * 0.63, c * 0.79)
                        for bone, (a, b, c) in CLOSED_GRIP_ANGLES_L.items()
                    }
                    apply_anatomical_grip(self.rig, k, angles_override=angles)
                    self.extra_contacts["cupped hand." + k] = ("hand." + k, sphere)
            else:
                for side, s in SIDES:
                    self.grip(
                        side, horns[side] if self.grasp == "horns" else crown, root
                    )
        elif self.grasp != "free":
            for k, s in SIDES:
                if self.grasp not in (k, "pair"):
                    continue
                root, crown, _ = kettlebell(self, "Bell." + k)
                self.tools[k] = root
                self.grip(k, crown, root)

    def initialize(self):
        pass

    def shared_pose(self, pos, axis=X, bottom=-Z, aim=-Y, pole=(0.57, 0.33, -1)):
        root = self.tools["C"]
        along(root, pos, axis, bottom)
        turn = root.rotation_quaternion
        for k, s in SIDES:
            if self.grasp == "horns":
                grip = pos + turn @ Vector((s * 0.101, 0, -0.066))
                hand_axis = turn @ unit(-s * 0.29, 0, -1)
            else:
                grip = pos + turn @ Vector((s * 0.049, 0, 0))
                hand_axis = axis * s
            self.attach(k, grip, hand_axis, aim, (s * pole[0], pole[1], pole[2]))

    def cup(self, center, aim, pole, loop):
        root = self.tools["C"]
        along(root, center + 0.169 * loop, loop.cross(X).normalized(), -loop)
        for k, s in SIDES:
            wrist = center + 0.141 * s * X - 0.103 * aim
            self.palm(
                k,
                wrist,
                unit(pole.x * s, pole.y, pole.z),
                aim - 0.25 * s * X,
                -s * X,
                True,
            )

    def goblet(self, extend=0, drop=0):
        axis = (
            self.joint("upperarm01", "L") - self.joint("upperarm01", "R")
        ).normalized()
        f = axis.cross(Z).normalized()
        pos = (
            self.shoulders()
            + f * (0.253 + extend + (0.012 if self.action == "turn" else 0))
            - Z * (0.002 + drop)
        )
        self.shared_pose(
            pos,
            axis,
            -Z,
            f + 0.18 * Z,
            (0.648 if self.action == "turn" else 0.57, 0.21, -1),
        )

    def hand(self, k, s, arm, fore, grip="neutral", axis=None, aim=None, bottom=-Z):
        center, a = self.fk(k, s, arm, fore, grip, aim, axis)
        along(self.tools[k], center, a, bottom)
        return center

    def suitcase(self, k, s):
        self.hand(k, s, (0.338 * s, 0, -1), (0.065 * s, -0.131, -1))

    def rack(self, k, s, amt=0, upside=False):
        upper = track(
            amt,
            [
                (
                    0,
                    unit(
                        0.331 * s,
                        -0.779 if getattr(self, "drive", False) else -0.621,
                        -1,
                    ),
                ),
                (0.43, unit(0.836 * s, -0.615, -0.074)),
                (1, unit(0.235 * s, -0.062, 1)),
            ],
        )
        fore = track(
            amt,
            [
                (0, unit(-0.226 * s, -0.226, 1)),
                (0.43, unit(-0.235 * s, -0.08, 1)),
                (1, unit(-0.081 * s, -0.091, 1)),
            ],
        )
        axis = unit(0.34 * s + 0.613 * s * amt, -1 + 0.742 * amt, 0.04)
        direction = unit(s * 0.931, 0.42 + 0.751 * amt, -0.328 - 0.522 * amt)
        if upside:
            direction = Z
            axis = unit(0.255 * s, -1, 0)
        self.hand(k, s, upper, fore, axis=axis, bottom=direction)

    def balance(self, k, s):
        sh = self.joint("upperarm01", k)
        self.p.pose_arm_relaxed(
            k, sh + unit(0.788 * s, -0.48, -0.474) * 0.454, unit(s, 1, -0.505)
        )

    def each(self, k, s, u):
        if k in self.tools:
            self.suitcase(k, s)
        else:
            self.balance(k, s)

    def arms(self, u):
        if self.common:
            self.goblet()
        else:
            for k, s in SIDES:
                self.each(k, s, max(0, u * s) if self.alternating else u)


class Squat(BellRig):
    def initialize(self):
        if self.action == "pry_shift":
            self.balanced = "circuit"
            self.poses = (1, 33, 60)
        if self.action == "pistol":
            self.shrimp = False
            self.free_feet("R")
            self.ankles["L"].x = 0.104

    def place(self, u):
        if self.action == "pistol":
            from free_squats import OneLeg

            OneLeg.place(self, u)
            return
        if self.action == "pry_shift":
            d = window(u, 0, 0.245, 0.739, 1)
            pry = window(u, 0.195, 0.307, 0.694, 0.81)
            shift = 0.078 * (
                window(u, 0.27, 0.365, 0.401, 0.565)
                - window(u, 0.439, 0.599, 0.637, 0.745)
            )
        elif self.action == "pry":
            d = ease(u, 0, 0.77)
            pry = ease(u, 0.705, 0.997)
            shift = 0
        else:
            d = u
            shift = pry = 0
        self.squat(d, shift, 0.47 + 0.257 * pry, 0.403 + 0.054 * pry, 21)
        self.pry = pry

    def arms(self, u):
        if self.common:
            self.goblet(
                0.189 * u if self.action == "pistol" else 0,
                0.054 * getattr(self, "pry", 0),
            )
        else:
            self.rack("L", 1)
            self.balance("R", -1)


class Hinge(BellRig):
    def initialize(self):
        self.floor = self.action in ("deadlift", "sumo")
        self.one = self.action in ("balance", "opposite", "deficit")
        self.h = 0.124 if self.action == "deficit" else 0
        if self.one or self.action == "kick":
            self.ankles["L"].x = 0.111
            self.ankles["R"].x = -0.093
            self.ankles["R"].y = 0.221
            self.ankles["R"].z = 0.164
            if self.one:
                self.free_feet("R")
        if self.h:
            self.gear.platform(self.h, -0.063, (0.228, 0.374), 0.11)
            self.foot_floor["L"] = self.h
            self.ankles["L"].z += self.h

    def place(self, u):
        d = 1 - u if self.floor else u
        self.depth = d
        sumo = self.action == "sumo"
        tilt = 42 if sumo else 58 if self.floor else 84 if self.h else 72
        pitch = tilt * d
        y = 0.025 + (0.216 if sumo else 0.292 if self.floor else 0.241) * d
        h = (0.836 if sumo else 0.858) + self.h
        if self.floor:
            h -= d * (0.348 if sumo else 0.261)
        else:
            h -= (0.165 if self.h else 0.102) * d
        x = 0.076 * d if self.one else 0
        flex = d * (18 if sumo else 10 if self.floor else 22 if self.h else 4)
        self.trunk((x, y, h), pitch - flex, flex=flex, head=-pitch * 0.203)
        if self.one:
            hip = self.joint("upperleg01", "R")
            a = hip + rot(16 + 0.811 * pitch) @ unit(-0.053, 0, -1) * 0.769
            self.feet({"L": self.ankles["L"], "R": a}, {"R": pitch + 18}, 0.112)
        else:
            self.feet(
                self.ankles,
                {"R": 42} if self.action == "kick" else {},
                0.846 if sumo else 0.301,
                0.759 if sumo else 0.131,
            )

    def arms(self, u):
        if self.common:
            sh = self.shoulders()
            z = sh.z - 0.469 - 0.023 * self.depth
            if self.floor:
                z = z + (0.26 - z) * self.depth**22
            pos = Vector(
                (
                    0,
                    sh.y
                    - 0.162
                    + 0.108 * self.depth
                    - (0.011 if self.action == "rdl" else 0),
                    z,
                )
            )
            self.shared_pose(pos, X, -Z, unit(0, -0.26, -1), (1.43, 0.34, 0.1))
        else:
            for k, s in SIDES:
                if k in self.tools:
                    arm = 0.226 if self.grasp == "pair" else 0.18
                    self.hand(
                        k,
                        s,
                        (arm * s, -0.313 + 0.249 * self.depth, -1),
                        (
                            (0.037 if self.grasp == "pair" else -0.35) * s,
                            -0.401 + 0.372 * self.depth,
                            -1,
                        ),
                    )
                else:
                    self.balance(k, s)


class Split(BellRig):
    def initialize(self):
        self.high = self.action in ("split", "assist")
        if self.high:
            self.rear = self.bench(0.574, 0.394, 0.688, 0.284)
            self.ankles["L"].y = -0.274
            self.ankles["R"] = Vector((-0.129, 0.415, 0.543))
            self.foot_floor["R"] = None
            self.extra_contacts["instep"] = ("foot.R", self.rear)
            if self.action == "assist":
                pole = self.pf.cyl(
                    "Guide pole", RADIUS, 1.407, (-0.404, -0.361, 0.703), mat="steel"
                )
                self.grip("R", pole)
                self.pf.box("Pole foot", (0.273, 0.282, 0.036), (-0.404, -0.361, 0.018))
        else:
            self.free_feet()
        if self.action == "walk":
            self.balanced = "circuit"
            self.poses = (1, 23, 67)
        if self.alternating:
            self.poses = (1, 23, 67)

    def place(self, u):
        if self.high:
            self.trunk(
                (0.036, -0.069 + 0.077 * u, 0.828 - 0.306 * u), 9 + 12 * u, head=-6 * u
            )
            self.feet(self.ankles, {"R": 113}, 0.104)
            bent_leg(self.p, "R", self.ankles["R"], unit(-0.084, -0.38, -1), 113, 0.105)
        elif self.action == "walk":
            # Half strides pass directly through the next step. The floor
            # stays horizontal while the camera tracks the pelvis.
            t = u * 2 % 1
            lead = "L" if u < 0.5 else "R"
            d = window(t, 0.102, 0.386, 0.549, 0.909)
            span = 0.335 * window(t, 0, 0.319, 0.615, 1)
            a = {}
            angles = {}
            for k, s in SIDES:
                swing = (
                    bell_curve(t / 0.324)
                    if k == lead
                    else bell_curve((t - 0.609) / 0.391)
                )
                tilt = 0 if k == lead else 34 * window(t, 0.175, 0.552, 0.812, 0.996)
                a[k] = Vector(
                    (
                        0.121 * s,
                        -0.034 + (-span if k == lead else span),
                        0.067 + 0.123 * swing + 0.087 * tilt / 34,
                    )
                )
                angles[k] = tilt
            self.trunk((0, 0.009, 0.855 - 0.341 * d - 0.046 * span / 0.335), 9 * d)
            self.feet(a, angles)
        else:
            angle = 31 * ease(u, 0.72, 0.98) if self.action == "turn" else 0
            self.step_back(
                u if not angle else 1,
                0.338 if self.action == "curtsy" else 0,
                angle,
                forward=self.action == "turn",
            )

    def each(self, k, s, u):
        if self.action == "assist" and s < 0:
            self.attach(
                k,
                (-0.404, -0.361, 1.073),
                -Z,
                unit(-0.72, -1, 0),
                unit(-1, 0.42, -0.516),
            )
        else:
            self.suitcase(k, s)


class Row(BellRig):
    def initialize(self):
        if self.action == "bench":
            self.extra_contacts["bench support"] = (
                "hand.R",
                self.bench(-0.523, 0.471, 0.248, 0.773, -0.385),
            )
        if self.action == "chest":
            for v in self.ankles.values():
                v.y = 0.079
            self.place(0)
            self.chest_pad = self.gear.chest_bench(
                self.shoulders() + Vector((0, -0.011, -0.17)), 46
            )
        if self.alternating:
            self.poses = (1, 23, 68)

    def place(self, u):
        g = self.action == "gorilla"
        b = self.action == "bench"
        supported = self.action == "leg"
        pitch = (
            45
            if g
            else 74
            if b or self.action == "rear"
            else 46
            if self.action == "chest"
            else 49
        )
        self.trunk(
            (0, 0.159 if g else 0.146, 0.657 if g else 0.752),
            pitch,
            head=-pitch * 0.18,
            flex=24 if g else 0,
        )
        if b or supported:
            self.ankles["L"].y = 0.315
            self.ankles["R"].y = -0.131 if b else -0.312
            if b:
                self.ankles["R"].x = -0.115
        self.feet(self.ankles, {}, 01.17 if g else 0.12, 0.37 if g else 0.12)
        for k, s in SIDES:
            self.p.set_clavicle(
                k, 0, 7 - 16 * (max(u * s, 0) if self.alternating else u)
            )

    def each(self, k, s, u):
        if k not in self.tools:
            if self.action == "bench":
                self.palm(
                    k,
                    (-0.365, -0.495, 0.52),
                    unit(-0.784, 0.58, 0.172),
                    unit(0, -1, -0.17),
                    -Z,
                    True,
                )
            else:
                knee = self.joint("lowerleg01", k)
                self.palm(
                    k,
                    knee + Vector((0.098, -0.083, 0.134)),
                    unit(-0.611, 0, -1),
                    unit(0.65, -1, -0.46),
                    -Z,
                    True,
                )
            return
        g = self.action == "gorilla"
        rear = self.action == "rear"
        if g:
            pos = Vector(
                (s * (0.115 + 0.028 * u), -0.336 + 0.075 * u, 0.259 + 0.315 * u)
            )
            axis = unit(0.15 * s, 1, 0)
            self.attach(k, pos, axis, -Z, unit(0.895 * s, 1, 0.186))
            along(self.tools[k], pos, axis, -Z)
            return
        arm = unit(s * 0.189, 0.018, -1).lerp(
            unit(
                s * (1 if rear else 0.27), 0.262 if rear else 1, 0.46 if rear else 0.277
            ),
            u,
        )
        fore = unit(s * 0.07, -0.153, -1).lerp(unit(0.174 * s, -0.197, -1), u)
        self.hand(k, s, arm, fore)


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return PATTERNS[ex.params["pattern"]](scene, pose, body, ex)


PATTERNS = {"squat": Squat, "hinge": Hinge, "split": Split, "row": Row}


class Plank(BellRig):
    def initialize(self):
        self.free_feet()
        self.poses = (1, 23, 68)
        self.transfer = self.action == "transfer"
        if not self.transfer:
            return
        from assemblies import THICKNESS
        from freebody import spread_hand
        from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip

        self.balanced = "circuit"
        self.poses = (1, 14, 45)
        self.anchor = Vector((0, -0.343, 0.259))
        root, self.crown, _ = kettlebell(self, "Centre grip")
        along(root, self.anchor, Y, -Z)
        self.curls = {}
        for k, s in SIDES:
            apply_anatomical_grip(self.rig, k, RADIUS, style="pulldown")
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, k)
            self.grip_offsets[k] = c + v * 0.004 + w * (RADIUS + THICKNESS)
            bones = [
                b
                for b in self.p.pose
                if b.name.startswith("finger") and b.name.endswith("." + k)
            ]
            closed = [b.rotation_quaternion.copy() for b in bones]
            spread_hand(self.p, k, s)
            self.curls[k] = [
                (b, b.rotation_quaternion.copy(), q) for b, q in zip(bones, closed)
            ]

    def place(self, u):
        from math import asin, degrees

        if self.transfer:
            t = 2 * u % 1
            self.jump = sqrt(bell_curve((t - 0.555) / 0.383))
            self.shift = (2 * ease(t, 0.566, 0.938) - 1) * (1 if u < 0.5 else -1)
            self.dip = window(t, 0.007, 0.237, 0.337, 0.555) + 0.17 * window(
                t, 0.907, 0.943, 0.953, 1
            )
            z = 0.606 - 0.103 * self.dip + 0.211 * self.jump
            x = 0.226 * self.shift
            roll = 32 * self.shift * (1 - self.jump)
        else:
            z = 0.788
            x = 0.021 * u
            roll = -3 * u
        theta = degrees(asin((z - 0.192) / 1.292))
        self.trunk((0, 0, 0), 90 - theta, roll=roll, head=-14)
        self.rig.location += Vector((x, -0.334, z)) - self.shoulders()
        update()
        self.ankle_targets = {}
        for k, s in SIDES:
            hip = self.joint("upperleg01", k)
            dx = s * 0.257 - hip.x
            target = Vector(
                (
                    s * 0.257,
                    hip.y + sqrt(max(0.2, 0.805**2 - dx**2 - (hip.z - 0.192) ** 2)),
                    0.192,
                )
            )
            self.ankle_targets[k] = target
            bent_leg(self.p, k, target, unit(s * 0.095, -0.5, -1), 75, 0.055)

    def each(self, k, s, u):
        if self.transfer:
            from freebody import flat_frame
            from rigging import palm_rotation, solve

            w = 0.5 * (1 - self.shift * s)
            curl = ease(w, 0.112, 0.888)
            for bone, opened, closed in self.curls[k]:
                bone.rotation_quaternion = opened.slerp(
                    closed, curl * (1 - 0.77 * ease(self.jump, 0.065, 0.453))
                )
            grip = palm_rotation(self.rig, k, Y, -Z, s)
            palm = flat_frame(s) @ palm_rotation(self.rig, k, s * X, -Y, s)
            wrist = (
                (self.anchor - grip @ self.grip_offsets[k]) * w
                + Vector((s * 0.452, -0.352, 0.029)) * (1 - w)
                + Z * (0.212 * self.jump + 0.021 * sin(pi * w))
            )
            wrist += X * (0.051 * s * w * sin(pi * ease(self.jump, 0, 0.665)))
            sh = self.joint("upperarm01", k)
            delta = wrist - sh
            wrist = sh + delta.normalized() * min(delta.length, 0.478)
            turn = palm.to_quaternion().slerp(grip.to_quaternion(), curl)
            solve(self.p, k, wrist, turn.to_matrix(), unit(0.59 * s, 1, 0))
            if k not in self.goals:
                o = self.goals[k] = self.pf.empty("Changing contact." + k)
                o.rotation_mode = "QUATERNION"
            self.goals[k].location = wrist
            self.goals[k].rotation_quaternion = turn
            return
        pos = Vector((s * (0.236 + 0.025 * u), -0.342 + 0.203 * u, 0.259 + 0.313 * u))
        axis = unit(0.19 * s, 1, 0)
        self.attach(k, pos, axis, -Z, unit(0.863 * s, 1, 0.133))
        along(self.tools[k], pos, axis, -Z)

    def measure(self, u, p, ids, patches, pen, contact):
        from qa_check import signed

        for k, s in SIDES:
            contact["toe." + k] = abs(1000 * float(p[ids["foot." + k], 2].min()))
            if self.transfer:
                t = 2 * u % 1
                if 0.555 < t < 0.938:
                    continue
                shift = (2 * ease(t, 0.566, 0.938) - 1) * (1 if u < 0.5 else -1)
                hand = p[ids["hand." + k]]
                if shift * s < 0:
                    contact["catch." + k] = 1000 * abs(
                        float(signed(hand, self.crown).min())
                    )
                else:
                    contact["plant." + k] = 1000 * abs(float(hand[:, 2].min()))


class Press(BellRig):
    def initialize(self):
        self.seated = self.action == "seated"
        if self.seated:
            self.bench(0.026, 0.438, 0.338, 0.578)
            for a in self.ankles.values():
                a.y = -0.468
        self.lunge = self.action in ("same", "other")
        self.drive = self.action in ("push", "thruster", "dip")
        if self.lunge:
            self.free_feet()
        if self.drive:
            self.balanced = "circuit"
            self.poses = (1, 21, 51)

    def place(self, u):
        if self.drive:
            full = self.action == "thruster"
            d = (1 if full else 0.358 if self.action == "push" else 0.227) * window(
                u, 0.012, 0.218, 0.24, 0.431
            )
            d += 0.128 * window(u, 0.749, 0.868, 0.872, 0.981)
            self.squat(d, tilt=19)
            self.lift = window(u, 0.315, 0.535, 0.618, 0.91)
        elif self.lunge:
            self.step_back((-1 if self.action == "same" else 1) * ease(u, 0.005, 0.568))
            self.lift = ease(u, 0.462, 0.999)
        else:
            self.lift = u
            if self.seated:
                self.trunk((0, 0.012, 0.535), -2)
                self.feet(self.ankles, {})
            else:
                self.stand()
        for k, s in SIDES:
            if k in self.tools:
                self.p.set_clavicle(k, 11 * self.lift, 3 * (1 - self.lift))

    def each(self, k, s, u):
        if k not in self.tools:
            if self.params.get("idle") == "hip":
                self.loose(k, s, "hips")
            else:
                self.balance(k, s)
            return
        self.rack(k, s, self.lift, self.action == "inverted")


class Recline(BellRig):
    def initialize(self):
        a = self.action
        self.bridge = a == "bridge"
        self.thrust = a == "thrust"
        self.incline = a == "incline"
        self.high = a in ("bench", "incline", "bench_arc", "skull")
        if self.thrust:
            self.extra_contacts["scapula"] = (
                "trunk",
                self.bench(0.236, 0.382, 0.932, 0.288),
            )
        elif self.incline:
            self.bench(-0.053, 0.414, 0.296, 0.295)
            self.pf.pad(
                "Incline pad", (0.297, 0.848, 0.064), (0, 0.393, 0.618), (35, 0, 0)
            )
            self.pf.place_frame_bar(
                "Incline brace", (0, 0.045, 0.126), (0, 0.506, 0.638), 0.033
            )
        elif self.high:
            self.extra_contacts["bench support"] = (
                "trunk",
                self.bench(0.301, 0.432, 0.284, 0.973),
            )
        for k, s in SIDES:
            y = (
                -0.79
                if self.thrust
                else -0.543
                if self.bridge
                else -0.452
                if self.high
                else -0.556
            )
            self.ankles[k] = Vector((s * (0.253 if self.high else 0.145), y, 0.067))
        self.clearance = 0
        if not (self.thrust or self.bridge or self.incline):
            from variants import patch

            self.place(0)
            self.clearance = (
                (0.432 if self.high else 0)
                - float(patch(self, "trunk")[:, 2].min())
                + 0.0004
            )

    def place(self, u):
        if self.thrust or self.bridge:
            angle = 36 if self.bridge else 47 - 46 * u
            h = 0.491 - 0.028 * u if self.thrust else 0.106
            self.trunk(
                (0, 0, 0),
                -90 + angle if self.thrust else -90 - angle,
                head=17 if self.thrust else -1,
                flex=0 if self.thrust else angle,
            )
            self.rig.location += (
                Vector((0, 0.056 if self.thrust else 0.325, h)) - self.shoulders()
            )
            update()
        elif self.incline:
            self.trunk((0, 0.017, 0.518), -55, head=7)
        else:
            self.trunk(
                (0, 0, (0.537 if self.high else 0.105) + self.clearance), -90, head=5
            )
        self.feet(self.ankles, {}, 0.17, 0.137)

    def arms(self, u):
        if self.thrust:
            if "hip load" not in self.extra_contacts:
                self.extra_contacts["hip load"] = (
                    "trunk",
                    next(
                        o
                        for o in self.tools["C"].children
                        if o.name.startswith("Cast iron")
                    ),
                )
            pos = self.center("upperleg01") + Vector(
                (
                    0,
                    -0.036,
                    0.441
                    - 0.063 * u
                    - 0.009 * bell_curve(u)
                    + 0.005 * max(0, 1 - 4 * u) ** 2,
                )
            )
            self.shared_pose(pos, X, -Z, unit(0, -1, -0.341), (1, -0.254, -0.358))
        elif self.action in ("floor_arc", "bench_arc"):
            a = radians(88 * u)
            f = unit(0, sin(a), cos(a))
            self.cup(
                self.shoulders() + 0.553 * f + 0.012 * Z, f, unit(0.96, 0.22, -0.27), f
            )
        elif self.action == "skull":
            a = radians(12 + 80 * u)
            upper = unit(0, 0.31, 1)
            fore = unit(0, sin(a), cos(a))
            self.cup(
                self.shoulders() + 0.221 * upper + 0.329 * fore,
                fore,
                unit(0.76, -0.42, 0.18),
                unit(0, 0.85, 0.66),
            )
        else:
            super().arms(u)

    def each(self, k, s, u):
        if k not in self.tools:
            shoulder = self.joint("upperarm01", k)
            self.palm(
                k,
                Vector((s * 0.572, shoulder.y - 0.289, 0.042)),
                unit(s, -0.04, -0.625),
                unit(0.446 * s, -1, -0.057),
                -Z,
                True,
            )
            return
        narrow = self.action == "squeeze"
        if narrow:
            pos = self.shoulders() + Vector((s * 0.236, -0.082, 0.326 + 0.217 * u))
            axis = -Y
            self.attach(k, pos, axis, Z, unit(0.547 * s, -1, -0.22))
            along(self.tools[k], pos, axis, unit(-1 * s, 0, -0.531))
            return
        arm = unit(0.755 * s, -0.739, -0.179 if not self.high else -0.434)
        if self.incline:
            arm = unit(1 * s, -0.618, -0.447)
        arm = arm.lerp(unit(-0.082 * s, -0.086, 1), u)
        fore = unit(-0.092 * s, 0.118, 1).lerp(unit(-0.167 * s, 0.018, 1), u)
        self.hand(
            k,
            s,
            arm,
            fore,
            axis=unit(0.597 * s, -1, 0),
            bottom=unit(0.931 * s, 0.53, -0.897),
        )


PATTERNS.update(plank=Plank, press=Press, recline=Recline)


class Accessory(BellRig):
    def initialize(self):
        if self.action in ("wrist", "reverse", "focus"):
            self.bench(0.115, 0.434, 0.358, 0.587)
            for k, s in SIDES:
                self.ankles[k] = Vector(
                    (s * (0.397 if self.action == "focus" else 0.226), -0.432, 0.067)
                )
        if self.action == "kickback":
            self.ankles["R"].y = -0.265
            self.ankles["L"].y = 0.322
        if self.action == "step":
            self.free_feet()
            self.gear.platform(0.125, -0.232, (0.531, 0.233))
            self.pf.box("Step", (0.511, 0.212, 0.092), (0, -0.232, 0.046))
        if self.action == "toe":
            self.bench(0.132, 0.743, 0.469, 0.563)
            self.free_feet()
            self.shoe, crown, _ = kettlebell(self, "Toe load", True)
            self.extra_contacts["foot loop"] = ("foot.L", crown)
        if self.action in ("carry", "overhead"):
            self.balanced = "circuit"
            self.poses = (1, 23, 45)
            self.free_feet()

    def place(self, u):
        a = self.action
        if a in ("carry", "overhead"):
            self.gait(u, 0.488 if a == "overhead" else 0.548, 0.118, torso=1, twist=4)
        elif a == "step":
            from free_squats import rise

            tilt = -13 + 52 * u
            h = rise(tilt)
            pos = {
                k: Vector(
                    (
                        s * 0.139,
                        -0.039 - 0.069 * sin(radians(tilt)),
                        0.192 + h + 0.016 * max(0, 1 - u / 0.31),
                    )
                )
                for k, s in SIDES
            }
            self.trunk((0, 0.012 - 0.059 * sin(radians(tilt)), 0.986 + h))
            self.feet(pos, dict.fromkeys(self.fixed, tilt), 0.121, 0.087)
        elif a == "toe":
            self.trunk((0, 0.044, 0.843), 5, head=10)
            tilt = 27 - 53 * u
            feet = {k: Vector((s * 0.152, -0.477, 0.406)) for k, s in SIDES}
            self.feet(feet, {"L": tilt}, 0.14, 0.081)
            pos = feet["L"] + rot(0.081 * 180 / pi, "Z") @ rot(tilt) @ Vector(
                (0, -0.125, -0.012)
            )
            along(self.shoe, pos, X, -Z)
        elif a in ("wrist", "reverse", "focus"):
            focus = a == "focus"
            self.trunk((0, 0, 0.562 if focus else 0.554), 35 if focus else 29, head=-13)
            self.feet(
                self.ankles, {}, 0.755 if focus else 0.259, 0.481 if focus else 0.121
            )
        elif a == "kickback":
            self.trunk((0, 0.123, 0.741), 72, head=-13)
            self.feet(self.ankles, {})
        elif a == "shrug":
            self.trunk(shrug=21 * u, head=3)
            self.feet(self.ankles, {})
        else:
            self.stand()

    def arms(self, u):
        sh = self.shoulders()
        if self.action == "svend":
            self.cup(
                sh - 0.018 * Z - (0.278 + 0.281 * u) * Y, -Y, unit(0.73, 0.13, -1), Z
            )
        elif self.action == "raise":
            f = rot(-26 - 67 * u) @ (-Z)
            self.shared_pose(sh + 0.498 * f, X, -Z, f, (1, 0.314, -0.27))
        elif self.action == "goblet":
            f = rot(-24 - 103 * u) @ (-Z)
            pos = sh + Vector((0, -0.125, -0.106)) + 0.241 * f
            self.shared_pose(
                pos, X, -Z, unit(0, -1, -0.17 + 0.61 * u), (0.89, 0.247, -0.60)
            )
        elif self.action == "extend":
            a = radians(21 + 88 * u)
            f = unit(0, sin(a), cos(a))
            pos = sh + unit(0, 0.212, 1) * 0.212 + f * 0.329
            self.cup(pos, f, unit(0.95, -0.17, 0.732), unit(0, 0.92, 0.44))
        elif self.action == "toe":
            for k, s in SIDES:
                self.loose(k, s, "hips")
        else:
            super().arms(u)

    def each(self, k, s, u):
        a = self.action
        if k not in self.tools:
            if a in ("focus", "kickback"):
                knee = self.joint("lowerleg01", k)
                self.palm(
                    k,
                    knee + Vector((0.008, 0.074, 0.128)),
                    unit(-0.7, 0.53, -0.12),
                    unit(0.239, -1, -0.702),
                    -Z,
                    True,
                )
            elif a in ("carry", "overhead"):
                self.balance(k, s)
            else:
                self.loose(k, s, "hips")
            return
        if a in ("supinated", "turning", "hammer", "focus"):
            inner = a == "focus"
            arm = unit(
                0.256 * s if not inner else 0.14, -0.184 if not inner else -0.435, -1
            )
            fore = rot(-22 - 104 * u) @ unit(-0.017 * s, -0.054, -1)
            if inner:
                fore.x -= 0.334
            grip = "neutral" if a == "hammer" else "supinated"
            axis = None
            if a == "turning":
                from rigging import grip_axis

                t = ease(u, 0, 0.396)
                axis = grip_axis(fore, "neutral", s).lerp(
                    grip_axis(fore, "supinated", s), t
                )
            if a == "hammer":
                # Follow the ring as the thumb passes through vertical.
                bottom = unit(
                    0.321 * s, -sin(radians(14 + 124 * u)), -cos(radians(14 + 124 * u))
                )
            else:
                bottom = unit(0.212 * s, -0.149 - 0.601 * u, -1)
            self.hand(k, s, arm, fore, grip, axis=axis, bottom=bottom)
        elif a == "kickback":
            self.hand(
                k,
                s,
                (0.544 * s, 1, 0.047),
                rot(78 * u) @ (-Z),
                axis=unit(s, 0.164, -0.032),
                bottom=unit(0.35 * s, 0.025, -1),
            )
        elif a in ("wrist", "reverse"):
            f = rot(35 - 72 * u) @ (-Y)
            self.hand(
                k,
                s,
                (s * 0.141, -0.274, -1),
                (s * 0.018, -1, -0.06),
                "supinated" if a == "wrist" else "pronated",
                aim=f,
            )
        elif a == "overhead":
            self.rack(k, s, 1)
        else:
            self.suitcase(k, s)


PATTERNS.update(access=Accessory)


class Ballistic(BellRig):
    def initialize(self):
        self.jerk = self.action in ("jerk", "split_jerk")
        self.high = self.action == "high"
        self.swing = self.action == "swing"
        self.snatch = self.action == "snatch"
        self.press = self.action == "clean_press"
        self.dead = self.action == "dead"
        if not self.jerk and not self.high:
            for k, s in SIDES:
                self.ankles[k].x = s * (0.246 if self.grasp == "pair" else 0.226)
        if self.jerk:
            self.balanced = "circuit"
            self.poses = (1, 36, 58)
            if self.action == "split_jerk":
                self.free_feet()
        elif not self.high:
            # Give the change in direction at the back of the arc its own beat.
            self.poses = (1, 14, 38)
            if self.press:
                self.balanced = tuple(
                    track(
                        min(i, 89 - i),
                        [
                            (0, 0.0),
                            (7, 0.171),
                            (14, 0.359),
                            (22, 0.524),
                            (27, 0.628),
                            (30, 0.716),
                            (38, 0.88),
                            (43, 1.0),
                            (44, 1.0),
                        ],
                    )
                    for i in range(90)
                )
                self.poses = (1, 28, 44)

    def place(self, u):
        if self.jerk:
            dip = window(u, 0.0, 0.137, 0.154, 0.26)
            catch = window(u, 0.24, 0.371, 0.428, 0.618)
            self.throw = window(u, 0.184, 0.384, 0.623, 0.91)
            if self.action == "split_jerk":
                step = window(u, 0.224, 0.355, 0.456, 0.712)
                front = step - 0.43 * window(u, 0.45, 0.535, 0.552, 0.615)
                back = step + 0.275 * window(u, 0.476, 0.555, 0.569, 0.687)
                a = {
                    "L": Vector(
                        (
                            0.143,
                            -0.032 - 0.318 * front,
                            0.067 + 0.084 * bell_curve(front),
                        )
                    ),
                    "R": Vector(
                        (
                            -0.128,
                            -0.032 + 0.326 * back,
                            0.067 + 0.064 * back + 0.069 * bell_curve(back),
                        )
                    ),
                }
                self.trunk(
                    (
                        0,
                        0.016 - 0.057 * front + 0.08 * back,
                        0.852 - 0.119 * dip - 0.092 * step - 0.144 * catch,
                    ),
                    6 * dip + 4 * catch,
                )
                self.feet(a, {"R": 24 * back})
            else:
                self.squat(0.31 * dip + 0.52 * catch, tilt=11)
            return
        if self.high:
            d = 1 - ease(u, 0.005, 0.68)
            self.throw = ease(u, 0.535, 0.983)
            self.trunk(
                (0, 0.024 + 0.187 * d, 0.828 - 0.30 * d),
                26 * d,
                flex=29 * d,
                head=-11 * d,
                shrug=14 * self.throw,
            )
            self.feet(self.ankles, {}, 1.26, 0.79)
            return
        self.t = t = min(1, u / (0.626 if self.press else 1))
        self.throw = max(0, (u - 0.628) / 0.372) if self.press else 0
        self.hike = 0 if self.dead else window(t, 0.005, 0.231, 0.265, 0.472)
        self.unfold = ease(t, 0.024 if self.dead else 0.264, 0.614)
        self.lift = ease(t, 0.29, 0.969)
        d = 1 - self.unfold
        self.trunk(
            (
                0,
                0.022 + 0.164 * d,
                0.847
                - 0.243 * d
                + 0.12 * self.hike
                - (0.068 if self.swing else 0.018 if self.grasp == "L" else 0)
                * d
                * (1 - self.hike)
                * max(0, 1 - 3 * t),
            ),
            d * (38 + 17 * self.hike),
            flex=(26 - 6 * self.hike) * d,
            head=-10 * d,
            shrug=0 if self.swing else 10 * window(t, 0.382, 0.593, 0.691, 0.874),
        )
        self.feet(self.ankles, {}, 0.888, 0.3)

    def arms(self, u):
        if self.high:
            sh = self.shoulders()
            t = self.throw
            pos = sh + Vector(
                (0, -0.138 - 0.123 * t - 0.043 * bell_curve(u), -0.447 + 0.453 * t)
            )
            pos.z += (0.259 - pos.z) * (1 - ease(u, 0, 0.183))
            self.shared_pose(
                pos,
                X,
                -Z,
                unit(0, -0.236 - 0.412 * t, -1),
                (1 + 0.51 * t, 0.106, 0.027 + 0.34 * t),
            )
        elif self.jerk:
            for k, s in SIDES:
                self.rack(k, s, self.throw)
        elif self.swing:
            sh = self.shoulders()
            a = track(
                self.t, [(0, -22), (0.228, 36), (0.465, -2), (0.813, -76), (1, -92)]
            )
            f = rot(a) @ (-Z)
            down = rot((a + 8 * self.lift) * ease(self.t, 0, 0.14)) @ (-Z)
            if self.common:
                self.shared_pose(sh + f * 0.504, X, down, f, (1, 0.312, 0.023))
            else:
                self.attach(
                    "L", sh + f * 0.504 + 0.049 * X, X, f, unit(1, 0.432, 0.031)
                )
                along(self.tools["L"], sh + f * 0.504 + 0.049 * X, X, down)
                self.balance("R", -1)
        else:
            super().arms(u)

    def each(self, k, s, u):
        if k not in self.tools:
            self.balance(k, s)
            return
        t = self.t
        if self.throw > 0 or (t >= 0.999 and not self.snatch):
            self.rack(k, s, self.throw)
            return
        reach = (
            (
                0.56
                if self.action in ("clean", "clean_press", "snatch", "dead")
                else 0.50
            )
            if self.grasp == "pair"
            else 0.705
        )
        hang = unit(0.184 * s, 0.471 * self.hike + 0.039, -1)
        scoop = unit(
            -reach * s,
            (0.79 * self.hike - 0.291) - (0.22 * bell_curve(t) if self.dead else 0),
            -1,
        )
        lead = unit(0.604 * s, -0.422, -0.726)
        a = track(
            t,
            [
                (0, hang),
                (0.361, hang),
                (0.596, lead),
                (0.763, unit(0.691 * s, -0.741, -0.189)),
                (1, unit(0.331 * s, -0.621, -1)),
            ],
        )
        f = track(
            t,
            [
                (0, scoop),
                (0.389, scoop),
                (0.586, unit(-0.237 * s, -0.673, -0.712)),
                (0.739, unit(-0.32 * s, -0.922, 0.259)),
                (1, unit(-0.226 * s, -0.226, 1)),
            ],
        )
        axis = track(
            t,
            [
                (0, unit(s, -0.207, 0)),
                (0.447, unit(s, -0.207, 0)),
                (0.727, unit(0.75 * s, -0.547, 0.412)),
                (1, unit(0.34 * s, -1, 0.04)),
            ],
        )
        bottom = track(
            t,
            [
                (0, unit(0, 0.577 * self.hike, -1)),
                (0.405, unit(0, 0.577 * self.hike, -1)),
                (0.574, unit(0.16 * s, -0.784, -0.79)),
                (0.717, unit(0.497 * s, -0.496, 1)),
                (0.81, unit(0.875 * s, -0.078, 0.696)),
                (1, unit(0.931 * s, 0.42, -0.328)),
            ],
        )
        if self.snatch:
            t1 = ease(t, 0.687, 0.992)
            a = a.lerp(unit(0.235 * s, -0.062, 1), t1)
            f = f.lerp(unit(-0.081 * s, -0.091, 1), t1)
            axis = axis.lerp(unit(0.953 * s, -0.258, 0.04), t1)
            bottom = bottom.lerp(unit(0.931 * s, 1.171, -0.914), t1)
        self.hand(k, s, a, f, axis=axis, bottom=bottom)


class Core(BellRig):
    def initialize(self):
        if self.action == "twist":
            self.balanced = "circuit"
            self.poses = (1, 23, 68)
            self.free_feet()
        else:
            for k, s in SIDES:
                self.ankles[k].x = 0.242 * s

    def place(self, u):
        if self.action == "twist":
            self.rotation = sin(2 * pi * u)
            self.trunk(
                (0, 0, 0.042),
                -49,
                yaw=6 * self.rotation,
                twist=37 * self.rotation,
                head=12,
                flex=6,
            )
            self.ankle_targets = {}
            for k, s in SIDES:
                b = Vector((s * 0.126, -0.595, 0.075))
                self.ankle_targets[k] = b
                bent_leg(self.p, k, b, unit(0.136 * s, -0.086, 1), -18, 0.075)
        else:
            self.trunk(
                (0.123 * u, 0.024 + 0.113 * u, 0.833 - 0.097 * u),
                29 * u,
                -41 * u,
                -19 * u,
                twist=27 * u,
                side=-19 * u,
                head=-10 - 14 * u,
            )
            self.ankle_targets = self.ankles
            for k, s in SIDES:
                bent_leg(
                    self.p,
                    k,
                    self.ankles[k],
                    unit(-0.359 + 0.26 * s, -1, 0),
                    0,
                    -s * 0.52,
                )

    def arms(self, u):
        if self.action == "twist":
            w = self.rotation
            axis = rot(33 * w, "Z") @ X
            aim = axis.cross(Z).normalized()
            center = (
                self.shoulders()
                + aim * 0.405
                + Z * (0.109 - 0.115 * w * w)
                + X * (0.041 * w)
            )
            along(self.tools["C"], center + 0.169 * Z, aim, -Z)
            for k, s in SIDES:
                self.palm(
                    k,
                    center + 0.141 * s * axis - 0.103 * aim,
                    1.11 * s * axis + 0.107 * aim - 0.348 * Z,
                    aim - 0.25 * s * axis,
                    -s * axis,
                    True,
                )
        else:
            self.rack("L", 1, 1)
            sh = self.joint("upperarm01", "R")
            self.p.pose_arm_relaxed(
                "R", sh + unit(-0.357 * (1 - u), -0.226, -1) * 0.478, unit(-0.2, 1, 0)
            )


PATTERNS.update(power=Ballistic, core=Core)


class Rise(BellRig):
    """Roll to forearm and hand, float the hip, sweep the free leg and stand."""

    correction_times = (0.18, 0.274, 0.347, 0.40, 0.45, 0.54, 0.573, 0.65, 0.78, 0.89)

    def initialize(self):
        from freebody import spread_hand

        self.free_feet("R")
        self.ankles["L"] = Vector((0.193, -0.399, 0.068))
        self.poses = (1, 29, 44)
        self.balanced = tuple(
            track(
                min(i, 89 - i),
                [
                    (0, 0.0),
                    (9, 0.234 if self.action == "locked" else 0.162),
                    (16, 0.384 if self.action == "locked" else 0.379),
                    (22, 0.511 if self.action == "locked" else 0.557),
                    (26, 0.575 if self.action == "locked" else 0.642),
                    (31, 0.644 if self.action == "locked" else 0.717),
                    (36, 0.755 if self.action == "locked" else 0.813),
                    (43, 0.997),
                    (44, 1.0),
                ],
            )
            for i in range(90)
        )
        spread_hand(self.p, "R", -1)

    def place(self, u):
        t = u if self.action == "locked" else max(0, (u - 0.16) / 0.84)
        roll = ease(t, 0, 0.276)
        hip = ease(t, 0.258, 0.446)
        sweep = ease(t, 0.353, 0.704)
        kneel = ease(t, 0.565, 0.746)
        stand = ease(t, 0.748, 0.982)
        step = ease(t, 0.834, 1)
        self.prop = roll
        self.release = ease(t, 0.527, 0.759)
        self.fold = 1 - min(1, u / 0.162) if self.action == "close" else 0
        self.trunk(
            (
                -0.089 * roll + 0.107 * kneel,
                0.016 - 0.343 * stand - 0.035 * step,
                0.034
                + 0.069 * roll
                + 0.229 * hip
                + 0.086 * kneel
                + 0.435 * stand
                + 0.078 * bell_curve((t - 0.455) / 0.3),
            ),
            -90 + 62 * roll + 28 * kneel,
            -23 * (roll - kneel) - 19 * (hip - kneel),
            head=10 - 14 * roll + 4 * stand,
            twist=-15 * (roll - kneel),
            side=16 * (hip - kneel),
        )
        a = self.ankles["L"]
        bent_leg(
            self.p,
            "L",
            a,
            unit(0.198 + 0.303 * roll, -roll, 1 - 0.412 * roll),
            0,
            0.167,
        )
        b = Vector(
            (
                -0.166 - 0.29 * sin(pi * sweep),
                -0.769 + 1.147 * sweep - 0.753 * step,
                0.075
                + 0.037 * hip
                + 0.062 * sweep
                - 0.107 * step
                + 0.023 * sin(pi * sweep)
                + 0.153 * sin(pi * step),
            )
        )
        h = self.joint("upperleg01", "R")
        knee = unit(-0.126, b.z - h.z, h.y - b.y)
        pole = knee.lerp(
            unit(-0.47, -1, 0.224 - 0.789 * ease(t, 0.41, 0.682)),
            window(t, 0.344, 0.462, 0.564, 0.686),
        )
        bent_leg(self.p, "R", b, pole, -55 * (1 - roll) + 45 * (sweep - step))
        self.ankle_targets = {"R": b}

    def measure(self, u, p, ids, patches, pen, contact):
        t = u if self.action == "locked" else max(0, (u - 0.16) / 0.84)
        if t < 0.517:
            contact["palm support"] = 1000 * abs(float(p[ids["hand.R"], 2].min()))
        if t < 0.022:
            contact["back"] = 1000 * abs(float(p[ids["trunk"], 2].min()))
        if 0.744 < t < 0.757:
            contact["knee"] = 1000 * abs(float(p[ids["leg.R"], 2].min()))

    def arms(self, u):
        self.hand(
            "L",
            1,
            unit(0.116, -0.11, 1).slerp(unit(0.521, -0.87, -0.208), self.fold),
            unit(-0.064, 0, 1),
            axis=unit(0.72, -0.86, 0),
            bottom=unit(1, 0.753, -1),
        )
        sh = self.joint("upperarm01", "R")
        point = Vector((-0.568, 0.248, 0.029))
        direction = (point - sh).lerp(Vector((-0.194, -0.055, -0.418)), self.release)
        wrist = sh + direction.normalized() * min(0.482, direction.length)
        wrist.z = max(wrist.z, 0.029 + 0.164 * sin(self.release * pi))
        self.palm(
            "R",
            wrist,
            unit(-0.623, 0.87, -0.163 - 0.317 * self.prop),
            rot(15 + 67 * self.release) @ (-Y),
            rot(15 + 67 * self.release) @ (-Z),
            True,
        )


PATTERNS.update(rise=Rise)
