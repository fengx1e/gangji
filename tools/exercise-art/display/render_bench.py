"""Render the bench-press display study from its editable Blender scene."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile


HERE = Path(__file__).resolve().parent
SCENE = HERE / "ex_0025-display.blend"
NOTICE = HERE / "THIRD_PARTY.md"
sys.path.insert(0, str(HERE.parent))
from render import MUSCLES, catalog_weights, encode_gif


PALETTE = {
    0.5: (0.55, 0.135, 0.062, 1),   # Secondary highlight (warm coral)
    0.75: (0.36, 0.016, 0.007, 1),  # Maps to primary (2-tier rule: P3)
    1: (0.36, 0.016, 0.007, 1),     # Primary highlight (anatomical red)
}


def apply_weights(material, weights, side="both"):
    """Apply catalog or custom muscle weights with optional P3 side gating ('both', 'L', 'R')."""
    nt = material.node_tree
    brushes = {node.label: node for node in nt.nodes
               if node.type == "MIX_RGB" and node.label in MUSCLES}
    missing = set(MUSCLES).difference(brushes)
    if missing:
        raise ValueError(f"Missing muscle regions: {', '.join(sorted(missing))}")

    # Set P3 side gating weights (L / R / both)
    side_norm = (side or "both").upper()
    l_val = 1.0 if side_norm in ("BOTH", "L", "LEFT") else 0.0
    r_val = 1.0 if side_norm in ("BOTH", "R", "RIGHT") else 0.0
    for node in nt.nodes:
        if node.label == "P3 Side L weight":
            node.outputs[0].default_value = l_val
        elif node.label == "P3 Side R weight":
            node.outputs[0].default_value = r_val

    for name, brush in brushes.items():
        weight = weights.get(name, 0)
        src = brush.inputs[0].links[0].from_node
        # Unwrap P3 side-gate MULTIPLY node to reach the `<muscle> exercise strength` Map Range
        mask = src.inputs[0].links[0].from_node if src.type == "MATH" else src
        mask.inputs["To Max"].default_value = float(bool(weight))
        if weight:
            tier = 1 if weight >= 0.75 else 0.5
            brush.inputs[2].default_value = PALETTE[tier]


def make_frames(output, scratch):
    import bpy

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 42
    scene.render.fps = 20
    preferences = bpy.context.preferences.addons["cycles"].preferences
    scene.cycles.device = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            preferences.compute_device_type = backend
            preferences.refresh_devices()
        except (TypeError, RuntimeError):
            continue
        if any(device.type == backend for device in preferences.devices):
            for device in preferences.devices:
                device.use = device.type == backend
            scene.cycles.device = "GPU"
            break
    options = scene.render
    options.resolution_percentage = 100
    options.image_settings.file_format = "PNG"
    options.image_settings.color_mode = "RGB"

    skin = bpy.data.materials["Matte gray skin / catalog muscle weights"]
    apply_weights(skin, catalog_weights(scene["exercise_key"]))

    def still(frame, pixels, target):
        scene.frame_set(frame)
        options.resolution_x = options.resolution_y = pixels
        options.filepath = str(target)
        bpy.ops.render.render(write_still=True)

    scene.cycles.samples = 48
    still(scene.frame_start, 1080, output / "0025-lockout-1080.png")
    still(scene["bottom_frame"], 1080, output / "0025-chest-1080.png")
    scene.cycles.samples = 24
    for frame in range(scene.frame_start, scene.frame_end + 1):
        still(frame, 360, scratch / f"frame-{frame:04}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default="blender", help="Blender 4.5 executable or command")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("FFmpeg is required on PATH")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    gif = output / "0025.gif"
    with TemporaryDirectory(prefix=".bench-display-", dir=output) as temporary:
        scratch = Path(temporary)
        subprocess.run(
            [args.blender, "-b", str(SCENE), "--disable-autoexec", "--python-exit-code", "1",
             "--python", str(__file__), "--", str(output), str(scratch)], check=True,
        )
        encode_gif(ffmpeg, scratch, gif, fps=20)
    with ZipFile(output / "0025-import.zip", "w", compression=ZIP_STORED) as archive:
        archive.write(gif, "media/0025.gif")
        archive.write(NOTICE, "THIRD_PARTY.md")


if __name__ == "__main__":
    if "--" in sys.argv:
        make_frames(*(Path(argument) for argument in sys.argv[sys.argv.index("--") + 1:]))
    else:
        main()
