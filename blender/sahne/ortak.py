"""Shared helpers for Claude's critical scenes (docs/KORKU-KARELER.md §1.3).

A critical scene is built onto ChatGPT's finished geometry, not at the origin: it raycasts the
surfaces it lies on (the target objects) so a crust, a stain or a print follows every tread,
board and nosing it crosses.
"""
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DOWN = Vector((0.0, 0.0, -1.0))
UP = Vector((0.0, 0.0, 1.0))


def surface(targets, owners=None):
    """One BVH tree of the evaluated target meshes in world space, in the triangles the
    renderer draws: a warped board's faces are not flat, and split any other way a crust
    would dip under them. owners: a list that is filled with one number per triangle, the
    index of the target it belongs to, so that a raycast's index tells which board or tread
    was hit."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    verts, triangles = [], []
    for k, obj in enumerate(targets):
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        base = len(verts)
        mw = obj.matrix_world
        verts.extend(mw @ v.co for v in mesh.vertices)
        triangles.extend([base + i for i in t.vertices] for t in mesh.loop_triangles)
        if owners is not None:
            owners.extend([k] * len(mesh.loop_triangles))
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, triangles, all_triangles=True, epsilon=0.0)


def drop(tree, xy, ztop):
    """First surface below (x, y) from ztop: (location, normal) or None."""
    loc, normal, _, _ = tree.ray_cast(Vector((xy.x, xy.y, ztop)), DOWN)
    if loc is None:
        return None
    if normal.z < 0:
        normal = -normal
    return loc, normal


# --- Noise on numpy arrays, for what is painted or sculpted point by point ---------------

def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + (seed * 1013904223) % 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF).astype(np.float32) / 16777215.0


def vnoise(x, y, seed):
    """Value noise in 0..1 on arrays."""
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
    ix, iy = x0.astype(np.int64), y0.astype(np.int64)
    a, b = hash2(ix, iy, seed), hash2(ix + 1, iy, seed)
    c, d = hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy).astype(np.float32)


def fbm(x, y, seed, octaves=4):
    total, amp, norm = 0.0, 0.5, 0.0
    for o in range(octaves):
        f = 2.0 ** o
        total = total + amp * vnoise(x * f + 17.3 * o, y * f - 9.1 * o, seed + 101 * o)
        norm += amp
        amp *= 0.5
    return total / norm


def cells(x, y, seed):
    """Worley cells: distance to the nearest and the second nearest point, the cell's own
    random number."""
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    f1 = np.full(x.shape, 9.0, np.float32)
    f2 = np.full(x.shape, 9.0, np.float32)
    ident = np.zeros(x.shape, np.float32)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cx, cy = ix + dx, iy + dy
            dist = np.hypot(x - (cx + hash2(cx, cy, seed)), y - (cy + hash2(cx, cy, seed + 7)))
            closer = dist < f1
            f2 = np.where(closer, f1, np.minimum(f2, dist))
            ident = np.where(closer, hash2(cx, cy, seed + 13), ident)
            f1 = np.where(closer, dist, f1)
    return f1, f2, ident


def smooth_step(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blur(a, radius):
    """Three box blurs, close to a Gaussian of that radius in texels."""
    r = max(1, round(radius))
    for _ in range(3):
        for axis in (0, 1):
            pad = [(r + 1, r) if k == axis else (0, 0) for k in (0, 1)]
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
            hi = c[2 * r + 1:] if axis == 0 else c[:, 2 * r + 1:]
            lo = c[:-(2 * r + 1)] if axis == 0 else c[:, :-(2 * r + 1)]
            a = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return a


def material(name, color, roughness, specular=0.5):
    """A plain dried-matter material: kept for the critical scene's own look in every pass."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = (*color, 1.0)
    return mat


