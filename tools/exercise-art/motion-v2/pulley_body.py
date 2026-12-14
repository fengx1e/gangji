"""Parametric cable motion supporting independent hands and rigid shared handles."""

from assemblies import RADIUS, THICKNESS, orient_prop
from batch_templates import unit
from cable_rig import Run, bar, d_grip
from freebody import FreeBody
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Vector
from rigging import SIDES, grip_axis, palm_rotation, solve, wrist_goal
from studio import frame_camera, update


def cable_constructor(ex):
    if ex.motion == "划船":
        from cable_rows import CableRow

        return CableRow
    if (
        ex.motion in ("卧姿推举", "夹胸/飞鸟", "立式推胸")
        and ex.params["body_setup"] == "supine"
    ):
        from cable_press import Lying

        return Lying
    if ex.motion in ("肩部平举", "过头推举", "耸肩"):
        from cable_raise import Shoulder

        return Shoulder
    if ex.motion == "三头伸展":
        from cable_tri import CableExtension

        return CableExtension
    if ex.motion == "髋外展/内收":
        from cable_ankle import StandingHip

        return StandingHip
    if ex.motion == "卷腹":
        from cable_crunch import CableCrunch

        return CableCrunch
    if ex.motion in ("夹胸/飞鸟", "立式推胸"):
        from cable_press import Front

        return Front
    if ex.motion == "高位下拉":
        from cable_lat import Lat, SplitLat

        return SplitLat if ex.params["equipment"] == "lever" else Lat
    if ex.motion in ("躯干旋转", "抗旋推"):
        from cable_turn import Chop

        return Chop
    if ex.motion in ("反向飞鸟", "直立划船", "腕部屈伸"):
        from cable_upper import HighElbow

        return HighElbow
    if ex.motion == "后踢腿":
        from cable_ankle import Kick

        return Kick
    if ex.motion in ("面拉", "直臂下压"):
        from cable_path import Sweep, ToFace

        return ToFace if ex.motion == "面拉" else Sweep
    if ex.motion in ("躯干侧屈", "肩袖旋转"):
        from cable_upper import OneSide

        return OneSide
    if ex.motion == "髋铰链":
        from cable_hinge import Hinge

        return Hinge
    if ex.motion == "弯举":
        from cable_curls import CableCurl

        return CableCurl
    raise ValueError("No cable trajectory for " + ex.motion)


