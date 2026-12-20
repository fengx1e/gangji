"""Validate the paired clips against the app, then freeze a separate offline snapshot."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "side-stack"))
from gear_checks import require
from directions import direction

RESISTANCE = {"pin": "cable_stack", "plate": "plate_loaded"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def within(base, relative):
    path = (base / relative).resolve(strict=True)
    require(not Path(relative).is_absolute() and path.is_relative_to(base), f"Bad source {relative}")
    return path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_webp(data, label):
    """Read RIFF chunks. A search for the string ANMF alone also accepts truncated files."""
    def integer(pos, size):
        return int.from_bytes(data[pos:pos + size], "little")

    require(data[:4] == b"RIFF" and data[8:12] == b"WEBP" and integer(4, 4) + 8 == len(data), label)
    i, frames, duration, animation = 12, 0, 0, False
    canvas = None
    while i < len(data):
        name = data[i:i+4]
        size = integer(i+4, 4)
        start = i + 8
        require(start + size <= len(data), label)
        if name == b"VP8X":
            require(size == 10 and data[start] & 2 and not canvas, label)
            canvas = (integer(start+4, 3)+1, integer(start+7, 3)+1)
        if name == b"ANIM":
            require(size == 6 and not animation and integer(start+4, 2) == 0, label)
            animation = True
        if name == b"ANMF":
            require(size > 24 and canvas == (360, 360) and animation, label)
            for offset in (0, 3):
                length = 2 * integer(start+offset, 3) + integer(start+offset+6, 3) + 1
                require(length <= 360, label)
            dt = integer(start+12, 3)
            require(dt in (33, 34), label)
            frames += 1
            duration += dt
        i = start + size + (size & 1)
    require(i == len(data) and frames == 90 and duration == 3000, label)


def check_station(root, src, key, kind, data):
    path = within(root, src)
    require(path.name == key + "-360.webp" and path.read_bytes() == data, f"Stale source {src}")
    qa = read(path.parent / "qa-report.json")
    require(qa["exercise"] == key and qa["passed"] and not qa["violations"] and len(qa["frames"]) == 90, src)
    require(qa["params"]["resistance"] == RESISTANCE[kind], f"Wrong resistance for {src}")
    return qa


def receipt(art, key, entry):
    result = read(within(art, entry["receipt"]))
    filename = key + "-360.webp"
    require(result["passed"] and not result["violations"] and result["mode"] == "full" and
            result["key"] == key and result["sha256"][filename] == entry["sha256"] and
            result["folder"] + "/" + filename == entry["webp"], f"Missing render proof for {key}")


def run(primary, alignment, target, rehearsal=False):
    art = alignment.parent
    package = read(primary / "manifest.json")
    sources = read(primary / "sources.json")
    records = read(alignment / "coordination.json")
    pairs = records["pairs"]
    main = dict(records["primaryDelivery"])
    require(set(main) == set(records["primaryOwners"]["gear"]), "Incomplete equipment delivery")
    receipts = art / "revision-4/receipts.json"
    if rehearsal:
        provisional = (read(receipts) if receipts.is_file() else
                       read(art / "revision-4/coordination.json")["primaryDelivery"])
        main = {**provisional, **main}
        changes = read(art / "revision-4/catalog-updates.json")
        for row in package["files"]:
            if row["key"] in changes:
                row["name"] = changes[row["key"]]["name"]
    for key, entry in main.items():
        receipt(art, key, entry)
    app = json.loads(subprocess.check_output(["node", str(HERE / "routes.mjs")], cwd=HERE))
    keys = read(primary / "assets/motions/index.json")
    require(keys == app["keys"] == [e["key"] for e in package["files"]] and
            set(keys) == set(sources) and not package["missing"] and
            len(set(keys)) == package["total"] == package["bundled"] == 1072, "Unexpected primary coverage")
    require(set(pairs) == set(app["routes"]) and len(pairs) == 63, "Station list changed")
    require(set(main) <= set(keys), "Unknown primary deliveries")
    if not rehearsal:
        receipt_data = read(art / "revision-4/snapshot-receipt.json")
        require(primary.name == receipt_data["folder"] and
                digest((primary / "manifest.json").read_bytes()) == receipt_data["manifest_sha256"] and
                digest((primary / "sources.json").read_bytes()) == receipt_data["sources_sha256"],
                "The primary snapshot differs from the handoff")
        require(not package.get("rehearsal"), "A rehearsal cannot be sealed as a new release")
        require(not package.get("alternatives"), "Use the primary-only snapshot")
        require({row["key"]: row["name"] for row in package["files"]} == app["names"],
                "Catalog names must match the current app")
    require(not target.exists(), "Choose a fresh output directory")
    variants, extras, traces = {}, {}, {}
    approved = 0
    files = {}
    for row in package["files"]:
        key = row["key"]
        require(re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", key), key)
        rel = "assets/motions/" + key + ".webp"
        require(row["path"] == rel, key)
        path = within(primary, rel)
        data = path.read_bytes()
        require(digest(data) == row["sha256"] and len(data) == row["bytes"], "Stale primary " + key)
        if key in main:
            delivery = main[key]
            if rehearsal:
                sources[key] = delivery["webp"]
                path = within(art, sources[key])
                data = path.read_bytes()
                row.update(approved=False, sha256=digest(data), bytes=len(data))
            require(row["sha256"] == delivery["sha256"] and sources[key] == delivery["webp"],
                    "Wrong delivery " + key)
        approved += int(row["approved"])
        verify_webp(data, key)
        files[rel] = (path, row["sha256"])
        if key not in pairs:
            continue
        pair = pairs[key]
        route = app["routes"][key]
        primary_kind, alt = pair["primaryType"], pair["pendingAlternative"]
        expected = {primary_kind} | ({alt} if alt else set())
        require(set(route["types"]) == set(pair["equipment"]) == expected and
                pair["station"] == route["station"], f"Inventory mismatch for {key}")
        qa = check_station(art, sources[key], key, primary_kind, data)
        traces[key] = {primary_kind: direction(qa, pair["station"], alignment)}
        if not alt:
            continue
        entry = records["alternativeDelivery"][key]
        if entry.get("receipt"):
            receipt(art, key, entry)
        src = entry["webp"]
        path = within(art, src)
        extra = path.read_bytes()
        sha = digest(extra)
        verify_webp(extra, src)
        require(entry["type"] == alt != primary_kind and entry["sha256"] == sha != row["sha256"], src)
        other = check_station(art, src, key, alt, extra)
        require(other["params"].get("limb_mode") == qa["params"].get("limb_mode"), f"Limb mismatch for {key}")
        traces[key][alt] = direction(other, pair["station"], alignment)
        variants[key] = {"station": pair["station"], "primary": primary_kind, "alternative": alt,
                         "primarySha256": row["sha256"], "sha256": sha}
        extras[key] = src
        files["assets/motions/" + alt + "/" + key + ".webp"] = (path, sha)
    require(set(variants) == set(records["alternativeDelivery"]) and len(variants) == 41,
            "Incomplete or unexpected alternatives")
    require(rehearsal or approved == package["approved"] == len(keys) - package["pending"], "Approval count")
    package.update(approved=approved, pending=len(keys)-approved, primarySnapshot=primary.name,
                   alternatives=len(variants), rehearsal=rehearsal)
    # Only emit the manifest after the copied files have also been checked.
    target.mkdir(parents=True, exist_ok=False)
    media = target / "assets/motions"
    for kind in RESISTANCE:
        (media / kind).mkdir(parents=True)
    for rel, (src, sha) in files.items():
        out = target / rel
        out.write_bytes(src.read_bytes())
        require(digest(out.read_bytes()) == sha, "Copy mismatch " + rel)
    (media / "index.json").write_bytes((primary / "assets/motions/index.json").read_bytes())
    save(media / "variants.json", {"version": 1, "items": variants})
    if not rehearsal:
        save(target / "primary-receipt.json", receipt_data)
    save(target / "drive-traces.json", traces)
    if rehearsal:
        save(target / "sources.json", sources)
    else:
        (target / "sources.json").write_bytes((primary / "sources.json").read_bytes())
    save(target / "variant-sources.json", extras)
    save(target / "manifest.json", package)
    print(f"{len(keys)} mains, {len(variants)} additional, {len(pairs)-len(variants)} restricted. {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("primary", type=Path)
    parser.add_argument("alignment", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rehearsal", action="store_true", help="Use a temporary earlier snapshot for integration tests")
    args = parser.parse_args()
    run(args.primary.resolve(), args.alignment.resolve(), args.output.resolve(), args.rehearsal)
