"""Build the 7-row Round 3 (V2) comparison sheet and labeled 23-Region ID Atlas.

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
    ("01_shape_only", "1. 新体型（MPFB 原生宏参数 + 局部肌肉修改器，无高亮、无线条）"),
    ("02_region_id", "2. 23 区彩色分区 ID 图（含新增 serratus-anterior 前锯肌 & hip-flexors 髋屈肌）"),
    ("03_lines_only", "3. 两级线条（仅一级 23 区边界线 + 二级解剖细节线，无高亮）"),
    ("04_cycles_bench", "4. Cycles 棚拍版 · 卧推高亮（chest 1.0 / deltoid-anterior 0.5 / triceps 0.5）"),
    ("05_cycles_pulldown", "5. Cycles 棚拍版 · 高位下拉高亮（lats 1.0 / biceps 0.5）"),
    ("06_eevee_bench", "6. Eevee 卡通版 · 卧推高亮（提亮底灰 + 3 阶明暗 + 两级线条）"),
    ("07_eevee_pulldown", "7. Eevee 卡通版 · 高位下拉高亮（提亮底灰 + 3 阶明暗 + 两级线条）"),
]

# Explicit clean Front vs Back assignment so every one of the 23 regions is clearly labeled once (or on both if lateral)
FRONT_REGIONS = [
    "neck", "trapezius", "deltoid-anterior", "deltoid-lateral", "chest",
    "biceps", "serratus-anterior", "abs", "obliques", "forearm",
    "hip-flexors", "glute-medius", "quadriceps", "adductors", "tibialis",
]
BACK_REGIONS = [
    "trapezius", "deltoid-posterior", "deltoid-lateral", "rhomboids", "triceps",
    "lats", "lower-back", "forearm", "glute-medius", "gluteal",
    "hamstring", "calves",
]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_labeled_panel(base_img, anchors_dict, region_list, panel_title, sz=1024):
    """Draw non-overlapping left/right callout leader lines & color badges for a view panel."""
    margin_l = 305
    margin_r = 305
    top_h = 44
    pw = margin_l + sz + margin_r
    ph = top_h + sz
    canvas = Image.new("RGB", (pw, ph), (242, 241, 238))
    draw = ImageDraw.Draw(canvas)

    font_title = load_font(22)
    font_lbl = load_font(17)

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
                bx0, bx1 = 10, margin_l - 22
                elbow_x = bx1 + 14
                draw.line([(bx1, ly), (elbow_x, ly), (ax, ay)], fill=(70, 74, 82), width=2)
            else:
                bx0, bx1 = margin_l + sz + 22, pw - 10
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
        draw.rectangle([pad, y0, W_END := (w - pad), y0 + hdr_h], fill=(40, 45, 55))
        draw.text((pad + 10, y0 + max(4, (hdr_h - 24) // 2)), label, fill=(255, 255, 255), font=font_hdr)
        for ci, view in enumerate(("front", "back", "three_quarter")):
            im = Image.open(out_dir / f"{prefix}_{view}.png").convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
            sheet.paste(im, (pad + ci * (cell + pad), y0 + hdr_h))

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst_path, optimize=True)
    print(f"Saved {dst_path} ({dst_path.stat().st_size / 1024:.1f} KB)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--repo-sheet", type=Path, default=None)
    parser.add_argument("--repo-atlas", type=Path, default=None)
    args = parser.parse_args()
    out_dir = args.dir.resolve()

    build_master_sheet(out_dir, out_dir / "body-v3-comparison-sheet.png", cell=440)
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
