"""Seated overhead station, independently calibrated bars and grip widths."""

from math import cos, pi, sqrt

from assemblies import RADIUS, Grip, orient_prop
from batch_templates import unit
from cable_rig import Run, bar, d_grip
from mathutils import Vector
from props import BEND, PAD_R, PAD_Y, SLOPE, make_pro_lat_bar
from pulldown import pose_axis, seated, shoulders
from pulley_body import PulleyBody
from qa_check import signed
from rigging import SIDES, palm_rotation
from static_pose import solve_two_bone_ik
from studio import frame_camera


def long_shaft(pf):
    root = pf.empty("Close grip bar")
    pf.cyl("Spindle / center", RADIUS, 0.694, rot=(0, 90, 0), mat="grip", parent=root)
    pf.cyl("Spindle / hub", 0.024, 0.057, rot=(0, 90, 0), mat="frame_mid", parent=root)
    pf.cyl("Spindle / eye", 0.012, 0.07, (0, 0, 0.042), parent=root)
    for s in (-1, 1):
        pf.place_frame_bar(
            "Bent end", (s * 0.345, 0, 0), (s * 0.592, 0, -0.058), 0.014, "steel", root
        )
        pf.cyl(
            "Grip ring",
            0.017,
            0.01,
            (s * 0.336, 0, 0),
            (0, 90, 0),
            "accent",
            parent=root,
        )
        pf.sphere("Grip stop", 0.021, (s * 0.592, 0, -0.058), parent=root)
    return root


