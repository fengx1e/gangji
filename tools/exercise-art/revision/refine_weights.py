"""Constrain the wrist path in the local elbow plane, retaining the stock palm rig."""

from math import radians, sin, cos
from batch_templates import unit, ramp
from studio import update


def curls(ex, recipe):
    import variants
    from dumbbell_motion import StrictCurl

    rotate = ex.params.get("grip") == "rotating"
    base = variants.Variations if rotate else StrictCurl

    class Aligned(base):
        def arm_path(self, side, s, u):
            if rotate:
                # Complete supinated flexion before pronating for the eccentric.
                u = ramp(u / 0.33) - ramp((u - 0.53) / 0.31)
            a = radians(recipe["start"] * (1 - u) + recipe["peak"] * u)
            elbow_x, elbow_y = recipe["arm"]
            sweep = recipe.get("converge", 0.08) * u + recipe.get("rest_x", 0) * (1 - u)
            return unit(s * elbow_x, -elbow_y, -1), unit(-s * sweep, -sin(a), -cos(a))

        def sample_metrics(self, p, ids):
            return {
                "arms": {
                    k: [
                        list(self.p.bone_world_head(part + "." + k))
                        for part in ("upperarm01", "lowerarm01", "wrist")
                    ]
                    for k in self.sides
                }
            }

    if ex.params.get("upper_variant") == "spider":
        from upper import FreeUpper
        from rows import training_bench

        FreeUpper.bench = training_bench
    variants.variant_for = lambda _: Aligned


def install(ex, recipe, design):
    if recipe.get("ankle_y"):
        rear_stance(recipe)
    if recipe.get("tune") == "curl":
        curls(ex, recipe)
    elif recipe["tune"] in ("level", "rear_row", "rack_press"):
        shoulder(recipe)
    elif recipe["tune"] == "walk":
        walk(recipe)
    elif recipe["tune"] in ("idle", "fly", "squeeze", "row", "roman"):
        {"idle": idle_arm, "fly": fly, "squeeze": squeeze, "row": row, "roman": roman}[recipe["tune"]](
            recipe
        )
    else:
        raise ValueError(recipe.get("tune"))


def idle_arm(recipe):
    """The free arm stays alongside the body rather than following the loaded arm."""
    from mathutils import Vector
    from batch_templates import UpperDumbbells

    def idle(self, side, s):
        shoulder = self.p.bone_world_head("upperarm01." + side)
        if self.ex.motion == "卧姿推举":
            offset, pole = (s * 0.086, -0.498, -0.061), (s, 0, -0.25)
        elif recipe.get("hip"):
            hip = self.p.bone_world_head("upperleg01." + side)
            self.p.pose_arm_relaxed(side, hip + Vector((s * 0.127, -0.064, 0.145)), (s, 0.3, 0))
            return
        else:
            offset, pole = (s * 0.068, -0.090, -0.510), (s, 0.76, 0)
        self.p.pose_arm_relaxed(side, shoulder + Vector(offset), pole)

    UpperDumbbells.idle = idle


def fly(recipe):
    from dumbbell_motion import UpperArc

    def path(self, side, s, u):
        angle = radians(2 + 97 * u)
        bend = radians(19 + 12 * u)
        return unit(s * sin(angle), -0.07, cos(angle)), unit(
            s * sin(angle - bend), -0.16, cos(angle - bend)
        )

    from variants import Variations

    UpperArc.arm_path = Variations.arm_path = path


def squeeze(recipe):
    from variants import SharedPress

    base = SharedPress.shared_path

    def shared_path(self, sh, u):
        base(self, sh, u)
        self.bell.location.y = sh.y - 0.277 - (recipe["reach"] - 0.277) * u
        self.bell.location.z = sh.z - 0.17 + 0.042 * u

    SharedPress.shared_path = shared_path


def row(recipe):
    from rows import training_bench
    from supported import SupportedRow, FreeUpper
    from mathutils import Vector

    src = SupportedRow.setup

    place_body = SupportedRow.place

    def place(self, u):
        if self.flat:
            place_body(self, u)
        else:
            self.p.set_pelvis((0, 0.14, recipe.get("height", 0.718)), pitch_deg=self.pitch)
            self.p.set_spine(head_pitch_deg=-9)
            self.put_legs(self.ankles)

    def setup(self):
        src(self)
        if self.flat:
            # Longitudinal spine between the two T-shaped feet.
            z = self.chest_pad.location.z
            self.pf.box("Longeron", (0.079, 1.154, 0.08), (0, 0.09, z - 0.073))
            for y in (-0.465, 0.645):
                for s in (-1, 1):
                    self.pf.box("Boot", (0.069, 0.147, 0.049), (s * 0.226, y, 0.0245), mat="rubber")

    def path(self, side, s, u):
        if self.flat:
            return unit(s * (0.325 + 0.265 * u), 0.024 + 0.728 * u, -1 + 1.92 * u), unit(
                s * 0.045, -0.076 - 0.142 * u, -1
            )
        return unit(s * (0.34 + 0.16 * u), 0.05 + 0.79 * u, -1 + 1.71 * u), unit(
            s * 0.025, -0.09 + 0.18 * u, -1
        )

    def idle(self, side, s):
        # Brace the unloaded hand on the working edge of the actual cushion.
        pad = self.chest_pad
        pt = pad.matrix_world @ Vector(
            (s * recipe.get("edge", 0.185), -pad.dimensions.y * 0.5 + 0.16, 0.017)
        )
        self.p.pose_arm_relaxed(side, pt, (s, 1, 0.2))

    FreeUpper.bench = training_bench
    SupportedRow.setup, SupportedRow.arm_path, SupportedRow.idle = setup, path, idle
    SupportedRow.place = place


