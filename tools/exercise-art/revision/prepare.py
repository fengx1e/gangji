"""Freeze the audit joins and create a new name-only comparison manifest."""
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, COVER, REV, catalog, csv_out, feedback, metadata, read, sources, worksheet, write


def revise_pairs(decisions, notes, active):
    expected = {k for k, v in notes.items() if "配对错误" in v["tags"]}
    if decisions.keys() != expected:
        raise ValueError("Unresolved pairing decisions")
    index = metadata("opengym-index.js")["names"]
    pair_map, report = {}, [["来硬的编号", "动作", "撤下编号", "撤下名称", "结论", "建议编号", "建议名称", "依据"]]
    for k, action in decisions.items():
        old, ref = action["reject"], action["candidate"]
        status = action["confidence"]
        if (notes[k]["file"] != f"still/{old}.webp" or ref == old or not action["reason"]
                or bool(ref) != (status != "none") or (ref and not index[ref])):
            raise ValueError(f"Inconsistent decision {k}")
        category = {"text": "按名称和步骤改配", "candidate": "仅供人工核对", "none": "无可靠替代"}[status]
        report.append([k, active[k]["n"], old, (index[old] or [""])[0], category, ref,
                       index[ref][0] if ref else "", action["reason"]])
        pair_map[k] = {"rejected": old, "confirmed_by_name": ref if status == "text" else "",
                       "optional": ref if status == "candidate" else "", "basis": action["reason"]}
    csv_out("配对清理.csv", report)
    write(REV / "pair-revisions.json", pair_map)
    print("Corrections", Counter(d["confidence"] for d in decisions.values()))


def join():
    active, notes, origins = catalog(), feedback(), sources()
    ledger = read(COVER / "review-status.json")["entries"]
    plans = read(COVER / "plan.json")["motions"]
    sheet = {r[18]: r for r in worksheet() if len(r) > 18 and len(r[2]) == 3 and r[2][1:].isdigit()}
    if len(sheet) != 1074 or len(notes) != 986 or len(active) != len(origins):
        raise ValueError("The underlying audit has changed")
    revise_pairs(read(REV / "decisions.json"), notes, active)
    changes = read(ART / "side-stack" / "integrated" / "verified.json")
    if not changes["complete"]:
        raise ValueError("Selectorized replacements failed their release checks")
    primary = {r["key"]: r["new"] for r in changes["passed"] if r["version"] == "主版"}
    merged = {}
    for k, ex in active.items():
        original = origins[k].relative_to(ART).as_posix()
        source = primary.get(k, original)
        entry = ledger.get(k, {})
        feedback_row = notes.get(k, {})
        design = plans.get(k, {}).get("design", {})
        r = sheet.get(k)
        merged[k] = {"name": ex["n"], "en": ex["en"], "equipment": ex["e"],
                     "batch": r[2] if r else "new", "old": original, "source": source,
                     "motion": r[9] if r else "补充", "tags": feedback_row.get("tags", []),
                     "text": feedback_row.get("text", ""), "prior_errors": entry.get("errors", []),
                     "prior_fix": entry.get("fix", ""), "prior_review": entry.get("stage", ""),
                     "family": design.get("family", "v2"), "rig": design.get("rig", "")}
    write(REV / "queue.json", merged)
    write(REV / "historical.json", {k: {"name": r[1], "batch": r[2], "text": r[4]}
                                    for k, r in sheet.items() if k not in active})
    print(len(merged), Counter(v["batch"][:1] for v in merged.values()))


if __name__ == "__main__":
    join()
