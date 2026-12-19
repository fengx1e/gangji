"""Check all relevant bench profiles, including the three retained plate demos."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw, ImageFont
from evidence import ART, REV, read, csv_out
from pose_review import decline_lock, ensure


def panel(queue, active, rows, strict):
    keys = read(REV / "decline-keys.json")
    by_key = {r["key"]: r for r in rows}
    cells = []
    data = [
        [
            "编号",
            "名称",
            "版本",
            "检查帧",
            "膝弯偏差 mm",
            "脚背偏差 mm",
            "胫前偏差 mm",
            "脚部漂移 mm",
            "主版目录",
        ]
    ]
    for k in keys:
        folder = (ART / active[k]["primary"]).resolve()
        ensure(folder.is_relative_to(ART) and folder.name == k, "Unexpected exercise directory")
        qa = read(folder / "qa-report.json")
        ensure(qa["passed"] and qa["exercise"] == k and not qa["violations"], k)
        row = by_key[k]
        unchanged = folder == (ART / queue[k]["source"]).resolve()
        if unchanged and "knee.L" not in qa["frames"][0]["contact_mm"] and not strict:
            continue
        mm = decline_lock(qa["frames"])
        side = Path("study", "decline01", k, "090-05.png")
        row["decline"] = True
        if (REV / side).is_file():
            row["legView"] = side.as_posix()
        row["fixture"] = (
            f"双侧各检查 90 帧。膝弯最大偏差 {mm['knee_mm']:.2f} 毫米，"
            f"脚背最大偏差 {mm['instep_mm']:.2f} 毫米。"
        )
        status = "沿用" if unchanged else "重做"
        data.append(
            [
                k,
                row["name"],
                status,
                len(qa["frames"]),
                mm["knee_mm"],
                mm["instep_mm"],
                mm["shin_mm"],
                round(qa["summary"]["max_drift_mm"], 5),
                active[k]["primary"],
            ]
        )
        cells.append((unchanged, k, folder, side))
    csv_out("下斜凳核验.csv", data)
    if not cells or not all((REV / s).is_file() for _, _, _, s in cells):
        return len(cells)

    cells.sort(key=lambda r: (r[0], by_key[r[1]]["name"]))
    size = 242
    width, height = 3 * size + 34, size + 72
    count = (len(cells) + 1) // 2
    im = Image.new("RGB", (2 * width, height * count + 119), "#122126")
    draw = ImageDraw.Draw(im)

    def label(x, y, word, n, colour="#e6f0f1"):
        draw.text((x, y), word, font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", n), fill=colour)

    label(16, 10, "下斜凳    /    膝弯与脚背固定", 36)
    label(18, 69, "灰底为本项目自制成片。侧面统一取第 19 帧，核对膝弯搭上垫、脚背勾下垫。", 21, "#b9ced3")
    for j, (unchanged, k, new, side) in enumerate(cells):
        x, y = j % 2 * width + 16, j // 2 * height + 122
        label(x, y, by_key[k]["name"], 24)
        status = "沿用原片" if unchanged else "更新卡腿"
        label(x + size * 3 - 116, y, status, 21, "#a9c4cf" if unchanged else "#93f9bd")
        old = ART / queue[k]["source"]
        paths = [
            new / (k + "-start.png") if unchanged else old / (k + "-start.png"),
            new / (k + ("-end.png" if unchanged else "-start.png")),
            REV / side,
        ]
        for col, src in enumerate(paths):
            with Image.open(src) as original:
                im.paste(
                    original.convert("RGB").resize((size - 3, size - 3), Image.Resampling.LANCZOS),
                    (x + size * col, y + 34),
                )
            name = (["起点", "终点"] if unchanged else ["改前", "改后"]) + ["正侧面"]
            label(x + size * col, y + size + 35, name[col], 18, "#b9ced3")
    im.save(REV / "下斜凳对照.jpg", quality=93, subsampling=0)
    return len(cells)


if __name__ == "__main__":
    active = read(REV / "current-media.json")
    print(
        panel(
            read(REV / "queue.json"),
            active,
            [dict(key=k, name=v["name"]) for k, v in read(REV / "queue.json").items()],
            True,
        )
    )
