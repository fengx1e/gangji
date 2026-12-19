"""Ground-supported exercises, measured on the final deformed mesh."""

from math import degrees, atan2, sqrt
from mathutils import Vector
from batch_templates import unit
from rigging import SIDES
from studio import update


def push_sample(self, xyz, ids):
    def joint(name, s):
        return self.p.bone_world_head(name + "." + s)

    return {
        "hands_z_mm": [float(xyz[ids["hand." + s], 2].min()) * 1000 for s, _ in SIDES],
        "hands_mm": (joint("wrist", "L") - joint("wrist", "R")).length * 1000,
        "shoulders_mm": (joint("upperarm01", "L") - joint("upperarm01", "R")).length * 1000,
        "reach_mm": (joint("wrist", "L").y - joint("upperarm01", "L").y) * 1000,
    }


def wall(recipe):
    from push_floor import PushWall

    src = PushWall.setup

    def setup(self):
        src(self)
        self.width = 0.277
        self.y -= recipe["step"]
        self.board.location.y -= recipe["step"]
        update()

    def place(self, u):
        # Angle is derived from the toe-to-wall distance. Do not slide either foot.
        delta = 0.074 + recipe["step"] + 0.27 * u
        shoulder = Vector((0, -delta, 0.067 + sqrt(1.226**2 - delta**2)))
        self.p.set_pelvis((0, 0.01, 0.862), pitch_deg=degrees(atan2(delta, shoulder.z - 0.067)) - 2.55)
        self.p.set_spine(head_pitch_deg=-8 * u)
        self.rig.location += (
            shoulder - (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        )
        update()
        self.feet(self.ankles, {})

    PushWall.setup, PushWall.place, PushWall.sample_metrics = setup, place, push_sample


def takeoff(recipe):
    from dynamic_press import Launch

    phases = Launch.phases
    arms = Launch.arms

    def drive(self, u):
        down, x, y = phases(self, u)
        return down - self.air(u) * recipe["boost"] / (self.start - self.bottom), x, y

    def palms(self, u):
        z = self.high
        self.high += self.air(u) * recipe["boost"]
        try:
            arms(self, u)
        finally:
            self.high = z

    Launch.phases, Launch.arms, Launch.sample_metrics = drive, palms, push_sample


def install(ex, recipe, design):
    from push_floor import Press

    op = recipe["tune"]
    if op == "wall":
        wall(recipe)
    elif op == "air":
        takeoff(recipe)
    elif op == "width":
        Press.sample_metrics = push_sample
    elif op == "hollow":
        from floor_sit import Mat

        src = Mat.place

        def raise_limbs(self, u):
            src(self, u * (1 + recipe["boost"] * u))

        Mat.place = raise_limbs
    elif op == "shrimp":
        shrimp(recipe)
    elif op == "sissy":
        from free_squats import CalfPad

        src = CalfPad.setup

        def guards(self):
            src(self)
            for s in (-1, 1):
                for y in (-0.279, 0.71):
                    self.pf.box("Rubber boot", (0.072, 0.092, 0.058), (0.24 * s, y, 0.029), mat="rubber")
                self.pf.cyl(
                    "Axle cap",
                    0.034,
                    0.019,
                    (0.245 * s, self.roller.location.y, self.roller.location.z),
                    (0, 90, 0),
                    mat="steel",
                )
            self.pf.cyl(
                "Height lock",
                0.019,
                0.143,
                (0, self.pad.location.y + 0.062, 0.236),
                (0, 90, 0),
                mat="accent",
            )

        CalfPad.setup = guards
    else:
        raise ValueError(op)


def shrimp(recipe):
    from math import cos, sin, radians
    from free_squats import OneLeg
    from batch_templates import bent_leg
    from freebody import spread_hand

    base, contact = OneLeg.setup, OneLeg.measure

    def setup(t):
        base(t)
        spread_hand(t.p, "R", -1)
        t.skin_patches = ("leg.R", "foot.R")

    def fold(t, u):
        t.p.set_pelvis((0.041, 0.025 + 0.182 * u, 0.862 - 0.445 * u), pitch_deg=13 * u)
        t.p.set_spine(flex_x_deg=5 * u, head_pitch_deg=-9 * u)
        update()
        bent_leg(t.p, "L", t.ankles["L"], unit(0.155, -1, 0), 0, 0.101)
        hip = t.joint("upperleg01", "R")
        theta = radians(17 + 5 * u)
        knee = hip + t.p.upper_leg_len * unit(-0.207, sin(theta), -cos(theta))
        phi = radians(recipe.get("fold", 158) + 5 * u)
        foot = knee + t.p.lower_leg_len * unit(-0.044, sin(phi), -cos(phi))
        bent_leg(t.p, "R", foot, (knee - hip).normalized(), 149 + 11 * u, 0.05)
        t.ankle_targets = {"R": foot}

    def reach(t, u):
        t.loose("L", 1, "forward")
        sh = t.joint("upperarm01", "R")
        ankle = t.ankle_targets["R"]
        target = ankle + Vector((-recipe.get("reach", 0.049), -0.059, 0.068))
        wrist = sh + (target - sh).normalized() * min(
            (target - sh).length, 0.994 * (t.p.upper_arm_len + t.p.lower_arm_len)
        )
        t.palm("R", wrist, unit(-1, 0.266, -0.084), unit(0.064, 0.966, -0.79), unit(1, 0, 0))

    def measure(t, u, p, ids, patches, pen, clamp):
        contact(t, u, p, ids, patches, pen, clamp)
        for zone in ["leg.R", "foot.R"]:
            pen["hand / " + zone] = 1000 * patches["hand.R"].overlap(patches[zone])
        clamp["hand / ankle"] = (
            min(
                patches[zone].bvh.find_nearest(v)[3]
                for v in p[ids["hand.R"]][::18]
                for zone in ("leg.R", "foot.R")
            )
            * 1000
        )

    OneLeg.setup, OneLeg.place, OneLeg.arms, OneLeg.measure = setup, fold, reach, measure
