"""Check one side-facing selector housing and its measured load path."""
from math import dist


def require(ok, message):
    if not ok:
        raise ValueError(message)


def transmission(records, mode):
    maximum = 0
    minimum = float("inf")
    driver = records[0]["motion_sample"]["drive"]
    require((mode == "alternating") == (driver == "differential"), "Wrong load coupling")
    start = records[0]["motion_sample"]
    peaks = {"L": 0, "R": 0}
    for f in records:
        label = f"frame {f['frame']}"
        sample = f["motion_sample"]
        require(sample["carriages"] == 1 and abs(sample["offset_mm"]) >= 550, label)
        require(abs(sample["pin_inward"] - 1.0) < 0.00001, "Pin is not facing the seat at " + label)
        require(abs(sample["offset_mm"] - start["offset_mm"]) < 0.1, "Housing moved at " + label)
        lift = sample["lift_mm"]
        u = f["travel"]
        require(not f["cable_skin_hits"] and f["sync_mm"] < 1, label)
        require(driver == sample["drive"], label)
        if driver == "sector":
            position = sample["angle"] / sample["sweep"]
            require(abs(position - sample["progress"]) < 0.001, label)
            require(abs(position * sample["length_mm"] - lift) < 1, label)
            if u == 0 or u == 1:
                require(abs(position - u) < 0.001, label)
        elif driver in ("counterweight", "slide", "belt"):
            span = dist(sample["eye_mm"], sample["guide_mm"])
            expected = (span - sample["rest_mm"]) * sample["ratio"] + sample["bias_mm"]
            require(abs(expected - lift) < 1 and lift >= 0, label)
            if driver == "counterweight":
                delta = sample["eye_mm"][2] - start["eye_mm"][2]
                require(abs(delta + lift - start["lift_mm"]) < 1, label)
        elif mode == "alternating":
            lengths = sample["lead_mm"]
            require(sample["drive"] == "differential" and set(lengths) == {"L", "R"}, label)
            active, idle = ("L", "R") if u >= 0 else ("R", "L")
            require(abs(lengths[idle]) < 1 and min(lengths.values()) >= -0.01, label)
            require(abs(lift * 2 - sum(lengths.values())) < 1, label)
            if abs(u) > 0.98:
                peaks[active] = max(peaks[active], lift)
        else:
            require(sample["drive"] == "cam" and set(sample["inputs"]) == {"L", "R"}, label)
            for side, position in sample["inputs"].items():
                target = 0 if mode == "unilateral" and side == "R" else u
                require(abs(position - target) < 0.001, label)
            require(abs(lift - u * sample["full_lift_mm"]) < 1, label)
        maximum = max(maximum, lift)
        minimum = min(minimum, lift)
    if mode == "alternating":
        require(min(peaks.values()) > 150 and abs(peaks["L"] - peaks["R"]) < 2, str(peaks))
    threshold = 15 if driver == "slide" else 100 if driver in ("belt", "counterweight") else 150
    require(maximum - minimum > threshold, f"Insufficient travel {maximum - minimum:.2f} mm")
    require(abs(records[-1]["motion_sample"]["lift_mm"] - start["lift_mm"]) < 0.01, "Stack not home")
    if driver in ("sector", "cam", "differential"):
        require(abs(start["lift_mm"]) < 0.01, "Unexpected preload")
    return maximum - minimum
