"""Support points, independently moving tools and kinematic hand frames."""

from math import cos, pi, radians, sin

from assemblies import RADIUS, THICKNESS, Grip
from bar_power import ease, window
from freebody import FreeBody
from hand_grip import _palm_frame_in_wrist_local, apply_anatomical_grip
from mathutils import Matrix, Vector
from rigging import SIDES, grip_axis, palm_rotation, solve, wrist_goal
from studio import update

X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
Z = Vector((0, 0, 1))
ZERO = Vector((0, 0, 0))


def direction(v):
    return Vector(v).normalized()


def along(subject, center, axis, toward):
    """X is the grip axis. Local minus Z points toward a suspended load."""
    axis = direction(axis)
    y = axis.cross(Vector(toward))
    if y.length < 0.0001:
        raise ValueError("Handle and load directions are collinear")
    y.normalize()
    subject.rotation_mode = "QUATERNION"
    subject.rotation_quaternion = (
        Matrix((axis, y, axis.cross(y))).transposed().to_quaternion()
    )
    subject.location = center


def bell_curve(t):
    t = max(0, min(1, t))
    return 4 * t * (1 - t)


def track(t, knots):
    """Hermite interpolation in the local coordinate frame, flat at holds."""
    if t <= knots[0][0]:
        return knots[0][1]
    if t >= knots[-1][0]:
        return knots[-1][1]
    for i, (b, v) in enumerate(knots[1:], 1):
        if t > b:
            continue
        a, u = knots[i - 1]
        if u == v:
            return v
        pre, first = knots[max(i - 2, 0)]
        post, last = knots[min(i + 1, len(knots) - 1)]
        ds = (v - first) * ((b - a) / (b - pre)) if first != u else u * 0
        de = (last - u) * ((b - a) / (post - a)) if v != last else v * 0
        x = (t - a) / (b - a)
        return (
            u
            + (v - u) * (x * x * (3 - 2 * x))
            + (ds * (1 - x) - de * x) * (x * (1 - x))
        )


