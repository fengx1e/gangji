"""Opt-in lever and cable configurations. No source or training data is embedded."""

from mathutils import Vector
from rigging import SIDES
from freebody import rot

from chassis import Seat, foot, rail, tube
from selector import Tower
from single import Routed


def install_arc(ex, _):
    import sled_frame
    from sled_hack import Squat

    class ShoulderSquat(Squat):
        """A high-axis pendulum and a low-axis V-squat have different hip paths."""
        def init_pose(self):
            super().init_pose()
            if not self.arc or self.calf or self.reverse or not self.plate:
                raise ValueError("Expected a back-supported plate-loaded lever")
            self.low = ex.key == "hammer-strength-v-squat"
            self.tilt = -31 if self.low else -15
            self.back = rot(self.tilt)
            self.axis = self.back @ Vector((0, 0, 1))
            self.forward = self.back @ Vector((0, -1, 0))
            self.hip = self.ankle + self.d * self.axis - self.h * self.forward
            self.fulcrum = Vector((0, 1.562 if self.low else 1.36, 0.186 if self.low else 1.365))
            self.sweep = 20.3 if self.low else 25.1

        def assembly(self, r, mount):
            pf = self.pf
            p = self.fulcrum
            y, z = p.y, p.z
            load = self.local((0, mount + 0.086, 0.273))
            tube(pf, "Yoke lever", [Vector(), 0.48 * load + Vector((0, 0, 0.047)), load],
                 0.054, "frame", r.root)
            pf.cyl("Lever bearing", 0.097, 0.291, p, (0, 90, 0), "frame_mid")
            pf.cyl("Pivot shaft", 0.041, 0.546, p, (0, 90, 0))
            rail(pf, (-0.32, y), (0.32, y), 0.144)
            for _, s in SIDES:
                x, a = 0.305 * s, 0.201 * s
                rail(pf, (x, 0.286), (x, y + 0.122), 0.09)
                foot(pf, x, y + 0.106)
                foot(pf, x, -0.377)
                pf.cyl("Pivot boss", 0.083, 0.094, (a, y, z), (0, 90, 0), "frame")
                pf.cyl("Bearing cap", 0.044, 0.018, (0.269 * s, y, z), (0, 90, 0), "frame_mid")
                if self.low:
                    pf.box("Low bearing saddle", (0.101, 0.212, z),
                           (a, y, z / 2 + 0.044), bevel=0.027)
                    tube(pf, "Heel block", [(x, y - 0.214, 0.056), (a, y, z)], 0.039)
                else:
                    tube(pf, "Rear stanchion", [(x, y, 0.055), (a, y, z)], 0.057)
                    tube(pf, "Diagonal", [(x, y - 0.413, 0.055),
                                          (0.241 * s, y, z * 0.72)], 0.042)
                # Keep the plates clear of the shoulder and show the lever length.
                axle = load * (0.792 if self.low else 0.864)
                support = axle + Vector((s * 0.371, 0, 0))
                offset = Vector((0, 0, 0.047 * (1 - (0.792 if self.low else 0.864)) / 0.52))
                pf.place_frame_bar("Load cross tube", axle + offset, support, 0.041, "frame", r.root)
                r.plate(support, s, 0.191)
                if not self.low:
                    # A short counterbalance rotates with the same yoke.
                    balance = Vector((0, 0.304, 0.076))
                    if s > 0:
                        tube(pf, "Return arm", [Vector(), balance], 0.044, "frame", r.root)
                        pf.cyl("Balance", 0.086, 0.341, balance, (0, 90, 0), "plate", parent=r.root)

        def sample_metrics(self, points, ids):
            arm = self.levers["central"].root.matrix_world
            return {"pivot": list(arm.translation), "angle": arm.to_quaternion().angle,
                    "radius": (self.hip - self.fulcrum).length,
                    "hip": list(arm @ (self.hip - self.fulcrum))}

    sled_frame.sled_template = lambda _: ShoulderSquat


