"""Same-side input handles and a parallelogram drive on a suspended arc trainer."""
from math import asin, cos, pi, sin

from assemblies import line
from batch_templates import unit
from mathutils import Vector
from platforms import PAIRS, arm_pivot
from rigging import SIDES
from series_cardio import console, footing, hub
from series_locomotion import Cycle
from series_rig import X, Y, Z
from chassis import tube

RADIUS = 0.783
INPUT = 0.218


def wheel(s):
    return Vector((s*0.269, -0.815, 0.613))


def shoulder(s):
    return Vector((s*0.248, -0.52, 0.904))


def configure(q):
    Cycle.configure(q)
    if q.action != "arc":
        raise ValueError("Arc trainer only")
    q.steps, q.levers, q.linkages, q.connections = {}, {}, {}, {}
    pf = q.pf
    q.vers = False
    q.poses = tuple(1 + round(89*f/q.cycles) for f in (0, 0.25, 0.75))
    for y in (-0.895, 0.559):
        footing(pf, y, 0.757)
    hub(pf, -0.815, 0.613, 0.355, 0.382)
    tube(pf, "Front mast", [(0, -0.893, 0.076), (0, -0.814, 0.62),
                           (0, -0.731, 1.174), (0, -0.68, 1.516)], 0.067)
    console(pf, -0.657, 1.538, 0.368)
    pf.box("Tray", (0.441, 0.206, 0.068), (0, -0.706, 1.238), mat="frame_mid", bevel=0.024)
    for k, s in SIDES:
        x = s*0.344
        tube(pf, "Arch", [(x, -0.895, 0.069), (x, -0.751, 0.588), (x, -0.562, 0.887),
                          (x, -0.369, 0.936), (x, 0.037, 0.936), (x, 0.567, 0.069)], 0.046)
        pf.box("Pendulum beam", (0.096, 0.486, 0.099), (x, -0.146, 0.936),
               mat="frame_mid", bevel=0.024)
        pf.cyl("Input shaft", 0.044, 0.189, (s*0.269, -0.815, 0.613), (0, 90, 0), "steel")
        tube(pf, "Handle drive", [(x, -0.815, 0.613), (x, -0.52, 0.904)], 0.052, "frame_mid")
        pf.cyl("Handle bearing", 0.061, 0.124, shoulder(s) + s*0.066*X, (0, 90, 0), "frame")
        pf.cyl("Axle cap", 0.033, 0.182, shoulder(s) + s*0.062*X, (0, 90, 0), "steel")
        q.grip(k, q.rod("Handle", 0.016, "grip"), radius=0.016)
        q.levers[k] = q.rod("Input handle", 0.023, "frame_mid")
        step = q.steps[k] = q.move(pf.box("Foot platform", (0.146, 0.337, 0.036), mat="grip"))
        pf.box("Heel cup", (0.149, 0.018, 0.08), (0, 0.163, -0.001), mat="frame_mid",
               bevel=0.008, parent=step)
        pf.box("Sole carrier", (0.127, 0.327, 0.032), (0, 0, -0.032),
               mat="frame", bevel=0.01, parent=step)
        q.linkages[k] = []
        for off in PAIRS:
            a = arm_pivot(s, off)
            pf.cyl("Pendulum bearing", 0.056, 0.107, a + s*0.043*X, (0, 90, 0), "frame", bevel=0.009)
            pf.cyl("Axle", 0.026, 0.143, a + s*0.043*X, (0, 90, 0), "steel")
            pf.cyl("Pedal pin", 0.032, 0.149, (s*0.065, off, -0.034),
                   (0, 90, 0), "frame_mid", parent=step)
            q.linkages[k].append(q.rod("Suspension", 0.025, "frame"))
        q.connections[k] = (q.rod("Crank", 0.032, "frame_mid"), q.rod("Connecting link", 0.021, "steel"),
                            *(q.move(pf.cyl("Link bearing", 0.041, 0.072, (0, 0, 0),
                                            (0, 90, 0), "frame_mid")) for _ in range(2)))


def arms(q, u):
    for k, s in SIDES:
        dy = q.steps[k].location.y + 0.127
        angle = asin(dy / RADIUS)
        down = Y*sin(angle) - Z*cos(angle)
        crank, tie, a, b = q.connections[k]
        a.location = wheel(s) + down*INPUT
        b.location = arm_pivot(s, PAIRS[0]) + down*INPUT
        line(crank, wheel(s), a.location)
        line(tie, a.location, b.location)
        # Same-side forward. The front drive reverses the angular direction
        # for the upright grip and reduces its swing relative to the pedals.
        axis = Y*sin(0.645*angle) + Z*cos(0.645*angle)
        point = shoulder(s) + axis*0.508
        grip_axis = axis
        q.attach(k, point, grip_axis, unit(0, -1, 0.32), unit(s*0.384, 0.646, -1))
        line(q.gear.grips[k].surface, point - grip_axis*0.099, point + grip_axis*0.099)
        line(q.levers[k], shoulder(s), point - grip_axis*0.095)


def metrics(q, p, ids):
    def position(obj):
        return list(obj.matrix_world.translation)
    result = {}
    for k, _ in SIDES:
        crank, tie, a, b = q.connections[k]
        end = tie.matrix_world.to_3x3() @ (Z*0.5)
        mid = tie.matrix_world.translation
        result[k] = [position(q.steps[k]), position(q.gear.grips[k].target)]
        result["rod." + k] = [position(a), position(b), list(mid - end), list(mid + end)]
    return result


def install():
    import platforms
    from series_cardio import Stepper
    platforms.RADIUS = RADIUS
    base_trunk = Stepper.trunk

    def follow(q, *args, **kwargs):
        # The shoulders follow the same-side poles, independent of the pelvis.
        base_trunk(q, *args, twist=14*sin(2*pi*q.t), **kwargs)

    Stepper.trunk = follow
    Stepper.configure = configure
    Stepper.place = platforms.place
    Stepper.arms = arms
    Stepper.sample_metrics = metrics
