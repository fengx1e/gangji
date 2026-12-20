"""Local adapters. The outer process creates an isolated Blender scene per key."""

from importlib import import_module


def adapt(ex, recipe, design=None):
    name = recipe["adapter"]
    if name not in {
        "racks",
        "power",
        "station",
        "decline",
        "benches",
        "weights",
        "movement",
        "water",
        "props",
        "suspension",
        "floor",
        "stretch",
        "elastic",
        "bells",
        "carry",
        "bars",
        "stride",
        "flow",
    }:
        raise ValueError(name)
    module = "stride_loads" if name == "stride" and design is None else "refine_" + name
    import_module(module).install(ex, recipe, design)
    if recipe.get("support_revision"):
        import skin_support

        skin_support.install(design["rig"])
