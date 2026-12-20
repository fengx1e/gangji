"""Kettlebell supports, real bell orientation and hinge/press trajectories."""

from math import sqrt
from series_bells import (
    Accessory,
    BellRig,
    Plank,
    Press,
    Recline,
    Row,
    SIDES,
    Vector,
    Y,
    Z,
    along,
    bent_leg,
    ease,
    rot,
    track,
    unit,
    update,
    window,
)


def install(ex, recipe, design):
    rig = design["params"]["pattern"]
    handlers = dict(
        recline=recline,
        plank=plank,
        row=row,
        press=press,
        access=accessory,
        squat=squat,
        hinge=hinge,
        split=split,
        rise=rise,
        power=power,
        core=core,
    )
    handlers[rig](recipe, design)


def recline(recipe, design):
    init, original = Recline.initialize, Recline.place
    arms, each = Recline.arms, Recline.each

    def initialize(self):
        init(self)
        if self.grasp == "L":
            from freebody import spread_hand

            spread_hand(self.p, "R", -1)
            self.ground_contacts = ["hand.R"]
        self.mat = self.action == "floor_arc"
        if self.mat:
            self.pf.pad("Exercise mat", (0.81, 1.704, 0.012), (0, 0.089, 0.006))
            self.clearance += 0.012
        if not self.high:
            for k, s in SIDES:
                self.ankles[k] = Vector((0.132 * s, -0.556, 0.079 if self.mat else 0.067))
                self.foot_floor[k] = self.ankles[k].z - 0.067
        if self.bridge:
            self.balanced = "circuit"
            self.poses = (1, 38, 73)

    def place(self, u):
        if self.high and self.action != "skull":
            return original(self, u)
        if self.bridge:
            up = window(u, 0, 0.211, 0.787, 1)
            angle = recipe.get("tilt", 27) * up
            self.trunk((0, 0, 0), -90 - angle, head=-1, flex=angle)
            self.rig.location += Vector((0, 0.345, 0.106)) - self.shoulders()
            update()
        else:
            self.trunk((0, 0, (0.537 if self.high else 0.105) + self.clearance), -90, head=5)
        for k, s in SIDES:
            bent_leg(self.p, k, self.ankles[k], unit(0.021 * s, -0.142, 1), 0, 0.037)

    def act(self, u):
        if self.action == "skull":
            return extension(self, u, 15, 71)
        if self.bridge:
            u = window(u, 0.206, 0.368, 0.394, 0.53) + window(u, 0.556, 0.726, 0.788, 0.959)
        return arms(self, u)

    def lift(self, k, s, u):
        if k not in self.tools:
            sh = self.joint("upperarm01", k)
            from freebody import flat_frame

            turn = flat_frame(s, 34)
            self.palm(
                k,
                Vector((s * 0.624, sh.y - 0.139, 0.029)),
                unit(s, 0.98, -0.212),
                turn @ (-Y),
                turn @ (-Z),
                True,
            )
        elif self.action == "squeeze":
            axis = -Y
            bottom = unit(-s, 0, -0.631)
            pos = self.shoulders() + Vector(
                (s * (0.087 - 0.169 * bottom.x * s), -0.116 + 0.044 * u, 0.307 + 0.233 * u)
            )
            self.attach(k, pos, axis, Z, unit(s * 0.304, -1, -0.164))
            along(self.tools[k], pos, axis, bottom)
        else:
            each(self, k, s, u)

    Recline.initialize, Recline.place, Recline.arms, Recline.each = initialize, place, act, lift


def extension(self, u, tilt, phase):
    """Construct the common sphere centre from the elbow and the forearm length."""
    sh = self.joint("upperarm01", "L")
    dx = 0.235 - sh.x
    yz = sqrt(self.p.upper_arm_len**2 - dx**2)
    elbow = rot(-tilt) @ Z * yz
    f = rot(-tilt - 7 - phase * u) @ Z
    point = self.shoulders() + elbow + (sqrt(self.p.lower_arm_len**2 - (0.235 - 0.141) ** 2) + 0.103) * f
    self.cup(point, f, unit(dx, elbow.y, elbow.z), unit(0, 0.88, 0.61))


def plank(recipe, design):
    base = Plank.place

    def place(self, u):
        base(self, u)
        if not self.transfer or not self.dip:
            return
        self.rig.location.z -= recipe.get("depth", 0.068) * self.dip
        update()
        for k, s in SIDES:
            ankle = self.ankle_targets[k]
            hip = self.joint("upperleg01", k)
            ankle.y = hip.y + sqrt(0.805**2 - (hip.x - ankle.x) ** 2 - (hip.z - ankle.z) ** 2)
            bent_leg(self.p, k, ankle, unit(s * 0.095, -0.5, -1), 75, 0.055)

    Plank.place = place


