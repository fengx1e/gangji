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
    markup = (REV/"总览.html").read_text(encoding="utf-8-sig").split("<script>", 1)[0]
    for filename in re.findall(r'<a\b[^>]*\bhref="([^"]+)"', markup):
        require(local(REV, filename).is_file(), f"Missing navigation link {filename}")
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
    directories = [REV, ART/"side-stack"]
    if (REV/"scope.json").is_file():
        directories.append(ART/"revision-2")
        current = read(REV/"released.json")["primary"]
        require(set(current) == {r["key"] for r in hero if r["current"]}, "Wrong round filter")
        require(set(read(REV/"scope.json")) == {r["key"] for r in hero if r["targeted"]}, "Incomplete scope")
    for directory in directories:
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
    if stats.get("angles"):
        pairs = {r["key"]:local(REV,r["angle"]) for r in hero if r.get("angle")}
        expected = read(REV/"secondary.json")
        require(pairs == {k:local(ART,v) for k,v in expected.items()} and len(pairs) == stats["angles"], "Missing angle")
        for k, folder in pairs.items():
            require(folder.name==k and folder!=local(ART,active[k]["primary"]),k)
            require(all((folder/f"{k}-{s}").is_file() for s in ("360.webp","720.mp4")), k)
    if stats.get("decline"):
        fixtures = [r for r in hero if r.get("decline")]
        require(len(fixtures)==stats["decline"] and all(r.get("fixture") for r in fixtures), "Lost fixture check")
        for row in fixtures:
            require(row.get("legView"), f"Missing decline view for {row['key']}")
            path = local(REV, row["legView"])
            require(path.parent.name == row["key"] and path.is_file(), "Wrong decline side view")
    archived = {}
    if (REV/"scope.json").is_file():
        for k, item in read(REV/"scope.json").items():
            if "supersedes" in item and k in current:
                archived[(ART/"revision-2"/"index.html", k)] = local(ART, item["supersedes"])
    unused = {k:v for k,v in reviews.items() if k not in used}
    require(unused == archived and len(used) == stats["total"], "Stray or missing comparison")
    print(f"OK {len(hero)} keys, {len(used)} distinct revision links, {view_count} inspection pairs, "
          f"{len(edits)} rejected matches excluded")


if __name__ == "__main__":
    check_preview()
