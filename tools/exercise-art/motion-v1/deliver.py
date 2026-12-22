"""Encode and verify the 90-frame H.264 / WebP loops and assemble review sheets."""

import argparse
import json
import struct
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

STYLES = ("cycles", "eevee")
POSES = (("start", "起点", 1), ("middle", "中点", 16), ("bottom", "底部", 31))
N = 90


def chunk(tag, payload):
    return tag + struct.pack("<I", len(payload)) + payload + b"\0" * (len(payload) % 2)


def u24(n):
    return n.to_bytes(3, "little")


def webp(frames, dest, size):
    """Mux independently decodable VP8 frames so even holds have 90 timestamps."""
    dims = u24(size - 1) * 2
    content = [b"WEBP", chunk(b"VP8X", b"\x02\0\0\0" + dims), chunk(b"ANIM", bytes(6))]
    for i, frame in enumerate(frames):
        if size != 720:
            frame = frame.resize((size, size), Image.Resampling.LANCZOS)
        buf = BytesIO()
        frame.save(buf, format="WEBP", quality=88 if size == 720 else 78, method=5)
        vp8 = buf.getvalue()[12:]
        if vp8[:4] != b"VP8 ":
            raise ValueError("Unexpected WebP still format")
        dt = round((i + 1) * 1000 / 30) - round(i * 1000 / 30)
        content.append(chunk(b"ANMF", bytes(6) + dims + u24(dt) + b"\x02" + vp8))
    dest.write_bytes(chunk(b"RIFF", b"".join(content)))
    with Image.open(dest) as decoded:
        assert decoded.size == (size, size) and decoded.n_frames == 90 and decoded.info["loop"] == 0
        elapsed = 0
        first = decoded.convert("RGB").tobytes()
        for i in range(decoded.n_frames):
            decoded.seek(i)
            decoded.load()
            elapsed += decoded.info["duration"]
        assert elapsed == 3000 and decoded.convert("RGB").tobytes() == first


def encode(folder):
    src = folder / "frames"
    frames = [Image.open(src / f"{f:03}.png").convert("RGB") for f in range(1, N + 1)]
    assert all(im.size == (720, 720) for im in frames)
    assert frames[0].tobytes() == frames[-1].tobytes() != frames[30].tobytes()
    video = folder / "0197-720.mp4"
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
            str(src / "%03d.png"),
            "-frames:v",
            "90",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(video),
        ],
        check=True,
    )
    info = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(video)]
        )
    )["streams"][0]
    assert (info["width"], info["height"], info["codec_name"], info["avg_frame_rate"]) == (
        720,
        720,
        "h264",
        "30/1",
    )
    assert int(info["nb_read_frames"]) == N and float(info["duration"]) == 3.0
    for size in (720, 360):
        webp(frames, folder / f"0197-{size}.webp", size)
    print(folder.name, "H.264 and WebP verified", flush=True)


def font(sz, bold=False):
    names = ["msyhbd.ttc" if bold else "msyh.ttc", "simhei.ttf"]
    for name in names:
        file = Path("C:/Windows/Fonts") / name
        if file.is_file():
            return ImageFont.truetype(str(file), sz)
    return ImageFont.truetype("NotoSansCJK-Regular.ttc", sz)


def summary(root, qa):
    s = qa["summary"]
    p = s["peak_by_penetrating_pair_mm"]
    text = [
        "来硬的 0197   ·   高位下拉   /   逐帧几何检查",
        f"通过 {s['frames']}/90 帧，检查 {s['machine_parts']} 个器械部件，超限 {len(qa['violations'])} 帧。",
        f"最大穿入 {s['max_penetration_mm']:.2f} mm（臀部与座面），限值 5 mm。挡垫 {p['skin / Station / thigh_pad.1']:.2f} mm，握把 {p['skin / ProLatBar / grip.1']:.2f} mm。",
        f"固定接触与握把最大偏差 {s['max_contact_mm']:.2f} mm，限值 10 mm。骨盆、膝及踝漂移 {s['max_drift_mm']:.3f} mm。",
        f"握点中心最大偏差 {s['max_grip_error_mm']:.4f} mm。杠至头部最近 {s['min_face_mm']:.2f} mm（第 {s['frame_min_face']} 帧），要求至少 30 mm。",
        f"杠下移 {s['stroke_mm']:.2f} mm。配重反向等距上升，最大误差 {s['max_sync_mm']:.5f} mm，限值 1 mm。",
        f"躯干后仰约 {s['lean_deg']:.1f}°。屈肘由 {s['elbow_top_deg']:.1f}° 到 {s['elbow_bottom_deg']:.1f}°。底部肘在肩后 {s['elbow_behind_bottom_mm']:.1f} mm。",
        f"循环首尾 {s['bones']} 根骨骼世界矩阵最大差 {s['loop_matrix_delta']:.8f}。",
        "方法及范围",
        "逐帧测量渲染级细分皮肤与器械实体外包面的有符号距离。器械按未倒角尺寸计算，数值为几何估计。",
        "上臂与躯干、前臂与上臂、手与头使用三角网格 BVH，排除共享顶点后检查相交并估计深度。",
        "固定接触另测脚跟、脚趾和握点。仅检验输出的 90 帧，不含任意子帧或其他体型。",
    ]
    (root / "qa-summary.txt").write_text("\n".join(text) + "\n", encoding="utf8")


