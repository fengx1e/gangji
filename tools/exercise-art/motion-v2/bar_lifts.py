"""Compound barbell drives. All points are expressed in metres in the rig frame."""

from math import radians, sin, sqrt

from assemblies import RADIUS, Grip
from bar_motion import BarRig, plate
from batch_templates import bent_leg, ramp, unit
from mathutils import Matrix, Vector
from rigging import SIDES, lock
from studio import frame_camera, update
from upper import lean


def trap_bar(gear, radius):
    pf = gear.factory
    root = pf.empty("Hex bar")
    axes = {}
    for side, s in SIDES:
        pts = [
            Vector((0, -0.415, 0)),
            Vector((s * 0.291, -0.415, 0)),
            Vector((s * 0.452, 0, 0)),
            Vector((s * 0.291, 0.415, 0)),
            Vector((0, 0.415, 0)),
        ]
        for i in range(4):
            pf.place_frame_bar("Bar frame", pts[i], pts[i + 1], 0.018, "steel", root)
        grip = pf.cyl(
            "Bar shaft",
            RADIUS,
            0.16,
            (s * 0.317, 0, 0.071),
            (90, 0, 0),
            mat="grip",
            parent=root,
            bevel=0,
        )
        for d in (-1, 1):
            pf.place_frame_bar(
                "Bar arch",
                (s * 0.317, d * 0.078, 0.071),
                (s * 0.419, d * 0.078, 0),
                0.012,
                "steel",
                root,
            )
        pf.cyl(
            "Bar sleeve",
            0.024,
            0.297,
            (s * 0.588, 0, 0),
            (0, 90, 0),
            mat="steel",
            parent=root,
        )
        plate(pf, root, s, 0.574, radius)
        gear.grips[side] = Grip(
            pf.empty("Grip." + side, grip.location, parent=root), grip, root
        )
        axes[side] = Vector((0, 1, 0))
    return root, axes


def supports(pf, height):
    for s in (-1, 1):
        x = s * 0.494
        pf.box("Rack rail", (0.061, 0.67, 0.045), (x, -0.231, height - 0.0225))
        pf.box("Rack foot", (0.088, 0.912, 0.055), (x, -0.221, 0.0275))
        for y in (-0.578, 0.116):
            pf.box("Rack column", (0.056, 0.056, 1.254), (x, y, 0.627))
            pf.box(
                "Safety pin",
                (0.075, 0.073, 0.046),
                (x, y, height - 0.066),
                mat="accent",
            )


