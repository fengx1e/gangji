"""Reconstruct a follow-up scope from verified local manifests, without touching any earlier round."""

import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, REV, catalog, read, write
from drive_check import require


def reason(key, entry, active, pairs):
    if active["revised"]:
        return None
    if entry["text"] and key not in pairs:
        return "反馈"
    if entry["batch"] in ("E01", "E02"):
        return "旧审"
    # An accepted catalogue entry or a bad reference match can hide an independent
    # issue in our own animation. The paired photos themselves are never opened.
    if entry["prior_review"] == "reject" or key in ("single-arm-dumbbell-bench-press", "lyd_0772"):
        return "冲突"
    return None


def has_fixture(params):
    return params.get("bench_incline") == "decline" and params.get("support") == "bench_back"


def manifests():
    previous = ART / "revision-2"
    require(REV != previous, "Select a separate REVISION directory")
    published = read(previous / "released.json")
    require(published["rechecked"] and not published["pending"], "Unverified previous release")
    active = read(previous / "current-media.json")
    queue = read(previous / "queue.json")
    pairs = read(previous / "pair-revisions.json")
    require(set(queue) == set(active) == set(catalog()), "Stale previous library")
    scope, fixtures, extra = {}, [], []

    def put(key, group, report):
        row = queue[key]
        meta = dict(
            number=len(scope) + 1,
            reason=group,
            family=row["family"],
            asset=report["asset_group"],
            rig=row["rig"],
            poses=report["poses"],
            weights=report["weights"],
            params=report["params"],
            old=row["source"],
            name=row["name"],
            group=row["batch"],
        )
        if active[key]["revised"]:
            meta["supersedes"] = row["source"]
        scope[key] = meta

    for k, row in queue.items():
        row["source"] = active[k]["primary"]
        folder = (ART / row["source"]).resolve()
        require(folder.is_relative_to(ART) and folder.name == k, k)
        report = read(folder / "qa-report.json")
        require(report["exercise"] == k, k)
        group = reason(k, row, active[k], pairs)
        if group:
            put(k, group, report)
        if has_fixture(report["params"]):
            fixtures.append(k)
            if not group and "knee.L" not in report["frames"][0]["contact_mm"]:
                extra.append(k)

    # New issues discovered after the first review go at the end. Existing
    # selection numbers remain stable when the fixtures are appended.
    for k in sorted(extra, key=lambda k: (not active[k]["revised"], k)):
        put(k, "下斜凳复查", read(ART / queue[k]["source"] / "qa-report.json"))
    return {
        "scope.json": scope,
        "queue.json": queue,
        "decline-keys.json": fixtures,
        "pair-revisions.json": pairs,
        "historical.json": read(previous / "historical.json"),
        "decisions.json": read(previous / "decisions.json"),
        "other-versions.json": {},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true", help="Only for a fresh output folder")
    args = parser.parse_args()
    result = manifests()
    if args.init:
        require(not any((REV / k).exists() for k in result), "Existing manifests are protected")
        for k, value in result.items():
            write(REV / k, value)
    for file, value in result.items():
        expected = read(REV / file)
        if value != expected:
            bad = [k for k, v in value.items() if expected.get(k) != v] if isinstance(value, dict) else []
            raise ValueError(f"Review scope mismatch {file}: {bad[:8]}")
        print(file, len(value))
