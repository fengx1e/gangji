"""A short adjustable chest rest. Preserve the fitted slope and contact plane."""
from math import radians

from mathutils import Matrix, Vector


def chest_bench(gear, on_surface, pitch):
    pf = gear.factory
    rot = Matrix.Rotation(radians(pitch - 90), 3, "X")

    def local(y, z):
        return on_surface + rot @ Vector((0, y, z))

    pad = pf.pad("Chest bench pad", (0.31, 0.34, 0.066), local(0, -0.033),
                 rot=(pitch - 90, 0, 0))
    pf.box("Backing", (0.247, 0.329, 0.022), local(0, -0.073),
           rot=(pitch - 90, 0, 0), mat="frame_mid")
    cantilever = getattr(gear, "cantilever", False)
    end = local(0.146 if cantilever else 0.133, -0.111)
    front = local(-0.101, -0.111)
    a, b = end.y - 0.102, front.y - 0.28
    if cantilever:
        # The EZ bar travels under the front edge of the pad. Leave that
        # path unobstructed, and carry the hinge on a single rear mast.
        a = end.y
        b = end.y - 0.374
    for y, width in ((a, 0.296 if cantilever else 0.434), (b, 0.568)):
        pf.box("Stabilizer", (width, 0.069, 0.058), (0, y, 0.039), mat="frame_mid")
        for s in (-1, 1):
            pf.box("Rubber end", (0.074, 0.084, 0.075),
                   (s*(width/2-0.019), y, 0.038), mat="grip")
    pf.box("Centre runner", (0.086, a - b, 0.072), (0, (a + b)/2, 0.061))
    pf.box("Angle rail", (0.091, 0.331, 0.062), local(0, -0.107),
           rot=(pitch - 90, 0, 0))
    for p in ((end,) if cantilever else (end, front)):
        pf.cyl("Tilt axle", 0.043, 0.159, p, (0, 90, 0), "frame_mid")
        pf.cyl("Axle tip", 0.027, 0.181, p, (0, 90, 0), "steel")
    if cantilever:
        pf.box("Runner extension", (0.086, 0.164, 0.062), (0, a + 0.08, 0.032))
        gear.curl_post = end.y - 0.005
        low = Vector((0, end.y, 0.049))
        joint = end.lerp(low, 0.23)
        pf.place_frame_bar("Rear mast", low, joint, 0.042, "frame")
        pf.place_frame_bar("Mast extension", joint, end, 0.031, "steel")
        pf.cyl("Height pin", 0.013, 0.118, joint.lerp(low, 0.061), (0, 90, 0), "accent")
        anchor = joint.lerp(low, 0.081)
        pf.place_frame_bar("Recline stay", anchor, front, 0.026, "frame_mid")
        pf.cyl("Brace bearing", 0.035, 0.123, front, (0, 90, 0), "frame_mid")
        pf.cyl("Index pin", 0.015, 0.134, front, (0, 90, 0), "accent")
        gear.bench_envelope = [(low, end, 0.042), (anchor, front, 0.035),
                               (front, end, 0.058), (local(-0.17, -0.038), local(0.17, -0.038), 0.059)]
        return pad
    pf.place_frame_bar("Incline strut", (0, a, 0.052), end, 0.044, "frame")
    pf.place_frame_bar("Telescoping stay", (0, b, 0.054), front, 0.031, "steel")
    sleeve = front.lerp(Vector((0, b, 0.054)), 0.26)
    pf.place_frame_bar("Tube", (0, b, 0.054), sleeve, 0.041, "frame")
    pf.cyl("Index pin", 0.015, 0.122, sleeve, (0, 90, 0), "accent")
    pf.place_frame_bar("Cross brace", (0, b, 0.064), end.lerp(Vector((0, a, 0.052)), 0.51),
                       0.031, "frame_mid")
    return pad


def install():
    from assemblies import Equipment
    Equipment.chest_bench = chest_bench
    from bar_motion import BarCurl
    base_measure = BarCurl.measure

    def measure(self, u, p, ids, patches, pen, contact):
        base_measure(self, u, p, ids, patches, pen, contact)
        if not self.spider:
            return
        # The shaft spans X through every central support. Compute the
        # perpendicular distance in the YZ plane for the full range of travel.
        space = []
        for a, b, radius in self.gear.bench_envelope:
            ab = b - a
            t = min(1, max(0, (self.bar.location - a).dot(ab) / ab.length_squared))
            space.append((self.bar.location - a - t * ab).length - radius - 0.035)
        clearance = 1000 * min(space)
        if clearance < 0:
            raise ValueError(f"Bar intersects bench: {clearance:.2f} mm")
        self.bar_clearance = clearance

    def trace(self, p, ids):
        return {"bench_clearance_mm": self.bar_clearance}

    BarCurl.measure = measure
    BarCurl.sample_metrics = trace
