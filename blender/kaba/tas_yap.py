"""The resting stones of the chapel path from a scanned stone altar that stands in a Bohemian wood, and the tops of
them from a scanned length of old granite with its lichen (docs/KAYNAKLAR.md, "Stone altar", "Mossy granite").

The altar comes with the ground it stood on: that is cut away, and the lowest stones go on down so that any ground can
close round them. Long side along x, the level a coffin rests on at z 0. It is written whole and broken in two. The
granite is photographed from straight above into four rows of one picture, each as long as one stone.

    blender -b --factory-startup -P blender/kaba/tas_yap.py -- <altar scene.gltf> <mossy_granite.glb> <kaynak>
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

ALTAR, GRANITE, OUT = (Path(p) for p in sys.argv[sys.argv.index("--") + 1:][:3])
GROUND, PARTS = -0.462, (1.0, 0.86, 0.86)  # where the litter ends in the scan; a little narrower and lower than it stands there
bpy.ops.wm.read_factory_settings(use_empty=True)


def brought(path):
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.data.objects if o not in had and o.type == "MESH"]


def pieces(bm):
    """The separate pieces, the largest first."""
    seen, out = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        part, todo = [], [v]
        seen.add(v)
        while todo:
            a = todo.pop()
            part.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def keep(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    print("TAS", name, len(me.vertices), len(me.polygons), np.array(ob.bound_box).min(0).round(3), np.array(ob.bound_box).max(0).round(3))
    return ob


bm = bmesh.new()
for o in brought(ALTAR):
    if o.data.materials[0].name.startswith("material-0"):
        o.data.transform(o.matrix_world)
        bm.from_mesh(o.data)
        image = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, GROUND), plane_no=(0, 0, 1), clear_inner=True)
for part in pieces(bm):  # leaves and sticks that stood higher than the cut
    if len(part) < 4000:
        bmesh.ops.delete(bm, geom=part, context="VERTS")
slab = np.array([v.co for v in bm.verts if v.co.z > 0.05])
top = slab[slab[:, 2] > np.percentile(slab[:, 2], 60)]
mid = (slab[:, :2].min(0) + slab[:, :2].max(0)) / 2
axis = np.linalg.eigh(np.cov((slab[:, :2] - mid).T))[1][:, 1]
turn = -math.atan2(axis[1], axis[0])
turn = (turn + math.pi / 2) % math.pi - math.pi / 2
bm.transform(Matrix.Diagonal((*PARTS, 1)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation((-mid[0], -mid[1], -float(np.percentile(top[:, 2], 55)))))
low = min(v.co.z for v in bm.verts)
rim = [e for e in bm.edges if e.is_boundary and all(v.co.z < low + 2e-3 for v in e.verts)]
for _ in range(2):  # down into whatever ground it is given
    grown = bmesh.ops.extrude_edge_only(bm, edges=rim)["geom"]
    rim = [e for e in grown if isinstance(e, bmesh.types.BMEdge)]
    for v in [v for v in grown if isinstance(v, bmesh.types.BMVert)]:
        v.co.z -= 0.14
whole = keep("tas_dikme", bm)
bm.free()
slim = whole.modifiers.new("ince", "DECIMATE")
slim.ratio = 90000 / len(whole.data.polygons)
got = bpy.data.meshes.new_from_object(whole.evaluated_get(bpy.context.evaluated_depsgraph_get()))
whole.modifiers.clear()
whole.data = got
got.name = "tas_dikme"
got.materials.clear()
print("TAS ince", len(got.polygons))


def jag(y, z):
    return 0.11 * noise.fractal(Vector((y * 3.1, z * 1.6, 4.2)), 1.0, 2.0, 4) + 0.025 * noise.fractal(Vector((y * 17, z * 13, 1.3)), 1.0, 2.0, 3)


for name, way in (("tas_kirik_a", 1), ("tas_kirik_b", -1)):  # cracked through between its feet
    bm = bmesh.new()
    bm.from_mesh(got)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0.06, 0, 0), plane_no=(way, 0, 0), clear_inner=True)
    cut = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x - 0.06) < 1e-4 for v in e.verts)]
    skin = bmesh.ops.triangle_fill(bm, edges=cut, use_beauty=True)["geom"]
    face = [f for f in skin if isinstance(f, bmesh.types.BMFace)]
    for _ in range(9):  # small enough to tear
        long = {e for f in face for e in f.edges if e.calc_length() > 0.016 and all(g in face for g in e.link_faces)}
        if not long:
            break
        new = bmesh.ops.subdivide_edges(bm, edges=list(long), cuts=1, use_grid_fill=False)["geom_split"]
        face = [f for f in bm.faces if all(abs(v.co.x - 0.06) < 1e-4 for v in f.verts)]
        face = bmesh.ops.triangulate(bm, faces=face)["faces"]
    for f in face:
        f.material_index = 1
    for v in bm.verts:
        near = max(0.0, 1 - abs(v.co.x - 0.06) / 0.22)
        v.co.x += jag(v.co.y, v.co.z) * near
    bmesh.ops.recalc_face_normals(bm, faces=face)
    if sum(f.normal.x for f in face) * way > 0:
        bmesh.ops.reverse_faces(bm, faces=face)
    keep(name, bm)
    bm.free()

where = OUT / "materials/stone_altar_apoage"
where.mkdir(parents=True, exist_ok=True)
image.filepath_raw, image.file_format = str(where / "stone_altar_diff.jpg"), "JPEG"
image.save()
bpy.data.libraries.write(str(OUT / "models/stone_altar_apoage/tas.blend"), {bpy.data.objects[n] for n in ("tas_dikme", "tas_kirik_a", "tas_kirik_b")}, fake_user=True)

# the granite from above
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o)
strip = brought(GRANITE)
for o in strip:
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Scale(0.1, 4) @ o.matrix_world)
    o.matrix_world = Matrix()
    m = o.data.materials[0]
    nt = m.node_tree
    pic = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    glow = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(pic.outputs[0], glow.inputs[0])
    nt.links.new(glow.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
co = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in strip])
lo, hi = co.min(0), co.max(0)
print("GRANIT", lo.round(2), hi.round(2))
sc = bpy.context.scene
sc.render.engine, sc.view_settings.view_transform = "BLENDER_EEVEE", "Standard"
sc.eevee.taa_render_samples = 8
LONG, WIDE = 2.12, 0.84
sc.render.resolution_x, sc.render.resolution_y = 3392, 1344
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
sc.collection.objects.link(cam)
sc.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", LONG
where = OUT / "materials/mossy_granite_matousekfoto"
where.mkdir(parents=True, exist_ok=True)
sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 94
for k in range(4):
    x = lo[0] + (hi[0] - lo[0]) * (k + 0.5) / 4
    near = co[np.abs(co[:, 0] - x) < LONG / 2 - 0.05]
    cam.location = (x, (np.percentile(near[:, 1], 1) + np.percentile(near[:, 1], 99)) / 2, hi[2] + 1)
    sc.render.filepath = str(where / f"mossy_granite_ust_{k + 1}.jpg")
    bpy.ops.render.render(write_still=True)
