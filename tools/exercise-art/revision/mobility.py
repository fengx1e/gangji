"""Corrections for asymmetric stretches and hands kept in front of the chest."""
from mathutils import Vector

from batch_templates import bent_leg, unit
from freebody import rot
from rigging import SIDES
from series_rig import X, Z


def prayer(self, u):
    axis = (self.joint("upperarm01", "L") - self.joint("upperarm01", "R")).normalized()
    front = axis.cross(Z).normalized()
    center = self.shoulders() + 0.319 * front - 0.211 * Z
    for k, s in SIDES:
        self.brace(k, center + 0.034 * s * axis, unit(s, 0.18, -0.6), Z, -axis * s)


def quad(self, u):
    # Show the stretch after catching the foot, keeping both knees level.
    self.trunk((-0.056, 0.02, 0.839), 3 - 3 * u)
    self.ankle_targets = {"R": Vector((-0.094, -0.021, 0.067))}
    bent_leg(self.p, "R", self.ankle_targets["R"], unit(-0.06, -1, 0), 0)
    self.line_leg("L", unit(0.091, 0.028 + 0.051 * u, -1),
                  rot(141 + 4.5 * u) @ (-Z), 143 + 5 * u)


def hold_ankle(self, u):
    ankle = self.joint("foot", "L")
    wrist = ankle + Vector((0.087, -0.013, 0.134))
    self.brace("L", wrist, unit(1, 0.653, 0.158), unit(-0.24, 0.165, -1), -X)
    self.open_arm("R", -1, (-0.56, -0.078, -1), (-0.374, -0.316, -1))


def install(ex, design):
    from series_flow import Standing
    from series_mobility import Hip
    if design["rig"] == "revolve":
        Standing.arms = prayer
    elif design["rig"] in ("frog", "pigeon"):
        base = Hip.configure

        def configure(self):
            base(self)
            mat = next(o for o in self.pf.scene.objects if o.name == "Knee mat")
            mat.location.y = -0.046
            mat.dimensions = (1.05, 1.637, 0.012)
            mat["half"] = (0.525, 0.8185, 0.006)
        Hip.configure = configure
    elif design["rig"] == "walk":
        base = Hip.brace

        def brace(self, k, point, pole, finger, face):
            sign = 1 if k == "L" else -1
            point = Vector(point) + X*(0.032*sign)
            return base(self,k,point,unit(1.39*sign,0.85,-0.24),finger,face)
        Hip.brace = brace
    elif design["rig"] == "mermaid":
        Hip.arms = mermaid
    elif design["rig"] == "hamstring_up":
        Hip.arms = hamstrings
    elif design["rig"] == "quad":
        Hip.place = quad
        Hip.arms = hold_ankle
    else:
        raise ValueError("Unregistered mobility pose")


def mermaid(self, u):
    from series_rig import Y
    for k,s in SIDES:
        sh = self.joint("upperarm01",k)
        stretch = max(0,s*self.turn)
        planted = max(0,-s*self.turn)
        side = rot(-s*(18+182*stretch),"Y") @ (-Z)
        upper = sh + (side + Y*0.025).normalized()*0.465
        base = Vector((s*0.467, 0.044+s*0.071, 0.051))
        # Finish planting the supporting hand before the deepest side bend.
        q = min(1,planted*1.72)
        wrist = upper.lerp(base,q*q*(3-2*q))
        wrist.z = max(0.051,wrist.z)
        self.brace(k, wrist, unit(s*(0.39+0.78*q),0.91,-0.016),
                   side.lerp(unit(s,0.12,-0.16), max(0,1-2*stretch)), -Y)


def hamstrings(self,u):
    from series_rig import Y
    thigh = self.joint("upperleg01","L").lerp(self.joint("lowerleg01","L"),0.54)
    for k,s in SIDES:
        dx = 0.124 if s>0 else -0.18
        # Reach across with a slight elbow bend instead of squeezing the
        # upper arm against the chest at the low endpoint.
        wrist = thigh + Vector((dx,0.047+0.076*(1-u),0.035))
        self.brace(k,wrist,unit(s,0.05,-0.21),unit(-s,-0.202,0.071),-Y)
