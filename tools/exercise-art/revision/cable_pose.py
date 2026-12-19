"""Exercise-specific stances and supports on the commercial pulley stations."""
from math import radians, sin, cos

from batch_templates import unit, bent_leg
from freebody import flat_frame, spread_hand
from mathutils import Vector
from rigging import SIDES
from studio import update
from variants import patch

from chassis import rail


class CablePose:
    deck = 0.47

    def config(self):
        super().config()
        key = self.ex.key
        if key == "cable-single-arm-neutral-grip-row":
            self.ankles["L"].y = 0.12
            self.ankles["R"].y = -0.238
        elif key == "ex_1633":
            self.ankles = {k: Vector((s * 0.298, -0.402, 0.067)) for k, s in SIDES}
        elif key == "cable-tricep-kickback":
            spread_hand(self.p, "R", -1)
            self.open_palm = True
            self.ankles["R"].y = -0.084
            self.ankles["L"].y = 0.218

    def place(self, u):
        key = self.ex.key
        if key == "ex_1633":
            self.p.set_pelvis((0, 0.077, 0.539), pitch_deg=18)
            self.feet(self.ankles, {}, 0.38)
            update()
        elif key == "standing-cable-hip-abduction":
            self.p.set_pelvis((-0.044, 0.011, 0.853))
            angle = radians(-7 + 47 * u)
            direction = unit(sin(angle), -0.31 + 0.086 * u, -cos(angle))
            length = (self.p.upper_leg_len + self.p.lower_leg_len) * 0.988
            self.ankles["L"] = self.joint("upperleg01", "L") + direction * length
            self.ankle_targets = self.ankles
            for side, s in SIDES:
                bent_leg(self.p, side, self.ankles[side], unit(0.094*s, -1, 0), 0, 0.046)
            update()
        else:
            super().place(u)
            if key == "cable-single-arm-neutral-grip-row":
                self.p.set_pelvis((0, 0.023, 0.804), pitch_deg=8)
                self.p.set_spine(head_pitch_deg=-4)
                self.feet(self.ankles, {})
                update()

    def construct(self):
        key = self.ex.key
        if key == "ex_1633":
            z = float(patch(self, "trunk")[:, 2].min()) - 0.0006
            self.seat_at((0, 0.077, z), (0.36, 0.358))
            super().construct()
            foot = next(o for o in self.pf.scene.objects if o.name.startswith("Pad foot"))
            post = next(o for o in self.pf.scene.objects if o.name.startswith("Pad post"))
            # Put the pedestal between the feet. A crosshead beneath the
            # outside elbow pad transmits the load to the central upright.
            x = post.location.x
            foot.location.x = post.location.x = 0
            y, z = post.location.y, 2*post.location.z
            self.pf.box("Elbow yoke", (abs(x)+0.068, 0.066, 0.048),
                        (0.5*x, y, z-0.017), mat="frame_mid", bevel=0.009)
            self.pf.box("Pad adjuster", (0.082,0.081,0.119), (0,y,z-0.102),
                        mat="frame_mid", bevel=0.013)
            self.pf.cyl("Adjuster knob",0.019,0.025,(0.052,y,z-0.086),(0,90,0),"accent")
            rail(self.pf, (0, -0.044), (0, foot.location.y), 0.089)
            update()
            return
        if key == "cable-tricep-kickback":
            pad = self.pf.pad("Hand support", (0.285, 0.802, 0.065),
                              (-0.27, -0.665, self.deck - 0.0325))
            self.extra_contacts["Support palm"] = ("hand.R", pad)
            for y in (-0.921, -0.424):
                self.pf.box("Support leg", (0.069, 0.08, self.deck-0.084),
                            (-0.27, y, (self.deck - 0.058) / 2), bevel=0.014)
                self.pf.box("Bench crossbar", (0.372, 0.068, 0.046), (-0.27, y, 0.023))
            rail(self.pf, (-0.27, -0.92), (-0.27, -0.424), 0.063)
        super().construct()

    def post_grip(self, side, pos, mast, axis=None, upright=False):
        """Keep the wrist target, but terminate both brackets on the new rail."""
        if self.ex.key == "floor-seated-underhand-single-arm-pulldown":
            return super().post_grip(side, pos, mast, axis, upright)
        run = self.runs["L"]
        rail_pos = run.anchor + 0.147 * run.away
        super().post_grip(side, pos, rail_pos.xy, axis, upright)

    def free_arm(self, u):
        if self.ex.key == "cable-single-arm-neutral-grip-row":
            return self.loose("R", -1, "sides")
        if self.ex.key == "cable-tricep-kickback":
            m = flat_frame(-1, 2)
            return self.palm("R", Vector((-0.24, -0.449, self.deck + 0.0274)),
                             unit(-0.82, 1, 0), m @ unit(0, -1, 0), m @ unit(0, 0, -1), True)
        return super().free_arm(u)

    def path(self, side, s, u):
        if self.ex.key == "cable-standing-low-to-high-wood-chopper":
            return self.rising_chop(side,s,u)
        result = super().path(side, s, u)
        extension = {"cable-pallof-press": 0.033 * u, "cable-wood-chopper": 0.034}.get(self.ex.key)
        if extension is None:
            return result
        center, axis, turn, pole = result
        shoulder = (self.joint("upperarm01", "L") + self.joint("upperarm01", "R")) * 0.5
        direction = (center + axis * (s * self.sep) - shoulder).normalized()
        # Both hands share a single grip. Intersect the reach spheres of
        # the two arms along its ray, accounting for the palm offsets first.
        # Applying the same advance twice preserves the handle's orientation.
        span = (self.p.upper_arm_len + self.p.lower_arm_len) * 0.993
        room = []
        for k, sign in SIDES:
            p, _, rotation, _ = super().path(k, sign, u)
            v = p - rotation @ self.offsets[k] - self.joint("upperarm01", k)
            along = v.dot(direction)
            side2 = max(0, v.length_squared - along*along)
            if side2 >= span*span:
                raise ValueError("The rotation plane is outside the reach envelope")
            room.append((span*span-side2)**0.5 - along)
        advance = min(extension, *room)
        return center + direction * advance, axis, turn, pole

    def rising_chop(self, side, sign, u):
        from math import pi
        from rigging import palm_rotation
        left, right = (self.joint("upperarm01", k) for k in "LR")
        mid = (left + right) * 0.5
        lateral = (left-right).normalized()
        forward = unit(lateral.y, -lateral.x, 0)
        up = unit(0,0,1)
        # Clear the waist on the outside of the low hip. Complete the lift
        # slightly above shoulder height while turning the entire upper body.
        angle = radians(-48 + 88*u)
        f = forward*cos(angle) + up*sin(angle)
        axis = forward*sin(angle) - up*cos(angle)
        reach = 0.459 + 0.039*u + 0.037*sin(pi*u)
        span = (self.p.upper_arm_len+self.p.lower_arm_len)*0.962
        rotations = {}
        for k,s in SIDES:
            hand = palm_rotation(self.rig,k,axis,f-lateral*(0.327*s),s)
            rotations[k] = hand
            v = mid-axis*(s*self.sep)-hand@self.offsets[k]-self.joint("upperarm01",k)
            along = v.dot(f)
            reach = min(reach,(span*span-v.length_squared+along*along)**0.5-along)
        if self.equal_reach:
            # The handle centre lies on the circle common to two reach
            # spheres. Each centre includes that hand's offset on the grip.
            a,b = [self.joint("upperarm01",k) + axis*(s*self.sep) + rotations[k]@self.offsets[k]
                   for k,s in SIDES]
            length = (a-b).length
            plane = (a-b).normalized()
            radial = (f - plane*plane.dot(f)).normalized()
            center = (a+b)*0.5 + radial*(span**2-0.25*length**2)**0.5
            target = center - axis*(sign*self.sep)
        else:
            target = mid + reach*f - axis*(sign*self.sep)
        pole = lateral*sign*(1.01+0.55*(1-u)**2)-up*0.693+forward*0.149
        return target,axis,rotations[side],pole