def install_lat(ex, recipe):
    import pulley_body
    import cable_lat

    class SeatedPulley(Seat, cable_lat.Lat):
        def config(self):
            super().config()
            if "span" in recipe:
                self.span = float(recipe["span"])

        def construct(self):
            def parallel(gear, half, is_parallel):
                from assemblies import Grip, RADIUS
                if not is_parallel:
                    raise ValueError("Parallel pull attachment expected")
                pf = gear.factory
                root = pf.empty("Shoulder width parallel pulldown")
                hub = Vector((0, 0.103, 0))
                pf.cyl("Centre link", 0.026, 0.072, hub, (90, 0, 0), "frame_mid", parent=root)
                for k, s in SIDES:
                    x = s * half
                    grip = pf.cyl("Cable grip." + k, RADIUS, 0.163, (x, 0, 0),
                                  mat="rubber", bevel=0, parent=root)
                    grip_center = pf.empty("Bar target." + k, (x, 0, 0), parent=root)
                    gear.grips[k] = Grip(grip_center, grip, root)
                    for end in (-1, 1):
                        tube(pf, "Parallel fork", [(x, 0, 0.079 * end), (x, 0.065, end * 0.079),
                                                  (x, 0.074, 0)], 0.012, "frame_mid", root)
                        pf.cyl("Grip stop", 0.019, 0.009, (x, 0, end * 0.079),
                               mat="accent", parent=root)
                    tube(pf, "Pulldown bridge", [hub, (x, 0.074, 0)], 0.016, "frame_mid", root)
                return pf.empty("Bar eye", (0, 0.138, 0), parent=root)

            def swivel(pf, start, away, name, eye):
                # An overhead return is taken into the side cabinet across the mast.
                x, y, z = start
                side = -1
                tx = 0.792 * side
                xy = (tx, -0.515)
                rail(pf, (-0.422, y), (0.419, y), 0.135)
                for s in (-1, 1):
                    foot(pf, s * 0.41, y)
                pf.box("High column", (0.137, 0.128, z + 0.111),
                       (0, y - 0.042, z * 0.5 + 0.049), bevel=0.036)
                tube(pf, "Transfer", [(x, y, z + 0.076), (tx, y, z + 0.076),
                                      (tx, y, 1.622)], 0.049)
                tube(pf, "Boom gusset", [(0, y - 0.042, 1.688),
                                          (x, y + 0.351, z + 0.068)], 0.038)
                self.tie_in(tx + 0.089, y, 0.507, -0.797)
                pf.cyl("Fixed return", 0.061, 0.073, start, (90, 0, 0), "frame_mid")
                self.tower = Tower(pf, xy, 1.668, (-0.389, y))
                return Routed(self, start, eye, self.tower, 1.0, "pulldown")

            run, bar = cable_lat.Run, cable_lat.bar
            if recipe.get("rigid_bridge"):
                cable_lat.bar = parallel
            cable_lat.Run = swivel
            try:
                super().construct()
            finally:
                cable_lat.Run, cable_lat.bar = run, bar

        def sample_metrics(self, points, ids):
            return {**self.runs["L"].metrics(), "half_span": self.span}

    pulley_body.cable_constructor = lambda _: SeatedPulley


def install_t_row(ex, recipe):
    import lever_frame
    from lever_rows import TBar

    class CloseRow(TBar):
        def configure(self):
            super().configure()
            if self.supported:
                raise ValueError("Expected a standing T row")
            self.span = 0.121

        def pole(self, s, u):
            return Vector((s * 0.547, 1, 0.136)).normalized()

    lever_frame.machine_template = lambda _: CloseRow


def install_iso_row(ex, recipe):
    import lever_frame
    from lever_rows import Row
    from press_row import low_axis
    from batch_templates import unit

    class IndependentRow(Seat, Row):
        def construct(self):
            pf = self.pf
            if not self.plate:
                raise ValueError("Expected separate plate loads")
            post = self.rest(True, skin=self.cushion())
            for side, s in SIDES:
                a = Vector((self.span * s, -0.628, 0.832))
                b = Vector((a.x, -0.211, 0.832))
                pivot, theta = low_axis(a, b, 0.143)
                pivot.x = 0.441 * s
                r = self.rocker(side, pivot, theta)
                self.hub(pivot)
                self.low_mount(pivot)
                end = self.handle(r, side, s, a, unit(0, 0, -1), True)
                self.sweep_arm(r, end)
                shaft = Vector((0.12 * s, -0.272, 0.252))
                self.link(r, (0, 0, 0), shaft, 0.039)
                r.plate(shaft, s, 0.167)
            if self.one:
                self.post_grip("R", (-0.134, -0.353, 0.846), (0, post))

    lever_frame.machine_template = lambda _: IndependentRow


def install(ex, recipe):
    handlers = {"pendulum": install_arc, "lat": install_lat, "t_row": install_t_row,
                "iso_row": install_iso_row}
    handlers[recipe["fix"]](ex, recipe)
