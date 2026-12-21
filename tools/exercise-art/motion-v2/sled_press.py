"""Leg presses and calf presses with a moving carriage or moving footplate."""

from math import sqrt

import numpy as np
from batch_templates import bent_leg, unit
from freebody import rot
from mathutils import Vector
from qa_check import signed
from rigging import SIDES
from sled_frame import Guided, X, Y, Z, planted
from studio import update


class LegPress(Guided):
    def init_pose(self):
        q = self.params
        self.flat = q["trajectory"] == "linear_horizontal"
        self.chair_moves = self.flat and not self.single
        angle = -90 if self.flat else -135
        self.plan_feet(angle if self.ex.motion == "支撑提踵" else angle + 24)
        self.line = -(rot(angle) @ Z)
        self.bend = -(rot(angle) @ Y)
        self.pitch = -24 if self.flat else -63 if q["foot_width"] == "wide" else -60
        self.seat_z = 0.497 if self.flat else 0.423
        self.origin = Z * self.seat_z
        self.style = q["foot_width"]
        self.level = q["foot_height"]
        self.spacing = {"hip": 0.06, "shoulder": 0.193, "wide": 0.305, "narrow": 0.067}[
            self.style
        ]
        self.flare = {"hip": 0.106, "shoulder": 0.179, "wide": 0.491, "narrow": 0.038}[
            self.style
        ]
        self.yaw = (
            3
            if self.calf
            else {"hip": 3, "shoulder": 8, "wide": 33, "narrow": 0}[self.style]
        )
        self.low = self.level == "low"
        self.hi = self.level == "high"
        self.rise = (
            -0.045
            if self.calf
            else 0
            if self.style == "wide"
            else 0.03
            if self.hi
            else -0.073
            if self.low
            else -0.011
        )
        self.deep = 0.526 if self.hi else 0.435 if self.low else 0.474
        self.eye = (
            (4.76, 2.67, 1.27)
            if not self.flat
            else (5.0, 2.26 if self.single else 1.73, 1.33 if self.single else 1.053)
        )
        if not self.flat and not self.plate:
            self.eye = (5, 0.884, 1.244)
        self.focus = (0, -0.172, 0.6)
        if self.single:
            self.fixed["R"] = True
            self.foot_floor["R"] = 0.0
            self.ankles["R"] = Vector((-0.258, -0.405, 0.067))
        self.p.set_pelvis(self.origin, pitch_deg=self.pitch)
        update()
        self.initial_hip = self.joint("upperleg01", "L")
        self.length = (self.p.upper_leg_len + self.p.lower_leg_len) * 0.991
        self.start = self.reach(0)
        self.hinge0 = self.offset(0)

    def reach(self, u):
        side = self.spacing - self.initial_hip.x
        h = self.rise + (self.offset(u) - self.offset(0)).dot(self.up)
        d = sqrt(self.length**2 - side**2 - h**2)
        if not self.calf:
            t = 1 - u if self.chair_moves else u
            d += (self.deep - d) * t
        return self.initial_hip + X * side + self.bend * h + self.line * d

    def shift(self, u):
        return self.reach(u) - self.start + self.hinge0 - self.offset(u)

    def slide_position(self, u):
        return -self.shift(u) if self.chair_moves else self.shift(u)

    def place(self, u):
        pelvis = self.origin - (self.shift(u) if self.chair_moves else Vector())
        self.p.set_pelvis(pelvis, pitch_deg=self.pitch)
        self.p.set_spine(head_pitch_deg=12 if not self.flat else 3)
        update()
        for side, s in SIDES:
            if self.single and s < 0:
                p = self.ankles[side]
                bent_leg(self.p, side, p, unit(-0.523, -1, 0), 0, 0.26)
            else:
                p = self.reach(u)
                if self.chair_moves:
                    p -= self.shift(u)
                p.x *= s
                planted(
                    self.p,
                    side,
                    p,
                    self.bend + X * s * self.flare,
                    self.angle,
                    self.yaw,
                    self.toe(u),
                )
            self.ankle_targets[side] = p
        update()

    def construct(self):
        pf = self.pf
        r = self.slide(self.slide_position)
        child = r.root if self.chair_moves else None
        self.make_seat(child)
        center = self.start - self.offset(0)
        center.x = 0
        if self.calf:
            center += self.up * 0.184
        elif self.hi:
            center -= self.up * (0.235 if self.style == "wide" else 0.263)
        elif self.low:
            center += self.up * 0.067
        else:
            center -= self.up * 0.084
        self.center = center
        width = 0.971 if self.style == "wide" else 0.841 if not self.flat else 0.627
        length = 0.47 if self.calf else 0.645
        holder = None if self.chair_moves else r.root
        slab = self.tread(center, width, length, holder)
        if holder:
            r.track(slab)
        for row in (-0.32, 0, 0.32):
            p = center + self.up * (length * row)
            pf.box(
                "Tread groove",
                (width - 0.035, 0.005, 0.002),
                p,
                (self.angle, 0, 0),
                "rubber",
                0.0007,
                holder,
            )
        if self.calf:
            self.calibrate()
        if self.flat:
            self.horizontal(r)
        else:
            self.incline(r)

    def calibrate(self):
        # Solve the metatarsal contact against the actual lower lip, then sample
        # the resulting curve independently of the animation clock.
        carrier = self.levers["central"]
        for v in np.linspace(0, 1, 13):
            u = float(v)
            self.place(u)
            carrier.move(u)
            update()
            self.lifts.append(
                -0.0006 - float(signed(self.skin("foot.L"), self.plate_top).min())
            )
        self.place(0)
        carrier.move(0)
        update()

    def make_seat(self, parent):
        pf = self.pf
        skin = self.skin("trunk")
        z = float(skin[:, 2].min()) - 0.001
        seat = pf.pad(
            "Seat", (0.372, 0.302, 0.067), (0, 0.009, z - 0.0335), parent=parent
        )
        self.extra_contacts["pelvis / seat"] = ("trunk", seat)
        a = rot(self.pitch)
        local = (skin - np.array(self.origin)) @ np.array(a)
        band = local[
            (abs(local[:, 0]) < 0.132) & (local[:, 2] > 0.092) & (local[:, 2] < 0.566)
        ]
        y = float(band[:, 1].max()) + 0.035
        center = self.origin + a @ Vector((0, y, 0.329))
        self.chest_pad = pf.pad(
            "Seat back",
            (0.262, 0.068, 0.474),
            center,
            (self.pitch, 0, 0),
            parent=parent,
        )
        spine = center + a @ Y * 0.068
        anchor = Vector((0, 0.023, z - 0.085))
        low = spine - a @ Z * 0.243
        pf.place_frame_bar(
            "Back strut", low, spine + a @ Z * 0.222, 0.033, parent=parent
        )
        pf.place_frame_bar("Buckle", anchor, low, 0.032, parent=parent)
        pf.box("Seat beam", (0.325, 0.154, 0.042), anchor, parent=parent)
        if parent:
            self.levers["central"].track(seat)
            self.levers["central"].track(self.chest_pad)
        pf.place_frame_bar(
            "Seat column",
            anchor,
            (0, 0.023, 0.156 if self.chair_moves else 0.04),
            0.046,
            parent=parent,
        )
        for side, s in SIDES:
            prev = set(pf.scene.objects)
            c = self.origin + a @ Vector(
                (
                    s * 0.266,
                    -0.056 if self.style == "wide" else -0.119,
                    -0.012 if self.style == "wide" else 0.031,
                )
            )
            axis = a @ Y
            self.rail(
                side,
                c,
                axis,
                a @ Vector((-s * 0.19, 0, -1)),
                a @ Vector((s * 0.49, 1, 0)),
                0.208,
            )
            p = c + axis * 0.102
            q = anchor + X * (s * 0.266)
            pf.place_frame_bar("Handle stay", p, q, 0.019)
            pf.place_frame_bar("Handle brace", q, anchor, 0.018)
            if parent:
                for o in set(pf.scene.objects) - prev:
                    if not o.parent:
                        o.parent = parent
                self.levers["central"].track(self.gear.grips[side].target)

    def runner(self, r, a, b, base, side):
        pf = self.pf
        axis = (b - a).normalized()
        pf.place_frame_bar("Slide rail." + side, a, b, 0.021, "steel")
        sleeve = pf.place_frame_bar(
            "Sleeve." + side,
            base - axis * 0.087,
            base + axis * 0.087,
            0.037,
            "frame_mid",
            r.root,
        )
        r.track(sleeve)
        for pt in (a, b):
            pf.place_frame_bar(
                "Limit stop", pt - axis * 0.022, pt + axis * 0.022, 0.042, "rubber"
            )
            pf.place_frame_bar("Tower", pt, Vector((pt.x, pt.y, 0.033)), 0.031)
        pf.place_frame_bar(
            "Floor rail", Vector((a.x, a.y, 0.033)), Vector((b.x, b.y, 0.033)), 0.031
        )

    def horizontal(self, r):
        pf = self.pf
        c = self.center
        deck = Vector((0, c.y - 0.087, 0.176))
        axis = Vector((0, 0.023, 0.176)) if self.chair_moves else deck
        d = self.slide_position(1)
        cap = max(0.137, d.y + 0.13)
        tail = min(-0.137, d.y - 0.13)
        pf.place_frame_bar(
            "Pedal arm",
            deck,
            c + self.push * 0.083,
            0.044,
            parent=None if self.chair_moves else r.root,
        )
        if self.chair_moves:
            pf.place_frame_bar("Pedal post", deck, Vector((0, deck.y, 0.038)), 0.052)
        for side, s in SIDES:
            base = axis + X * (s * 0.131)
            self.runner(r, base + Y * tail, base + Y * cap, base, side)
            pf.place_frame_bar("Slide beam", axis, base, 0.043, parent=r.root)
        pf.box("Base spine", (0.084, 1.445, 0.071), (0, -0.296, 0.036))
        for y in (0.37, -0.921):
            pf.box("Standing foot", (0.807, 0.098, 0.068), (0, y, 0.034))
        p = axis - X * 0.438
        eye = r.track(pf.empty("Seat eye", p, parent=r.root))
        pf.place_frame_bar("Guide yoke", p, axis, 0.026, parent=r.root)
        out = Vector(
            (
                p.x,
                (
                    deck.y - (0.484 if self.calf else 0.713)
                    if self.chair_moves
                    else 0.188
                ),
                p.z,
            )
        )
        self.suspend(eye, out, -Y if self.chair_moves else Y)
        pf.place_frame_bar(
            "Base cleat", (0, max(-0.91, out.y), 0.041), out - Z * (out.z - 0.04), 0.03
        )
        pf.place_frame_bar(
            "Lift connector",
            out - Z * (out.z - 0.04),
            out - Z * (out.z - 0.04) + Y * (-0.224 if self.chair_moves else 0.224),
            0.029,
        )

    def incline(self, r):
        pf = self.pf
        c = self.center + self.push * 0.096
        d = self.slide_position(1)
        t = d.dot(self.line)
        base = c - self.up * 0.149
        for side, s in SIDES:
            center = base + X * (s * 0.489)
            a = center + self.line * (min(t, 0) - 0.214)
            b = center + self.line * (max(t, 0) + 0.17)
            self.runner(r, a, b, center, side)
            pf.place_frame_bar("Sled beam", c, center, 0.037, "frame", r.root)
            if self.plate:
                r.weights(center, s, 0.181)
            pf.place_frame_bar(
                "Foot strut", Vector((0, 0.06, 0.036)), Vector((a.x, a.y, 0.036)), 0.037
            )
        pf.box("Foot rail", (0.724, 0.068, 0.072), (0, 0.06, 0.036))
        if not self.plate:
            p = base - X * 0.52
            eye = r.track(pf.empty("Plate eye", p, parent=r.root))
            low = p - self.push * 0.435
            self.suspend(eye, low, -X, 1.49)
            pf.place_frame_bar(
                "Tower cleat",
                Vector((a.x, a.y, 0.036)),
                Vector((low.x - 0.225, low.y, 0.036)),
                0.027,
            )
