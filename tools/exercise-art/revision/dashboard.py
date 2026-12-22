"""One local index of the machine review, text-only matches and remaining feedback."""
import argparse
from collections import Counter
import json
from hashlib import sha256
import os
from pathlib import Path
import sys
from urllib.parse import quote

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, HERE, REV, catalog, csv_out, read, write
from release import LABELS, annotate
from drive_check import check
from models import REFERENCES
from publish import picture
from series_verify import artifacts
from series_verify import require


def pair_state(p):
    if not p:
        return ""
    if p["confirmed_by_name"]:
        return "文字改配"
    if p["optional"]:
        return "候选待确认"
    return "撤下错配"


def relpath(p):
    path = (ART / p).resolve()
    if not path.is_relative_to(ART):
        raise ValueError(p)
    return Path(os.path.relpath(path, REV)).as_posix()


def preview_sheets(sources, q, machinery):
    # The old image always represents the same version of the same exercise.
    pairs = [("machine-chest-press", "主版", "middle"),
             ("machine-neutral-row", "主版", "end"),
             ("single-leg-press", "备选", "middle"),
             ("machine-face-pulls", "主版", "end")]
    if all((k, v) in sources for k, v, _ in pairs):
        rows = [dict(key=k, name=q[k]["name"], version=v, sample=t,
                     old=machinery[k, v]["source"], new=sources[k, v][0]) for k, v, t in pairs]
        picture(rows, REV / "总览对拍.jpg", "来硬的   /   器械结构对照",
                "每组左边为原版，右边为本轮修订。均为来硬的自制画面。", w=310, label="修订版")
    keys = ["machine-chest-press", "machine-dips", "machine-horizontal-leg-press", "single-leg-press"]
    if all((k, v) in sources for k in keys for v in ("主版", "备选")):
        rows = [dict(key=k, name=q[k]["name"], version="主版", sample="middle",
                     old=sources[k, "主版"][0], new=sources[k, "备选"][0]) for k in keys]
        picture(rows, REV / "插片与挂片.jpg", "来硬的   /   同一动作 · 两种器械",
                "左右均为本轮自制成片。比较配重形式、传动路径和支撑点。", w=310,
                left_label="插片主版", label="挂片备选")


