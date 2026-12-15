"""Free weights, plyometric obstacles and towel anchors for the second series."""

from dataclasses import replace
from math import cos, radians, sin

from assemblies import RADIUS
from bar_lifts import Pull
from bar_power import ease, window
from batch_templates import UpperDumbbells, unit
from bench_box import Step
from free_jumps import Leap, arc
from freebody import FreeBody
from mathutils import Vector
from rack_frame import Rack
from rigging import SIDES
from studio import update
from upper import lean


class HighPull(Pull):
    poses = (1, 19, 38)

    def setup(self):
        super().setup()
        self.half = 0.137 if self.sumo else 0.252

    def symmetric(self, upper, fore, flare):
        return super().symmetric(upper, fore, max(0.088, flare))

    def sample(self, u):
        # Let hip and knee extension lead the high pull.
        for side, s in SIDES:
            self.p.set_clavicle(side, 0, 0)
        objects = super().sample(ease(u, 0, 0.60))
        t = ease(u, 0.45, 0.994)
        if not t:
            return objects
        start = {}
        for side, s in SIDES:
            origin = self.joint("upperarm01", side)
            reach = (self.joint("wrist", side) - origin).normalized()
            radial = self.joint("lowerarm01", side) - origin
            start[side] = (radial - reach * radial.dot(reach)).normalized()
        for side, s in SIDES:
            self.p.set_clavicle(side, 13 * t, 1 * t)
        update()
        sh = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        self.bar.location = self.bar.location.lerp(
            sh + Vector((0, -0.249, -0.026 if self.sumo else -0.129)), t
        )
        for side, s in SIDES:
            self.reach(
                side,
                self.axis(side),
                lean(-21 - 38 * t),
                start[side].lerp(unit(s, 0.16, 0.67 if self.sumo else 0.43), t),
            )
        return objects


class HangClean(UpperDumbbells):
    poses = (1, 13, 38)

    def setup(self):
        self.posture = "standing"
        self.calibrate_feet(lambda: self.place(0))

    def place(self, u):
        dip = window(u, 0, 0.251, 0.283, 0.532)
        catch = window(u, 0.58, 0.801, 0.831, 0.999)
        self.p.set_pelvis(
            (
                0,
                0.015 + 0.213 * dip + 0.087 * catch,
                0.862 - 0.146 * dip - 0.117 * catch,
            ),
            pitch_deg=42 * dip + 11 * catch,
        )
        self.p.set_spine(head_pitch_deg=-13 * dip)
        self.put_legs(self.ankles)
        for side, s in SIDES:
            self.p.set_clavicle(
                side, 12 * window(u, 0.405, 0.529, 0.55, 0.727), 3 * catch
            )

    def arm_path(self, side, s, u):
        lead = ease(u, 0.205, 0.46)
        flip = ease(u, 0.353, 0.768)
        receive = ease(u, 0.707, 0.976)
        arm = unit(0.43 * s, -0.085, -1).lerp(unit(0.94 * s, -0.36, -0.17), lead)
        arm = arm.lerp(unit(0.85 * s, -0.63, -0.25), flip).lerp(
            unit(0.35 * s, -0.76, -0.78), receive
        )
        fore = unit(0.04 * s, -0.119, -1).lerp(unit(-0.45 * s, -0.465, -0.70), lead)
        fore = (
            fore.normalized()
            .slerp(unit(-0.413 * s, -0.49, 0.60), flip)
            .lerp(unit(-0.09 * s, -0.043, 1), receive)
        )
        return arm.normalized(), fore.normalized()


