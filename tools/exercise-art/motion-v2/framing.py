"""Select a fixed review camera for a whole repetition without changing the pose."""

import json
from math import isfinite
from pathlib import Path


def read_camera(manifest, key):
    """Read an external camera plan. Omitted keys keep the template view."""
    if manifest is None:
        return None
    data = json.loads(Path(manifest).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise TypeError("Expected key to camera mapping")
    if key not in data:
        return None
    spec = data[key]
    if not isinstance(spec, dict) or set(spec) != {
        "direction",
        "target",
        "distance",
        "lens",
    }:
        raise ValueError(f"Unknown camera fields for {key}")
    for k in ["direction", "target"]:
        if not isinstance(spec[k], list) or len(spec[k]) != 3:
            raise ValueError(f"Expected three camera coordinates in {k}")
    if not all(
        type(x) in (int, float) and isfinite(x)
        for x in (*spec["direction"], *spec["target"], spec["distance"], spec["lens"])
    ):
        raise ValueError("Expected finite camera parameters")
    if not 0.99 < sum(x * x for x in spec["direction"]) < 1.01:
        raise ValueError("Camera direction must be a unit vector")
    if not (0.1 < spec["distance"] <= 30 and 30 <= spec["lens"] <= 200):
        raise ValueError("Invalid camera distance or focal length")
    return spec


def apply_camera(scene, shot):
    if shot:
        from studio import frame_camera

        frame_camera(
            scene, shot["direction"], shot["target"], shot["distance"], shot["lens"]
        )
