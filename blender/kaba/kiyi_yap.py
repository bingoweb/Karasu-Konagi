"""The scans of the lake shore made ready to be set down (docs/KAYNAKLAR.md, "Göl kıyısı"): metres, the ground they were photographed on cut
away, their long side along x, their foot on z 0. Each is written beside its scan as <folder>/<folder>.blend.

    blender -b --factory-startup -P blender/kaba/kiyi_yap.py -- <kaynak> [name ...]
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.ortak import blur

ARGS = sys.argv[sys.argv.index("--") + 1:]
KAYNAK, ONLY = Path(ARGS[0]), ARGS[1:]
# folder: metres to the unit, how high over the fitted ground the cut runs (metres), the bend of that ground (1 a plane, 2 a hollow), faces kept
SCANS = {
    "kiyi_kutuk_envirest": (1.0, 0.035, 2, 60000),
    "kiyi_agac_cihiris": (0.42, 0.075, 3, 110000),
    "bataklik_kenari_emcderm": (1.35, None, 0, 150000),
    "su_agzi_landofiron": (0.30, None, 0, 170000),
    "camur_yol_matousekfoto": (1.20, None, 0, 110000),
    "dirt_pile_coozy": (1.0, 0.012, 1, 40000),
}
# the culvert: the middle of its sill in the scan's own units, and which way it looks (degrees); its opening becomes 0.80 x 0.82 m
SILL, LOOKS = (3.62, -3.18, 2.35), 320.4


def brought(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(next((KAYNAK / "models" / folder).glob("*.gl[tb]*"))))
    bpy.context.view_layer.update()
    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in parts:
        m = o.matrix_world.copy()
        o.parent = None
        o.data.transform(m)
        o.matrix_world.identity()
        o.select_set(True)
    for o in [o for o in bpy.data.objects if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = parts[0]
    for m in ob.data.materials:
        matter(m)
    ob.name = ob.data.name = folder
    return ob


def matter(m):
    """Some scans come as pictures that shine by themselves: every one gets a surface that takes light."""
    nt = m.node_tree
    if any(n.type == "BSDF_PRINCIPLED" for n in nt.nodes):
        return
    im = next(n for n in nt.nodes if n.type == "TEX_IMAGE").image
    nt.nodes.clear()
    x, b, o = (nt.nodes.new(k) for k in ("ShaderNodeTexImage", "ShaderNodeBsdfPrincipled", "ShaderNodeOutputMaterial"))
    x.image, b.inputs["Roughness"].default_value = im, 0.8
    nt.links.new(x.outputs[0], b.inputs["Base Color"])
    nt.links.new(b.outputs[0], o.inputs[0])


def points(me):
    v = np.empty((len(me.vertices), 3), np.float32)
    me.vertices.foreach_get("co", v.ravel())
    return v.astype(np.float64)


def terms(x, y, bend):
    return np.stack([x ** i * y ** j for i in range(bend + 1) for j in range(bend + 1 - i)], -1)


def ground(v, bend):
    """The ground under a scan: a gently bent sheet through the lowest points, from which whatever stands on it is thrown out."""
    lo, hi = v.min(0), v.max(0)
    x, y = (2 * (v[:, k] - lo[k]) / (hi[k] - lo[k]) - 1 for k in (0, 1))
    A = terms(x, y, bend)
    use = np.ones(len(v), bool)
    for _ in range(25):
        k = np.linalg.lstsq(A[use], v[use, 2], rcond=None)[0]
        over = v[:, 2] - A @ k
        spread = max(np.median(np.abs(over[use])) * 2.0, 0.006)
        use = np.abs(over) < spread * 1.6
    return over


def cut(ob, dead):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(dead)[0]], context="VERTS")
    # crumbs that hang in the air when the ground is gone
    bm.verts.index_update()
    seen, crumbs = set(), []
    for start in bm.verts:
        if start.index in seen:
            continue
        group, todo = [], [start]
        seen.add(start.index)
        while todo:
            a = todo.pop()
            group.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    todo.append(b)
        if len(group) < 900:
            crumbs += group
    bmesh.ops.delete(bm, geom=crumbs, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def prepare(folder):
    size, over, bend, faces = SCANS[folder]
    ob = brought(folder)
    me = ob.data
    if folder.startswith("su_agzi"):
        return culvert(ob, folder, size, faces)
    if folder.startswith("camur_yol"):
        return wheel_rut(ob, folder, size, faces)
    if folder.startswith("dirt_pile"):
        return heap(ob, folder, over, bend, faces)
    me.transform(Matrix.Scale(size, 4))
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bm.to_mesh(me)
    bm.free()
    v = points(me)
    if over is None:  # the swamp's edge: its water, the smeared walls behind it and what is only guessed at the rim go
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(e.calc_length() for e in f.edges) > 0.018], context="FACES")
        bm.to_mesh(me)
        bm.free()
        v = points(me)
        low, high = v.min(0), v.max(0)
        rim = np.minimum.reduce([v[:, 0] - low[0], high[0] - v[:, 0], v[:, 1] - low[1], high[1] - v[:, 1]])
        r = np.hypot(v[:, 0] - np.median(v[:, 0]), v[:, 1] - np.median(v[:, 1]))
        dead = (v[:, 2] < 0.03) | (rim < 0.02) | (r > np.percentile(r, 97))
    else:
        dead = ground(v, bend) < over
    cut(ob, dead)
    v = points(me)
    way = np.linalg.svd(v[::7, :2] - v[::7, :2].mean(0), full_matrices=False)[2][0]
    thick = np.quantile((v[:, :2] - v[:, :2].mean(0)) @ way, (0.0, 1.0))
    if abs(thick[0]) < abs(thick[1]):
        way = -way
    me.transform(Matrix.Rotation(-np.arctan2(way[1], way[0]), 4, "Z"))
    v = points(me)
    me.transform(Matrix.Translation((-(v[:, 0].min() + v[:, 0].max()) / 2, -(v[:, 1].min() + v[:, 1].max()) / 2, -np.percentile(v[:, 2], 0.5))))
    keep(ob, folder, faces)


def culvert(ob, folder, size, faces):
    """The stone mouth looks along +x, its sill in the origin. Only its stones stay: the bed of the stream before them, and the bank
    beside them that the scan had seen badly (blue, half melted), are left to the shore."""
    ob.data.transform(Matrix.Scale(size, 4) @ Matrix.Rotation(-np.radians(LOOKS), 4, "Z") @ Matrix.Translation([-c for c in SILL]))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bm.to_mesh(ob.data)
    bm.free()
    v = points(ob.data)
    cut(ob, (v[:, 2] < -0.40) | (v[:, 1] < -1.24) | (v[:, 1] > 1.62) | (v[:, 0] > 0.55) | ((v[:, 0] > 0.32) & (v[:, 2] < 0.10)))
    keep(ob, folder, faces)


def heap(ob, folder, over, bend, faces):
    """Dumped earth without the yard it lay in: long side along x, its foot on z 0. Below that its rim runs on down, so that it can be
    set on any slope and never shows an edge."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bm.to_mesh(ob.data)
    bm.free()
    v = points(ob.data)
    high = ground(v, bend)
    stays = high > 0.05
    way = np.linalg.svd(v[stays][::3, :2] - v[stays][:, :2].mean(0), full_matrices=False)[2][0]
    x, y = v[:, 0] * way[0] + v[:, 1] * way[1], v[:, 1] * way[0] - v[:, 0] * way[1]
    down = np.clip((0.05 - high) / (0.05 - over), 0, 1)
    middle = [(a[stays].min() + a[stays].max()) / 2 for a in (x, y)]
    ob.data.vertices.foreach_set("co", np.stack([x - middle[0], y - middle[1], high - 0.10 * down ** 1.5], -1).astype(np.float32).ravel())
    cut(ob, high < over)
    keep(ob, folder, faces)


