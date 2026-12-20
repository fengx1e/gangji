"""Elastic resistances from the authored stance, with anchors following the supports."""

from math import cos, pi
from series_bands import ease, line, Handles, Legs, RADIUS, SIDES, Vector, Z, rot, unit


def install(ex, recipe, design):
    action = design["rig"]
    if action == "chop":
        from series_bands import X

        def limb(self, k, s, u):
            axis = rot(-41 + 82 * u, "Z") @ X
            f = axis.cross(Z)
            pos = self.shoulders() + recipe.get("span", 0.536) * f - 0.065 * Z + 0.071 * s * axis
            return self.attach(k, pos, axis * s, f, 0.941 * s * axis - 0.692 * Z - 0.13 * f), axis * s

        Handles.limb = limb
    elif action == "clam":
        from lateral_floor import Lateral, tilt_sole, bent_leg

        old = Lateral.place

        def place(self, u):
            old(self, u)
            # The heel stays in the lower foot's frame as the femur rotates.
            k = self.above
            bent_leg(self.p, k, self.ankle_targets[k], unit(-1, 0.015, 0.198 + 2.58 * u), -45, 0.025)
            tilt_sole(self, k, rot(-90, "Y"))

        Lateral.place = place
    elif action in ("squat", "morning", "overhead", "rdl", "through", "face"):
        upper(ex, recipe, action)
    else:
        lower(recipe, action)


def upper(ex, recipe, action):
    if action == "squat":
        ex.params["handles"] = True
    configure, place, limb = Handles.configure, Handles.place, Handles.limb

    def setup(self):
        if action == "squat":
            self.action = "overhead"
        configure(self)
        if action == "squat":
            for s in (-1, 1):
                self.pf.box(
                    "Toe strap",
                    (0.128, 0.046, 0.004),
                    (s * (self.width + 0.091), -0.094, 0.002),
                    mat="elastic",
                    bevel=0.001,
                )
        if action == "face":
            self.ankles["L"].y, self.ankles["R"].y = -0.232, 0.135
        if action in ("through", "face"):
            for k, s in SIDES:
                for loop in self.webbing.pop(k, ()):
                    loop.hide_render = True
                self.sticks[k].data.materials[0] = self.pf.mats["elastic"]
                self.sticks[k].scale.z = 1.09

    def stand(self, u):
        if action in ("morning", "rdl", "through"):
            d = 1 - u if action == "through" else u
            pitch = {"morning": 62, "rdl": 69, "through": 64}[action] * d
            self.trunk((0, 0.019 + 0.211 * d, 0.846 - 0.039 * d * d), pitch, head=-pitch * 0.227)
            self.feet(self.ankles, {}, 0.571 if action == "through" else 0.146)
        elif action == "squat":
            self.squat(u, flare=0.31 + 0.036 * u, tilt=19)
        elif action == "face":
            self.trunk((0, 0.011, 0.798), -4, forward=9 - 18 * u)
            self.feet(self.ankles, {})
        else:
            place(self, u)

    def frame(self, k, s, u):
        if action in ("overhead", "squat"):
            a = u if action == "overhead" else 0
            return self.fk(
                k,
                s,
                unit((0.872 if action == "squat" else 0.531) * s, -0.778, -1.321).lerp(
                    unit(0.19 * s, -0.08, 1), a
                ),
                unit(-0.032 * s, -0.231, 1).lerp(unit(-0.086 * s, -0.045, 1), a),
                "pronated",
            )
        if action == "rdl":
            return self.fk(
                k, s, (s * 0.293, -0.257 + 0.289 * u, -1), (s * 0.047, -0.349 + 0.527 * u, -1), "pronated"
            )
        if action == "through":
            point = self.shoulders() + Vector(
                (s * 0.058, 0.241 - 0.481 * u, -0.421 - 0.057 * (1 - (2 * u - 1) ** 2))
            )
            axis = unit(0, 1, -0.123)
            return self.attach(k, point, axis, -Z, unit(s, 0.42, 0.06)), axis
        return limb(self, k, s, u)

    if action == "squat":
        original = Handles.arms

        def tie(self, u):
            original(self, u)
            for k, s in SIDES:
                band = self.ties[k]
                start = Vector((s * (self.width + 0.065), -0.094, 0.012))
                endpoint = band.location * 2 - start
                line(band, Vector((s * (self.width + 0.142), -0.094, 0.012)), endpoint)

        Handles.arms = tie
    Handles.configure, Handles.place, Handles.limb = setup, stand, frame


def lower(recipe, action):
    configure, place, arms = Legs.configure, Legs.place, Legs.arms
    if action == "thrust":

        def bench(self, y, h, w, d):
            # Longitudinal beam and two transverse feet under a crosswise flat bench.
            pf = self.pf
            pad = pf.pad("Flat pad", (1.128, d, 0.066), (0, y, h - 0.033))
            pf.box("Rail", (1.026, 0.068, 0.061), (0, y, h - 0.096))
            for s in (-1, 1):
                x = s * 0.413
                pf.box("Seat leg", (0.077, 0.084, h - 0.122), (x, y, (h - 0.122) * 0.5))
                pf.box("Foot", (0.097, 0.454, 0.047), (x, y, 0.0235), mat="frame_mid")
                for a in (-1, 1):
                    pf.box("Cap", (0.099, 0.051, 0.053), (x, y + 0.229 * a, 0.0265), mat="grip")
            return pad

        Legs.bench = bench

    def setup(self):
        configure(self)
        if action == "out":
            pf = self.pf
            x, y = -0.445, -0.296
            pf.box("Upright", (0.064, 0.065, 1.054), (x, y, 0.527), mat="frame_mid")
            pf.box("Foot", (0.193, 0.387, 0.056), (x, y, 0.028))
            pf.cyl("End collar", 0.039, 0.025, (x, y, 1.041), mat="steel")
            self.grip("R", pf.cyl("Grip", RADIUS, 0.311, (x, y, 1.184), mat="grip"))

    def perform(self, u):
        if action != "sumo":
            place(self, u)
            if action == "side":
                self.belt.wrap(self, False)
            return
        from math import sin

        pos = {}
        for k, s in SIDES:
            q = (u + (0.5 if s > 0 else 0)) % 1
            lift = sin(pi * max(0, 2 * q - 1))
            y = 0.282 * (2 * q - 0.5 - 2 * ease(q, 0.505, 0.994))
            pos[k] = Vector((s * (0.218 + 0.047 * lift), y - 0.034, 0.067 + 0.055 * lift))
        self.trunk((0, 0.103, 0.711 + 0.014 * cos(4 * pi * u)), 17, head=-7)
        self.feet(pos, {}, 0.39, 0.156)
        self.belt.wrap(self, False)

    def reach(self, u):
        if action != "out":
            return arms(self, u)
        self.attach("R", (-0.445, -0.296, 1.184), -Z, unit(-0.451, -1, -0.033), unit(-0.981, 0.328, -1))
        self.loose("L", 1, "hips")

    Legs.configure, Legs.place, Legs.arms = setup, perform, reach
