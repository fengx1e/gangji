"""Run one exercise or each member of a handoff batch."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from time import perf_counter, time_ns

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "motion-v1"))
from deliver import webp
from inputs import Handoff, stem
from PIL import Image, ImageDraw


def encode(folder, key):
    images = [
        Image.open(folder / "frames" / f"{f:03}.png").convert("RGB")
        for f in range(1, 91)
    ]
    assert all(i.size == (720, 720) for i in images)
    assert images[0].tobytes() == images[-1].tobytes() != images[30].tobytes()
    video = folder / (key + "-720.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "30",
            "-start_number",
            "1",
            "-i",
            str(folder / "frames/%03d.png"),
            "-frames:v",
            "90",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(video),
        ],
        check=True,
    )
    data = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                str(video),
            ]
        )
    )["streams"][0]
    assert (
        data["width"],
        data["height"],
        data["codec_name"],
        data["avg_frame_rate"],
    ) == (720, 720, "h264", "30/1")
    assert int(data["nb_read_frames"]) == 90 and float(data["duration"]) == 3
    for size in (720, 360):
        webp(images, folder / f"{key}-{size}.webp", size)


def sheet(folder, records, filename, title):
    from deliver import font

    background = "#F9F8F6"
    ink = "#202C34"
    tile = 384
    block = tile + 52
    image = Image.new("RGB", (tile * 3, 94 + block * len(records)), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, image.width, 60), fill=ink)
    draw.text((22, 14), title, fill="white", font=font(26, True))
    for col, label in enumerate(("起点", "中点", "完成点")):
        draw.text((tile * col + 18, 65), label, fill=ink, font=font(20))
    for i, r in enumerate(records):
        y = 94 + i * block
        draw.rectangle((0, y, image.width, y + 44), fill="#E4E8E8")
        draw.text(
            (18, y + 10),
            f"{r['name']}   ·   {r['exercise']}",
            fill=ink,
            font=font(21, True),
        )
        key = stem(r["exercise"])
        for col, label in enumerate(("start", "middle", "end")):
            with Image.open(folder / key / f"{key}-{label}.png") as frame:
                image.paste(
                    frame.resize((tile, tile), Image.Resampling.LANCZOS),
                    (tile * col, y + 46),
                )
    image.save(folder / filename, optimize=True)


def background_sheet(folder):
    from deliver import font

    source = Image.open(folder / "background-before.png")
    target = Image.open(folder / "background-after.png")
    w = 680
    image = Image.new("RGB", (w * 2, w + 55), "#202C34")
    draw = ImageDraw.Draw(image)
    for i, (im, label) in enumerate(
        ((source, "原底色 · #F2F1EE"), (target, "提亮后 · #F9F8F6"))
    ):
        draw.text((i * w + 20, 12), label, fill="white", font=font(22, True))
        image.paste(im.resize((w, w), Image.Resampling.LANCZOS), (w * i, 55))
    image.save(folder / "background-comparison.png", optimize=True)


def prescribed_seconds(steps, lowering_first=False):
    """Read explicit hold and eccentric times without stretching the app loop."""
    import re

    up, hold, down, rest = 37, 9, 37, 7
    for sentence in steps:
        for phrase in re.split("[。；，]", sentence):
            match = re.search(r"(\d+)(?:[~～–—至-](\d+))?\s*秒", phrase)
            if not match:
                continue
            lo, hi = match.groups()
            frames = round(15 * (float(lo) + float(hi or lo)))
            if frames > 180:
                continue
            if any(
                w in phrase
                for w in (
                    "回放",
                    "下放",
                    "回落",
                    "离心",
                    "下降",
                    "还原",
                    "放回",
                    "落回",
                )
            ):
                if lowering_first:
                    up = frames
                else:
                    down = frames
            elif any(w in phrase for w in ("停", "保持", "定格", "静止")):
                hold = frames
    return (up, hold, down, rest)


def teaching_clip(folder, key, report, steps=()):
    """Optional real-time demonstration using only the already checked poses.

    Keep the app loop at its required 90 frames. Match the longer prescription
    by dwelling on or repeating source frames, with no interpolated geometry.
    """
    params = report["params"]
    if params.get("upper_variant") == "commando":
        peak, release, finish = 20, 26, 45
        durations = (30, 30, 40, 2)
    elif "tempo" in params.get("modifiers", []) and report["poses"] == [1, 30, 59]:
        peak, release, finish = 59, 63, 86
        durations = (105, 12, 27, 6)
    elif report["motion"] == "引体向上" and params.get("cycle") == "eccentric":
        peak, release, finish = 60, 66, 86
        durations = (150, 12, 29, 9)
    elif report["motion"] == "引体向上" and params.get("cycle") == "paused":
        peak, release, finish = 23, 56, 90
        durations = (34, 60, 75, 0)
    elif report["asset_group"] in (
        "lever_station",
        "smith_rack",
        "lower_lever",
        "sled_station",
    ) and report["poses"] == [1, 13, 38]:
        peak, release, finish = 25, 55, 89
        durations = prescribed_seconds(steps)
        if sum(durations) <= 90:
            return
    elif report["motion"] == "悬垂反向划船":
        peak, release, finish = 24, 54, 90
        durations = (34, 30, 75, 0)
    elif report["poses"] == [1, 14, 37] and report["motion"] == "悬垂/撑架举腿":
        peak, release, finish = 27, 57, 90
        durations = prescribed_seconds(steps)
    elif params.get("core_variant") == "plank" and any(
        "10–20秒" in step for step in steps
    ):
        peak, release, finish = 19, 71, 89
        durations = (18, 450, 18, 2)
    elif report["motion"] == "肩袖旋转" and params.get("body_setup") == "side_lying":
        peak, release, finish = 38, 46, 83
        durations = (39, 30, 75, 6)
    elif report["motion"] == "卷腹" and params.get("upper_variant") == "cross_body":
        peak, release, finish = 11, 15, 45
        durations = (10, 30, 31, 0)
    elif params.get("upper_variant") == "cross_body":
        peak, release, finish = (
            (25, 54, 88) if report["poses"] == [1, 13, 25] else (38, 46, 83)
        )
        durations = (33, 30, 51, 6)
    elif "leg_drive" in params.get("modifiers", []) and report["poses"] == [1, 14, 38]:
        peak, release, finish = 38, 44, 87
        durations = (37, 6, 105, 6)
    elif (
        steps
        and report["poses"] == [1, 19, 38]
        and report["asset_group"] != "dumbbells"
    ):
        peak, release, finish = 38, 46, 83
        durations = prescribed_seconds(
            steps, report["motion"] in ("卧姿推举", "三头伸展", "深蹲", "仰卧上拉")
        )
        if sum(durations) <= 90:
            return
    else:
        return
    up, hold, down, rest = durations
    timeline = [1 + round(i * (peak - 1) / up) for i in range(up)]
    timeline += [peak] * hold
    timeline += [release + round(i * (finish - release) / down) for i in range(down)]
    timeline += [90] * rest
    if params.get("upper_variant") == "commando":
        reverse = [46 + round(i * 18 / up) for i in range(up)]
        reverse += [64] * hold + [71 + round(i * 19 / down) for i in range(down)]
        timeline = timeline[:-rest] + [45] * rest + reverse + [90] * rest
    elif finish == 45:
        timeline = [*range(1, 11), *([11] * 30), *range(15, 46)]
        timeline += [v + 45 for v in timeline]
        assert timeline[-1] == 90
    out = folder.parent
    teaching = (out.parent if out.name.startswith("batch-") else out) / "teaching"
    teaching.mkdir(parents=True, exist_ok=True)
    path = teaching / (key + "-teaching.mp4")
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "image2pipe",
        "-framerate",
        "30",
        "-vcodec",
        "png",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for f in timeline:
            proc.stdin.write((folder / "frames" / f"{f:03}.png").read_bytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Failed to encode teaching clip")
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    if int(info["nb_read_frames"]) != len(timeline) or info["avg_frame_rate"] != "30/1":
        raise ValueError("Teaching duration mismatch")
    (folder / "teaching-timing.json").write_text(
        json.dumps(
            {"fps": 30, "phase_frames": durations, "source_frames": timeline}, indent=2
        ),
        encoding="utf8",
    )


def run(key, args, data=None):
    # Reproducible constraint evaluation during fast switches of foot support.
    ex = (data or Handoff(args.data)).exercise(key)
    transfer = (
        ex.asset_group
        in (
            "barbells",
            "studio",
            "benches",
            "bodyweight_rack",
            "lever_station",
            "smith_rack",
            "lower_lever",
            "sled_station",
            "posterior_support",
            "small_props",
        )
        or ex.params.get("stance") in ("single_leg", "kickstand")
        or ex.params.get("cycle") in ("sequence", "gait")
        or ex.motion
        in ("土耳其起立", "臀推/桥", "挺举", "借力推举", "举重提拉", "跪姿展腹", "耸肩")
        or "jump_in" in ex.params.get("phase_sequence", [])
    )
    stem_key = stem(key)
    command = [
        args.blender,
        "-b",
        "-t",
        "1" if transfer else "6",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(HERE / "run_blender.py"),
        "--",
        "--key",
        key,
        "--data",
        str(args.data),
        "--body",
        str(args.body),
        "--out",
        str(args.out),
    ]
    if getattr(args, "camera_plan", None):
        command.extend(["--camera-plan", str(args.camera_plan.resolve())])
    if getattr(args, "loading", None):
        command.extend(["--loading", args.loading])
    if args.check_only:
        command.append("--check-only")
    subprocess.run(command, check=True)
    folder = args.out / stem_key
    path = folder / "qa-report.json"
    report = json.loads(path.read_text(encoding="utf8"))
    if args.check_only:
        return report
    start = perf_counter()
    encode(folder, stem_key)
    teaching_clip(folder, stem_key, report, ex.steps)
    if (folder / "background-before.png").exists():
        background_sheet(folder)
    report["encode_seconds"] = round(perf_counter() - start, 2)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    select = cli.add_mutually_exclusive_group(required=True)
    select.add_argument("--key")
    select.add_argument("--batch", type=int)
    for path in ("data", "body", "out"):
        cli.add_argument("--" + path, required=True, type=Path)
    cli.add_argument("--blender", default="blender")
    cli.add_argument("--review-dir", type=Path)
    cli.add_argument("--base", default="main")
    cli.add_argument(
        "--camera-plan",
        type=Path,
        help="Optional external key-to-camera mapping for reviewed shots",
    )
    cli.add_argument("--check-only", action="store_true")
    cli.add_argument(
        "--loading",
        choices=("plate_loaded", "cable_stack"),
        help="Supplementary equipment render for an unqualified machine; use a separate output directory",
    )
    args = cli.parse_args()
    if args.loading and args.key is None:
        cli.error("--loading requires --key")
    args.out = args.out.resolve()
    production = args.batch is not None and not args.check_only
    if production and not args.review_dir:
        cli.error(
            "Batch delivery requires --review-dir with previous.json and decisions.json"
        )
    if args.out.is_relative_to(HERE.parents[2]):
        cli.error("Output must be outside the checkout")
    if production:
        (args.out / f"machine-batch-{args.batch:03}.json").unlink(missing_ok=True)
    data = Handoff(args.data)
    keys = data.batch(args.batch) if args.batch is not None else [args.key]
    records, failures = [], []
    for key in keys:
        started = time_ns()
        try:
            data.exercise(key)
            records.append(run(key, args, data))
        except (
            ValueError,
            KeyError,
            AssertionError,
            OSError,
            subprocess.CalledProcessError,
        ) as error:
            failure = {"key": key, "error": str(error), "violations": []}
            try:
                report = args.out / stem(key) / "qa-report.json"
            except ValueError:
                print(f"{key}: {error}", file=sys.stderr)
                failures.append(failure)
                continue
            if report.exists() and report.stat().st_mtime_ns >= started:
                failure["violations"] = json.loads(report.read_text(encoding="utf8"))[
                    "violations"
                ]
            failures.append(failure)
            print(f"{key}: {error}", file=sys.stderr)
    if args.batch is not None:
        name = f"batch-{args.batch:03}"
        args.out.mkdir(parents=True, exist_ok=True)
        summary = {
            "batch": args.batch,
            "passed": [r["exercise"] for r in records],
            "failures": failures,
            "checks": {
                r["exercise"]: {
                    "summary": r["summary"],
                    "defaults": r["defaults"],
                    "deferred": r["deferred"],
                    "violations": r["violations"],
                }
                for r in records
            },
        }
        (args.out / (name + ".json")).write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8"
        )
        if records and not args.check_only:
            sheet(args.out, records, name + ".png", f"杠迹 · 第 {args.batch:03} 批")
        if production:
            from verify_batch import verify

            if not verify(
                data, args.batch, args.out, summary, args.review_dir, args.base
            ):
                raise SystemExit(1)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
