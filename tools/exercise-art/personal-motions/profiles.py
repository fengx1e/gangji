"""Overrides live in this render process only. No existing asset or source is replaced."""
def install(key):
    if key=="floor-seated-underhand-single-arm-pulldown":
        import pulley_body
        from additions import FloorPull
        pulley_body.cable_constructor=lambda ex: FloorPull
    if key in ("decline-otis-up","decline-russian-twist","decline-crunch","bodyweight-russian-twist"):
        import portable
        from additions import DeclinePlate
        portable.small_template=lambda ex: DeclinePlate
    if key=="hammer-strength-v-squat":
        from sled_hack import Squat
        base=Squat.init_pose
        def setup(self):
            base(self)
            self.eye=(5.73,-2.54,1.41)
        Squat.init_pose=setup
    if key=="machine-face-pulls":
        from cable_path import ToFace
        import pulley_body
        pulley_body.cable_constructor=lambda ex: ToFace
        from mathutils import Vector
        from batch_templates import unit
        from static_pose import solve_two_bone_ik
        from studio import frame_camera
        old=ToFace.config
        def configure(self):
            old(self)
            self.rope_length=.232
            self.rope_side=1
        def path(self,side,s,u):
            shoulder=self.joint("upperarm01",side)
            wrist=shoulder+Vector((s*(-.082+.144*u),-.455+.341*u,.123+.036*u))
            pole=unit(s,.24,-.23)
            elbow=solve_two_bone_ik(shoulder,wrist,self.p.upper_arm_len,self.p.lower_arm_len,pole)
            aim=(wrist-elbow).normalized()
            ref=unit(-s*.43,-.30-.69*u,-1+1.12*u)
            axis=(ref-aim*ref.dot(aim)).normalized()
            return self.hand_pose(side,s,wrist,pole,aim,axis)
        ToFace.config=configure
        ToFace.path=path
        ToFace.camera=lambda self,scene:frame_camera(scene,(5.24,2.84,2.41),(0,-.696,.938),5.12,70)
    if key=="ex_0007":
        from cable_lat import Lat
        from pulley_body import PulleyBody
        from pulldown import pose_axis,shoulders
        from cable_rig import Run,d_grip
        from rigging import SIDES
        from studio import update,frame_camera
        old_config,old_path=Lat.config,Lat.path
        def configure(self):
            old_config(self)
            self.span=.28
            self.bottom=.989
            self.rod=None
        def build(self):
            self.pads()
            pf=self.pf
            pf.box("Cross rail",(.996,.11,.063),(0,-.881,.035))
            for side,s in SIDES:
                x=s*self.span
                run=Run(pf,(x,-.796,2.111),(0,-1,0),"High pulley."+side,d_grip(self.gear,side))
                self.runs[side]=run
                start=run.anchor.copy()
                run.anchor.y=self.line_y
                pf.box("Overhead beam",(.097,run.anchor.y-start.y+.104,.069),(x,(run.anchor.y+start.y)*.5,2.189))
                pf.place_frame_bar("Overhead cable",start,run.anchor,.005,mat="cable")
                pf.cyl("End pulley",.056,.068,run.anchor,(0,90,0),"rubber")
                pf.cyl("End pin",.019,.135,run.anchor,(0,90,0),"steel")
            pf.box("Header",(.671,.094,.069),(0,-.787,2.189))
        def place(self,u):
            shoulders(self.p,0)
            for side,s in SIDES:
                amount=max(0,s*u)
                clav=self.p.pose["clavicle."+side]
                clav.rotation_quaternion.identity()
                pose_axis(clav,"Y",s*(-10+13*amount))
                pose_axis(clav,"Z",s*(-4+9*amount))
            update()
        def path(self,side,s,u):
            # Single-arm wrist geometry, both hands constrained to independent grips.
            self.one=True
            try:
                return old_path(self,side,s,max(0,s*u))
            finally:
                self.one=False
        Lat.config=configure
        Lat.place=place
        Lat.construct=build
        Lat.path=path
        Lat.locate=PulleyBody.locate
        Lat.camera=lambda self,scene:frame_camera(scene,(1.98,6.11,1.18),(0,-.389,1.119),5.618,74)
    if key in ("ex_0641","crunches"):
        import portable
        from plate_core import PlateCore
        portable.small_template=lambda ex: PlateCore
