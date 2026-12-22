"""Recompute the radius of the moving assembly and the cable take-up in world space."""
from math import degrees, dist, acos


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pivot(records, low):
    first = records[0]["motion_sample"]
    pivot, hip = first["pivot"], first["hip"]
    initial = dist(hip, pivot)
    require((0 < pivot[2] < 0.35) if low else pivot[2] > 1.2, "Wrong fulcrum height")
    require(initial > 0.9, "Short lever")
    peak = max(r["motion_sample"]["angle"] for r in records)
    require(15 < degrees(peak) < 35, "Incorrect angular excursion")
    stroke, error = [], []
    for row in records:
        name = f"Pivot at frame {row['frame']}"
        s = row["motion_sample"]
        require(dist(s["pivot"], pivot) < 1e-5, name)
        radius = dist(s["hip"], pivot)
        require(abs(radius - initial) < 0.0001 and abs(radius - s["radius"]) < 0.0001, name)
        chord = dist(hip, s["hip"])
        angle = acos(min(1, max(-1, (radius**2 + initial**2 - chord**2) / (2 * radius * initial))))
        error.append(max(abs(angle - s["angle"]), abs(peak * row["travel"] - angle)) * initial)
        stroke.append(hip[2] - s["hip"][2])
        require(error[-1] < 0.001, name)
    require(max(stroke) > 0.3 and abs(stroke[-1]) < 0.0001, "Insufficient squat depth or bad return")
    return {"pivot_mm": round(pivot[2] * 1000), "arc_deg": round(degrees(peak), 2),
            "drop_mm": round(max(stroke) * 1000, 2), "error_mm": round(max(error) * 1000, 5)}


def cable(records, recipe):
    # Measure the free rope segment. Its oblique length matters near the chest.
    first = records[0]["motion_sample"]
    guide = first["guide_mm"]
    zero = dist(first["eye_mm"], guide)
    peak = 0
    errors = []
    for f in records:
        s = f["motion_sample"]
        name = f"Cable end at frame {f['frame']}"
        require(s["carriages"] == 1 and s["pin_inward"] > 0.99999 and abs(s["offset_mm"]) >= 550, name)
        require(s["drive"] == "pulldown" and s["ratio"] == 1 and not f["cable_skin_hits"], name)
        require(dist(s["guide_mm"], guide) < 0.01 and s["lift_mm"] >= 0, name)
        if "span" in recipe:
            require(abs(s["half_span"] - recipe["span"]) < 0.0001, name)
        length = dist(s["eye_mm"], guide)
        shift = s["lift_mm"] - first["lift_mm"]
        errors.append(abs((length - zero) - shift))
        require(errors[-1] < 1 and f["sync_mm"] < 1, name)
        peak = max(peak, shift)
    require(peak > 320 and abs(shift) < 0.01, "Incomplete pull")
    return {"stroke_mm": round(peak, 2), "error_mm": round(max(errors), 5)}


def check(qa, recipe):
    if recipe.get("adapter") or qa["exercise"] in {
        "lyd_0216", "bird-dog", "lyd_0382", "lyd_0371", "lyd_0378"
    }:
        from pose_review import observe
        result = observe(qa, recipe)
        if recipe.get("fix") == "rack":
            result.update(linear(qa, True))
        return result
    if recipe.get("columns"):
        return columns(qa, recipe["columns"])
    fix = recipe.get("fix")
    if fix == "row_pair":
        return dumbbell_rows(qa)
    if fix == "kneel":
        bends = [f["joints"]["knee_L"] for f in qa["frames"]]
        require(75 < min(bends) <= max(bends) < 105, "Working leg lost its knee bend")
        return {"knee_deg": [round(min(bends), 2), round(max(bends), 2)]}
    if fix == "horizontal":
        return horizontal(qa)
    if fix == "roller":
        return roller(qa)
    if fix == "platform":
        return platform(qa)
    if fix == "loaded":
        return loaded(qa, recipe)
    if fix in ("rack", "sled"):
        return linear(qa, fix == "rack")
    if fix == "pendulum":
        return pivot(qa["frames"], qa["exercise"] == "hammer-strength-v-squat")
    if fix == "lat":
        return cable(qa["frames"], recipe)
    if fix == "press_variation":
        from load_path import transmission
        return {"stroke_mm": round(transmission(qa["frames"], qa["params"]["limb_mode"]), 2)}
    return {}

