"""Tracked, loaded walk. Model the working strides, not a repeated clean."""

from math import cos, pi, sin

from gait import lower_to_reach
from series_bells import Accessory, SIDES, Vector, ease
from series_flow import toe_height


def install(ex, recipe, design):
    rig = design["rig"]
    sand = rig == "sand"
    overhead = rig == "overhead"
    if sand:
        from series_props import Load

        actor = Load
    elif rig in ("overhead", "carry"):
        actor = Accessory
        if rig == "carry":
            from bell_carry import opposite_obliques

            opposite_obliques()
    else:
        raise ValueError(rig)
    design.pop("hold", None)
    original_configure = actor.configure
    original_measure = getattr(actor, "measure", None)

    def configure(self):
        original_configure(self)
        self.balanced = "circuit"
        self.poses = (1, 12, 34)
        self.free_feet()

    def place(self, u):
        self.squatting = 0.0
        phase = u * 2
        ankles, pitches = {}, {}
        for k, sign in SIDES:
            t = (phase + (0.5 if sign < 0 else 0.0)) % 1
            # Heel strike to toe-off lasts 56% of a stride. World-space
            # velocity is zero during stance after adding the camera dolly.
            lift = max(0, sin(pi * max(0, t - 0.56) / 0.44))
            travel = 0.81 * (t - 0.28 - ease(t, 0.56, 1))
            tilt = 24 * lift * (1 - ease(t, 0.70, 0.90))
            h = toe_height(tilt) + 0.0006 + 0.063 * lift
            ankles[k] = Vector((0.103 * sign, travel - 0.042, h))
            pitches[k] = tilt
        wave = 2 * pi * phase
        self.trunk(
            (0.024 * sin(wave), 0.014, 0.851 - 0.023 * cos(2 * wave)),
            3 if sand else 1,
            yaw=2.5 * cos(wave),
            twist=-2.5 * cos(wave),
            shrug=8 if overhead else 0,
        )
        lower_to_reach(self, ankles)
        self.feet(ankles, pitches, 0.069, 0.078)

    def measure(self, u, p, ids, patches, pen, contact):
        if original_measure:
            original_measure(self, u, p, ids, patches, pen, contact)
        contact["stance"] = min(abs(float(p[ids["foot." + k], 2].min())) * 1000 for k, _ in SIDES)

    def sample(self, p, ids):
        return {
            "sole_mm": [1000 * float(p[ids["foot." + k], 2].min()) for k, _ in SIDES],
            "foot_y": [float(p[ids["foot." + k], 1].mean()) for k, _ in SIDES],
            "wrists_above_head_mm": [
                1000 * (self.joint("wrist", k).z - self.p.bone_world_head("head").z)
                for k, _ in SIDES
                if k in getattr(self, "tools", {})
            ],
        }

    actor.configure, actor.place, actor.measure, actor.sample_metrics = configure, place, measure, sample
