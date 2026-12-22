"""One-off, local backup converter. Use a reviewed mapping supplied outside the app."""
import copy
import json
import re
from pathlib import Path
import sys
import uuid

# Backups exported before the project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde) carry this
# format. They are read and written back in the new format; this is the only place the script spells the old name.
LEGACY_FORMAT = "gangji-backup"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def convert(original, mapping, catalog):
    if original.get("format") not in ("laiyingde-backup", LEGACY_FORMAT) or original.get("version") not in (1, 2):
        raise ValueError("Unsupported backup")
    out = copy.deepcopy(original)
    out["format"] = "laiyingde-backup"
    current = {x["k"]: x["n"] for x in catalog["exercises"]}
    if any(not re.fullmatch(r"lyd_[0-9]{4,}", k) for k in current):
        raise ValueError("A standalone target catalog is required")
    personal = out.setdefault("personal", {})
    custom = personal.get("customExercises", []) + copy.deepcopy(mapping.get("custom", []))
    ids = mapping.get("ids", {})
    converted = {}
    seen = set()
    by_id = {}

    for entry in custom:
        old = entry["k"]
        if old in seen:
            raise ValueError("Repeated custom ID " + old)
        seen.add(old)
        if old in ids and ids[old] in current:
            # A reviewed mapping can retire a personal duplicate of a built-in.
            continue
        if re.fullmatch(r"cx_[0-9a-f]{8}", old):
            # Stable across repeated conversions, even if the exercise was renamed.
            new = "lyd_c_" + uuid.uuid5(uuid.NAMESPACE_URL, "urn:laiyingde:exercise:" + old).hex
        elif re.fullmatch(r"cx_[0-9a-f]{32}", old):
            new = "lyd_c_" + old[3:]
        else:
            new = old
        if not re.fullmatch(r"lyd_c_[0-9a-f]{32}", new) or new in by_id:
            raise ValueError("Invalid or colliding custom ID " + old)
        converted[old] = new
        entry["k"] = new
        by_id[new] = entry
    personal["customExercises"] = list(by_id.values())

    def lookup(raw):
        key = ids.get(raw, raw)
        key = converted.get(key, key)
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
    if len(personal["customExercises"]) > 300:
        raise ValueError("Custom library full")
    out["version"] = 2
    out.setdefault("app", {})["exerciseIds"] = 2
    return out


if __name__ == "__main__":
    source, dest, mapping, catalog = map(Path, sys.argv[1:])
    result = convert(read(source), read(mapping), read(catalog))
    with dest.open("x", encoding="utf8") as f:
        json.dump(result, f, ensure_ascii=False, separators=(",", ":"))
    if read(dest) != result:
        raise ValueError("Verification failed")