def dashboard(require_all=False):
    q, rel = read(REV / "queue.json"), read(REV / "released.json")
    require(set(q) == set(catalog()), "Stale catalog")
    pairs = read(REV / "pair-revisions.json")
    history = read(REV / "historical.json")
    audit = read(os.environ["AUDIT"])["entries"]
    machinery = {(v["key"],v["version"]):v for v in audit}
    require(len(machinery) == len(audit), "Repeated key and version")
    main = {k for k, v in machinery if v == "主版"}
    variants = {k for k, v in machinery if v == "备选"}
    base = read(ART / "side-stack/integrated/verified.json")
    require(base["complete"] and not base["failed"], "Incomplete side stacks")
    sources, proof = {}, []
    side_info = {}
    for x in base["passed"]:
        item = (x["key"],x["version"])
        require(item not in sources and item in machinery, item)
        folder = (ART / x["new"]).resolve()
        require(folder.is_relative_to(ART / "side-stack") and folder.name == x["key"], item)
        digests = {p.name: sha256(p.read_bytes()).hexdigest() for p in artifacts(folder, x["key"])}
        require(x["sha256"] == digests, f"Stale machine evidence {item}")
        side_info[item] = x
        sources[item] = (x["new"], "../side-stack/index.html", "侧置单组插片")
    scope = read(REV/"scope.json") if (REV/"scope.json").is_file() else {}
    carried = {}
    if scope:
        previous = ART/"revision-2"
        prior = read(previous/"released.json")
        require(prior["rechecked"] and not prior["pending"], "Missing baseline verification")
        for version, field, file in (("主版","primary","recipes.json"),("备选","alternatives","other-versions.json")):
            plans = read(previous/file)
            for k, folder in prior[field].items():
                require(k in q and (k, version) not in sources, "Unexpected older entry")
                require((ART/folder).resolve().is_relative_to(previous), k)
                cfg = plans[k]
                carried[k,version] = cfg
                sources[k,version] = (folder, "../revision-2/index.html", LABELS[cfg["group"]])
        for k in set(scope) & {key for key, ver in sources if ver == "主版"}:
            old = sources[k, "主版"][0]
            require(scope[k].get("supersedes") == old == q[k]["source"] and
                    (k, "主版") in carried, "Unplanned replacement of "+k)
            if k in rel["primary"]:
                # Only replace an older receipt after a complete new pass.
                files = artifacts(ART/old, k)
                digest = {f.name:sha256(f.read_bytes()).hexdigest() for f in files}
                require(digest == read((ART/old).with_suffix(".result.json"))["sha256"], k)
                del carried[k,"主版"], sources[k,"主版"]
    recipes = read(REV / "recipes.json")
    other = read(REV / "other-versions.json")
    for ver, docs, plans in (("主版",rel["primary"],recipes), ("备选",rel["alternatives"],other)):
        for k, folder in docs.items():
            plan = plans[k]
            receipt = read((ART / folder).with_suffix(".result.json"))
            require(receipt["passed"] and receipt["recipe"] == dict(family=q[k]["family"], **plan), k)
            require((k,ver) not in sources, f"Overlapping release {k} {ver}")
            sources[k,ver] = (folder, "index.html", LABELS[plan["group"]])
    primary = {k for k, v in sources if v=="主版"}
    options = {k for k, v in sources if v=="备选"}
    pending = set(machinery) - set(sources)
    errors = {k for k,v in q.items() if "geometry" in v["prior_errors"]}
    if require_all:
        require(not rel["pending"] and rel["rechecked"], "Run release --require-all --recheck first")
        require(not pending, str(sorted(pending)))
        require(errors <= primary, str(sorted(errors - primary)))
    rows, events = [], []
    groups = Counter()
    actual = Counter()
    active = {}
    qa_agg = Counter()
    links = [["编号", "动作", "版本", "检查位置", "结构参照网页"]]
    reference_count = 0
    structural = [["动作编号", "动作", "结构与机位", "厂商资料", "核对项", "主版路径"]]
    from equipment_refs import description
    from pose_review import caption
    for k, item in q.items():
        a, b = (k,"主版"), (k,"备选")
        pair = pair_state(pairs.get(k))
        tier = item["batch"]
        modes = []
        for token in (a, b):
            if token not in sources:
                continue
            path, url, title = sources[token]
            path = Path(path)
            folder = (ART/path).resolve()
            require(folder.is_relative_to(ART) and folder.name == k, k)
            video = folder/(k+"-720.mp4")
            webp = folder/(k+"-360.webp")
            require(video.is_file() and webp.is_file(), k)
            qa = read(folder/"qa-report.json")
            require(qa["exercise"]==k and qa["passed"] and len(qa["frames"])==90 and not qa["violations"], k)
            group = qa["summary"]
            alt = token == b
            mode = dict(version=token[1], group=title, folder=relpath(path),
                        link=url+"#"+quote(k)+("~alt" if alt else ""))
            if token in side_info:
                info = side_info[token]
                url, basis = REFERENCES[k]
                basis += f" 插销朝向座位，实测配重行程 {info['stroke_mm']/10:.1f} cm。"
                views = Path(info["new"].replace("/integrated/", "/views/"))
                if all((ART / views / (v+".png")).is_file() for v in ("side", "overhead")):
                    mode["views"] = relpath(views)
            else:
                if token in carried:
                    config = carried[token]
                    files = artifacts(folder, k)
                    digest = {f.name:sha256(f.read_bytes()).hexdigest() for f in files}
                    require(digest == read(folder.with_suffix(".result.json"))["sha256"], "Baseline changed "+k)
                    url, basis = annotate(k, config, check(qa, config))
                elif k in scope:
                    config = recipes[k]
                    url, basis = description(k, config, scope[k])
                    basis += caption(check(qa, config))
                    if url:
                        structural.append([k, item["name"], title, url, basis, path.as_posix()])
                else:
                    config = (other if alt else recipes)[k]
                    url, basis = annotate(k, config, check(qa, config))
            if url:
                require(url.startswith("https://"), k)
            mode.update(reference=url, basis=basis)
            if token in machinery or alt:
                links.append([k, item["name"], token[1], basis, url or ""])
                if k not in ("long-run", "tempo-run") and require_all:
                    require(bool(url), f"Missing equipment reference {token}")
                reference_count += int(bool(url))
            modes.append(mode)
            source = machinery.get(token,{}).get("group","新增备选" if alt else "其他修订")
            groups[source] += 1
            if not alt:
                actual[tier] += 1
                require((rel["primary"].get(k) or item["source"]) == path.as_posix(), "Wrong main for "+k)
            for field in ("max_penetration_mm","max_contact_mm","max_drift_mm"):
                qa_agg[field] = max(qa_agg[field], group[field])
            qa_agg["longest"] = max(qa_agg["longest"], webp.stat().st_size)
            qa_agg["frames"] += len(qa["frames"])
            proof.append([k,item["name"],token[1],source,title,tier,90,
                          *[round(group[n],5) for n in ("max_penetration_mm","max_contact_mm","max_drift_mm")],
                          webp.stat().st_size,path.as_posix(),"待人工复核"])
        active[k] = {"primary": sources.get(a,(item["old"],))[0], "revised":k in primary,
                     "alternative":sources.get(b,("",))[0]}
        if k in primary:
            stage = "新版待复核"
        elif k in recipes or k in scope:
            stage = "未通过或处理中"
        elif pair:
            stage = "仅清理配对"
        elif item["text"] or tier[:1] in "BCDE":
            stage = "保留原片，有反馈"
        else:
            stage = "保留原片"
        row = dict(key=k, name=item["name"], en=item["en"], batch=tier,
                   machine=machinery[a]["group"] if a in machinery else "",
                   group=modes[0]["group"] if modes else "",
                   pair=pair, stage=stage, media=modes, changed=k in primary,
                   geometry=k in errors, note=item["text"], basis=pairs.get(k,{}).get("basis",""),
                   old=relpath(item["old"]), planned=k in recipes)
        if scope:
            row.update(current=k in rel["primary"], targeted=k in scope, planned=k in scope,
                       category=scope.get(k,{}).get("asset", ""), ordinal=scope.get(k,{}).get("number",0))
            if k in scope:
                row["note"] = row["note"] or item["prior_fix"]
            if k in primary and k not in rel["primary"]:
                row["stage"]="沿用上轮修订"
        rows.append(row)
        events.append([k,row["name"],tier,stage,row["machine"],row["group"],pair,
                       "有" if k in options else "",row["note"],row["basis"],
                       active[k]["primary"],active[k]["alternative"]])
    counts = Counter(t["batch"] for t in rows)
    stats = {"current":len(q), "historical":len(history),"revised":len(primary),
             "alternatives":len(options),"total":len(sources),"groups":dict(groups),
             "primary_by_batch":dict(actual), "catalog_by_batch":dict(counts),
             "pair": dict(Counter(pair_state(p) for p in pairs.values())),
             "machine_total":len(main), "machine_ready":len(main & primary),
             "machine_options":len(variants), "machine_options_ready":len(variants & options),
             "additional_options":len(options - variants),
             "geometry_total":len(errors), "geometry_ready":len(primary & errors),
             "qa":dict(qa_agg), "manual":"待人工复核", "deep":rel["rechecked"],
             "missing_versions":sorted(pending), "pending":rel["pending"]}
    stats["machine_references"] = reference_count
    stats["reference_products"] = len({row[-1] for row in links[1:] if row[-1]})
    stats["open_notes"] = sum(1 for r in rows if r["note"] and not r["changed"] and not r["pair"])
    csv_out("实机核对.csv", links)
    cols = ["编号","名称","版本","原器械分组","新版器械或类别","原反馈批次","帧数",
            "最大穿入 mm","接触偏差 mm","脚部偏差 mm","360 WebP 字节","成片目录","人工复核"]
    csv_out("合并核验.csv",[cols]+sorted(proof,key=lambda r:(r[3],r[2],r[0])))
    csv_out("全库处理记录.csv",[["编号","名称","批次","本轮进度","器械原组","新版类别","配对变更",
                           "新版备选","原反馈","配对依据","主版目录","备选目录"]]+events)
    if scope:
        stats.update(round_total=len(scope), round_ready=len(rel["primary"]), round_reference=len(structural)-1,
                     round_products=len({r[3] for r in structural[1:]}),
                     round_by_issue=dict(Counter(scope[k]["reason"] for k in rel["primary"])))
        csv_out("本轮器械参照.csv", structural)
        if (REV/"decline-keys.json").is_file():
            from decline_panel import panel
            stats["decline"] = panel(q,active,rows,require_all)
        if (REV/"secondary.json").is_file():
            from muscle_views import verify
            plans = read(REV/"extra-angles.json")
            angles = verify(recipes,q,plans,require_all)
            require(angles == read(REV/"secondary.json"),"Stale camera pairs")
            stats["angles"] = len(angles)
            for row in rows:
                k = row["key"]
                if k in angles:
                    require(row["current"] and active[k]["primary"]!=angles[k], k)
                    row["angle"] = relpath(angles[k])
                    row["angleNote"] = "换机位时保留当前播放位置，暂停后可以对照同一帧。"+plans[k].get("note","")
        if require_all:
            require(set(rel["primary"])==set(scope), "Incomplete current scope")
            require(not stats["open_notes"], "Unresolved feedback")
    else:
        preview_sheets(sources, q, machinery)
    write(REV/"汇总.json",stats)
    write(REV/"current-media.json",active)
    rows.sort(key=lambda r:(not r["machine"],not r["changed"],r["machine"]!="固定器械双插片",r["group"],r["name"]))
    if scope:
        rows.sort(key=lambda r:(not r["current"], not r["targeted"], r["ordinal"]))
    data = json.dumps(dict(rows=rows,stats=stats),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    template=(HERE/"dashboard.html").read_text(encoding="utf-8-sig")
    if scope:
        if (REV/"下斜凳对照.jpg").is_file() and stats.get("decline"):
            template = template.replace('<footer>', '<footer><a href="下斜凳对照.jpg">下斜凳对照图</a><a href="下斜凳核验.csv">卡腿检查表</a>')
        for filename, label in (("器械与支撑.jpg", "器械与支撑"), ("双机位同步.webp", "双机位动图"), ("下斜凳动作.webp", "下斜凳动图")):
            if (REV/filename).is_file():
                template = template.replace('<footer>', f'<footer><a href="{filename}">{label}</a>')
        for filename in ("器械联动.webp","结构区分.webp","总览对拍.jpg","插片与挂片.jpg","配对清理.csv"):
            template = template.replace(f'href="{filename}"',f'href="../revision-2/{filename}"')
        template = template.replace('<footer>','<footer><a href="本轮器械参照.csv">本轮实机参照</a><a href="修订核验.csv">本轮核验</a>')
    (REV/"总览.html").write_text(template.replace("__DATA__",data),encoding="utf8")
    print(stats["total"],"review assets,",stats["machine_ready"],"machine motions,",
          stats["machine_options_ready"],"existing options,",stats["geometry_ready"],"geometry cases")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--require-all", action="store_true")
    dashboard(parser.parse_args().require_all)