def dumbbell_rows(qa):
    """Measure each neutral grip and elbow independently in evaluated space."""
    start = qa["frames"][0]["motion_sample"]["arms"]
    lengths, peaks = [], []
    for side in ("L", "R"):
        a, b, c, hip = start[side]
        heights = []
        for f in qa["frames"]:
            label = f"Row on {side} at frame {f['frame']}"
            sample = f["motion_sample"]
            sh, elbow, wrist, pelvis = sample["arms"][side]
            axis = sample["handles"][side]
            require(dist(hip, pelvis) < 0.001, label + " drifting pelvis")
            lengths.extend((abs(dist(a, b)-dist(sh, elbow)), abs(dist(b, c)-dist(elbow, wrist))))
            require(max(lengths[-2:]) < 0.001, label + " stretched arm")
            require(abs(axis[0]) < 0.005 and abs(axis[1]) > 0.9 and
                    abs(dist(axis, (0, 0, 0))-1) < 0.001, label + " rotated handle")
            dot = sum((x-y)*z for x, y, z in zip(elbow, wrist, axis)) / dist(elbow, wrist)
            require(abs(dot) < 0.005, label + " wrist no longer square to grip")
            heights.append(elbow[2]-sh[2])
        require(heights[0] < -0.2 and max(heights) > 0.017, side + " incomplete row")
        require(abs(heights[-1]-heights[0]) < 0.001, side + " elbow not returned")
        peaks.append(max(heights))
    return {"elbow_above_mm": round(min(peaks)*1000, 2), "length_error_mm": round(max(lengths)*1000, 5)}


def columns(qa, count):
    """Reconstruct each cable length independently from outlet and shackle positions."""
    expected = {"L", "R"} if count == 2 else {"L"}
    base = {}
    errors = []
    strokes = {k: [] for k in expected}
    for f in qa["frames"]:
        name = f"Cable path at frame {f['frame']}"
        s = f["motion_sample"]
        require(s["carriages"] == count and s["bridges"] == count - 1, name)
        require(set(s["leads"]) == expected and not f["cable_skin_hits"] and f["sync_mm"] < 1, name)
        for k, lead in s["leads"].items():
            length = dist(lead["eye"], lead["exit"])
            start, z0, length0, pin0 = base.setdefault(k, (lead["exit"], lead["lift"], length, lead["pin"]))
            require(lead["ratio"] == 1 / count and dist(lead["exit"], start) < 1e-6, name)
            require(lead["lift"] >= -1e-5 and dist(lead["pin"][:2], pin0[:2]) < 1e-5, name)
            shift = lead["lift"] - z0
            errors.append(1000 * max(abs(shift - (length - length0) / count),
                                     abs(shift - (lead["pin"][2] - pin0[2]))))
            require(errors[-1] < 1, name)
            strokes[k].append(lead["lift"])
    travel = {k: round(1000 * (max(v) - min(v)), 2) for k, v in strokes.items()}
    require(all(value > 1 for value in travel.values()), f"No stack travel {travel}")
    require(all(abs(v[-1] - v[0]) < 1e-5 for v in strokes.values()), "Cable loop mismatch")
    if qa["exercise"] == "cable-standing-low-to-high-wood-chopper":
        for f in qa["frames"]:
            j = f["joints"]
            require(5 < j["elbow_L"] < 35 and abs(j["elbow_L"]-j["elbow_R"]) < 1,
                    f"Unequal chop reach at {f['frame']}")
    if qa["exercise"] == "cable-crossover-rear-delt-fly":
        require(base["L"][0][0] < 0 < base["R"][0][0], "Rear fly requires crossed leads")
    return {"carriages": count, "stroke_mm_by_hand": travel, "error_mm": round(max(errors), 5)}


