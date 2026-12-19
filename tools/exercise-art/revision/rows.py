"""Adjustable training bench and fixed-contact bilateral dumbbell rows."""
from math import radians, sin, cos
from mathutils import Vector
import numpy as np

from chassis import rail, foot
from linear import X, Y, Z, box_beam
from qa_check import geometry, segmentation
from studio import update
from upper import lean


def training_bench(t):
    pf = t.pf
    degrees = 90-t.pitch
    incline = radians(degrees)
    axis = Vector((0, -cos(incline), sin(incline)))
    n = Vector((0, sin(incline), cos(incline)))
    shoulder = (t.p.bone_world_head("upperarm01.L")+t.p.bone_world_head("upperarm01.R"))/2
    # Align the upper end under the sternum with space for the jaw and bells.
    sub = t.body.modifiers["Subdivision"]
    last = sub.levels
    sub.levels = sub.render_levels
    mesh, points = geometry(t.body)
    ids,_ = segmentation(t.body,mesh)
    sub.levels = last
    world = points[ids["trunk"]]
    q = world-np.array(shoulder)
    band = ((q@np.array(axis)) < 0.044) & (np.abs(q[:,0]) < 0.12)
    dist = float((q[band]@np.array(n)).min())
    top = shoulder + axis*0.043 + n*(dist-0.0007)
    length = (top.z-0.453)/axis.z
    if not 0.60 < length < 1.09:
        raise ValueError(f"Back pad length {length}")
    bottom = top-axis*length
    pad = pf.pad("Adjustable back pad", (0.24,length,0.064),
                 top-axis*(0.5*length)-n*0.032, (-degrees,0,0))
    hinge = bottom - n*0.103
    neck = top-axis*0.058-n*0.103
    box_beam(pf,"Backboard",hinge,neck,0.095,0.079,"frame_mid")
    pivot = hinge+axis*0.55*length
    y = hinge.y
    back,front = y+0.346,neck.y-0.073
    pf.cyl("Backrest hinge",0.043,0.211,hinge,(0,90,0),"steel")
    for s in (-1,1):
        pf.cyl("End cap",0.033,0.019,hinge+X*0.107*s,(0,90,0),"rubber")
    rail(pf,(0,front),(0,back),0.088)
    for yy,xx in ((front,0.298),(back,0.129)):
        rail(pf,(-xx,yy),(xx,yy))
        for s in (-1,1):
            foot(pf,s*xx,yy)
    box_beam(pf,"Seat post",Vector((0,y,0.034)),hinge,0.097,0.092)
    mount = Vector((0,front+0.179,0.09))
    box_beam(pf,"Ladder support",mount,pivot,0.066,0.063,"frame_mid")
    for center in (pivot,mount):
        pf.cyl("Adjustable pin",0.026,0.139,center,(0,90,0),"steel")
        pf.cyl("Lock",0.021,0.013,center+X*0.075,(0,90,0),"accent")
    for i in range(5):
        pf.box("Notch",(0.126,0.026,0.056),mount+Y*(i*0.051-0.029)-Z*0.014,
               mat="frame_mid",bevel=0.005)
    y0 = bottom.y+0.017
    pf.pad("Short seat", (0.202,0.277,0.06), (0,y0+0.138,0.408))
    box_beam(pf,"Seat spine",hinge,Vector((0,y0+0.24,0.349)),0.088,0.073)
    box_beam(pf,"Rear support",Vector((0,back,0.045)),Vector((0,y0+0.22,0.345)),0.073,0.079)
    update()
    return pad


def install(ex, recipe):
    import upper
    from bar_power import window
    from floor_balance import Quad
    if recipe["fix"] == "kneel":
        # Both descriptions explicitly call for the same bent-knee kick.
        Quad.balanced = tuple(window(i,0,23,52,89) for i in range(90))
        Quad.poses = (1,13,35)
        return

    class Pair(upper.Row):
        balanced = tuple(window(i,0,24,53,89) for i in range(90))
        poses = (1,13,39)

        def stand(self, stance):
            if self.support == "bench_chest":
                self.p.set_pelvis((0,0.14,0.734),pitch_deg=self.pitch)
                ankle = 0.073
                # Straddle the short seat, with both knees tracking outward.
                for _ in range(2):
                    for side, sign in (("L",1),("R",-1)):
                        self.p.pose_leg(side,(sign*0.252,0.535,ankle),(sign*0.645,-0.56,0),
                                        (sign*0.174,-1,0))
                    _,pts=geometry(self.body)
                    ankle -= float(pts[:,2].min())
                return
            self.pitch = 45
            self.p.set_pelvis((0,0.14,0.84),pitch_deg=self.pitch)
            return super().stand(stance)

        def bench(self):
            return training_bench(self)

        def arm_path(self, u):
            end = 105 if self.support == "bench_chest" else 98
            return lean(4+(end-4)*u), lean(-5+24*u)

        def path(self,side,sign,u):
            result=super().path(side,sign,u)
            if not recipe.get("hang") and self.support!="bench_chest":
                return result
            # Sweep around the outside of each knee. Keep the forearm
            # direction, neutral grip and humerus length unchanged.
            wrist,rotation,center,axis,pole=result
            x=0.46
            if self.support=="bench_chest":
                x+=0.115*sin(radians(180)*u)
            if recipe.get("hang"):
                blend=min(1,u/0.38)
                x-=0.29*(1-blend*blend*(3-2*blend))
            radial=(self.arm_path(u)[0]*(1-x*x)**0.5 + X*(x*sign))*pole.length
            shift=radial-pole
            return wrist+shift,rotation,center+shift,axis,radial

        def sample_metrics(self,points,ids):
            return {"arms":{k:[list(self.p.bone_world_head(part+"."+k)) for part in
                              ("upperarm01","lowerarm01","wrist","upperleg01")] for k in "LR"},
                    "handles":{k:list(self.gear.grips[k].carrier.matrix_world.to_3x3().normalized() @ X)
                               for k in "LR"}}
    upper.Row = Pair
