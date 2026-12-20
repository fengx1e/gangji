"""Lower-body kettlebell profiles. Times are normalized phases of the same 90-frame cycle."""

from refine_bells import rack
from series_bells import (
    Ballistic,
    Core,
    Hinge,
    Rise,
    SIDES,
    Split,
    Squat,
    Vector,
    X,
    Z,
    along,
    bell_curve,
    bent_leg,
    ease,
    rot,
    track,
    unit,
    update,
    window,
)


def squat(recipe, design):
    def place(self, u):
        self.squat(u, flare=0.568, drop=recipe.get("depth", 0.474), tilt=19)
        self.pry = 0.728 * u

    def arms(self, u):
        if self.common:
            self.goblet(0.007 * u, 0.066 * u)
        else:
            self.rack("L", 1)
            self.loose("R", -1, "sides")

    Squat.place, Squat.arms = place, arms


def hinge(recipe, design):
    def place(self, u):
        self.depth = u
        kick = self.action == "kick"
        self.trunk((0, 0.024 + 0.203 * u, 0.845 - (0.052 if kick else 0.036) * u), 66 * u, head=-12 * u)
        self.feet(self.ankles, {"R": 42} if kick else {}, 0.198, 0.137)

    old = Hinge.arms

    def arms(self, u):
        if not self.common:
            return old(self, u)
        sh = self.shoulders()
        pos = Vector((0, sh.y - 0.185 + 0.2 * u, sh.z - 0.484 - 0.014 * u))
        self.shared_pose(pos, X, -Z, unit(0, -0.284, -1), (1.27, 0.31, 0.071))

    Hinge.place, Hinge.arms = place, arms


def split(recipe, design):
    if design["rig"] == "turn":

        def rotate(self, u):
            t = ease(u, 0.65, 0.965)
            self.step_back(ease(u, 0, 0.65), 0, recipe.get("turn", 49) * t, forward=True)

        Split.place = rotate
        return
    base = Split.each

    def each(self, k, s, u):
        if self.action == "walk" and recipe.get("front_rack"):
            rack(self, k, s)
        else:
            base(self, k, s, u)

    Split.each = each


def core(recipe, design):
    def place(self, u):
        self.trunk(
            (0.168 * u, 0.018 + 0.152 * u, 0.827 - 0.054 * u),
            26 * u,
            -42 * u,
            -16 * u,
            twist=29 * u,
            side=-18 * u,
            head=-13 - 29 * u,
        )
        self.ankle_targets = self.ankles
        for k, s in SIDES:
            bent_leg(self.p, k, self.ankles[k], unit(-0.323 + 0.196 * s, -1, 0), 0, -s * 0.494)
        head = self.p.pose["head"]
        head.rotation_quaternion = head.rotation_quaternion @ rot(-42 - 19 * u, "Y").to_quaternion()
        update()

    def arms(self, u):
        rack(self, "L", 1, 1)
        sh = self.joint("upperarm01", "R")
        self.p.pose_arm_relaxed(
            "R", sh + unit(-0.304 * (1 - u) + 0.156 * u, -0.198, -1) * 0.478, unit(-0.291, 1, 0)
        )

    Core.place, Core.arms = place, arms


def rise(recipe, design):
    # Keep the named 'finish with a bent arm' variant. At setup the same-side knee
    # points up rather than falling across the straight contralateral leg.
    place = Rise.place

    def bend(self, u):
        place(self, u)
        roll = ease(max(0, (u - 0.16) / 0.84), 0, 0.276)
        bent_leg(
            self.p, "L", self.ankles["L"], unit(0.068 + 0.433 * roll, -roll, 1 - 0.412 * roll), 0, 0.135
        )

    Rise.place = bend


def split_jerk(self, u, recipe):
    dip = window(u, 0, 0.116, 0.147, 0.24)
    catch = window(u, 0.241, 0.353, 0.419, 0.665)
    self.throw = window(u, 0.158, 0.361, 0.742, 0.985)
    step = ease(u, 0.214, 0.36)
    # Recover the front foot partway, draw the rear foot in, then close.
    first, second, close = ease(u, 0.461, 0.545), ease(u, 0.558, 0.666), ease(u, 0.663, 0.745)
    front = step - 0.536 * first - 0.464 * close
    back = step - second
    a = {
        "L": Vector(
            (
                0.141,
                -0.032 - recipe.get("front", 0.313) * front,
                0.067 + 0.076 * bell_curve(step) + 0.043 * (bell_curve(first) + bell_curve(close)),
            )
        ),
        "R": Vector(
            (
                -0.139,
                -0.032 + recipe.get("rear", 0.372) * back,
                0.067 + recipe.get("lift", 0.108) * back + 0.079 * bell_curve(back),
            )
        ),
    }
    self.trunk(
        (
            0,
            0.019 - 0.083 * front + 0.078 * back,
            0.848 - 0.097 * dip - 0.073 * max(front, back) - 0.149 * catch,
        ),
        5 * dip + 4 * catch,
    )
    self.feet(a, {"R": 47 * back})


