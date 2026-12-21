"""Kneeling carriage. A single reeved line lifts the selected weight as the knees descend."""

from cable_rig import Run
from rigging import SIDES
from studio import update
from variants import patch


class KneePad:
    def __init__(self, q, dip):
        pf = q.pf
        q.place(0.0)
        top = self.knee(q, True)
        self.cast = pf.empty("Moving carriage", (0, 0.079, top))
        pad = pf.box(
            "Knee cushion",
            (0.427, 0.392, 0.08),
            (0, 0, -0.04),
            mat="pad",
            bevel=0.02,
            parent=self.cast,
        )
        pf.box("Knee carriage", (0.399, 0.364, 0.03), (0, 0, -0.093), parent=self.cast)
        pf.box(
            "Support arm", (0.112, 0.596, 0.047), (0, -0.266, -0.129), parent=self.cast
        )
        self.y = -0.483
        self.top = 2.0 if not dip else 1.705
        eye = pf.empty("Carriage eye", (0, self.y - 0.079, -0.11), parent=self.cast)
        self.run = Run(pf, (0, self.y, self.top), (0, -1, 0), "Assistance", eye)
        q.runs = {"counterweight": self.run}
        for side, s in SIDES:
            q.extra_contacts["knee / pad." + side] = ("leg." + side, pad)
            pf.cyl(
                "Slider",
                0.015,
                self.top - 0.103,
                (s * 0.145, self.y + 0.051, self.top / 2),
                mat="steel",
            )
            pf.box(
                "Sleeve",
                (0.059, 0.071, 0.15),
                (s * 0.145, self.y - 0.028, -0.13),
                mat="frame_mid",
                parent=self.cast,
            )
            pf.box(
                "Foot support",
                (0.195, 0.347, 0.04),
                (s * 0.4, -0.034, 0.297),
                mat="rubber",
            )
            pf.box("Step column", (0.042, 0.049, 0.268), (s * 0.4, -0.034, 0.162))
            pf.box("Lateral frame", (0.068, 0.825, 0.045), (s * 0.4, -0.365, 0.026))
        pf.box("Connecting beam", (0.939, 0.067, 0.062), (0, -0.681, 0.035))
        pf.box(
            "T rails",
            (0.342, 0.036, 0.056),
            (0, self.y - 0.028, -0.131),
            parent=self.cast,
        )
        pf.box(
            "Upper bridge", (0.391, 0.245, 0.052), (0, self.y - 0.043, self.top - 0.064)
        )
        # The counterweight is always off its seat, including at maximum assistance.
        q.place(0.0 if dip else 1.0)
        self.cast.location.z = self.knee(q)
        update()
        self.run.rest = self.run.distance()
        self.run.suspension = 0.038

    def knee(self, q, calibrate=False):
        marker = q.joint("lowerleg01", "L")
        if calibrate:
            self.depth = marker.z - float(patch(q, "leg.L")[:, 2].min()) - 0.00065
        return marker.z - self.depth

    def move(self, q):
        self.cast.location.z = self.knee(q)
        update()
        return self.cast, *self.run.solve()
