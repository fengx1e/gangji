"""Rigid bars with local axes, contact sockets and mirrored two-bone arm IK."""

from itertools import pairwise
from math import radians, sqrt

from assemblies import RADIUS, THICKNESS, Equipment, Grip
from batch_templates import stance_width, unit
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Vector
from rigging import SIDES, lock, palm_rotation, solve, wrist_goal
from studio import frame_camera
from upper import FreeUpper, lean

X = Vector((1, 0, 0))
Z = Vector((0, 0, 1))


def plate(pf, parent, sign, offset, radius):
    """A bumper plate, metal hub and locking collar on a local X shaft."""
    pf.cyl(
        "Bar plate",
        radius,
        0.043,
        (sign * offset, 0, 0),
        (0, 90, 0),
        mat="plate",
        parent=parent,
        segs=48,
    )
    pf.cyl(
        "Bar hub",
        0.048,
        0.047,
        (sign * offset, 0, 0),
        (0, 90, 0),
        mat="steel",
        parent=parent,
    )
    pf.cyl(
        "Bar collar",
        0.033,
        0.024,
        (sign * (offset + 0.035), 0, 0),
        (0, 90, 0),
        mat="accent",
        parent=parent,
    )


def barbell(gear, kind, half, radius=0.155):
    pf = gear.factory
    root = pf.empty("Free bar")
    ez = kind == "ez_bar"
    camber = kind == "cambered_bar"
    stop = max(half + 0.146, 0.49 if ez else 0.64)
    axes = {}
    for side, s in SIDES:
        tilt = (-0.195 if half < 0.16 else 0.32) if ez else 0
        ax = unit(s, tilt, 0)
        pos = X * (s * half)
        path = [Vector((0, 0, -0.098 if camber else 0))]
        if camber:
            path.extend([Vector((s * 0.118, 0, -0.098)), Vector((s * 0.154, 0, 0))])
        if ez:
            path.append(Vector((s * (half - 0.116), -0.035, 0)))
        path.extend([pos - ax * 0.081, pos + ax * 0.081])
        if ez:
            path.append(Vector((s * (half + 0.127), -0.012, 0)))
        path.append(X * (s * stop))
        for i, (a, b) in enumerate(pairwise(path)):
            shaft = pf.place_frame_bar("Bar shaft", a, b, RADIUS, "steel", parent=root)
            if i == len(path) - (4 if ez else 3):
                grip = shaft
        pf.cyl(
            "Bar sleeve",
            0.022,
            0.173,
            (s * (stop + 0.085), 0, 0),
            (0, 90, 0),
            mat="steel",
            parent=root,
        )
        plate(pf, root, s, stop + 0.04, radius)
        gear.grips[side] = Grip(
            pf.empty("Bar grip." + side, pos, parent=root), grip, root
        )
        axes[side] = ax
    return root, axes


