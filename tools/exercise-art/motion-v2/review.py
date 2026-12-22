"""Assemble local review sheets and stage reports from checked renders."""

import argparse
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build import sheet
from inputs import Handoff, read, stem

TITLES = {"划船": "rowing", "弯举": "curl", "俯卧撑": "push-up"}


def seconds(report):
    return sum(report[k] for k in ("check_seconds", "render_seconds", "encode_seconds"))


def item_row(r):
    s = r["summary"]
    defaults = "、".join(
        f"{key}={v['value']}"
        for key, v in r["defaults"].items()
        if v["value"] is not None
    )
    deferred = "、".join(r["deferred"])
    flags = "、".join(map(str, sorted({a["frame"] for a in r["violations"]}))) or "0 帧"
    return (
        f"| {r['name']} | `{r['exercise']}` | {'通过' if r['passed'] else '失败'} {s['frames']} 帧 | "
        f"{s['max_penetration_mm']:.2f} / {s['max_contact_mm']:.2f} | {flags} | "
        f"{defaults or '无'} | {deferred or '无'} | {seconds(r):.1f} |"
    )


def report(root, name, records, notes, p1):
    average = statistics.mean(seconds(x) for x in records)
    check_render = statistics.mean(
        x["check_seconds"] + x["render_seconds"] for x in records
    )
    lines = [
        f"# 来硬的 Blender {name}验收",
        "",
        "## 框架",
        "",
        "inputs 读取并核对交接包，assemblies 提供器械和接触点，lat 与 upper 提供动作入口，rigging 接收单一行程并绑定骨架，checks 通过后才由 studio 切换 Eevee。新增模板需要提交支撑点定义、参数到行程/姿势的映射、镜头和逐帧验收项。组装时从场景参数选择器械部件。",
        "",
        "## 逐动作检查",
        "",
        "| 动作 | key | 检查 | 穿入 / 接触偏差（mm） | 超限帧 | 已用默认 | 空值仍未用于该装配 | 总耗时（s） |",
        "| --- | --- | --- | ---: | --- | --- | --- | ---: |",
        *[item_row(x) for x in records],
        "",
        "## 展示约定",
        "",
        "双侧同时工作显示双侧。单侧展示人物左侧，镜头优先看清工作侧。交替弯举在一个 3 秒循环先左后右，各做一次，在伸直位切换高亮。总图中交替动作后两格分别展示左右峰值。",
        "",
        "## 用时与估算",
        "",
        f"检查和渲染平均 {check_render:.1f} 秒/动作，含编码为 {average:.1f} 秒/动作。按相同成本串行出 {p1} 个 P1 约 {average * p1 / 3600:.1f} 小时。未计新增器械、模板开发、人工检查和返工。并行样本的单动作耗时含资源竞争。",
        "",
        "## 待人工确认",
        "",
        *notes,
    ]
    (root / (name + "-report.md")).write_text(
        "\n".join(lines) + "\n", encoding="utf8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pulldown", required=True)
    parser.add_argument("--keys", nargs="+", required=True)
    args = parser.parse_args()
    root = args.out.resolve()
    data = Handoff(args.data)

    def load(k):
        folder = root / stem(k)
        r = read(folder / "qa-report.json")
        assert r["passed"] and len(r["frames"]) == 90 and not r["violations"]
        assert all(
            (folder / (stem(k) + suffix)).is_file()
            for suffix in ("-720.mp4", "-720.webp", "-360.webp")
        )
        return r

    stage1 = load(args.pulldown)
    groups = {}
    if len(args.keys) != len(set(args.keys)):
        parser.error("Review keys must be unique")
    for key in args.keys:
        record = load(key)
        groups.setdefault(record["motion"], []).append(record)
    assert set(groups) == set(TITLES)
    for motion, records in groups.items():
        assert 4 <= len(records) <= 5
        sheet(root, records, TITLES[motion] + "-comparison.png", f"来硬的 · {motion}模板")
    report(
        root,
        "阶段 1",
        [stage1],
        [
            "- 确认底色从 #F2F1EE 提亮到 #F9F8F6 后的人体和轮廓对比。前后对照使用同一帧的透明渲染。",
            "- 高位下拉使用新权重的背阔肌、肱二头肌、菱形肌，前臂仅参与握持。",
        ],
        len(data.entries),
    )
    report(
        root,
        "阶段 2",
        [r for k in TITLES for r in groups[k]],
        [
            "- 确认左右侧显示、交替速度、主机位和支撑版的姿态。各动作按 3 秒成环。",
            "- 流程当前支持本阶段验证的装配和参数组合。其余模板及装配需要继续实现后方可出图。",
            "- 动作 QA 对离散帧求值，视觉验收还需要查看定稿步骤与实际幅度、正反握手型和支撑面。",
        ],
        len(data.entries),
    )


if __name__ == "__main__":
    main()
