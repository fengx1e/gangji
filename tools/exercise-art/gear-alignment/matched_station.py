"""Direct rocker loads and measured cable carriages for optional gym variants."""
from mathutils import Vector


def capture(machine):
    samples = {}
    for key, r in getattr(machine, "levers", {}).items():
        for mesh, local in r.marks:
            if mesh.name.startswith("Bumper"):
                samples[key + "/" + mesh.name] = {"kind": "plate", "pivot": list(r.anchor), "load": list(mesh.matrix_world.translation),
                                "expected": list(r.root.matrix_world @ local), "mesh": mesh.name}
    for key, run in machine.runs.items():
        if key in samples:
            raise ValueError("Two different loads on one arm")
        plate = getattr(run, "bumper", None)
        mesh = plate if plate is not None else run.stack
        samples[key] = {"kind": "plate" if plate is not None else "pin", "load": list(mesh.matrix_world.translation),
                        "mesh": mesh.name, "eye": list(run.eye.matrix_world.translation), "guide": list(run.anchor),
                        "error_mm": run.error()}
    if not samples:
        raise ValueError("No moving weights")
    return samples


def install(ex, mode):
    import lever_frame
    import lower_station
    import pulley_body
    import rear_frame

    module, attr = {
        "lever_station": (lever_frame, "machine_template"),
        "lower_lever": (lower_station, "lower_template"),
        "posterior_support": (rear_frame, "posterior_template"),
        "cables": (pulley_body, "cable_constructor"),
    }[ex.asset_group]
    base = getattr(module, attr)(ex)

    class Matched(base):
        def sample_metrics(self, points, ids):
            sample = getattr(super(), "sample_metrics", None)
            metrics = sample(points, ids) if sample else {}
            return {**metrics, "gear": capture(self)}

    if mode == "alternate":
        from paired_drives import alternating
        cls = alternating(capture)
    elif mode == "fly":
        from paired_drives import plate_fly
        cls = plate_fly(Matched)
    elif mode == "tbar":
        from cable_rig import Run
        from loaded import supported

        class Supported(Matched):
            def rocker(self, key, *args, **kwargs):
                lever = super().rocker(key, *args, **kwargs)

                def outlet(tip, sign, radius):
                    # The original two plate horns share this central tip. Use
                    # one clevis and one moving eye underneath the same lever.
                    if key in self.runs:
                        return
                    end = tip - Vector((0, 0, 0.052))
                    eye = self.pf.empty("Cable clevis", end, parent=lever.root)
                    self.pf.sphere("Pivot ball", 0.027, end, parent=lever.root)
                    self.link(lever, tip, end, 0.021, "steel")
                    lever.track(eye)
                    self.runs[key] = Run(self.pf, (0, -0.746, 0.158), (0, -1, 0),
                                         "Selector." + key, eye, 1.762)
                lever.plate = outlet
                return lever

            def construct(self):
                super().construct()
                supported(self)
                self.pf.box("Low return", (0.098, 0.912, 0.079), (0, -0.578, 0.041), mat="frame_mid")
        cls = Supported
    elif mode in ("trunk", "back_plate", "back_pin"):
        class Trunk(Matched):
            def effort(self, key, s, plate, eye, outlet, away, rad=None, tower=None, origin=(0, 0, 0)):
                r = self.levers[key]
                # The torso roller already follows the user's arc. A horn on
                # the opposite arm must gain height when that muscle works.
                joint = Vector(origin)
                axle = joint + Vector((-0.16, 0, 0))
                end = axle + Vector((0, 0.267 if self.front else -0.342, -0.247 if self.front else -0.096))
                self.link(r, joint, axle, 0.035, "steel")
                self.link(r, axle, end, 0.041, "frame_mid")
                r.plate(end, s, 0.178)
                self.pf.cyl("Rocker cap", 0.052, 0.083, axle, (0, 90, 0),
                            "frame_mid", parent=r.root)
        if mode == "trunk":
            cls = Trunk
        else:
            from single import station
            from math import atan2, degrees

            class Extension(Trunk if mode == "back_plate" else station(ex)):
                def place(self, u):
                    # In the original Roller, positive pitch moves the chest
                    # forward. The working stroke of a back extension is the
                    # return to upright. Retain the original hip landmark.
                    if not hasattr(self, "initial"):
                        super().place(0.0)
                    super().place(1.0 - u)

                def cushion(self):
                    # A soft fixed cushion has to accommodate pelvic rotation.
                    # Fit at both endpoints and the middle of the motion.
                    from variants import patch
                    bottoms = []
                    for u in (0.0, 0.5, 1.0):
                        self.place(u)
                        bottoms.append(float(patch(self, "trunk")[:, 2].min()))
                    self.place(0.0)
                    self.seat_at((0, -0.018, (min(bottoms) + max(bottoms)) / 2), (0.344, 0.332))

                def sample_metrics(self, p, ids):
                    result = super().sample_metrics(p, ids)
                    shoulder = self.joint("upperarm01", "L")
                    delta = shoulder - self.joint("upperleg01", "L")
                    result["torso_pitch"] = degrees(atan2(-delta.y, delta.z))
                    result["roller"] = list(self.chest_pad.matrix_world.translation)
                    return result
            cls = Extension
    elif mode == "hips":
        class Pair(Matched):
            def drive(self, pivot, sweep, arm=0.241, **kwargs):
                # A pivoting carriage behind the seat, not a plate attached
                # directly to either vertical-axis leg.
                r = self.rocker("central", (0, pivot[1]+0.062, pivot[2]), sweep)
                p = r.anchor
                self.hub(p)
                self.pf.place_frame_bar("Input shaft", pivot, p, 0.027, "frame_mid")
                self.pf.box("Pivot stand", (0.088, 0.075, p.z), (p.x, p.y, p.z/2))
                self.pf.box("Rear stabilizer", (0.88, 0.094, 0.058), (0, p.y, 0.031))
                for side in (-1, 1):
                    # The rear feet extend beneath the weights. The horn
                    # travels above the feet, outboard of the upright.
                    self.pf.box("Rear skid", (0.072, 0.535, 0.057), (side*0.285, p.y+0.209, 0.03))
                    self.pf.box("Bearing", (0.079, 0.095, p.z), (side*0.263, p.y, p.z/2))
                    self.pf.cyl("Pivot cap", 0.052, 0.091, (side*0.277, p.y, p.z),
                                (0, 90, 0), "steel")
                    axle = (side * 0.347, 0, 0)
                    tip = (side * 0.347, 0.423, -0.085)
                    self.link(r, axle, tip, 0.036)
                    self.link(r, (0, 0, 0), axle, 0.026, "steel")
                    r.plate(tip, side, 0.176)
                self.link(r, (-0.347, 0.423, -0.085), (0.347, 0.423, -0.085), 0.032, "frame_mid")
                return r
        cls = Pair
    elif mode == "direct":
        cls = Matched
    else:
        raise ValueError(mode)
    setattr(module, attr, lambda _: cls)