class BarRig:
    kind = "barbell"
    balanced = True

    def __init__(self, scene, pose, body, ex):
        self.ex, self.p, self.body = ex, pose, body
        self.gear = Equipment(scene)
        self.pf = self.gear.factory
        self.params = q = ex.params
        self.alternating = q["limb_mode"] == "alternating"
        self.chest_pad = None
        self.extra_contacts = {}
        self.width = stance_width(ex)
        self.pitch = 0
        self.half = {
            "narrow": 0.147,
            "shoulder": 0.217,
            "wide": 0.267,
            "extra_wide": 0.345,
        }.get(q.get("grip_width"), 0.231)
        self.grip = q.get("grip") or "pronated"
        self.radius = 0.142 if q["equipment"] == "ez_bar" else 0.158
        self.rig = pose.rig
        self.p.reset_pose()
        self.rig.rotation_mode = "QUATERNION"
        self.setup()
        self.equipment()
        self.goals = {}
        self.offsets = {}
        for side, g in self.gear.grips.items():
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            self.offsets[side] = c + v * 0.004 + w * (RADIUS + THICKNESS)
            self.goals[side] = wrist_goal(self.p, self.pf, side, g.target)

    def equipment(self):
        self.bar, self.axes = barbell(
            self.gear, self.params["equipment"], self.half, self.radius
        )

    def joint(self, name, side="L"):
        return self.p.bone_world_head(name + "." + side)

    def axis(self, side):
        return self.axes[side] * (
            -1
            if self.grip == "supinated" or (self.grip == "mixed" and side == "R")
            else 1
        )

    def reach(self, side, ax, finger, pole):
        """Place the wrist by the offset of its palm from the rigid handle."""
        g = self.gear.grips[side]
        prop = g.carrier
        if g.target.parent != prop:
            raise ValueError("Grip must be parented to the carrier")
        target = (
            prop.location + prop.rotation_quaternion @ g.target.location
            if prop.rotation_mode == "QUATERNION"
            else prop.location + g.target.location
        )
        rot = palm_rotation(self.rig, side, ax, finger, 1 if side == "L" else -1)
        wrist = target - rot @ self.offsets[side]
        solve(self.p, side, wrist, rot, pole)
        goal = self.goals[side]
        goal.location = wrist - target
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = rot.to_quaternion()

    def symmetric(self, upper, fore, flare=0.245):
        """Solve the sagittal arc at the left hand, mirror the rigid X bar."""
        b = self.p.lower_arm_len
        a = self.p.upper_arm_len
        sh = self.joint("upperarm01")
        arm = upper.normalized() * sqrt(1 - flare**2) + X * flare
        elbow = sh + a * arm
        offset = self.offsets["L"]
        dx = self.half - elbow.x
        for _ in range(3):
            finger = fore.normalized() * sqrt(max(0.001, 1 - (dx / b) ** 2)) + X * (
                dx / b
            )
            rot = palm_rotation(self.rig, "L", self.axis("L"), finger, 1)
            palm = rot @ offset
            dx = self.half - elbow.x - palm.x
        center = elbow + b * finger + palm
        center -= self.gear.grips["L"].target.location
        self.bar.location = (0, center.y, center.z)
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                Vector((s * finger.x, finger.y, finger.z)),
                Vector((s * arm.x, arm.y, arm.z)),
            )
        return [self.bar, *self.goals.values()]

    def stand(self, pitch=0, z=0.852, y=0.02, feet=-0.035):
        self.pitch = pitch
        self.p.set_pelvis((0, y, z), pitch_deg=pitch)
        FreeUpper.stand(self, (self.width, feet))


class BarRow(BarRig):
    def setup(self):
        self.lower = self.params.get("target") == "lower_abdomen"
        self.dead_stop = any("完全静止" in line for line in self.ex.steps)
        if self.dead_stop:
            self.radius = 0.225
            self.stand(86, 0.8216, 0.13, 0.054)
        else:
            self.stand(45 if self.lower else 53, 0.84, 0.145, 0.052)
        if "bench_anchor" in self.params.get("modifiers", []):
            self.gear.platform(0.38, 0.545, (0.253, 0.785))

    def sample(self, u):
        if self.dead_stop:
            return self.symmetric(lean(4 + 122 * u), lean(-8 - 18 * u), 0.31)
        return self.symmetric(
            lean(
                6
                + (
                    (72 if self.params["equipment"] == "ez_bar" else 84)
                    if self.lower
                    else 99
                )
                * u
            ),
            lean(-15 + (-10 if self.lower else -9) * u),
            0.317
            if self.lower and self.params["equipment"] == "ez_bar"
            else 0.255
            if self.lower
            else 0.32,
        )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.dead_stop and u == 0:
            contact["plates / floor"] = 1000 * abs(self.bar.location.z - self.radius)

    def camera(self, scene):
        frame_camera(scene, (4.20, 3.78, 2.45), (0, -0.14, 0.792), 4.10, 67)


