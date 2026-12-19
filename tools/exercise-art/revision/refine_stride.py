"""Foot contacts, punches, and conditioning rope motion."""

from math import cos, pi, radians, sin, sqrt
from series_locomotion import (
    AlternatingRopes,
    Footwork,
    Ground,
    Walk,
    SIDES,
    Vector,
    Z,
    bell_curve,
    bent_leg,
    ease,
    line,
    rot,
    unit,
    window,
)
from studio import update


def install(ex, recipe, design):
    action = design["rig"]
    if action == "wave":
        waves()
    elif action == "footwork":
        punches()
    elif action == "climber":
        Ground.place = climber
        design["poses"] = [1, 12, 34]
    elif action == "plyo":
        from refine_floor import push_sample

        place = Ground.place

        def launch(self, u):
            amount = 0.051 * bell_curve(((self.cycles * u) % 1 - 0.528) / 0.271)
            self.hand_z += amount
            try:
                place(self, u)
            finally:
                self.hand_z -= amount
            self.lift += amount
            if amount:
                torso = self.p.bones["upperarm01.L"].head_local - self.p.bones["upperleg01.L"].head_local
                torso.x = 0
                target = self.base + sqrt(
                    (torso.length + 0.80) ** 2 - (self.hand_z + 0.478 - self.toe_z) ** 2
                )
                delta = target - self.ankle_targets["L"].y
                self.rig.location.y += delta
                update()
                for ankle in self.ankle_targets.values():
                    ankle.y += delta

        Ground.place, Ground.sample_metrics = launch, push_sample
    elif action == "toes":
        walk()
        design["poses"] = [9, 40, 63]


def climber(self, u):
    self.trunk((0, -0.016, 0.503), 81, head=-13)
    self.lift = 0
    self.ankle_targets = {}
    for k, s in SIDES:
        phase = (u * 2 + (0 if s > 0 else 0.5)) % 1
        drive = window(phase, 0.003, 0.218, 0.274, 0.497)
        angle = radians(22.3 + 95 * drive)
        hip = self.joint("upperleg01", k)
        knee = hip + self.p.upper_leg_len * unit(0.107 * s, cos(angle), -sin(angle))
        dz = self.toe_z + 0.085 * sin(pi * drive) + 0.017 * drive - knee.z
        ankle = knee + Vector((0.011 * s, sqrt(self.p.lower_leg_len**2 - 0.011**2 - dz**2), dz))
        ankle = hip + (ankle - hip).normalized() * min(0.809, (ankle - hip).length)
        self.ankle_targets[k] = ankle
        bent_leg(self.p, k, ankle, knee - hip, 72 + 14 * drive, 0.037)


def walk():
    from gait import lower_to_reach
    from free_squats import rise

    def place(self, u):
        angle = 180 * ease(u, 0.323, 0.517) + 180 * ease(u, 0.806, 1.0)
        self.yaw_matrix = rot(angle, "Z")
        direction = window(u, 0.01, 0.071, 0.289, 0.401) - window(u, 0.514, 0.571, 0.782, 0.89)
        tilt = (26 if direction >= 0 else 19) * direction
        level = 0.067 + (rise(tilt) if tilt > 0 else 0.045 * sin(radians(-tilt)))
        phase = u * 3
        self.trunk((0.018 * sin(2 * pi * phase), 0.011, level + 0.776), 3, twist=-5 * cos(2 * pi * phase))
        feet, tilts = {}, {}
        for k, s in SIDES:
            q = (phase + (0.5 if s < 0 else 0)) % 1
            lift = sin(pi * max(0, 2 * q - 1))
            y = (0.141 + 0.181 * abs(direction)) * (2 * q - 0.5 - 2 * ease(q, 0.5, 0.994)) - 0.046
            feet[k] = Vector((s * 0.089, y, level + 0.067 * lift))
            tilts[k] = tilt + 9 * lift
        lower_to_reach(self, feet)
        self.feet(feet, tilts, 0.061, 0.024)
        self.rig.matrix_world = self.yaw_matrix.to_4x4() @ self.rig.matrix_world
        self.ankle_targets = {k: self.yaw_matrix @ f for k, f in feet.items()}
        update()

    from gait import swing

    Walk.place, Walk.swing = place, swing


