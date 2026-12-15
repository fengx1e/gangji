"""Validate a complete 90-frame scene before any Eevee render."""

import argparse
import json
import shutil
import sys
from pathlib import Path
from time import perf_counter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "motion-v1"), str(HERE.parent / "body-v3")]

import bpy
import lat
import studio
from framing import apply_camera, read_camera
from inputs import Handoff, stem


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", required=True)
    for path in ("data", "body", "out"):
        cli.add_argument("--" + path, required=True, type=Path)
    scope = cli.add_mutually_exclusive_group()
    scope.add_argument("--check-only", action="store_true")
    scope.add_argument(
        "--proof-only",
        action="store_true",
        help="Re-evaluate 90 poses and material states and render only the three stills into an empty folder",
    )
    cli.add_argument("--camera-plan", type=Path)
    cli.add_argument("--loading", choices=("plate_loaded", "cable_stack"))
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.out.resolve().is_relative_to(HERE.parents[2]):
        raise ValueError("Output must be outside the checkout")
    ex = Handoff(args.data).exercise(args.key)
    if args.loading:
        from dataclasses import replace

        if ex.params.get("equipment") not in ("lever",) or ex.params.get(
            "resistance"
        ) not in ("plate_loaded", "cable_stack"):
            raise ValueError(
                "Only dual-loading fixed machines support a second resistance assembly"
            )
        ex = replace(ex, params={**ex.params, "resistance": args.loading})
    shot = read_camera(args.camera_plan, ex.key)
    out = args.out.resolve() / stem(ex.key)
    if args.proof_only and out.exists() and any(out.iterdir()):
        cli.error("Use a fresh output folder for proof renders")
    out.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    scene, poser, body = studio.open_studio(args.body)
    legacy_lat = ex.motion == "高位下拉" and ex.asset_group != "cables"
    if legacy_lat:
        control, poses, shadow = lat.build(scene, poser, body, ex, out)
        side_at = lambda frame: "both"
    else:
        from upper import build

        control, poses, shadow, side_at = build(scene, poser, body, ex, out)
    apply_camera(scene, shot)
    report_path = out / "qa-report.json"
    report = json.loads(report_path.read_text(encoding="utf8"))
    report.update(
        mode="proof" if args.proof_only else "full",
        camera_override=shot,
        exercise=ex.key,
        name=ex.name,
        motion=ex.motion,
        scene=ex.scene,
        asset_group=ex.asset_group,
        weights=ex.weights,
        defaults=ex.defaults,
        params=ex.params,
        deferred=[
            k for k in ex.unused_null if ex.defaults.get(k, {}).get("value") is None
        ],
        portrayal=[side_at(f) for f in (1, 16, 31, 60, 90)],
        poses=list(poses),
        check_seconds=round(perf_counter() - start, 2),
    )
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )
    if not report["passed"] or len(report["frames"]) != 90 or report["violations"]:
        raise RuntimeError(f"{ex.key} did not pass the full geometry checks")
    if args.check_only:
        return
    render_start = perf_counter()
    disc = studio.eevee(scene, shadow)
    current = None
    report["materials"] = {}
    report["frame_sides"] = []
    report["frame_strength"] = []
    twisting = ex.params.get("core_variant") == "russian_twist"
    if twisting:
        report["opposite_strength"] = [None] * 90

    def side(frame):
        nonlocal current
        if ex.params.get("phase_variant") == "bound":
            disc.location.x = poser.bone_world_head("root").x
        if ex.params.get("step_direction") == "forward" and ex.motion == "蹬地跳跃":
            disc.location.y = poser.bone_world_head("root").y - 0.041
        which = side_at(frame)
        if current != which:
            old = body.data.materials[0]
            studio.material(body, ex, which)
            report["materials"][which] = studio.highlight_signature(body)
            if old.users == 0:
                bpy.data.materials.remove(old)
            current = which
        if ex.params.get("limb_mode") == "alternating":
            travel = float(control["travel"])
            if twisting:
                active, other = studio.twist_strength(body, which, travel)
                report["opposite_strength"][frame - 1] = other
                return active
            x = min(1.0, abs(travel) / 0.21)
            if (
                ex.params.get("step_direction") == "walking"
                or (ex.motion == "踝部屈伸" and ex.params.get("cycle") == "eccentric")
                or ex.params.get("phase_variant") == "bound"
                or (
                    ex.motion == "卷腹"
                    and ex.params.get("upper_variant") == "cross_body"
                )
            ):
                # A gait is a forward clock, not a signed movement amplitude.
                x = min(1.0, min(abs(travel - t) for t in (0.0, 0.5, 1.0)) / 0.082)
            if ex.params.get("core_variant") == "straight_leg_raise" and ex.params.get(
                "foot_contact"
            ) in ("airborne", "scissor"):
                x = abs(travel)
            return studio.highlight_strength(body, which, x * x * (3 - 2 * x))
        return 1.0

    if legacy_lat and not args.proof_only:
        side(16)
        lat.compare_background(scene, out)
    frames = out / "frames"
    if not args.proof_only:
        frames.mkdir(exist_ok=True)
    seen = {}
    for f in range(1, 91):
        scene.frame_set(f)
        strength = side(f)
        report["frame_sides"].append(current)
        report["frame_strength"].append(strength)
        if args.proof_only:
            continue
        surface = report["frames"][f - 1].get("surface_sha256")
        opposite = report.get("opposite_strength")
        code = (
            float(control["travel"]),
            current,
            strength,
            opposite[f - 1] if opposite is not None else None,
            surface or f,
        )
        file = frames / f"{f:03}.png"
        if code not in seen:
            studio.render_raw(scene, file, 720)
            studio.composite(file, studio.BRIGHT)
            seen[code] = file
        else:
            shutil.copyfile(seen[code], file)
    for label, f in zip(("start", "middle", "end"), poses, strict=True):
        scene.frame_set(f)
        side(f)
        file = out / f"{stem(ex.key)}-{label}.png"
        studio.render_raw(scene, file, 1024)
        studio.composite(file, studio.BRIGHT)
    report["render_seconds"] = round(perf_counter() - render_start, 2)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    main()
