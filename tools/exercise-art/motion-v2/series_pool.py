"""Pool drills. The open lane leaves both the catch and underwater return visible."""

from math import cos, pi, sin

from bar_power import window
from batch_templates import unit
from freebody import rot
from mathutils import Vector
from rigging import SIDES
from series_locomotion import Cycle
from series_rig import X, Y, Z, track
from studio import update


class Swim(Cycle):
    no_shadow = True

    def configure(self):
        super().configure()
        pf = self.pf
        a = self.action
        self.back = a == "back"
        self.sign = -1 if self.back else 1
        self.poses = tuple(
            1 + round(t * 89 / self.cycles)
            for t in ((0, 0.338, 0.617) if a in ("fly", "breast") else (0, 0.25, 0.5))
        )
        if a == "kick":
            self.board = self.move(
                pf.box("Kickboard", (0.363, 0.374, 0.043), mat="accent", bevel=0.02)
            )
        if a == "pull":
            self.buoy = self.move(pf.empty("Pull buoy"))
            pf.box(
                "Foam core", (0.073, 0.183, 0.124), mat="frame_mid", parent=self.buoy
            )
            for s in (-1, 1):
                obj = pf.sphere(
                    "Buoy end", 0.099, (0, 0, 0.092 * s), mat="accent", parent=self.buoy
                )
                obj.scale = (0.578, 1.022, 0.648)
        # Floating lane dividers indicate the water line. Keep the near side
        # low contrast so it does not cover the underwater phase of the stroke.
        for s in (-1, 1):
            pf.cyl(
                "Lane line",
                0.009,
                2.18,
                (s * 0.812, -0.074 * self.sign, 0.838),
                (90, 0, 0),
                mat="steel",
            )
            for i in range(14):
                y = (i - 6.5) * 0.155 - 0.074 * self.sign
                pf.cyl(
                    "Float",
                    0.023,
                    0.139,
                    (s * 0.812, y, 0.838),
                    (90, 0, 0),
                    mat="frame_mid" if i % 5 == 0 else "steel",
                    segs=12,
                )
        self.marks = [
            self.move(pf.box("Lane tile", (0.057, 0.179, 0.005), mat="steel", bevel=0))
            for i in range(7)
        ]

    def place(self, u):
        self.ankle_targets = {}
        a = self.action
        t = (self.cycles * u) % 1
        w = 2 * pi * t
        for i, o in enumerate(self.marks):
            y = (i + 4 * self.cycles * u) % 7
            o.location = (0, self.sign * (0.295 * (y - 3.5) - 0.044), 0.157)
            o.scale.y = min(1, 4 * min(y, 7 - y))
        flex = head = roll = wave = breath = twist = 0
        height = 0.833
        if a == "fly":
            wave = -11 * cos(w + 0.36)
            flex = 10 * cos(w + 0.42)
            head = -24 * window(t, 0.074, 0.32, 0.493, 0.622)
            height += 0.059 * cos(2 * w + 0.091)
        elif a == "breast":
            self.tuck = window(t, 0.256, 0.514, 0.53, 0.694)
            self.kick = window(t, 0.439, 0.575, 0.628, 0.797)
            breath = window(t, 0.149, 0.32, 0.441, 0.623)
            flex = -23 * breath
            wave = 5.2 * breath
            head = -17 * breath
            height += 0.031 * self.kick
        elif a == "kick":
            head = -19
            roll = 3.1 * sin(w)
        else:
            roll = 14.4 * cos(w - 1.305)
            twist = -7.3 * cos(w - 1.305)
            if not self.back:
                breath = window(t, 0.413, 0.596, 0.714, 0.872)
        self.trunk(
            (0, 0, height),
            90 * self.sign + wave,
            roll=roll,
            flex=flex,
            twist=twist,
            head=head,
            shrug=5,
        )
        if a in ("crawl", "race", "pull"):
            self.p.set_spine(
                twist_z_deg=twist, head_pitch_deg=-6 * breath, head_yaw_deg=37 * breath
            )
            update()
        if a == "kick":
            self.board.location = (0, -1.057, 0.843)
        if a == "pull":
            self.buoy.location = (0, 0.187, 0.798)
        for k, s in SIDES:
            if a == "breast":
                thigh = unit(s * (0.148 + 0.64 * self.tuck), 1, -0.574 * self.tuck)
                shin = track(
                    t,
                    [
                        (0, Y),
                        (0.274, Y),
                        (0.483, Vector((-s * 0.342, -0.42, 0.819))),
                        (0.552, Vector((s * 0.126, -0.254, 0.964))),
                        (0.675, Vector((s * 0.491, 0.913, 0.109))),
                        (0.834, Y),
                        (1, Y),
                    ],
                )
                self.line_leg(
                    k,
                    thigh,
                    shin,
                    156 - 73 * self.tuck,
                    0.093 + 0.628 * self.kick,
                    extra=unit(s * 0.513, -0.091, -1),
                )
            elif a == "fly":
                self.line_leg(
                    k,
                    unit(-0.047 * s, 1, 0.219 * sin(w * 2)),
                    unit(0.019 * s, 1, 0.328 * sin(w * 2 - 1.32) + 0.126),
                    153 + 19 * sin(2 * w - 1.2),
                    extra=-Z,
                )
            else:
                amount = 0 if a == "pull" else 0.164 if a == "kick" else 0.152
                beat = 1 if a == "kick" else 3
                thigh = unit(0.041 * s, self.sign, s * amount * cos(beat * w) - 0.016)
                shin = unit(
                    -0.068 * s,
                    self.sign,
                    s * amount * 1.22 * cos(beat * w - 0.858) + 0.089 * self.sign,
                )
                self.line_leg(
                    k,
                    thigh,
                    shin,
                    self.sign * (156 + s * 7 * cos(beat * w - 0.858)),
                    0.045,
                    extra=-self.sign * Z,
                )

    def arms(self, u):
        a = self.action
        t = (self.cycles * u) % 1
        for k, s in SIDES:
            if a == "kick":
                self.brace(
                    k,
                    (s * 0.142, -0.897, 0.878),
                    unit(s, 0.066, -0.138),
                    unit(0.014 * s, -1, -0.136),
                )
            elif a == "breast":
                open_out = window(t, 0.0, 0.213, 0.252, 0.383)
                tuck = window(t, 0.146, 0.353, 0.389, 0.594)
                self.open_arm(
                    k,
                    s,
                    unit(
                        s * (1.22 * open_out + 0.203 * tuck),
                        -1 + 1.32 * tuck,
                        -0.106 - 0.417 * tuck,
                    ),
                    unit(
                        s * (-0.133 - 0.891 * tuck + 0.697 * open_out),
                        -1,
                        -0.087 - 0.403 * open_out,
                    ),
                    unit(-s * 0.238, 0.59, -1),
                )
            elif a == "fly":
                theta = track(
                    t,
                    [
                        (0, 0),
                        (0.19, 51),
                        (0.43, 167),
                        (0.535, 203),
                        (0.846, 319),
                        (1, 360),
                    ],
                )
                side = window(t, 0.381, 0.684, 0.739, 0.964)
                self.open_arm(
                    k,
                    s,
                    rot(theta) @ (-Y) + s * X * (0.317 + 1.74 * side),
                    rot(theta - 27 * sin(pi * t)) @ (-Y) + s * X * (0.08 + 1.41 * side),
                    unit(-s, 0.457, -0.738),
                )
            else:
                self.stroke(k, s, (t + (0.5 if s < 0 else 0)) % 1)

    def stroke(self, k, s, q):
        # The elbow leads in recovery. In the pull, the forearm turns toward
        # the feet while the upper arm is still close to the surface.
        if self.back:
            theta = track(
                q,
                [(0, 0), (0.23, 76), (0.316, 117), (0.56, 177), (0.779, 268), (1, 360)],
            )
            fold = window(q, 0.024, 0.191, 0.28, 0.499)
            self.open_arm(
                k,
                s,
                rot(-theta) @ Y + X * s * (0.224 + 0.621 * fold),
                rot(-theta - 62 * fold) @ Y - X * s * (0.073 + 0.422 * fold),
                unit(-s, -0.571, 0.32),
            )
            return
        theta = track(
            q,
            [
                (0, 0),
                (0.104, 13),
                (0.293, 79),
                (0.545, 178),
                (0.707, 274),
                (0.896, 339),
                (1, 360),
            ],
        )
        catch = window(q, 0.023, 0.186, 0.316, 0.544)
        recover = window(q, 0.537, 0.682, 0.751, 0.968)
        upper = rot(theta) @ (-Y) + s * X * (0.175 + 0.637 * catch + 0.583 * recover)
        lower = rot(theta + 56 * catch - 102 * recover) @ (-Y) - s * X * (
            0.048 + 0.392 * catch + 0.292 * recover
        )
        self.open_arm(k, s, upper, lower, unit(-s * 0.511, 0.57, -0.782))


def create(scene, pose, body, ex, design):
    ex.params["action"] = design["rig"]
    return Swim(scene, pose, body, ex)
