"""Single-stack floor pulldown and weighted work on the existing decline bench."""
import numpy as np
from mathutils import Vector
from batch_templates import bent_leg, unit
from bench_mat import Decline
from freebody import rot
from plate_core import PlateCore
from pulley_body import PulleyBody
from rigging import SIDES, grip_axis, palm_rotation, solve
from static_pose import solve_two_bone_ik
from studio import frame_camera, update
from variants import patch


class FloorPull(PulleyBody):
    ground_contacts = ("trunk",)
    correct_fold = PlateCore.correct_fold

    def setup(self):
        from assemblies import RADIUS
        from hand_grip import apply_anatomical_grip
        super().setup()
        # Fit the four phalange chains independently to the 29 mm stirrup sleeve.
        flexions = ((46, 52, 19), (55, 51, 22), (56, 42, 17), (50, 30, 11))
        angles = {
            f"finger{digit}-{joint}": (angle, 0, splay if joint == 1 else 0)
            for digit, (chain, splay) in enumerate(zip(flexions, (-3.5, -1, 2, 5)), 2)
            for joint, angle in enumerate(chain, 1)
        }
        for side, _ in SIDES:
            apply_anatomical_grip(self.rig, side, RADIUS, style="pulldown", angles_override=angles)
        update()

    def config(self):
        self.skin_patches = ("leg.L", "leg.R")
        self.h = .094
        # Plant the feet on either side of the narrow tower, clear of its base.
        self.ankles = {k: Vector((s*.35, -.59, .067)) for k,s in SIDES}
        self.place(0)
        self.h += .001 - float(patch(self, "trunk")[:,2].min())
        for k,s in SIDES:
            self.ankles[k].z += .001 - float(patch(self, "foot."+k)[:,2].min())

    def place(self, u):
        self.p.set_pelvis((0,0,self.h), pitch_deg=-23)
        self.p.set_spine(flex_x_deg=6, head_pitch_deg=-5)
        for k,s in SIDES:
            bent_leg(self.p,k,self.ankles[k],unit(.36*s,0,1),0,.28)
        self.p.set_clavicle("L",12-15*u,7-13*u)
        self.p.set_clavicle("R",6,11)
        update()

    def outlet(self, side):
        return (0,-.408,1.944), (0,-1,0)

    def construct(self):
        super().construct()
        # Bridge the carriage rails to the uprights behind the pulley.
        run = self.runs["L"]
        root = run.stack.parent
        # Align the high outlet with the working shoulder, leaving the stack
        # between the feet. Move the physical wheel and its cable exit together.
        offset = Vector((.19, .145, 0))
        carriage = [part for part in root.children
                    if part.name.startswith(("Cable trolley", "Pulley rim", "Pulley axle"))]
        if len(carriage) != 3:
            raise ValueError("Expected trolley, pulley rim and axle on the single stack")
        for part in carriage:
            part.location += offset
        run.anchor += offset
        height = run.anchor.z
        self.pf.box("Pulley crosspiece", (.426,.04,.062), (0,.113,height), parent=root)
        self.pf.box("Pulley extension", (.072,offset.y,.062),
                    (offset.x,.113 + offset.y/2,height), parent=root)
        for _, sign in SIDES:
            self.pf.box("Rail bracket", (.04,.112,.062),
                        (sign*.202,.056,height), parent=root)

        # Fixed front post for the other hand. Only the stirrup drives the stack.
        if self.params["support_grip"] != "thumb_down" or self.grip != "neutral":
            raise ValueError("Expected reverse grip on the post and neutral grip on the cable")
        self.post_grip("R", (-.123, -.452, .54), (-.174, -.54),
                       axis=unit(0, 0, 1), upright=True)

    def free_arm(self, u):
        # Fit the supporting wrist to the vertical grip with the thumb down.
        side, pos, axis, offset = self.brace
        shoulder = self.joint("upperarm01", side)
        pole = unit(-1, .2, .015)
        aim = pos - shoulder
        for _ in range(6):
            turn = palm_rotation(self.rig, side, axis, aim, -1)
            wrist = pos - turn @ offset
            elbow = solve_two_bone_ik(shoulder, wrist, self.p.upper_arm_len, self.p.lower_arm_len, pole)
            aim = wrist - elbow
        solve(self.p, side, wrist, turn, pole)
        goal = self.goals[side]
        goal.location = wrist - pos
        goal.rotation_mode = "QUATERNION"
        goal.rotation_quaternion = turn.to_quaternion()

    def path(self, side, s, u):
        shoulder = self.joint("upperarm01",side)
        a, b = self.p.upper_arm_len, self.p.lower_arm_len
        top = shoulder + unit(.055,-.385,.92)*(.987*(a+b))
        bottom = shoulder + Vector((.067,-.205,.063))
        wrist = top.lerp(bottom,u)
        wrist.y -= .059*4*u*(1-u)
        pole = unit(.36,-.27,-1)
        elbow = solve_two_bone_ik(shoulder,wrist,a,b,pole)
        # Neutral pulling hand: palm faces medially, handle runs front to back.
        aim = (wrist-elbow).normalized()
        axis = grip_axis(aim, self.grip, s)
        turn = palm_rotation(self.rig,side,axis,aim,s)
        pt = wrist + turn@self.offsets[side]
        return pt,axis,turn,pole

    def camera(self, scene):
        frame_camera(scene,(6,1.42,1.58),(0,-.245,1.01),4.98,69)

    def measure(self, u, p, ids, patches, pen, contact):
        import bpy
        from qa_check import signed
        super().measure(u,p,ids,patches,pen,contact)
        for side, _ in SIDES:
            for part in ("hand", "fore", "upper"):
                region = part + "." + side
                pen[region+" / knee"] = 1000*patches[region].overlap(patches["leg."+side])
        if not hasattr(self, "digits"):
            # Cache indices only. Each check uses the deformed skin of the current frame.
            mesh = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            # Non-bone masks (including "body") can have weight 1 on each fingertip.
            self.digits = {}
            for side, _ in SIDES:
                groups = {g.index: g.name.split("-")[0] for g in self.body.vertex_groups
                          if g.name.startswith(("finger","metacarpal","wrist")) and g.name.endswith("."+side)}
                digits = self.digits[side] = {f"finger{i}": [] for i in range(1,6)}
                for i in ids["hand."+side]:
                    weights = mesh.vertices[int(i)].groups
                    group = max((g for g in weights if g.group in groups), key=lambda g:g.weight, default=None)
                    if group and groups[group.group] in digits:
                        digits[groups[group.group]].append(int(i))
        for side, digits in self.digits.items():
            for name, indices in digits.items():
                gap = signed(p[indices], self.gear.grips[side].surface).min()
                contact[name+(" / grip" if side == "L" else " / post")] = abs(float(gap))*1000

    def sample_metrics(self, p, ids):
        from math import degrees
        from hand_grip import _palm_frame_in_wrist_local
        # Check the evaluated wrist and fingers, not just the requested IK rotation.
        basis = self.rig.matrix_world.to_3x3() @ self.rig.pose.bones["wrist.L"].matrix.to_3x3()
        _, finger, palm, _ = _palm_frame_in_wrist_local(self.rig,"L")
        aim = self.joint("wrist","L") - self.joint("lowerarm01","L")
        support = self.rig.matrix_world.to_3x3() @ self.rig.pose.bones["wrist.R"].matrix.to_3x3()
        _, fingers_r, _, _ = _palm_frame_in_wrist_local(self.rig, "R")
        arm_r = self.joint("wrist","R") - self.joint("lowerarm01","R")
        post = self.gear.grips["R"].target.matrix_world.translation
        line = self.runs["L"].anchor - self.runs["L"].eye.matrix_world.translation
        return {
            "post_wrist_deg": degrees(arm_r.angle(support@fingers_r)),
            "post_height_m": post.z,
            "post_forward_m": self.joint("upperarm01","R").y - post.y,
            "post_index_below_pinky_mm": 1000*(self.joint("finger5-1","R").z-self.joint("finger2-1","R").z),
            "post_thumb_below_center_mm": 1000*(post.z-self.joint("finger1-3","R").z),
            "pull_palm_medial": -(basis@palm).normalized().x,
            "pull_palm_fore_aft": (basis@palm).normalized().y,
            "pull_index_behind_pinky_mm": 1000*(self.joint("finger2-1","L").y-self.joint("finger5-1","L").y),
            "wrist_offset_deg": degrees(aim.angle(basis@finger)),
            "cable_vertical_deg": degrees(line.angle(Vector((0,0,1)))),
        }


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