class BarCurl(BarRig):
    def setup(self):
        self.spider = self.params.get("upper_variant") == "spider"
        self.drag = self.params.get("upper_variant") == "drag"
        self.cheat = "leg_drive" in self.params.get("modifiers", [])
        self.stand(
            48 if self.spider else 0,
            0.843 if self.spider else 0.865,
            0.145 if self.spider else 0.018,
            0.04 if self.spider else -0.045,
        )
        if self.spider:
            self.gear.cantilever = True
            self.chest_pad = FreeUpper.bench(self)
        if self.cheat:
            self.ankles = {side: self.joint("foot", side) for side, s in SIDES}
            self.anchors = {
                side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
            }
            self.balanced = "circuit"
            self.poses = (1, 14, 38)

    def sample(self, u):
        if self.cheat:
            from math import cos, pi

            def ease(a):
                return (1 - cos(pi * max(0, min(1, a)))) * 0.5

            f = u * 89
            load = ease(f / 12) - ease((f - 12) / 13)
            hip = ease((f - 12) / 13) - ease((f - 25) / 10)
            self.p.set_pelvis(
                (0, 0.018 + 0.073 * load - 0.032 * hip, 0.865 - 0.047 * load),
                pitch_deg=15 * load - 6 * hip,
            )
            self.p.set_spine(head_pitch_deg=-6 * load)
            for side, s in SIDES:
                self.p.pose_leg(
                    side, self.ankles[side], (s * 0.12, -1, 0), (s * 0.07, -1, 0)
                )
            u = ease((f - 10) / 27) - ease((f - 43) / 43)
        if self.drag:
            return self.symmetric(lean(2 + 24 * u), lean(-25 - 63 * u), 0.29)
        return self.symmetric(
            lean(-6 - (1 if self.spider else 7) * u), lean(-20 - 108 * u), 0.257
        )

    def measure(self, u, p, ids, patches, pen, contact):
        if self.spider:
            pen["shaft / bench post"] = max(
                0, (self.bar.location.y + 0.035 + 0.037 - self.gear.curl_post) * 1000
            )

    def camera(self, scene):
        if self.spider or self.cheat:
            return frame_camera(
                scene,
                (4.93, -1.89, 1.45),
                (0, -0.21 if self.spider else -0.12, 0.839),
                4.02,
                65,
            )
        frame_camera(scene, (3.60, -4.24, 1.38), (0, -0.1, 0.88), 4.33, 66)


