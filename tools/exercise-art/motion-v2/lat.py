"""Reference pulldown template backed by the approved motion-v1 rig and QA."""

import shutil

import pulldown
import qa_check
from assemblies import high_pulldown
from studio import composite, render_raw, update


def build(scene, poser, body, exercise, output):
    control, wrists = high_pulldown(scene, poser, body, exercise)
    pulldown.bind(scene, poser, control, wrists, 90, body)
    pulldown.camera(scene, "main")
    update()
    qa_check.run_exercise_qa(scene, poser.rig, body, control, output)
    pulldown.camera(scene, "main")
    return control, (1, 16, 31), -0.45


def compare_background(scene, output):
    scene.frame_set(16)
    raw = output / "background-after.png"
    before = output / "background-before.png"
    render_raw(scene, raw, 1024)
    shutil.copyfile(raw, before)
    composite(before, None)
    from studio import BRIGHT

    composite(raw, BRIGHT)
