"""Side handles over a shared deck. Hold the hips still for shoulder elevation."""

from math import sqrt

from batch_templates import unit
from lever_frame import Station, frame_station, grip_center, side_arc
from mathutils import Vector
from rigging import SIDES, palm_rotation
from studio import update


class Ground(Station):
    def configure(self):
        self.hinge = self.ex.motion == "髋铰链"
        self.floor = 0.089
        self.foot_floor = dict.fromkeys(self.fixed, self.floor)
        self.stance = {
            side: Vector((s * 0.161, -0.01, self.floor + 0.067)) for side, s in SIDES
        }
        self.start = Vector((0.293, -0.104, 0.808))
        self.end = Vector((0.293, -0.166, 0.532))
        if not self.hinge:
            for i in (0, 1):
                self.base(i)
                sh = self.joint("upperarm01", "L")
                wrist = sh + unit(0.229, -0.032, -1) * 0.479
                turn = palm_rotation(
                    self.rig, "L", unit(0, 1, 0), unit(0.08, -0.032, -1), 1
                )
                a = grip_center(self.rig, "L", wrist, turn)
                if i == 0:
                    self.start = a
                else:
                    self.end = Vector((self.start.x, self.start.y, a.z))

    def base(self, u):
        self.p.set_pelvis(
            (0, 0.023, 0.946), pitch_deg=64 * u * (1.52 - 0.52 * u) if self.hinge else 0
        )
        self.p.set_spine(flex_x_deg=0, head_pitch_deg=-11 * u if self.hinge else 0)
        for side, s in SIDES:
            self.p.set_clavicle(side, -3 if self.hinge else -9 + 29 * u, 1)
        update()

    def place(self, u):
        self.base(u)
        if self.hinge:
            a = self.start
            if self.levers:
                a = self.levers["L"].world(u, self.mounts["L"][1])
            sh = self.joint("upperarm01", "L")
            turn = palm_rotation(self.rig, "L", unit(0, 1, 0), unit(0, 0, -1), 1)
            wrist = a - grip_center(self.rig, "L", Vector(), turn)
            y = a.y + 0.026 - 0.091 * u
            dz = sqrt(0.482**2 - (wrist.x - sh.x) ** 2 - (wrist.y - y) ** 2)
            self.rig.location += Vector((0, y - sh.y, dz + wrist.z - sh.z))
            update()
        self.feet(self.stance, {})
        update()

    def construct(self):
        pf = self.pf
        step = pf.box(
            "Deck", (0.631, 0.612, 0.052), (0, -0.019, self.floor - 0.026), mat="rubber"
        )
        for side, s in SIDES:
            self.extra_contacts["deck." + side] = ("foot." + side, step)
            a = self.start.copy()
            b = self.end.copy()
            a.x *= s
            b.x *= s
            c, theta = side_arc(a, b, 1.017 if self.hinge else -0.724)
            c.x = s * 0.431
            r = self.rocker(side, c, theta)
            self.hub(c)
            x = s * 0.498
            pf.box("Rear pillar", (0.069, 0.071, c.z), (x, c.y, c.z * 0.5))
            pf.box("Rail", (0.094, c.y + 0.589, 0.057), (x, (c.y - 0.337) * 0.5, 0.029))
            pf.place_frame_bar(
                "Gusset",
                (x, c.y - 0.307, 0.055),
                (x, c.y, c.z - 0.064),
                0.023,
                "frame_mid",
            )
            pt = self.handle(r, side, s, a, unit(0, 1, 0), True)
            corner = Vector((0, pt.y, pt.z))
            self.link(r, (0, 0, 0), corner, 0.037)
            self.link(r, corner, pt, 0.021, "steel")
            horn = corner + Vector((0, -0.246, -0.165))
            self.link(r, corner, horn, 0.026)
            r.plate(horn, s, 0.159)
        for y in (-0.265, 0.195, c.y):
            pf.box("Foot tie", (1.053, 0.066, 0.052), (0, y, 0.027))

    def pole(self, s, u):
        return unit(0.658 * s, 1, 0)

    def camera(self, scene):
        frame_station(
            scene, (4.879, 2.97 if self.hinge else 4.259, 1.648), (0, 0.1, 0.85), 77
        )
