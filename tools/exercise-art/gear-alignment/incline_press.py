"""Use a single seat, pivot and handle path for all four inclined presses."""

import lever_frame
from rigging import SIDES
from matched_station import capture


def install(ex, recipe):
    if ex.params["machine_layout"] != "incline":
        raise ValueError("Requires an incline press")
    from refine_station import make_incline

    class Press(make_incline(recipe)):
        def build_chassis(self):
            super().build_chassis()
            if self.one:
                self.seat_handle()

        def layout_stack(self):
            # Keep the selector on the same side as the bilateral version.
            # The active arm and the chest then face the unobstructed camera.
            self.tie_in(-0.659, self.post, 0.752, 0.028)
            return (-0.749, -0.242), 1.389, (-0.287, 0.126), 0.244, (4.52, -5.51, 2.081)

        def construct(self):
            if not self.plate:
                return super().construct()
            self.build_chassis()
            self.view = (4.52, -5.51, 2.08)
            for side, sign in SIDES:
                lever = self.levers[side]
                root, rel = self.grip_nodes[side]
                if root != lever.root:
                    raise ValueError("Weight must be fixed to the moving lever")
                # Anchor the lateral sleeve at the first bend of Seat.sweep_arm.
                y, z = 0.46 * rel.y - 0.105, 0.46 * rel.z
                end = (sign * 0.105, y, z)
                self.link(lever, (0, y, z), end, 0.035, "steel")
                lever.plate(end, sign, 0.165)

        def sample_metrics(self, p, ids):
            if not self.plate:
                return super().sample_metrics(p, ids)
            return {"gear": capture(self), "back_tilt": recipe["recline"],
                    "handle_xyz": {k: list(root.matrix_world @ rel)
                                   for k, (root, rel) in self.grip_nodes.items()}}

    lever_frame.machine_template = lambda _: Press