def linear(qa, rack):
    """Evaluate both bearing paths independently of the motion driver."""
    from math import atan2

    origin = {}
    heights, offsets, shelf = [], [], []
    for f in qa["frames"]:
        name = f"Guide position {f['frame']}"
        s = f["motion_sample"]
        require(f["sync_mm"] < 1, name)
        if rack:
            rails = {k: (a, (a[0], a[1], a[2]+1), p) for k, (a, p) in s["rails"].items()}
            for x, y, z in s.get("shelf", {}).values():
                shelf.append((-y, z))
        else:
            rails = s["guides"]
        require(set(rails) == {"R", "L"}, name)
        travel = []
        for k, (a, b, point) in rails.items():
            n = dist(a, b)
            require(n > 0.52, name)
            u = [(v-w)/n for v, w in zip(b, a)]
            degree = degrees(atan2(abs(u[2]), (u[0]**2 + u[1]**2)**0.5))
            require((degree > 89.99) if rack else 37 <= degree <= 53, name)
            t = sum((v-w)*d for v, w, d in zip(point, a, u))
            offsets.append(dist(point, [v+t*d for v, d in zip(a, u)]))
            a0, b0, t0 = origin.setdefault(k, (a, b, t))
            require(dist(a0, a) < 1e-6 and dist(b0, b) < 1e-6, name)
            if not rack:
                require(0.105 < t < n-0.105, "Slide overran a mechanical stop")
            travel.append(t-t0)
        offsets.append(abs(travel[0]-travel[1]))
        require(max(offsets) < 0.001, name)
        heights.append(travel[0])
    stroke = max(heights)-min(heights)
    require(stroke > 0.025 and abs(heights[-1]) < 1e-5, "Short or open stroke")
    result = {"guide_deg": round(degree, 2), "stroke_mm": round(stroke*1000, 1),
              "error_mm": round(max(offsets)*1000, 5)}
    if qa["exercise"] == "smith-machine-front-squat":
        require(len(shelf) == 2*len(qa["frames"]), "Missing elbow positions")
        result.update(elbow_forward_mm=round(min(v[0] for v in shelf)*1000, 1),
                      elbow_height_mm=round(min(v[1] for v in shelf)*1000, 1))
        require(result["elbow_forward_mm"] > 115 and result["elbow_height_mm"] > -90,
                "Insufficient elbow lift in front rack")
    return result


def loaded(qa, recipe):
    """Check the world motion of each disc, including the idle side of a split lever."""
    if recipe["design"] == "ghd":
        require(all(not f["motion_sample"]["loads"] for f in qa["frames"]), "GHD is unweighted")
        return {"independent": 0}
    records = qa["frames"]
    starts = records[0]["motion_sample"]["loads"]
    travel = {k: [] for k in starts}
    errors = []
    for f in records:
        lm = f["motion_sample"]["loads"]
        require(lm and lm.keys() == starts.keys(), "Changing plate configuration")
        for k, (a, p) in lm.items():
            center, point = starts[k]
            if a is None:
                require(recipe["design"] == "belt", "Missing fulcrum")
                errors.append(dist(p[:2], point[:2]))
            else:
                errors.extend((dist(a, center), abs(dist(point, center) - dist(p, a))))
            travel[k].append(dist(p, point))
        require(f["sync_mm"] < 1 and max(errors) < 0.001, f"Load slipped at {f['frame']}")
    strokes = {k: round(max(path)*1000, 2) for k, path in travel.items()}
    single = qa["params"]["limb_mode"] == "unilateral"
    for k, advance in strokes.items():
        require(travel[k][-1] < 1e-5, "Plate did not return")
        if single and k.startswith("R/"):
            require(advance < 0.1, "Free side moved")
        else:
            require(advance > 2, f"Stationary load {k}")
    arms = set(k.split("/")[0] for k in travel)
    if recipe["design"] in ("press", "high", "row", "dead", "wide", "over_row", "elbow"):
        require(arms == {"L", "R"}, "Missing split lever")
    if len(travel) == 2 and not single:
        a, b = travel.values()
        require(max(abs(x-y) for x, y in zip(a, b)) < 0.001, "Asymmetric load travel")
    return {"independent": len(arms), "stroke_mm": max(strokes.values()),
            "by_load": strokes, "error_mm": round(max(errors)*1000, 5)}


def platform(qa):
    climb = qa["exercise"] == "versaclimber"
    samples = [f["motion_sample"] for f in qa["frames"]]
    stroke = {k: [] for k in ("L", "R")}
    errors = []
    for frame, s in enumerate(samples, 1):
        for k in stroke:
            foot, hand = s[k]
            f0, h0 = samples[0][k]
            if climb:
                offset = foot[2] - f0[2]
                errors += [dist(foot[:2], f0[:2]), dist(hand[:2], h0[:2]),
                           abs((hand[2]-h0[2]) + offset*0.126/0.167)]
            else:
                offset = foot[1] - f0[1]
                errors += [dist(h0, hand), abs(foot[0]-f0[0]),
                           abs(dist((foot[1], foot[2] - 0.034), (-0.127, 0.601))-0.448)]
            stroke[k].append(offset)
        errors.append(abs(stroke["L"][-1]+stroke["R"][-1]))
        require(max(errors) < 0.001, f"Step alignment at {frame}")
    length = max(stroke["L"]) - min(stroke["L"])
    require(length > (0.32 if climb else 0.47), "Insufficient step travel")
    return {"stroke_mm": round(1000*length, 2), "error_mm": round(1000*max(errors), 5)}


