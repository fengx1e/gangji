"""Contact-driven suspended poses and independent steel grip assemblies."""

from math import sqrt

from assemblies import RADIUS, THICKNESS, Grip
from batch_templates import bent_leg, unit
from freebody import FreeBody, rot
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Vector
from rigging import SIDES, palm_rotation, solve, wrist_goal
from studio import frame_camera, update


def rack_template(ex):
    if (
        ex.motion == "悬垂/撑架举腿"
        or ex.params.get("core_variant") == "l_sit"
        and ex.motion == "撑架/团身保持"
    ):
        from rack_legs import Elevation

        return Elevation
    if (
        ex.motion == "臂屈伸（双杠/凳）"
        or ex.params.get("core_variant") == "straight_arm_support"
    ):
        from rack_dips import Dips

        return Dips
    if ex.motion == "双力臂":
        from rack_muscle import MuscleUp

        return MuscleUp
    if ex.motion == "悬垂反向划船":
        from rack_lever import Row

        return Row
    if ex.params.get("core_variant") == "human_flag":
        from rack_flag import Flag

        return Flag
    if ex.motion == "杆上水平保持":
        from rack_lever import Lever

        return Lever
    if ex.motion in {"引体向上", "直臂/屈臂悬垂"}:
        from rack_pull import Pull

        return Pull
    raise ValueError("Unsupported station " + ex.motion)


