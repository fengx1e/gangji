"""Read-only sources used across the revision. Never access reference media."""
import csv
import json
import os
import sys
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V2 = Path(os.environ["V2"]).resolve()
ART = Path(os.environ["ART"]).resolve()
COVER = ART / "motion-coverage"
PAIR = COVER / "comparison"
FEED = Path(os.environ["AUDIT"]).resolve().parents[1]
REV = Path(os.environ.get("REVISION", ART / "revision-2")).resolve()
DATA = Path(os.environ["HANDOFF"]).resolve()
sys.path[:0] = [str(HERE), str(HERE.parent / "side-stack"), str(HERE.parent / "personal-motions"),
                str(V2), str(V2.parent / "motion-v1"), str(V2.parent / "body-v3")]
CATALOG = HERE.parents[2] / "android/src/main/assets/catalog.js"
if not REV.is_relative_to(ART) or REV in (ART, COVER):
    raise ValueError("Use a separate review directory")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def write(p, obj):
    path = Path(p).resolve()
    if not path.is_relative_to(REV):
        raise ValueError("Revision outputs only")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def base_exercise(handoff, key):
    from render_personal import TEMPLATES, new_exercise
    return new_exercise(key) if key in TEMPLATES else handoff.exercise(key)


def display_mask(ex, design, recipe):
    """A directional trunk rotation can still load both legs symmetrically."""
    if recipe.get("pair_legs"):
        rack = (design["rig"] == "rack" and design["params"].get("pattern") == "squat"
                and design["params"].get("grasp") == "L")
        if (design["rig"] != "revolve" and not rack) or recipe.get("side") != "both":
            raise ValueError("Bilateral leg mask requires a supported two-foot stance")
        from dataclasses import replace
        return replace(ex, unilateral=False)
    return ex


def catalog():
    text = CATALOG.read_text(encoding="utf8")
    rows = json.loads(text.split("window.EXERCISE_LIST=", 1)[1].split(";\n", 1)[0])
    return {r["k"]: r for r in rows}


def metadata(file):
    return json.loads((PAIR / file).read_text(encoding="utf-8-sig").split("=", 1)[1].strip().rstrip(";"))


def feedback():
    data = read(next(COVER.glob("来硬的-对比反馈-全库1074-*.json")))
    return {v["key"]: v for _, v in data["notes"]}


def sources():
    reviews = read(COVER / "review-status.json")["entries"]
    active = catalog()
    paths = {k: (ART / v["source"]).parent for k, v in reviews.items() if k in active}
    for k in active:
        personal = ART / "personal-six" / "outputs" / k
        if (personal / f"{k}-720.mp4").is_file():
            paths[k] = personal
    for k, p in paths.items():
        if not (p / f"{k}-720.mp4").is_file() or not p.resolve().is_relative_to(ART) or p.name != k:
            raise ValueError(f"Missing original {k}")
    if paths.keys() != active.keys():
        raise ValueError(f"Catalog discrepancy {paths.keys() ^ active.keys()}")
    return paths


def worksheet(n=3):
    with ZipFile(next(FEED.glob("*.xlsx"))) as book:
        strings = ["".join(si.itertext()) for si in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))]
        xml = ElementTree.fromstring(book.read(f"xl/worksheets/sheet{n}.xml"))
        for r in xml.findall(".//{*}row"):
            cells = []
            for c in r.findall("{*}c"):
                col = 0
                for ch in c.attrib["r"]:
                    if not ch.isalpha():
                        break
                    col = 26 * col + ord(ch) - 64
                cells += [""] * (col - 1 - len(cells))
                v = c.findtext("{*}v", default="")
                cells.append(strings[int(v)] if c.get("t") == "s" else v)
            yield cells


def csv_out(name, rows):
    dst = (REV / name).resolve()
    if not dst.is_relative_to(REV):
        raise ValueError("Revision outputs only")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        for r in rows:
            writer.writerow(["'" + x if isinstance(x, str) and x.startswith(("=", "+", "-", "@")) else x
                             for x in r])
