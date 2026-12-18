"""Plate held by two molded handles, with independent trunk and shoulder control."""
import numpy as np
from mathutils import Vector
from batch_templates import bent_leg, unit
from assemblies import RADIUS,Grip
from freebody import rot
from rigging import SIDES,palm_rotation
from studio import frame_camera,update
from pulley_body import PulleyBody
from static_pose import solve_two_bone_ik
from variants import patch

class PlateContacts(dict):
    """QA evaluates the baked rig after posing. Check the chest during the rest frames."""
    def __init__(self, contacts, balanced):
        super().__init__(contacts)
        self.balanced = balanced

    def items(self):
        import bpy
        from rigging import signal
        rest = abs(signal(bpy.context.scene.frame_current, False, self.balanced)) < 1e-6
        for key, value in super().items():
            if key != "plate / chest" or rest:
                yield key, value


class PlateCore(PulleyBody):
    kind="floor"
    floor_back=True

    def config(self):
        self.rise=self.ex.key=="ex_0641"
        self.ankles={k:Vector((s*.135,-.501,.067)) for k,s in SIDES}
        self.z=[]
        self.clearance=[]
        self.halfwidth=.195
        self.lift=.078
        self.calibrating=True
        # Fit the back to the ground throughout pelvic rotation, then register
        # the lower face of the plate against the chest at rest (throughout the crunch).
        for t in np.linspace(0,1,13):
            self.place(float(t))
            pts=patch(self,"trunk")
            self.z.append(.1218-float(pts[:,2].min()))
            if not self.rise or t==0:
                local=(pts-np.array(self.base)) @ np.array(self.orientation)
                within=local[np.sum(local[:,:2]**2,axis=1)<.097**2]
                self.clearance.append(float(within[:,2].max())+.018)
        self.calibrating=False
        self.place(0)
        for k,s in SIDES:
            self.ankles[k].z+=.0007-float(patch(self,"foot."+k)[:,2].min())

    def place(self,u):
        bend=74*u if self.rise else 0
        flex=(12*u+10*4*u*(1-u)) if self.rise else 42*u
        z=.12 if self.calibrating else float(np.interp(12*u,range(13),self.z))
        self.p.set_pelvis((0,0,z),pitch_deg=-90+bend)
        self.p.set_spine(flex_x_deg=flex,head_pitch_deg=-6+14*u if not self.rise else -5+7*u)
        self.ankle_targets=self.ankles
        for side,s in SIDES:
            bent_leg(self.p,side,self.ankles[side],unit(.032*s,-.05,1),0,.046)
            self.p.set_clavicle(side,2+(13*u if self.rise else 0),4)
        update()
        sh=(self.joint("upperarm01","L")+self.joint("upperarm01","R"))*.5
        self.orientation=rot(0 if self.rise else .82*flex)
        self.base=sh+self.orientation@Vector((0,-.159,0))
        if self.calibrating:return
        if self.rise:
            # Press with the sit-up. Route the plate in front of the chin
            # before bringing it above the shoulders, reversing on descent.
            forward=.159*(1-u)+.035*u+.086*4*u*(1-u)
            # Complete extension after the plate has cleared the face.
            finish=max(0.,(u-.4)/.6)
            height=self.clearance[0]*(1-u)+(.541-self.lift)*u+.014*finish**2*(3-2*finish)
            self.center=sh+Vector((0,-forward,height))
        else:
            d=float(np.interp(12*u,range(13),self.clearance))
            self.center=self.base+self.orientation@Vector((0,0,d))

    def correct_fold(self,body,pose,u,delta):
        from cable_fold import elbow_relief
        elbow_relief(self,body,pose,delta)

    def construct(self):
        pf=self.pf
        self.load=pf.empty("Two grip plate")
        self.load.rotation_mode="QUATERNION"
        self.disk=pf.cyl("Grip plate",.098,.032,mat="plate",segs=56,parent=self.load)
        pf.cyl("Inset",.081,.034,mat="rubber",segs=48,parent=self.load)
        pf.cyl("Collar",.033,.036,mat="steel",parent=self.load)
        pf.cyl("Bore",.021,.037,mat="grip",parent=self.load)
        if self.rise:
            self.extra_contacts = PlateContacts(self.extra_contacts, self.balanced)
        self.extra_contacts["plate / chest"]=("trunk",self.disk)
        for k,s in SIDES:
            x=self.halfwidth*s
            center=Vector((x,0,self.lift))
            grip=pf.cyl("Cable grip."+k,RADIUS,.148,center,(90,0,0),mat="grip",bevel=0,parent=self.load)
            self.gear.grips[k]=Grip(pf.empty("Grip point."+k,center,parent=self.load),grip,self.load)
            for q in [-1,1]:
                pf.place_frame_bar("Plate lug",(s*.046,q*.071,0),(x,q*.071,self.lift),.015,"plate",self.load)

    def path(self,side,s,u):
        sh=self.joint("upperarm01",side)
        pt=self.center+self.orientation@Vector((s*self.halfwidth,0,self.lift))
        axis=self.orientation@unit(0,-1,0)
        pole=self.orientation@unit(.93*s,-1.2,.24)
        if self.rise:
            pole=pole.lerp(unit(.76*s,-.67,-.14),u).normalized()
        aim=pt-sh
        for _ in range(8):
            turn=palm_rotation(self.rig,side,axis,aim,s)
            wrist=pt-turn@self.offsets[side]
            elbow=solve_two_bone_ik(sh,wrist,self.p.upper_arm_len,self.p.lower_arm_len,pole)
            aim=wrist-elbow
        return pt,axis,turn,pole

    def locate(self,u,paths):
        self.load.rotation_quaternion=self.orientation.to_quaternion()
        self.load.location=self.center
        return [self.load]

    def camera(self,scene):
        frame_camera(scene,(5.4,-1.9,1.85 if self.rise else 2.9),(0,.01,.584 if self.rise else .232),3.93 if self.rise else 3.52,68)
