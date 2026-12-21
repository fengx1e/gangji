"""One-off, local backup converter. Use a reviewed mapping supplied outside the app."""
import copy
import json
import re
from pathlib import Path
import sys


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def convert(original, mapping, catalog):
    if original.get("format") != "gangji-backup" or original.get("version") not in (1, 2):
        raise ValueError("Unsupported backup")
    out = copy.deepcopy(original)
    current = {x["k"]: x["n"] for x in catalog["exercises"]}
    if any(not re.fullmatch(r"lyd_[0-9]{4,}", k) for k in current):
        raise ValueError("A standalone target catalog is required")
    custom = out.setdefault("personal", {}).setdefault("customExercises", [])
    by_id = {x["k"]: x for x in custom}
    if len(by_id) != len(custom) or any(not re.fullmatch(r"cx_[0-9a-f]{8}(?:[0-9a-f]{24})?", k) for k in by_id):
        raise ValueError("Invalid custom IDs")
    for x in mapping.get("custom", []):
        if not re.fullmatch(r"cx_[0-9a-f]{32}", x["k"]) or x["k"] in by_id:
            raise ValueError("Invalid or reused custom ID")
        custom.append(x)
        by_id[x["k"]] = x
    ids = mapping["ids"]

    def lookup(raw):
        key = ids.get(raw, raw)
        if key not in current and key not in by_id:
            raise ValueError("Unreviewed exercise " + raw)
        return key

    def remap_map(d):
        if not isinstance(d, dict):
            return
        result = {}
        for old, value in d.items():
            key = lookup(old)
            if key in result and result[key] != value:
                raise ValueError("Conflicting metadata for " + key)
            result[key] = value
        d.clear()
        d.update(result)

    def moves(w):
        return w["moves"] + w.get("kept", [])

    for section in ("history", "templates"):
        for w in out.get(section, []):
            for m in moves(w):
                m["key"] = lookup(m["key"])
                m["name"] = current[m["key"]] if m["key"] in current else by_id[m["key"]]["n"]
                if m.get("alternate"):
                    m["alternate"] = lookup(m["alternate"])
            remap_map(w.get("notes"))
    personal = out["personal"]
    for name in ("notes", "exercisePrefs"):
        remap_map(personal.get(name))
    for name in ("tools", "trainingSettings"):
        settings = personal.get(name, {})
        for k in ("favorites", "excluded"):
            if k in settings:
                settings[k] = list(dict.fromkeys(lookup(x) for x in settings[k]))
        for k in ("units", "muscles"):
            remap_map(settings.get(k))
        for k, v in settings.items():
            if k.startswith("rack_") and isinstance(v, dict):
                remap_map(v.get("machines"))
    personal["customExercises"] = [x for x in custom if lookup(x["k"]) == x["k"]]
    if len(personal["customExercises"]) > 300:
        raise ValueError("Custom library full")
    out["version"] = 2
    out.setdefault("app", {})["exerciseIds"] = 1
    return out


if __name__ == "__main__":
    source, dest, mapping, catalog = map(Path, sys.argv[1:])
    result = convert(read(source), read(mapping), read(catalog))
    with dest.open("x", encoding="utf8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    if read(dest) != result:
        raise ValueError("Verification failed")
