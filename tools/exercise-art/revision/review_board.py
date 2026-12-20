"""Local-only, frame-synchronous comparison of two audited Blender renders.

The contact sheet for each asset stores the already decoded pixels losslessly.
It also makes the viewer independent of file:// CORS and video seek behaviour.
"""

import argparse
import csv
import html
import json
import os
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from review_snapshot import catalog, digest, inside, keyed, load, require, store

EDGE = 360
FRAMES = 90
COLS = 10
SHEET_SIZE = EDGE * COLS, EDGE * (FRAMES // COLS)
STYLE = {
    "动作": "动作调整",
    "器械": "器械补正",
    "展示": "展示调整",
    "保留": "复核保留",
    "联动": "器械联动",
    "更名": "仅更名",
}
LOAD = {"plate": "挂片", "pin": "插片"}


def tile(n):
    return EDGE * (n % COLS), EDGE * (n // COLS)


def atlas(folder, pair, index):
    sha, source = pair
    dest = folder / (sha + ".webp")
    require(digest(source) == sha, f"Source changed: {source}")
    if dest.is_file() and index.get(sha) == digest(dest):
        return sha, index[sha]
    with Image.new("RGB", SHEET_SIZE) as sheet, Image.open(source) as im:
        require(
            im.size == (EDGE, EDGE) and im.n_frames == FRAMES and im.info.get("loop") == 0, "Bad sequence"
        )
        for n in range(FRAMES):
            im.seek(n)
            sheet.paste(im.convert("RGB"), tile(n))
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".webp", delete=False) as temp:
            sheet.save(temp, format="WEBP", lossless=True, method=1)
        path = Path(temp.name)
        try:
            with Image.open(path) as test:
                require(
                    test.size == sheet.size
                    and not ImageChops.difference(sheet, test.convert("RGB")).getbbox(),
                    "Frame sheet differs from source",
                )
            os.replace(path, dest)
        finally:
            path.unlink(missing_ok=True)
    return sha, digest(dest)


def assemble(rev):
    art = rev.parent
    frames = load(rev / "board-notes.json")["focus"]
    config = load(rev / "coordination.json")
    base = inside(art, config["base"])
    original = keyed(load(base / "manifest.json")["files"])
    assessment = keyed(load(base / "audit-reports/packaged-actions-audit-1072.json"))
    before = load(rev / "old-sources.json")
    proofs = load(rev / "qa-all.json")
    alternatives = load(rev / "qa-alternatives.json")
    receipts = load(rev / "receipts.json")
    media = load(rev / "current-media.json")
    reviewed = keyed(load(rev / "review-all.json"))
    names = catalog()
    images = {}
    data = []

    def rel(p):
        require(p.is_file(), f"Missing media {p}")
        return Path(os.path.relpath(p, rev)).as_posix()

    def clip(key, src, sha, label):
        p = inside(art, src)
        require(p.parent.name == key and p.name == key + "-360.webp", "Wrong media " + key)
        images[sha] = p
        return {
            "sheet": "frames/" + sha + ".webp",
            "webp": rel(p),
            "movie": rel(p.parent / (key + "-720.mp4")),
            "label": label,
        }

    def basic(k):
        entry = names[k]
        return dict(
            key=k,
            name=entry["n"],
            previous=original[k]["name"],
            number=assessment[k]["idx"],
            target=entry["t"],
            steps=entry["s"],
            en=entry["en"],
        )

    def current(k, caption):
        path = media[k]["primary"] + "/" + k + "-360.webp"
        if k in reviewed:
            require(path == reviewed[k]["source"], "Wrong version " + k)
        return clip(k, path, receipts.get(k, original[k])["sha256"], caption)

    for k, z in reviewed.items():
        data.append(
            dict(
                **basic(k),
                **{
                    f: z[f]
                    for f in (
                        "order",
                        "severity",
                        "decision",
                        "reason",
                        "changed",
                        "in02",
                        "approved",
                        "tag",
                    )
                },
                note=assessment[k]["notes"] if z["in02"] else "",
                a=clip(k, before[k], original[k]["sha256"], "旧版 R3"),
                b=current(k, "本轮 R4"),
                qa=z["qa"],
                focus=focus(z, frames),
            )
        )
    for k, v in alternatives.items():
        main, alt = LOAD[v["primaryType"]], LOAD[v["type"]]
        data.append(
            dict(
                **basic(k),
                order=len(data) + 1,
                decision="机型",
                tag="variant",
                severity="机型",
                in02=False,
                changed=False,
                approved=False,
                note="",
                reason=f"左侧为{main}主版，右侧为{alt}备选。核对动作路径、握把与配重的联动，备选沿用同一动作编号。",
                a=current(k, main + "主版"),
                b=clip(k, v["webp"], v["sha256"], alt + "备选"),
                qa=v["qa"],
                qaA=proofs[k],
                focus=39,
            )
        )
    return data, images


def focus(row, indices):
    # One-based. Short events like a clap can fall between standard contact-sheet samples.
    n = indices.get(row["key"], 39)
    require(type(n) is int and 1 <= n <= FRAMES, "Invalid focus frame")
    return n


def export_atlases(rev, images, jobs):
    path = rev / "frames"
    path.mkdir(exist_ok=True)
    index_path = rev / "frame-index.json"
    cached = load(index_path) if index_path.exists() else {}
    verified = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for sha, h in pool.map(lambda x: atlas(path, x, cached), images.items()):
            verified[sha] = h
            if len(verified) % 25 == 0:
                print("Synchronized", len(verified), "/", len(images), flush=True)
                store(index_path, {**cached, **verified})
    store(index_path, verified)


def make_page(rev, data):
    source = (HERE / "review_ui.html").read_text(encoding="utf8")
    compare = ""
    if (rev / "dual-crosscheck.json").exists():
        dual = load(rev / "dual-crosscheck.json")
        target = inside(rev.parent, dual["folder"]) / "核查对照.html"
        if target.is_file():
            compare = Path(os.path.relpath(target, rev)).as_posix()
    payload = json.dumps(
        {"rows": data, "styles": STYLE, "total": len(load(rev / "current-media.json")), "compare": compare},
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    require(source.count("__REVIEW_PAYLOAD__") == 1, "Missing payload in page")
    (rev / "总览.html").write_text(
        source.replace("__REVIEW_PAYLOAD__", payload.replace("<", r"\u003c")), encoding="utf8"
    )


def write_csv(rev, data):
    with (rev / "复核明细.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "范围",
                "原表序号",
                "动作编号",
                "现名称",
                "旧名称",
                "报告等级",
                "复核结论",
                "换主版",
                "批次",
                "复核依据",
                "目标",
                "已核验帧数",
                "最大接触偏差 mm",
                "最大穿入 mm",
                "左侧",
                "右侧",
                "原核查意见",
            ]
        )
        for x in data:
            alt = x["tag"] == "variant"
            writer.writerow(
                [
                    "机型" if alt else "02" if x["in02"] else "关联",
                    x["number"],
                    x["key"],
                    x["name"],
                    x["previous"],
                    x["severity"] if x["in02"] else "",
                    STYLE.get(x["decision"], "机型核对"),
                    "是" if x["changed"] else "否",
                    x["tag"],
                    x["reason"],
                    x["target"],
                    x["qa"]["frames"],
                    x["qa"]["contact_mm"],
                    x["qa"]["penetration_mm"],
                    x["a"]["webp"],
                    x["b"]["webp"],
                    x["note"],
                ]
            )


def draw_frame(rev, clip, n):
    with Image.open(inside(rev.parent, Path(rev.name) / clip["webp"])) as im:
        im.seek(n - 1)
        return im.convert("RGB")


def stamp(board, rev, row, frame, x, y, side, fonts, title=None):
    font, bold, small = fonts
    d = ImageDraw.Draw(board)
    w = 2 * side + 10
    d.text((x, y + 1), title or row["name"], font=bold, fill="#f0f6f5")
    d.text((x + w, y + 3), "F" + str(frame).zfill(2), font=small, anchor="ra", fill="#a7bab8")
    for index, clip in enumerate([row["a"], row["b"]]):
        left = x + index * (side + 10)
        pic = draw_frame(rev, clip, frame)
        board.paste(pic.resize((side, side), Image.Resampling.LANCZOS), (left, y + 38))
        color = "#cdf487" if index else "#c2cfce"
        d.text((left, y + side + 47), clip["label"], font=font, fill=color)
    if row["decision"] != "机型":
        d.text(
            (x + w, y + side + 47),
            "#" + str(row["number"]).zfill(4),
            font=small,
            anchor="ra",
            fill="#91a5a4",
        )


def fonts(base):
    regular = base / "msyh.ttc"
    bold = base / "msyhbd.ttc"
    return tuple(
        ImageFont.truetype(str(path), sz)
        for path, sz in [(regular, 18), (bold, 22), (regular, 17), (bold, 36)]
    )


def sheet(rev, items, path, title, subtitle, font, side, columns):
    pad = 36
    space = 36
    w = 2 * side + 10
    lines = (len(items) + columns - 1) // columns
    width = pad * 2 + columns * w + space * (columns - 1)
    panel = Image.new("RGB", (width, 126 + lines * (side + 103)), "#131c1f")
    d = ImageDraw.Draw(panel)
    d.rounded_rectangle((pad, 28, pad + 7, 74), radius=3, fill="#cef680")
    d.text((pad + 24, 21), title, font=font[3], fill="#f6faf8")
    d.text((width - pad, 34), "R4   /   动作复核", anchor="ra", font=font[1], fill="#cef680")
    d.text((pad, 81), subtitle, font=font[0], fill="#a8bcbb")
    for i, (row, n) in enumerate(items):
        stamp(
            panel,
            rev,
            row,
            n,
            pad + (i % columns) * (w + space),
            128 + (i // columns) * (side + 103),
            side,
            font[:3],
        )
    panel.save(path, quality=92, subsampling=0)


def galleries(rev, data, font):
    main = {x["key"]: x for x in data if x["tag"] != "variant"}
    compare = load(rev / "board-notes.json")["examples"]
    sheet(
        rev,
        [(main[k], n) for k, n in compare],
        rev / "新旧对照.jpg",
        "同一帧，新旧主版对照",
        "每组左边是原打包版，右边是本轮成片。F 表示 90 帧循环里的帧号，编号沿用原报告。",
        font,
        268,
        2,
    )
    folder = rev / "分批对照"
    folder.mkdir(exist_ok=True)
    gallery = []
    for batch, action in enumerate(("动作", "器械", "联动", "展示", "机型"), 1):
        rows = [x for x in data if x["decision"] == action]
        title = STYLE.get(action, "插片与挂片")
        prefix = "主版在左，备选在右" if action == "机型" else "旧版在左，本轮在右"
        pages = []
        for pos in range(0, len(rows), 12):
            name = f"{batch:02d}-{title}-{pos // 12 + 1:02d}.jpg"
            group = rows[pos : pos + 12]
            text = f"{prefix}    /    同一帧    /    第 {pos + 1}–{pos + len(group)} 项，共 {len(rows)} 项"
            sheet(rev, [(x, x["focus"]) for x in group], folder / name, title, text, font, 212, 3)
            pages.append(name)
        gallery.append([title, len(rows), pages])
    store(rev / "gallery.json", gallery)
    return gallery


def audit_text(s):
    return html.escape(str(s), quote=False).replace("|", "&#124;").replace("\n", " ")


def report(rev, data, gallery):
    active = [x for x in data if x["tag"] != "variant"]
    report_rows = [x for x in active if x["in02"]]
    extra = [x for x in active if not x["in02"]]
    changed = [x for x in active if x["changed"]]
    renamed = load(rev / "catalog-updates.json")
    receipt = load(rev / "snapshot-receipt.json")
    root = inside(rev.parent, receipt["folder"])
    require(digest(root / "manifest.json") == receipt["manifest_sha256"], "Different release")
    manifest = load(root / "manifest.json")
    old = inside(rev.parent, load(rev / "coordination.json")["base"])
    old_count = load(old / "manifest.json")["approved"]
    decoded = load(rev / "decoded.json")
    measured = load(rev / "encoded-checks.json")
    decisions = Counter(x["decision"] for x in report_rows)
    require(dict(decisions) == receipt["review_02"] and receipt["changed"] == len(changed), "Stale report")
    require(len(report_rows) == 128 and len(active) == len(measured), "Incomplete review")
    require(all(measured[r["key"]]["hash"] == Path(r["b"]["sheet"]).stem for r in active), "Stale tiles")
    cards = [x for x in data if x["tag"] == "variant"]
    notes = load(rev / "board-notes.json")
    reasons = notes["flags"]
    flags = []
    for x in changed:
        rec = measured[x["key"]]
        before, after = rec["from"], rec["to"]
        if after["peak"] < 40 or after["visible"] < 45 or after["median"] < before["median"] * 0.5:
            flags.append([x, before, after])

    def link(x):
        page = "总览.html#key=" + x["key"] + ("&variant=1" if x["tag"] == "variant" else "")
        return "[" + audit_text(x["name"]) + "](" + page + ")"

    def rows(group):
        out = ["|原表|动作与逐帧对比|处理|复核依据|", "|---:|---|---|---|"]
        for r in group:
            out.append(f"|{r['number']}|{link(r)}|{STYLE[r['decision']]}|{audit_text(r['reason'])}|")
        return out

    summary = [
        "# 动作与器械联合复核 · R4",
        "",
        f"**{manifest['total']} 个主版中替换 {len(changed)} 个，保留 {receipt['preserved']} 个原文件。** "
        f"逐项复核 {len(active)} 个动作，涵盖 02 报告的 128 项和 {len(extra)} 项关联检查。其余 {manifest['total'] - len(active)} 项检查动图文件、原有逐帧记录与目录一致性，未逐条重判动作要领。",
        "",
        "[逐帧同步看新旧版](总览.html) · [八组同帧对照](新旧对照.jpg) · [含原反馈的明细表](复核明细.csv) · [02 逐项结论](review-128.json)",
        "",
        "## 交付与打包",
        "",
        f"- [标准主版](../{root.name}/assets/)按 App 顺序打包，编号不变。[打包方法](../{root.name}/打包说明.md)和[摘要回执](snapshot-receipt.json)可供交接。原 R3 目录保持只读。",
        f"- 原先确认 {old_count} 条，只有名称和文件摘要都没变的 {manifest['approved']} 条继承确认。{manifest['pending']} 条仍待人工确认，机器检查不会自动更改状态。",
        f"- 02 的 128 项中，调整动作 {decisions['动作']} 项、补器械 {decisions['器械']} 项、调整展示 {decisions['展示']} 项、仅更名 {decisions['更名']} 项、复查保留 {decisions['保留']} 项。关联补查再替换 {sum(r['changed'] for r in extra)} 项。",
    ]
    if (rev / "dual-crosscheck.json").exists():
        dual = load(rev / "dual-crosscheck.json")
        target = inside(rev.parent, dual["folder"])
        require(
            dual["identical"] == manifest["total"]
            and dual["variants"] == len(cards)
            and digest(target / "manifest.json") == dual["manifest_sha256"]
            and digest(target / "assets/motions/variants.json") == dual["index_sha256"],
            "Different equipment release",
        )
        summary.insert(
            8,
            f"- [双机型版](../{target.name}/assets/)供已接入机型切换的客户端使用。{dual['identical']} 个主版逐字节相同，另含 {dual['by_type']['plate']} 个挂片和 {dual['by_type']['pin']} 个插片备选，仍为同一批动作编号。[机型对照](../{target.name}/核查对照.html) · [核对摘要](dual-crosscheck.json)",
        )
    summary.extend(
        ["", "## 分批查看", "", "每组按同一帧号对齐，节奏或起势改变时，左右可能处于不同动作阶段。\n"]
    )
    for title, count, files in gallery:
        parts = "　".join(f"[第 {i} 页](分批对照/{f})" for i, f in enumerate(files, 1))
        summary.append(f"- {title} · {count} 项　{parts}")
    summary.extend(
        [
            "",
            "## 重点判定",
            "",
            *notes["highlights"],
            "",
            "## 目录修订",
            "",
            "|动作编号|原名称|现名称|说明|",
            "|---|---|---|---|",
        ]
    )
    for key, x in renamed.items():
        remark = "原名仍可检索"
        if x["previous_target"] != x["target"]:
            remark += "，主目标改为" + x["target"]
        if x["previous_en"] != x["en"]:
            remark += "，英文同步补全单腿限定"
        summary.append(f"|{key}|{x['previous']}|{x['name']}|{remark}|")
    summary.extend(
        [
            "",
            notes["step"],
            "",
            "## 核验边界",
            "",
            f"- 全库 {len(decoded) * 90:,} 帧完成解码，均为 360 × 360、3 秒、90 帧、无限循环。最大首尾 RGB 平均绝对差 {max(x['seam_mae'] for x in decoded.values()):g}，最大单文件 {max(x['bytes'] for x in manifest['files']):,} 字节。",
            f"- {len(changed)} 条换片均具备逐帧蒙皮检查。最大穿入 {max(x['qa']['penetration_mm'] for x in changed):.3f} mm，最大接触偏差 {max(x['qa']['contact_mm'] for x in changed):.3f} mm，最大漂移 {max(x['qa']['drift_mm'] for x in changed):.3f} mm。对应阈值分别为 5、10、1 mm。",
            f"- 沿用片只复核原有检测记录，部分历史记录未单列逐帧蒙皮数。全库记录里的最大穿入 {receipt['max_penetration_mm']:.3f} mm，最大接触偏差 {receipt['max_contact_mm']:.3f} mm。数值只覆盖模型中已定义的检测对。",
            notes["limit"],
            f"- 高亮检查按红通道超过其余两通道最大值至少 77 的像素计数。{len(flags)} 条触发了画面复看，主要受设备取景范围和肢体遮挡影响。下表列出新旧中位像素数，有效帧指至少 16 个高亮像素的帧。",
            "",
            "|动作|原中位|本轮中位|有效帧|复看重点|",
            "|---|---:|---:|---:|---|",
        ]
    )
    for x, b, a in flags:
        summary.append(
            f"|{link(x)}|{b['median']:g}|{a['median']:g}|{a['visible']}/90|{reasons.get(x['key'], x['reason'])}|"
        )
    summary.extend(
        [
            "",
            "[全库逐项数值](qa-all.json) · [机型备选核验](qa-alternatives.json) · [编码检查](encoded-checks.json) · [完整结论](review-all.json)",
        ]
    )
    for level in ("严重", "中等", "轻微"):
        group = [x for x in report_rows if x["severity"] == level]
        summary.extend(["", f"## 02 原标{level} · {len(group)} 项", "", *rows(group)])
    summary.extend(["", f"## 关联检查 · {len(extra)} 项", "", *rows(extra)])
    (rev / "复核结论.md").write_text("\n".join(summary) + "\n", encoding="utf8")


def crosscheck(rev, dual):
    """A machine variant may add a file. It may never silently replace a primary."""
    art = rev.parent
    first = inside(art, load(rev / "snapshot-receipt.json")["folder"])
    require(dual.parent == art and dual != first, "Expected a separate equipment package")
    m1, m2 = [load(p / "manifest.json") for p in (first, dual)]
    motions = dual / "assets/motions"
    variants = load(motions / "variants.json")["items"]
    proof = load(rev / "qa-alternatives.json")
    require(m1["files"] == m2["files"] and m2["rehearsal"] is False, "Primary manifest mismatch")
    require(load(dual / "sources.json") == load(first / "sources.json"), "Different primary sources")
    require(
        load(motions / "index.json") == load(first / "assets/motions/index.json"),
        "Different exercise order",
    )
    require(
        variants.keys() == proof.keys() == load(dual / "variant-sources.json").keys()
        and m2["alternatives"] == len(proof),
        "Wrong variants",
    )
    files = keyed(m1["files"])
    for k, entry in files.items():
        for directory in (first, dual):
            require(
                digest(inside(directory, entry["path"])) == entry["sha256"], "Different primary bytes " + k
            )
    for k, x in proof.items():
        v = variants[k]
        require(
            v["primarySha256"] == files[k]["sha256"]
            and v["primary"] == x["primaryType"]
            and v["alternative"] == x["type"],
            "Wrong equipment " + k,
        )
        p = inside(motions, x["type"] + "/" + k + ".webp")
        require(digest(p) == x["sha256"] == v["sha256"], "Different variant bytes " + k)
    packed = list(motions.rglob("*.webp"))
    require(len(packed) == len(files) + len(variants), "Unexpected number of media files")
    result = dict(
        folder=dual.name,
        identical=len(files),
        variants=len(proof),
        by_type=dict(Counter(x["type"] for x in proof.values())),
        manifest_sha256=digest(dual / "manifest.json"),
        index_sha256=digest(motions / "variants.json"),
        bytes=sum(x.stat().st_size for x in packed),
    )
    store(rev / "dual-crosscheck.json", result)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision", type=Path)
    cli.add_argument("--dual", type=Path, help="Compare final alternate equipment package")
    cli.add_argument("--jobs", type=int, default=4)
    cli.add_argument("--fonts", type=Path, default=Path("C:/Windows/Fonts"))
    args = cli.parse_args()
    rev = args.revision.resolve()
    if args.dual:
        crosscheck(rev, args.dual.resolve())
    data, images = assemble(rev)
    export_atlases(rev, images, args.jobs)
    make_page(rev, data)
    write_csv(rev, data)
    report(rev, data, galleries(rev, data, fonts(args.fonts)))
    print(len(data), "pairs", len(images), "unique clips", rev / "总览.html")


if __name__ == "__main__":
    main()
