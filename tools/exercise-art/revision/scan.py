"""Fast authoring probe for local poses, deliberately separate from release checks."""
import argparse
import importlib
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, COVER, DATA, REV, read, write
from inputs import Handoff, stem
from qa_check import geometry, segmentation, signed, Patch
from revisions import install_series
from series_input import exercise
from studio import open_studio, update


def frame(rig, body, travel, anatomy):
    rig.sample(travel)
    update()
    mesh, world = geometry(body)
    if not anatomy:
        anatomy.extend(segmentation(body, mesh))
    ids, parts = anatomy
    def xyz(v):
        return [round(float(x)*1000, 1) for x in v]
    def height(k):
        return round(1000*float(world[ids[k], 2].min()), 1)
    out = {"floor": {k: height(k) for k in ids},
           "joints": {k + "." + side: xyz(rig.joint(k, side)) for side in ("L","R")
                      for k in ("upperarm01","lowerarm01","wrist","upperleg01","lowerleg01","foot")},
           "errors": {}, "touch": {}}
    for side in ("L","R"):
        if hasattr(rig, "ankle_targets") and side in rig.ankle_targets:
            out['errors']["ankle."+side] = round(1000*(rig.joint("foot",side)-rig.ankle_targets[side]).length, 2)
    for name, (region, obj) in rig.extra_contacts.items():
        values = signed(world[ids[region]], obj)
        out['touch'][name] = round(float(values.min())*1000, 2)
    if hasattr(rig, "device"):
        obj = rig.device
        out["roller"] = {k:round(1000*float(signed(world[ids[k]], obj).min()),2)
                         for k in ("leg.L","leg.R","trunk","foot.L","foot.R")}
    if args.overlap:
        cache = {}
        def area(k):
            if k not in cache:
                cache[k] = Patch(world, parts[k])
            return cache[k]
        for s in ("L", "R"):
            for k, l in (("upper."+s, "trunk"),("upper."+s, "fore."+s),
                         ("hand."+s, "trunk"),("hand."+s, "head")):
                overlap = area(k).overlap(area(l)) * 1000
                if overlap > 0.05:
                    out["errors"][k+"/"+l] = round(overlap, 1)
    return out


def probe(key):
    scene, p, body = open_studio(ART/"body-v3-v3")
    item = plan[key]
    design = item["design"]
    recipe = {} if args.original else recipes.get(key, {})
    design["params"].update(recipe.get("params", {}))
    ex = exercise(handoff, key, item)
    module = importlib.reload(importlib.import_module("series_"+design["family"]))
    install_series(ex, design, recipe)
    rig = module.create(scene, p, body, ex, design)
    sub = body.modifiers["Subdivision"]
    sub.levels = sub.render_levels
    anatomy = []
    return [frame(rig, body, t, anatomy) for t in args.travel]


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("tag")
    cli.add_argument("keys", nargs="+")
    cli.add_argument("--travel", nargs="+", type=float, default=[0, 0.5, 1])
    cli.add_argument("--original", action="store_true")
    cli.add_argument("--overlap", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    recipes = read(REV/"recipes.json")
    plan = read(COVER/"plan.json")["motions"]
    handoff = Handoff(DATA)
    for key in args.keys:
        print("Probe", key, flush=True)
        write(REV/"study"/stem(args.tag)/(stem(key)+".json"), probe(key))
