"""High pull and press share the same bar and continuous pronated palm rotation."""

from bar_power import ease, window
from batch_templates import unit
from freebody import rot
from rack_frame import Rack
from rigging import SIDES
from studio import frame_camera, update


class MuscleUp(Rack):
    def configure(self):
        self.span = 0.307
        self.height = 2.039
        self.gap = 1.075
        self.compact = True
        self.overhead()

        def phase(i):
            x = min(i / 38, 1, (89 - i) / 44)
            return 0.58 * x + 0.42 * ease(x, 0, 1)

        self.balanced = tuple(phase(i) for i in range(90))
        self.poses = (1, 23, 40)
        self.correction_times = (0.49, 0.55, 0.612, 0.68, 0.735)

    def place(self, u):
        swing = window(u, 0, 0.106, 0.106, 0.275)
        high = ease(u, 0.097, 0.585)
        over = ease(u, 0.443, 0.746)
        press = ease(u, 0.746, 1.0)
        pitch = -3 + 7 * swing - 19 * high + 56 * over - 22 * press
        self.trunk(
            pitch,
            10 - 17 * high + 11 * over - 14 * press,
            8 - 15 * high + 5 * press,
            head=-9 + 13 * high - 15 * over,
        )
        y = 0.077 - 0.048 * swing + 0.189 * high - 0.255 * over + 0.088 * press
        self.turn = {
            side: rot(25 * high + 92 * over) @ self.handles[side][-1]
            for side, s in SIDES
        }
        base = self.height_for(0, y, reach=0.484, turn=self.turn["L"])
        cap = self.height_for(0, y, reach=0.484, below=False, turn=self.turn["L"])
        z = base + high * (self.height + 0.072 - base)
        z += over * (self.height + 0.249 - z)
        z += press * (cap - z)
        self.align(0, y, z)
        self.legs(
            5 - 19 * swing + 29 * high - 13 * over - 4 * press,
            11 + 16 * swing + 16 * high - 21 * over - 5 * press,
            0.06,
            35,
        )

    def arms(self, u):
        t = ease(u, 0.457, 0.739)
        for side, s in SIDES:
            pole = unit(s * (1 - 0.31 * t), 0.135 + 0.865 * t, -1.31 + 1.233 * t)
            self.reach(side, pole, self.turn[side])
        update()

    def camera(self, scene):
        frame_camera(scene, (5.154, -5.834, 1.072), (0, -0.012, 1.394), 7.204, 68)