def sheet(root, qa, view):
    s = qa["summary"]
    width, cell, h = 1680, 560, 666
    bg, ink = "#F2F1EE", "#202C34"
    canvas = Image.new("RGB", (width, 184 + 2 * h + 196), bg)
    d = ImageDraw.Draw(canvas)

    def label(x, y, text, size=22, color=ink, bold=False, anchor="lm"):
        d.text((x, y), text, font=font(size, bold), fill=color, anchor=anchor)

    d.rectangle((0, 0, width, 111), fill=ink)
    label(42, 53, "来硬的    /    高位下拉", 39, "white", True)
    label(
        width - 40,
        54,
        "0197      ·      "
        + ("背后斜侧" if view == "main" else "正侧面检查")
        + "      /      87 mm      /      30 fps",
        22,
        "#E0E5E5",
        anchor="rm",
    )
    for i, (_, name, f) in enumerate(POSES):
        label(i * cell + cell / 2, 148, f"{name}    {((f - 1) / 30):.2f} s", 24, ink, True, "mm")
    for j, style in enumerate(STYLES):
        offset = 184 + h * j
        d.rectangle((32, offset, width - 32, offset + 44), fill="#DEE3E3")
        label(52, offset + 22, ("Cycles   /   棚拍" if not j else "Eevee   /   三阶明暗"), 22, ink, True)
        for i, (name, _, _) in enumerate(POSES):
            im = Image.open(root / style / f"{view}-{name}.png").convert("RGB")
            assert im.size == (1024, 1024)
            tile = im.crop((64, 20, 960, 1008)).resize((550, 607), Image.Resampling.LANCZOS)
            canvas.paste(tile, (i * cell + 5, offset + 49))
    y = 184 + 2 * h
    d.rectangle((0, y, width, canvas.height), fill=ink)
    label(43, y + 42, "几何检查通过    90 / 90 帧", 27, "#9EE5D1", True)
    label(
        width - 43, y + 42, "背阔肌  1.0      ·      肱二头肌、前臂、菱形肌  0.5", 21, "#F2BBAF", anchor="rm"
    )
    for i, (title, value) in enumerate(
        (
            ("最大穿入", f"{s['max_penetration_mm']:.2f} mm"),
            ("最大接触偏差", f"{s['max_contact_mm']:.2f} mm"),
            ("杠与头部最小间距", f"{s['min_face_mm']:.2f} mm"),
            ("配重位移误差", f"{s['max_sync_mm']:.5f} mm"),
            ("首尾骨骼", f"{s['bones']} / {s['bones']} 一致"),
        )
    ):
        label(i * 328 + 43, y + 100, title, 21, "#BCCCD1")
        label(i * 328 + 43, y + 146, value, 29, "white", True)
    canvas.save(root / ("comparison.png" if view == "main" else "side-check.png"), optimize=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sheets-only", action="store_true")
    args = ap.parse_args()
    root = args.out
    qa = json.loads((root / "qa-report.json").read_text(encoding="utf8"))
    if not qa["passed"] or qa["violations"] or len(qa["frames"]) != 90:
        raise RuntimeError("QA failed")
    summary(root, qa)
    for view in ("main", "side"):
        sheet(root, qa, view)
    if not args.sheets_only:
        for style in STYLES:
            encode(root / style)