def power(recipe, design):
    base, arms, each = Ballistic.place, Ballistic.arms, Ballistic.each

    def place(self, u):
        if self.action == "split_jerk":
            return split_jerk(self, u, recipe)
        base(self, u)
        if self.swing:
            d = 1 - self.unfold
            self.trunk(
                (0, 0.022 + 0.172 * d, 0.844 - 0.268 * d + 0.143 * self.hike * d),
                d * (42 + 16 * self.hike),
                flex=(22 - 6 * self.hike) * d,
                head=-12 * d,
            )
            self.feet(self.ankles, {}, 0.884, 0.303)
        if self.press and recipe.get("close_clean"):
            # Maintain a hip hinge while the handles pass the knees on the return.
            d = 1 - ease(self.t, 0.275, 0.725)
            self.trunk(
                (0, 0.022 + 0.175 * d, 0.847 - 0.243 * d + 0.12 * self.hike),
                d * (39 + 17 * self.hike),
                flex=(24 - 6 * self.hike) * d,
                head=-12 * d,
                shrug=9 * window(self.t, 0.382, 0.593, 0.691, 0.874),
            )
            self.feet(self.ankles, {}, 0.9, 0.31)
        if self.press:
            catch = window(u, 0.492, 0.588, 0.627, 0.729)
            if catch:
                self.rig.location.z -= 0.058 * catch
                update()
                self.feet(self.ankles, {}, 0.858, 0.294)

    def swing(self, u):
        if not self.swing:
            return arms(self, u)
        angle = track(
            self.t,
            [
                (0, -24),
                (0.228, recipe.get("angle", 42)),
                (0.476, recipe.get("sweep", -1)),
                (0.817, -74),
                (1, -92),
            ],
        )
        f = rot(angle) @ (-Z)
        down = rot((angle + 9 * self.lift) * ease(self.t, 0, 0.149)) @ (-Z)
        center = self.shoulders() + f * 0.503
        if self.t < 0.173:
            center.z += (0.259 - center.z) * (1 - ease(self.t, 0, 0.173))
        if self.common:
            self.shared_pose(center, X, down, f, (1, 0.331, 0.04))
        else:
            center.x += recipe.get("offset", 0.037)
            self.attach("L", center, X, f, unit(1, 0.319, 0.031))
            along(self.tools["L"], center, X, down)
            self.balance("R", -1)

    def close(self, k, s, u):
        paired = self.press and recipe.get("close_clean")
        if (
            not (self.action == "clean" or paired)
            or self.t <= 0.35
            or k not in self.tools
            or (paired and self.t >= 0.999)
        ):
            return each(self, k, s, u)
        t = self.t
        arm = track(
            t,
            [
                (0.35, unit(0.184 * s, 0.471 * self.hike + 0.039, -1)),
                (0.528, unit(0.454 * s, -0.232, -0.895)),
                (0.711, unit(0.487 * s, -0.593, -0.537)),
                (1, unit(0.331 * s, -0.621, -1)),
            ],
        )
        fore = track(
            t,
            [
                (0.35, unit(-(0.56 if paired else 0.705) * s, 0.79 * self.hike - 0.291, -1)),
                (0.53, unit(-0.39 * s, -0.575, -0.612)),
                (0.727, unit(-0.383 * s, -0.792, 0.421)),
                (1, unit(-0.226 * s, -0.226, 1)),
            ],
        )
        axis = track(
            t,
            [
                (0.35, unit(s, -0.207, 0)),
                (0.482, unit(s, -0.207, 0)),
                (0.714, unit(0.75 * s, -0.547, 0.412)),
                (1, unit(0.34 * s, -1, 0.04)),
            ],
        )
        bottom = track(
            t,
            [
                (0.35, unit(0, 0.577 * self.hike, -1)),
                (0.405, unit(0, 0.577 * self.hike, -1)),
                (0.555, unit(0.16 * s, -0.784, -0.79)),
                (0.709, unit(0.497 * s, -0.496, 1)),
                (0.811, unit(0.875 * s, -0.078, 0.696)),
                (1, unit(0.931 * s, 0.42, -0.328)),
            ],
        )
        self.hand(k, s, arm, fore, axis=axis, bottom=bottom)

    Ballistic.place, Ballistic.arms, Ballistic.each = place, swing, close
