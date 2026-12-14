"""Read and validate the handoff in place. No exercise records live here."""

import json
import re
from dataclasses import dataclass
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def stem(key):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", key):
        raise ValueError(f"Expected an App catalog key, got {key!r}")
    return key


@dataclass
class Exercise:
    key: str
    name: str
    motion: str
    scene: str
    asset_group: str
    params: dict
    weights: dict
    unilateral: bool
    steps: list
    defaults: dict
    unused_null: tuple

    def setting(self, key, staging):
        """Use a declared fallback only for a setting this rig actually consumes."""
        value = self.params.get(key)
        if value is None:
            self.defaults[key] = {"value": staging, "source": "scene/template staging"}
            return staging
        return value


class Handoff:
    def __init__(self, root):
        self.root = Path(root).resolve() / "private"
        self.entries = read(self.root / "blender/exercise-params.json")
        self.templates = read(self.root / "blender/templates.json")
        master = read(self.root / "master-table.json")["exercises"]
        self.master = {row["key"]: row for row in master}
        if len(self.master) != len(master):
            raise ValueError("Duplicate master keys")
        self.instructions = read(self.root / "instructions-zh.json")["exercises"]
        self.muscles = read(self.root / "muscle-regions-v2.json")["exercises"]
        self.asset_groups = self.load_asset_groups()

    def load_asset_groups(self):
        text = (self.root / "blender/scene-assets.md").read_text(encoding="utf-8-sig")
        group_ids = dict(
            re.findall(r"^\| \d+ \| (.*?) · `([a-z_]+)` \|", text, re.MULTILINE)
        )
        groups = {}
        for section in text.split("\n### ")[1:]:
            title, _, table = section.partition("\n")
            for scene in re.findall(r"^\| (.*?) \| \d+ \| \d+ \|", table, re.MULTILINE):
                if scene in groups:
                    raise ValueError(f"Duplicate scene assembly: {scene}")
                groups[scene] = group_ids[title]
        if not groups:
            raise ValueError("Scene asset table is empty")
        return groups

    def batch(self, number):
        text = (self.root / "blender/production-batches.md").read_text(
            encoding="utf-8-sig"
        )
        for header in re.finditer(r"^## (\d+) ·[^\r\n]+", text, re.MULTILINE):
            if int(header[1]) != number:
                continue
            section = text[header.end() :].split("\n## ", 1)[0]
            keys = re.findall(r"^\| [^|]+ \| `([^`]+)` \|", section, re.MULTILINE)
            if not keys or len(set(keys)) != len(keys):
                raise ValueError(f"Empty or duplicate membership for batch {number}")
            if len({stem(k) for k in keys}) != len(keys):
                raise ValueError(f"Filename collision in batch {number}")
            return keys
        raise ValueError(f"Unknown batch {number}")

    def exercise(self, key):
        stem(key)
        item = self.entries[key]
        row = self.master[key]
        steps = self.instructions[key]
        weights = self.muscles[key]
        for field in ("motion", "scene"):
            if item[field] != row[field] or item[field] != steps[field]:
                raise ValueError(f"Stale {field} for {key}; rebuild the handoff")
        if row["name"] != steps["name"] or row["unilateral"] != steps["unilateral"]:
            raise ValueError(f"Stale instruction metadata for {key}")
        schema = self.templates[item["motion"]]
        params, defaults = dict(item["params"]), {}
        for field, definition in schema.items():
            if field not in params and not definition.get("required"):
                continue
            if params.get(field) is None:
                params[field] = definition["default"]
                defaults[field] = {"value": params[field], "source": "templates.json"}
        unknown = params.keys() - schema.keys()
        if unknown:
            raise ValueError(f"Unknown fields for {key}: {unknown}")
        for field, value in params.items():
            spec = schema[field]
            if value is None:
                continue
            t = spec["type"]
            valid = (
                t == "enum"
                and value in spec["values"]
                or t == "enum_array"
                and isinstance(value, list)
                and all(v in spec["values"] for v in value)
                or t == "number"
                and type(value) in (int, float)
                and spec["min"] <= value <= spec["max"]
            )
            if not valid:
                raise ValueError(f"Invalid {key}.{field}: {value!r}")
        muscle_map = weights["mf"]
        # Some reviewed cardio entries deliberately have no highlighted regions.
        if not isinstance(muscle_map, dict) or any(
            type(v) not in (int, float) or not 0 <= v <= 1 for v in muscle_map.values()
        ):
            raise ValueError(f"Invalid muscle weights for {key}")
        return Exercise(
            key,
            row["name"],
            item["motion"],
            item["scene"],
            self.asset_groups[item["scene"]],
            params,
            muscle_map,
            bool(weights.get("unilateral", row["unilateral"])),
            steps["steps"],
            defaults,
            tuple(k for k, v in params.items() if v is None),
        )
