"""Opt-in changes to the rig, isolated to a single Blender render process."""
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVISION_TOOLS = HERE.parent / "revision"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(REVISION_TOOLS)]
import evidence
import revisions

base_v2, base_series = revisions.install_v2, revisions.install_series


def install_v2(ex, recipe):
    base_v2(ex, recipe)
    mode = recipe.get("gear")
    if mode == "incline":
        from incline_support import install
        install()
    elif mode == "incline_press":
        from incline_press import install
        install(ex, recipe)
    elif mode:
        from matched_station import install
        install(ex, mode)


def install_series(ex, design, recipe):
    base_series(ex, design, recipe)
    if recipe.get("gear") == "arc":
        from paired_arc import install
        install()


revisions.install_v2 = install_v2
revisions.install_series = install_series
runpy.run_path(str(REVISION_TOOLS / "render_revision.py"), run_name="__main__")
