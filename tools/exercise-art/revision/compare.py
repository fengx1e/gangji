"""Build the local review list without opening or probing any reference media."""
import sys
from pathlib import Path
import json
import os
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, HERE, REV, catalog, feedback, metadata, read


def build():
    q, active = read(REV / "queue.json"), catalog()
    edits, notes = read(REV / "pair-revisions.json"), feedback()
    db = metadata("opengym-index.js")
    if urlsplit(db["base"]).scheme != "file" or urlsplit(db["base"]).netloc:
        raise ValueError("Only a local catalog is supported")
    releases = read(REV / "approved.json") if (REV / "approved.json").is_file() else {}
    rows = []
    for k, r in q.items():
        original = r["old"]
        current = releases.get(k, r["source"])
        media = ART / current / f"{k}-720.mp4"
        if not media.resolve().is_relative_to(ART) or not media.is_file():
            raise ValueError(k)
        issue = edits.get(k)
        note = notes.get(k, {})
        old_id = Path(note.get("file", "")).stem
        if issue:
            if old_id != issue["rejected"]:
                raise ValueError(k)
            ref = issue["confirmed_by_name"] or issue["optional"]
            state = "文字改配" if issue["confirmed_by_name"] else "需确认" if ref else "已撤下"
        else:
            ref = old_id
            state = "原配对" if ref else "无对照"
        label = db["names"].get(ref) or []
        if ref and (not ref.isdecimal() or ref not in db["names"]):
            raise ValueError(k)
        rows.append(dict(key=k, name=r["name"], en=r["en"], batch=r["batch"], steps=active[k]["s"],
                         file=Path(os.path.relpath(media, REV)).as_posix(), revised=original != current,
                         note=note.get("text", ""), id=ref, label=" · ".join(label),
                         reason=issue["basis"] if issue else "", state=state))
    rows.sort(key=lambda v: (not v["reason"], v["state"], v["batch"], v["key"]))
    payload = json.dumps(dict(rows=rows, base=db["base"]), ensure_ascii=False).replace("<", "\\u003c")
    html = (HERE / "compare.html").read_text(encoding="utf-8-sig")
    (REV / "comparison.html").write_text(html.replace("__PAIRS__", payload), encoding="utf8")


if __name__ == "__main__":
    build()
