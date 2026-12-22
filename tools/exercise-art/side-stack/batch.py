"""Batch renderer. Select only the two approved audit groups, never the whole catalog."""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from time import perf_counter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V2 = Path(os.environ["V2"]).resolve()
ART = Path(os.environ["ART"]).resolve()
DATA = Path(os.environ["HANDOFF"]).resolve()
DEST = Path(os.environ.get("DEST", ART / "side-stack")).resolve()
sys.path[:0] = [str(HERE), str(HERE.parent / "personal-motions"), str(V2),
                str(V2.parent / "motion-v1"), str(V2.parent / "body-v3")]

from inputs import Handoff, stem


def read(file):
    return json.loads(Path(file).read_text(encoding="utf-8-sig"))


GROUPS = {"dual": {"固定器械双插片", "交替下拉"}, "single": {"单组与助力"}}


def worklist(group="all"):
    entries = read(os.environ["AUDIT"])["entries"]
    groups = set.union(*GROUPS.values()) if group == "all" else GROUPS[group]
    rows = {}
    for row in entries:
        if row["group"] not in groups:
            continue
        key = stem(row["key"])
        expected = "交替下拉" if key == "ex_0007" else "固定器械双插片"
        if row["group"] == "单组与助力":
            expected = row["group"]
        load = "counterweight" if row["key"] in ("lyd_0045", "machine-assisted-pull-up") else "cable_stack"
        if (row["group"] != expected or row["res"] != load
                or row["version"] not in ("主版", "备选") or key in rows):
            raise ValueError(f"Unexpected audit entry {key}")
        source = (ART / row["source"]).resolve()
        if not source.is_relative_to(ART) or source.name != key:
            raise ValueError(f"Invalid reference path for {key}")
        rows[key] = row
    if not rows:
        raise ValueError("No side stack cases")
    return rows


def exercise(row):
    key = row["key"]
    if key == "ex_0007":
        from render_personal import new_exercise
        ex = new_exercise(key)
    else:
        ex = Handoff(DATA).exercise(key)
        if ex.params.get("equipment") != "lever":
            raise ValueError("Only lever machines belong in this group")
        if row["version"] == "备选":
            if ex.params.get("resistance") != "plate_loaded":
                raise ValueError("Unexpected primary resistance")
            ex = replace(ex, params={**ex.params, "resistance": "cable_stack"})
    old = read(ART / row["source"] / "qa-report.json")
    for attr in ("params", "weights", "name", "motion", "scene"):
        if getattr(ex, attr) != old[attr]:
            raise ValueError(f"{key} changed {attr} since the audit")
    if (old["exercise"] != key or ex.params.get("resistance") != row["res"]
            or any("龙门架" in t for t in ex.steps)):
        raise ValueError("Out-of-scope input")
    return ex


def folder(row, tag="outputs"):
    layer = "primary" if row["version"] == "主版" else "alternatives/cable_stack"
    dest = (DEST / tag / layer / stem(row["key"])).resolve()
    if (not dest.is_relative_to(DEST) or not dest.is_relative_to(ART)
            or dest.is_relative_to((ART / row["source"]).resolve())
            or dest.is_relative_to(HERE.parents[2]) or dest.is_relative_to(V2.parents[2])):
        raise ValueError("Choose a separate preview folder")
    return dest


def render(row, args):
    key = row["key"]
    out = folder(row, args.tag)
    out.parent.mkdir(exist_ok=True, parents=True)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Use a fresh tag instead of overwriting {out}")
    log = out.with_suffix(".log")
    start = perf_counter()
    print(f"Start {key}", flush=True)
    cmd = [os.environ["BLENDER"], "-b", "-t", str(args.threads), "--factory-startup",
           "--python-exit-code", "1", "--python", str(HERE / "render.py"), "--",
           "--key", key, "--data", str(DATA), "--body", str(ART / "body-v3-v3"),
           "--out", str(out.parent)]
    if args.study or args.views:
        cmd.append("--study")
        if args.views:
            cmd.append("--views")
    if args.check:
        cmd.append("--check-only")
    with log.open("w", encoding="utf8") as f:
        code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    if code:
        print(f"FAILED {key} ({log})", flush=True)
        return False
    if not args.study and not args.check and not args.views:
        from build import encode
        encode(out, key)
    print(f"Done {key} in {perf_counter() - start:.1f}s", flush=True)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="integrated")
    parser.add_argument("--group", choices=["dual", "single", "all"], default="all")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--threads", type=int, default=3)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--study", action="store_true")
    modes.add_argument("--views", action="store_true")
    parser.add_argument("keys", nargs="+")
    args = parser.parse_args()
    if (args.study or args.check or args.views) and args.tag in ("outputs", "integrated"):
        parser.error("Use a separate --tag for studies and preflight checks")
    rows = worklist(args.group)
    tasks = list(rows.values()) if args.keys == ["all"] else [rows[k] for k in dict.fromkeys(args.keys)]
    for row in tasks:
        exercise(row)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda row: render(row, args), tasks))
    sys.exit(0 if all(results) else 1)