class Pull(BarRig):
    def setup(self):
        q = self.params
        self.action = q["lower_variant"]
        self.sumo = q.get("stance") == "sumo"
        self.snatch = any("抓举握" in sentence for sentence in self.ex.steps)
        self.hex = q["equipment"] == "hex_bar"
        self.deficit = q.get("start_height") == "deficit"
        self.hack = self.action == "hack"
        self.rdl = self.action in ("stiff_leg", "rdl")
        self.rack = q.get("start_height") == "rack"
        self.lift = 0.043 if self.deficit else 0
        self.half = (
            0.317
            if self.hex
            else 0.414
            if self.snatch
            else 0.186
            if self.sumo
            else 0.257
            if self.hack or q.get("grip_width") == "wide"
            else 0.231
        )
        self.radius = 0.182 if self.rdl else 0.225
        if self.rack:
            supports(self.pf, 0.458)
        if self.sumo:
            self.width = 0.325
        if self.deficit:
            if self.rdl:
                for s in (-1, 1):
                    self.pf.cyl(
                        "Foot plate",
                        0.125,
                        self.lift,
                        (s * self.width, -0.060, self.lift / 2),
                        mat="plate",
                    )
            else:
                self.gear.platform(self.lift, -0.054, (0.592, 0.412))
        self.tall = 0.829 if self.sumo else 0.866
        self.ankles = {
            side: Vector((s * self.width, 0, self.lift + 0.067)) for side, s in SIDES
        }
        self.place(0)
        self.legs()
        self.anchors = {
            side: lock(self.p, self.pf, "foot." + side) for side, s in SIDES
        }
        if q["cycle"] == "paused":
            self.balanced = "knee_pause"
            self.poses = (1, 25, 59)

    def equipment(self):
        if self.hex:
            self.bar, self.axes = trap_bar(self.gear, self.radius)
        else:
            super().equipment()

    def foot_measurements(self, u, side):
        return self.anchors[side], self.lift

    def posture(self, depth):
        if self.hack:
            return 18 * depth, 0.026 + 0.104 * depth
        if self.sumo:
            return 38 * depth, 0.022 + 0.179 * depth
        if self.rdl:
            return (
                89 if self.action == "stiff_leg" else 79
            ) * depth, 0.025 + 0.231 * depth
        if self.rack:
            return 43 * depth, 0.027 + 0.17 * depth
        if self.hex:
            return 34 * depth, 0.02 + 0.216 * depth
        return (53 if self.snatch else 60) * depth + 9 * sin(
            3.141593 * depth
        ), 0.027 + 0.277 * depth + 0.051 * sin(3.141593 * depth)

    def place(self, depth):
        pitch, y = self.posture(depth)
        # Rotate the pelvis under the trunk in the deepest part of the pull.
        pelvic = 0.0
        if not (self.hex or self.rack or self.hack or self.rdl):
            limit = (
                13 if self.sumo else 14.7 if self.half > 0.35 or self.deficit else 5.4
            )
            pelvic = limit * ramp((depth - 0.69) / 0.31)
        self.p.set_pelvis((0, y, self.tall + self.lift), pitch_deg=pitch - pelvic)
        self.p.set_spine(head_pitch_deg=-pitch * 0.20)
        if pelvic:
            for part, scale in (("spine05", 0.62), ("spine04", 0.38)):
                self.p.pose[part].rotation_quaternion = Matrix.Rotation(
                    radians(pelvic * scale), 3, "X"
                ).to_quaternion()
            update()

    def legs(self):
        for side, s in SIDES:
            bent_leg(
                self.p,
                side,
                self.ankles[side],
                unit((1.64 if self.sumo else 0.16) * s, -1, 0),
                0,
                0.93 if self.sumo else 0.10,
            )

    def sample(self, u):
        depth = u if self.rdl else 1 - u
        self.place(depth)
        if self.rdl:
            hip = self.joint("upperleg01")
            delta = hip - self.ankles["L"]
            length = (self.p.upper_leg_len + self.p.lower_leg_len) * (
                0.99 if self.action == "stiff_leg" else 0.976
            )
            self.p.rig.location.z += sqrt(length**2 - delta.x**2 - delta.y**2) - delta.z
            update()
        # Use a small, nonzero elbow bend so the IK plane remains defined.
        angle = 19 + 12 * depth if self.hack else 0 if self.hex else (-17 + 9 * depth)
        if not (self.hex or self.rdl or self.hack or self.rack or self.sumo):
            angle += 6 * depth - (10 if self.snatch else 0) * sin(3.141593 * depth)
        flare = (self.half - 0.206) / 0.495 + 0.149
        if self.hex:
            flare = 0.37
        self.symmetric(lean(angle + 4), lean(angle - 4), flare)
        if not self.rdl:
            if not hasattr(self, "top"):
                self.place(0)
                self.symmetric(
                    lean(23 if self.hack else 4 if self.hex else -13),
                    lean(15 if self.hack else -4 if self.hex else -21),
                    flare,
                )
                self.top = self.bar.location.z
                self.place(depth)
                self.symmetric(lean(angle + 4), lean(angle - 4), flare)
            bottom = 0.458 + RADIUS if self.rack else 0.225
            delta = self.top + (bottom - self.top) * depth - self.bar.location.z
            self.p.rig.location.z += delta
            update()
            self.symmetric(lean(angle + 4), lean(angle - 4), flare)
        self.legs()
        return [self.bar, *self.goals.values()]

    def measure(self, u, p, ids, patches, pen, contact):
        if not self.rdl and u < 0.0001:
            if self.rack:
                contact["shaft / rack"] = (
                    abs(self.bar.location.z - 0.458 - RADIUS) * 1000
                )
            else:
                contact["plates / floor"] = (
                    abs(self.bar.location.z - self.radius) * 1000
                )

    def camera(self, scene):
        frame_camera(
            scene,
            (3.67, -4.1, 1.68)
            if self.sumo or self.hex
            else (4.53, 3.24 if self.hack else -2.94, 1.33),
            (0, -0.041, 0.793),
            4.22,
            66,
        )