def roman(recipe):
    from compound import Roman
    from linear import box_beam
    from mathutils import Vector

    src = Roman.setup

    def setup(self):
        src(self)
        pf = self.pf
        rest = self.extra_contacts["Hip rest"][1]
        heel = self.extra_contacts["Foot rest"][1]
        a = heel.location + Vector((0, -0.091, -0.125))
        b = rest.location + Vector((0, -0.057, -0.083))
        box_beam(pf, "Diagonal support", a, b, 0.083, 0.073)
        for y in (0.043, 0.678):
            pf.box("Cross rail", (0.63, 0.093, 0.047), (0, y, 0.0235))
            for s in (-1, 1):
                pf.box("Shoe", (0.064, 0.098, 0.052), (s * 0.295, y, 0.026), mat="rubber")
        pf.cyl("Adjustment pin", 0.029, 0.115, a.lerp(b, 0.77), (0, 90, 0), mat="accent")

    Roman.setup = setup


def shoulder(recipe):
    from dumbbell_motion import DynamicPress, UpperArc, lockout
    from rows import training_bench
    from upper import FreeUpper

    if recipe["tune"] == "rear_row":
        FreeUpper.bench = training_bench

        def rear(self, side, s, u):
            # Drive the elbow outwards. The forearm stays below it.
            return unit(s * (0.31 + 0.76 * u), -0.033 + 0.33 * u, -1 + 1.48 * u), unit(
                s * 0.056, -0.12 - 0.48 * u, -1
            )

        UpperArc.arm_path = rear
    elif recipe["tune"] == "rack_press":

        def lift(self, side, s, u):
            f = ramp((u - 0.435) / 0.565)
            return unit(s * 0.42, -0.62, -recipe.get("fold", 0.645)).slerp(lockout(s)[0], f), unit(
                -s * 0.125, -0.063, 1
            )

        DynamicPress.arm_path = lift
    elif recipe["tune"] == "level":

        def lift(self, side, s, u):
            return unit(s * (0.27 + 0.73 * u), -0.22, -1 + 1.026 * u), unit(
                -s * (0.11 + 0.48 * u), -0.54, -1 + 0.691 * u
            )

        UpperArc.arm_path = lift
    else:
        raise ValueError(recipe["tune"])

    def metric(self, p, ids):
        return {
            "arms": {
                k: [
                    list(self.p.bone_world_head(part + "." + k))
                    for part in ("upperarm01", "lowerarm01", "wrist")
                ]
                for k in self.sides
            }
        }

    UpperArc.sample_metrics = DynamicPress.sample_metrics = metric


def walk(recipe):
    from math import pi, sqrt
    from dumbbell_motion import LoadedWalk, lockout
    from rigging import SIDES

    def place(self, u):
        phase = 2 * pi * u
        feet = {k: v.copy() for k, v in self.ankles.items()}
        for side, s in SIDES:
            feet[side].y = 0.01 - s * recipe["stride"] * cos(phase)
            feet[side].z += max(0, -s * sin(phase)) * 0.073
        self.p.set_pelvis((0.021 * sin(phase), 0.021, 0.871), yaw_deg=3 * cos(phase))
        self.p.set_spine(twist_z_deg=-4 * cos(phase))
        reach = 0.994 * (self.p.upper_leg_len + self.p.lower_leg_len)
        lower = 0
        for side, s in SIDES:
            d = self.p.bone_world_head("upperleg01." + side) - feet[side]
            lower = max(lower, d.z - sqrt(max(0.01, reach**2 - d.x**2 - d.y**2)))
        self.p.rig.location.z -= lower
        update()
        self.ankle_targets = feet
        self.put_legs(feet)

    def path(self, side, s, u):
        if self.overhead:
            return lockout(s)
        swing = s * 0.077 * cos(2 * pi * u)
        return unit(s * 0.30, swing, -1), unit(s * 0.18, swing - 0.08, -1)

    LoadedWalk.place, LoadedWalk.arm_path = place, path
    LoadedWalk.poses = (1, 23, 45)


def rear_stance(recipe):
    from batch_templates import UpperDumbbells

    base = UpperDumbbells.calibrate_feet

    def calibrate(self, pose_at_rest):
        self.base_xyz = (0, 0.14, recipe.get("height", 0.809))
        for s, a in self.ankles.items():
            a.y = recipe.get("ankle_y", 0.424)
            a.x = recipe.get("ankle_x", 0.211) * (1 if s == "L" else -1)
        base(self, pose_at_rest)

    UpperDumbbells.calibrate_feet = calibrate
