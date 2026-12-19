"""Two horizontal presses with distinct load paths and a common articulated lower body."""
from math import asin, sqrt
from mathutils import Vector

from chassis import foot, rail, tube
from linear import X, Y, Z, box_beam
from loaded import collar
from studio import update


def seat_chassis(m, y, end, width=0.335):
    pf = m.pf
    for s in (-1, 1):
        x = s*width
        rail(pf, (x, end), (x, y), 0.088)
        for yy in (end, y):
            foot(pf, x, yy)
    for yy in (end, y):
        rail(pf, (-width, yy), (width, yy))
    rail(pf, (0, end), (0, y), 0.118)


def trolley(m, r):
    """Cable-driven rolling seat with a pair of discs on a single front lift."""
    pf = m.pf
    c = m.center
    deck = Vector((0, c.y-0.094, 0.176))
    pos = Vector((0, 0.023, 0.176))
    delta = m.slide_position(1)
    tail = min(-0.21, delta.y-0.21)
    cap = max(0.226, delta.y+0.228)
    anchor = Vector((0.219, min(deck.y - 0.343, -0.926), 0.176))
    lift = anchor-Y*0.255
    seat_chassis(m, anchor.y, cap+0.14)
    # Load goes through the two braces, not the cable fairlead.
    box_beam(pf, "Deck riser", deck-Z*0.134, c+m.push*0.087, 0.102, 0.108)
    for s in (-1, 1):
        x = s*0.134
        top = c + m.push*0.079 + X*(s*0.182)
        a = Vector((s*0.27, deck.y-0.138, 0.046))
        box_beam(pf, "Pedal brace", a, top, 0.063, 0.077, "frame_mid")
        box_beam(pf, "Lower runner", (pos+X*x+Y*tail-Z*0.082),
                 (pos+X*x+Y*cap-Z*0.082), 0.084, 0.087, "frame_mid")
        m.runner(r, pos+X*x+Y*tail, pos+X*x+Y*cap, pos+X*x, "L" if s > 0 else "R")
        pf.box("Roller housing", (0.125, 0.279, 0.127), pos + X*x + Z*0.03,
               mat="frame_mid", bevel=0.027, parent=r.root)
        for dy in (-0.083, 0.083):
            p = pos+X*x+Z*0.041+Y*dy
            pf.cyl("Bearing", 0.039, 0.145, p, (0, 90, 0), "rubber", parent=r.root)
            pf.cyl("Bearing axle", 0.018, 0.16, p, (0, 90, 0), "steel", parent=r.root)
        for yy in (tail, cap):
            rail(pf, (x, pos.y+yy), (s*0.335, pos.y+yy), 0.083)
    m.seat_runner = r.track(pf.box("Carriage tray", (0.391, 0.222, 0.059),
                                  pos+Z*0.118, mat="frame", bevel=0.016, parent=r.root))
    pf.box("Tow shackle", (0.102, 0.039, 0.081), pos+X*0.194-Y*0.145+Z*0.018,
           mat="frame_mid", bevel=0.009, parent=r.root)
    eye = r.track(pf.empty("Tow eye", pos+X*0.219-Y*0.16, parent=r.root))
    m.suspend(eye, anchor, -Y, 1.263)
    run = m.runs["central"]
    z = run.highest.z
    # Keep the mast in front of the discs. Return the line across the top.
    y = lift.y-0.215
    for s in (-1, 1):
        x = lift.x+s*0.123
        base = Vector((x, y, 0.034))
        box_beam(pf, "Weight mast", base, base+Z*(z-0.035), 0.066, 0.085)
        rail(pf, (x, y), (x, anchor.y+0.016), 0.086)
        foot(pf, x, y)
        box_beam(pf, "Lift crown", Vector((x, y, z)), Vector((x, anchor.y, z)), 0.066, 0.078)
        tube(pf, "Guide block", [(x, anchor.y, 0.055), (x, anchor.y, z)], 0.023)
    for dy, zz in ((anchor.y, anchor.z), (anchor.y, z), (lift.y, z)):
        pf.cyl("Cable pulley", 0.052, 0.042, (anchor.x, dy, zz), (0, 90, 0), "rubber")
        pf.cyl("Cable spindle", 0.017, 0.326, (anchor.x, dy, zz), (0, 90, 0), "steel")
    for dy in (anchor.y, lift.y):
        pf.box("Pulley cover", (0.255, 0.144, 0.047), (anchor.x, dy, z+0.06),
               mat="frame_mid", bevel=0.019)
    tube(pf, "Vertical cable", [anchor-Y*0.048, Vector((anchor.x, anchor.y-0.048, z))], 0.005, "rubber")
    tube(pf, "Return cable", [(anchor.x,anchor.y,z+0.047), (anchor.x,lift.y,z+0.047)], 0.005, "rubber")


