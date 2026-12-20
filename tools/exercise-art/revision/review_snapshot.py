"""Publish a reviewed set of primary animations outside the repository.

The read-only release, rendered attempts and equipment branch all use ART-relative
paths.  A manifest approval is tied to the exact previous name and WebP bytes.
No downloaded assets or third-party comparison media are inputs to this tool.
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

CATALOG = Path(__file__).resolve().parents[3] / "android/src/main/assets/catalog.js"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_bytes().decode("utf-8-sig")


def load(path):
    return json.loads(read(path))


def store(path, obj):
    data = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data.encode("utf8"))
    os.replace(f.name, path)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inside(root, name):
    p = (root / name).resolve()
    require(p.is_relative_to(root) and p != root, f"Path outside {root}: {name}")
    return p


def keyed(rows, field="key"):
    result = {}
    for row in rows:
        key = row[field]
        require(
            key not in result and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", key), "Duplicate/invalid: " + key
        )
        result[key] = row
    return result


def catalog():
    script = (
        "const window={};require('vm').runInNewContext("
        "require('fs').readFileSync(process.argv[1],'utf8'),{window});"
        "process.stdout.write(JSON.stringify(window.EXERCISE_LIST))"
    )
    return keyed(json.loads(subprocess.check_output(["node", "-e", script, str(CATALOG)])), "k")


def finite_in(value, maximum):
    return type(value) in (float, int) and math.isfinite(value) and 0 <= value <= maximum


def audit_geometry(path, key, full=False):
    """Read the actual Blender samples, including the earlier coverage format."""
    z = load(path)
    rows, s = z["frames"], z["summary"]
    require(z["exercise"] == key and z["passed"] is True and not z.get("violations"), "Failed QA: " + key)
    require([f["frame"] for f in rows] == list(range(1, 91)) and s["frames"] == 90, "Missing frame: " + key)
    if full:
        require(z["mode"] == "full" and s.get("evaluated_skin_frames") == 90, "Need full QA: " + key)
    limits = {"max_penetration_mm": 5, "max_contact_mm": 10, "max_drift_mm": 1, "loop_matrix_delta": 1e-6}
    for name, cap in limits.items():
        require(finite_in(s.get(name), cap), f"{key} {name}")
    for name, cap in (("surface_loop_delta_m", 2e-6), ("prop_loop_matrix_delta", 2e-5)):
        require(finite_in(z.get(name, 0), cap), f"{key} {name}")
    for row in rows:
        require(
            finite_in(row.get("drift_mm"), 1) and row.get("face_mm", 30) >= 30, f"{key} drift or clearance"
        )
        for name, limit in (("penetration_mm", 5), ("contact_mm", 10)):
            values = row[name]
            require(
                values and all(finite_in(x, limit) for x in values.values()),
                f"{key} frame {row['frame']} {name}",
            )
            require(max(values.values()) <= s["max_" + name] + 1e-4, f"{key} underreported {name}")
        sync = row.get("sync_mm")
        if sync is not None:
            require(finite_in(sync, 1) and sync < 1, f"{key} frame {row['frame']} load tracking")
    return dict(
        mode=z["mode"],
        frames=len(rows),
        skinFrames=s.get("evaluated_skin_frames"),
        contact_mm=round(s["max_contact_mm"], 5),
        penetration_mm=round(s["max_penetration_mm"], 5),
        drift_mm=round(s["max_drift_mm"], 6),
        loop_delta=s["loop_matrix_delta"],
        qa_sha256=digest(path),
        weights=z.get("weights", {}),
    )


def delivery(art, receipt, key):
    data = load(receipt)
    require(
        data["key"] == key
        and data["mode"] == "full"
        and data["passed"] is True
        and not data.get("violations"),
        "Unapproved render: " + key,
    )
    folder = inside(art, data["folder"])
    require(
        receipt == folder.with_name(key + ".result.json") and folder.name == key, "Receipt mismatch: " + key
    )
    fname = key + "-360.webp"
    expected = {
        key + "-" + name
        for name in ("start.png", "middle.png", "end.png", "720.webp", "720.mp4", "360.webp")
    }
    expected.add("qa-report.json")
    require(expected.issubset(data["sha256"]), "Incomplete receipt: " + key)
    for name in expected:
        require(digest(folder / name) == data["sha256"][name], "Stale file: " + name)
    fields = {
        k: data.get(k) for k in ("folder", "passed", "mechanism", "contact_mm", "penetration_mm", "recipe")
    }
    return dict(
        fields,
        webp=(folder / fname).relative_to(art).as_posix(),
        sha256=data["sha256"][fname],
        receipt=receipt.relative_to(art).as_posix(),
    )


def approved(original, name, checksum):
    return original["approved"] is True and original["name"] == name and original["sha256"] == checksum


def decode(path):
    """Force decoder access to all exposures, and measure the encoded seam."""
    with Image.open(path) as im:
        require(
            im.format == "WEBP"
            and im.size == (360, 360)
            and im.n_frames == 90
            and im.info.get("loop") == 0,
            "Expected a 360x360 looping, 90-frame WebP: " + str(path),
        )
        total = 0
        for n in range(90):
            im.seek(n)
            im.load()
            if n == 0:
                first = im.convert("RGB")
            ms = im.info.get("duration", 0)
            require(ms > 0, str(path) + " Zero frame duration")
            total += ms
        diff = ImageStat.Stat(ImageChops.difference(first, im.convert("RGB")))
        return {"duration_ms": total, "seam_mae": round(sum(diff.mean) / 3, 5)}


def check_media(folder, row):
    k = row["key"]
    require(row["path"] == f"assets/motions/{k}.webp", "Wrong packaged path: " + k)
    p = inside(folder, row["path"])
    require(
        p.stat().st_size == row["bytes"] < 2_000_000 and digest(p) == row["sha256"], "Corrupt WebP: " + k
    )
    metrics = decode(p)
    require(metrics["duration_ms"] == 3000, "Unexpected loop duration: " + k)
    require(metrics["seam_mae"] <= 0.55, "Discontinuous loop: " + k)
    return metrics


def verify(folder, names, jobs):
    manifest = load(folder / "manifest.json")
    keys = load(folder / "assets/motions/index.json")
    files = keyed(manifest["files"])
    require(
        keys == list(names) == list(files) == list(load(folder / "sources.json")),
        "Catalog or order mismatch",
    )
    require(
        manifest["total"] == manifest["bundled"] == len(keys) == 1072 and not manifest["missing"],
        "Incomplete release",
    )
    require(all(files[k]["name"] == names[k]["n"] for k in keys), "Stale catalog")
    require(
        manifest["approved"] == sum(int(row["approved"]) for row in files.values())
        and manifest["pending"] == len(keys) - manifest["approved"],
        "Approval count mismatch",
    )
    expected = {"motions/index.json"} | {f"motions/{k}.webp" for k in keys}
    actual = {
        p.relative_to(folder / "assets").as_posix() for p in (folder / "assets").rglob("*") if p.is_file()
    }
    require(actual == expected, "Unexpected/missing assets")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return dict(zip(keys, pool.map(lambda row: check_media(folder, row), files.values()), strict=True))


def evaluate(rev, gear, jobs):
    """Compare the review ledger against both reports and the immutable old release."""
    art = rev.parent
    config = load(rev / "coordination.json")
    old = inside(art, config["base"])
    require(
        gear.parent == art and old != gear and old != rev and rev != gear, "Use sibling working directories"
    )
    manifest = load(old / "manifest.json")
    names = catalog()
    original = keyed(manifest["files"])
    previous = load(old / "sources.json")
    peers = load(gear / "coordination.json")
    primary = peers["primaryDelivery"]
    secondary = peers["alternativeDelivery"]
    require(set(primary) == set(config["gearKeys"]), "Gear hand-off incomplete")
    require(
        len(secondary) == 41 and secondary.keys() <= names.keys(), "Unexpected set of alternate machines"
    )
    require(
        list(original) == load(old / "assets/motions/index.json") == list(names)
        and len(names) == 1072
        and names.keys() == previous.keys(),
        "Keys changed",
    )
    audit = keyed(load(old / "audit-reports/packaged-actions-audit-1072.json"))
    require(audit.keys() == names.keys(), "Audit mismatch")
    flagged = {k for k, x in audit.items() if x["severity"] != "通过"}
    ledger = load(rev / "decisions.json")
    changes = load(rev / "catalog-updates.json")
    require(
        {k for k in names if names[k]["n"] != original[k]["name"]} == changes.keys(),
        "Missing renamed action",
    )
    for k, z in changes.items():
        require(
            z["previous"] == original[k]["name"]
            and z["name"] == names[k]["n"]
            and z["en"] == names[k]["en"]
            and z["target"] == names[k]["t"],
            "Wrong catalog change " + k,
        )
    require(
        len(flagged) == 128
        and flagged <= ledger.keys() <= names.keys()
        and primary.keys() <= ledger.keys(),
        "Missing review",
    )
    require(
        all(
            x["reason"].strip() and x["decision"] in ("保留", "更名", "展示", "动作", "器械", "联动")
            for x in ledger.values()
        ),
        "Decision missing",
    )
    require(
        {k for k, x in ledger.items() if x.get("tag") == "gear"} == set(primary), "Overlapping deliveries"
    )
    require(
        {k for k, x in ledger.items() if x.get("tag") == "original"}
        == {k for k, x in ledger.items() if x["decision"] in ("保留", "更名")},
        "Asset decision mismatch",
    )
    require(
        [row["order"] for row in ledger.values()] == list(range(1, len(ledger) + 1)), "Check review order"
    )
    alt_stats = {}
    for k, alt in secondary.items():
        require(
            alt["type"] in {"plate", "pin"} and alt["type"] != peers["pairs"][k]["primaryType"],
            "Duplicate equipment type " + k,
        )
        p = inside(art, alt["webp"])
        require(p.name == k + "-360.webp" and digest(p) == alt["sha256"], "Stale alternative " + k)
        require(p.parent.name == k and p.stat().st_size < 2_000_000, "Bad alternate file " + k)
        require(alt.get("source") in {"r3", "r4"}, "Unexpected alternate source " + k)
        if alt["source"] == "r4":
            require(alt["passed"] is True, "Failed variant " + k)
            receipt = inside(gear, inside(art, alt["receipt"]).relative_to(gear))
            checked = delivery(art, receipt, k)
            require(
                checked["webp"] == alt["webp"] and checked["sha256"] == alt["sha256"],
                "Mismatched variant " + k,
            )
        alt_qa = audit_geometry(p.parent / "qa-report.json", k, full=True)
        alt_media = decode(p)
        require(
            alt_media["duration_ms"] == 3000 and alt_media["seam_mae"] <= 0.55, "Wrong alternate loop " + k
        )
        alt_stats[k] = {
            "primaryType": peers["pairs"][k]["primaryType"],
            "type": alt["type"],
            "webp": alt["webp"],
            "sha256": alt["sha256"],
            "qa": alt_qa,
            **alt_media,
        }

    def examine(key):
        orig = original[key]
        orig_path = inside(old, orig["path"])
        require(
            orig_path == old / "assets/motions" / (key + ".webp") and digest(orig_path) == orig["sha256"],
            "Previous package changed " + key,
        )
        note = ledger.get(key, {})
        tag = note.get("tag", "original")
        result = None
        if tag == "original":
            p = inside(art, previous[key])
            require(digest(p) == orig["sha256"], "Old source mismatch " + key)
            require(note.get("decision") != "更名" or key in changes, "Name unchanged " + key)
        else:
            if tag == "gear":
                receipt = inside(gear, inside(art, primary[key]["receipt"]).relative_to(gear))
            else:
                require(re.fullmatch("[a-z][a-z0-9_-]*", tag) is not None, "Bad render tag " + key)
                receipt = inside(rev, f"passes/{tag}/{key}.result.json")
            result = delivery(art, receipt, key)
            if tag == "gear":
                require(
                    all(result[f] == primary[key][f] for f in ("webp", "sha256", "folder", "passed")),
                    "Equipment mismatch " + key,
                )
            p = inside(art, result["webp"])
            require(result["sha256"] != orig["sha256"], "Redundant render " + key)
        require(p.name == key + "-360.webp" and p.parent.name == key, "Source location mismatch " + key)
        metric = audit_geometry(p.parent / "qa-report.json", key, full=result is not None)
        name = names[key]["n"]
        sha = digest(p)
        row = dict(
            key=key,
            name=name,
            path=orig["path"],
            sha256=sha,
            bytes=p.stat().st_size,
            approved=approved(orig, name, sha),
        )
        return key, row, p.relative_to(art).as_posix(), result, metric

    files = {}
    sources = {}
    proofs = {}
    results = {}
    current = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for k, row, p, result, m in pool.map(examine, names):
            files[k] = row
            sources[k] = p
            proofs[k] = m
            if result:
                results[k] = result
            alt = secondary.get(k)
            current[k] = {
                "primary": str(Path(p).parent.as_posix()),
                "revised": result is not None,
                "alternative": str(Path(alt["webp"]).parent.as_posix()) if alt else "",
            }
    items = []
    for k, x in ledger.items():
        entry = {
            "key": k,
            "name": names[k]["n"],
            "previous": original[k]["name"],
            "severity": audit[k]["severity"],
            "number": audit[k]["idx"],
            "in02": k in flagged,
            "source": sources[k],
            "changed": k in results,
            "approved": files[k]["approved"],
            "qa": proofs[k],
            **x,
        }
        items.append(entry)
    review = [r for r in items if r["in02"]]
    require(len(review) == 128 and all(x["key"] in flagged for x in review), "Review incomplete")
    config.update(
        primaryDelivery={k: r for k, r in results.items() if k not in primary},
        receivedGear={k: results[k]["sha256"] for k in primary},
    )
    store(rev / "coordination.json", config)
    store(rev / "review-128.json", review)
    store(rev / "qa-alternatives.json", alt_stats)
    store(rev / "review-all.json", items)
    store(rev / "current-media.json", current)
    store(rev / "qa-all.json", proofs)
    store(rev / "selected-recipes.json", {k: r["recipe"] for k, r in config["primaryDelivery"].items()})
    store(rev / "receipts.json", results)
    store(rev / "old-sources.json", previous)
    return config, files, sources, proofs, items


def snapshot(rev, gear, jobs, publish=False, verify_only=False):
    require(jobs > 0, "Choose one or more workers")
    art = rev.parent
    config, files, sources, proofs, items = evaluate(rev, gear, jobs)
    dest = inside(art, config["output"])
    require(
        dest.parent == art and dest.name.startswith("release-1072-") and dest.name != config["base"],
        "Unexpected release folder",
    )
    changed = sum(x["changed"] for x in items)
    approved_count = sum(int(r["approved"]) for r in files.values())
    total = len(files)
    body = {
        "total": total,
        "bundled": total,
        "approved": approved_count,
        "pending": total - approved_count,
        "missing": [],
        "files": list(files.values()),
    }
    print(
        "02",
        Counter(x["decision"] for x in items if x["in02"]),
        "changed",
        changed,
        "carried",
        approved_count,
    )
    if not publish and not verify_only:
        return
    rechecked = load(rev / "recheck.json")
    require(rechecked.keys() == proofs.keys(), "Run review_recheck.py for the current selection")
    for k, m in proofs.items():
        require(rechecked[k]["primary"] == m["qa_sha256"], "Outdated primary geometry " + k)
        if k in config["primaryDelivery"]:
            require(rechecked[k].get("replay") == files[k]["sha256"], "Stale media replay " + k)
    for k, alt in load(rev / "qa-alternatives.json").items():
        require(
            rechecked[k].get("alternative") == alt["qa"]["qa_sha256"], "Outdated alternative geometry " + k
        )
    scans = load(rev / "encoded-checks.json")
    require(scans.keys() == {x["key"] for x in items}, "Run review_series.py on the full selection")
    for k, v in scans.items():
        require(v["hash"] == files[k]["sha256"] and len(v["to"]["red"]) == 90, "Stale animation check " + k)
    if verify_only:
        receipt = load(rev / "snapshot-receipt.json")
        require(
            receipt["folder"] == dest.name
            and receipt["manifest_sha256"] == digest(dest / "manifest.json")
            and receipt["sources_sha256"] == digest(dest / "sources.json"),
            "Published checksums changed",
        )
        check = load(dest / "manifest.json")
        require(
            all(check[k] == v for k, v in body.items()) and load(dest / "sources.json") == sources,
            "Current review differs from release",
        )
        metrics = verify(dest, catalog(), jobs)
    else:
        require(not dest.exists(), "Use a fresh release directory or --verify")
        folder = Path(tempfile.mkdtemp(prefix=dest.name + ".staging-", dir=art))
        (folder / "assets/motions").mkdir(parents=True)
        for k, row in files.items():
            shutil.copyfile(inside(art, sources[k]), inside(folder, row["path"]))
        store(folder / "assets/motions/index.json", list(files))
        store(
            folder / "manifest.json",
            {"time": datetime.now().astimezone().isoformat(timespec="seconds"), **body},
        )
        store(folder / "sources.json", sources)
        metrics = verify(folder, catalog(), jobs)
        text = f"""# 来硬的动作快照 · revision-4

