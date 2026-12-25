"""The shoes of the dead on the lake shore, from seven real scans (docs/KAYNAKLAR.md, "Ölülerin ayakkabıları").

Every shoe is brought to one measure: metres, its toe towards +y, its sole on z 0, the one foot that was scanned (the
other is its mirror image, made where the pair is set down). The boot and the bride's shoe are cut out of the rubble of
the house they were photographed in. Written as models/ayakkabilar/<name>.blend, the pictures in textures/ beside them.

    blender -b --factory-startup -P blender/kaba/ayakkabi_yap.py -- <kaynak> [name ...]
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
KAYNAK, ONLY = Path(ARGS[0]), ARGS[1:]
OUT = KAYNAK / "models/ayakkabilar"
FACES = 60000
# name: folder, the way the toe points in the scan (None: the long axis, towards the second vector), length in metres
SHOES = {
    "isci": ("ayakkabi_isci_filipmatlak", (1, 0), 0.290),
    "batik": ("ayakkabi_nikolai_museovirasto", (0, -1), 0.236),
    "cocuk": ("ayakkabi_cocuk_portlandmuseum", (0, 1), 0.158),
    "carik": ("ayakkabi_areni_arloopa", (0, 1), 0.250),
    "lastik": ("ayakkabi_mokasen_elaughli", (0, 1), 0.262),
    "bot": ("ayakkabi_bot_topuklu_3dog", (1, -1), 0.285),
    "gelin": ("ayakkabi_bot_topuklu_3dog", (-1, 1), 0.238),
    "ziyaretci": ("ayakkabi_bot_inciprocal", (1, -1), 0.299),
}
# the two shoes in the rubble, seen from above in the units of the scan
PLAN = {
    "gelin": [(-0.9, 8.4), (1.7, 5.5), (2.8, 2.5), (3.8, -0.5), (3.6, -2.1), (2.7, -2.6), (1.5, -2.1), (0.3, -0.2), (-1.0, 2.1), (-1.7, 4.0), (-1.6, 6.6)],
    "bot": [(2.5, -7.0), (2.4, -8.2), (1.3, -9.0), (-0.8, -9.4), (-3.1, -9.2), (-6.8, -8.6), (-7.4, -7.0), (-7.6, -4.0), (-8.5, -1.5), (-8.0, 0.3),
            (-6.6, 0.6), (-4.8, 0.2), (-3.4, -1.2), (-2.3, -2.9), (-0.8, -4.0), (0.9, -4.7), (2.1, -5.7)],
}


def brought(folder):
    """All the parts of a scan as one welded mesh in the axes of the world."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d = KAYNAK / "models" / folder
    bpy.ops.import_scene.gltf(filepath=str(next(iter([*d.glob("scene.gltf"), *d.glob("source/*.glb")]))))
    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in parts:
        m = o.matrix_world.copy()
        o.parent = None
        o.data.transform(m)
        o.matrix_world.identity()
        o.select_set(True)
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    return parts[0]


def coords(me):
    co = np.empty((len(me.vertices), 3))
    me.vertices.foreach_get("co", co.ravel())
    return co


