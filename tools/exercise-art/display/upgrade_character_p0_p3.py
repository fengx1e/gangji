"""P0 + P3 Character Upgrade for `display/ex_0025-display.blend`.

Adds:
- P0: Self-authored CC0-compatible anatomical eyes (`Head · eyes` skinned to eye.L / eye.R),
  sculpted eyebrows (`Head · eyebrows`), sculpted athletic short cropped hair (`Head · short hair`),
  and subtle head/ear/eyelid/lip contour shading on `anatomy_detail_2k` so the head reads
  clearly as a directional athletic human head even at 360x360.
- Body normal/fiber refinement: dials `Normal Map` strength from 1.12 -> 0.48 and fiber striation
  factor from 0.88 -> 0.45 so muscles remain crisp and sculpted without noisy grain at 360x360.
- P3: Rest-pose `Side L mask` mesh attribute + `Side L weight` / `Side R weight` shader gates on all
  17 muscle highlight mixes so unilateral exercises (e.g. ex_0192) highlight strictly the working side.
"""

from math import cos, pi, radians, sin, sqrt
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
BLEND = HERE / "ex_0025-display.blend"
BODY_NAME = "C • Continuous skin with sculpted muscle definition"
RIG_NAME = "Mannequin · rig"
SKIN_MAT_NAME = "Matte gray skin / catalog muscle weights"

sys.path.insert(0, str(HERE.parent))
from render import MUSCLES  # noqa: E402


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def remove_existing_head_accessories():
    for name in ("Head · eyes", "Head · eyebrows", "Head · short hair"):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
    for mname in ("Head / anatomical eye", "Head / dark eyebrows", "Head / athletic short hair"):
        mat = bpy.data.materials.get(mname)
        if mat is not None:
            bpy.data.materials.remove(mat, do_unlink=True)