def arm(m, carrier):
    """Overhead parallelogram, with the second footboard parked for one-leg work."""
    pf = m.pf
    p = m.center + m.push*0.07
    lower = Vector((0, p.y, p.z+0.094))
    a = lower + Vector((0, m.mid, sqrt(m.radius**2-m.mid**2)))
    start = lower-a
    end = 0.337
    y = a.y-0.694
    seat_chassis(m, y, end, 0.429)
    # A fixed seat and twin top bearings carry the full reaction.
    for s in (-1,1):
        xx = 0.447*s
        f = Vector((xx, a.y-0.235, 0.043))
        q = Vector((xx, a.y+0.439, 0.043))
        peak = Vector((xx, a.y, a.z))
        box_beam(pf, "Anterior stand", f, peak, 0.087, 0.085)
        box_beam(pf, "Rear brace", q, peak, 0.081, 0.091, "frame_mid")
        rail(pf, (xx, y), (xx, q.y))
        rail(pf, (0.335*s, q.y), (xx, q.y), 0.089)
        rail(pf, (0.335*s, y), (xx, y), 0.089)
        foot(pf, xx, q.y)
        foot(pf, xx, y)
        box_beam(pf, "Upper stay", peak, peak-Y*0.224, 0.104, 0.093)
        for h in (0.174,0.395):
            pf.cyl("Storage pin", 0.024, 0.197, (xx+s*0.107, f.y+h*0.14,h),
                   (0,90,0), "steel", bevel=0.003)
    m.links = []
    for index, dy in enumerate((0,-0.192)):
        x = 0.271
        top = a+Y*dy
        tube(pf,"Pivot spindle",[top-X*0.495,top+X*0.495],0.039,"steel")
        r = m.rocker("swing"+str(index),top+X*x,1.0)
        collar(pf,r.anchor,1)
        box_beam(pf,"Swing arm", Vector(), start,0.075,0.079,"frame",r.root)
        endpin = pf.cyl("Lower pivot",0.047,0.126,start,(0,90,0),"frame_mid",parent=r.root)
        r.track(endpin)
        shoe = carrier.track(pf.cyl("Pivot cap",0.028,0.144,top+start+X*x,
                                   (0,90,0),"steel",parent=carrier.root))
        m.links.append((r.anchor, endpin, shoe))
        # Matching passive arm and pad stay parked at full extension.
        collar(pf,top-X*x,-1)
        box_beam(pf,"Parked arm",top-X*x,top+start-X*x,0.075,0.079)
        pf.cyl("Fixed joint",0.038,0.127,top+start-X*x,(0,90,0),"steel")
        if index == 1:
            local = Vector((0.266,-0.417,-0.465))
            corner = local-X*local.x
            box_beam(pf,"Load arm",Vector(),corner,0.078,0.091,"frame_mid",r.root)
            tube(pf,"Loading axle",[corner,local],0.039,"frame",r.root)
            r.plate(local,1,0.173)
            m.moving_disc = r.marks[-1][0]
    for s in (-1,1):
        root = carrier.root if s > 0 else None
        p0 = lower+X*(s*0.271)
        box_beam(pf,"Pedal carrier",p0,p0-Y*0.192,0.073,0.092,"frame_mid",root)
        box_beam(pf,"Pedal rib",p0,p+X*(s*0.16),0.068,0.078,"frame",root)


def install(ex):
    import sled_frame
    from sled_press import LegPress

    class Horizontal(LegPress):
        def init_pose(self):
            self.mid = 0.
            self.radius = 1.135
            super().init_pose()
            if not self.plate or not self.flat:
                raise ValueError("These mechanisms are for plate-loaded horizontal presses")
            if self.single:
                self.spacing = 0.149
                self.start = self.reach(0)
                self.mid = 0.5*self.shift(1).y

        def reach(self, u):
            p = super().reach(u)
            if self.mid:
                h = self.mid
                y = p.y-self.start.y-h
                p.z += sqrt(self.radius**2-h**2)-sqrt(self.radius**2-y**2)
            return p

        def progress(self, key, u):
            if key.startswith("swing"):
                return asin((self.shift(u).y-self.mid)/self.radius) + asin(self.mid/self.radius)
            return super().progress(key,u)

        def tread(self, center, width, length, parent=None):
            if not self.single:
                return super().tread(center,width,length,parent)
            self.idle = self.pf.box("Parked pedal", (0.292,length,0.06),
                                    center-X*0.157+self.push*0.03,(self.angle,0,0),
                                    "frame_mid",0.008)
            return super().tread(center+X*0.157,0.292,length,parent)

        def horizontal(self, r):
            if self.single:
                for obj in tuple(self.pf.scene.objects):
                    if obj.name.startswith("Tread groove"):
                        obj.dimensions.x = 0.257
                        obj.location.x = 0.157
                        self.pf.box("Idle tread", (0.257,0.005,0.002),
                                    obj.location-X*0.314,(self.angle,0,0),"rubber",0.0007)
                arm(self,r)
            else:
                trolley(self,r)
            update()

        def sample_metrics(self, points, ids):
            def pos(o):
                return list(o.matrix_world.translation)
            common = dict(board=pos(self.plate_top), seat=pos(self.extra_contacts["pelvis / seat"][1]))
            if self.single:
                return dict(common, joints=[[list(p),pos(a),pos(b)] for p,a,b in self.links],
                            idle=pos(self.idle), disc=pos(self.moving_disc))
            load = self.runs["central"]
            return dict(common, eye=pos(load.eye), carriage=pos(self.seat_runner),
                        discs=[pos(w) for w in load.weights], outlet=list(load.anchor))

    sled_frame.sled_template = lambda _: Horizontal