class LeverRow(BarRig):
    """Floor-mounted universal joint. Local -Y is the loaded end."""

    def setup(self):
        from mathutils import Matrix

        self.across = self.grip == "pronated" and self.params.get("grip") is not None
        self.pair = self.params["limb_mode"] == "bilateral"
        self.width = 0.22 if self.pair else 0.166
        self.stand(56, 0.839, 0.145, 0.05)
        if self.across:
            for side, s in SIDES:
                self.p.pose_leg(
                    side,
                    (s * 0.185, 0.018 + s * 0.13, 0.067),
                    (s * 0.1, -1, 0),
                    (0, -1, 0),
                )
        self.yaw = Matrix.Rotation(radians(-90 if self.across else 0), 3, "Z")
        if not self.pair:
            sh = self.joint("upperarm01", "R")
            self.p.pose_arm_relaxed(
                "R", sh + Vector((-0.15, 0.14, -0.45)), (-1, 0.54, 0.01)
            )

    def equipment(self):
        self.pivot_at = Vector(
            (1.77, -0.348, 0.081)
            if self.across
            else (
                0 if self.pair else 0.371,
                1.04
                if self.pair
                else 1.199
                if self.params.get("target") != "hip"
                else 1.304,
                0.081,
            )
        )
        pf = self.pf
        pf.box("Pivot foot", (0.215, 0.26, 0.056), self.pivot_at - Z * 0.053)
        pf.sphere("Pivot swivel", 0.059, self.pivot_at, mat="steel")
        bar = self.bar = pf.empty("Pivot bar", self.pivot_at)
        bar.rotation_mode = "QUATERNION"
        length = 1.689 if self.across else 1.986
        shaft = pf.cyl(
            "Bar shaft",
            RADIUS,
            length,
            (0, -length / 2, 0),
            (90, 0, 0),
            mat="steel",
            parent=bar,
            bevel=0,
        )
        end = (
            1.385
            if self.across
            else 1.921
            if self.params.get("target") == "hip"
            else 1.804
        )
        pf.cyl(
            "Bar plate", 0.117, 0.052, (0, -end, 0), (90, 0, 0), mat="plate", parent=bar
        )
        pf.cyl(
            "Bar collar",
            0.036,
            0.043,
            (0, -end - 0.05, 0),
            (90, 0, 0),
            mat="accent",
            parent=bar,
        )
        if self.pair:
            for dy in (-0.081, 0.081):
                pf.box(
                    "V bridge",
                    (0.254, 0.022, 0.022),
                    (0, -1.494 + dy, 0.005),
                    parent=bar,
                )
            for side, s in SIDES:
                point = (s * 0.112, -1.494, 0.062)
                grip = pf.cyl(
                    "Bar shaft",
                    RADIUS,
                    0.17,
                    point,
                    (90, 0, 0),
                    parent=bar,
                    mat="steel",
                    bevel=0,
                )
                for dy in (-0.081, 0.081):
                    pf.place_frame_bar(
                        "Handle return",
                        (s * 0.112, -1.494 + dy, 0.005),
                        (s * 0.112, -1.494 + dy, 0.062),
                        0.01,
                        parent=bar,
                    )
                self.gear.grips[side] = Grip(
                    pf.empty("Grip." + side, point, parent=bar), grip, bar
                )
        else:
            self.gear.grips["L"] = Grip(
                pf.empty(
                    "Grip.L", (0, -1.584 if self.across else -1.52, 0), parent=bar
                ),
                shaft,
                bar,
            )

    def sample(self, u):
        from mathutils import Matrix

        start = (
            14.7
            if self.pair
            else 17.05
            if self.params.get("target") == "hip"
            else 15.8
            if self.across
            else 16.22
        )
        angle = start + (10.4 if self.pair else 32.6 - start) * u
        self.bar.rotation_quaternion = (
            self.yaw @ Matrix.Rotation(radians(-angle), 3, "X")
        ).to_quaternion()
        axis = self.bar.rotation_quaternion @ Vector((0, 1, 0))
        for side, s in SIDES:
            if side not in self.gear.grips:
                continue
            self.reach(
                side, axis, Vector((0, -0.24, -1)), Vector((0.82 * s, 0.85, 0.19))
            )
        return [self.bar, *self.goals.values()]

    def camera(self, scene):
        frame_camera(
            scene,
            (4.85, 2.49, 2.56) if not self.across else (4.51, -3.1, 2.17),
            (0.78 if self.across else 0, -0.03 if self.across else 0.245, 0.61),
            4.79 if self.across else 4.54,
            64,
        )


class Seal(BarRig):
    def setup(self):
        from batch_templates import bent_leg
        from rigging import lock
        from variants import patch

        self.overhang = "bench_anchor" in self.params.get("modifiers", [])
        self.p.set_pelvis((0, 0, 0.912), pitch_deg=96 if self.overhang else 90)
        self.p.set_spine(head_pitch_deg=-9)
        self.half = 0.283
        self.anchors = {}
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                Vector(
                    (
                        s * 0.121,
                        (0.79 if self.overhang else 0.799),
                        0.894 if self.overhang else 0.891,
                    )
                ),
                unit(s * 0.07, -0.1, -1),
                67,
            )
            self.anchors[side] = lock(self.p, self.pf, "foot." + side)
        pts = patch(self, "trunk")
        edge = -0.268 if self.overhang else -0.648
        z = float(pts[pts[:, 1] >= edge, 2].min())
        self.chest_pad = self.pf.pad(
            "High bench",
            (0.27, 0.892 - edge, 0.064),
            (0, (0.892 + edge) * 0.5, z - 0.033),
        )
        for y in (0.58, -0.132 if self.overhang else -0.59):
            self.pf.box("Trestle", (0.135, 0.062, z - 0.065), (0, y, (z - 0.065) / 2))
            self.pf.box("Cross foot", (0.56, 0.12, 0.035), (0, y, 0.0175))
        self.radius = 0.162

    def sample(self, u):
        if self.overhang:
            return self.symmetric(lean(2 + 130 * u), lean(-10 + 10 * u), 0.36)
        return self.symmetric(lean(2 + 106 * u), lean(-10 - 21 * u), 0.36)

    def measure(self, u, p, ids, patches, pen, contact):
        z = self.chest_pad.location.z - 0.032
        raised = self.bar.location.z + RADIUS
        pen["shaft / bench"] = 1000 * max(0, raised - z)
        if "bench_anchor" in self.params.get("modifiers", []) and u > 0.999:
            contact["shaft / bench"] = (
                1000
                * ((z - raised) ** 2 + max(0, -0.268 - self.bar.location.y) ** 2) ** 0.5
            )

    def foot_measurements(self, u, side):
        return self.anchors[side], None

    def camera(self, scene):
        frame_camera(
            scene,
            (5.11, -0.74, 1.04) if self.overhang else (4.85, -3.27, 1.72),
            (0, 0, 0.708),
            4.24,
            64,
        )


