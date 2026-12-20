"""Crossfade the two active sides without extinguishing the bracing muscles.

V2 writes the input drive as frame_strength. Preserve that trace for its timing
verification and record the connected V3 region gains separately, after mixing.
"""

from math import isclose, isfinite
from itertools import pairwise


def gains(side, drive, mode):
    if side not in ("L", "R") or not 0 <= drive <= 1:
        raise ValueError("Invalid handover")
    if mode == "brace":
        return (1.0, 1.0)
    if mode == "opposite":
        side = "R" if side == "L" else "L"
    elif mode != "active":
        raise ValueError("Unexpected highlight policy")
    shared = 0.76 * (1 - drive)
    return (drive + shared, shared) if side == "L" else (shared, drive + shared)


def install(options):
    import bpy
    import studio

    records = {}
    channels = {}

    def build(body):
        tree = body.data.materials[0].node_tree
        regions = {n: key for key, n in studio.body_v3.FINE_IDX.items()}
        nodes = {}
        for tex in list(tree.nodes):
            if tex.type != "TEX_IMAGE" or not tex.image or not tex.image.name.startswith("v3_region_pack_"):
                continue
            pack = int(tex.image.name.rsplit("_", 1)[1])
            separate = tex.outputs["Color"].links[0].to_node
            for idx, output in enumerate(separate.outputs):
                for wire in output.links:
                    name = regions[3 * pack + idx]
                    linked = wire.to_node.inputs[1]
                    source = linked.links[0].from_node.inputs["Value"].links[0].from_socket
                    if source.name != "Red" or name in nodes:
                        raise ValueError("Invalid side-mask texture")
                    mask = tree.nodes.new("ShaderNodeMapRange")
                    mask.label = "Handover " + name
                    mask.clamp = True
                    tree.links.new(source, mask.inputs["Value"])
                    tree.links.new(mask.outputs["Result"], linked)
                    nodes[name] = (mask, linked)
        if not set(options) <= nodes.keys() or not nodes:
            raise ValueError("No active region for " + str(options))
        return nodes

    def mix(body, side, strength):
        mat = body.data.materials[0]
        if channels.get("uid") != mat.session_uid:
            channels.update(uid=mat.session_uid, nodes=build(body))
        record = {}
        for name, (node, socket) in channels["nodes"].items():
            if socket.links[0].from_node != node:
                raise ValueError("Disconnected region")
            left, right = gains(side, strength, options.get(name, "active"))
            node.inputs["To Max"].default_value = left
            node.inputs["To Min"].default_value = right
            record[name] = [node.inputs[key].default_value for key in ("To Max", "To Min")]
        frame = bpy.context.scene.frame_current
        if records.setdefault(frame, record) != record:
            raise ValueError("Inconsistent still/animation masks")
        return strength

    studio.highlight_strength = mix
    return records


def verify(qa, options):
    data = qa["region_gains_LR"]
    if len(data) != 90 or set(qa["frame_sides"]) != {"L", "R"}:
        raise ValueError("Missing one side of the handover")
    for frame, side, drive in zip(data, qa["frame_sides"], qa["frame_strength"], strict=True):
        if set(frame) != set(qa["weights"]):
            raise ValueError("Missing region gain")
        for region, values in frame.items():
            target = gains(side, drive, options.get(region, "active"))
            if any(
                not isfinite(x) or not isclose(x, y, abs_tol=1e-5)
                for x, y in zip(values, target, strict=True)
            ):
                raise ValueError("Wrong regional emphasis")
    peak = max(abs(v - w) for a, b in pairwise(data) for k in a for v, w in zip(a[k], b[k], strict=True))
    if peak >= 0.31 or data[0] != data[-1]:
        raise ValueError("Abrupt color change or open seam")
    return round(peak, 5)
