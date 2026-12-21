"""Render catalog batches locally. Each complete clip has its own resumable receipt."""

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import encode
from inputs import Handoff, read, stem
from series_input import digest, exercise, external


def save(path, record):
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def group(args, key, batch):
    mode = (
        "test"
        if args.sample
        else "checks"
        if args.check_only
        else "clean"
        if args.require_clean
        else "outputs"
    )
    return external(args.out / mode / batch / stem(key))


def products(key, sample, check_only):
    names = ["qa-report.json"]
    if not check_only:
        names.extend(f"{key}-{s}.png" for s in ("start", "middle", "end"))
        if not sample:
            names.extend(f"{key}-{s}" for s in ("360.webp", "720.webp", "720.mp4"))
    return names


def cached_files(folder, manifest, key, item, names):
    files = manifest.get("files", {})
    return (
        manifest.get("plan") == digest(item)
        and manifest.get("key") == key
        and manifest.get("batch") == item["batch"]
        and bool(manifest.get("status"))
        and set(files) == set(names)
        and all(
            isinstance(n, int)
            and n > 0
            and (folder / f).is_file()
            and (folder / f).stat().st_size == n
            for f, n in files.items()
        )
    )


def run(args, key, item):
    started = time.monotonic()
    batch = item["batch"]
    folder = group(args, key, batch)
    folder.mkdir(parents=True, exist_ok=True)
    receipt = folder / "receipt.json"
    names = products(key, args.sample, args.check_only)
    if receipt.is_file() and not args.redo:
        cached = read(receipt)
        if cached_files(folder, cached, key, item, names):
            return cached["status"] if args.check_only else "cached"
    receipt.unlink(missing_ok=True)
    log = folder / "render.log"

    def announce(status, detail):
        print(
            batch, key, status, round(time.monotonic() - started, 1), detail, flush=True
        )
        return status

    command = [
        args.blender,
        "-b",
        "-t",
        str(args.threads),
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(HERE / "series_blender.py"),
        "--",
        "--key",
        key,
        "--data",
        str(args.data),
        "--body",
        str(args.body),
        "--plan",
        str(args.plan),
        "--out",
        str(folder.parent),
    ]
    for flag in ("sample", "check_only", "require_clean"):
        if getattr(args, flag):
            command.append("--" + flag.replace("_", "-"))
    with log.open("wb") as stream:
        result = subprocess.run(
            command, stdout=stream, stderr=subprocess.STDOUT, check=False
        )
    if result.returncode:
        return announce(
            "error", log.read_text(encoding="utf8", errors="replace")[-400:]
        )
    qa = read(folder / "qa-report.json")
    if qa["plan_sha256"] != digest(item):
        return announce("error", "Plan changed during render")
    if not (args.sample or args.check_only):
        encode(folder, key)
    status = (
        "sample"
        if args.sample
        else "geometry_ok"
        if qa["passed"]
        else "geometry_review"
    )
    findings = Counter()
    for v in qa.get("violations", ()):
        findings[v["pair"]] = max(findings[v["pair"]], round(v["value"], 2))
    record = {
        "key": key,
        "batch": batch,
        "status": status,
        "plan": digest(item),
        "seconds": round(time.monotonic() - started, 2),
        "files": {n: (folder / n).stat().st_size for n in names},
        "findings": dict(findings),
        "poses": qa["poses"],
    }
    save(receipt, record)
    return announce(status, dict(findings.most_common(4)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", required=True)
    for p in ("data", "body", "out", "plan"):
        parser.add_argument("--" + p, type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--threads", type=int, default=2)
    kind = parser.add_mutually_exclusive_group()
    for flag in ("sample", "check-only", "require-clean"):
        kind.add_argument("--" + flag, action="store_true")
    parser.add_argument("--redo", action="store_true")
    parser.add_argument("--representatives", action="store_true")
    parser.add_argument("targets", nargs="+")
    args = parser.parse_args()
    for p in ("data", "body", "out", "plan"):
        setattr(args, p, external(getattr(args, p)))
    data = Handoff(args.data)
    plan = read(args.plan)["motions"]
    selected = {}
    for key, item in plan.items():
        if item["batch"] not in args.targets and key not in args.targets:
            continue
        if args.representatives and not item["sample"]:
            continue
        exercise(data, stem(key), item)
        selected[key] = item
    unrecognized = (
        set(args.targets) - set(selected) - {s["batch"] for s in selected.values()}
    )
    if unrecognized or not selected:
        parser.error(f"Unknown or empty targets: {unrecognized}")

    def job(key):
        if (args.out / "PAUSE").is_file():
            return "paused"
        try:
            return run(args, key, selected[key])
        except (
            ValueError,
            KeyError,
            AssertionError,
            subprocess.SubprocessError,
            OSError,
        ) as exc:
            print(key, "error", str(exc), flush=True)
            return "error"

    print("Start", len(selected), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        statuses = Counter(pool.map(job, selected))
    print("Finished", dict(statuses), flush=True)
    if (
        statuses["error"]
        or statuses["paused"]
        or (args.check_only and statuses["geometry_review"])
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
