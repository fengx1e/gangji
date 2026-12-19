"""Closed platforms, foot-driven lifts and motion-specific corrections for the lower body."""

from math import radians, sin, pi
import numpy as np
from mathutils import Vector
from batch_templates import unit, bent_leg, ramp
from rigging import SIDES
from studio import update
from qa_check import signed
from variants import patch


def box(recipe):
    """The tread is part of one closed box, with recessed carry slots on each short face."""
    from assemblies import Equipment
    from bar_supports import Step
    from balance import Balance

    def platform(self, h, y, size, center_x=0):
        pf = self.factory
        h = recipe["height"]
        x = center_x
        width, depth = size[0], recipe["depth"]
        y -= (depth - size[1]) / 2
        pf.box(
            "Plyo box",
            (width - 0.008, depth - 0.008, h - 0.045),
            (x, y, (h - 0.045) / 2 + 0.008),
            mat="frame_mid",
            bevel=0.013,
        )
        for s in (-1, 1):
            xx = x + s * (width * 0.5 - 0.004)
            pf.box("Carry slot", (0.004, 0.137, 0.039), (xx, y, h * 0.678), mat="rubber", bevel=0.002)
            pf.box("Carry lip", (0.009, 0.15, 0.014), (xx, y, h * 0.678 + 0.025), mat="frame")
            for d in (-1, 1):
                pf.cyl(
                    "Fastener",
                    0.008,
                    0.005,
                    (xx, y + d * (depth * 0.5 - 0.04), h * 0.85),
                    (0, 90, 0),
                    mat="steel",
                )
        pf.box("Skid", (width, depth, 0.018), (x, y, 0.009), mat="rubber", bevel=0.007)
        return pf.pad("Platform pad", (width, depth, 0.042), (x, y, h - 0.021))

    Equipment.platform = platform
    src = Step.leg_setup

    def setup(t):
        src(t)
        t.ankles["L"].z += recipe["height"] - t.h
        t.foot_floor["L"] = t.h = recipe["height"]

    Step.leg_setup = setup
    old = Balance.calibrate_feet

    def fit(t, pose):
        t.ankles["L"].z += recipe["height"] - t.height
        t.height = t.foot_floor["L"] = recipe["height"]
        old(t, pose)

    Balance.calibrate_feet = fit

    def metric(self, p, ids):
        return {
            "step_mm": 1000 * recipe["height"],
            "shoe_z": [float(p[ids["foot." + s], 2].min()) * 1000 for s in ("L", "R")],
        }

    Balance.sample_metrics = Step.sample_metrics = metric


def calves(recipe):
    from dumbbell_motion import CalfRaise

    def setup(self):
        self.unilateral = False
        self.fixed = dict.fromkeys(self.fixed, False)
        self.posture = "standing"
        self.h = 0.11
        self.stop = self.pf.pad("Step tread", (0.543, 0.169, 0.022), (0, -0.22, self.h - 0.011))
        self.pf.box(
            "Step base", (0.521, 0.156, self.h - 0.023), (0, -0.22, (self.h - 0.023) / 2), mat="frame_mid"
        )
        self.offsets = []
        for u in np.linspace(0, 1, 13):
            self.place(u)
            self.offsets.append(0.0007 - float(signed(patch(self, "foot.L"), self.stop).min()))
        self.extra_contacts = {"step." + s: ("foot." + s, self.stop) for s, _ in SIDES}

    def place(self, u):
        angle = -14 + 40 * u
        delta = float(np.interp(u, np.linspace(0, 1, 13), self.offsets)) if len(self.offsets) == 13 else 0
        rise = 0.158 * sin(radians(angle)) + delta
        self.p.set_pelvis((0, 0.031, 0.86 + self.h + rise))
        for s, d in SIDES:
            a = Vector((d * 0.136, -0.038 - 0.067 * sin(radians(angle)), self.h + 0.071 + rise))
            bent_leg(self.p, s, a, unit(d * 0.11, -1, 0), angle)

    def metric(self, p, ids):
        return {
            "heel_height_mm": [
                round(float(np.quantile(a[a[:, 1] > np.quantile(a[:, 1], 0.85), 2], 0.02)) * 1000, 2)
                for a in (p[ids["foot." + s]] for s, _ in SIDES)
            ]
        }

    CalfRaise.setup, CalfRaise.place = setup, place
    CalfRaise.foot_measurements = lambda t, u, s: (t.foot_anchors[s], None)
    CalfRaise.sample_metrics = metric