def crust_material(name, thick, mid, thin, attribute="incelik", coverage="kaplama",
                   silt=(0.11, 0.092, 0.072)):
    """Dried blood and mud: near-black and faintly glossy where thick, rust-brown and matt
    where it thins out, mottled. The mesh carries the thinness (0 thick .. 1 thin) as a
    point attribute; the material reads it, so it works in Cycles and EEVEE alike."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = attribute
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mottle = nt.nodes.new("ShaderNodeTexNoise")
    mottle.inputs["Scale"].default_value = 35.0
    mottle.inputs["Detail"].default_value = 8.0
    nt.links.new(coord.outputs["Object"], mottle.inputs["Vector"])
    mix_in = nt.nodes.new("ShaderNodeMath")
    mix_in.operation = "MULTIPLY_ADD"
    mix_in.inputs[1].default_value = 0.08
    nt.links.new(mottle.outputs["Fac"], mix_in.inputs[0])
    nt.links.new(attr.outputs["Fac"], mix_in.inputs[2])
    mix_in.inputs[2].default_value = 0.0
    shift = nt.nodes.new("ShaderNodeMath")
    shift.operation = "SUBTRACT"
    nt.links.new(mix_in.outputs[0], shift.inputs[0])
    shift.inputs[1].default_value = 0.17
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.05, (*thick, 1.0)
    els[1].position, els[1].color = 0.95, (*thin, 1.0)
    e = els.new(0.5)
    e.color = (*mid, 1.0)
    nt.links.new(shift.outputs[0], ramp.inputs["Fac"])
    patches = nt.nodes.new("ShaderNodeTexNoise")
    patches.inputs["Scale"].default_value = 6.0
    nt.links.new(coord.outputs["Object"], patches.inputs["Vector"])
    silt_amount = nt.nodes.new("ShaderNodeMapRange")
    silt_amount.inputs["From Min"].default_value = 0.5
    silt_amount.inputs["From Max"].default_value = 0.72
    silt_amount.inputs["To Max"].default_value = 0.25
    nt.links.new(patches.outputs["Fac"], silt_amount.inputs["Value"])
    silted = nt.nodes.new("ShaderNodeMix")
    silted.data_type = "RGBA"
    silted.inputs["B"].default_value = (*silt, 1.0)
    nt.links.new(silt_amount.outputs["Result"], silted.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], silted.inputs["A"])
    nt.links.new(silted.outputs["Result"], bsdf.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.85
    rough.inputs["To Max"].default_value = 0.95
    nt.links.new(shift.outputs[0], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    # Dried blood is dead matte: any specular turns it lilac-grey at the floor's grazing angle.
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 400.0
    nt.links.new(coord.outputs["Object"], grain.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(grain.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    cover = nt.nodes.new("ShaderNodeAttribute")
    cover.attribute_name = coverage
    edge = nt.nodes.new("ShaderNodeMapRange")
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value = 0.27
    edge.inputs["From Max"].default_value = 0.36
    nt.links.new(cover.outputs["Fac"], edge.inputs["Value"])
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    soak = nt.nodes.new("ShaderNodeMath")  # thin crust lets the wood grain through
    soak.operation = "MULTIPLY_ADD"
    soak.inputs[1].default_value = -0.5
    soak.inputs[2].default_value = 1.0
    nt.links.new(attr.outputs["Fac"], soak.inputs[0])
    opacity = nt.nodes.new("ShaderNodeMath")
    opacity.operation = "MULTIPLY"
    nt.links.new(edge.outputs["Result"], opacity.inputs[0])
    nt.links.new(soak.outputs[0], opacity.inputs[1])
    nt.links.new(opacity.outputs[0], mix.inputs["Fac"])
    nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (*mid, 1.0)
    return mat


def blended(mat):
    """Lets a material tint what lies under it in EEVEE too (Cycles does it anyway)."""
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    return mat


def painted_crust_material(name, colour, data, tint=(0.16, 0.085, 0.062)):
    """A dried stain painted into two images in the plan of the floor (UV): colour is the
    opaque matter's own colour; data holds, as red, green and blue, how opaque it is there,
    how strongly the bare floor around it is stained (the floor shows through, tinted) and
    how thick it stands (bump, and the faint sheen of a thick dried crust)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    textures = []
    for image in (colour, data):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.extension = "CLIP"
        tex.interpolation = "Cubic"
        nt.links.new(coord.outputs["UV"], tex.inputs["Vector"])
        textures.append(tex)
    split = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(textures[1].outputs["Color"], split.inputs["Color"])
    nt.links.new(textures[0].outputs["Color"], bsdf.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.92
    rough.inputs["To Max"].default_value = 0.62
    nt.links.new(split.outputs["Blue"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    sheen = nt.nodes.new("ShaderNodeMath")
    sheen.operation = "MULTIPLY"
    sheen.inputs[1].default_value = 0.1
    nt.links.new(split.outputs["Blue"], sheen.inputs[0])
    nt.links.new(sheen.outputs[0], bsdf.inputs["Specular IOR Level"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.5
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(split.outputs["Blue"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    stain = nt.nodes.new("ShaderNodeMix")
    stain.data_type = "RGBA"
    stain.inputs["A"].default_value = (1.0, 1.0, 1.0, 1.0)
    stain.inputs["B"].default_value = (*tint, 1.0)
    nt.links.new(split.outputs["Green"], stain.inputs["Factor"])
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(stain.outputs["Result"], clear.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(split.outputs["Red"], mix.inputs["Fac"])
    nt.links.new(clear.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.diffuse_color = (0.05, 0.015, 0.01, 1.0)
    return blended(mat)


def finish(name, bm, collection, mat, tag):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    obj["claude_scene"] = tag
    if mat is not None:
        mesh.materials.append(mat)
    collection.objects.link(obj)
    return obj
