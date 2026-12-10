"""Render a prepared exercise scene and package its GIF for Android import."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
CATALOG = HERE.parents[1] / "android/src/main/assets/catalog.js"
TARGET_BYTES = 500_000
MAX_BYTES = 2_000_000
MUSCLES = (
    "chest", "triceps", "deltoids", "abs", "upper-back", "biceps",
    "forearm", "quadriceps", "gluteal", "hamstring", "calves", "lower-back",
    "trapezius", "obliques", "adductors", "neck", "tibialis",
)


def catalog_weights(key):
    text = CATALOG.read_text(encoding="utf-8-sig")
    start = re.search(r"window\.EXERCISE_LIST\s*=\s*", text)
    if not start:
        raise ValueError(f"EXERCISE_LIST is missing from {CATALOG}")
    exercises, _ = json.JSONDecoder().raw_decode(text, start.end())
    for exercise in exercises:
        if exercise["k"] == key:
            weights = exercise.get("m") or {}
            for name, weight in weights.items():
                if name not in MUSCLES or weight not in {0, 0.5, 0.75, 1}:
                    raise ValueError(f"{key}: unexpected muscle weight {name}={weight!r}")
            return weights
    raise ValueError(f"Unknown exercise key: {key}")


def apply_weights(mesh, weights):
    strengths = [0.0] * len(mesh.vertices)
    coverage = [0.0] * len(mesh.vertices)
    for name, weight in weights.items():
        for index, mask in enumerate(mesh.attributes[name].data):
            if mask.value * weight > coverage[index] * strengths[index]:
                coverage[index], strengths[index] = mask.value, weight
    for name, values in (("muscle-strength", strengths), ("muscle-coverage", coverage)):
        attribute = mesh.attributes.get(name)
        if attribute is None:
            attribute = mesh.attributes.new(name, "FLOAT", "POINT")
        attribute.data.foreach_set("value", values)


def configure_scene(spec_file):
    """Runs inside Blender, including when the add-on used to build the rig is absent."""
    import bpy

    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    scene = bpy.context.scene
    if scene.get("exercise_key") != spec["key"]:
        raise ValueError(f"The scene does not match {spec['key']}")
    apply_weights(bpy.data.objects["Mannequin · CC0 mesh"].data, spec["weights"])
    if spec["engine"]:
        scene.render.engine = spec["engine"]
        if spec["engine"] == "CYCLES":
            scene.cycles.samples = 16
            scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if spec["previews"]:
        scene.render.resolution_x = scene.render.resolution_y = 1080
        for label, frame in (("top", scene.frame_start), ("bottom", scene["bottom_frame"])):
            scene.frame_set(frame)
            scene.render.filepath = str(Path(spec["out"]) / f"{spec['number']}-{label}.png")
            bpy.ops.render.render(write_still=True)
    if spec["animation"]:
        scene.render.resolution_x = scene.render.resolution_y = 360
        scratch = Path(spec["scratch"])
        scene.render.filepath = str(scratch / "frame-")
        bpy.ops.render.render(animation=True)
        if scene.get("hold_at_seam"):
            # Eevee can vary a static frame slightly after the preceding pose changes.
            first = scratch / f"frame-{scene.frame_start:04d}.png"
            for frame in scene["hold_at_seam"]:
                shutil.copyfile(first, scratch / f"frame-{frame:04d}.png")


def encode_gif(ffmpeg, scratch, output):
    candidate = scratch / "candidate.gif"
    best = scratch / "best.gif"
    for colors, dither in ((128, "bayer:bayer_scale=4"), (96, "bayer:bayer_scale=5"), (64, "none"), (48, "none")):
        filters = (
            f"split[gif][colors];[colors]palettegen=stats_mode=diff:max_colors={colors}[palette];"
            f"[gif][palette]paletteuse=dither={dither}:diff_mode=rectangle"
        )
        subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "15",
             "-i", str(scratch / "frame-%04d.png"), "-filter_complex_threads", "1",
             "-filter_complex", filters, "-loop", "0", str(candidate)],
            check=True,
        )
        if not best.exists() or candidate.stat().st_size < best.stat().st_size:
            candidate.replace(best)
        if best.stat().st_size <= TARGET_BYTES:
            break
    if best.stat().st_size > MAX_BYTES:
        raise ValueError(f"GIF exceeds {MAX_BYTES:,} bytes even with the smallest palette")
    best.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", choices=["ex_0025"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--engine", choices=["BLENDER_EEVEE_NEXT", "CYCLES"])
    parser.add_argument("--previews-only", action="store_true")
    parser.add_argument("--gif-only", action="store_true")
    args = parser.parse_args()
    if args.previews_only and args.gif_only:
        parser.error("Choose at most one of --previews-only and --gif-only")

    weights = catalog_weights(args.key)
    output_dir = args.out.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    number = args.key.removeprefix("ex_")
    with tempfile.TemporaryDirectory(prefix=".render-", dir=output_dir) as directory:
        scratch = Path(directory)
        spec = scratch / "spec.json"
        spec.write_text(json.dumps({
            "key": args.key, "number": number, "weights": weights, "engine": args.engine,
            "previews": not args.gif_only, "animation": not args.previews_only,
            "out": str(output_dir), "scratch": directory,
        }), encoding="utf-8")
        subprocess.run(
            [args.blender, "-b", "-t", "8", "--factory-startup", str(HERE / f"{args.key}.blend"),
             "--python-exit-code", "1", "--python", str(Path(__file__).resolve()), "--", str(spec)],
            check=True,
        )
        if not args.previews_only:
            gif = scratch / f"{number}.gif"
            bundle = scratch / f"{number}-import.zip"
            encode_gif(args.ffmpeg, scratch, gif)
            with ZipFile(bundle, "w", compression=ZIP_STORED) as archive:
                archive.write(gif, f"media/{gif.name}")
            bundle.replace(output_dir / bundle.name)
            gif = gif.replace(output_dir / gif.name)
            print(f"{gif}: {gif.stat().st_size:,} bytes")


if __name__ == "__main__":
    if "--" in sys.argv:
        configure_scene(Path(sys.argv[sys.argv.index("--") + 1]))
    else:
        main()
