"""Adjustable contact surfaces for the guided, seated and cable stations."""
from mathutils import Vector
from chassis import Seat, foot, rail, tube
from freebody import rot


def smith(ex):
    import smith_frame

    class GuidedRow(smith_frame.SmithRow):
        def setup(self):
            super().setup()
            if not self.supported:
                return
            pf = self.pf
            pad = self.chest_pad
            center = pad.location.copy()
            angle = self.pitch - 90
            transform = rot(angle)

            def surface(y, z):
                return center + transform @ Vector((0, y, z))

            # The front half of the bench has to stay open below the bar.
            # Reinforce the pad from behind the vertically guided stroke.
            # The lower section folds away from the hips. Its lock is carried
            # by the lower spine, clear of both thighs.
            tilt = angle - 20
            hinge = surface(0.186, -0.034)

            def extension(y, z):
                return hinge + rot(tilt) @ Vector((0, y, z))

            pf.pad("Incline extension", (0.232, 0.251, 0.063), extension(0.128, -0.011),
                   rot=(tilt, 0, 0))
            pf.box("Incline spine", (0.107, 0.292, 0.058), extension(0.092, -0.055),
                   (tilt, 0, 0), "frame", 0.013)
            joint = extension(0.218, -0.069)
            pf.cyl("Incline axis", 0.044, 0.162, joint, (0, 90, 0), "frame_mid")
            for sign in (1, -1):
                pf.cyl("Incline cap", 0.027, 0.017, joint + Vector((sign * 0.084, 0, 0)),
                       (0, 90, 0), "steel")
                foot(pf, sign * 0.213, joint.y + 0.093)
            rail(pf, (0, self.gear.curl_post), (0, joint.y + 0.111), 0.105)
            rail(pf, (-0.219, joint.y + 0.093), (0.219, joint.y + 0.093))
            tube(pf, "Bench leg", [(0, joint.y + 0.093, 0.052), joint], 0.051)
            tube(pf, "Angle lock", [surface(0.199, -0.093), (0, joint.y, 0.127)], 0.032, "frame_mid")
            pf.cyl("Bench adjustment", 0.018, 0.143, (0, joint.y, 0.126),
                   (0, 90, 0), "accent")

        def __init__(self, *args):
            super().__init__(*args)
            # Triangulate the uprights without putting a tube across the usable
            # space between the bar and the exercise bench.
            y = self.bar.location.y
            for s in (-1, 1):
                x = 0.563 * s
                tube(self.pf, "Upright brace", [(x, y + 0.615, 0.045),
                                                 (x, y + 0.132, 0.761)], 0.035)
                tube(self.pf, "Upper gusset", [(x, y + 0.132, 1.865),
                                                (x * 0.604, y + 0.132, 2.08)], 0.032)

    smith_frame.smith_template = lambda _: GuidedRow


def sissy(ex):
    from sled_sissy import Goblet

    place = Goblet.place
    setup = Goblet.setup

    def straighten(self, u):
        # Keep the shins inside the fixed calf/shin fixture. The torso and
        # thighs continue to move as one segment around the knees.
        place(self, u * (76 / 67))

    def base(self):
        setup(self)
        pf = self.pf
        for s in (-1, 1):
            for y in (-0.28, 0.707):
                pf.box("Rubber end", (0.072, 0.098, 0.062), (s * 0.24, y, 0.031),
                       mat="rubber", bevel=0.012)
            pf.cyl("Roller cap", 0.033, 0.019,
                   (s * 0.244, self.roller.location.y, self.roller.location.z),
                   (0, 90, 0), "frame_mid")
        y = self.pad.location.y + 0.067
        pf.box("Pad plate", (0.428, 0.04, 0.124), (0, y, 0.338), bevel=0.013)
        pf.box("Slide housing", (0.116, 0.113, 0.181), (0, y, 0.139),
               mat="frame_mid", bevel=0.016)
        pf.cyl("Support lock", 0.017, 0.162, (0, y, 0.199), (0, 90, 0), "accent")
    Goblet.place = straighten
    Goblet.setup = base


def seated_raise(ex):
    from lever_raise import Lateral
    import lever_frame

    class RaisedPad(Seat, Lateral):
        def construct(self):
            pf = self.pf
            if not self.plate or self.standing:
                raise ValueError("Expected the seated plate-loaded lateral raise")
            super().construct()
            for s in (-1, 1):
                foot(pf, s * 0.611, 0.36)
                x = self.joints["L" if s > 0 else "R"].x
                tube(pf, "Frame tie", [(x, 0.629, 0.042), (x, 0.334, 0.427)], 0.034)
            rail(pf, (-0.191, 0.345), (0.191, 0.345))
            rail(pf, (0, 0.105), (0, 0.361), 0.116)

        def support(self, r, side, s, sh, axis):
            local, normal = super().support(r, side, s, sh, axis)
            angle = -s * (41 if self.one and side == "R" else self.opening)
            # Retain the calibrated inner pad face; expose the carrier and its
            # bearing on the outer face, which can disappear behind the arm.
            out = local + 0.043 * normal
            self.pf.box("Elbow cradle", (0.036, 0.248, 0.119),
                        out, (0, angle, 0), "frame_mid", 0.012, parent=r.root)
            self.pf.cyl("Pad bearing", 0.031, 0.051, out + 0.017 * normal,
                        (0, angle + 90, 0), "steel", parent=r.root)
            return local, normal

    lever_frame.machine_template = lambda _: RaisedPad


def install(ex, recipe):
    if recipe["fix"] == "sweep":
        from cable_path import Sweep
        config = Sweep.config

        def setup(self):
            config(self)
            if self.rod:
                raise ValueError("Expected the triceps rope")
            self.deep = False
        Sweep.config = setup
    elif recipe["fix"] == "press_variation":
        import lever_frame
        from stations import SidePress
        if ex.params["resistance"] != "cable_stack" or ex.params["grip"] != "neutral":
            raise ValueError("Expected a neutral-grip selectorized alternative")
        lever_frame.machine_template = lambda _: SidePress
    else:
        {"raise_seat": seated_raise, "smith": smith, "sissy": sissy}[recipe["fix"]](ex)
