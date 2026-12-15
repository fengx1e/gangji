"""Two-hand kneeling rollout. The wheel rolls on bearings around the gripped axle."""

from math import acos, atan2, degrees, pi, remainder, sqrt

from assemblies import RADIUS, THICKNESS, Grip
from batch_templates import bent_leg, unit
from freebody import rot
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Quaternion, Vector
from rear_frame import Station, X, Z
from rigging import SIDES, palm_rotation, solve, wrist_goal
from studio import update


class Wheel(Station):
    def init(self):
        self.eye = (5.11, -2.54, 0.84)
        self.focus = (0, -0.298, 0.365)
        self.radius = 0.107
        self.half = 0.149
        self.pad = 0.042
        self.h = self.pad + 0.057
        self.z = self.pad + 0.046
        self.offsets = {}
        for side, s in SIDES:
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown")
            _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
            self.offsets[side] = c + v * 0.004 + w * (RADIUS + THICKNESS)
        self.place(0.0)
        knee = self.skin("leg.L")
        self.h += self.pad + 0.004 - float(knee[abs(knee[:, 1]) < 0.07, 2].min())
        self.z += self.pad + 0.001 - float(self.skin("foot.L")[:, 2].min())

    def pose_arms(self, sh, alpha):
        aim = rot(-alpha) @ -Z
        grip = palm_rotation(self.rig, "L", X, aim, 1)
        offset = grip @ self.offsets["L"]
        length = sqrt(0.482**2 - (self.half - offset.x - sh.x) ** 2)
        return aim * length + offset

    def place(self, u):
        # Solve the closed chain from the anchored knee toward the axle.
        # First measure the local shoulder vector with a gently rounded spine.
        up = rot(2 + 74 * u) @ Z
        hip = Z * self.h + self.p.upper_leg_len * up
        self.set_hips(hip)
        self.p.set_spine(flex_x_deg=10 - 4 * u, head_pitch_deg=-11 - 4 * u)
        for side, _ in SIDES:
            self.p.set_clavicle(side, lift_deg=3 + 7 * u, forward_deg=9 + 5 * u)
        update()
        relative = self.joint("upperarm01", "L") - hip
        zero = self.pose_arms(relative, 0)
        self.alpha = degrees(atan2(zero.y, -zero.z)) * (1 - u) + 81 * u
        to_grip = self.pose_arms(relative, self.alpha)
        desired = self.radius - to_grip.z - hip.z
        length = sqrt(relative.z**2 + relative.y**2)
        pitch = degrees(acos(desired / length) - atan2(-relative.y, relative.z))
        self.set_hips(hip, pitch)
        self.axle_y = self.joint("upperarm01", "L").y + to_grip.y
        for side, s in SIDES:
            x = self.joint("upperleg01", side).x
            a = Vector(
                (x, sqrt(self.p.lower_leg_len**2 - (self.h - self.z) ** 2), self.z)
            )
            self.ankles[side] = a
            bent_leg(self.p, side, a, -up, 178, 0.015)
        update()

    def construct(self):
        self.start = self.axle_y
        pf = self.pf
        mat = pf.pad(
            "Kneeling mat", (0.519, 0.821, self.pad), (0, 0.282, self.pad * 0.5)
        )
        self.axle = pf.empty("Wheel axle")
        self.rotor = pf.empty("Free roller", parent=self.axle)
        self.rotor.rotation_mode = "QUATERNION"
        pf.cyl(
            "Wheel tread",
            self.radius,
            0.083,
            rot=(0, 90, 0),
            mat="rubber",
            parent=self.rotor,
            segs=80,
            bevel=0.007,
        )
        pf.cyl("Axle", 0.011, 0.452, rot=(0, 90, 0), parent=self.axle)
        for side, s in SIDES:
            self.extra_contacts["instep." + side] = ("foot." + side, mat)
            pf.cyl(
                "Sidewall",
                0.083,
                0.012,
                (s * 0.041, 0, 0),
                (0, 90, 0),
                "frame",
                64,
                0.003,
                self.rotor,
            )
            pf.cyl(
                "Bearing",
                0.031,
                0.022,
                (s * 0.048, 0, 0),
                (0, 90, 0),
                "steel",
                40,
                0.002,
                self.rotor,
            )
            for j in range(5):
                v = rot(72 * j) @ Z * 0.058
                pf.cyl(
                    "Index",
                    0.014,
                    0.005,
                    v + X * s * 0.047,
                    (0, 90, 0),
                    "accent" if j == 0 else "frame_mid",
                    32,
                    0.001,
                    self.rotor,
                )
            grip = pf.empty(
                "Wheel grip." + side, (s * self.half, 0, 0), parent=self.axle
            )
            sleeve = pf.cyl(
                "Grip sleeve", RADIUS, 0.152, rot=(0, 90, 0), mat="grip", parent=grip
            )
            pf.cyl(
                "Grip end",
                0.017,
                0.008,
                (s * 0.078, 0, 0),
                (0, 90, 0),
                "accent",
                parent=grip,
            )
            self.gear.grips[side] = Grip(grip, sleeve, self.axle)
            self.goals[side] = wrist_goal(self.p, pf, side, grip)

    def arms(self, u):
        self.axle.location = (0, self.axle_y, self.radius)
        self.rotor.rotation_quaternion = Quaternion(
            X, (self.start - self.axle_y) / self.radius
        )
        update()
        for side, s in SIDES:
            pos = self.gear.grips[side].target.matrix_world.translation
            turn = palm_rotation(self.rig, side, X * s, rot(-self.alpha) @ -Z, s)
            wrist = pos - turn @ self.offsets[side]
            solve(self.p, side, wrist, turn, unit(s, 0.45, 0.1))
            goal = self.goals[side]
            goal.location = wrist - pos
            goal.rotation_mode = "QUATERNION"
            goal.rotation_quaternion = turn.to_quaternion()

    def sample(self, u):
        return super().sample(u) + [self.axle, self.rotor]

    def sample_metrics(self, p, ids):
        mark = self.rotor.matrix_world.to_3x3() @ Z
        sh = self.joint("upperarm01", "L")
        hip = self.joint("upperleg01", "L")
        return {
            "axle_y": self.axle.matrix_world.translation.y,
            "radius": self.radius,
            "roll_rad": atan2(-mark.y, mark.z),
            "spine_deg": degrees(atan2(sh.z - hip.z, hip.y - sh.y)),
        }

    def sync_errors(self):
        a = self.axle.matrix_world.translation
        mark = self.rotor.matrix_world.to_3x3() @ Z
        radians = atan2(-mark.y, mark.z)
        error = remainder((self.start - a.y) / self.radius - radians, 2 * pi)
        return {
            "wheel arc": abs(error) * self.radius * 1000,
            "wheel height": abs(a.z - self.radius) * 1000,
            "wheel lateral": abs(a.x) * 1000,
        }

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        for side, _ in SIDES:
            pen["arm / head." + side] = (
                patches["upper." + side].overlap(patches["head"]) * 1000
            )
            knee = self.joint("lowerleg01", side)
            contact["knee axis." + side] = (
                sqrt(knee.y**2 + (knee.z - self.h) ** 2) * 1000
            )
            region = p[ids["leg." + side]]
            contact["knee pad." + side] = (
                abs(float(region[abs(region[:, 1]) < 0.082, 2].min()) - self.pad) * 1000
            )
            if abs(u) < 1e-6:
                contact["axle below shoulder." + side] = (
                    abs(
                        self.joint("upperarm01", side).y
                        - self.axle.matrix_world.translation.y
                    )
                    * 1000
                )
