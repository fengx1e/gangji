"""Free-weight path changes in the sagittal plane, in Blender metres."""

from math import radians, sin, cos, pi
from batch_templates import unit


def swing(recipe):
    import balance
    from balance import Single

    bend = balance.bent_leg

    def squat(p, side, point, pole, tilt):
        s = 1 if side == "L" else -1
        bend(p, side, point, unit(recipe.get("knee_out", 0.59) * s, -1, 0.015), tilt, 0.243)

    balance.bent_leg = squat

    def arm(self, side, s, u):
        d = sin(pi * u) ** 3
        a = radians(22 + 58 * u - recipe.get("arc", 84) * d)
        return unit((0.073 + recipe.get("out", 0.19) * d) * s, -sin(a), -cos(a)), unit(
            -(0.61 + 0.34 * d) * s, -sin(a + 0.09), -cos(a + 0.09)
        )

    Single.arm_path = arm


def turnover(recipe):
    from bar_weightlifting import Lift, ShoulderLoad, humerus, SIDES
    from mathutils import Vector

    setup, transfer = Lift.leg_setup, Lift.transfer

    def prepare(self):
        setup(self)
        if self.snatch or self.double:
            raise ValueError("Expected a single clean")
        self.deficit = False
        self.half = recipe.get("half", 0.375)
        self.rack_offset = recipe.get("rack_offset", 0.009)

    def rotate(self, side, sign, finger, angle):
        # The last part of the turnover meets the held front rack with the same pole.
        phase = max(0, min(1, (26 - angle) / 180))
        # Keep the elbows outside the ribs until the bar reaches chest height.
        lag = recipe.get("turn_lag", 34) * sin(pi * phase) ** 2
        transfer(self, side, sign, finger, angle + lag - recipe.get("finish", 12) * phase**9)

    def rack(self, u):
        basis = self.rig.matrix_world.to_3x3().normalized()
        sh = (self.joint("upperarm01") + self.joint("upperarm01", "R")) * 0.5
        self.bar.location = sh + basis @ Vector((0, -0.082, 0.078 + self.rack_offset))
        for side, s in SIDES:
            rotate(self, side, s, basis @ unit(0, -1, 0.228), -154)
            humerus(self.p, side, 43 * s)
        return [self.bar, *self.goals.values()]

    Lift.leg_setup = prepare
    Lift.transfer = rotate
    ShoulderLoad.rack = rack


def skater(recipe):
    from free_jumps import Hop
    from studio import update

    place = Hop.place

    def wider(self, u):
        if not self.skate:
            raise ValueError("Expected alternating lateral bounds")
        place(self, u)
        shift = recipe.get("extra_stride", 0.138) * self.pattern(u)[-1]
        self.rig.location.x += shift
        for ankle in self.ankle_targets.values():
            ankle.x += shift
        update()

    Hop.place = wider


def strict_curl(recipe):
    from variants import Variations

    def curl(self, side, s, u):
        angle = radians(24 + recipe.get("arc", 114) * u)
        return unit(s * 0.249, -0.211, -1), unit(-s * 0.082 * (1 - u), -sin(angle), -cos(angle))

    Variations.arm_path = curl


def hinge(recipe):
    from free_legs import HingeBody
    from studio import update

    def place(self, u):
        self.p.set_pelvis((0, 0.03 + 0.237 * u, 0.86), pitch_deg=recipe.get("tilt", 72) * u)
        d = self.joint("upperleg01", "L") - self.ankles["L"]
        length = (self.p.upper_leg_len + self.p.lower_leg_len) * (0.992 - 0.043 * u)
        self.rig.location.z += (length**2 - d.x**2 - d.y**2) ** 0.5 - d.z
        update()
        self.p.set_spine(flex_x_deg=2 * u, head_pitch_deg=-4 * u)
        self.feet(self.ankles, {})

    HingeBody.place = place


def yates(recipe):
    from bar_motion import BarRow

    def setup(self):
        self.lower = True
        self.dead_stop = False
        self.stand(recipe.get("tilt", 29), 0.84, 0.117, 0.044)

    from upper import lean

    def sample(self, u):
        return self.symmetric(lean(6 + recipe.get("pull", 79) * u), lean(-18 - 11 * u), 0.255)

    BarRow.setup = setup
    BarRow.sample = sample


def side_hold(recipe):
    """Keep the lower hand and stacked feet planted while setting the top arm."""
    from supported import Side
    from mathutils import Matrix

    base = Side.place

    def support(self, u):
        if not self.hold or not self.plank:
            raise ValueError("Expected a side plank hold")
        self.roll = recipe.get("roll", -62.80)
        self.axis = Matrix.Rotation(radians(self.roll), 3, "Y")
        base(self, u)

    def raise_to_hold(self, side, s, u):
        t = min(1, u / 0.53)
        a = radians(8 + 59 * (1 - t) ** 2)
        return unit(sin(a), -0.18, cos(a)), unit(-0.01 - 0.168 * (1 - t), 0.03, 1)

    Side.place, Side.arm_path = support, raise_to_hold


def install(ex, recipe, design):
    handlers = {
        "side_hold": side_hold,
        "swing": swing,
        "turnover": turnover,
        "skater": skater,
        "strict_curl": strict_curl,
        "hinge": hinge,
        "yates": yates,
    }
    handlers[recipe["tune"]](recipe)