构建时在当前进程里设置动图目录。仅将 assets 作为打包输入。

    $env:LAIYINGDE_MOTION_ASSETS = '{dest / "assets"}'

目录顺序和动作编号与 App 总表一致。共 {total:,} 个 360 像素循环 WebP，全部 90 帧、3 秒。已对成片逐个复读 SHA-256 并解码 {total * 90:,} 帧。
相对 {config["base"]} 更换 {changed} 个主版，保留 {total - changed} 个原文件。41 个机型备选单独交付。
manifest.json 里的 approved 只沿用原先已确认、中文名称和成片摘要同时不变的记录。未替用户确认新版本。
sources.json 以本机预览根目录为基准。原始动画、备选机型、审核材料和渲染工程均不放进 assets。
请直接用此路径构建，旧的 stage-motions.mjs 会重新选择更早的动图。
"""
        (folder / "打包说明.md").write_text(text, encoding="utf8")
        folder.rename(dest)
    store(rev / "decoded.json", metrics)
    print(dest, "frames", len(metrics) * 90, "max residual", max(v["seam_mae"] for v in metrics.values()))
    store(
        rev / ("snapshot-verification.json" if verify_only else "snapshot-receipt.json"),
        {
            "folder": dest.name,
            "manifest_sha256": digest(dest / "manifest.json"),
            "sources_sha256": digest(dest / "sources.json"),
            "changed": changed,
            "preserved": total - changed,
            "approved": approved_count,
            "decoded": 90 * len(metrics),
            "max_contact_mm": max(p["contact_mm"] for p in proofs.values()),
            "max_penetration_mm": max(p["penetration_mm"] for p in proofs.values()),
            "review_02": dict(Counter(x["decision"] for x in items if x["in02"])),
            "checked": datetime.now().astimezone().isoformat(timespec="seconds"),
        },
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("revision", type=Path)
    ap.add_argument("gear", type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--publish", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    snapshot(args.revision.resolve(), args.gear.resolve(), args.jobs, args.publish, args.verify)
