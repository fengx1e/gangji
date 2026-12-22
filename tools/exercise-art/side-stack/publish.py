"""Build an offline review page and small contact sheets from our two sets of renders."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from batch import ART, DEST, HERE, folder, read, worklist
from models import REFERENCES
from PIL import Image, ImageDraw, ImageFont


def page(parent, title, summary, rows, label="实机结构版"):
    displays = []
    for r in rows:
        item = {k: r[k] for k in ("name", "version", "key", "details", "info")}
        if "explanation" in r:
            item.update(explanation=r["explanation"], reference=r.get("reference"))
        else:
            item["reference"], item["explanation"] = REFERENCES[item["key"]]
            views = folder(worklist()[item["key"]], "views")
            if all((views / (k + ".png")).is_file() for k in ("overhead", "side")):
                item["views"] = Path(os.path.relpath(views, parent)).as_posix()
        fields = ("old", "new", "previous") if "previous" in r else ("old", "new")
        for field in fields:
            d = (ART / r[field]).resolve()
            if not d.is_relative_to(ART) or d.name != item["key"]:
                raise ValueError("Only local project renders are allowed")
            for ext in ("720.mp4", "360.webp", "start.png", "middle.png", "end.png"):
                if not (d / (r["key"] + "-" + ext)).is_file():
                    raise FileNotFoundError(d / ext)
            item[field] = Path(os.path.relpath(d, parent)).as_posix()
        displays.append(item)
    payload = json.dumps(dict(title=title, summary=summary, rows=displays, label=label), ensure_ascii=False)
    template = (HERE / "review.html").read_text(encoding="utf-8-sig")
    (parent / "index.html").write_text(template.replace("__INITIAL_DATA__", payload.replace("<", "\\u003c")),
                                        encoding="utf8")


def picture(rows, path, title, subtitle, cols=2, w=258, start=1, previous=False, label="实机结构版", left_label="原版"):
    def font(size, bold=False):
        family = "msyhbd.ttc" if bold else "msyh.ttc"
        return ImageFont.truetype(str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / family), size)

    step = w * 2 + 30
    h = w + 76
    img = Image.new("RGB", (step * cols + 14, (len(rows) + cols - 1) // cols * h + 117), "#141b20")
    canvas = ImageDraw.Draw(img)
    canvas.text((24, 13), title, font=font(30, True), fill="#cbf598")
    canvas.text((25, 60), subtitle, font=font(17), fill="#bdc9ce")
    for n, row in enumerate(rows):
        x = 22 + (n % cols) * step
        y = 103 + (n // cols) * h
        name = row["name"] + (" · 备选" if row["version"] == "备选" else "")
        f = font(18 if len(name) < 18 else 15, True)
        canvas.text((x, y), f"{n+start:02d}   {name}", fill="#f3f6fa", font=f)
        left = ("previous", "上版") if previous and row.get("previous") else ("old", left_label)
        for j, (field, text) in enumerate((left, ("new", label))):
            p = ART / row[field] / f"{row['key']}-{row.get('sample', 'end')}.png"
            xx = x + (w + 4) * j
            with Image.open(p) as art:
                img.paste(art.convert("RGB").resize((w, w), Image.Resampling.LANCZOS), (xx, y + 35))
            canvas.text((xx, y + 38 + w), text, font=font(15), fill="#cbf598" if j else "#aab9c2")
    img.save(path, quality=93, subsampling=0)


def inspection_sheet(rows, parent):
    """Show how the stack is oriented in the machine's coordinate system."""
    parts = []
    for row in rows:
        k = row["key"]
        paths = folder(worklist()[k], "views")
        source = [ART / row["new"] / f"{k}-middle.png", paths / "overhead.png", paths / "side.png"]
        if not all(p.is_file() for p in source):
            return
        parts.append((row["name"], source))

    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    strong = ImageFont.truetype(str(fonts / "msyhbd.ttc"), 25)
    small = ImageFont.truetype(str(fonts / "msyh.ttc"), 19)
    cell, step = 318, 324
    poster = Image.new("RGB", (3*step+42, len(parts)*(cell+52)+122), "#141b20")
    d = ImageDraw.Draw(poster)
    d.text((24, 19), "来硬的   /   侧置插片结构", font=strong, fill="#cbf598")
    for j, text in enumerate(("动作机位", "俯视 · 插销朝向座椅", "正侧 · 支点与座位")):
        d.text((24 + step*j, 67), text, font=small, fill="#bccacd")
    for i, (name, source) in enumerate(parts):
        y = 104 + i*(cell+52)
        d.text((24, y), f"0{i+1}   {name}", font=small, fill="#f3f6fa")
        for j, file in enumerate(source):
            with Image.open(file) as im:
                frame = im.convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
                poster.paste(frame, (24 + step*j, y+36))
    poster.save(parent / "三视图.jpg", quality=94, subsampling=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="integrated")
    parser.add_argument("--group", choices=("all", "dual", "single"), default="all")
    args = parser.parse_args()
    name = "verified.json" if args.group == "all" else f"{args.group}-verified.json"
    all_verified = DEST / args.tag / "verified.json"
    status = read(all_verified if all_verified.is_file() else DEST / args.tag / name)
    keys = set(worklist(args.group))
    rows = [r for r in status["passed"] if r["key"] in keys]
    if not status["complete"] or keys != {r["key"] for r in rows}:
        raise ValueError("Incomplete batch")
    origins = {}
    if (DEST / "outputs" / "verified.json").exists():
        origins = {r["key"]: r["new"] for r in read(DEST / "outputs" / "verified.json")["passed"]}
    names = {"cam": "左右摆臂共用一组配重", "differential": "左右手柄通过动滑轮共用配重",
             "counterweight": "助力膝垫与配重反向联动", "slide": "滑座联动侧方配重",
             "belt": "腰带经脚下滑轮连接配重", "sector": "负重臂与侧置配重联动"}
    for row in rows:
        k = row["key"]
        if k in origins and origins[k] != row["new"]:
            row["previous"] = origins[k]
        d = names[row["drive"]]
        row["info"] = f"{d}　·　配重行程 {row['stroke_mm'] / 10:.1f} cm　·　{k}"
        row["details"] = (f"90 帧通过　　最大穿入 {row['max_penetration_mm']:.2f} mm　　"
                          f"最大接触偏差 {row['max_contact_mm']:.2f} mm　　"
                          f"传动最大误差 {row['max_sync_mm']:.4f} mm")
    group_dir = DEST if args.group == "all" else DEST / args.group
    group_dir.mkdir(exist_ok=True)
    page(group_dir, "来硬的 · 固定器械复核", f"{len(rows)} 个版本　/　侧置单组　/　保留挂片与龙门架", rows)
    for i in range(0, len(rows), 6):
        picture(rows[i:i+6], group_dir / f"sheet-{i//6+1}.jpg",
                "来硬的   /   侧置单组插片", f"{i+1:02d} – {min(len(rows),i+6):02d}     左侧原版   ·   右侧实机结构版   /   相同动作时刻",
                start=i + 1)
    sample_keys = (("machine-chest-press", "machine-underhand-row", "machine-preacher-curl", "ex_0007")
                   if args.group != "single" else
                   ("machine-leg-extension", "machine-assisted-pull-up", "machine-crunch", "lying-leg-curl"))
    samples = [next(x for x in rows if x["key"] == k) for k in sample_keys]
    picture(samples, group_dir / "overview.jpg", "来硬的   /   器械结构修订",
            "左侧原版    ·    右侧实机结构版     /     均为自制成片", w=286)
    if args.group == "all":
        lookup = {r["key"]: r for r in rows}
        inspection_sheet([lookup[k] for k in ("machine-chest-press", "machine-neutral-row",
                                            "machine-hip-abduction")], group_dir)
    if all(i.get("previous") for i in samples):
        picture(samples, group_dir / "previous.jpg", "来硬的   /   配重舱和机架",
                "左侧上版    ·    右侧实机结构版     /     均为自制成片", w=286, previous=True)

if __name__ == "__main__":
    main()