class Rack(FreeBody):
    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.grip = self.params.get("grip")
        self.neutral = self.grip == "neutral"
        self.suspended = self.params.get("load_position") == "suspended"
        self.assisted = self.params.get("resistance") == "counterweight"
        self.handles = {}
        self.extra_contacts = {}
        self.span = {
            "shoulder": 0.212,
            "wide": 0.277,
            "narrow": 0.149,
            "extra_wide": 0.396,
            None: 0.22,
        }[self.params.get("grip_width")]
        self.height = 2.228
        self.gap = 0.791
        self.belt = None
        self.carriage = None
        self.configure()

    def assist(self, dip=False):
        from rack_assist import KneePad

        self.carriage = KneePad(self, dip)

    def sync_errors(self):
        if self.carriage:
            return {"carriage / stack": self.carriage.run.error()}
        return {}

    def add_plate(self, dip=False):
        from rack_belt import Belt

        self.place(0.0)
        self.belt = Belt(self, dip)

    def sample(self, u):
        objects = super().sample(u)
        if self.belt:
            objects.extend(self.belt.move(self))
            update()
        if self.carriage:
            objects.extend(self.carriage.move(self))
            update()
        return objects

    def frame(self, y=0.485):
        pf = self.pf
        for side, s in SIDES:
            x = s * self.gap
            pf.box("Frame base", (0.118, 1.057, 0.056), (x, y - 0.291, 0.028))
            for off in (-0.49, 0.49):
                pf.box(
                    "Floor cap",
                    (0.129, 0.093, 0.065),
                    (x, y - 0.291 + off, 0.033),
                    mat="pad",
                )
            pf.box(
                "Upright",
                (0.071, 0.082, self.height - 0.006),
                (x, y, self.height * 0.5 + 0.033),
            )
            pf.box(
                "Front beam",
                (0.074, y + 0.099, 0.066),
                (x, y * 0.5 - 0.019, self.height),
            )
            pf.place_frame_bar(
                "Diagonal brace",
                (x, y, self.height - 0.344),
                (x, 0.16, self.height - 0.028),
                0.021,
                mat="frame_mid",
            )
            pf.box(
                "Socket", (0.071, 0.072, 0.086), (x, 0, self.height), mat="frame_mid"
            )

    def anchor(self, side, pos, surface, axis, aim, frame=None):
        s = 1 if side == "L" else -1
        pos = Vector(pos)
        target = self.pf.empty("Hand contact." + side, pos, parent=frame)
        self.gear.grips[side] = Grip(target, surface, frame or target)
        self.goals[side] = wrist_goal(self.p, self.pf, side, target)
        apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
        _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
        offset = c + v * 0.004 + w * (RADIUS + THICKNESS)
        turn = palm_rotation(self.rig, side, axis, aim, s)
        self.handles[side] = pos, axis, offset, turn

    def dip_frame(self, height=1.313):
        pf = self.pf
        self.height = height
        self.span = 0.258
        for side, s in SIDES:
            x = self.span * s
            pf.box("Base", (0.086, 1.162, 0.062), (x, 0.005, 0.031))
            for y in (-0.394, 0.394):
                pf.box(
                    "Post",
                    (0.056, 0.054, self.height - 0.049),
                    (x, y, self.height * 0.5 + 0.015),
                )
                pf.cyl(
                    "Ferrule",
                    0.024,
                    0.068,
                    (x, y, self.height),
                    (90, 0, 0),
                    mat="frame_mid",
                )
                pf.box("Shoe", (0.099, 0.083, 0.068), (x, y * 1.371, 0.034), mat="pad")
            rail = pf.cyl(
                "Parallel rail", RADIUS, 0.85, (x, 0, self.height), rot=(90, 0, 0)
            )
            self.anchor(
                side,
                (x, 0, self.height),
                rail,
                unit(0, 1, 0),
                unit(-s * 0.978, 0, -1.0),
            )
        pf.box("Base tie", (0.535, 0.06, 0.047), (0, 0.395, 0.034))
        update()

    def overhead(self):
        if getattr(self, "seated", False):
            self.gap = getattr(self, "rack_span", 0.565)
            pf = self.pf
            for side, s in SIDES:
                x = s * self.gap
                pf.box("Stand", (0.069, 0.077, 1.647), (x, 0.071, 0.836))
                pf.box("Base", (0.098, 0.872, 0.058), (x, 0.028, 0.029))
                pf.box(
                    "Hook",
                    (0.082, 0.137, 0.027),
                    (x, 0.007, self.height - 0.027),
                    mat="pad",
                )
                pf.box(
                    "Hook lip",
                    (0.076, 0.022, 0.066),
                    (x, -0.048, self.height - 0.008),
                    mat="pad",
                )
                pf.cyl(
                    "Bar sleeve",
                    0.026,
                    0.268,
                    (x + s * 0.197, 0, self.height),
                    (0, 90, 0),
                )
                pf.cyl(
                    "Sleeve collar",
                    0.045,
                    0.033,
                    (x + s * 0.077, 0, self.height),
                    (0, 90, 0),
                    mat="frame_mid",
                )
            self.gap += 0.071
        else:
            self.frame(
                0.093
                if getattr(self, "ell", False) or getattr(self, "compact", False)
                else 0.485
            )
        self.rail = self.pf.cyl(
            "Pull-up bar",
            RADIUS,
            2 * self.gap,
            loc=(0, 0, self.height + (0.131 if self.neutral else 0)),
            rot=(0, 90, 0),
        )
        if self.neutral:
            for s in (-1, 1):
                self.pf.box(
                    "Header",
                    (0.077, 0.079, 0.179),
                    (s * self.gap, 0, self.height + 0.061),
                )
        for side, s in SIDES:
            pos = (s * self.span, 0, self.height)
            if self.neutral:
                self.pf.place_frame_bar(
                    "Bridge",
                    (s * self.span, -0.159, self.height),
                    (s * self.span, 0, self.height + 0.131),
                    0.012,
                )
                pole = self.pf.cyl(
                    "Neutral handle",
                    RADIUS,
                    0.226,
                    (pos[0], -0.053, self.height),
                    rot=(90, 0, 0),
                )
                self.anchor(side, pos, pole, unit(0, -1, 0), unit(s * 0.044, 0, 1))
            else:
                ax = unit(-s if self.grip == "supinated" else s, 0, 0)
                self.anchor(side, pos, self.rail, ax, unit(0, -0.196, 1))
        update()

    def wrist(self, side, turn=None):
        pos, _, offset, basis = self.handles[side]
        return pos - (basis if turn is None else turn) @ offset

    def reach(self, side, pole, turn=None):
        pos, _, offset, basis = self.handles[side]
        turn = basis if turn is None else turn
        goal = self.goals[side]
        goal.location = -(turn @ offset)
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = turn.to_quaternion()
        return solve(self.p, side, pos + goal.location, turn, pole)

    def trunk(self, pitch=0, lift=0, forward=0, flex=0, head=0, roll=0, yaw=0):
        self.pitch = pitch
        self.p.set_pelvis((0, 0, 0), pitch_deg=pitch, yaw_deg=yaw, roll_deg=roll)
        self.p.set_spine(flex_x_deg=flex, head_pitch_deg=head)
        for side, _ in SIDES:
            self.p.set_clavicle(side, lift, forward)
        update()

    def shoulders(self):
        return (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5

    def align(self, x, y, z):
        self.rig.location += Vector((x, y, z)) - self.shoulders()
        update()

    def height_for(self, x, y, side="L", reach=0.482, below=True, turn=None):
        local = self.joint("upperarm01", side) - self.shoulders()
        d = self.wrist(side, turn) - Vector((x, y, 0)) - local
        return d.z + (-1 if below else 1) * sqrt(
            max(0, reach**2 - d.x * d.x - d.y * d.y)
        )

    def legs(
        self, flex=0, bend=0, width=0.057, toe=23, *, knee_spread=0.072, toe_out=0.036
    ):
        self.ankle_targets = {}
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            thigh = rot(-flex) @ unit(0, 0, -1)
            shin = rot(bend - flex) @ unit(0, 0, -1)
            direct = thigh * self.p.upper_leg_len + shin * self.p.lower_leg_len
            direct.x = s * width - hip.x + self.shoulders().x
            a = hip + direct.normalized() * min(0.809, direct.length)
            self.ankle_targets[side] = a
            bent_leg(
                self.p,
                side,
                a,
                rot((bend / 2) - flex) @ unit(knee_spread * s, -1, 0),
                toe + bend - flex,
                toe_out,
            )

    def cross(self):
        self.crossed = True
        self.ankle_targets = {}
        for side, s in SIDES:
            a = self.joint("upperleg01", side) + Vector(
                (-s * 0.124, 0.211 + s * 0.075, -0.697)
            )
            self.ankle_targets[side] = a
            bent_leg(self.p, side, a, unit(s * 0.48, -1, 0), 44, 0.043)

    def measure(self, u, p, ids, patches, pen, contact):
        for side, s in SIDES:
            pen["foot / floor." + side] = max(
                0, -1000 * p[ids["foot." + side], 2].min()
            )
        if self.belt:
            self.belt.measure(self, contact, p, ids)
        if getattr(self, "crossed", False):
            for part in ("leg", "foot"):
                pen[part + "s"] = 1000 * patches[part + ".L"].overlap(
                    patches[part + ".R"]
                )

    def camera(self, scene):
        frame_camera(scene, (5.267, -5.535, 1.543), (0, 0.022, 1.236), 5.959, 69)

    def correct_fold(self, body, pose, u, delta):
        from cable_fold import elbow_relief

        elbow_relief(self, body, pose, delta)