def bar_constructor(ex):
    if ex.params.get("trajectory") == "fixed_pivot" and ex.motion in (
        "深蹲",
        "过头推举",
    ):
        from bar_land import Landmine

        return Landmine
    if ex.motion == "深蹲" and (
        ex.params.get("equipment") == "safety_squat_bar"
        or ex.params.get("load_position") == "zercher"
        or ex.params.get("foot_contact") == "step"
        or "弹力带" in "".join(ex.steps)
    ):
        from bar_special import SpecialSquat

        return SpecialSquat
    if ex.motion == "耸肩" and ex.params.get("equipment") == "hex_bar":
        from bar_carry import HexShrug

        return HexShrug
    if ex.motion in ("反向飞鸟", "耸肩", "直立划船", "腕部屈伸"):
        from bar_accessories import Rear, Shrug, Upright, Wrist

        return {
            "耸肩": Shrug,
            "直立划船": Upright,
            "反向飞鸟": Rear,
            "腕部屈伸": Wrist,
        }[ex.motion]
    if ex.motion in ("臀推/桥", "登阶/下阶", "踝部屈伸"):
        from bar_supports import Bridge, Calf, Step

        return {"臀推/桥": Bridge, "登阶/下阶": Step, "踝部屈伸": Calf}[ex.motion]
    if ex.motion in ("三头伸展", "过头推举", "肩部平举"):
        from bar_overhead import Extension, Raise, Vertical

        return {"三头伸展": Extension, "过头推举": Vertical, "肩部平举": Raise}[
            ex.motion
        ]
    if (
        ex.motion in ("抓举", "举重提拉", "翻铃/高翻")
        or ex.params.get("phase_variant") == "clean_and_jerk"
    ):
        from bar_weightlifting import Lift

        return Lift
    if ex.motion == "借力推举" or ex.params.get("phase_variant") in (
        "thruster",
        "split_jerk",
        "jerk",
    ):
        from bar_power import Drive

        return Drive
    if ex.motion == "仰卧上拉":
        from bar_overhead import Pullover

        return Pullover
    if ex.motion == "卧姿推举":
        from bar_press import Bench

        return Bench
    if (
        ex.motion in ("深蹲", "弓步/分腿蹲")
        or ex.params.get("lower_variant") == "good_morning"
    ):
        from bar_legs import BarLunge, BarSquat

        return BarLunge if ex.motion == "弓步/分腿蹲" else BarSquat
    if ex.motion == "跪姿展腹":
        from bar_ground import Roll

        return Roll
    if ex.params.get("phase_variant") == "situp_press":
        from bar_ground import SitPress

        return SitPress
    if ex.motion == "行走/负重行走":
        from bar_carry import Carry

        return Carry
    if ex.motion == "髋铰链":
        from bar_lifts import Pull

        return Pull
    if ex.motion == "划船" and ex.params.get("trajectory") == "fixed_pivot":
        return LeverRow
    if ex.motion == "划船" and ex.params.get("body_setup") == "prone":
        return Seal
    return {"划船": BarRow, "弯举": BarCurl}.get(ex.motion)
