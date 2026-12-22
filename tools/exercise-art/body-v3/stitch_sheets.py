"""Build the 7-row Round 3 (V3) comparison sheet and labeled 23-Region ID Atlas.

Rows of the Master Comparison Sheet:
  1. 新体型（仅 MPFB 原生宏参数 + 局部肌肉修改器，无高亮、无线条）
  2. 23 区彩色分区 ID 图（每区独立配色 + 一级边界线）
  3. 两级线条（仅一级 23 区边界线 + 二级解剖细节线，无高亮）
  4. Cycles 棚拍版 · 卧推高亮（chest 1.0 / deltoid-anterior 0.5 / triceps 0.5）
  5. Cycles 棚拍版 · 高位下拉高亮（lats 1.0 / biceps 0.5）
  6. Eevee 卡通版 · 卧推高亮（提亮底灰 + 3 阶平面矢量明暗）
  7. Eevee 卡通版 · 高位下拉高亮（提亮底灰 + 3 阶平面矢量明暗）

Also produces `body-v3-region-id-atlas.png`: High-res Front + Back 23-region ID chart
with non-overlapping leader callouts and color swatches naming all 23 canonical regions!
"""

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(sz=20):
    for p in (
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


ROWS = [
    ("01_shape_only", "01    体型   /   MPFB 原生形态，纯灰模"),
    ("02_region_id", "02    23 个肌肉分区   /   左右独立"),
    ("03_lines_only", "03    线条   /   肌群边界与内部细节"),
    ("04_cycles_bench", "04    Cycles 棚拍   /   胸大肌、三角肌前束、肱三头肌"),
    ("05_cycles_pulldown", "05    Cycles 棚拍   /   背阔肌、肱二头肌"),
    ("06_eevee_bench", "06    Eevee 三阶明暗   /   胸大肌、三角肌前束、肱三头肌"),
    ("07_eevee_pulldown", "07    Eevee 三阶明暗   /   背阔肌、肱二头肌"),
]

# Explicit clean Front vs Back assignment so every one of the 23 regions is clearly labeled once (or on both if lateral)
FRONT_REGIONS = [
    "neck", "deltoid-anterior", "deltoid-lateral", "chest",
    "biceps", "serratus-anterior", "abs", "obliques", "forearm",
    "hip-flexors", "quadriceps", "adductors", "tibialis",
]
BACK_REGIONS = [
    "trapezius", "deltoid-posterior", "rhomboids", "triceps",
    "lats", "lower-back", "glute-medius", "gluteal",
    "hamstring", "calves",
]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_labeled_panel(base_img, anchors_dict, region_list, panel_title, sz=1024):
    """Draw non-overlapping left/right callout leader lines & color badges for a view panel."""
    margin_l = 132
    margin_r = 132
    top_h = 44
    pw = margin_l + sz + margin_r
    ph = top_h + sz
    canvas = Image.new("RGB", (pw, ph), (242, 241, 238))
    draw = ImageDraw.Draw(canvas)

    font_title = load_font(22)
    font_lbl = load_font(15)

    draw.rectangle([0, 0, pw, top_h], fill=(34, 39, 48))
    draw.text((16, 9), panel_title, fill=(255, 255, 255), font=font_title)
    canvas.paste(base_img.resize((sz, sz), Image.Resampling.LANCZOS), (margin_l, top_h))

    # Split regions cleanly into Left-side callouts (even indices) and Right-side callouts (odd indices) sorted by Y!
    items = []
    for rname in region_list:
        if rname not in anchors_dict:
            continue
        info = anchors_dict[rname]
        ax = margin_l + info["u"] * sz
        ay = top_h + info["v"] * sz
        items.append((ay, ax, rname, info["zh"], info["hex"]))
    items.sort(key=lambda t: t[0])

    left_items = []
    right_items = []
    for idx, it in enumerate(items):
        # Alternate left/right cleanly (mirroring anchor X for left-side callouts since body is L/R symmetric!)
        if idx % 2 == 0:
            ay, ax, rname, zh, hx = it
            # Mirror X across center of panel so left callouts point cleanly to the left half of the figure!
            cx = margin_l + sz * 0.5
            ax_l = cx - abs(ax - cx)
            left_items.append((ay, ax_l, rname, zh, hx))
        else:
            ay, ax, rname, zh, hx = it
            cx = margin_l + sz * 0.5
            ax_r = cx + abs(ax - cx)
            right_items.append((ay, ax_r, rname, zh, hx))

    def layout_column(col_items, is_left):
        if not col_items:
            return
        min_gap = 46
        ys = [it[0] for it in col_items]
        # Relax Y spacing downwards then upwards to eliminate any overlap
        ys[0] = max(top_h + 36, ys[0])
        for i in range(1, len(ys)):
            if ys[i] - ys[i - 1] < min_gap:
                ys[i] = ys[i - 1] + min_gap
        if ys[-1] > ph - 30:
            shift = ys[-1] - (ph - 30)
            ys = [y - shift for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                if ys[i + 1] - ys[i] < min_gap:
                    ys[i] = ys[i + 1] - min_gap

        for (ay, ax, rname, zh, hx), ly in zip(col_items, ys):
            col = hex_to_rgb(hx)
            label_txt = f"{zh} ({rname})"
            if is_left:
                bx0, bx1 = 12, margin_l + 143
                elbow_x = bx1 + 14
                draw.line([(bx1, ly), (elbow_x, ly), (ax, ay)], fill=(70, 74, 82), width=2)
            else:
                bx0, bx1 = margin_l + sz - 143, pw - 12
                elbow_x = bx0 - 14
                draw.line([(bx0, ly), (elbow_x, ly), (ax, ay)], fill=(70, 74, 82), width=2)

            # Anchor dot on body
            draw.ellipse([ax - 4, ay - 4, ax + 4, ay + 4], fill=col, outline=(30, 30, 30), width=1)
            # Label pill box with color swatch
            draw.rounded_rectangle([bx0, ly - 15, bx1, ly + 15], radius=5, fill=(255, 255, 255), outline=(180, 180, 176), width=1)
            draw.rectangle([bx0 + 6, ly - 8, bx0 + 22, ly + 8], fill=col, outline=(60, 60, 60), width=1)
            draw.text((bx0 + 28, ly - 10), label_txt, fill=(30, 34, 42), font=font_lbl)

    layout_column(left_items, is_left=True)
    layout_column(right_items, is_left=False)
    return canvas


def build_region_id_atlas(out_dir):
    anchors = json.loads((out_dir / "region_labels_2d.json").read_text(encoding="utf-8"))
    f_img = Image.open(out_dir / "02_region_id_front.png").convert("RGB")
    b_img = Image.open(out_dir / "02_region_id_back.png").convert("RGB")

    p_front = draw_labeled_panel(f_img, anchors["front"], FRONT_REGIONS, "正面 Front — 23 区解剖分区 ID（含前锯肌、髋屈肌）", sz=900)
    p_back = draw_labeled_panel(b_img, anchors["back"], BACK_REGIONS, "背面 Back — 23 区解剖分区 ID（含菱形肌、背阔肌、臀中肌）", sz=900)

    gap = 12
    atlas = Image.new("RGB", (p_front.width + p_back.width + gap, p_front.height), (220, 219, 215))
    atlas.paste(p_front, (0, 0))
    atlas.paste(p_back, (p_front.width + gap, 0))
    dst = out_dir / "body-v3-region-id-atlas.png"
    atlas.save(dst, optimize=True)
    print(f"Saved 23-region labeled atlas: {dst} ({dst.stat().st_size / 1024:.1f} KB)")
    return dst


def build_master_sheet(out_dir, dst_path, cell=440):
    font_hdr = load_font(max(16, int(cell * 0.048)))
    font_sub = load_font(max(14, int(cell * 0.040)))
    hdr_h = max(28, int(cell * 0.086))
    top_h = max(28, int(cell * 0.082))
    pad = 6
    w = cell * 3 + pad * 4
    h = top_h + len(ROWS) * (cell + hdr_h + pad) + pad

    sheet = Image.new("RGB", (w, h), (226, 225, 222))
    draw = ImageDraw.Draw(sheet)
    draw.rectangle([0, 0, w, top_h], fill=(26, 30, 38))
    for ci, col_title in enumerate(("正面 Front (95mm)", "背面 Back (95mm)", "3/4 侧面 Three-Quarter (95mm)")):
        x0 = pad + ci * (cell + pad)
        draw.text((x0 + 10, max(4, (top_h - 20) // 2)), col_title, fill=(242, 241, 238), font=font_sub)

    for ri, (prefix, label) in enumerate(ROWS):
        y0 = top_h + pad + ri * (cell + hdr_h + pad)
        draw.rectangle([pad, y0, w - pad, y0 + hdr_h], fill=(40, 45, 55))
        draw.text((pad + 10, y0 + max(4, (hdr_h - 24) // 2)), label, fill=(255, 255, 255), font=font_hdr)
        for ci, view in enumerate(("front", "back", "three_quarter")):
            im = Image.open(out_dir / f"{prefix}_{view}.png").convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
            sheet.paste(im, (pad + ci * (cell + pad), y0 + hdr_h))

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst_path, optimize=True)
    print(f"Saved {dst_path} ({dst_path.stat().st_size / 1024:.1f} KB)")


def build_reviews(out_dir, previous):
    """Same focal length and pixel crop in both revisions. No independent rescaling."""
    bg, ink, muted, accent = "#F2F1EE", "#20282B", "#565D60", "#C74132"

    def strip(file, title, subtitle, items, bounds, scale=1.0):
        w, h = round((bounds[2] - bounds[0]) * scale), round((bounds[3] - bounds[1]) * scale)
        sheet = Image.new("RGB", (w * len(items), 136 + h), bg)
        pen = ImageDraw.Draw(sheet)
        pen.rectangle((28, 25, 33, 55), fill=accent)
        pen.text((48, 16), title, font=load_font(30), fill=ink)
        pen.text((47, 62), subtitle, font=load_font(18), fill=muted)
        pen.line((28, 102, sheet.width - 28, 102), fill="#CFCECB", width=1)
        for i, (directory, prefix, label, color) in enumerate(items):
            frame = Image.open(directory / f"{prefix}.png").convert("RGB")
            box = tuple(round(a * frame.width / 1024) for a in bounds)
            tile = frame.crop(box).resize((w, h), Image.Resampling.LANCZOS)
            sheet.paste(tile, (i * w, 136))
            pen.text((i * w + w / 2, 120), label, anchor="mm", font=load_font(19), fill=color)
            if i:
                pen.line((i * w, 112, i * w, sheet.height - 20), fill="#DAD9D5")
        sheet.save(out_dir / file, optimize=True)

    views = [("front", "正面"), ("back", "背面"), ("three_quarter", "斜侧")]
    strip("body-v3-lines.png", "来硬的    /    人体研究   03", "两级分区线   ·   无高亮   ·   95 mm",
          [(out_dir, f"03_lines_only_{view}", name, ink) for view, name in views], (242, 86, 782, 988))
    strip("body-v3-single-side.png", "0192    /    单侧高亮",
          "三角肌中束  1.0      斜方肌  0.5      ·      左右以人体自身为准",
          [(out_dir, f"08_0192_{s}_{view}", f"{name}   /   {label}", ink)
           for s, label in (("L", "左侧"), ("R", "右侧")) for view, name in views[:2]],
          (330, 103, 694, 426), 1.4)
    # Each cell is a complete 360 px frame, at the same scale as a phone preview.
    compact = Image.new("RGB", (720, 832), bg)
    pen = ImageDraw.Draw(compact)
    for row, (label, anterior, posterior) in enumerate((
            ("Cycles   /   棚拍", "04_cycles_bench", "05_cycles_pulldown"),
            ("Eevee   /   三阶明暗", "06_eevee_bench", "07_eevee_pulldown"))):
        y = 416 * row
        pen.rectangle((0, y, 719, y + 55), fill="#252B30")
        pen.text((20, y + 14), label, font=load_font(19), fill=bg)
        pen.text((700, y + 28), "360 × 360", font=load_font(16), fill="#CED2D3", anchor="rm")
        for col, prefix in enumerate((anterior + "_three_quarter", posterior + "_back")):
            with Image.open(out_dir / (prefix + ".png")) as im:
                compact.paste(im.convert("RGB").resize((360, 360), Image.Resampling.LANCZOS), (360 * col, y + 56))
    compact.save(out_dir / "body-v3-360.png", optimize=True)
    if previous:
        for key, title, crop in [("03_lines_only", "体型与分区线", (260, 92, 764, 990)),
                                  ("02_region_id", "肌群分区", (311, 192, 713, 735))]:
            strip(f"body-v3-v2-vs-v3-{key}.png", f"来硬的    /    {title}",
                  "同一站姿与机位   ·   每组左为上一版，右为本轮",
                  [(d, f"{key}_{view}", f"{name}   /   {tag}", c)
                   for view, name in views[:2]
                   for d, tag, c in ((previous, "V2", muted), (out_dir, "V3", accent))], crop)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--previous", type=Path, help="Optional V2 render directory for silhouette comparison")
    parser.add_argument("--repo-sheet", type=Path, default=None)
    parser.add_argument("--repo-atlas", type=Path, default=None)
    args = parser.parse_args()
    out_dir = args.dir.resolve()

    build_master_sheet(out_dir, out_dir / "body-v3-comparison-sheet.png", cell=560)
    build_reviews(out_dir, args.previous)
    atlas_src = build_region_id_atlas(out_dir)

    if args.repo_sheet is not None:
        tmp = out_dir / "_tmp_repo_sheet.png"
        build_master_sheet(out_dir, tmp, cell=320)
        im = Image.open(tmp).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT)
        args.repo_sheet.parent.mkdir(parents=True, exist_ok=True)
        im.save(args.repo_sheet, optimize=True)
        tmp.unlink(missing_ok=True)
        print(f"Saved compressed repo review sheet: {args.repo_sheet} ({args.repo_sheet.stat().st_size / 1024:.1f} KB)")

    if args.repo_atlas is not None:
        im = Image.open(atlas_src).convert("RGB")
        im = im.resize((1600, int(1600 * im.height / im.width)), Image.Resampling.LANCZOS)
        im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
        args.repo_atlas.parent.mkdir(parents=True, exist_ok=True)
        im.save(args.repo_atlas, optimize=True)
        print(f"Saved compressed repo region atlas: {args.repo_atlas} ({args.repo_atlas.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