class Lat(PulleyBody):
    def config(self):
        self.target = self.params["target"]
        self.behind = self.target == "behind_head"
        self.chin = self.target == "chin"
        self.v = self.attach == "v_handle"
        self.pro = self.attach == "lat_bar"
        self.narrow = self.params.get("grip_width") == "narrow"
        self.under = self.grip == "supinated"
        self.maxwide = any("明显宽" in t for t in self.ex.steps)
        self.span = (
            0.222
            if self.one
            else 0.115
            if self.v
            else 0.174
            if self.narrow
            else 0.211
            if self.under
            else 0.444
            if self.behind
            else 0.383
            if self.maxwide
            else 0.305
        )
        self.slope = SLOPE if self.pro and not self.narrow else 0
        self.line_y = 0.079 if self.behind else -0.127
        self.bottom = (
            1.004
            if self.behind
            else 1.073
            if self.chin
            else 0.991
            if self.v or self.one
            else 0.932
        )
        self.top = None
        if any("1秒" in step for step in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 24, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 38)
        self.prepare()

    def prepare(self):
        self.height, self.pad_z = seated(self.p, self.body)
        if self.behind:
            self.p.pose["spine05"].rotation_quaternion.identity()
            self.p.pose["neck01"].rotation_quaternion.identity()
            pose_axis(self.p.pose["neck01"], "X", 12)

    def place(self, u):
        shoulders(self.p, u)

    def pads(self):
        pf = self.pf
        self.seat_at((0, -0.017, self.height), (0.348, 0.352))
        pf.box(
            "Thigh stop mast", (0.032, 0.036, self.pad_z), (0, PAD_Y, self.pad_z * 0.5)
        )
        pf.cyl("Knee axle", 0.013, 0.487, (0, PAD_Y, self.pad_z), (0, 90, 0))
        for side, s in SIDES:
            pad = pf.cyl(
                "Knee roller",
                PAD_R,
                0.207,
                (s * 0.133, PAD_Y, self.pad_z),
                (0, 90, 0),
                "pad",
                48,
                0.009,
            )
            self.extra_contacts["thigh." + side] = ("leg." + side, pad)
            pf.cyl(
                "Roller cap",
                0.031,
                0.008,
                (s * 0.24, PAD_Y, self.pad_z),
                (0, 90, 0),
                "frame_mid",
            )
        pf.box("Low beam", (0.066, 0.981, 0.048), (0, -0.478, 0.031))

    def construct(self):
        self.pads()
        self.rod = None
        if self.pro:
            root = long_shaft(self.pf) if self.narrow else make_pro_lat_bar(self.pf)
            self.rod = next(o for o in root.children if o.name.endswith(" / center"))
            for side, s in SIDES:
                target = self.pf.empty(
                    "Bend target." + side,
                    (s * self.span, 0, -self.slope * (self.span - BEND)),
                    parent=root,
                )
                surface = (
                    self.rod
                    if self.narrow
                    else next(
                        o for o in root.children if o.name.endswith(" / grip." + str(s))
                    )
                )
                self.gear.grips[side] = Grip(target, surface, root)
            eye = self.pf.empty("Pivot eye", (0, 0, 0.077), parent=root)
        elif self.one:
            eye = d_grip(self.gear, "L")
            self.extra_contacts["seat hand"] = ("hand.R", self.seat)
        else:
            eye = bar(self.gear, self.span, self.v)
            if self.under:
                self.rod = self.gear.grips["L"].surface
        x = self.span if self.one else 0
        run = Run(self.pf, (x, -0.796, 2.111), (0, -1, 0), "High pulley", eye)
        self.runs["L"] = run
        start = run.anchor.copy()
        run.anchor.y = self.line_y
        self.pf.box(
            "Cantilever",
            (0.137, run.anchor.y - start.y + 0.092, 0.073),
            (x, (run.anchor.y + start.y) * 0.5, 2.188),
        )
        self.pf.place_frame_bar("Overhead cable", start, run.anchor, 0.005, mat="cable")
        self.pf.cyl("End pulley", 0.056, 0.068, run.anchor, (0, 90, 0), "rubber")
        self.pf.cyl("End pin", 0.019, 0.158, run.anchor, (0, 90, 0), "steel")

    def path(self, side, s, u):
        sh = self.joint("upperarm01", side)
        off = self.slope * (self.span - BEND)
        axis = (
            unit(0, -1, 0)
            if self.one or self.v
            else unit(-s if self.under else s, 0, -self.slope)
        )
        pivot = Vector((s * self.span, self.line_y, 0))
        turn = palm_rotation(self.rig, side, axis, unit(0, 0, 1), s)
        if self.top is None:
            t = pivot - turn @ self.offsets[side]
            self.top = (
                sh.z
                + sqrt(
                    (0.987 * (self.p.upper_arm_len + self.p.lower_arm_len)) ** 2
                    - (t.x - sh.x) ** 2
                    - (t.y - sh.y) ** 2
                )
                - t.z
                + off
            )
        z = self.top + (self.bottom - self.top) * u
        y = self.line_y
        if self.v or self.one:
            y -= 0.104 * u
        elif not self.behind and not self.chin:
            y += 0.031 * max(0, (u - 0.72) / 0.28) ** 2
        center = Vector((s * self.span, y, z - off))
        pole = unit(s * (0.937 - 0.318 * u), 0.415, -0.44 - 0.656 * u)
        if self.behind:
            pole = unit(s * 0.934, 1.137, -0.541 - 0.346 * u)
        if self.under or self.narrow or self.one:
            pole = unit(s * 0.51, -0.642, -0.96)
        if self.under or self.pro and self.narrow:
            pole = unit(s * (0.393 if self.under else 0.41), -0.437, -1)
        for _ in range(8):
            wrist = center - turn @ self.offsets[side]
            elbow = solve_two_bone_ik(
                sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
            )
            aim = wrist - elbow
            if not (self.v or self.one or self.chin):
                aim = aim.lerp(unit(0, 0, 1) * self.p.lower_arm_len, 0.763 * u)
            if self.under or self.pro and self.narrow:
                aim = unit(0, 0.837 * u, 1)
            if self.behind:
                aim = unit(0, 0.337 * u, 1)
            turn = palm_rotation(self.rig, side, axis, aim, s)
        return center, axis, turn, pole

    def locate(self, u, paths):
        if self.one:
            return super().locate(u, paths)
        root = self.gear.grips["L"].carrier
        pos = (paths["L"][0] + paths["R"][0]) * 0.5
        pos.z += self.slope * (self.span - BEND)
        if self.pro:
            root.location = pos
        else:
            orient_prop(root, pos, unit(1, 0, 0), unit(0, 0, 1))
        return [root]

    def free_arm(self, u):
        self.palm(
            "R",
            Vector((-0.213, 0.096, self.height + 0.099)),
            unit(-1, 0.5, 0),
            unit(0.31, -0.476, -1),
            unit(1, 0, 0),
        )

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        if self.rod:
            if u > 0.999999 and not self.chin:
                rows = p[ids["trunk"]]
                contact["bar / upper back" if self.behind else "bar / upper chest"] = (
                    abs(1000 * float(signed(rows, self.rod).min()))
                )
            if not self.behind:
                d = 1000 * float(signed(p[ids["head"]], self.rod).min())
                pen["face safety buffer"] = max(0, 35 - d)

    def camera(self, scene):
        frame_camera(scene, (4.523, 4.478, 1.272), (0, -0.381, 1.128), 5.584, 74)