def wheel_rut(ob, folder, size, faces):
    """A flooded wheel rut lies along x, laid level, its water on z 0; the ragged rim goes."""
    v = points(ob.data)
    still = np.abs(v[:, 1] + 0.05) < 0.12
    lean = np.polyfit(v[still, 0], v[still, 2], 1)
    v[:, 2] -= np.polyval(lean, v[:, 0])
    ob.data.vertices.foreach_set("co", (v * size).astype(np.float32).ravel())
    away = (np.abs(v[:, 0] + 0.08) > 1.50) | (np.abs(v[:, 1]) > 0.55)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[p for p, gone in zip(bm.verts, away, strict=True) if gone], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bm.to_mesh(ob.data)
    bm.free()
    keep(ob, folder, faces)


def keep(ob, folder, faces):
    me = ob.data
    if len(me.polygons) > faces:
        thin = ob.modifiers.new("ince", "DECIMATE")
        thin.ratio = faces / len(me.polygons)
        bpy.ops.object.modifier_apply(modifier="ince")
    me.shade_smooth()
    v = points(me)
    for _ in range(3):
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    out = KAYNAK / "models" / folder / f"{folder}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out), relative_remap=True)
    print("KIYI_YAP", folder, len(me.polygons), "yüz", (v.max(0) - v.min(0)).round(2).tolist(), flush=True)


