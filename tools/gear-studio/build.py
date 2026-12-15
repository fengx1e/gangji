"""Run only in a new Blender background process, never in an open work session."""

import argparse
import importlib
import json
import sys
from pathlib import Path

import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
sys.dont_write_bytecode = True
if not bpy.app.background:
    raise RuntimeError("Use blender -b --factory-startup")
ap = argparse.ArgumentParser()
ap.add_argument("keys", nargs="*")
ap.add_argument("--out", type=Path, default=here.parents[1] / "build/gear-v3")
ap.add_argument("--size", type=int, default=896)
ap.add_argument("--samples", type=int, default=36)
ap.add_argument("--audit", action="store_true")
ap.add_argument("--angles", action="store_true", help="Rank candidate camera angles for grip visibility")
ap.add_argument("--draft", action="store_true")
ap.add_argument("--cpu", action="store_true")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
args.out = args.out.resolve()
if args.samples < 1 or args.size < 16:
    ap.error("Positive samples and image size >= 16 required")
if args.draft and args.audit:
    ap.error("Choose one mode")
for subdir in ["models", "renders", "audit", "draft"]:
    (args.out / subdir).mkdir(parents=True, exist_ok=True)
items = json.loads((here / "models.json").read_text("utf8"))
bykey = {d["key"]: d for d in items}
if len(bykey) != len(items):
    raise ValueError("Duplicate key")
unknown = set(args.keys) - bykey.keys()
if unknown:
    ap.error("Unknown scene(s) " + ", ".join(sorted(unknown)))
failures = []
for key in args.keys or bykey:
    spec = bykey[key]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Reload only our scene modules. Blender add-ons need to survive scene resets.
    for source in here.glob("*.py"):
        mod = sys.modules.get(source.stem)
        if mod is not None and getattr(mod, "__file__", None) == str(source):
            del sys.modules[source.stem]
    import studio

    model = importlib.import_module(spec["module"])
    studio.make(spec, getattr(model, spec.get("builder", key.replace("-", "_"))), args)
    if args.audit:
        report = json.loads((args.out / "audit" / (key + ".json")).read_text("utf8"))
        if report["issues"] or report["ends"]:
            failures.append(key)
if failures:
    raise RuntimeError(f"Geometry review needed: {failures}")
