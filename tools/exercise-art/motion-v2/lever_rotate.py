"""Rotate the lower carriage; cancel its yaw progressively through the spine."""

from math import radians

from assemblies import RADIUS, Grip
from batch_templates import unit
from freebody import rot
from lever_frame import Station, frame_station
from mathutils import Matrix, Quaternion, Vector
from rigging import SIDES
from studio import update
from variants import patch


class Turn(Station):
    def configure(self):
        self.fixed = dict.fromkeys(self.fixed, False)
        self.floor = 0.127
        self.foot_floor = dict.fromkeys(self.fixed, self.floor)
        self.base_z += self.floor
        self.axis = Vector()
        self.sweep = radians(39)
        self.place(0)
        self.origin = self.shoulders()
        self.place(1)
        # A carriage axis under the lumbar chain keeps the shoulders still.
        delta = self.origin - self.shoulders()
        f = Matrix.Identity(3) - rot(39, "Z")
        f[2][2] = 1
        self.axis = f.inverted() @ delta
        self.axis.z = 0.261

    def shoulders(self):
        return (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5

    def place(self, u):
        spin = rot(39 * u, "Z")
        self.p.set_pelvis((0, 0, self.base_z))
        self.p.set_spine()
        for side, s in SIDES:
            self.p.set_clavicle(side, -1, 0)
        for n, w in enumerate((0.12, 0.26, 0.28, 0.23, 0.11)):
            key = f"spine0{5 - n}"
            local = self.p.bones[key].matrix_local.to_3x3().inverted() @ unit(0, 0, 1)
            self.p.pose[key].rotation_quaternion = Quaternion(
                local, -self.sweep * u * w
            )
        ankles = {
            side: Vector((s * 0.145, -0.423, self.floor + 0.067)) for side, s in SIDES
        }
        self.feet(ankles, {})
        self.rig.matrix_world = (
            Matrix.Translation(self.axis)
            @ spin.to_4x4()
            @ Matrix.Translation(-self.axis)
            @ self.rig.matrix_world
        )
        self.ankle_targets = {
            side: self.axis + spin @ (pt - self.axis) for side, pt in ankles.items()
        }
        update()

    def construct(self):
        pf = self.pf
        c = self.axis
        skin = patch(self, "trunk")
        r = self.rocker("central", c, self.sweep, (0, 0, 1))
        seat = float(skin[:, 2].min()) - 0.002
        self.seat = pf.pad(
            "Swivel seat",
            (0.369, 0.355, 0.064),
            Vector((0, -0.038, seat - 0.032)) - c,
            parent=r.root,
        )
        self.extra_contacts["hips / seat"] = ("trunk", self.seat)
        r.track(self.seat)
        pf.cyl("Rotary bearing", 0.123, 0.075, c)
        pf.cyl("Pedestal", 0.088, c.z, (c.x, c.y, c.z * 0.5))
        pf.cyl(
            "Rotating post",
            0.042,
            seat - c.z,
            (0, 0, (seat - c.z) * 0.5),
            parent=r.root,
        )
        deck = pf.box(
            "Foot step",
            (0.465, 0.343, 0.054),
            Vector((0, -0.491, self.floor - 0.027)) - c,
            mat="rubber",
            parent=r.root,
        )
        r.track(deck)
        self.link(r, (0, 0, 0), deck.location, 0.031)
        pad_y = -0.285
        body = skin[
            (abs(skin[:, 0]) < 0.126) & (abs(skin[:, 2] - (self.base_z + 0.31)) < 0.107)
        ]
        front = float(body[:, 1].min()) - 0.031
        height = self.base_z + 0.31
        self.chest_pad = pf.pad(
            "Fixed chest rest", (0.252, 0.061, 0.214), (0, front, height)
        )
        behind = Vector((0, front - 0.055, height))
        pf.box(
            "Cross beam",
            (0.058, 0.938 + front, 0.067),
            (0, (front - 0.938) * 0.5, height),
        )
        pf.box("Front mast", (0.086, 0.077, height), (0, -0.932, height * 0.5))
        pf.box("Rail", (0.09, 1.735, 0.072), (0, -0.133, 0.036))
        for y in (-0.938, 0.592):
            pf.box("Stabilizer", (0.674, 0.092, 0.059), (0, y, 0.031))
        for side, s in SIDES:
            self.extra_contacts["toe plate." + side] = ("foot." + side, deck)
            leg = patch(self, "leg." + side)
            strip = leg[
                (abs(leg[:, 1] - pad_y) < 0.05)
                & (abs(leg[:, 2] - (seat + 0.105)) < 0.062)
            ]
            x = float((s * strip[:, 0]).max()) + 0.03
            a = Vector((s * x, pad_y, seat + 0.105)) - c
            pad = pf.pad("Knee wing", (0.061, 0.099, 0.124), a, parent=r.root)
            self.extra_contacts["outer knee." + side] = ("leg." + side, pad)
            self.link(r, a, Vector((s * x, pad_y, seat - 0.112)) - c)
            self.link(r, Vector((s * x, pad_y, seat - 0.112)) - c, (0, 0, 0.122))
            pos = Vector((0.249 * s, -0.369, height + 0.025))
            target = pf.empty("Chest grip", pos)
            grip = pf.cyl("Upright grip", RADIUS, 0.23, pos, mat="grip")
            self.gear.grips[side] = Grip(target, grip, target)
            pf.place_frame_bar(
                "Fixed handle", pos - Vector((0, 0, 0.106)), behind, 0.015, "frame_mid"
            )
        self.effort(
            "central",
            1,
            None,
            (-0.163, 0.268, 0.03),
            (-0.247, 0.521, 0.326),
            (0, 1, 0),
            tower=1.427,
        )

    def path(self, side, s, u):
        from rigging import palm_rotation

        point = self.gear.grips[side].target.location
        axis = unit(0, 0, -1)
        turn = palm_rotation(self.rig, side, axis, unit(0, -1, 0.1), s)
        return point, axis, turn, unit(s * 0.727, 0.3, -1)

    def locate(self, u, paths):
        return [self.levers["central"].move(u)]

    def measure(self, u, p, ids, patches, pen, contact):
        super().measure(u, p, ids, patches, pen, contact)
        contact["shoulders fixed"] = 1000 * (self.shoulders() - self.origin).length

    def camera(self, scene):
        frame_station(scene, (4.72, -4.233, 2.786), (0, 0, 0.71), 76)