class Rig(FreeBody):
    poses = (1, 19, 38)
    posture = "sides"

    def setup(self):
        self.action = self.params["action"]
        self.moving = []
        self.grip_offsets = {}
        self.extra_contacts = {}
        self.configure()
        update()

    def configure(self):
        pass

    def move(self, obj):
        if obj not in self.moving:
            self.moving.append(obj)
        return obj

    def rod(self, name, r=0.008, mat="accent"):
        o = self.pf.cyl(name, r, 1, mat=mat, bevel=0, segs=12)
        o.rotation_mode = "QUATERNION"
        return self.move(o)

    def grip(self, side, surface, carrier=None, radius=RADIUS):
        target = self.move(self.pf.empty("Grip centre." + side))
        self.gear.grips[side] = Grip(target, surface, carrier or surface)
        self.goals[side] = wrist_goal(self.p, self.pf, side, target)
        apply_anatomical_grip(self.rig, side, radius, style="pulldown")
        _, v, w, c = _palm_frame_in_wrist_local(self.rig, side)
        self.grip_offsets[side] = c + 0.004 * v + (radius + THICKNESS) * w

    def attach(self, side, position, axis, aim, pole, *, wrist=False):
        sign = 1 if side == "L" else -1
        axis = direction(axis)
        aim = direction(aim)
        if axis.cross(aim).length < 0.001:
            raise ValueError("Bad grip plane for " + side)
        turn = palm_rotation(self.rig, side, axis, aim, sign)
        shift = turn @ self.grip_offsets[side]
        center = Vector(position) + shift if wrist else Vector(position)
        target = self.gear.grips[side].target
        target.location = center
        goal = self.goals[side]
        goal.location = -shift
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = turn.to_quaternion()
        solve(self.p, side, center - shift, turn, Vector(pole))
        return center

    def fk(self, side, s, arm, fore, grip="neutral", aim=None, axis=None):
        arm = direction(arm)
        fore = direction(fore)
        # Keep the same small extension reserve as the two-bone solver.
        # With two nearly collinear vectors the elbow would otherwise stop
        # before the grip and a Copy Transforms wrist would stretch the ulna.
        reach = arm * self.p.upper_arm_len + fore * self.p.lower_arm_len
        radius = self.p.upper_arm_len + self.p.lower_arm_len - 0.002
        if reach.length > radius:
            reach = reach.normalized() * radius
        wrist = self.joint("upperarm01", side) + reach
        f = direction(aim) if aim is not None else fore
        if axis is None:
            axis = grip_axis(f, grip, s)
        else:
            axis = direction(axis)
        point = self.attach(side, wrist, axis, f, arm, wrist=True)
        return point, axis

    def trunk(
        self,
        xyz=(0, 0.014, 0.859),
        pitch=0,
        roll=0,
        yaw=0,
        flex=0,
        twist=0,
        head=0,
        side=0,
        shrug=0,
        forward=0,
    ):
        self.p.set_pelvis(xyz, pitch_deg=pitch, roll_deg=roll, yaw_deg=yaw)
        self.p.set_spine(
            flex_x_deg=flex, side_y_deg=side, twist_z_deg=twist, head_pitch_deg=head
        )
        for k, s in SIDES:
            self.p.set_clavicle(k, shrug, forward)
        update()

    def shoulders(self):
        return 0.5 * (self.joint("upperarm01", "L") + self.joint("upperarm01", "R"))

    def center(self, part):
        return 0.5 * (self.joint(part, "L") + self.joint(part, "R"))

    def free_feet(self, *sides):
        for side in sides or self.fixed:
            self.fixed[side] = False
            self.foot_floor[side] = None

    def squat(self, depth, shift=0, flare=0.42, drop=0.397, tilt=25, twist=0):
        self.trunk(
            (shift, 0.023 + 0.173 * depth, 0.852 - drop * depth),
            tilt * depth,
            head=-12 * depth,
            twist=twist,
        )
        self.feet(self.ankles, {}, flare, 0.24)

    def stand(self, u=0):
        self.trunk()
        self.feet(self.ankles, {})

    def place(self, u):
        self.stand()

    def bench(self, y=0, h=0.443, w=0.326, d=1.018, x=0):
        top = self.pf.pad("Bench pad", (w, d, 0.066), (x, y, h - 0.033))
        self.pf.box("Bench rail", (0.072, d * 0.86, 0.066), (x, y, h - 0.094))
        for s in (-1, 1):
            z = y + s * d * 0.326
            self.pf.box(
                "Bench strut", (0.071, 0.074, h - 0.126), (x, z, (h - 0.126) / 2)
            )
            self.pf.box("Foot", (0.358, 0.082, 0.044), (x, z, 0.022), mat="frame_mid")
        return top

    def step_back(self, u, cross=0, twist=0, distance=0.645, forward=False):
        amount = abs(u)
        step = ease(amount, 0.0, 0.434)
        dip = ease(amount, 0.35, 0.987)
        rear = "L" if u < 0 else "R"
        ankles = {k: a.copy() for k, a in self.ankles.items()}
        a = ankles[rear]
        a.x += (-1 if u < 0 else 1) * cross * step
        a.y += distance * step
        a.z += 0.064 * step + 0.082 * sin(pi * step)
        if forward:
            for foot in ankles.values():
                foot.y -= distance * step
            a.z -= 0.082 * sin(pi * step)
            ankles["R" if rear == "L" else "L"].z += 0.082 * sin(pi * step)
        self.trunk(
            (
                0,
                0.016 + (-0.5 if forward else 0.5) * distance * step,
                0.856 - 0.098 * step - 0.268 * dip,
            ),
            9 * dip,
            twist=twist,
            head=-3 * dip,
        )
        self.feet(ankles, {rear: 24 * step}, 0.125)
        return dip

    def gait(self, t, length=0.54, stance=0.105, rise=0.052, torso=3, twist=7):
        """Tracking camera. Plant each foot for half a stride."""
        ankles = {}
        tilts = {}
        for k, s in SIDES:
            q = (t + (0.5 if s < 0 else 0)) % 1
            y = length * (2 * q - 0.5 - 2 * ease(q, 0.505, 0.987))
            lift = sin(pi * max(0, 2 * q - 1))
            pitch = 32 * window(q, 0.316, 0.531, 0.569, 0.829) - 8 * window(
                q, 0.846, 0.92, 0.952, 1
            )
            ankles[k] = Vector(
                (
                    s * stance,
                    y - 0.044,
                    0.067 + rise * lift + max(0, sin(radians(pitch))) * 0.153,
                )
            )
            tilts[k] = pitch
        self.trunk(
            (0.033 * sin(2 * pi * t), 0.002, 0.817 - 0.029 * cos(4 * pi * t)),
            torso,
            yaw=4 * cos(2 * pi * t),
            twist=-twist * cos(2 * pi * t),
        )
        self.feet(ankles, tilts, 0.07, 0.063)

    def sample(self, u):
        return super().sample(u) + self.moving
