"""The dead reed of the lake shore, from the scans of two real reeds (docs/KAYNAKLAR.md, "Göl kıyısı").

The scans are only the top of a plant: a head, a leaf, a finger of stalk. The heads are taken over as they are, with fewer faces; from leaf and
stalk their photographs are taken off, unrolled into two strips, and laid on leaves and stalks of full length. Dead since autumn: nodding heads,
leaves that hang, a third of the stalks snapped. Six bunches, foot on z 0, written as models/kamis/kamis.blend (KAMIS_0 ... KAMIS_5).

    blender -b --factory-startup -P blender/kaba/kamis_yap.py -- <kaynak>
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.ortak import blur

from sahne import ayakkabilar as ay

KAYNAK = Path(sys.argv[sys.argv.index("--") + 1])
OUT = KAYNAK / "models/kamis"


def brought(folder):
    """A scan as one mesh, without the measuring cube beside it, and the colour of every point of it."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(KAYNAK / "models" / folder / "scene.gltf"))
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in before]
    parts = sorted((o for o in new if o.type == "MESH" and len(o.data.vertices) > 100), key=lambda o: o.name)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        m = o.matrix_world.copy()
        o.parent = None
        o.data.transform(m)
        o.matrix_world.identity()
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    ob = parts[0]
    for o in [o for o in new if o not in parts]:
        bpy.data.objects.remove(o)
    me = ob.data
    im = next(n for n in me.materials[0].node_tree.nodes if n.type == "TEX_IMAGE" and n.outputs[0].links).image
    px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(im.size[1], im.size[0], 4)
    uv = np.empty((len(me.loops), 2), np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv.ravel())
    at = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", at)
    tint = np.zeros((len(me.vertices), 3), np.float32)
    tint[at] = px[np.clip((uv[:, 1] * im.size[1]).astype(int), 0, im.size[1] - 1), np.clip((uv[:, 0] * im.size[0]).astype(int), 0, im.size[0] - 1), :3]
    v = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", v.ravel())
    return ob, v, tint, im


