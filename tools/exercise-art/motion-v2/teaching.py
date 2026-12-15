"""Make optional, real-time teaching cuts from verified 30 fps exercise loops.

The app always receives 90 frames. A longer teaching clip repeats frames from
that exact render. No optical flow or interpolation is allowed at contacts.
"""

import itertools
import re
from dataclasses import dataclass

FPS = 30
SECONDS = re.compile(r"(\d+(?:\.\d+)?)(?:\s*[~～–—至-]\s*(\d+(?:\.\d+)?))?\s*秒")


@dataclass(frozen=True)
class Cue:
    hold: bool
    minimum: int
    maximum: int


def prescriptions(steps):
    """A pause followed by a slow return may share the same clause."""
    for step in steps:
        for clause in re.split("[。；，]", step):
            offset = 0
            for match in SECONDS.finditer(clause):
                context = clause[offset : match.start()].strip()
                offset = match.end()
                lo, hi = match.groups()
                minimum = round(float(lo) * FPS)
                maximum = round(float(hi or lo) * FPS)
                if minimum < 1 or maximum < minimum:
                    raise ValueError("Invalid timing range")
                if context.endswith(("用", "耗时", "历时")):
                    hold = False
                elif any(
                    x in context for x in ("停", "保持", "定格", "稳住", "静止", "通常")
                ):
                    hold = True
                else:
                    raise ValueError(f"Unclassified timing cue: {match.group()}")
                yield Cue(hold, minimum, maximum)


def plateaus(values):
    """Inclusive 1-based bounds for every stationary group."""
    start = 1
    for value, group in itertools.groupby(round(x, 5) for x in values):
        count = sum(1 for _ in group)
        if count > 1:
            yield start, start + count - 1, value
        start += count


def hold_spans(report):
    """Match the demonstrated hold, including holds on both sides of a rep."""
    rows, params = report["frames"], report["params"]
    if report["motion"] == "卷腹" and params.get("upper_variant") == "cross_body":
        # The control drives both side changes and the raised shoulder.
        # Freeze the actual apex, avoiding any hand switch while held.
        return [(13, 13), (57, 57)]
    groups = [
        (a, b) for a, b, z in plateaus(row["travel"] for row in rows) if abs(z) > 0.001
    ]
    if params.get("upper_variant") == "commando":
        if len(groups) != 2:
            raise ValueError("Expected two pull-up holds")
        return groups
    if not groups:
        # For landing circuits the control stays monotonic. The stationary
        # bent leg marks ground contact even when the hands keep moving.
        groups = [
            (a, b)
            for a, b, knee in plateaus(row["joints"]["knee_R"] for row in rows)
            if knee > 45
        ]
    if not groups:
        raise ValueError("No measured hold in the checked poses")
    return [max(groups, key=lambda ab: ab[1] - ab[0])]


def motion_span(report):
    """Frames used by the prescribed motion, excluding the stationary frames."""
    rows, params = report["frames"], report["params"]
    motion = report["motion"]
    if motion == "弯举" and params.get("grip") == "rotating":
        # Complete pronation before the eccentric, and supinate only after it.
        return (48, 76)
    if motion == "弯举" and "leg_drive" in params.get("modifiers", []):
        return (45, 87)
    if motion == "引体向上" and params.get("cycle") == "eccentric":
        return (1, 59)
    ((first, last),) = hold_spans(report)
    # Some bench templates start with the weight on the chest. The actual
    # elbow angles tell us which half is the descent independently of gear.
    lowering = (
        motion == "深蹲"
        or (motion == "腕部屈伸" and params.get("cycle") == "eccentric")
        or (
            motion in ("卧姿推举", "三头伸展", "仰卧上拉")
            and rows[0]["joints"]["elbow_L"] < rows[first - 1]["joints"]["elbow_L"]
        )
    )
    if lowering:
        return (1, first - 1)
    finish = next(
        (row["frame"] for row in rows[last:] if abs(row["travel"]) < 1e-6), None
    )
    if finish is None:
        raise ValueError("Incomplete return in timed loop")
    return (last + 1, finish)


def phase_lengths(report, timeline):
    """Retain the four timing counts per side for the local review sheets."""
    motion, params = report["motion"], report["params"]
    stops = []
    if motion == "弯举" and params.get("grip") == "rotating":
        stops = [(30, 47, 76, 90)]
    elif motion == "弯举" and "leg_drive" in params.get("modifiers", []):
        stops = [(37, 44, 87, 90)]
    elif motion == "引体向上" and params.get("cycle") == "eccentric":
        stops = [(59, 66, 86, 90)]
    else:
        rows = report["frames"]
        spans = hold_spans(report)
        for (first, last), end in zip(
            spans, [45, 90] if len(spans) == 2 else [90], strict=True
        ):
            finish = next(
                (r["frame"] for r in rows[last:end] if abs(r["travel"]) < 1e-6), end
            )
            stops.append((first - 1, last, finish, end))
    cycles = []
    start = 0
    for cycle in stops:
        counts = []
        for end in cycle:
            counts.append(sum(start < f <= end for f in timeline))
            start = end
        cycles.append(counts)
    return cycles


def plan(report, steps):
    """Describe cues, measured intervals and an ordered, gapless source cut."""
    if len(report["frames"]) != 90 or not report["passed"]:
        raise ValueError("Expected a verified 90 frame loop")
    segments = []
    for cue in prescriptions(steps):
        spans = hold_spans(report) if cue.hold else [motion_span(report)]
        for a, b in spans:
            measured = b - a + 1
            # A sampled hold can include a boundary frame on either side.
            if not 1 <= a <= b <= 90 or measured > cue.maximum + 2:
                raise ValueError(f"Unexpected source interval {a}..{b} for {cue}")
            count = (
                measured
                if measured >= cue.minimum
                else (cue.minimum + cue.maximum) // 2
            )
            segments.append(
                {
                    "kind": "hold" if cue.hold else "move",
                    "source": [a, b],
                    "requested": [cue.minimum, cue.maximum],
                    "frames": count,
                }
            )
    segments.sort(key=lambda item: item["source"])
    result = []
    start = 1
    for item in segments:
        first, last = item["source"]
        if first < start:
            raise ValueError("Overlapping teaching cues")
        result.extend(range(start, first))
        length = last - first + 1
        count = item["frames"]
        item["output"] = [len(result) + 1, len(result) + count]
        result.extend(first + i * length // count for i in range(count))
        start = last + 1
    result.extend(range(start, 91))
    if sorted(set(result)) != list(range(1, 91)) or any(
        b - a not in (0, 1) for a, b in itertools.pairwise(result)
    ):
        raise ValueError("Missing or unordered source frames")
    cycles = phase_lengths(report, result) if segments else []
    return {
        "fps": FPS,
        "source_frames": result,
        "segments": segments,
        "phase_frames": cycles[0] if cycles else [],
        "cycles": cycles,
    }
