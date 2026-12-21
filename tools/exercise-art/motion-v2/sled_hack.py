"""A rigid yoke under the shoulders, on twin rails or a true pendulum."""

from math import radians, sqrt

import numpy as np
from assemblies import RADIUS, Grip
from freebody import rot
from mathutils import Vector
from qa_check import signed
from rack_belt import hips
from rigging import SIDES, palm_rotation
from sled_frame import Guided, X, Y, Z, planted
from studio import update


class Squat(Guided):
    def init_pose(self):
        self.reverse = self.params["support"] == "bench_chest"
        self.arc = self.layout == "pendulum"
        self.calf = self.ex.motion == "支撑提踵"
        self.plan_feet(20 if self.reverse else -40 if self.calf else -23)
        self.tilt = 38 if self.reverse else -45 if self.arc else -40
        self.back = rot(self.tilt)
        self.axis = self.back @ Z
        self.forward = -(self.back @ Y)
        self.fixed = dict.fromkeys(self.fixed, not self.calf)
        self.x = 0.188
        self.ankle = Z * (0.38 if self.calf else 0.336)
        self.joint0 = self.ankle - self.offset(0)
        self.h = 0.257 if self.reverse else 0.083 if self.arc or self.calf else 0.145
        self.span = (self.p.upper_leg_len + self.p.lower_leg_len) * 0.99
        self.d = sqrt(self.span**2 - self.h**2 - (self.x - 0.1032) ** 2)
        self.depth = 0.294 if self.reverse else 0.309
        self.hip = self.ankle + self.axis * self.d - self.forward * self.h
        self.fulcrum = self.hip + Vector((0, 1.075, -0.633)) if self.arc else Vector()
        self.sweep = 22.5 if self.arc else 0.0
        self.eye = (4.72, 3.74 if self.reverse else -3.17, 1.561)
        self.focus = (0, -0.334 if self.reverse else 0.446, 0.891)
        if self.calf:
            self.eye = (5.3, -0.904, 1.271)

    def contact_point(self, u):
        return self.joint0 + self.offset(u) if self.calf else self.ankle

    def shift(self, u):
        if self.calf:
            dx = self.contact_point(u) - self.ankle
            h = self.h + dx.dot(self.forward)
            d = sqrt(self.span**2 - h * h - (self.x - 0.1032) ** 2)
            return self.axis * (dx.dot(self.axis) + d - self.d)
        if self.arc:
            v = self.hip - self.fulcrum
            return rot(self.sweep * u) @ v - v
        return self.axis * ((self.depth - self.d) * u)

    def place(self, u):
        pitch = self.tilt + u * self.sweep
        self.p.set_pelvis((0, 0, 0), pitch_deg=pitch)
        update()
        self.rig.location += self.hip + self.shift(u) - hips(self)
        self.p.set_spine(head_pitch_deg=-0.32 * pitch)
        update()
        for side, s in SIDES:
            p = self.contact_point(u) + s * X * self.x
            self.ankle_targets[side] = p
            planted(
                self.p,
                side,
                p,
                rot(pitch) @ Vector((s * 0.226, -1, 0)),
                self.angle,
                3 if self.calf else 7,
                self.toe(u),
            )
        update()

    def local(self, point):
        return self.hip + self.back @ Vector(point) - self.fulcrum

    def construct(self):
        pf = self.pf
        c = self.joint0 + self.up * (0.184 if self.calf else -0.076)
        self.tread(c, 0.781, 0.47 if self.calf else 0.611)
        for s in [-1, 1]:
            for u in (-0.159, 0.159):
                p = c + self.push * 0.089 + X * (s * 0.305) + self.up * u
                pf.place_frame_bar("Deck strut", p, Vector((p.x, p.y, 0.039)), 0.033)
                pf.place_frame_bar("Deck crossbar", p, p - X * (s * 0.309), 0.033)
            pf.place_frame_bar(
                "Foot",
                Vector((s * 0.305, -0.411, 0.036)),
                Vector((s * 0.305, 0.46, 0.036)),
                0.036,
            )
        update()
        if self.calf:
            for u in np.linspace(0.0, 1.0, 13):
                self.place(float(u))
                self.lifts.append(
                    -0.0006 - float(signed(self.skin("foot.L"), self.plate_top).min())
                )
            self.place(0.0)
        if self.arc:
            r = self.rocker("central", self.fulcrum, radians(self.sweep))
        else:
            r = self.slide(self.shift)
        skin = (self.skin("trunk") - np.array(self.hip)) @ np.array(self.back)
        active = skin[
            (abs(skin[:, 0]) < 0.127)
            & (skin[:, 2] > (0.226 if self.reverse else 0.145))
            & (skin[:, 2] < 0.46)
        ]
        facing = -1 if self.reverse else 1
        y = facing * (float((facing * active[:, 1]).max()) + 0.036)
        self.chest_pad = pf.pad(
            "Chest support" if self.reverse else "Back support",
            (0.246, 0.069, 0.232 if self.reverse else 0.306),
            self.local((0, y, 0.339 if self.reverse else 0.302)),
            (self.tilt, 0, 0),
            r.root,
        )
        r.track(self.chest_pad)
        mount = y + 0.076 * facing

        def member(a, b, radius=0.025):
            return pf.place_frame_bar(
                "Yoke", self.local(a), self.local(b), radius, "frame", r.root
            )

        member((0, mount, 0.147 if self.reverse else -0.042), (0, mount, 0.497), 0.049)
        if not self.reverse:
            outer = (
                self.skin("trunk", "leg.L", "leg.R") - np.array(self.hip)
            ) @ np.array(self.back)
            hip = outer[(abs(outer[:, 2] - 0.047) < 0.111) & (abs(outer[:, 0]) < 0.166)]
            back = float(hip[:, 1].max()) + 0.036
            pad = pf.pad(
                "Hip support",
                (0.331, 0.068, 0.211),
                self.local((0, back, 0.047)),
                (self.tilt, 0, 0),
                r.root,
            )
            r.track(pad)
            self.extra_contacts["hips / support"] = ("trunk", pad)
        for side, s in SIDES:
            sh = (self.skin("trunk", "upper." + side) - np.array(self.hip)) @ np.array(
                self.back
            )
            r0 = 0.061
            strip = sh[(abs(sh[:, 1]) < 0.098) & (abs(sh[:, 0] - s * 0.164) < r0)]
            h = (
                float(
                    (
                        strip[:, 2] + np.sqrt(r0**2 - (strip[:, 0] - s * 0.164) ** 2)
                    ).max()
                )
                + 0.0016
            )
            yoke = pf.cyl(
                "Shoulder rest",
                r0,
                0.199,
                self.local((s * 0.164, 0, h)),
                (self.tilt - 90, 0, 0),
                "pad",
                48,
                0.006,
                r.root,
            )
            r.track(yoke)
            self.extra_contacts["shoulder." + side] = ("trunk", yoke)
            member((0, mount, 0.474), (s * 0.164, mount, h))
            member((s * 0.164, mount, h), (s * 0.164, 0, h))
            gx = s * 0.282
            p = Vector((gx, -0.268, 0.376))
            a = self.local(p + Z * 0.104)
            b = self.local(p - Z * 0.104)
            grip = pf.place_frame_bar(
                "Cable grip." + side, a, b, RADIUS, "grip", r.root
            )
            pin = pf.empty("Hand pin." + side, self.local(p), parent=r.root)
            r.track(pin)
            self.gear.grips[side] = Grip(pin, grip, r.root)
            member((s * 0.164, -0.069, h), (gx, -0.069, h), 0.018)
            member((gx, -0.069, h), p + Z * 0.104, 0.017)
        self.assembly(r, mount)

    def path(self, side, s, u):
        m = rot(self.tilt + self.sweep * u)
        axis = m @ (-Z)
        turn = palm_rotation(self.rig, side, axis, m @ Vector((-s * 0.19, -1, 0)), s)
        return None, axis, turn, m @ Vector((s * 0.47, 0.15, -1))

    def assembly(self, r, mount):
        pf = self.pf
        y = mount + (-0.072 if self.reverse else 0.072)
        z = 0.269
        mid = self.local((0, y, z))
        if self.arc:
            self.hub(self.fulcrum)
            pf.place_frame_bar("Pendulum", Vector(), mid, 0.055, "frame", r.root)
            pf.box("Pivot base", (0.724, 0.147, 0.076), (0, self.fulcrum.y, 0.038))
            pf.place_frame_bar("Post", self.fulcrum, (0, self.fulcrum.y, 0.038), 0.048)
        for side, s in SIDES:
            p = mid + X * (s * 0.405)
            pf.place_frame_bar("Load axle", mid, p, 0.039, "frame", r.root)
            if self.arc:
                r.plate(p, s, 0.196)
                pf.place_frame_bar(
                    "Foot extension",
                    (s * 0.306, 0.29, 0.036),
                    (s * 0.306, self.fulcrum.y, 0.036),
                    0.036,
                )
                continue
            r.weights(p, s, 0.186)
            tip = p + self.axis * (0.325 if self.calf else 0.239)
            tail = p + self.axis * (
                -0.631 if self.calf else self.depth - self.d - 0.149
            )
            pf.place_frame_bar("Linear guide", tail, tip, 0.023, "steel")
            sleeve = pf.place_frame_bar(
                "Sliding block",
                p - self.axis * 0.115,
                p + self.axis * 0.115,
                0.041,
                "frame_mid",
                r.root,
            )
            r.track(sleeve)
            for edge in (tip, tail):
                pf.place_frame_bar(
                    "Bump stop",
                    edge - self.axis * 0.017,
                    edge + self.axis * 0.017,
                    0.052,
                    "rubber",
                )
                pf.place_frame_bar("Pillar", edge, (edge.x, edge.y, 0.035), 0.032)
                pf.place_frame_bar(
                    "Base tie", (edge.x, edge.y, 0.034), (s * 0.305, 0, 0.034), 0.033
                )