def make_eye_material():
    """Monochrome studio anatomical eye: light sclera, dark slate-gray iris, deep pupil, crisp specular."""
    mat = bpy.data.materials.new("Head / anatomical eye")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    bsdf.inputs["Specular IOR Level"].default_value = 0.65

    # UV-driven radial iris from pole (V=0 at front cornea, V=1 at back):
    # Actually we assign a custom "EyeFront" UV or use object/generated coords — even cleaner:
    # UV.x = radial distance from front cornea pole (0 at center of pupil, 1 at equator)!
    uv = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "LINEAR"
    # Pupil (0..0.15) -> dark charcoal iris (0.17..0.34) -> dark limbal ring (0.35..0.40) -> clean studio sclera (0.43..1.0)
    e0 = cr.elements[0]
    e0.position = 0.14
    e0.color = (0.015, 0.016, 0.020, 1.0)
    e1 = cr.elements[1]
    e1.position = 0.18
    e1.color = (0.095, 0.105, 0.120, 1.0)
    e2 = cr.elements.new(0.32)
    e2.color = (0.145, 0.155, 0.170, 1.0)
    e3 = cr.elements.new(0.37)
    e3.color = (0.032, 0.035, 0.042, 1.0)
    e4 = cr.elements.new(0.42)
    e4.color = (0.72, 0.73, 0.75, 1.0)
    e5 = cr.elements.new(0.75)
    e5.color = (0.62, 0.63, 0.65, 1.0)

    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_hair_material(name, base_rgba, roughness=0.76, bump_strength=0.18):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.24

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    # Stretch noise along scalp flow to create fine short-hair strand texture
    mapping.inputs["Scale"].default_value = (18.0, 5.0, 18.0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (
        base_rgba[0] * 0.72, base_rgba[1] * 0.72, base_rgba[2] * 0.72, 1.0
    )
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (
        min(1.0, base_rgba[0] * 1.28), min(1.0, base_rgba[1] * 1.28), min(1.0, base_rgba[2] * 1.28), 1.0
    )

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.002

    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def bind_to_rig(obj, rig, bone_weights_fn):
    """Attach `obj` to `rig` cleanly with an Armature modifier and vertex groups."""
    obj.parent = rig
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    arm = obj.modifiers.new("Armature", "ARMATURE")
    arm.object = rig
    arm.use_deform_preserve_volume = True

    groups = {}
    for v in obj.data.vertices:
        bname = bone_weights_fn(v.co)
        vg = groups.get(bname)
        if vg is None:
            vg = obj.vertex_groups.new(name=bname)
            groups[bname] = vg
        vg.add([v.index], 1.0, "REPLACE")


def build_eyes(scene, rig):
    """Build anatomical left & right eyeballs positioned at exact MPFB eye.L / eye.R bone centers."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    radius = 0.0138
    centers = {
        "L": rig.data.bones["eye.L"].head_local + Vector((0.0, -0.0032, 0.0002)),
        "R": rig.data.bones["eye.R"].head_local + Vector((0.0, -0.0032, 0.0002)),
    }
    for side, center in centers.items():
        ret = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=radius)
        verts = ret["verts"]
        for v in verts:
            # Compute angular distance from front -Y pole for crisp radial iris UV
            d = v.co.normalized()
            # Front is -Y => cos_theta = -d.y in [-1, 1]
            ang = 0.0
            cy = max(-1.0, min(1.0, -d.y))
            import math
            ang = math.acos(cy) / (pi * 0.5)  # 0 at cornea front, 1 at equator
            v.co += center
            v.tag = (side == "L")
        for f in bm.faces:
            if all(v in verts for v in f.verts):
                f.smooth = True
                for loop in f.loops:
                    d = (loop.vert.co - center).normalized()
                    cy = max(-1.0, min(1.0, -d.y))
                    import math
                    rad_u = math.acos(cy) / (pi * 0.5)
                    loop[uv_layer].uv = (min(1.0, rad_u), 0.5)

    mesh = bpy.data.meshes.new("Head · eyes")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Head · eyes", mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(make_eye_material())
    bind_to_rig(obj, rig, lambda co: "eye.L" if co.x >= 0.0 else "eye.R")
    return obj


def build_eyebrows(scene, rig, body):
    """Build clean sculpted masculine athletic eyebrows conformed directly to the MPFB brow ridge."""
    bvh = BVHTree.FromPolygons(
        [v.co.copy() for v in body.data.vertices],
        [p.vertices[:] for p in body.data.polygons],
    )
    bm = bmesh.new()
    for sx in (1.0, -1.0):
        # 11 lengthwise stations from inner brow (x=0.011) across arch to outer tail (x=0.052)
        n_u = 11
        n_v = 5
        grid = []
        for iu in range(n_u):
            u = iu / float(n_u - 1)
            x = sx * (0.0115 + u * 0.0415)
            # Subtle athletic arch peaking around u = 0.65, tapering cleanly at inner & outer ends
            z_mid = 1.6248 + 0.0048 * sin(u * pi * 0.85) - 0.0018 * (u ** 2)
            half_h = 0.0044 * (1.0 - 0.50 * (u ** 1.6)) * (0.76 + 0.24 * sin(min(1.0, u * 3.0) * pi * 0.5))
            thick = 0.0028 * (1.0 - 0.45 * (u ** 1.8))
            col = []
            for iv in range(n_v):
                v_t = (iv / float(n_v - 1)) * 2.0 - 1.0  # -1..+1 across brow height
                z = z_mid + v_t * half_h
                probe = Vector((x, -0.18, z))
                loc, nrm, _, _ = bvh.find_nearest(probe)
                # Slightly round the cross-section profile
                bulge = max(0.0004, thick * cos(v_t * pi * 0.45))
                p = loc + nrm.normalized() * bulge
                col.append(bm.verts.new(p))
            grid.append(col)

        for iu in range(n_u - 1):
            for iv in range(n_v - 1):
                v00, v01 = grid[iu][iv], grid[iu][iv + 1]
                v11, v10 = grid[iu + 1][iv + 1], grid[iu + 1][iv]
                verts_f = (v00, v10, v11, v01) if sx > 0 else (v00, v01, v11, v10)
                f = bm.faces.new(verts_f)
                f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Head · eyebrows")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Head · eyebrows", mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(make_hair_material("Head / dark eyebrows", (0.042, 0.044, 0.048), roughness=0.84, bump_strength=0.14))
    bind_to_rig(obj, rig, lambda co: "head")
    return obj


def _hair_height_field(co):
    """Signed athletic short-hairline function (> 0 inside cropped hair region, <= 0 outside).
    Coordinates in rest pose:
      Top of skull: Z ≈ 1.719, Y ≈ -0.056
      Brow ridge:   Z ≈ 1.628, Y ≈ -0.150
      Ear center:   X ≈ ±0.080, Y ≈ -0.034, Z ≈ 1.606 (kept 100% uncovered!)
      Back of head: Y ≈ +0.049, nape Z ≈ 1.560
    """
    ax = abs(co.x)
    y = co.y
    z = co.z
    if z < 1.545:
        return -1.0

    # Front-to-back factor: f=0 at forehead (y=-0.145), f=1 at back of skull (y=+0.045)
    f_back = smoothstep(-0.145, 0.035, y)

    # 1. Forehead hairline (classic athletic slightly-squared hairline with subtle temple corner)
    #    Center forehead starts at Z = 1.662, rises very slightly at temple corner (ax=0.055 -> 1.668),
    #    then drops into crisp sideburn tab in front of ear (ax>0.068, y ~ -0.075..-0.045 -> Z = 1.610).
    forehead_z = 1.662 + 0.008 * smoothstep(0.028, 0.056, ax) - 0.048 * smoothstep(0.056, 0.074, ax)

    # 2. Ear clearance arch (strictly keep the ear shell X > 0.066, Y in [-0.052, -0.006] uncovered!)
    ear_dist = sqrt(((y - (-0.030)) / 0.028) ** 2 + ((z - 1.602) / 0.034) ** 2)
    ear_cut = 0.022 * (1.0 - smoothstep(0.70, 1.25, ear_dist)) * smoothstep(0.054, 0.072, ax)

    # 3. Back-of-head tapered nape hairline (drops smoothly to Z = 1.564 at back centerline)
    nape_z = 1.564 + 0.022 * smoothstep(0.032, 0.074, ax)

    # Blend hairline Z from forehead -> side/temple -> nape
    base_z = forehead_z * (1.0 - f_back) + nape_z * f_back + ear_cut

    # Also trim front sideburn boundary so hair never creeps onto cheek/eyebrow
    cheek_cut = 0.020 * smoothstep(-0.075, -0.105, y) * smoothstep(0.050, 0.072, ax) * (1.0 - smoothstep(1.648, 1.668, z))
    return (z - base_z) - cheek_cut


def build_short_hair(scene, rig, body):
    """Build clean sculpted athletic short cropped hair directly from the MPFB scalp topology."""
    bm_src = bmesh.new()
    bm_src.from_mesh(body.data)
    bm_src.verts.ensure_lookup_table()
    bm_src.faces.ensure_lookup_table()

    # Keep only scalp faces whose vertices are inside the athletic hairline
    keep_faces = []
    for f in bm_src.faces:
        vals = [_hair_height_field(v.co) for v in f.verts]
        if max(vals) > 0.0005 and sum(vals) / len(vals) > -0.003:
            keep_faces.append(f)

    # Create clean standalone bmesh from those scalp faces
    bm = bmesh.new()
    vmap = {}
    for f in keep_faces:
        new_verts = []
        for v in f.verts:
            nv = vmap.get(v.index)
            if nv is None:
                nv = bm.verts.new(v.co.copy())
                vmap[v.index] = nv
            new_verts.append(nv)
        try:
            nf = bm.faces.new(new_verts)
            nf.smooth = True
        except ValueError:
            pass
    bm_src.free()

    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Lightly smooth boundary edge loop to eliminate any staircase jaggies along the hairline
    boundary_verts = [v for v in bm.verts if v.is_boundary]
    for _ in range(4):
        new_pos = {}
        for v in boundary_verts:
            b_nbrs = [e.other_vert(v).co for e in v.link_edges if e.is_boundary]
            if len(b_nbrs) == 2:
                new_pos[v] = v.co * 0.5 + (b_nbrs[0] + b_nbrs[1]) * 0.25
        for v, p in new_pos.items():
            v.co = p

    # Extrude scalp outward with athletic crew-cut volume profile (fuller on crown/front, tapered fade on sides/nape!)
    orig_verts = list(bm.verts)
    orig_normals = {v: v.normal.copy() for v in orig_verts}
    orig_cos = {v: v.co.copy() for v in orig_verts}

    # First seat inner shell 1.5 mm inside skull so hairline edge never floats
    for v in orig_verts:
        v.co = orig_cos[v] - orig_normals[v] * 0.0015

    ret = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    extruded_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]

    # Map extruded verts back to nearest original vert position
    for v in extruded_verts:
        co = v.co
        # Reconstruct approximate original surface point & normal
        # Compute crown fullness: thickest on top/front-top (z > 1.685 -> ~11 mm), tapering to 2.5 mm at hairline & fade sides
        h_val = max(0.0, _hair_height_field(co))
        edge_fade = smoothstep(0.0, 0.022, h_val)
        crown_boost = smoothstep(1.655, 1.715, co.z)
        front_quiff = smoothstep(-0.07, -0.135, co.y) * smoothstep(1.665, 1.710, co.z) * (1.0 - smoothstep(0.04, 0.075, abs(co.x)))
        thickness = 0.0018 + edge_fade * (0.0026 + 0.0048 * crown_boost + 0.0030 * front_quiff)
        nrm = v.normal.normalized()
        # Slightly bias front-top hair upward/forward for natural cropped crew-cut silhouette
        nrm = (nrm + Vector((0.0, -0.08 * front_quiff, 0.16 * crown_boost))).normalized()
        v.co = co + nrm * (thickness + 0.0015)

    for f in bm.faces:
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new("Head · short hair")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new("Head · short hair", mesh)
    scene.collection.objects.link(obj)
    # One level of smooth subdivision for super clean organic hairline & silhouette
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    obj.data.materials.append(
        make_hair_material("Head / athletic short hair", (0.055, 0.058, 0.064), roughness=0.80, bump_strength=0.22)
    )
    bind_to_rig(obj, rig, lambda co: "head")
    return obj


def enhance_face_ear_contours_and_soften_fibers(body, mat):
    """1. Bake subtle anatomical crease/cavity shading for ears, eyelids, nostrils, and mouth into
       the head region of `anatomy_detail_2k` (R channel) so facial contours read crisply at 360x360.
       2. Dial down body `Normal Map` strength (1.12 -> 0.48) and fiber striation fac (0.88 -> 0.45)
       per P0/ex_0025 spec so muscles stay sculpted without noisy grain.
    """
    nt = mat.node_tree
    nm = nt.nodes.get("Normal Map")
    if nm is not None:
        nm.inputs["Strength"].default_value = 0.48
    for n in nt.nodes:
        if n.label == "Directional muscle fiber striations":
            n.inputs[0].default_value = 0.45
        elif n.label == "Crisp inter-muscle boundary creases":
            n.inputs[0].default_value = 0.88

    # Compute clean vertex concavity on head (z > 1.50) and paint into `anatomy_detail_2k` R channel
    img = bpy.data.images.get("anatomy_detail_2k")
    if img is None:
        return
    w, h = img.size
    pix = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))

    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.active

    # Vertex concavity: positive when vertex sits recessed below neighbors (ear concha, eyelid crease, nostril, lip line)
    concavity = {}
    for v in bm.verts:
        if v.co.z < 1.495:
            continue
        nbrs = [e.other_vert(v).co for e in v.link_edges]
        if not nbrs:
            continue
        avg = sum(nbrs, Vector((0, 0, 0))) / float(len(nbrs))
        # Dot of (avg - v.co) with vertex normal: positive in recessed creases!
        c = (avg - v.co).dot(v.normal)
        # Boost slightly in ear, eye, nose, and mouth zones
        ax, y, z = abs(v.co.x), v.co.y, v.co.z
        in_ear = ax > 0.062 and -0.065 < y < 0.005 and 1.565 < z < 1.640
        in_eye = 0.010 < ax < 0.052 and y < -0.105 and 1.592 < z < 1.630
        in_mouth_nose = ax < 0.036 and y < -0.115 and 1.525 < z < 1.590
        gain = 190.0 if in_ear else (175.0 if in_eye else (150.0 if in_mouth_nose else 70.0))
        val = max(0.0, min(0.88, c * gain))
        # Subtle lip-line accent right at mouth seam (z ≈ 1.545, y < -0.130)
        if ax < 0.025 and y < -0.132 and abs(z - 1.545) < 0.003:
            val = max(val, 0.42 * (1.0 - ax / 0.025))
        concavity[v.index] = val

    # Rasterize head vertex concavity cleanly into a small mask then splat into R channel
    head_r = np.zeros((h, w), dtype=np.float32)
    head_cnt = np.zeros((h, w), dtype=np.float32)
    for f in bm.faces:
        if f.verts[0].co.z < 1.495:
            continue
        # Sample triangle vertices + centroid for dense coverage on 2K map
        uvs = [loop[uv_layer].uv for loop in f.loops]
        vals = [concavity.get(loop.vert.index, 0.0) for loop in f.loops]
        # Barycentric oversampling across each head polygon
        cu = sum(u.x for u in uvs) / len(uvs)
        cv = sum(u.y for u in uvs) / len(uvs)
        cval = sum(vals) / len(vals)
        samples = [(u.x, u.y, val) for u, val in zip(uvs, vals)] + [(cu, cv, cval)]
        for i in range(len(uvs)):
            u0, u1 = uvs[i], uvs[(i + 1) % len(uvs)]
            v0, v1 = vals[i], vals[(i + 1) % len(vals)]
            samples.append(((u0.x + u1.x) * 0.5, (u0.y + u1.y) * 0.5, (v0 + v1) * 0.5))
        for su, sv, sval in samples:
            px = int(max(0, min(w - 1, round(su * (w - 1)))))
            py = int(max(0, min(h - 1, round(sv * (h - 1)))))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    qx = max(0, min(w - 1, px + dx))
                    qy = max(0, min(h - 1, py + dy))
                    wt = 1.0 if (dx == 0 and dy == 0) else 0.5
                    head_r[qy, qx] += sval * wt
                    head_cnt[qy, qx] += wt

    bm.free()
    mask = head_cnt > 0
    avg_r = np.zeros_like(head_r)
    avg_r[mask] = head_r[mask] / head_cnt[mask]
    # Blend head contour creases cleanly into R channel (preserving existing body creases everywhere else!)
    pix[:, :, 0] = np.where(mask, np.maximum(pix[:, :, 0], avg_r), pix[:, :, 0])
    img.pixels.foreach_set(pix.ravel())
    img.pack()


def install_p3_side_gating(body, mat):
    """P3: Add permanent rest-pose `Side L mask` attribute on body mesh and wire `Side L weight` /
    `Side R weight` gating into all 17 muscle highlight mixes in the skin shader.
    """
    mesh = body.data
    attr = mesh.attributes.get("Side L mask")
    if attr is None:
        attr = mesh.attributes.new(name="Side L mask", type="FLOAT", domain="POINT")
    side_vals = [smoothstep(-0.008, 0.008, v.co.x) for v in mesh.vertices]
    attr.data.foreach_set("value", side_vals)

    nt = mat.node_tree
    # Remove any previous P3 nodes for clean idempotency
    for n in list(nt.nodes):
        if n.label.startswith("P3 "):
            nt.nodes.remove(n)

    attr_node = nt.nodes.new("ShaderNodeAttribute")
    attr_node.attribute_name = "Side L mask"
    attr_node.label = "P3 Side L mask"
    attr_node.location = (-1200, 600)

    val_l = nt.nodes.new("ShaderNodeValue")
    val_l.label = "P3 Side L weight"
    val_l.outputs[0].default_value = 1.0
    val_l.location = (-1200, 440)

    val_r = nt.nodes.new("ShaderNodeValue")
    val_r.label = "P3 Side R weight"
    val_r.outputs[0].default_value = 1.0
    val_r.location = (-1200, 320)

    # side_gate = mix(val_r, val_l, Side L mask) = R_w * (1 - mask) + L_w * mask
    inv_m = nt.nodes.new("ShaderNodeMath")
    inv_m.operation = "SUBTRACT"
    inv_m.label = "P3 Side R mask"
    inv_m.inputs[0].default_value = 1.0
    inv_m.location = (-980, 520)

    mul_l = nt.nodes.new("ShaderNodeMath")
    mul_l.operation = "MULTIPLY"
    mul_l.label = "P3 L term"
    mul_l.location = (-980, 380)

    mul_r = nt.nodes.new("ShaderNodeMath")
    mul_r.operation = "MULTIPLY"
    mul_r.label = "P3 R term"
    mul_r.location = (-780, 520)

    side_gate = nt.nodes.new("ShaderNodeMath")
    side_gate.operation = "ADD"
    side_gate.use_clamp = True
    side_gate.label = "P3 Side gate"
    side_gate.location = (-580, 440)

    nt.links.new(attr_node.outputs["Fac"], inv_m.inputs[1])
    nt.links.new(attr_node.outputs["Fac"], mul_l.inputs[0])
    nt.links.new(val_l.outputs["Value"], mul_l.inputs[1])
    nt.links.new(inv_m.outputs["Value"], mul_r.inputs[0])
    nt.links.new(val_r.outputs["Value"], mul_r.inputs[1])
    nt.links.new(mul_l.outputs["Value"], side_gate.inputs[0])
    nt.links.new(mul_r.outputs["Value"], side_gate.inputs[1])

    # Splice a MULTIPLY node between every muscle's `<muscle> exercise strength` Map Range and its Mix_RGB Fac!
    brushes = {n.label: n for n in nt.nodes if n.type == "MIX_RGB" and n.label in MUSCLES}
    ranges = {n.label: n for n in nt.nodes if n.type == "MAP_RANGE"}
    for name, brush in brushes.items():
        mr = ranges.get(f"{name} exercise strength")
        if mr is None:
            continue
        fac_in = brush.inputs[0]
        for lk in list(fac_in.links):
            nt.links.remove(lk)
        gate = nt.nodes.new("ShaderNodeMath")
        gate.operation = "MULTIPLY"
        gate.use_clamp = True
        gate.label = f"P3 gate {name}"
        gate.location = (brush.location.x - 160, brush.location.y + 80)
        nt.links.new(mr.outputs[0], gate.inputs[0])
        nt.links.new(side_gate.outputs["Value"], gate.inputs[1])
        nt.links.new(gate.outputs["Value"], fac_in)

    print(f"Wired P3 side gating into {len(brushes)} muscle highlight channels.")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    scene = bpy.data.scenes["杠铃卧推 · ex_0025"]
    bpy.context.window.scene = scene
    rig = bpy.data.objects[RIG_NAME]
    body = bpy.data.objects[BODY_NAME]
    mat = bpy.data.materials[SKIN_MAT_NAME]

    remove_existing_head_accessories()
    build_eyes(scene, rig)
    build_eyebrows(scene, rig, body)
    build_short_hair(scene, rig, body)
    enhance_face_ear_contours_and_soften_fibers(body, mat)
    install_p3_side_gating(body, mat)

    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    print(f"Saved upgraded character to {BLEND}")


if __name__ == "__main__":
    main()
