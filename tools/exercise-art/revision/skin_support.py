"""Additional surface checks for contacts absent from the generic IK template."""

import bpy
import numpy as np
from qa_check import signed
from rigging import SIDES


def install(action):
    from series_mobility import Balance, Upper, Hip
    from series_flow import Ground

    cls = {
        "wall": Upper,
        "angel": Upper,
        "tricep": Upper,
        "test": Balance,
        "touch": Balance,
        "hug": Hip,
        "child": Hip,
    }.get(action, Ground)
    original = getattr(cls, "measure", None)
    if action in ("camel", "baby", "bow", "hug"):
        cls.skin_patches = tuple(f"{name}.{s}" for s in ("L", "R") for name in ("leg", "foot"))

    def measure(self, u, xyz, ids, patches, pen, contact):
        if original:
            original(self, u, xyz, ids, patches, pen, contact)

        def touching(a, b, label, required):
            left, right = patches[a], patches[b]
            lo, hi = right.xyz.min(axis=0) - 0.035, right.xyz.max(axis=0) + 0.035
            # The BVH overlap test uses the entire surface. Use sampled vertices
            # only for the contact upper bound, never for the collision depth.
            overlap = left.overlap(right)
            pen[label] = 1000 * overlap
            if not required:
                return 0.0
            points = left.xyz[::13]
            local = points[((points >= lo) & (points <= hi)).all(axis=1)]
            if not len(local):
                local = points
            return 1000 * min(right.bvh.find_nearest(v)[3] for v in local)

        def wall(region):
            panel = (
                "Opposite wall" if region == "hand.R" and "Opposite wall" in bpy.data.objects else "Wall"
            )
            return 1000 * abs(float(signed(xyz[ids[region]], bpy.data.objects[panel]).min()))

        for k, s in SIDES:
            hand = "hand." + k
            if action == "wall" and u * s >= 0.996:
                contact["wall palm." + k] = wall(hand)
            elif action == "angel":
                for label in ("trunk", "head", "fore." + k, "upper." + k, hand):
                    contact["panel." + label] = wall(label)
            elif action == "hug":
                gap = touching(hand, "leg." + k, "grasp / shin." + k, u >= 0.995)
                if u >= 0.995:
                    contact["hand / shin." + k] = gap
            elif action == "child":
                for patch in (hand, "leg." + k, "foot." + k):
                    contact["mat." + patch] = abs(float(signed(xyz[ids[patch]], self.pad).min())) * 1000
                if u >= 0.995:
                    contact["mat.head"] = abs(float(signed(xyz[ids["head"]], self.pad).min())) * 1000
            elif action == "tricep" and u * s < -0.08:
                working = "R" if k == "L" else "L"
                hold = abs(u) >= 0.995
                gaps = [
                    touching(hand, n + "." + working, "brace." + n + "." + k, hold)
                    for n in ("upper", "fore")
                ]
                if hold:
                    contact["helper / elbow." + k] = min(gaps)
            elif action == "touch" and k == "L":
                contact["support foot"] = 1000 * abs(float(xyz[ids["foot.R"], 2].min()))
                phase = (u * 3) % 1
                if abs(phase - 0.5) < 0.037:
                    direction = int(u * 3)
                    contact["mark " + str(direction)] = 1000 * abs(
                        float(signed(xyz[ids["foot.L"]], self.targets[direction]).min())
                    )
            elif action == "test":
                contact["hand wall." + k] = wall(hand)
                if k == "L" and (0.211 <= u <= 0.273 or 0.716 <= u <= 0.778):
                    contact["knee wall"] = wall("leg.L")
            elif action == "stand":
                elbow = np.vstack([xyz[ids[n + "." + k]] for n in ("upper", "fore")])
                contact["elbow support." + k] = 1000 * abs(float(signed(elbow, self.pad).min()))
                if u >= 0.995:
                    contact["back brace." + k] = touching(hand, "trunk", "back support." + k, True)
            elif action in ("bow", "baby", "camel"):
                hold = u >= 0.995 or action == "bow"
                gaps = [touching(hand, n + "." + k, "hand / " + n + "." + k, hold) for n in ("foot", "leg")]
                if hold:
                    contact["hand / ankle." + k] = min(gaps) if action == "bow" else gaps[0]
                if action == "camel":
                    for n in ("leg", "foot"):
                        contact["floor " + n + "." + k] = abs(float(xyz[ids[n + "." + k], 2].min())) * 1000
                    if u <= 0.001:
                        contact["hand / waist." + k] = touching(hand, "trunk", "hand at waist." + k, True)

    cls.measure = measure