def inside(p, ring):
    ring, hit = np.array(ring), np.zeros(len(p), bool)
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        cross = (a[1] > p[:, 1]) != (b[1] > p[:, 1])
        hit ^= cross & (p[:, 0] < (b[0] - a[0]) * (p[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return hit


def largest(bm):
    seen, best = set(), []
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
        if len(part) > len(best):
            best = part
    return set(best)


def drop(me, bad, weld=0.0, one=False):
    """Takes vertices away; `one` keeps only the largest piece of what is left."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v, b in zip(bm.verts, bad) if b], context="VERTS")
    if weld:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=weld)
    if one:
        keep = largest(bm)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context="VERTS")
    bm.to_mesh(me)
    bm.free()


def painted(me):
    """The colour of every vertex, read from the pictures: hue, saturation."""
    uv = np.empty((len(me.loops), 2), np.float32)
    me.uv_layers[0].data.foreach_get("uv", uv.ravel())
    at, mat = np.empty(len(me.loops), int), np.empty(len(me.polygons), int)
    me.loops.foreach_get("vertex_index", at)
    me.polygons.foreach_get("material_index", mat)
    total = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_total", total)
    mat, rgb = np.repeat(mat, total), np.zeros((len(me.vertices), 3), np.float32)
    for k, m in enumerate(me.materials):
        im = next(n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
        w, h = im.size
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        px, own = px.reshape(h, w, 4), mat == k
        rgb[at[own]] = px[(uv[own, 1] % 1 * h).astype(int) % h, (uv[own, 0] % 1 * w).astype(int) % w, :3]
    top, low = rgb.max(1), rgb.min(1)
    d = np.maximum(top - low, 1e-6)
    r, g, b = rgb.T
    hue = np.where(top == r, ((g - b) / d) % 6, np.where(top == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    return hue, d / np.maximum(top, 1e-6)


def cut_out(ob, name):
    """One of the two shoes out of the rubble: near its outline, not of the colour of the painted plaster and the tiles
    it stands on, above the ground, in one piece."""
    me = ob.data
    ring = np.array(PLAN[name])
    drop(me, ~inside(coords(me)[:, :2], (ring - ring.mean(0)) * 1.14 + ring.mean(0)), weld=0.0005)
    hue, much = painted(me)
    co = coords(me)
    (a, b, c), tint = GROUND[name], TINT[name]
    drop(me, ((hue > 0.36) & (hue < 0.68) & (much > tint) & (co[:, 2] < c + 2.2)) | (co[:, 2] < a * co[:, 0] + b * co[:, 1] + c), one=True)


GROUND = {"gelin": (0.0, 0.10, 0.10), "bot": (0.0, 0.0, 0.35)}  # z = a x + b y + c, a little above the plaster and the tiles
TINT = {"gelin": 0.24, "bot": 0.24}
TRIM = {"gelin": 0.0135, "bot": 0.0095}  # metres: the last crumbs of the rubble under the finished shoe


def upright(ob, toe, length):
    me = ob.data
    co = coords(me)
    toe = np.array(toe, float)
    if toe.all():  # it lies aslant: along its own long axis
        flat = co[:, :2] - co[:, :2].mean(0)
        low = flat[co[:, 2] < np.percentile(co[:, 2], 35)]
        axis = np.linalg.eigh(np.cov(low.T))[1][:, 1]
        toe = axis * np.sign(axis @ toe)
    turn = np.pi / 2 - np.arctan2(toe[1], toe[0])
    me.transform(Matrix.Rotation(turn, 4, "Z"))
    co = coords(me)
    lo, hi = np.percentile(co, 0.02, 0), np.percentile(co, 99.98, 0)
    k = length / (hi[1] - lo[1])
    me.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))))


def thinned(ob):
    n = len(ob.data.polygons)
    if n > FACES:
        m = ob.modifiers.new("az", "DECIMATE")
        m.ratio = FACES / n
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="az")


def pictures(ob, name):
    """The pictures of its materials, none wider than 4096, saved beside the library."""
    for slot in ob.material_slots:
        for node in slot.material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or not node.image or node.image.get("bitti"):
                continue
            im = node.image
            if max(im.size) > 4096:
                im.scale(4096, 4096)
            f = OUT / "textures" / f"{name}_{Path(im.name).stem.replace('.', '_')}.jpg"
            f.parent.mkdir(parents=True, exist_ok=True)
            im.filepath_raw, im.file_format = str(f), "JPEG"
            im.save(quality=93)
            im["bitti"] = True


OUT.mkdir(parents=True, exist_ok=True)
for name in ONLY or SHOES:
    folder, toe, length = SHOES[name]
    ob = brought(folder)
    if name in PLAN:
        cut_out(ob, name)
    upright(ob, toe, length)
    me = ob.data
    drop(me, np.zeros(len(me.vertices), bool), weld=0.00002)  # the seams of the pictures, or thinning would tear them
    if name in TRIM:
        drop(me, coords(me)[:, 2] < TRIM[name], one=True)
        upright(ob, (0, 1), length)
    thinned(ob)
    me.shade_smooth()
    ob.name = me.name = f"ayak_{name}"
    used = {p.material_index for p in me.polygons}
    pictures(ob, name)
    for k, m in enumerate(me.materials):
        m.name = f"ayak_{name}_{k}"
    co = coords(me)
    print("AYAKKABI", name, len(me.vertices), len(me.polygons), "boy", np.ptp(co, axis=0).round(3), "malzeme", sorted(used), flush=True)
    bpy.data.libraries.write(str(OUT / f"{name}.blend"), {ob}, fake_user=True, compress=True)
