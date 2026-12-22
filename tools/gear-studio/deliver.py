"""Build local archives of inspected scenes and their renders. Never bundle downloaded references."""

import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

here = Path(__file__).resolve().parent
repo = here.parents[1]
build = repo / "build"
out = build / "gear-v3"


def load(path):
    return json.loads(path.read_text("utf8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


items = load(here / "models.json")
groups = load(out / "catalog.json")
fixes = load(here / "review.json")
mapping = load(out / "mapping.json")
actions = (build / "LaiYingDe-Equipment-Actions.csv").read_bytes()
master = list(csv.reader(io.StringIO(actions.decode("utf-8-sig"))))[1:]
keys = {row[0] for row in master}
if len(keys) != len(master) or set(mapping) != {r["key"] for r in items}:
    raise ValueError("Refresh the action mapping with gallery.mjs --groups")
active = [item for item in mapping.values() if item["status"] == "在用"]
stations = {item["station"] for item in active}
paired = {v["id"] for v in items if v["type"] and v["id"] != "detail" and not v.get("parked")}
paired = {
    mapping[v + "-plate"]["station"]
    for v in paired
    if all(mapping.get(v + "-" + t, {}).get("status") == "在用" for t in ("pin", "plate"))
}
reserve = sum(item["status"] == "备用" for item in mapping.values())
grips = sum(i["handholds"] for i in items)

checks = {v["key"]: v for v in load(out / "verified-library.json")}
raw = {v["key"]: v for v in load(out / "verified.json")}
travel = load(out / "travel.json")
if (travel["failures"] or len(travel["assets"]) != 33 or
        travel["source_sha256"] != {k: raw[k]["sha256"] for k in travel["assets"]}):
    raise ValueError("Rerun travel.py against the verified scenes")
if len(checks) != len(items) or {v["key"] for v in items} != checks.keys() or checks.keys() != raw.keys():
    raise ValueError("Incomplete verification reports")
table = io.StringIO(newline="")
writer = csv.writer(table)
writer.writerow(
    [
        "分类",
        "名称",
        "场景代码",
        "部件数",
        "核对要点",
        "参考链接",
        "修订记录",
        "模型 SHA-256",
        "主视角 SHA-256",
        "第二视角 SHA-256",
        "状态",
        "场地器材",
        "功能",
        "握持区数量",
        "总表动作数",
        "对应动作及所需搭配",
        "补充参考",
    ]
)
parts = 0
scenes = []
pictures = []
for spec in sorted(items, key=lambda s: (groups[s["key"]], s["id"], s["type"])):
    key = spec["key"]
    check = checks[key]
    scene = out / "library" / (key + ".blend")
    audit = out / "audit" / (key + ".json")
    report = load(audit)
    if check["errors"] or raw[key]["errors"] or report["issues"] or report["ends"]:
        raise ValueError("Unresolved issue: " + key)
    if (
        digest(scene) != check["sha256"]
        or check["views"] != raw[key]["views"]
        or digest(out / "models" / scene.name) != raw[key]["sha256"]
    ):
        raise ValueError("Stale file: " + key)
    scenes.extend([scene, audit])
    for view, suffix in (("primary", ""), ("secondary", "-side")):
        image = out / "renders" / (key + suffix + ".png")
        if digest(image) != check["views"][view]["sha256"]:
            raise ValueError("Stale image: " + key)
        pictures.append(image)
    parts += report["objects"]
    note = fixes.get(key, fixes.get(spec["id"], ""))
    entry = mapping[key]
    if bool(entry["actions"]) != (not spec.get("parked") and spec["id"] != "detail"):
        raise ValueError("Unexpected action list for " + key)
    if any(x["k"] not in keys for x in entry["actions"]):
        raise ValueError("Unknown action in " + key)
    if not (spec["handholds"] == len(report["grips"]) == check["handholds"] == raw[key]["handholds"]):
        raise ValueError("Handhold count for " + key)
    matches = "、".join(
        x["n"] + ("（另需" + x["extra"] + "）" if x["extra"] else "") for x in entry["actions"]
    )
    writer.writerow(
        [
            groups[key],
            spec["title"],
            key,
            report["objects"],
            spec["check"],
            spec["reference"],
            note,
            check["sha256"],
            check["views"]["primary"]["sha256"],
            check["views"]["secondary"]["sha256"],
            entry["status"],
            entry["station"],
            entry["mode"],
            spec["handholds"],
            len(entry["actions"]),
            matches,
            spec.get("supportReference", ""),
        ]
    )
index = table.getvalue().encode("utf-8-sig")
(out / "index.csv").write_bytes(index)
(build / "LaiYingDe-Equipment-Index.csv").write_bytes(index)

intro = f"""来硬的 · 健身房器材图册

{len(items)} 个场景，{parts:,} 个独立部件，{len(pictures)} 个视角。
健身房有 {len(stations)} 项器材，其中 {len(paired)} 项可对比挂片、插片两款。三组两用机分别展示两种功能。
含 {len(active)} 个在用机型或功能场景、{reserve} 个暂无对应动作的备用机型和两种配重特写。
检查了 {grips} 处握持区，含不同配重、功能档位及备用款。握点间隙检查是静态建模检查。
actions.csv 列出 {len(master)} 个动作及其器材组合。可调凳可作平凳，杠铃套装包含杠铃片。
index.csv 含逐场景的功能、握持区、关联动作及配套要求。一个动作可关联多件器材或多个机型。
请用 index.csv 按中文名查找代码。参考链接须联网访问。
模型依据实物照片、厂商目录和安装图重建，用于器材辨识。
造型、尺寸和内部传动经过简化，未进行真机测量、承重或运动学验证。
"""
explain_models = """
使用 Blender 4.5 LTS 打开 library 中任意 .blend 即可编辑。
文件自带两台正交相机、材质和棚灯，不依赖本机路径。
按小键盘 0 离开相机视图，按 Home 查看全景。用 F12 渲染默认主视角。
第二台相机名为 Camera | secondary。灯光、相机和背景平面在视口中隐藏，渲染仍可用。

作为资产库使用
解压后在 Blender 的偏好设置 → 文件路径 → 资产库中添加 library 文件夹。
打开资产浏览器，选择该库，按分类找到器材。将集合拖入场景即可复用。
如需单独编辑部件，可以直接打开对应 .blend 文件。
请将 blender_assets.cats.txt 保留在库中，里面记录了分类。

每个资产集合只含器材。audit 目录有各场景的装配检查记录。
travel.json 列出 33 个场景的专项检查，原始模型摘要可与 verified.json 对照。
verified-library.json 是重新打开全部资产后的结果。index.csv 给出场景和渲染图的 SHA-256。
tools/gear-studio 中是建模源码，运行方式见 README.md。
图册、手机及鸿蒙预览的生成还需要完整项目中的目录和许可实拍资源。
"""
explain_pictures = """
renders 中按场景代码命名。主视角为 <代码>.png，第二视角为 <代码>-side.png。
按 index.csv 核对每个视角与相应 Blender 资产文件的 SHA-256。
"""


def bundle(label, files, explanation):
    path = build / ("LaiYingDe-Equipment-" + label + ".zip")
    staged = path.with_suffix(".pending")
    with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", (intro + explanation).encode("utf-8-sig"))
        z.writestr("index.csv", index)
        z.writestr("actions.csv", actions)
        z.write(repo / "LICENSE", "LICENSE")
        z.write(out / "verified-library.json", "verified-library.json")
        for f in files:
            name = f.relative_to(out) if out in f.parents else f.relative_to(repo)
            z.write(
                f,
                name.as_posix(),
                compress_type=ZIP_STORED if f.suffix in (".png", ".blend") else ZIP_DEFLATED,
            )
    with ZipFile(staged) as z:
        names = z.namelist()
        if z.testzip() is not None or len(set(names)) != len(files) + 5:
            raise RuntimeError("Archive verification failed")
    staged.replace(path)
    print(path.name, len(files) + 5, "entries,", path.stat().st_size, "bytes, SHA-256", digest(path))


scenes.append(out / "library/blender_assets.cats.txt")
scenes.extend((out / "travel.json", out / "verified.json"))
scenes.extend(sorted(here.glob("*.py")))
scenes.extend(
    here / f
    for f in (
        "README.md",
        "models.json",
        "review.json",
        "gallery.html",
        "directory.mjs",
        "gallery.mjs",
        "gallery-check.cjs",
    )
)
bundle("Blender", scenes, explain_models)
bundle("PNG", pictures, explain_pictures)
print(f"{len(items)} verified assets, {parts} parts, {len(pictures)} PNG files")
