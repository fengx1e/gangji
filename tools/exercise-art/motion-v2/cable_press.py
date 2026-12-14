"""Free-moving handles flanking a fitted incline or flat bench."""

from math import cos, radians, sin

from batch_templates import UpperDumbbells, unit
from mathutils import Vector
from pulley_body import PulleyBody
from rigging import SIDES
from studio import frame_camera


class Lying(PulleyBody):
    back_panel = UpperDumbbells.back_panel
    trunk_geometry = UpperDumbbells.trunk_geometry
    calibrate_feet = UpperDumbbells.calibrate_feet
    put_legs = UpperDumbbells.put_legs
    place = UpperDumbbells.place

    def config(self):
        self.action = self.ex.motion
        self.fly = self.action == "夹胸/飞鸟"
        self.support = "bench_back"
        self.posture = "supine"
        self.floor_back = False
        self.angle = (self.params.get("bench_angle_deg") or 0) - 90
        self.base_xyz = (0, 0.04, 0.559)
        self.ankles = {side: Vector((s * 0.175, -0.46, 0.067)) for side, s in SIDES}
        UpperDumbbells.lie(self, 0.425)

    def outlet(self, side):
        s = 1 if side == "L" else -1
        return (s * 0.958, 0.687, 0.142), (s, 0, 0)

    def path(self, side, s, u):
        if self.fly:
            a = radians(1 + 91 * u)
            b = a + 0.372
            return self.segments(
                side,
                s,
                unit(s * cos(a), -0.235, sin(a)),
                unit(s * cos(b), -0.038, sin(b)),
                unit(0, -1, 0),
            )
        a = unit(s * 0.84, -0.49, -0.20).lerp(unit(s * 0.096, -0.123, 0.955), u)
        b = unit(-s * (0.11 + 0.186 * u), 0.03, 1)
        return self.segments(side, s, a, b, unit(s, -0.376, 0.12))

    def camera(self, scene):
        frame_camera(scene, (2.84, -5.54, 3.114), (0, 0.301, 0.829), 6.254, 67)


class Front(PulleyBody):
    back_panel = UpperDumbbells.back_panel
    trunk_geometry = UpperDumbbells.trunk_geometry

    def config(self):
        from math import pi

        self.seated = self.params["body_setup"] == "seated"
        self.fly = self.ex.motion == "夹胸/飞鸟"
        self.zone = self.params["pulley_position"]
        if self.seated:
            self.posture = "seated"
            self.angle = self.params["bench_angle_deg"] - 90
            self.ankles = {side: Vector((s * 0.18, -0.381, 0.067)) for side, s in SIDES}
        elif not (self.one and self.fly):
            self.ankles["L"].y = 0.131
            self.ankles["R"].y = -0.318
        if any("1秒" in step for step in self.ex.steps):
            self.balanced = tuple(
                0.5 - 0.5 * cos(pi * max(0, min((f - 1) / 24, 1, (89 - f) / 34)))
                for f in range(1, 91)
            )
            self.poses = (1, 13, 38)

    def place(self, u):
        if self.seated:
            self.p.set_pelvis((0, 0.10, 0.535), pitch_deg=self.angle)
        elif self.one and self.fly:
            self.p.set_pelvis((0, 0.02, 0.856))
        else:
            self.p.set_pelvis((0, 0.012, 0.811), pitch_deg=11)
        self.feet(self.ankles, {})
        for side, _ in self.hands:
            self.p.set_clavicle(side, 0, -3 + 12 * u)
        from studio import update

        update()

    def construct(self):
        if self.seated:
            q = self.trunk_geometry()
            self.seat_at((0, 0.093, float(q[:, 2].min()) - 0.0004), (0.37, 0.31))
            self.back_panel(q)
        super().construct()

    def locate(self, u, paths):
        if self.one or self.fly or self.seated:
            return super().locate(u, paths)
        from assemblies import orient_prop

        objs = []
        for side, (center, axis, _, _) in paths.items():
            obj = self.gear.grips[side].carrier
            orient_prop(obj, center, axis, unit(0, 0.61, 1.091))
            objs.append(obj)
        return objs

    def outlet(self, side):
        s = 1 if side == "L" else -1
        z = {"low": 0.139, "high": 1.803, "chest": 1.143}[self.zone]
        if self.one and self.fly:
            return (1.08, 0.134, z), (1, 0, 0)
        if self.seated:
            return (s * 0.836, 0.682, z), (s, 0, 0)
        if not self.fly and not self.one:
            return (s * 1.012, 0.558, 1.205), (s, 0, 0)
        return (
            s * (1.142 if self.fly else 1.018),
            0.106 if self.fly else 0.381,
            1.385 if self.zone == "chest" else z,
        ), (s, 0, 0)

    def path(self, side, s, u):
        if self.fly:
            high = self.zone == "high"
            low = self.zone == "low"
            tilt = radians(
                (-56 if low else 19 if high else -4) * (1 - u)
                + (-46 if high else -8 if low else -4) * u
            )
            a = radians(
                (-4 if not self.one else 3)
                + (96 if self.one else 97 if self.grip == "pronated" else 101) * u
            )
            b = a + (0.406 - 0.143 * u if low else 0.251)

            def arc(t):
                return unit(
                    s * cos(t),
                    -sin(t) * cos(tilt),
                    sin(tilt) * max(0.87 if low else 0.498, sin(t)),
                )

            axis = (
                unit(s * sin(b), cos(b), -0.432)
                if self.grip == "pronated"
                else unit(0, -sin(tilt), -cos(tilt))
            )
            return self.segments(side, s, arc(a), arc(b), axis)
        from static_pose import solve_two_bone_ik

        sh = self.joint("upperarm01", side)
        start = Vector((s * 0.085, -0.118, -0.053))
        if not self.one and not self.seated:
            start = Vector((s * 0.082, -0.122, -0.074))
        end = (
            unit(
                -s * (0.093 if self.one else 0.209),
                -1,
                -0.583 if self.seated else -0.082,
            )
            * 0.479
        )
        wrist = sh + start.lerp(end, u)
        pole = (
            unit(s, 0.294, -0.528)
            if self.one or self.seated
            else unit(s, 0.415, -0.303)
        )
        elbow = solve_two_bone_ik(
            sh, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole
        )
        axis = (
            unit(s, -0.249, -0.425)
            if self.seated
            else unit(
                s, 0.033 if self.one else -0.108, 0.057 if not self.one else -0.549
            )
        )
        return self.hand_pose(side, s, wrist, pole, (wrist - elbow).normalized(), axis)

    def camera(self, scene):
        if self.one and not self.fly:
            return frame_camera(
                scene, (4.55, -4.41, 1.58), (0.433, 0.066, 0.916), 4.773, 68
            )
        if not self.fly:
            return frame_camera(
                scene, (4.206, -4.756, 1.96), (0, 0.132, 0.908), 6.018, 67
            )
        if self.one:
            return frame_camera(
                scene, (0.56, -5.879, 2.19), (0.5, 0.167, 0.89), 4.878, 69
            )
        frame_camera(
            scene,
            (2.358, -5.41, 2.176),
            (0, 0.15, 0.923),
            6.828 if self.fly else 6.012,
            68,
        )