def reaching_arm(folder="kol_just8", unit=0.23, wrist=(0.085, 3.11, 0.43), bend=57.0):
    """A hand laid flat on a wall round its edge: the wrist in the origin, the back of the hand towards +x, its fingers towards -y, the
    thumb down. The scan's own wrist was bent by 25 degrees; bent on, the forearm runs straight back behind the edge."""
    ob = brought(folder)
    v = points(ob.data) - wrist
    along, back = np.array((-0.427, -0.239, 0.872)), np.array((0.018, 0.717, 0.697))
    along /= np.linalg.norm(along)
    back /= np.linalg.norm(back)
    fingers = along - (along @ back) * back
    fingers /= np.linalg.norm(fingers)
    turn = np.radians(bend) * np.clip((-(v @ along) + 0.10) / 0.34, 0, 1)
    v = np.stack([v @ back, -(v @ fingers), v @ np.cross(fingers, back)], -1) * unit
    c, s = np.cos(turn), np.sin(turn)
    v[:, 0], v[:, 1] = c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]
    v[:, 0] -= np.percentile(v[v[:, 1] < -0.04, 0], 1.0)  # its heel and its thumb touch the wall
    # the fingers had stood out in the air: each comes down by what lies under its own pad
    cell, on = 0.004, v[:, 1] < 0
    a, b = -v[on, 1] / cell, (v[on, 2] - v[:, 2].min()) / cell
    i, j = a.astype(int), b.astype(int)
    low = np.full((i.max() + 5, j.max() + 5), 9.0, np.float32)
    np.minimum.at(low, (i, j), v[on, 0])
    for _ in range(3):
        low = np.minimum.reduce([low, *(np.roll(low, by, axis) for axis in (0, 1) for by in (1, -1))])
    known = (low < 8).astype(np.float32)
    low = blur(np.where(known > 0, low, 0), 2) / np.maximum(blur(known, 2), 1e-3)
    a, b = a - i, b - j
    low = (low[i, j] * (1 - a) + low[i + 1, j] * a) * (1 - b) + (low[i, j + 1] * (1 - a) + low[i + 1, j + 1] * a) * b
    far = np.clip((-v[on, 1] - 0.05) / 0.09, 0, 1)
    v[on, 0] -= 0.9 * low * far * far * (3 - 2 * far)
    ob.data.vertices.foreach_set("co", v.astype(np.float32).ravel())
    ob.data.update()
    palm_print(v, folder)
    keep(ob, folder, 90000)