class PulleyBody(FreeBody):
    kind = "cable"

    def setup(self):
        self.one = self.mode == "unilateral"
        self.hands = SIDES[:1] if self.one else SIDES
        self.attach = self.params.get("attachment")
        self.grip = self.params.get("grip", "neutral")
        self.runs = {}
        self.half = None
        self.rope = None
        self.seat = None
        self.extra_contacts = {}
        self.skin_patches = ()
        self.config()
        self.place(0.0)
        self.construct()
        self.offsets = {}
        for side, s in self.hands:
            g = self.gear.grips[side]
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
            self.goals[side] = wrist_goal(self.p, self.pf, side, g.target)
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            self.offsets[side] = c + v * 0.004 + w * (RADIUS + THICKNESS)
        # Preflight the carriage with both terminal poses and the intermediate arc.
        for i in range(11):
            u = i / 10
            self.place(u)
            self.arms(u)
            for run in self.runs.values():
                span = run.distance()
                if run.rest is None or span < run.rest:
                    run.rest = span

    def construct(self):
        if self.attach == "rope":
            from cable_rig import Braid

            self.rope = Braid(
                self.gear,
                self.hands,
                getattr(self, "rope_side", 1),
                getattr(self, "rope_length", 0.302),
            )
            self.connect("L", self.rope.eye)
        elif self.half is not None:
            eye = bar(self.gear, self.half, self.attach == "v_handle")
            self.connect("L", eye)
        else:
            for side, s in self.hands:
                self.connect(side, d_grip(self.gear, side))

    def connect(self, side, eye):
        pos, away = self.outlet(side)
        self.runs[side] = Run(self.pf, pos, away, "Selector." + side, eye)

    def seat_at(self, position, size):
        x, y, z = position
        a, b = size
        self.seat = self.pf.pad("Upholstered seat", (a, b, 0.068), (x, y, z - 0.034))
        self.pf.box(
            "Seat pedestal", (0.106, 0.124, z - 0.068), (x, y, (z - 0.068) * 0.5)
        )
        self.pf.box("Seat base", (0.402, 0.3, 0.038), (x, y, 0.019))
        self.extra_contacts["pelvis / seat"] = ("trunk", self.seat)

    def place(self, u):
        self.p.set_pelvis((0, 0.024, 0.864))
        self.feet(self.ankles, {})

    def hand_pose(self, side, s, wrist, pole, finger, axis=None):
        if axis is None:
            axis = grip_axis(finger, self.grip, s)
        grip = palm_rotation(self.rig, side, axis, finger, s)
        return wrist + grip @ self.offsets[side], axis, grip, pole

    def segments(self, side, s, upper, fore, axis=None):
        sh = self.joint("upperarm01", side)
        elbow = sh + self.p.upper_arm_len * upper.normalized()
        wrist = elbow + self.p.lower_arm_len * fore.normalized()
        return self.hand_pose(side, s, wrist, elbow - sh, fore, axis)

    def locate(self, u, paths):
        if self.rope:
            return self.rope.locate(self.runs["L"].anchor, paths)
        if self.half is not None:
            obj = self.gear.grips["L"].carrier
            center = (paths["L"][0] + paths["R"][0]) * 0.5
            orient_prop(
                obj,
                center,
                unit(1, 0, 0),
                paths["L"][1].cross(unit(1, 0, 0))
                if self.attach == "v_handle"
                else self.runs["L"].anchor - center,
            )
            return [obj]
        objs = []
        for side, (center, axis, _, _) in paths.items():
            obj = self.gear.grips[side].carrier
            lead = self.runs[side].anchor - center
            orient_prop(obj, center, axis, lead)
            objs.append(obj)
        return objs

    def arms(self, u):
        paths = {side: self.path(side, s, u) for side, s in self.hands}
        self.objs = self.locate(u, paths)
        update()
        for side, (_, _, turn, pole) in paths.items():
            target = self.gear.grips[side].target.matrix_world.translation
            wrist = target - turn @ self.offsets[side]
            solve(self.p, side, wrist, turn, pole)
            goal = self.goals[side]
            goal.location = wrist - target
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = turn.to_quaternion()
        if self.one:
            self.free_arm(u)
        update()

    def free_arm(self, u):
        self.loose("R", -1, "hips")

    def sample(self, u):
        targets = super().sample(u)
        for run in self.runs.values():
            self.objs.extend(run.solve())
        update()
        return targets + self.objs

    def sync_errors(self):
        errs = {side: run.error() for side, run in self.runs.items()}
        if self.rope:
            errs["rope"] = self.rope.error()
        return errs

    def measure(self, u, p, ids, patches, pen, contact):
        pen["hands"] = 1000 * patches["hand.L"].overlap(patches["hand.R"])

    def camera(self, scene):
        frame_camera(scene, (5.23, 3.53, 1.56), (0, -0.486, 0.914), 4.34, 68)

    def post_grip(self, side, pos, mast, axis=None, upright=False):
        """Mount a vertical support bar and constrain the bracing hand to it."""
        from assemblies import Grip

        axis = unit(0, 0, -1) if axis is None else axis
        pos = Vector(pos)
        holder = self.pf.empty("Stabilizer." + side, pos)
        grip = self.pf.cyl(
            "Cable grip.rail", RADIUS, 0.398, parent=holder, mat="steel", bevel=0
        )
        self.gear.grips[side] = Grip(holder, grip, holder)
        self.goals[side] = wrist_goal(self.p, self.pf, side, holder)
        if upright:
            for z0, z1 in ((0.025, pos.z - 0.178), (pos.z + 0.178, 1.752)):
                self.pf.box(
                    "Front upright",
                    (0.052, 0.065, z1 - z0),
                    (pos.x, pos.y, (z0 + z1) * 0.5),
                )
            self.pf.box(
                "Post base",
                (0.102, 0.246, 0.05),
                (pos.x, pos.y, 0.026),
                mat="frame_mid",
            )
        for dz in (0.059 - pos.z, 1.695 - pos.z) if upright else (-0.184, 0.184):
            base = pos + Vector((0, 0, dz))
            self.pf.place_frame_bar(
                "Stabilizer mount", base, (mast[0], mast[1], base.z), 0.017, mat="frame"
            )
        apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
        _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
        self.brace = (side, pos, axis, c + v * 0.004 + w * (RADIUS + THICKNESS))

    def brace_post(self):
        side, pos, axis, offset = self.brace
        s = 1 if side == "L" else -1
        aim = pos - self.joint("upperarm01", side)
        turn = palm_rotation(self.rig, side, axis, aim, s)
        wrist = pos - turn @ offset
        solve(self.p, side, wrist, turn, unit(s, 0.4, -1))
        goal = self.goals[side]
        goal.location = wrist - pos
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = turn.to_quaternion()
