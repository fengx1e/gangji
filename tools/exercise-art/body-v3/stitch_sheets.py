"""Build labeled comparison sheets from rendered 1024x1024 Body V3 studio PNGs.

Usage:
    python tools/exercise-art/body-v3/stitch_sheets.py \
        --dir "D:/Documents/ChatGPT/exercise-art-preview/body-v3" \
        --repo-sheet "tools/exercise-art/body-v3/body-v3-comparison-preview.png"
"""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(sz=22):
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
    ("00_baseline", "0. 现状（旧版坐标鼓包 + 法线/肌纤维 + 详细头部）"),
    ("01_mpfb_clean", "1. 步骤 1：纯 CC0 MPFB 基础人体（原生宏参数 + 2级细分）"),
    ("02a_denoise_no_normal", "2a. 步骤 1+2：去噪（无肌纤维/无深沟/关闭法线）"),
    ("02b_denoise_soft_normal", "2b. 步骤 1+2：去噪（无肌纤维/无深沟 + 柔化法线 0.14）"),
    ("03a_v3_bench", "3a. 步骤 1+2+3：3D分区线+肌块渐变（卧推：胸1.0 / 前束0.5 / 三头0.5）"),
    ("03b_v3_pulldown", "3b. 步骤 1+2+3：3D分区线+肌块渐变（高位下拉：背阔1.0 / 二头0.5）"),
    ("04_eevee_cel", "4. Eevee 卡通版（3 阶平面矢量明暗 + 3D分区线）"),
]


def build_master_sheet(out_dir, dst_path, cell=440):
    font_hdr = load_font(max(16, int(cell * 0.05)))
    font_sub = load_font(max(14, int(cell * 0.041)))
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


def build_head_and_normal_sheets(out_dir):
    font_sub = load_font(18)

    # Head comparison sheet
    hc = 480
    hw, hh = hc * 2 + 18, hc * 2 + 96
    hsheet = Image.new("RGB", (hw, hh), (226, 225, 222))
    hdraw = ImageDraw.Draw(hsheet)
    for ri, (prefix, label) in enumerate([
        ("05_head_minimal", "简洁人偶头（光滑形体、柔和五官起伏、无头发眉毛）"),
        ("05_head_detailed", "现有详细头（短发 + 眉毛 + 眼球 + 五官轮廓）"),
    ]):
        y0 = 6 + ri * (hc + 44)
        hdraw.rectangle([6, y0, hw - 6, y0 + 38], fill=(40, 45, 55))
        hdraw.text((16, y0 + 7), label, fill=(255, 255, 255), font=font_sub)
        for ci, view in enumerate(("head_front", "head_34")):
            im = Image.open(out_dir / f"{prefix}_{view}.png").convert("RGB").resize((hc, hc), Image.Resampling.LANCZOS)
            hsheet.paste(im, (6 + ci * (hc + 6), y0 + 38))
    hdst = out_dir / "body-v3-head-compare.png"
    hsheet.save(hdst, optimize=True)
    print(f"Saved {hdst} ({hdst.stat().st_size / 1024:.1f} KB)")

    # Normal OFF vs Blurred Soft Normal (0.14) zoomed torso/arm comparison
    nc = 480
    nw, nh = nc * 2 + 18, nc * 2 + 96
    nsheet = Image.new("RGB", (nw, nh), (226, 225, 222))
    ndraw = ImageDraw.Draw(nsheet)
    for ri, (prefix, label) in enumerate([
        ("02a_denoise_no_normal", "步骤 1+2a：完全关闭法线贴图（纯光滑表面）"),
        ("02b_denoise_soft_normal", "步骤 1+2b：先模糊再叠加柔和法线（强度 0.14）"),
    ]):
        y0 = 6 + ri * (nc + 44)
        ndraw.rectangle([6, y0, nw - 6, y0 + 38], fill=(40, 45, 55))
        ndraw.text((16, y0 + 7), label, fill=(255, 255, 255), font=font_sub)
        for ci, view in enumerate(("front", "three_quarter")):
            raw = Image.open(out_dir / f"{prefix}_{view}.png").convert("RGB")
            crop = raw.crop((230, 120, 794, 684)).resize((nc, nc), Image.Resampling.LANCZOS)
            nsheet.paste(crop, (6 + ci * (nc + 6), y0 + 38))
    ndst = out_dir / "body-v3-normal-compare.png"
    nsheet.save(ndst, optimize=True)
    print(f"Saved {ndst} ({ndst.stat().st_size / 1024:.1f} KB)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--repo-sheet", type=Path, default=None, help="Optional compressed PNG sheet path for git review")
    args = parser.parse_args()
    out_dir = args.dir.resolve()
    build_master_sheet(out_dir, out_dir / "body-v3-comparison-sheet.png", cell=440)
    build_head_and_normal_sheets(out_dir)
    if args.repo_sheet is not None:
        # Compact review sheet (320px/cell -> ~450-650KB quantized PNG) suitable for committing to git
        tmp_full = out_dir / "_tmp_repo_sheet.png"
        build_master_sheet(out_dir, tmp_full, cell=320)
        im = Image.open(tmp_full).convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT)
        args.repo_sheet.parent.mkdir(parents=True, exist_ok=True)
        im.save(args.repo_sheet, optimize=True)
        tmp_full.unlink(missing_ok=True)
        print(f"Saved compressed repo review sheet: {args.repo_sheet} ({args.repo_sheet.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
