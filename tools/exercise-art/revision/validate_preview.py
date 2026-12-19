"""Statically verify our published manifests and links, without opening any reference media."""
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, REV, catalog, read
from drive_check import require


def records(page, marker):
    html = page.read_text(encoding="utf-8-sig")
    script = html.split("<script>", 1)[1].split("</script>", 1)[0]
    parsed = subprocess.run(["node", "--check"], input=script.encode("utf8"), capture_output=True)
    require(parsed.returncode == 0, f"Script syntax error in {page.name}")
    data = json.JSONDecoder().raw_decode(script.split(marker, 1)[1])[0]
    ids = re.findall(r'\bid="([\w-]+)"', html.split("<script>", 1)[0])
    require(len(ids) == len(set(ids)), f"Duplicate id in {page.name}")
    lookups = set(re.findall(r"\$\('([\w-]+)'\)", script[len(script.split(marker, 1)[0]):]))
    require(not lookups-set(ids), f"Missing element in {page.name}: {lookups-set(ids)}")
    return data["rows"]


def local(root, path):
    require(not urlsplit(path).scheme and not urlsplit(path).netloc, "Local media path required")
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(ART), "Media escaped the project tree")
    return resolved


def check_preview():
    hero = records(REV/"总览.html", "const {rows,stats:s}=")
    pairs = records(REV/"comparison.html", "const {rows,base}=")
    active = read(REV/"current-media.json")
    edits = read(REV/"pair-revisions.json")
    require(len(hero) == len(pairs) == len(active), "Mismatched library sizes")
    require(set(active) == set(catalog()) == {r["key"] for r in hero} == {r["key"] for r in pairs},
            "A library entry is missing or duplicated")
    for r in pairs:
        k = r["key"]
        movie = local(REV, r["file"])
        require(movie == local(ART, active[k]["primary"]) / f"{k}-720.mp4" and movie.is_file(), k)
        require(active[k]["revised"] == r["revised"], k)
        if k in edits:
            edit = edits[k]
            require(r["id"] != edit["rejected"] and
                    r["id"] == (edit["confirmed_by_name"] or edit["optional"]), k)
    reviews = {}
    for directory in (REV, ART/"side-stack"):
        page = directory / "index.html"
        rows = records(page, "const data=")
        for row in rows:
            k = row["key"]
            ident = (page, k + ("~alt" if row["version"] == "备选" else ""))
            require(ident not in reviews, f"Duplicate comparison {ident}")
            reviews[ident] = local(directory, row["new"])
            for layer in ("old", "new", "previous"):
                if layer not in row:
                    continue
                folder = local(directory, row[layer])
                require(folder.name == k, f"Wrong pair for {k}")
                for ext in ("720.mp4", "360.webp", "start.png", "middle.png", "end.png"):
                    require((folder / f"{k}-{ext}").is_file(), f"Missing {layer}/{k}-{ext}")
    used = set()
    view_count = 0
    for r in hero:
        k = r["key"]
        old = local(REV, r["old"])
        require(old.name == k and all((old/f"{k}-{ext}").is_file() for ext in ("360.webp","720.mp4")), k)
        require(bool(active[k]["alternative"]) == any(v["version"] == "备选" for v in r["media"]), k)
        for v in r["media"]:
            url = urlsplit(v["link"])
            token = (local(REV, url.path), unquote(url.fragment))
            field = "alternative" if v["version"] == "备选" else "primary"
            folder = local(REV, v["folder"])
            require(token not in used and reviews[token] == folder == local(ART, active[k][field]), k)
            used.add(token)
            require((folder / "qa-report.json").is_file(), k)
            if v.get("views"):
                pictures = local(REV, v["views"])
                require(pictures.name == k and all((pictures/x).is_file() for x in ("side.png", "overhead.png")), k)
                view_count += 1
    stats = read(REV/"汇总.json")
    require(set(reviews) == used and len(used) == stats["total"], "Stray or missing comparison")
    print(f"OK {len(hero)} keys, {len(used)} distinct revision links, {view_count} inspection pairs, "
          f"{len(edits)} rejected matches excluded")


if __name__ == "__main__":
    check_preview()