class SplitLat(Lat):
    """Left and right rockers with separate pivots and independent loading."""

    def config(self):
        self.behind = False
        self.prepare()
        self.span = 0.345
        self.plate = self.params["resistance"] == "plate_loaded"
        self.levers = {}
        self.rod = None

    def construct(self):
        from lever_resistance import Rocker, side_pivot

        self.pads()
        pf = self.pf
        top = Vector((self.span, -0.131, 1.499))
        bottom = Vector((self.span, -0.203, 0.985))
        y = -0.858
        z, theta = side_pivot(y, top, bottom)
        pf.box("Ballast rail", (1.232, 0.123, 0.062), (0, y, 0.035))
        for side, s in SIDES:
            x = s * 0.513
            pivot = (x, y, z)
            lever = Rocker(pf, pivot, (1, 0, 0), theta, "Iso arm." + side)
            self.levers[side] = lever
            root = lever.root
            pf.box("Side standard", (0.076, 0.119, z), (x, y, z / 2))
            pf.box("Side rail", (0.092, 1.199, 0.05), (x, y + 0.24, 0.034))
            pf.place_frame_bar(
                "Diagonal support", (x, y + 0.599, 0.055), (x, y, z * 0.777), 0.036
            )
            pf.cyl("Pivot", 0.067, 0.146, pivot, (0, 90, 0), mat="frame_mid")
            pf.cyl("Bearing", 0.032, 0.172, pivot, (0, 90, 0))
            arm = Vector((0, top.y - y, top.z - z))
            pf.place_frame_bar("Pull arm", (0, 0, 0), arm, 0.032, "frame", root)
            pf.cyl(
                "Knuckle", 0.039, 0.063, arm, (0, 90, 0), mat="frame_mid", parent=root
            )
            point = arm + Vector((s * self.span - x, 0, 0))
            target = pf.empty("Wide grip." + side, point, parent=root)
            handle = pf.cyl(
                "Cable grip." + side,
                RADIUS,
                0.288,
                arm + Vector((-s * 0.138, 0, 0)),
                (0, 90, 0),
                "grip",
                parent=root,
            )
            self.gear.grips[side] = Grip(target, handle, root)
            lever.track(target)
            if self.plate:
                tip = -0.597 * arm
                pf.place_frame_bar(
                    "Counterarm", (0, 0, 0), tip, 0.033, "frame_mid", root
                )
                lever.plate(tip, s)
            else:
                eye = pf.empty("Bell crank", arm * 0.539, parent=root)
                pf.sphere("Eyelet", 0.029, arm * 0.539, parent=root)
                self.runs[side] = Run(
                    pf, (x, -0.469, 1.838), (s, 0, 0), "Weight tower." + side, eye
                )
        pf.box("Top brace", (1.052, 0.107, 0.086), (0, y, z - 0.126))

    def path(self, side, s, u):
        arm = self.levers[side]
        point = arm.world(u, self.gear.grips[side].target.location)
        axis = unit(s, 0, 0)
        pole = unit(s * 0.941, 0.31, -0.394 - 0.756 * u)
        sh = self.joint("upperarm01", side)
        aim = unit(0, 0, 1)
        for _ in range(8):
            turn = palm_rotation(self.rig, side, axis, aim, s)
            wrist = point - turn @ self.offsets[side]
            elbow = solve_two_bone_ik(
                sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
            )
            aim = wrist - elbow
        return point, axis, turn, pole

    def locate(self, u, paths):
        return [arm.move(u) for arm in self.levers.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        self.stroke = u

    def sync_errors(self):
        errors = super().sync_errors()
        errors.update(
            {
                "rocker." + side: arm.error(self.stroke)
                for side, arm in self.levers.items()
            }
        )
        return errors

    def camera(self, scene):
        frame_camera(scene, (3.341, 5.676, 1.799), (0, -0.518, 0.893), 5.427, 69)