def row(recipe, design):
    base, act = Row.place, Row.each

    def place(self, u):
        if self.action == "leg":
            self.trunk((0, 0.118, 0.73), recipe.get("pitch", 57), head=-12)
            self.ankles["L"].y, self.ankles["R"].y = 0.315, -0.312
            self.feet(self.ankles, {})
            self.p.set_clavicle("L", 0, 7 - 16 * u)
            return
        if self.action != "gorilla":
            return base(self, u)
        self.trunk((0, 0.173, recipe.get("height", 0.702)), recipe.get("pitch", 54), head=-13, flex=15)
        self.feet(self.ankles, {}, 1.01, 0.324)
        for k, s in SIDES:
            self.p.set_clavicle(k, 0, 8 - 16 * max(u * s, 0))

    def each(self, k, s, u):
        if self.action == "leg" and k not in self.tools:
            knee = self.joint("lowerleg01", k)
            pos = knee + Vector(recipe.get("support", (0.089, 0.033, 0.089)))
            self.palm(k, pos, unit(-0.727, 0.283, -1), unit(0.918, -0.82, -0.525), -Z, True)
        elif self.action == "gorilla":
            pos = Vector(
                (
                    s * (0.117 + 0.032 * u),
                    -0.327 + recipe.get("row_back", 0.062) * u,
                    0.271 + recipe.get("row_lift", 0.266) * u,
                )
            )
            axis = unit(0.15 * s, 1, 0)
            self.attach(k, pos, axis, -Z, unit(0.831 * s, 1, 0.123))
            along(self.tools[k], pos, axis, -Z)
        else:
            act(self, k, s, u)

    Row.place, Row.each = place, each
    if design["rig"] == "leg":

        def setup(self):
            self.skin_patches = ("leg.R",)

        def measure(self, u, p, ids, patches, pen, contact):
            pen["forearm support"] = 1000 * patches["fore.R"].overlap(patches["leg.R"])
            contact["forearm support"] = 1000 * min(
                patches["leg.R"].bvh.find_nearest(x)[3] for x in p[ids["fore.R"]][::7]
            )

        Row.initialize, Row.measure = setup, measure


def rack(self, k, s, amt=0, upside=False):
    if upside:
        return self.hand(k, s, (0.651 * s, -1.04, -0.874), (0, 0, 1), axis=unit(0.154 * s, -1, 0), bottom=Z)
    arm = track(
        amt,
        [
            (0, unit(0.132 * s, -0.774, -1)),
            (0.41, unit(0.473 * s, -1, 0.013)),
            (0.78, unit(0.328 * s, -0.573, 0.887)),
            (1, unit(0.119 * s, -0.033, 1)),
        ],
    )
    fore = track(
        amt,
        [
            (0, unit(-0.283 * s, -0.157, 1)),
            (0.471, unit(-0.095 * s, -0.071, 1)),
            (1, unit(-0.029 * s, -0.053, 1)),
        ],
    )
    axis = unit((0.392 + 0.593 * amt) * s, -1 + 0.839 * amt, 0.031)
    bottom = unit(0.914 * s, 0.412 + 0.68 * amt, -0.49 - 0.385 * amt)
    if isinstance(self, Press) and self.action != "rack":
        fade = 1 - ease(amt, 0.0, 0.5)
        arm = arm.lerp(unit(0.269 * s, -0.743, -1), fade)
        fore = fore.lerp(unit(-0.236 * s, -0.231, 1), fade)
        bottom = bottom.lerp(unit(0.931 * s, 0.42, -0.328), fade)
    if self.action == "rack" and isinstance(self, Press):
        arm = unit(0.27 * s, -0.731, -1)
        fore = unit(-0.236 * s, -0.231, 1)
        bottom = unit(0.931 * s, 0.42, -0.328)
    self.hand(k, s, arm, fore, axis=axis, bottom=bottom)


def press(recipe, design):
    if design["rig"] in ("inverted", "rack"):
        design["range"] = (0.032, 0)
    BellRig.rack = rack

    def relax(self, k, s):
        self.loose(k, s, "sides")

    Press.balance = relax
    if design["rig"] == "other":
        base = Press.place

        def place(self, u):
            base(self, u)
            self.lift = min(1.0, max(0.0, (u - 0.392) / 0.597))
            self.p.set_clavicle("L", 11 * self.lift, 3 * (1 - self.lift))

        Press.place = place


def accessory(recipe, design):
    if design["rig"] == "extend":

        def arms(self, u):
            extension(self, u, 4, 79)

        Accessory.arms = arms
    elif design["rig"] in ("carry", "overhead"):
        carry(recipe, design)
    elif design["rig"] in ("supinated", "turning", "hammer"):
        if design.get("hold"):
            design["range"] = (0, 0.687)

        def curl(self, k, s, u):
            from rigging import grip_axis

            if k not in self.tools:
                return self.loose(k, s, "sides")
            hammer = self.action == "hammer"
            upper = unit((0.212 if hammer else 0.251) * s, -0.149, -1)
            fore = rot(-15 - (98 if hammer else 108) * u) @ unit(-0.029 * s, 0, -1)
            sup = grip_axis(fore, "supinated", s)
            neutral = grip_axis(fore, "neutral", s)
            if self.action == "turning":
                axis = neutral.lerp(sup, ease(u, 0, 0.438))
            else:
                axis = neutral if hammer else sup
            bottom = (
                unit(recipe.get("bell_cant", 0.593) * s, -0.159, -1)
                if hammer
                else unit(0.154 * s, -0.102 - 0.502 * u, -1)
            )
            self.hand(k, s, upper, fore, axis=axis, bottom=bottom)

        Accessory.each = curl


def carry(recipe, design):
    from bell_carry import install

    install(recipe, design)


def squat(recipe, design):
    from bell_lower import squat

    squat(recipe, design)


def hinge(recipe, design):
    from bell_lower import hinge

    hinge(recipe, design)


def split(recipe, design):
    from bell_lower import split

    split(recipe, design)


def rise(recipe, design):
    from bell_lower import rise

    rise(recipe, design)


def power(recipe, design):
    from bell_lower import power

    power(recipe, design)


def core(recipe, design):
    from bell_lower import core

    core(recipe, design)
