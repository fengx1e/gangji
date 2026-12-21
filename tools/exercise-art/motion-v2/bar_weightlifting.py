"""Olympic lifts with one clock and explicit turnover, catch and recovery phases."""

from math import cos, pi, radians, sin

from bar_legs import ShoulderLoad, humerus
from bar_lifts import Pull
from bar_power import ease, shoulder_press, window
from batch_templates import bent_leg, unit
from mathutils import Matrix, Vector
from qa_check import signed
from rigging import SIDES, palm_rotation
from studio import frame_camera
from upper import lean


class Lift(ShoulderLoad):
    balanced = "circuit"
    posture = Pull.posture

    def place(self, depth):
        Pull.place(self, depth)
        if not hasattr(self, "bar"):
            self.legs()

    legs = Pull.legs
    correction_times = tuple(i / 32 for i in range(1, 32))

    def setup(self):
        super().setup()
        if self.shrug:
            for side, s in SIDES:
                c = self.p.pose["foot." + side].constraints.new("COPY_ROTATION")
                c.target = self.foot_anchors[side]
                c.owner_space = c.target_space = "WORLD"

    def leg_setup(self):
        self.phase = v = self.params.get("phase_variant")
        self.start = self.params["start_height"]
        self.only = self.ex.motion == "举重提拉"
        if v == "clean_and_jerk":
            self.correction_times = tuple(i / 84 for i in range(1, 84))
        self.snatch = self.ex.motion == "抓举" or self.only
        self.shrug = self.only and self.start == "floor"
        self.double = v in ("clean_and_press", "clean_and_jerk")
        self.retime_sequence = self.double
        if self.double:
            self.correction_times = (
                *self.correction_times,
                0.356,
                0.366,
                0.372,
                0.381,
                0.816,
                0.827,
                0.838,
                0.849,
                0.855,
                0.86,
                0.867,
                0.878,
                0.889,
                0.902,
            )
        self.athletic = any("不下蹲潜接" in x for x in self.ex.steps)
        self.sumo = self.rack = self.hack = self.rdl = self.hex = False
        self.load = "overhead" if self.snatch else "front_rack"
        self.half = 0.425 if self.snatch else 0.399
        self.rack_offset = 0.003 if self.phase == "clean" else 0
        self.deep = self.phase in ("clean", "snatch")
        self.radius = 0.225
        self.lift = 0
        self.tall = 0.866
        self.poses = (
            (1, 23, 58)
            if self.phase == "clean_and_jerk"
            else (1, 24, 49)
            if self.double
            else (1, 17, 47)
            if self.only and not self.shrug
            else (1, 25, 40)
            if self.only
            else (1, 39, 54)
        )
        self.ankles = {s: Vector((d * self.width, 0, 0.067)) for s, d in SIDES}
        self.ft = {}
        if self.shrug:
            self.fixed = dict.fromkeys(self.fixed, False)
            self.direction = "walking"

    def correct_fold(self, body, pose, u, delta):
        if self.snatch:
            return
        turn = self.phases(u)[1]
        if turn < 0.24:
            return
        start = delta.copy()
        self.turnover_weight = window(turn, 0.37, 0.57, 0.914, 0.991)
        super().correct_fold(body, pose, u, delta)
        delta += (delta - start) * (
            0.38 + 0.12 * self.turnover_weight + (0.39 if self.double else 0)
        )

    def symmetric(self, upper, fore, flare):
        if not self.snatch:
            shift = Matrix.Rotation(radians(-4.9), 3, "X")
            return super().symmetric(shift @ upper, shift @ fore, flare)
        return super().symmetric(upper, fore, flare)

    def phases(self, t):
        # Depth of the initial pull, arm turnover, catch, final drive and rise.
        if self.only:
            if self.shrug:
                return (
                    1 - window(t, 0, 0.385, 0.628, 0.99),
                    0,
                    0,
                    0,
                    window(t, 0.301, 0.443, 0.575, 0.671),
                )
            return (
                window(t, 0, 0.176, 0.191, 0.355),
                window(t, 0.335, 0.507, 0.561, 0.962),
                0,
                0,
                0,
            )
        if self.double:
            if self.phase == "clean_and_jerk":
                # Separate the recovery from the preparation for the jerk.
                # Remain locked overhead through the entire second recovery.
                drive = window(t, 0.384, 0.553, 0.661, 0.817)
                dip = window(t, 0.336, 0.38, 0.38, 0.447)
                jerk = window(t, 0.451, 0.552, 0.576, 0.627)
                return (
                    1 - window(t, 0, 0.132, 0.927, 0.998),
                    window(t, 0.072, 0.304, 0.822, 0.985),
                    0.66 * window(t, 0.155, 0.25, 0.261, 0.309)
                    + 0.27 * dip
                    + 0.49 * jerk,
                    drive,
                    0,
                )
            drive = window(t, 0.312, 0.528, 0.55, 0.784)
            return (
                1 - window(t, 0, 0.132, 0.905, 0.996),
                window(t, 0.072, 0.304, 0.789, 0.978),
                0.59 * window(t, 0.155, 0.247, 0.26, 0.305),
                drive,
                0,
            )
        amount = {"hang": 0.374, "below_knee": 0.712, "floor": 1.0}[self.start]
        reach = amount * (1 - window(t, 0, 0.248, 0.799, 0.991))
        if self.start == "hang" and self.phase in ("clean", "snatch"):
            reach = 0.374 * window(t, 0, 0.134, 0.134, 0.265)
        catch = (
            0 if self.athletic else 1 if self.phase in ("snatch", "clean") else 0.443
        )
        return (
            reach,
            window(t, 0.158, 0.429, 0.604, 0.877),
            catch * window(t, 0.265, 0.425, 0.449, 0.585),
            0,
            0,
        )

    def transfer(self, side, s, finger, angle):
        # Use an orthonormal bend plane. A linear pole interpolation across
        # the reach vector would flip the elbow through the shoulder.
        wrist = (
            self.bar.location
            + Vector((s * self.half, 0, 0))
            - palm_rotation(self.rig, side, self.axis(side), finger, s)
            @ self.offsets[side]
        )
        ray = (wrist - self.joint("upperarm01", side)).normalized()
        outward = Vector((-s * ray.y, s * ray.x, 0)).normalized()
        tangent = ray.cross(outward) * s
        a = radians(angle)
        self.reach(side, self.axis(side), finger, outward * cos(a) + tangent * sin(a))

    def sample(self, u):
        depth, turn, catch, press, shrug = self.phases(u)
        self.tall = 0.866
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=0, forward_deg=0)
        if self.only and not self.shrug:
            # A hanging high pull uses a short hinge, not the flexed-knee
            # first pull from the floor. Keep shaft and thighs close.
            self.p.set_pelvis(
                (0, 0.027 + 0.198 * depth, 0.866 - 0.049 * depth**1.45),
                pitch_deg=31.5 * depth,
            )
            self.p.set_spine(head_pitch_deg=-13.5 * depth)
            self.legs()
            tilt = -13.55 + depth * (21.39 + depth * (-13.49 + 2.93 * depth))
            self.symmetric(
                lean(tilt + 4), lean(tilt - 4), (self.half - 0.206) / 0.495 + 0.149
            )
            items = [self.bar, *self.goals.values()]
        else:
            items = Pull.sample(self, 1 - depth)
        if shrug > 0:
            lift = 26 * shrug
            self.p.set_pelvis(
                (0, 0.027 - 0.059 * shrug, 0.866 + 0.069 * shrug), pitch_deg=0
            )
            for side, s in SIDES:
                self.p.set_clavicle(side, lift_deg=16 * shrug, forward_deg=-4 * shrug)
                self.ankles[side] = Vector(
                    (s * self.width, -0.067 * sin(radians(lift)), 0.067 + 0.069 * shrug)
                )
                bent_leg(self.p, side, self.ankles[side], unit(0.16 * s, -1, 0), lift)
            self.symmetric(lean(-13), lean(-21), (self.half - 0.206) / 0.495 + 0.149)
        if self.shrug:
            if not shrug:
                for a in self.ankles.values():
                    a.y = 0
                    a.z = 0.067
                self.legs()
            for side, s in SIDES:
                anchor = self.foot_anchors[side]
                anchor.location = self.ankles[side]
                yaw = Matrix.Rotation(0.1 * s, 3, "Z")
                anchor.rotation_quaternion = (
                    yaw
                    @ Matrix.Rotation(radians(26 * shrug), 3, "X")
                    @ self.p.bones["foot." + side].matrix_local.to_3x3()
                ).to_quaternion()
                items.append(anchor)
            return items
        if not turn and not press:
            return items

        origin = self.bar.location.copy()
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        low = origin - sh
        start = self.joint("lowerarm01") - self.joint("upperarm01")
        ray = (self.joint("wrist") - self.joint("upperarm01")).normalized()
        pole0 = (start - ray * start.dot(ray)).normalized()
        if catch or not depth:
            pitch = 12 * catch if self.snatch else 15 * catch
            self.p.set_pelvis(
                (
                    0,
                    0.027 + (0.201 if self.deep else 0.17) * catch,
                    0.866 + 0.008 * press - (0.465 if self.deep else 0.383) * catch,
                ),
                pitch_deg=pitch,
            )
            self.p.set_spine(
                head_pitch_deg=-7 * sin(pi * turn)
                - 7
                - 8 * window(press, 0, 0.15, 0.5, 0.95)
                if not self.snatch
                else -7 * sin(pi * turn)
            )
            self.legs()
        for side, s in SIDES:
            self.p.set_clavicle(side, lift_deg=11 * sin(pi * turn), forward_deg=0)
        if press > 0:
            return shoulder_press(self, press)
        if turn > 0.999999 and not self.snatch:
            return ShoulderLoad.rack(self, 0)
        if self.only:
            target = Vector((0, -0.182, -0.078))
            angle = -21 - 47 * turn
            pole1 = unit(0.96, -0.13, 1.11)
        elif self.snatch:
            target = Vector((0, -0.012, 0.499))
            angle = -21 - 159 * turn
            pole1 = unit(1.24, -0.061, -0.71)
        else:
            target = self.rig.matrix_world.to_3x3().normalized() @ Vector(
                (0, -0.082, 0.078 + self.rack_offset)
            )
            angle = -21 - 81.845 * turn
            pole1 = unit(1.77, -1, 0.32)
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        d = low.lerp(target, turn)
        d.y -= (
            0.121 if self.snatch and not self.only else 0.061 if self.only else 0.057
        ) * sin(pi * turn)
        if self.snatch and not self.only:
            d.y -= 0.093 * window(turn, 0.45, 0.76, 0.79, 1)
        self.bar.location = sh + d
        for side, s in SIDES:
            pole = pole0.lerp(pole1, turn)
            pole.x *= s
            pole.z += 0.87 * sin(pi * turn)
            if self.only:
                self.reach(side, self.axis(side), lean(angle), pole)
            elif self.snatch:
                self.transfer(side, s, lean(angle), 27 - 121 * ease(turn, 0.255, 0.988))
            else:
                base = self.rig.matrix_world.to_3x3().normalized()
                f = lean(angle).lerp(base @ lean(angle), turn)
                self.transfer(side, s, f, 26 - 180 * turn**1.53)
            if not self.snatch:
                humerus(self.p, side, (43 * turn**4) * s)
        return items

    def measure(self, u, p, ids, patches, pen, contact):
        if self.only and not self.shrug and self.phases(u)[0] > 0.995:
            hip = self.joint("upperleg01")
            knee = self.joint("lowerleg01")
            mid = (hip.z + knee.z) / 2
            contact["bar / mid thigh height"] = 1000 * abs(self.bar.location.z - mid)
            for side, _ in SIDES:
                d = min(
                    float(signed(p[ids["leg." + side]], o).min())
                    for o in self.bar.children
                    if o.name.startswith("Bar shaft")
                )
                contact["shaft / thigh." + side] = 1000 * abs(d)
        if self.start == "floor" and not u:
            contact["plates / floor"] = abs(self.bar.location.z - self.radius) * 1000
        d = min(
            float(signed(p[ids["head"]], o).min())
            for o in self.bar.children
            if o.name.startswith("Bar shaft")
        )
        if d < 0.014:
            pen["face clearance"] = 1000 * (0.019 - d)

    def camera(self, scene):
        high = self.double or self.snatch and not self.only
        frame_camera(
            scene,
            (4.14, -3.26, 1.27),
            (0, -0.045, 1.03 if high else 0.855),
            4.956 if high else 4.226,
            66,
        )
