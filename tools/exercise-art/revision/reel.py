"""Render a short review loop from four already verified app animations."""
from contextlib import ExitStack
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw, ImageFont
from evidence import ART, REV, read
from drive_check import require


def reel(name, tiles):
    manifest = read(REV / "current-media.json")
    files = []
    w, gap, bar = 296, 8, 43
    font = ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/msyhbd.ttc"), 18)
    base = Image.new("RGB", (2*w+3*gap, 2*(bar+w)+gap), "#141b20")
    letters = ImageDraw.Draw(base)
    for i, (k, version, label) in enumerate(tiles):
        record = manifest[k]
        media = read(REV/"secondary.json")[k] if version == "secondary" else record[version]
        folder = (ART / media).resolve()
        require(record["revised"] and folder.name == k and folder.is_relative_to(ART), k)
        x, y = gap+(i % 2)*(w+gap), (i // 2)*(w+bar)
        letters.text((x+5, y+9), label, font=font, fill="#d4fa9b")
        files.append((folder / (k+"-360.webp"), x, y+bar))
    pictures = []
    with ExitStack() as stack:
        inputs = [(stack.enter_context(Image.open(p)), x, y) for p, x, y in files]
        for f in range(90):
            surface = base.copy()
            for stream, x, y in inputs:
                require(stream.n_frames == 90 and stream.size == (360, 360), "Unexpected app profile")
                stream.seek(f)
                surface.paste(stream.convert("RGB").resize((w, w), Image.Resampling.LANCZOS), (x, y))
            pictures.append(surface)
    require(pictures[0].tobytes() == pictures[-1].tobytes(), "Open loop")
    durations = [round((i+1)*1000/30) - round(i*1000/30) for i in range(90)]
    output = REV / (name+".webp")
    pictures[0].save(output, save_all=True, append_images=pictures[1:], duration=durations,
                     loop=0, method=4, quality=73)
    with Image.open(output) as movie:
        require(movie.info["loop"] == 0 and movie.n_frames > 1, name)
        duration = 0
        for f in range(movie.n_frames):
            movie.seek(f)
            movie.load()
            duration += movie.info["duration"]
        require(duration == 3000, name)
        print(name, movie.size, duration, "ms", output.stat().st_size, "bytes")


if __name__ == "__main__":
    reel("器械联动", [
        ("machine-chest-press", "primary", "器械推胸    /    侧置单组插片"),
        ("machine-neutral-row", "primary", "对握划船    /    胸托和摆臂"),
        ("single-leg-press", "alternative", "单腿腿举    /    上悬踏板"),
        ("ex_0007", "primary", "交替下拉    /    共用配重"),
    ])
    reel("结构区分", [
        ("hammer-strength-v-squat", "primary", "V 字深蹲    /    低位转轴"),
        ("pendulum-squat-v-squat", "primary", "钟摆深蹲    /    高位转轴"),
        ("machine-face-pulls", "primary", "绳索面拉    /    单立柱"),
        ("cable-pec-fly", "primary", "绳索夹胸    /    双滑轮龙门架"),
    ])