class Jump(FreeBody):
    balanced = "circuit"

    def setup(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.foot_floor = dict.fromkeys(self.fixed, None)
        self.depth = self.params["action"] == "depth"
        if self.depth:
            self.h = 0.309
            Step.platform(self, 0.394, 0.493)
            self.poses = (1, 27, 39)
        else:
            for y in (-0.239, 0.239):
                self.pf.box(
                    "Hurdle foot", (0.165, 0.04, 0.025), (0, y, 0.0125), mat="pad"
                )
                self.pf.cyl("Upright", 0.013, 0.145, (0, y, 0.085), mat="frame_mid")
            self.pf.cyl(
                "Crossbar", 0.014, 0.516, (0, 0, 0.157), (90, 0, 0), mat="accent"
            )
            self.poses = (1, 23, 45)

    def place(self, u):
        if self.depth:
            off = ease(u, 0.03, 0.25)
            ret = ease(u, 0.676, 0.958)
            drop = min(1, max(0, (u - 0.192) / 0.088))
            air = arc(u, 0.342, 0.522)
            rebound = window(u, 0.245, 0.303, 0.313, 0.353)
            land = window(u, 0.49, 0.569, 0.59, 0.724)
            board = window(u, 0.672, 0.79, 0.82, 0.923)
            dip = 0.06 + 0.89 * rebound + 0.78 * land + 0.23 * board
            z = (
                self.h * (1 - drop * drop + ease(u, 0.742, 0.91))
                + 0.317 * air
                - 0.082 * arc(u, 0.123, 0.284)
            )
            y = 0.358 - 0.605 * ease(u, 0.077, 0.279) + 0.605 * ret
            self.p.set_pelvis(
                (0, y + 0.043 + 0.121 * dip, 0.851 + z - 0.191 * dip),
                pitch_deg=3 + 32 * dip,
            )
            self.p.set_spine(head_pitch_deg=-8 * dip)
            a = {}
            tilt = {}
            for side, s in SIDES:
                step = ease(u, 0.026, 0.194) if s > 0 else ease(u, 0.15, 0.279)
                back = ease(u, 0.698, 0.816) if s < 0 else ease(u, 0.828, 0.96)
                fall = min(
                    1,
                    max(
                        0,
                        (u - (0.158 if s > 0 else 0.208)) / (0.122 if s > 0 else 0.072),
                    ),
                )
                lift = ease(u, 0.64, 0.752) if s < 0 else ease(u, 0.771, 0.899)
                h = (
                    self.h * (1 - fall**2 + lift)
                    + 0.068 * arc(u, 0.04, 0.172) * max(s, 0)
                    + 0.349 * air
                )
                h += (
                    0.089 * arc(u, 0.647, 0.821)
                    if s < 0
                    else 0.111 * arc(u, 0.779, 0.964)
                )
                a[side] = Vector(
                    (s * 0.151, 0.358 - 0.605 * step + 0.605 * back, 0.067 + h)
                )
                tilt[side] = 18 * air
            self.feet(a, tilt)
            self.angle = (
                8
                + 36 * off
                - 51 * window(u, 0.187, 0.292, 0.302, 0.392)
                + 72 * window(u, 0.31, 0.427, 0.467, 0.577)
                - 41 * land
                - 36 * ret
            )
        else:
            t = u * 2 % 1
            sign = 1 if u < 0.5 else -1
            jump = arc(t, 0.204, 0.777)
            dip = (
                0.22
                + 0.67 * window(t, 0, 0.129, 0.143, 0.24)
                + 0.67 * window(t, 0.72, 0.83, 0.851, 1)
            )
            x = sign * (-0.392 + 0.784 * ease(t, 0.157, 0.833))
            self.p.set_pelvis(
                (x, 0.034 + 0.134 * dip, 0.856 - 0.21 * dip + 0.269 * jump),
                pitch_deg=8 + 26 * dip,
                roll_deg=sign * 7 * jump,
            )
            self.p.set_spine(head_pitch_deg=-9 * dip)
            self.feet(
                {
                    k: Vector((x + s * 0.116, -0.034, 0.067 + 0.349 * jump))
                    for k, s in SIDES
                },
                dict.fromkeys(self.fixed, 17 * jump),
            )
            self.angle = 21 - 54 * dip + 62 * jump

    def arms(self, u):
        for side, s in SIDES:
            Leap.swing(self, side, s, self.angle, 0.282, 0.456)


class Towel(Rack):
    def configure(self):
        self.row = self.params["action"] == "row"
        pf = self.pf
        self.poses = (1, 19, 38)
        if self.row:
            self.fixed = dict.fromkeys(self.fixed, True)
            self.foot_floor = dict.fromkeys(self.fixed, 0.0)
            for s in (-1, 1):
                pf.box(
                    "Door jamb",
                    (0.079, 0.078, 2.077),
                    (s * 0.514, -0.472, 1.04),
                    mat="frame_mid",
                )
            pf.box("Lintel", (1.109, 0.079, 0.083), (0, -0.472, 2.077))
            self.straps = {}
            for side, s in SIDES:
                o = pf.cyl("Twisted towel", RADIUS, 0.27, (0, 0, 0), mat="accent")
                o.rotation_mode = "QUATERNION"
                self.straps[side] = o
                self.anchor(
                    side,
                    (s * 0.234, -0.2, 1.26),
                    o,
                    unit(0, 0.37, -1),
                    unit(0, -1, 0.1),
                )
        else:
            self.height = 2.326
            self.gap = 0.634
            self.frame(0.344)
            pf.cyl(
                "Chin bar", 0.019, 1.26, (0, 0, self.height), (0, 90, 0), mat="steel"
            )
            for side, s in SIDES:
                x = s * 0.239
                pf.box(
                    "Fold",
                    (0.084, 0.072, 0.028),
                    (x, 0, self.height + 0.024),
                    mat="accent",
                )
                for y in (-0.027, 0.027):
                    pf.box(
                        "Drape",
                        (0.082, 0.018, 0.117),
                        (x, y, self.height - 0.057),
                        mat="accent",
                    )
                grip = pf.cyl(
                    "Twisted towel",
                    RADIUS,
                    0.302,
                    (x, 0, self.height - 0.258),
                    mat="accent",
                )
                pf.box(
                    "Hem",
                    (0.073, 0.022, 0.082),
                    (x, 0, self.height - 0.427),
                    mat="accent",
                )
                pf.box(
                    "Stripe",
                    (0.074, 0.023, 0.012),
                    (x, 0, self.height - 0.448),
                    mat="steel",
                )
                self.anchor(
                    side,
                    (x, 0, self.height - 0.218),
                    grip,
                    unit(0, 0, -1),
                    unit(0, -1, 0.29),
                )

    def place(self, u):
        if self.row:
            a = radians(31 - 22 * u)
            self.p.set_pelvis(
                (0, -0.004 + 0.78 * sin(a), 0.072 + 0.781 * cos(a)),
                pitch_deg=-31 + 22 * u,
            )
            self.p.set_spine()
            self.feet(self.ankles, {})
            for side, s in SIDES:
                self.p.set_clavicle(side, 1, 7 - 14 * u)
            update()
            for side, s in SIDES:
                sh = self.joint("upperarm01", side)
                pos = sh + Vector((s * 0.047, -0.507 + 0.284 * u, 0.106 - 0.123 * u))
                top = Vector((s * 0.132, -0.472, 2.101))
                direction = (pos - top).normalized()
                o = self.straps[side]
                o.rotation_quaternion = direction.to_track_quat("Z", "Y")
                o.scale.z = ((top - pos).length + 0.144) / 0.27
                o.location = (top + pos + direction * 0.144) * 0.5
                _, _, offset, _ = self.handles[side]
                from rigging import palm_rotation

                turn = palm_rotation(self.rig, side, direction, unit(0, -1, 0.14), s)
                self.handles[side] = pos, direction, offset, turn
                self.gear.grips[side].target.location = pos
        else:
            self.trunk(1, 12 - 4 * u, 1)
            self.align(0, 0.076, self.height_for(0, 0.076, reach=0.479 - 0.016 * u))
            self.legs(3, 41 * u, 0.11, 15 + 7 * u)

    def arms(self, u):
        for side, s in SIDES:
            self.reach(side, unit(0.5 * s, 0.48, -1))

    def sample(self, u):
        objects = super().sample(u)
        if self.row:
            objects.extend(self.straps.values())
            objects.extend(g.target for g in self.gear.grips.values())
        return objects


def create(scene, pose, body, ex, design):
    action = design["rig"]
    if action == "hang_clean":
        return HangClean(scene, pose, body, replace(ex, asset_group="dumbbells"))
    ex.params["action"] = action
    cls = {
        "high_pull": HighPull,
        "depth": Jump,
        "lateral": Jump,
        "row": Towel,
        "hang": Towel,
    }[action]
    return cls(scene, pose, body, ex)
