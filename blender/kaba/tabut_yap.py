"""The coffin of the chapel path from a downloaded model (docs/KAYNAKLAR.md, "Wild west wooden coffin"): body and lid
as two meshes in metres, the head at -x, its pictures beside the other materials. Hat and shovel stay out, and so do
the chains: one plain ring hangs at each batten. Lower and narrower than it came, as a village coffin is, and its
boards have worked: they bow, and the gaps between them are not even.

    blender -b --factory-startup -P blender/kaba/tabut_yap.py -- <western_coffin_alexjj.glb> <kaynak>
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

SRC, OUT = (Path(p) for p in sys.argv[sys.argv.index("--") + 1:][:2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
ob = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("G_0"))
me = ob.data
me.transform(Matrix.Rotation(1.5707963, 4, "Z") @ Matrix.Scale(0.0104, 4) @ ob.matrix_world)
out = OUT / "materials/western_coffin_alexjj"
out.mkdir(parents=True, exist_ok=True)
for n in me.materials[0].node_tree.nodes:
    if n.type != "TEX_IMAGE":
        continue
    to = n.outputs[0].links[0].to_node.type
    name = {"BSDF_PRINCIPLED": "renk", "SEPARATE_COLOR": "puruz_metal", "NORMAL_MAP": "normal"}[to]
    n.image.filepath_raw, n.image.file_format = str(out / f"western_coffin_{name}_4k.jpg"), "JPEG"
    n.image.save()
bm = bmesh.new()
bm.from_mesh(me)
LOW, NARROW = 0.80, 0.86


def islands(bm):
    """Every separate piece as a list of vertices; the export cut every seam open, so what lies together is together."""
    bm.verts.index_update()
    bm.verts.ensure_lookup_table()
    near, seen, out = {}, set(), []
    for a, b in bmesh.ops.find_doubles(bm, verts=bm.verts, dist=2e-5)["targetmap"].items():
        near.setdefault(a.index, set()).add(b.index)
        near.setdefault(b.index, set()).add(a.index)
    for v in bm.verts:
        if v.index in seen:
            continue
        part, todo = [], [v.index]
        seen.add(v.index)
        while todo:
            i = todo.pop()
            part.append(i)
            for j in [w.index for e in bm.verts[i].link_edges for w in e.verts] + list(near.get(i, ())):
                if j not in seen:
                    seen.add(j)
                    todo.append(j)
        out.append([bm.verts[i] for i in part])
    return out


def joined(part):
    return len({tuple(round(c, 4) for c in v.co) for v in part})


links, rings, staples = [], [], []
for part in islands(bm):
    co = np.array([v.co for v in part])
    wide, n = np.ptp(co, 0).max(), joined(part)
    if wide < 0.12 and n > 100:
        (links if n < 168 else staples if n < 200 else rings).append((part, co))
print("TABUT zincir", len(links), "halka", len(rings), "köprü", len(staples), flush=True)
iron = set()
for part, co in rings:  # the ring straight onto its staple, where the chain hung
    top = min(staples, key=lambda q: np.abs(q[1].mean(0)[:2] - co.mean(0)[:2]).sum())[1]
    up = Vector((0, 0, top[:, 2].min() + 0.016 - co[:, 2].max()))
    for v in part:
        v.co += up
for part, _ in rings + staples:
    co = np.array([v.co for v in part])
    c = co.mean(0)
    low_ = min(v.co.z for v in bm.verts)
    for v in part:
        v.co += Vector((0, c[1] * (NARROW - 1), (c[2] - low_) * (LOW - 1)))
        iron.add(v)
me.materials.append(bpy.data.materials.new("demir"))  # the iron wears a scan of its own in the scene
for f in bm.faces:
    f.material_index = int(f.verts[0] in iron)
for v in bm.verts:
    if v not in iron:
        v.co = (v.co.x, v.co.y * NARROW, low_ + (v.co.z - low_) * LOW)
bmesh.ops.delete(bm, geom=[v for part, _ in links for v in part], context="VERTS")
for x in np.linspace(-0.93, 0.93, 28):  # so the boards can bend
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0), dist=1e-5)
boards = [p for p in islands(bm) if np.ptp(np.array([v.co for v in p]), 0).max() > 0.12]
for k, part in enumerate(boards):  # each shrank and swelled on its own
    co = np.array([v.co for v in part])
    c, s = (co.min(0) + co.max(0)) / 2, np.ptp(co, 0)
    along = int(np.argmax(s))
    if along == 2:
        continue
    flat = s[2] < 0.05  # a lid or floor board, or one standing in a wall
    for v in part:
        t = v.co[along] * 2.3 + k * 7.1
        dry = 0.004 + 0.011 * (0.5 + 0.5 * noise.noise(Vector((t, k * 3.3, 0))))
        a = 1 if flat else 2
        if not (flat and along == 1):
            v.co[a] = c[a] + (v.co[a] - c[a]) * (1 - dry)
        out = 2 if flat else 1
        v.co[out] += 0.0035 * noise.noise(Vector((t * 0.8, k * 5.7, 4.0)))
for v in bm.verts:  # and the whole has settled
    q = v.co.copy()
    v.co += Vector((0, 0.007 * noise.noise(Vector((q.x * 1.6, q.z * 2, 1.0))), 0.006 * noise.noise(Vector((q.x * 1.9, q.y * 2.5, 9.0)))))
bm.verts.ensure_lookup_table()
size = np.array([v.co for v in bm.verts])
low = size[:, 2].min()
lid = set()
for part in islands(bm):
    if min(v.co.z for v in part) - low > 0.362 * LOW:
        lid.update(v.index for v in part)
bm.faces.ensure_lookup_table()
bm.faces.index_update()
faces = [[f.index for f in bm.faces if (f.verts[0].index in lid) == side] for side in (False, True)]
tops = size[[i for i in range(len(size)) if i not in lid], 2].max() - low
keep = []
for name, drop, down in (("tabut_govde", faces[1], low), ("tabut_kapak", faces[0], low + tops)):
    b = bm.copy()
    b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in drop], context="FACES")
    bmesh.ops.translate(b, verts=b.verts[:], vec=(0, 0, -down))
    new = bpy.data.meshes.new(name)
    for m in me.materials:
        new.materials.append(m)
    b.to_mesh(new)
    new["boy"] = float(tops)
    co = np.array([v.co for v in new.vertices])
    print("TABUT", name, len(co), co.min(0).round(3), co.max(0).round(3), [a.name for a in new.uv_layers], flush=True)
    if name == "tabut_govde":
        for x in np.linspace(-0.96, 0.96, 13):
            s = co[(abs(co[:, 0] - x) < 0.09)]
            print("TABUT en", round(x, 2), np.abs(s[:, 1]).max().round(3) if len(s) else None)
    o = bpy.data.objects.new(name, new)
    keep.append(o)
print("TABUT yükseklik", round(tops, 4))
for o in keep:  # only the two places: the scene brings the materials
    o.data.materials[0] = o.data.materials[1] = None
bpy.data.libraries.write(str(OUT / "models/western_coffin_alexjj/tabut.blend"), set(keep), fake_user=True, compress=True)