def head(ob, keep, foot, size, faces, name):
    """The head by itself, its stalk in the origin."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(~keep)[0]], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00002)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(Matrix.Scale(size, 4) @ Matrix.Translation(-Vector(foot)))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    thin = o.modifiers.new("ince", "DECIMATE")
    thin.ratio = faces / len(me.polygons)
    bpy.ops.object.modifier_apply(modifier="ince")
    v = np.empty((len(o.data.vertices), 3), np.float32)
    o.data.vertices.foreach_get("co", v.ravel())
    o.data.calc_loop_triangles()
    f = np.empty((len(o.data.loop_triangles), 3), np.int32)
    o.data.loop_triangles.foreach_get("vertices", f.ravel())
    loops = np.empty((len(o.data.loop_triangles), 3), np.int32)
    o.data.loop_triangles.foreach_get("loops", loops.ravel())
    uv = np.empty((len(o.data.loops), 2), np.float32)
    o.data.uv_layers.active.data.foreach_get("uv", uv.ravel())
    bpy.data.objects.remove(o)
    print("KAMIS bas", name, len(f), "yüz, boy", round(float(v[:, 2].max()), 2), flush=True)
    return v, f, uv[loops]


def strip(s, t, tint, wide, high, name):
    """Points with a place along and across a leaf (0 to 1) spread into a picture, the gaps filled from beside them."""
    total, count = np.zeros((high, wide, 3), np.float32), np.zeros((high, wide), np.float32)
    i, j = np.clip((t * high).astype(int), 0, high - 1), np.clip((s * wide).astype(int), 0, wide - 1)
    np.add.at(total, (i, j), tint)
    np.add.at(count, (i, j), 1)
    have = count > 0
    out = total / np.maximum(count, 1)[..., None]
    for r in (1, 2, 4, 9, 20):
        weight = blur(have.astype(np.float32), r)
        near = np.stack([blur(out[..., k] * have, r) for k in range(3)], -1) / np.maximum(weight, 1e-4)[..., None]
        fill = ~have & (weight > 0.02)
        out[fill], have = near[fill], have | fill
    im = bpy.data.images.new(name, wide, high)
    im.pixels.foreach_set(np.concatenate([out, np.ones((high, wide, 1), np.float32)], -1).ravel())
    im.filepath_raw, im.file_format = str(OUT / f"{name}.png"), "PNG"
    im.save()
    bpy.data.images.remove(im)
    im = bpy.data.images.load(str(OUT / f"{name}.png"))
    im.name = name
    print("KAMIS serit", name, len(s), "nokta", out.reshape(-1, 3).mean(0).round(3).tolist(), flush=True)
    return im


def unrolled(p, tint, wide, high, name):
    """A leaf laid flat: along its own bow, across from edge to edge."""
    mid = p.mean(0)
    axis = np.linalg.svd(p - mid, full_matrices=False)[2]
    s = (p - mid) @ axis[0]
    s = (s - s.min()) / (s.max() - s.min())
    if p[s < 0.1][:, 2].mean() > p[s > 0.9][:, 2].mean():
        s = 1 - s
    t = (p - mid) @ axis[1]
    k = np.clip((s * 60).astype(int), 0, 59)
    lo, hi = (np.array([np.percentile(t[k == b], q) if (k == b).any() else 0 for b in range(60)]) for q in (1, 99))
    lo, hi = (np.interp(s * 60 - 0.5, np.arange(60), e) for e in (lo, hi))
    return strip(s, np.clip((t - lo) / np.maximum(hi - lo, 1e-5), 0, 0.999), tint, wide, high, name)


# --- One plant ----------------------------------------------------------------------------------------------

class Bunch:
    def __init__(self):
        self.v, self.f, self.uv, self.m, self.age, self.n = [], [], [], [], [], 0

    def add(self, v, f, uv, kind, age):
        self.v.append(v)
        self.f.append(f + self.n)
        self.uv.append(uv)
        self.m.append(np.full(len(f), kind))
        self.age.append(np.full(len(v), age))
        self.n += len(v)


def ribbon(rows, cols):
    """Triangles over a grid of rows x cols points."""
    a = np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1].ravel()
    return np.concatenate([np.stack([a, a + 1, a + cols + 1], -1), np.stack([a, a + cols + 1, a + cols], -1)])


def frame_along(p):
    """For a line of points two directions square to it that do not twist."""
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.empty_like(way)
    side[0] = np.cross(way[0], (0.31, 0.95, 0.05))
    side[0] /= np.linalg.norm(side[0])
    for k in range(1, len(p)):
        side[k] = side[k - 1] - way[k] * (side[k - 1] @ way[k])
        side[k] /= np.linalg.norm(side[k])
    return side, np.cross(way, side)


def stalk(b, p, thick, age, start):
    side, up = frame_along(p)
    turn = np.linspace(0, 2 * math.pi, 6)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    r = thick * np.interp(s + start, (0, 2.0, 3.0), (1.0, 0.80, 0.62))  # three to five millimetres under its head: thinner, the heads float in the fog
    ring = p[:, None] + r[:, None, None] * (np.cos(turn)[None, :, None] * side[:, None] + np.sin(turn)[None, :, None] * up[:, None])
    f = ribbon(len(p), 6)
    uv = np.stack([np.repeat((s + start)[:, None] / 0.24, 6, 1), np.repeat(np.linspace(0, 1, 6)[None], len(p), 0)], -1).reshape(-1, 2)
    b.add(ring.reshape(-1, 3), f, uv[f], 1, age)


def leaf(b, rnd, foot, round_, length, wide, age):
    """It leaves the stalk upward and has long since given in: the tip hangs."""
    n = 9
    t = np.linspace(0, 1, n)
    rise = math.radians(rnd.uniform(28, 62))
    droop = math.radians(rnd.uniform(75, 165))
    angle = rise - droop * t ** rnd.uniform(0.7, 1.5)
    sway = math.radians(rnd.uniform(-35, 35)) * t
    step = length / (n - 1)
    out = np.stack([np.cos(angle) * np.cos(round_ + sway), np.cos(angle) * np.sin(round_ + sway), np.sin(angle)], -1)
    p = foot + np.concatenate([[np.zeros(3)], np.cumsum(out[:-1] * step, 0)])
    across = np.stack([-np.sin(round_ + sway), np.cos(round_ + sway), np.zeros(n)], -1)
    face = np.cross(across, out)
    twist = rnd.uniform(-2.4, 2.4) * t + rnd.uniform(-0.4, 0.4)
    across = across * np.cos(twist)[:, None] + face * np.sin(twist)[:, None]
    w = wide / 2 * np.minimum(1, 0.35 + 3.2 * t) * (1 - t) ** 0.65
    fold = np.cross(across, out) * (w * 0.35)[:, None]  # along the middle a leaf is folded like a gutter
    grid = np.stack([p - across * w[:, None], p - fold, p + across * w[:, None]], 1)
    f = ribbon(n, 3)
    uv = np.stack([np.repeat(t[:, None], 3, 1), np.repeat(np.array([[0, 0.5, 1.0]]), n, 0)], -1).reshape(-1, 2)
    b.add(grid.reshape(-1, 3), f, uv[f], 2, age)


def plant(b, rnd, heads):
    height = rnd.uniform(2.0, 3.0)
    a, r = rnd.uniform(0, 2 * math.pi), 0.30 * math.sqrt(rnd.random())
    foot = np.array([r * math.cos(a), r * math.sin(a), -0.06])
    lean, to = math.radians(rnd.uniform(1, 9)), a + rnd.gauss(0, 0.9)
    nod = math.radians(rnd.uniform(8, 38))
    age = rnd.random()
    broken = rnd.uniform(0.5, 1.7) if rnd.random() < 0.34 else None
    stub = broken and rnd.random() < 0.35
    s = np.linspace(0, height, 15)
    if broken:
        s = np.sort(np.concatenate([s[np.abs(s - broken) > 0.06], [broken - 0.012, broken + 0.012]]))
    angle = lean + nod * (s / height) ** 2.6
    if broken:
        # what has snapped hangs down as far as the water lets it
        lowest = math.degrees(math.acos(max(-1.0, -broken * 0.96 / (height - broken))))
        angle = np.where(s > broken, math.radians(min(rnd.uniform(105, 165), lowest)), angle)
    turned = to + (rnd.uniform(-0.8, 0.8) if broken else 0) * (s > (broken or 9))
    way = np.stack([np.sin(angle) * np.cos(turned), np.sin(angle) * np.sin(turned), np.cos(angle)], -1)
    p = foot + np.concatenate([[np.zeros(3)], np.cumsum((way[1:] + way[:-1]) / 2 * np.diff(s)[:, None], 0)])
    if stub:
        p, s = p[s <= broken], s[s <= broken]
    thick = rnd.uniform(0.0026, 0.0040)
    stalk(b, p, thick, age, 0.0)
    round_ = rnd.uniform(0, 2 * math.pi)
    at = rnd.uniform(0.35, 0.8)
    while at < s[-1] - 0.10:
        if rnd.random() < 0.80:
            where = np.array([np.interp(at, s, p[:, k]) for k in range(3)])
            leaf(b, rnd, where, round_ + rnd.gauss(0, 0.35), rnd.uniform(0.26, 0.50), rnd.uniform(0.012, 0.024), min(1, max(0, age + rnd.gauss(0, 0.2))))
        round_ += math.pi
        at += rnd.uniform(0.16, 0.30)
    if stub or rnd.random() < 0.12:
        return
    v, f, uv = rnd.choices(heads, (0.45, 0.55))[0]
    size = rnd.uniform(0.85, 1.12)
    way = p[-1] - p[-2]
    turn = np.array(Vector(way).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(rnd.uniform(0, 2 * math.pi), 3, "Z"))
    b.add(v * size @ turn.T + p[-1] - way * 0.05, f, uv, 3 if v is heads[0][0] else 4, age)


def materials(leaf_photo, stalk_photo, heads):
    """Straw and grey, wet through; the scans were taken alive, only their veins and shades are kept."""
    out = []
    for name, im, dark, light, rough in (("KAMIS_sap", stalk_photo, (0.075, 0.055, 0.030), (0.34, 0.27, 0.165), 0.42), ("KAMIS_yaprak", leaf_photo, (0.060, 0.046, 0.028), (0.36, 0.29, 0.185), 0.50),
                                         ("KAMIS_bas_a", heads[0], None, None, 0.72), ("KAMIS_bas_b", heads[1], None, None, 0.72)):
        m, n = ay.fresh(name)
        x = n.add("TexImage")
        x.image, x.extension = im, "MIRROR"
        age = n.attribute("yas")
        if dark:
            px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(px)
            lum = px.reshape(-1, 4)[:, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            lum = np.where(lum <= 0.04045, lum / 12.92, ((lum + 0.055) / 1.055) ** 2.4)
            a, z = np.percentile(lum, (4, 96))
            c = n.mix(n.ramp(n.add("RGBToBW", Color=x.outputs[0]).outputs[0], float(a), float(z)), dark, light)
        else:
            c = n.mix(0.35, x.outputs[0], (0.16, 0.13, 0.095))
        grey = n.add("RGBToBW", Color=c).outputs[0]
        c = n.mix(n.calc("MULTIPLY", age, 0.75), c, n.mix(1.0, grey, (0.92, 0.95, 0.90), "MULTIPLY"))
        c = n.mix(1.0, c, n.mix(age, (0.95, 0.95, 0.95), (0.55, 0.55, 0.55)), "MULTIPLY")
        b = n.add("BsdfPrincipled", Base_Color=c, Roughness=rough)
        if name != "KAMIS_sap":  # light comes through a dead leaf
            through = n.add("MixShader", Fac=0.28)
            n.put(through.inputs[1], b.outputs[0])
            n.put(through.inputs[2], n.add("BsdfTranslucent", Color=c).outputs[0])
            b = through
        n.put(n.add("OutputMaterial").inputs[0], b.outputs[0])
        out.append(m)
    return out


def main():
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a, v, tint, a_im = brought("kamis_japonicus_ffishasia")
    r = np.hypot(v[:, 0] - np.median(v[np.abs(v[:, 2] + 0.10) < 0.02][:, 0]), v[:, 1] - np.median(v[np.abs(v[:, 2] + 0.10) < 0.02][:, 1]))
    green = tint[:, 1] > tint[:, 0] * 1.02
    foot = v[(np.abs(v[:, 2] + 0.085) < 0.004) & (r < 0.01)].mean(0)
    heads = [head(a, (v[:, 2] > -0.088) & (~green | (r < 0.007)) & ~((v[:, 2] < -0.05) & (r > 0.012) & green), foot, 1.05, 1900, "KAMIS_bas_a")]
    c, v, tint, c_im = brought("kamis_phragmites_ffishasia")
    is_leaf = (v[:, 0] > 0.25 * (v[:, 2] + 0.078) + 0.003) & (v[:, 2] < 0.04) & (v[:, 0] > 0.004)
    heads.append(head(c, (v[:, 2] > -0.03) & ~is_leaf, v[(np.abs(v[:, 2] + 0.028) < 0.003) & ~is_leaf].mean(0), 1.95, 1500, "KAMIS_bas_b"))
    leaf_photo = unrolled(v[is_leaf], tint[is_leaf], 512, 32, "kamis_yaprak")
    st = (v[:, 2] < -0.018) & (v[:, 2] > -0.070) & ~is_leaf
    q = v[st]
    line = np.stack([np.polyval(np.polyfit(q[:, 2], q[:, k], 3), q[:, 2]) for k in (0, 1)], -1)
    stalk_photo = strip((q[:, 2] + 0.070) / 0.052, (np.arctan2(q[:, 1] - line[:, 1], q[:, 0] - line[:, 0]) / (2 * math.pi)) % 1.0 * 0.999, tint[st], 256, 16, "kamis_sap")
    for o in (a, c):
        bpy.data.objects.remove(o)
    skins = materials(leaf_photo, stalk_photo, (a_im, c_im))
    for k in range(6):
        rnd, b = random.Random(400 + k), Bunch()
        for _ in range(rnd.randint(14, 19)):
            plant(b, rnd, heads)
        V, F, U = np.concatenate(b.v).astype(np.float32), np.concatenate(b.f), np.concatenate(b.uv).astype(np.float32)
        me = bpy.data.meshes.new(f"KAMIS_{k}")
        me.from_pydata(V, [], F.tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.reshape(-1))
        me.attributes.new("yas", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(b.age).astype(np.float32))
        for m in skins:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", np.concatenate(b.m).astype(np.int32) - 1)
        me.shade_smooth()
        o = bpy.data.objects.new(f"KAMIS_{k}", me)
        o.location.x = k * 1.3
        bpy.context.scene.collection.objects.link(o)
        print("KAMIS demet", k, len(F), "yüz, boy", round(float(V[:, 2].max()), 2), flush=True)
    for _ in range(3):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "kamis.blend"), relative_remap=True)


if __name__ == "__main__":
    main()
