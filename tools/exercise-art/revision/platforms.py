"""A fixed-handle arc trainer and a contra-lateral vertical climbing station."""
from math import cos, pi, sin, sqrt

from assemblies import line
from batch_templates import unit
from mathutils import Vector
from rigging import SIDES
from series_cardio import console, footing, hub
from series_locomotion import Cycle
from series_rig import X, Y, Z
from chassis import tube

RADIUS = 0.448
PAIRS = (-0.142, 0.111)


def arm_pivot(s, dy):
    return Vector((s * 0.273, -0.127 + dy, 0.153 + RADIUS))


def configure(q):
    Cycle.configure(q)
    q.steps, q.levers, q.linkages = {}, {}, {}
    pf = q.pf
    q.vers = q.action == "vertical"
    q.poses = tuple(1 + round(89*f/q.cycles) for f in (0.0, 0.25, 0.75))
    if q.vers:
        for y in (-0.4, 0.419):
            footing(pf, y, 0.837)
        pf.box("Climber spine", (0.151, 0.16, 2.255), (0, -0.43, 1.165),
               bevel=0.034, mat="frame_mid")
        pf.box("Crown", (0.313, 0.194, 0.128), (0, -0.421, 2.252),
               bevel=0.038, mat="frame")
        pf.box("Wall channel", (0.092, 0.071, 2.167), (0, -0.375, 1.156),
               bevel=0.014, mat="frame")
        for s in (-1, 1):
            x = 0.119*s
            for name, low, high in (("Foot", 0.073, 0.732), ("Grip", 1.271, 2.194)):
                pf.box(name+" track", (0.069, 0.063, high-low),
                       (x, -0.419, (high+low)/2), mat="steel", bevel=0.013)
                for z in (low, high):
                    pf.box("Track ferrule", (0.118, 0.144, 0.061),
                           (x, -0.423, z), mat="frame_mid", bevel=0.009)
            tube(pf, "Diagonal support", [(s*0.347, 0.411, 0.042),
                                          (s*0.284, -0.412, 1.088), (s*0.052, -0.412, 1.088)], 0.035)
            tube(pf, "Outside foot", [(s*0.347, 0.41, 0.046), (s*0.347, -0.4, 0.046)], 0.041)
        console(pf, -0.303, 1.355, 0.184)
        pf.box("Display bracket", (0.09, 0.109, 0.103), (0, -0.369, 1.355), mat="frame_mid")
    else:
        for y in (-0.84, 0.568):
            footing(pf, y, 0.741)
        pf.box("Lower spine", (0.124, 1.526, 0.076), (0, -0.139, 0.077), mat="frame_mid")
        hub(pf, -0.815, 0.378, 0.275, 0.389)
        tube(pf, "Front mast", [(0, -0.822, 0.14), (0, -0.736, 1.12), (0, -0.596, 1.484)], 0.068)
        console(pf, -0.576, 1.491, 0.41)
        tube(pf, "Display frame", [(-0.285, -0.686, 1.238), (0.285, -0.686, 1.238)], 0.032)
        for s in (-1, 1):
            x = s * 0.273
            a, b = (arm_pivot(s, off) for off in PAIRS)
            tube(pf, "Drive case", [(s*0.186, -0.807, 0.374),
                                     (s*0.317, -0.807, 0.381),
                                     (s*0.317, a.y, a.z), (s*0.317, b.y, b.z)], 0.049, "frame_mid")
            tube(pf, "Outside support", [(s*0.317, b.y, b.z), (s*0.317, 0.563, 0.076)], 0.037)
            for p in (a, b):
                pf.cyl("Pendulum bearing", 0.06, 0.095, p + s*0.028*X, (0, 90, 0),
                       "frame", bevel=0.009)
                pf.cyl("Axle", 0.024, 0.113, p + s*0.028*X, (0, 90, 0), "steel")
            tube(pf, "Handrail", [(s*0.248, -0.676, 1.238),
                                   (s*0.248, -0.416, 1.317)], 0.022, "steel")
    for k, s in SIDES:
        handle = q.rod("Handle", 0.016, "grip")
        q.grip(k, handle, radius=0.016)
        step = q.steps[k] = q.move(pf.box("Foot platform", (0.146, 0.337, 0.036), mat="grip"))
        pf.box("Heel cup", (0.149, 0.018, 0.08), (0, 0.163, -0.001), mat="frame_mid",
               bevel=0.008, parent=step)
        pf.box("Sole carrier", (0.127, 0.327, 0.032), (0, 0, -0.032),
               mat="frame", bevel=0.01, parent=step)
        if q.vers:
            q.linkages[k] = q.rod("Lower cleat", 0.034, "frame")
            q.levers[k] = q.rod("Grip socket", 0.024, "steel")
            pf.box("Sliding shoe", (0.106, 0.115, 0.139), (-0.042*s, -0.318, -0.034),
                   mat="frame_mid", bevel=0.017, parent=step)
            pf.box("Sliding handle", (0.102, 0.116, 0.141), (-0.1*s, 0.044, 0),
                   mat="frame_mid", bevel=0.017, parent=q.gear.grips[k].target)
        else:
            q.linkages[k] = [q.rod("Pedal crank", 0.024, "frame") for _ in PAIRS]
            for off in PAIRS:
                pf.cyl("Pedal pin", 0.026, 0.136, (s*0.062, off, -0.034),
                       (0, 90, 0), "frame_mid", parent=step)


def place(q, u):
    t = q.t = (q.cycles*u) % 1
    q.trunk((0.017*sin(2*pi*t), 0.042, (1.092 if q.vers else 0.999) + 0.016*cos(4*pi*t)),
            12 if q.vers else 7, head=-4)
    feet = {}
    for k, s in SIDES:
        phase = s*sin(2*pi*t)
        if q.vers:
            y, z = -0.101, 0.382 + 0.167*phase
        else:
            swing = 0.244 * phase
            y = -0.127 + swing
            z = 0.205 + RADIUS - sqrt(RADIUS**2 - swing**2)
        p = Vector((s * 0.161, y, z))
        q.steps[k].location = p - 0.018*Z
        if q.vers:
            line(q.linkages[k], Vector((s*0.119, -0.419, z-0.052)), p-0.052*Z)
        else:
            for off, link in zip(PAIRS, q.linkages[k]):
                line(link, arm_pivot(s, off), p + X*(s*0.112) + Y*off - Z*0.052)
        feet[k] = p + Vector((0, 0.064, 0.068))
    q.feet(feet, {}, 0.071, 0.049)


def arms(q, u):
    phase = sin(2*pi*q.t)
    for k, s in SIDES:
        point = (Vector((s*0.219, -0.463, 1.697 - 0.126*phase*s)) if q.vers else
                 Vector((s*0.248, -0.411, 1.412)))
        if q.vers:
            axis = X
            line(q.levers[k], point - X*s*0.102 + Y*0.051, point - X*s*0.091)
        else:
            axis = unit(0, 0.056, 1)
        q.attach(k, point, axis, unit(0, -1, 0.32),
                 unit(s*0.377, 0.076, -1) if q.vers else unit(s*0.384, 0.646, -1))
        line(q.gear.grips[k].surface, point - axis*0.099, point + axis*0.099)


def metrics(q, p, ids):
    return {k: [list(q.steps[k].matrix_world.translation),
                list(q.gear.grips[k].target.matrix_world.translation)] for k, _ in SIDES}


def install():
    from series_cardio import Stepper
    Stepper.configure = configure
    Stepper.place = place
    Stepper.arms = arms
    Stepper.sample_metrics = metrics
