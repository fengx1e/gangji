"""Single-stack floor pulldown and weighted work on the existing decline bench."""
import numpy as np
from mathutils import Vector
from batch_templates import bent_leg, unit
from bench_mat import Decline
from freebody import flat_frame, rot, spread_hand
from plate_core import PlateCore
from pulley_body import PulleyBody
from rigging import SIDES, palm_rotation
from static_pose import solve_two_bone_ik
from studio import frame_camera, update
from variants import patch


class FloorPull(PulleyBody):
    ground_contacts = ("hand.R", "trunk")
    correct_fold = PlateCore.correct_fold

    def config(self):
        spread_hand(self.p, "R", -1)
        self.h = .094
        self.ankles = {k: Vector((s*.154, -.724, .067)) for k,s in SIDES}
        self.place(0)
        self.h += .001 - float(patch(self, "trunk")[:,2].min())
        for k,s in SIDES:
            self.ankles[k].z += .001 - float(patch(self, "foot."+k)[:,2].min())

    def place(self, u):
        self.p.set_pelvis((0,0,self.h), pitch_deg=-17)
        self.p.set_spine(flex_x_deg=6, head_pitch_deg=-5)
        for k,s in SIDES:
            bent_leg(self.p,k,self.ankles[k],unit(.11*s,0,1),0,.08)
        self.p.set_clavicle("L",12-15*u,7-13*u)
        self.p.set_clavicle("R",-2,0)
        update()

    def outlet(self, side):
        return (.227,-.979,1.944), (0,-1,0)

    def free_arm(self, u):
        m = flat_frame(-1, 104)
        self.palm("R", Vector((-.313,.100,.0274)), unit(-1,.75,0),
                  m @ unit(0,-1,0), m @ unit(0,0,-1), True)

    def path(self, side, s, u):
        shoulder = self.joint("upperarm01",side)
        axis = unit(-s,0,0)
        # Thumb towards the outside, palm facing the athlete at the bottom.
        a, b = self.p.upper_arm_len, self.p.lower_arm_len
        top = shoulder + unit(0,-.75,.76)*(.974*(a+b))
        bottom = shoulder + Vector((.073,-.225,-.068))
        wrist = top.lerp(bottom,u)
        wrist.y -= .067*4*u*(1-u)
        pole = unit(.415,-.36,-1)
        elbow = solve_two_bone_ik(shoulder,wrist,a,b,pole)
        # Let the D handle swivel. Its crossbar stays perpendicular to the forearm.
        aim = (wrist-elbow).normalized()
        axis = (axis - aim*axis.dot(aim)).normalized()
        turn = palm_rotation(self.rig,side,axis,aim,s)
        pt = wrist + turn@self.offsets[side]
        return pt,axis,turn,pole

    def camera(self, scene):
        frame_camera(scene,(5.8,3.25,1.66),(.035,-.503,.964),4.97,69)


class DeclinePlate(PlateCore):
    floor_back = False
    pos = Decline.pos

    def config(self):
        self.rise = self.ex.key == "decline-otis-up"
        self.crunch = self.ex.key == "decline-crunch"
        self.ground = self.ex.key == "bodyweight-russian-twist"
        self.floor_back = self.ground
        self.halfwidth, self.lift = .195, .078
        self.heights = None
        from leg_lock import bench, fit_bolsters
        if self.ground:
            self.m = rot(0)
            self.origin = Vector((0,0,0))
            self.tilt = 0
            self.ankles = {k:Vector((s*.131,-.578,.067)) for k,s in SIDES}
        else:
            bench(self)
        self.h = .075
        self.hip_offset = self.p.bones["upperleg01.L"].head_local-self.p.bones["root"].head_local
        self.balanced = True
        if self.alternating:
            self.poses = (1,23,67)
        heights = []
        for u in np.linspace(0,1,17):
            self.place(float(u))
            # Fit to the upper plane even if the initial pose passes the pad midline.
            pts = (patch(self,"trunk")-np.array(self.origin)) @ np.array(self.m)
            heights.append(self.h+.001-float(pts[:,2].min()))
        self.heights = heights
        self.place(0)
        if self.ground:
            for k,s in SIDES:
                self.ankles[k].z += .001-float(patch(self,"foot."+k)[:,2].min())
        else:
            fit_bolsters(self)
        if self.crunch:
            self.clearance = []
            for u in np.linspace(0,1,13):
                self.place(float(u))
                local = (patch(self,"trunk")-np.array(self.base)) @ np.array(self.orientation)
                self.clearance.append(float(local[np.sum(local[:,:2]**2,axis=1)<.097**2,2].max())+.018)
        if self.rise:
            local = (patch(self,"trunk")-np.array(self.base)) @ np.array(self.orientation)
            self.rest = float(local[np.sum(local[:,:2]**2,axis=1)<.097**2,2].max())+.018

    def construct(self):
        PlateCore.construct(self)
        if self.alternating:
            del self.extra_contacts["plate / chest"]

    def place(self,u):
        h = self.h if self.heights is None else float(np.interp(16*abs(u),range(17),self.heights))
        angle = self.tilt-90+93*u if self.rise else -53
        flex = 12*u+10*4*u*(1-u) if self.rise else 12
        yaw = 0 if self.rise else 35*u
        if self.crunch:
            angle, flex, yaw = self.tilt-90, 42*u, 0
        hip_y = (rot(angle-self.tilt)@self.hip_offset).y
        self.p.set_pelvis(self.pos(-hip_y,h),pitch_deg=angle)
        self.p.set_spine(flex_x_deg=flex,twist_z_deg=yaw,head_pitch_deg=3+4*abs(u))
        self.ankle_targets = self.ankles
        for k,s in SIDES:
            bent_leg(self.p,k,self.ankles[k],unit(.024*s,-.21,1),0 if self.ground else -8,0)
            self.p.set_clavicle(k,2+13*u if self.rise else 3,4)
        update()
        sh = (self.joint("upperarm01","L")+self.joint("upperarm01","R"))*.5
        if self.rise:
            self.orientation = rot(self.tilt*(1-u))
            self.base = sh+self.orientation@Vector((0,-.159,0))
            forward = .159*(1-u)+.035*u+.093*4*u*(1-u)
            finish = max(0.,(u-.4)/.6)
            height = getattr(self,"rest",.134)*(1-u)+(.541-self.lift)*u+.014*finish**2*(3-2*finish)
            self.center = sh+self.orientation@Vector((0,-forward,height))
        elif self.crunch:
            self.orientation = rot(self.tilt+.82*flex)
            self.base = sh+self.orientation@Vector((0,-.159,0))
            if len(getattr(self,"clearance",())) == 13:
                d = float(np.interp(12*u,range(13),self.clearance))
                self.center = self.base+self.orientation@Vector((0,0,d))
        else:
            frame = rot(angle+flex) @ rot(yaw,"Z")
            self.orientation = frame @ rot(55)
            self.center = sh+frame@Vector((.111*u,-.309,-.162))

    def camera(self,scene):
        if self.rise:
            frame_camera(scene,(5.38,-2.12,1.85),(0,.055,.837),4.39,68)
        elif self.crunch:
            frame_camera(scene,(5.7,-1.95,2.85),(0,.064,.44),3.93,69)
        elif self.ground:
            frame_camera(scene,(3.6,-5.1,2.93),(0,-.168,.235),3.33,71)
        else:
            frame_camera(scene,(4.4,-4.5,2.85),(0,.052,.552),3.92,70)
