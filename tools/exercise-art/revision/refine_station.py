"""Selectorized incline press with a reclined torso and a measured upward handle path."""

from math import cos, sin, radians
from mathutils import Vector
import lever_frame
from rigging import SIDES
from chassis import rail, tube
from stations import SidePress
from press_row import low_axis
from variants import patch


def install(ex, recipe, design):
    if ex.params["resistance"] != "cable_stack" or ex.params["machine_layout"] != "incline":
        raise ValueError("A selectorized incline press is required")
    machine = make_incline(recipe)
    lever_frame.machine_template = lambda _: machine


def make_incline(recipe):
    """Return the shared inclined base for both resistance systems."""
    tilt = recipe.get("recline", 20)
    pitch = radians(tilt)
    upward = Vector((0, sin(pitch), cos(pitch)))
    rear = Vector((0, cos(pitch), -sin(pitch)))

    class Incline(SidePress):
        def place(self, u):
            self.sit(u, pitch=-tilt, lift=-1, forward=-3 + 7 * u, head=4)

        def build_chassis(self):
            pf = self.pf
            skin = self.cushion()
            base = Vector((0, 0, self.base_z))

            def center(vertices, height, length, width, thickness):
                import numpy as np

                local = vertices - np.array(base)
                active = (abs(local[:, 0]) < width / 2) & (
                    abs(local @ np.array(upward) - height) < length / 2
                )
                return (
                    base
                    + height * upward
                    + rear * (float((local[active] @ np.array(rear)).max()) + thickness / 2 + 0.002)
                )

            back = center(skin, 0.277, 0.465, 0.257, 0.068)
            head = center(patch(self, "head"), 0.631, 0.207, 0.212, 0.076)
            self.chest_pad = pf.pad("Incline backrest", (0.257, 0.068, 0.465), back, (-tilt, 0, 0))
            pf.pad("Head rest", (0.212, 0.076, 0.207), head, (-tilt, 0, 0))
            for p, l in ((back, 0.446), (head, 0.19)):
                pf.box(
                    "Backing",
                    (0.195, 0.026, l),
                    p + 0.045 * rear,
                    (-tilt, 0, 0),
                    mat="frame_mid",
                    bevel=0.009,
                )
            lower, upper = back + 0.092 * rear - 0.219 * upward, back + 0.092 * rear + 0.206 * upward
            self.post = (back + 0.092 * rear).y
            tube(pf, "Seat rail", [(0, lower.y, 0.052), lower, upper, head + 0.088 * rear], 0.046)
            rail(pf, (0, 0.065), (0, lower.y), 0.105)
            self.grip_nodes = {}
            for side, s in SIDES:
                sh = self.joint("upperarm01", side)
                a = Vector((s * 0.307, sh.y - 0.219, sh.z - 0.049))
                b = Vector(
                    (s * 0.307, sh.y - recipe.get("reach", 0.541), sh.z + recipe.get("raise", 0.259))
                )
                pivot, theta = low_axis(a, b, 0.18)
                pivot.x = s * 0.444
                r = self.rocker(side, pivot, theta)
                self.hub(pivot)
                self.low_mount(pivot)
                end = self.handle(r, side, s, a)
                self.grip_nodes[side] = (r.root, a - pivot)
                self.sweep_arm(r, end, -0.105)

        def tie_in(self, x, y, z, end_y):
            # Pass behind the elbows before turning forward alongside the housing.
            tube(
                self.pf,
                "Rear drive tube",
                [(0, y, z), (0, y + 0.154, z), (x, y + 0.154, z), (x, end_y, z)],
                0.041,
            )
            self.pf.box("Cabinet cleat", (0.073, 0.103, 0.141), (x, end_y, z), mat="frame_mid", bevel=0.014)

        def sample_metrics(self, p, ids):
            vals = super().sample_metrics(p, ids)
            vals["handle_xyz"] = {
                k: list(root.matrix_world @ rel) for k, (root, rel) in self.grip_nodes.items()
            }
            vals["back_tilt"] = tilt
            return vals

    return Incline