def punches():
    from gait import lower_to_reach

    def place(self, u):
        self.pulses = (
            window(u, 0.004, 0.143, 0.158, 0.28) + window(u, 0.478, 0.594, 0.616, 0.759),
            window(u, 0.229, 0.349, 0.367, 0.512) + window(u, 0.724, 0.846, 0.859, 0.999),
        )
        step = [
            Vector(x)
            for x in [(0, 0, 0), (0.082, -0.175, 0), (0.206, -0.107, 0), (0.096, 0.071, 0), (0, 0, 0)]
        ]
        feet = {}
        for k, s in SIDES:
            seg = u * 4
            idx = min(3, int(seg))
            second = (s < 0) == (idx in (0, 1))
            phase = ease(seg - idx, 0.5 if second else 0, 1 if second else 0.5)
            feet[k] = Vector((0.156 * s, -0.138 * s - 0.05, 0.067 + 0.064 * bell_curve(phase))) + step[
                idx
            ].lerp(step[idx + 1], phase)
        mid = (feet["L"] + feet["R"]) * 0.5
        self.trunk(
            (mid.x, mid.y + 0.077, 0.803 + 0.012 * cos(8 * pi * u)),
            8,
            yaw=-11,
            twist=30 * (self.pulses[1] - self.pulses[0]),
            head=4,
        )
        lower_to_reach(self, feet)
        self.feet(feet, {}, 0.182, 0.231)

    def arms(self, u):
        for (k, s), v in zip(SIDES, self.pulses):
            hook = window(u, 0.44, 0.534, 0.693, 0.764) if s > 0 else 0
            sh = self.joint("upperarm01", k)
            start = self.joint("head") + Vector((s * 0.165, -0.267, -0.088))
            travel = unit(-s * (0.084 + 0.692 * hook), -1, 0.157)
            wrist = start.lerp(sh + travel * (0.469 - 0.131 * hook), v)
            pole = unit((0.568 + 0.997 * hook) * s, 0.047, -1 + 0.91 * hook)
            self.brace(
                k,
                wrist,
                pole,
                unit(-s * (0.22 + 0.511 * hook), -0.551 - 0.52 * v, 0.816 - 0.795 * v),
                unit(-s * (1 - 0.717 * v), -0.078, -v),
            )

    Footwork.place, Footwork.arms = place, arms


def waves():
    def place(self, u):
        self.squat(0.496 + 0.036 * cos(16 * pi * u), tilt=52)

    def arms(self, u):
        for k, s in SIDES:
            w = s * cos(8 * pi * u)
            hand, axis = self.fk(
                k,
                s,
                rot(-36 - 42 * w) @ (-Z) + Vector((s * 0.376, 0, 0)),
                rot(-67 - 41 * w) @ (-Z) + Vector((0.133 * s, 0, 0)),
                axis=unit(s * 0.062, -1, 0.145 + 0.283 * w),
            )
            grip = self.gear.grips[k].surface
            grip.location = hand
            grip.rotation_mode = "QUATERNION"
            grip.rotation_quaternion = Z.rotation_difference(axis)
            p = start = hand + 0.071 * axis
            anchor = Vector((s * 0.083, -2.06, 0.093))
            for i, section in enumerate(self.ties[k], 1):
                t = i / len(self.ties[k])
                end = start.lerp(anchor, t)
                wave = s * cos(8 * pi * u - 11 * t)
                end.z = max(0.031, end.z + 0.286 * (wave - w) * (1 - t) - 0.167 * sin(pi * t))
                line(section, p, end)
                section.scale.z += 0.007
                p = end

    AlternatingRopes.place, AlternatingRopes.arms = place, arms