def lower(recipe):
    from batch_templates import SquatHinge, Lunge
    from bar_power import Drive, window
    from compound import Circuit, Power
    from balance import Stride

    op = recipe["tune"]
    if op == "lunge":
        # Allow the bells to fall just in front of the thighs after stepping out.
        def path(self, side, s, u):
            f = ramp(abs(u) / 0.236)
            return unit(s * (0.34 - 0.13 * f), -0.08 - 0.56 * f, -1), unit(
                s * (0.155 - 0.335 * f), -0.13 - 0.73 * f, -1
            )

        Lunge.arm_path = path
    elif op == "rdl":
        tilt = recipe.get("tilt")
        if tilt is not None:
            original = SquatHinge.place

            def hinge(self, u):
                pitch = 96 if self.params.get("support") == "step" else 82
                original(self, u * tilt / pitch)

            SquatHinge.place = hinge

        def path(self, side, s, u):
            shift = 0.37 if tilt and tilt <= 65 else 0.46
            return unit(s * 0.161, -0.355 + shift * u, -1), unit(-s * 0.055, -0.453 + 0.605 * u, -1)

        SquatHinge.arm_path = path
    elif op == "hip":

        def place(self, u):
            self.p.set_pelvis((0, 0.033 + 0.211 * u, self.root_z - 0.107 * u), pitch_deg=67 * u)
            self.p.set_spine(head_pitch_deg=-11 * u)
            for k, s in SIDES:
                bent_leg(self.p, k, self.ankles[k], unit(0.22 * s, -1, 0), 0)

        SquatHinge.place = place
    elif op == "depth":

        def place(self, u):
            self.p.set_pelvis((0, 0.033 + 0.207 * u, self.root_z - recipe["depth"] * u), pitch_deg=13 * u)
            self.p.set_spine(head_pitch_deg=-9 * u)
            for side, s in SIDES:
                bent_leg(self.p, side, self.ankles[side], unit(s * 0.317, -1, 0), 0, 0.12)

        SquatHinge.place = place
    elif op == "squat_press":
        src = Drive.place

        def place(self, u):
            src(self, u)
            dip = window(u, 0.01, 0.29, 0.29, 0.472)
            self.p.rig.location.z -= recipe["drop"] * dip
            update()
            for s, d in SIDES:
                bent_leg(self.p, s, self.ankle_targets[s], unit(d * 0.32, -1, 0), 0, 0.22)

        Drive.place = place
    elif op == "side":
        src = Stride.stride

        def stride(self, u):
            a, t, z, center, tilt = src(self, u)
            x, y, h = center
            return a, t, z, (x, y, h + 0.026 * u), tilt * 0.83

        Stride.stride = stride
    elif op == "complex":
        src = Circuit.place

        def place(self, u):
            src(self, u)
            t = u * 89
            press = sin(pi * ramp(t / 10)) if self.rows else sin(pi * ramp((t - 12) / 16))
            # Flatten the hip/shoulder line at the bottom of the push-up.
            self.p.rig.location.z += recipe["lift"] * press + 0.026 * self.lift
            update()
            for s, d in SIDES:
                pole = unit(
                    d * (0.08 + 0.07 * self.planted), -0.02 - 0.98 * self.planted, -1 + self.planted
                )
                bent_leg(self.p, s, self.ankle_targets[s], pole, 41 * (1 - self.planted))

        Circuit.place = place
    elif op == "snatch":
        src = Power.arm_path

        def path(self, side, s, u):
            return src(self, side, s, u - 0.007 * sin(pi * u))

        Power.arm_path = path
    else:
        raise ValueError(op)


def install(ex, recipe, design):
    if recipe["tune"] == "box":
        box(recipe)
    elif recipe["tune"] == "calf":
        calves(recipe)
    else:
        lower(recipe)
