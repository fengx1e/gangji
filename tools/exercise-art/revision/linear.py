"""Linear bearing stations. All added members live in each station's own frame."""
from mathutils import Vector

from batch_templates import unit
from chassis import rail, tube
from rigging import SIDES
from studio import update

X, Y, Z = (Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def box_beam(pf, name, first, last, w, h, mat="frame", parent=None):
    """A box section with its width along X and depth normal to its axis."""
    delta = last - first
    member = pf.box(name, (w, h, delta.length), (first + last) / 2, mat=mat,
                    bevel=min(w, h) * 0.16, parent=parent)
    member.rotation_mode = "QUATERNION"
    member.rotation_quaternion = delta.to_track_quat("Z", "X")
    return member


def rack(pf, y, h):
    """The guide is in front of a braced catch post, clear of the storage tree."""
    for sign in (-1, 1):
        x = sign * 0.563
        base = Vector((x, y + 0.605, 0.038))
        end = Vector((x, y + 0.137, h-0.055))
        box_beam(pf, "Counterweight guard", base, end, 0.092, 0.113, "frame_mid")
        for z in (0.298, 0.704):
            p = base.lerp(end, (z - base.z) / (end.z - base.z))
            pf.cyl("Storage socket", 0.041, 0.117, p, (0, 90, 0), "rubber", bevel=0.005)
            pf.cyl("Empty plate peg", 0.024, 0.204, p + sign * X * 0.15, (0, 90, 0),
                   "steel", bevel=0.004)
            pf.cyl("Peg end", 0.024, 0.011, p + sign * X * 0.255, (0, 90, 0), "grip")
        pf.box("Guard shoe", (0.145, 0.213, 0.062), base, mat="frame_mid", bevel=0.016)
        pf.box("Upper pulley enclosure", (0.119, 0.354, 0.091),
               (x, y + 0.082, h - 0.028), mat="frame_mid", bevel=0.021)
        tube(pf, "Header corner", [(x, y + 0.132, h - 0.238),
                                  (x * 0.61, y + 0.132, h - 0.039)], 0.032)
        pf.box("Upright stay", (0.069, 0.447, 0.071), (x, y+0.345, 0.191), bevel=0.012)
        for dy in (-0.678, 0.684):
            pf.box("Frame cap", (0.12, 0.041, 0.077), (x, y + dy, 0.039),
                   mat="grip", bevel=0.009)


def install_smith(ex, recipe):
    import smith_frame
    from bar_legs import humerus
    source = smith_frame.smith_template(ex)

    class Guided(source):
        def __init__(self, *args):
            super().__init__(*args)
            rack(self.pf, self.bar.location.y, self.height)
            update()

        def setup(self):
            super().setup()
            if ex.key == "smith-machine-front-squat":
                self.half = recipe.get("grip", 0.31)

        def rack(self, u):
            if ex.key != "smith-machine-front-squat":
                return super().rack(u)
            basis = self.rig.matrix_world.to_3x3().normalized()
            self.bar.location = (self.joint("upperarm01") + self.joint("upperarm01", "R")) / 2 \
                + basis @ Vector((0, -0.082, 0.078))
            for side, s in SIDES:
                # Keep the shelf on the anterior deltoids as the torso tilts.
                pole = unit(float(recipe.get("flare", 0.56)) * s, -1, 0.32 + 0.21 * u)
                self.reach(side, self.axis(side), basis @ unit(*recipe.get("direction", (0, -1, 0.228))), basis @ pole)
                humerus(self.p, side, 43 * s)
            return [self.bar, *self.goals.values()]

        def sample_metrics(self, points, ids):
            old = getattr(super(), "sample_metrics", None)
            result = old(points, ids) if old else {}
            result = dict(result, rails={s: [list(self.guides[s].matrix_world.translation),
                                             list(self.sleeves[s].matrix_world.translation)] for s, _ in SIDES})
            if self.ex.key == "smith-machine-front-squat":
                result["shelf"] = {s: list(self.joint("lowerarm01", s) - self.joint("upperarm01", s))
                                   for s, _ in SIDES}
            return result
    smith_frame.smith_template = lambda _: Guided


def frame_rail(pf, first, last, sleeve, side, parent, press):
    axis = (last-first).normalized()
    normal = Vector((0, axis.z, -axis.y))
    if normal.z > 0:
        normal.negate()
    # Tube and chromed rod are distinct. Both ends of the rod sit in blocks
    # on a structural spine, with a moving bearing and two positive stops.
    a, b = first + normal * 0.104, last + normal * 0.104
    box_beam(pf, "Rail carrier", a - axis * 0.043, b + axis * 0.043,
             0.089, 0.105, "frame_mid")
    for end, s in ((first, -1), (last, 1)):
        box_beam(pf, "End yoke", end - normal * 0.041 + s * axis * 0.041,
                 end + normal * 0.149 + s * axis * 0.041, 0.119, 0.057)
        p = end + axis * (0.037 * s) + normal * 0.078
        pf.cyl("Bearing pin", 0.027, 0.14, p, (0, 90, 0), "steel", bevel=0.005)
        floor = Vector((end.x, end.y, 0.045))
        pf.box("Foot pad", (0.157, 0.196, 0.038), (end.x, end.y, 0.019),
               mat="rubber", bevel=0.011)
        pf.box("Upright shoe", (0.093, 0.137, 0.103), floor + Z * 0.04, bevel=0.012)
        box_beam(pf, "Leg section", floor, end, 0.074, 0.085)
    lower = Vector((a.x, a.y, 0.04))
    upper = Vector((b.x, b.y, 0.04))
    rail(pf, lower.xy, upper.xy, 0.091)
    box_beam(pf, "Load brace", lower.lerp(upper, 0.47),
             last - Z * max(0.172, last.z * 0.21), 0.075, 0.096)
    offset = 0.084 if press else 0.104
    for s in (-1, 1):
        p = sleeve + axis * (s * offset)
        pf.place_frame_bar("Bearing seal", p-axis*0.013, p+axis*0.013, 0.047, "rubber", parent)
    pf.cyl("Axle block", 0.064, 0.108, sleeve, (0, 90, 0), "frame_mid", parent=parent)


def install_sled(ex):
    import sled_frame
    base = sled_frame.sled_template(ex)

    class Linear(base):
        def construct(self):
            self.rails = {}
            super().construct()
            if not self.plate or getattr(self, "arc", False) or getattr(self, "flat", False):
                raise ValueError("Only use this assembly for a plate-loaded inclined chassis")
            # Ribs terminate short of either foot. They share the fitted plate's
            # transform and parent. The working plane is unchanged.
            plate = self.plate_top
            w, h, _ = plate.dimensions
            for sign in (-1, 1):
                for t in (-0.37, -0.18, 0.015, 0.21, 0.38):
                    self.pf.box("Tread ends", (0.043, 0.009, 0.004),
                                (sign*(w/2-0.035), t*h, 0.031), mat="rubber", bevel=0.001, parent=plate)
            if set(self.rails) != {"L", "R"}:
                raise ValueError("Both guides must carry a slider")

        def runner(self, r, a, b, center, side):
            if self.calf:
                # Same length rail as the leg press despite short ankle travel.
                a = a - (b - a).normalized() * 0.272
            super().runner(r, a, b, center, side)
            self.rails[side] = a, b, r.marks[-1][0]
            frame_rail(self.pf, a, b, center, side, r.root, True)
            if side == "L":
                # Leave the near end open for the planted foot on the
                # unilateral press. Both side channels are already attached
                # to the seat by the two diagonal foot struts.
                if not self.single:
                    rail(self.pf, (-a.x, a.y), (a.x, a.y), 0.102)
                rail(self.pf, (-b.x, b.y), (b.x, b.y), 0.102)

        def assembly(self, r, mount):
            super().assembly(r, mount)
            mid = self.local((0, mount + (-0.072 if self.reverse else 0.072), 0.269))
            for side, s in SIDES:
                p = mid + X * (s * 0.405)
                tip = p + self.axis * (0.325 if self.calf else 0.239)
                tail = p + self.axis * (-0.631 if self.calf else self.depth - self.d - 0.149)
                guide = next(o for o, _ in r.marks if o.name.startswith("Sliding block")
                             and o.location.x*s > 0)
                self.rails[side] = tail, tip, guide
                frame_rail(self.pf, tail, tip, p, side, r.root, False)
            rail(self.pf, (-tip.x, tip.y), (tip.x, tip.y), 0.117)

        def sample_metrics(self, points, ids):
            old = getattr(super(), "sample_metrics", None)
            return {**(old(points, ids) if old else {}),
                    "guides": {s: [list(a), list(b), list(o.matrix_world.translation)]
                               for s, (a, b, o) in self.rails.items()}}
    sled_frame.sled_template = lambda _: Linear
