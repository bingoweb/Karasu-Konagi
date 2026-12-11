"""Shared helpers for Claude's critical scenes (docs/KORKU-KARELER.md §1.3).

A critical scene is built onto ChatGPT's finished geometry, not at the origin: it raycasts the
surfaces it lies on (the target objects) so a crust, a stain or a print follows every tread,
board and nosing it crosses.
"""
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

DOWN = Vector((0.0, 0.0, -1.0))
UP = Vector((0.0, 0.0, 1.0))


def surface(targets):
    """One BVH tree of the evaluated target meshes in world space."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for obj in targets:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        base = len(verts)
        mw = obj.matrix_world
        verts.extend(mw @ v.co for v in mesh.vertices)
        polys.extend([base + i for i in p.vertices] for p in mesh.polygons)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)


def drop(tree, xy, ztop):
    """First surface below (x, y) from ztop: (location, normal) or None."""
    loc, normal, _, _ = tree.ray_cast(Vector((xy.x, xy.y, ztop)), DOWN)
    if loc is None:
        return None
    if normal.z < 0:
        normal = -normal
    return loc, normal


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
    rough.inputs["To Min"].default_value = 0.72
    rough.inputs["To Max"].default_value = 0.95
    nt.links.new(shift.outputs[0], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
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
