"""Replay the original verification for the reviewed selections, with no re-encode."""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import REV, ART
from review_snapshot import digest, inside, load, store, require
from run import audit
from series_verify import frames


def recheck(jobs):
    require(jobs > 0, "At least one worker is required")
    selected = load(REV / "current-media.json")
    primary = load(REV / "qa-all.json")
    options = load(REV / "qa-alternatives.json")
    recipes = load(REV / "selected-recipes.json")
    receipts = load(REV / "receipts.json")

    def one(key):
        checks = {}
        for role in ("primary", "alternative"):
            entry = selected[key][role]
            if not entry:
                continue
            folder = inside(ART, entry)
            path = folder / "qa-report.json"
            proof = primary[key] if role == "primary" else options[key]["qa"]
            require(digest(path) == proof["qa_sha256"], "Geometry evidence changed " + key)
            frames(load(path))
            checks[role] = proof["qa_sha256"]
            if role == "primary" and key in recipes:
                result = audit(key, folder, recipes[key])
                receipt = load(inside(ART, receipts[key]["receipt"]))
                for field in (
                    "sha256",
                    "mechanism",
                    "contact_mm",
                    "penetration_mm",
                    "peak",
                    "max_gain_step",
                ):
                    require(
                        result.get(field) == receipt.get(field), "Recheck mismatch " + key + " " + field
                    )
                checks["replay"] = receipts[key]["sha256"]
        return key, checks

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        confirmed = dict(pool.map(one, selected))
    require(sum("alternative" in row for row in confirmed.values()) == len(options), "Incomplete variants")
    require(sum("replay" in row for row in confirmed.values()) == len(recipes), "Incomplete rechecks")
    store(REV / "recheck.json", confirmed)
    print(
        len(confirmed),
        "primary,",
        len(options),
        "alternate frame sets and",
        len(recipes),
        "renderer audits passed.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    recheck(parser.parse_args().jobs)
