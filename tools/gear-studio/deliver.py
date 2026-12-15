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
out = build / "gear-v2"


def load(path):
    return json.loads(path.read_text("utf8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


items = load(here / "models.json")
groups = load(out / "catalog.json")
fixes = load(here / "review.json")
checks = {v["key"]: v for v in load(out / "verified-library.json")}
raw = {v["key"]: v for v in load(out / "verified.json")}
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
    if report["counts"].get("Stack plate"):
        note += "调整配重塔护板与配重片之间的间隙。"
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
        ]
    )
index = table.getvalue().encode("utf-8-sig")
(out / "index.csv").write_bytes(index)

intro = f"""杠迹 · 健身房器材图册

{len(items)} 个场景，{parts:,} 个独立部件，{len(pictures)} 个视角。
95 类器材中有 31 类各含挂片、插片两款。另有两种配重特写。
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
verified-library.json 是重新打开全部资产后的结果。index.csv 给出场景和渲染图的 SHA-256。
tools/gear-studio 中是建模源码，运行方式见 README.md。
图册、手机及鸿蒙预览的生成还需要完整项目中的目录和许可实拍资源。
"""
explain_pictures = """
renders 中按场景代码命名。主视角为 <代码>.png，第二视角为 <代码>-side.png。
按 index.csv 核对每个视角与相应 Blender 资产文件的 SHA-256。
"""


def bundle(label, files, explanation):
    path = build / ("Gangji-Equipment-" + label + ".zip")
    staged = path.with_suffix(".pending")
    with ZipFile(staged, "w", compression=ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", (intro + explanation).encode("utf-8-sig"))
        z.writestr("index.csv", index)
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
        if z.testzip() is not None or len(set(names)) != len(files) + 4:
            raise RuntimeError("Archive verification failed")
    staged.replace(path)
    print(path.name, len(files) + 4, "entries,", path.stat().st_size, "bytes, SHA-256", digest(path))


scenes.append(out / "library/blender_assets.cats.txt")
scenes.extend(sorted(here.glob("*.py")))
scenes.extend(
    here / f
    for f in (
        "README.md",
        "models.json",
        "review.json",
        "gallery.html",
        "gallery.mjs",
        "gallery-check.cjs",
    )
)
bundle("Blender", scenes, explain_models)
bundle("PNG", pictures, explain_pictures)
print(f"{len(items)} verified assets, {parts} parts, {len(pictures)} PNG files")