def roller(qa):
    from math import sin, cos
    first = qa["frames"][0]["motion_sample"]["center"]
    gaps, shifts = [], []
    inner = qa["exercise"] == "lyd_1007"
    for row in qa["frames"]:
        s = row["motion_sample"]
        x, y, z = s["center"]
        shift = x-first[0] if inner else y-first[1]
        theta = shift/0.081
        expected = [sin(theta),0,cos(theta)] if inner else [0,sin(theta),cos(theta)]
        require(dist(expected, s["stripe"]) < 0.0001, "Wrong rolling direction or slipping roller")
        require(abs(z-0.081) < 1e-5 and dist(s["axis"], [0,1,0] if inner else [1,0,0]) < 1e-5,
                "Roller moved off its axis")
        require(s["hands_mm"] and all(-5 <= v <= 10 for v in s["hands_mm"].values()), "Support hand lost contact")
        require(-5 <= s["roller_gap_mm"] <= 10, "Roller lost contact with target region")
        shifts.append(shift)
        gaps.append(abs(s["roller_gap_mm"]))
    require(max(shifts)-min(shifts) > 0.05 and abs(shifts[-1]) < 1e-6, "Incomplete roll")
    return {"stroke_mm": round((max(shifts)-min(shifts))*1000, 2), "roller_gap_mm": round(max(gaps), 3)}


def horizontal(qa):
    """Check evaluated lift/seat displacement or both ends of the suspended pedals."""
    start = qa["frames"][0]["motion_sample"]
    single = qa["params"]["limb_mode"] == "unilateral"
    movement, lift, error = [], [], []
    for row in qa["frames"]:
        s = row["motion_sample"]
        require(row["sync_mm"] < 1, "Drive drift")
        if single:
            require(dist(s["idle"], start["idle"]) < 1e-5 and dist(s["seat"], start["seat"]) < 1e-5,
                    "Seat or parked footboard moved")
            require(len(s["joints"]) == 2, "Both pivot links are required")
            for (a, pin, shoe), (a0, p0, old) in zip(s["joints"], start["joints"], strict=True):
                error += [dist(a, a0), dist(pin, shoe), abs(dist(a,pin)-dist(a0,p0)),
                          abs(dist(shoe,s["board"])-dist(old,start["board"]))]
            pivot = s["joints"][1][0]
            error.append(abs(dist(s["disc"],pivot)-dist(start["disc"],pivot)))
            movement.append(s["board"][1]-start["board"][1])
            lift.append(start["disc"][2]-s["disc"][2])
        else:
            require(dist(s["board"], start["board"]) < 1e-5 and dist(s["outlet"], start["outlet"]) < 1e-5,
                    "Moving pedal or pulley on a seat-driven press")
            require(len(s["discs"]) == 2, "Missing plate")
            d = s["seat"][1]-start["seat"][1]
            for name in ("eye", "carriage", "seat"):
                error.append(dist(s[name], [start[name][0], start[name][1]+d, start[name][2]]))
            total = dist(s["eye"],s["outlet"])-dist(start["eye"],start["outlet"])
            for p,q in zip(s["discs"],start["discs"],strict=True):
                error.extend([dist(p[:2],q[:2]),abs(p[2]-q[2]-total),abs(p[2]-q[2]-d)])
            movement.append(d)
            lift.append(s["discs"][0][2]-start["discs"][0][2])
        require(max(error) < 0.001, f"Loose coupling in frame {row['frame']}")
    travel, raised = max(movement)-min(movement), max(lift)-min(lift)
    require(travel > 0.025 and raised > 0.02 and abs(movement[-1])+abs(lift[-1]) < 1e-5,
            "Incomplete rep")
    require(all((x-y)*(a-b) >= -1e-7 for x,y,a,b in zip(movement,movement[1:],lift,lift[1:])),
            "Discs fell as the user pressed")
    return dict(stroke_mm=round(travel*1000,2), height_mm=round(raised*1000,2),
                error_mm=round(max(error)*1000,4))
