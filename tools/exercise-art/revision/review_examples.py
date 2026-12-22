"""Review sheets from authored, verified output only. Each camera pair shares its motion."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from evidence import ART, REV, read
from drive_check import require
from publish import picture
from reel import reel


def render():
    main = read(REV / "current-media.json")
    active = read(REV / "approved.json")
    alt = read(REV / "secondary.json")
    scope = read(REV / "scope.json")
    require(read(REV / "汇总.json")["deep"], "Check the complete release first")

    def row(key, sample="end", dual=False):
        require(active[key] == main[key]["primary"], key)
        source = (active[key], alt[key]) if dual else (scope[key]["old"], active[key])
        for path in source:
            folder = (ART / path).resolve()
            require(folder.is_relative_to(ART) and folder.name == key, key)
            report = read(folder / "qa-report.json")
            require(report["exercise"] == key and (not dual or report["passed"]), key)
        return dict(
            key=key, version="主版", name=scope[key]["name"], sample=sample, old=source[0], new=source[1]
        )

    pairs = [
        ("lyd_0087", "end"),
        ("neutral-grip-pull-up", "middle"),
        ("decline-sit-up", "end"),
        ("dumbbell-decline-chest-fly", "middle"),
        ("lyd_0678", "middle"),
        ("ex_2459", "middle"),
        ("lyd_0964", "end"),
        ("knee-to-wall-ankle-dorsiflexion-test", "end"),
    ]
    picture(
        [row(*item) for item in pairs],
        REV / "器械与支撑.jpg",
        "来硬的   /   器械与支撑",
        "同一动作的两次自制渲染。优先看握把、支点和活动范围。",
        w=278,
        label="本轮修订",
    )
    angles = [("lyd_0505", "end"), ("sled-pull", "end"), ("lyd_0772", "middle"), ("lyd_0815", "middle")]
    picture(
        [row(*item, dual=True) for item in angles],
        REV / "动作双机位.jpg",
        "来硬的   /   同一帧的两个机位",
        "左侧观察器械与动作路径，右侧观察发力部位。",
        w=277,
        label="第二机位",
        left_label="主机位",
    )
    for page, index in enumerate(range(0, len(alt), 8), 1):
        keys = list(alt)[index : index + 8]
        picture(
            [row(k, "middle" if k in ("lyd_0772", "lyd_0815", "lyd_0787") else "end", True) for k in keys],
            REV / f"双机位-{page:02d}.jpg",
            "来硬的   /   双机位复核",
            "两个机位使用同一帧。可在总览页暂停切换，逐个确认。",
            start=index + 1,
            label="第二机位",
            left_label="主机位",
        )
    reel(
        "下斜凳动作",
        [
            ("decline-sit-up", "primary", "下斜仰卧起坐"),
            ("dumbbell-decline-crunch-behind-head", "primary", "下斜哑铃卷腹"),
            ("dumbbell-decline-bench-press", "primary", "下斜哑铃卧推"),
            ("dumbbell-decline-chest-fly", "primary", "下斜哑铃飞鸟"),
        ],
    )
    reel(
        "双机位同步",
        [
            ("lyd_0505", "primary", "哑铃罗马尼亚硬拉   /   主机位"),
            ("lyd_0505", "secondary", "臀大肌与腘绳肌"),
            ("sled-pull", "primary", "拉雪橇   /   主机位"),
            ("sled-pull", "secondary", "背阔肌"),
        ],
    )


if __name__ == "__main__":
    render()
