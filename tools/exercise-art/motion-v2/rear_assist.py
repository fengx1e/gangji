"""A second Body V3 actor bears down on both Achilles tendons, without load coloring."""

from math import sqrt
from types import SimpleNamespace

import bpy
import numpy as np
from batch_templates import bent_leg, unit
from freebody import FreeBody, flat_frame, rot, spread_hand
from mathutils import Vector
from qa_check import Patch, geometry, machine_distances, segmentation
from rear_frame import Station, Y, Z
from rigging import SIDES, bone_limits
from static_pose import BodyPoser
from studio import material, update


def triangles(mesh):
    tri = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", tri.ravel())
    return tri


def region(p, tri):
    ids, local = np.unique(tri, return_inverse=True)
    return Patch(p, (ids, local.reshape((-1, 3))))


class Spotter:
    set_hips = Station.set_hips
    skin = Station.skin
    palm = FreeBody.palm
    joint = FreeBody.joint

    def __init__(self, t):
        collection = bpy.context.scene.collection
        self.rig = t.rig.copy()
        self.rig.data = t.rig.data.copy()
        self.rig.name = "Assist rig"
        collection.objects.link(self.rig)
        self.body = t.body.copy()
        self.body.data = t.body.data.copy()
        self.body.name = "Ankle support partner"
        collection.objects.link(self.body)
        if self.body.parent is not None:
            self.body.parent = self.rig
        self.body.modifiers["Armature"].object = self.rig
        sub = self.body.modifiers["Subdivision"]
        sub.levels = sub.render_levels
        self.p = BodyPoser(self.rig)
        self.p.reset_pose()
        material(self.body, SimpleNamespace(key="Partner", weights={}, params={}))
        for node in self.body.data.materials[0].node_tree.nodes:
            if (
                node.type == "RGB"
                and abs(node.outputs[0].default_value[0] - 0.44) < 0.001
            ):
                node.outputs[0].default_value = (0.293, 0.348, 0.391, 1)
        for side, s in SIDES:
            spread_hand(self.p, side, s)
        self.knee = Vector((0, 0.858, 0.05))
        self.z = 0.046
        self.lower()
        points = self.skin("leg.L")
        self.knee.z += 0.001 - float(
            points[abs(points[:, 1] - self.knee.y) < 0.07, 2].min()
        )
        self.z += 0.001 - float(self.skin("foot.L")[:, 2].min())
        self.lower()
        for side, s in SIDES:
            frame = rot(-19) @ flat_frame(s, 0)
            a = t.ankles[side]
            shin = t.skin("leg." + side)
            height = float(shin[abs(shin[:, 1] - 0.32) < 0.006, 2].max()) + 0.0228
            self.palm(
                side,
                Vector((a.x + s * 0.025, a.y - 0.085, height)),
                unit(0.87 * s, 1, 0.14),
                frame @ -Y,
                frame @ -Z,
            )
        bone_limits(self.p, True)
        update()

    def lower(self):
        self.set_hips(self.knee + rot(-29) @ Z * self.p.upper_leg_len, 72)
        self.p.set_spine(head_pitch_deg=21)
        for side, s in SIDES:
            hip = self.joint("upperleg01", side)
            a = Vector(
                (
                    hip.x,
                    self.knee.y
                    + sqrt(self.p.lower_leg_len**2 - (self.z - self.knee.z) ** 2),
                    self.z,
                )
            )
            bent_leg(self.p, side, a, rot(-29) @ -Z, 178, 0.026)
        update()

    def prepare(self, primary, solids):
        """Keep the stationary actor's BVH. Never exempt its skin from object QA."""
        self.source_tri = triangles(primary)
        m, p = geometry(self.body)
        ids, areas = segmentation(self.body, m)
        tri = triangles(m)
        self.full = region(p, tri)
        # The two rigs share topology but do not share vertices.
        self.full.ids = -1 - self.full.ids
        self.min_y = p[:, 1].min()
        self.hands = {}
        self.depth = {"helper / floor": float(max(0, -p[:, 2].min()) * 1000)}
        self.depth.update(
            {"partner " + k: v for k, v in machine_distances(p, solids).items()}
        )
        self.depth["helper palms"] = (
            Patch(p, areas["hand.L"]).overlap(Patch(p, areas["hand.R"])) * 1000
        )
        self.contact = {}
        for side, _ in SIDES:
            self.hands[side] = p[ids["hand." + side]]
            leg = p[ids["leg." + side]]
            self.contact["helper knee." + side] = (
                abs(float(leg[abs(leg[:, 1] - self.knee.y) < 0.085, 2].min())) * 1000
            )
            self.contact["helper instep." + side] = (
                abs(float(p[ids["foot." + side], 2].min())) * 1000
            )
            sh = self.joint("lowerarm01", side)
            self.contact["forearm length.helper." + side] = (
                abs((self.joint("wrist", side) - sh).length - self.p.lower_arm_len)
                * 1000
            )
            idx = np.zeros(len(p), bool)
            idx[ids["leg." + side]] = True
            thigh = region(p, tri[np.sum(idx[tri], axis=1) >= 2])
            for key in ("hand.", "fore.", "upper."):
                self.depth["helper thigh / " + key + side] = (
                    thigh.overlap(Patch(p, areas[key + side])) * 1000
                )

    def test(self, p, patches, pen, contact):
        pen.update(self.depth)
        contact.update(self.contact)
        tri = self.source_tri
        nearby = tri[(p[:, 1] >= self.min_y - 0.01)[tri].any(axis=1)]
        pen["two actors"] = self.full.overlap(region(p, nearby)) * 1000
        for side, _ in SIDES:
            hand = self.hands[side]
            ankle = patches["leg." + side].bvh
            contact["partner hold." + side] = (
                min(ankle.find_nearest(x)[3] for x in hand[hand[:, 1] > 0.3]) * 1000
            )