def palm_print(v, folder, step=0.001, half=0.13, low=-0.14, high=0.26):
    """What of that palm touches a pane, seen through the glass, thumb to the right: 26 x 40 cm, one millimetre a step, the wrist 14 cm over
    the lower edge; under it the water that ran out of it. Written as avuc.png."""
    n, m = round(2 * half / step), round((high - low) / step)
    i, j = np.floor((-v[:, 2] + half) / step).astype(int), np.floor((-v[:, 1] - low) / step).astype(int)
    ok = (i >= 0) & (i < n) & (j >= round((0.026 - low) / step)) & (j < m)
    deep = np.full((n, m), 9.0, np.float32)
    np.minimum.at(deep, (i[ok], j[ok]), v[ok, 0])
    skin = blur((deep < 8).astype(np.float32), 1) > 0.25
    for _ in range(3):
        deep = np.where(deep < 8, deep, np.minimum.reduce([np.roll(deep, by, axis) for axis in (0, 1) for by in (1, -1)]))
    deep = np.where(skin & (deep < 8), deep, 0.0).astype(np.float32)
    round_it = blur(deep, 11) / np.maximum(blur(skin.astype(np.float32), 11), 1e-3)
    touch = np.clip((round_it - blur(deep, 1) + 0.0017) / 0.0030, 0, 1) * skin
    torn = np.random.default_rng(5).random((n, m)).astype(np.float32)
    torn = blur(torn, 2) - blur(torn, 7)
    touch = np.clip(touch * (1.0 + 5.0 * torn / max(float(torn.std()), 1e-6) * 0.10), 0, 1)
    runs = np.zeros(n, np.float32)
    pick = np.random.default_rng(11)
    drip = np.zeros_like(touch)
    for row in range(m - 1, -1, -1):  # every drop that comes out of the print runs down its own thin way
        born = (touch[:, row] > 0.6) & (pick.random(n) < 0.0050)
        runs = np.where(born, pick.uniform(0.4, 1.0, n).astype(np.float32), runs * np.where(runs > 0.05, 0.9925, 0.0))
        if row % 5 == 0:
            runs = np.where(pick.random(n) < 0.12, np.roll(runs, 1), runs)
        drip[:, row] = runs
    print_ = np.clip(np.maximum(blur(touch, 1), 0.9 * blur((drip > 0.05) * np.sqrt(drip), 1)), 0, 1)
    im = bpy.data.images.new("avuc", n, m)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.repeat(print_.T[..., None], 4, -1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = str(KAYNAK / "models" / folder / "avuc.png"), "PNG"
    im.save()
    bpy.data.images.remove(im)


def boot_print(folder="ayak_izi_hoppenstett", unit=0.139, middle=(-1.876, -34.628), half=(0.13, 0.215), step=0.002):
    """The print alone, as heights in metres over the soil round it, 2 mm a step, toe towards +y, written as iz.npy."""
    ob = brought(folder)
    v = points(ob.data)
    v = np.stack([-(v[:, 0] - middle[0]), -(v[:, 1] - middle[1]), v[:, 2]], -1) * unit
    n = (round(2 * half[0] / step), round(2 * half[1] / step))
    i, j = np.floor((v[:, 0] + half[0]) / step).astype(int), np.floor((v[:, 1] + half[1]) / step).astype(int)
    ok = (i >= 0) & (i < n[0]) & (j >= 0) & (j < n[1])
    at = i[ok] * n[1] + j[ok]
    many = np.bincount(at, minlength=n[0] * n[1]).reshape(n).astype(np.float32)
    high = np.bincount(at, weights=v[ok, 2], minlength=n[0] * n[1]).reshape(n).astype(np.float32)
    for _ in range(3):  # empty places between the points take their neighbours' height
        gone = many == 0
        many[gone], high[gone] = blur(many, 1)[gone], blur(high, 1)[gone]
    h = high / np.maximum(many, 1e-6)
    a, b = np.meshgrid((np.arange(n[0]) + 0.5) * step - half[0], (np.arange(n[1]) + 0.5) * step - half[1], indexing="ij")
    sole = np.hypot(a / 0.042, b / 0.135) < 1
    # the soil of the scan was a heap on paving stones and he stood askew on it: laid level, heel and ball lie 10 mm deep, the arch between them higher
    plane = np.linalg.lstsq(np.stack([a[sole], b[sole], np.ones(sole.sum())], -1), h[sole], rcond=None)[0]
    h -= plane[0] * a + plane[1] * b + plane[2]
    h -= np.percentile(h[sole], 30) + 0.010
    np.save(KAYNAK / "models" / folder / "iz.npy", h.astype(np.float32))
    print("KIYI_YAP", folder, n, "taban", round(float(np.median(h[sole])), 4), "kenar", np.percentile(h[~sole], (50, 90)).round(4), flush=True)


if __name__ == "__main__":
    for name in ONLY or [*SCANS, "ayak_izi_hoppenstett", "kol_just8"]:
        {"ayak_izi_hoppenstett": boot_print, "kol_just8": reaching_arm}.get(name, prepare)(name)
