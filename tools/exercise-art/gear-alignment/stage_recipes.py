"""Reproduce only selected gear recipes in a fresh work directory."""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from assemble import read, require, save
from directions import REPLAYED


def stage(root, prepared):
    root = root.resolve(strict=True)
    prepared = prepared.resolve()
    require(prepared.parent == root and not prepared.exists(), "Choose a new child of the art directory")
    selected = read(HERE / "recipes.json")
    queue = read(root / "revision-3/queue.json")
    base = read(root / "revision-2/recipes.json")
    primary = {k: item["recipe"] for k, item in selected["main"].items()}
    alternate = {k: item["recipe"] for k, item in selected["alternative"].items()}
    require((len(primary), len(alternate)) == (11, 17), "Wrong R4 selection")
    require(not set(primary).intersection(REPLAYED), "Measurements are not new primary renders")
    primary.update({k: dict(base[k], gear="direct") for k in sorted(REPLAYED)})
    require(set(primary) | set(alternate) <= set(queue), "Unknown action")
    prepared.mkdir()
    save(prepared / "queue.json", queue)
    save(prepared / "recipes.json", primary)
    save(prepared / "other-versions.json", alternate)
    for channel, batch in selected.items():
        for tag in sorted({item["tag"] for item in batch.values()}):
            keys = [k for k, item in batch.items() if item["tag"] == tag]
            option = " --alternatives" if channel == "alternative" else ""
            print(tag, "full", " ".join(keys) + option)
    print("measure01 check", " ".join(sorted(REPLAYED)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("art", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    stage(a.art, a.output)
