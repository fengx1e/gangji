"""Decline bench with a knee bolster and a separate front ankle restraint."""
from mathutils import Vector
import numpy as np
from freebody import rot
from rigging import SIDES
from variants import patch


def bench(t):
    t.tilt = t.params["bench_angle_deg"]
    t.m = rot(t.tilt)
    t.origin = Vector((0,0,.486))
    t.foot_floor = dict.fromkeys(t.fixed,None)
    t.ankles = {k:Vector((s*.139,-.445,.385)) for k,s in SIDES}
    pf = t.pf
    t.chest_pad = pf.pad("Decline pad",(.37,.98,.074),t.pos(.351,-.037),(t.tilt,0,0))
    for y in (-.181,.694):
        pos = t.pos(y,-.087)
        pf.box("Upright",(.068,.068,pos.z),(0,pos.y,pos.z*.5))
        pf.box("Stabilizer",(.59,.103,.047),(0,pos.y,.0235))
    pf.box("Seat rail",(.07,1.035,.058),t.pos(.232,-.105),(t.tilt,0,0))


def fit_bolsters(t):
    pf = t.pf
    knee = np.array(t.joint("lowerleg01","L"))[1:]
    leg = patch(t,"leg.L")[:,1:]
    foot = patch(t,"foot.L")[:,1:]
    # Move along the inside bisector of thigh and shin, toward the popliteal crease.
    hip = np.array(t.joint("upperleg01","L"))[1:]
    ankle = np.array(t.ankles["L"])[1:]
    direction = sum(v/np.linalg.norm(v) for v in (hip-knee,ankle-knee))
    direction /= np.linalg.norm(direction)
    r = .067
    low,high = 0.,.32
    for _ in range(18):
        d = (low+high)/2
        if np.linalg.norm(leg-(knee+d*direction),axis=1).min()<r+.002:
            low=d
        else:
            high=d
    y,z = knee+high*direction
    top = (0,y,z)
    radius = .057
    # Capture the instep just below the shin. A toe touching the pad is insufficient.
    z = ankle[1]+.073
    pts = np.vstack((leg,foot))
    near = pts[abs(pts[:,1]-z)<radius]
    y = float(np.min(near[:,0]-np.sqrt(radius**2-(near[:,1]-z)**2)))-.001
    bottom = (0,y,z)
    pf.place_frame_bar("Bolster post",t.pos(-.205,-.102),top,.027,"frame")
    pf.place_frame_bar("Shin yoke",top,bottom,.022,"frame")
    for label,region,pos,rad in (("knee","leg",top,r),("instep","foot",bottom,radius)):
        pf.cyl("Axle",.015,.547,pos,(0,90,0),mat="steel")
        for k,s in SIDES:
            pad = pf.cyl(label+" roller",rad,.192,(s*.145,*pos[1:]),(0,90,0),mat="pad",bevel=.008)
            pf.cyl("End cap",rad*.64,.012,(s*.248,*pos[1:]),(0,90,0),mat="frame_mid")
            t.extra_contacts[label+"."+k]=(region+"."+k,pad)
            if label=="instep":
                t.extra_contacts["shin."+k]=("leg."+k,pad)
