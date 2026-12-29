"""The scans of the lake shore made ready to be set down (docs/KAYNAKLAR.md, "Göl kıyısı"): metres, the ground they were photographed on cut
away, their long side along x, their foot on z 0. Each is written beside its scan as <folder>/<folder>.blend.

    blender -b --factory-startup -P blender/kaba/kiyi_yap.py -- <kaynak> [name ...]
"""
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kaba import dosya
from sahne.ortak import blur, smooth_step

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
    im = next((n.image for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    if im is None:  # a bare shape: what lies on it comes from other photographs
        return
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


def links(me):
    """The two ends of every edge, and whether only one face hangs on it."""
    e, on = np.empty(len(me.edges) * 2, np.int32), np.empty(len(me.loops), np.int32)
    me.edges.foreach_get("vertices", e)
    me.loops.foreach_get("edge_index", on)
    a, b = e.reshape(-1, 2).T
    return a, b, np.bincount(on, minlength=len(a)) == 1


def healed(ob, low, rings=5, fine=0.8):
    """Where the scanner could not look between the fingers the skin is torn: the ragged rims come off, a sheet is drawn over every hole above
    that height and pulled smooth. Gives back which points are new."""
    me = ob.data
    a, b, rim = links(me)
    high, dead = points(me)[:, 1] > low, np.zeros(len(me.vertices), bool)
    dead[a[rim]] = dead[b[rim]] = True
    dead &= high
    for _ in range(rings):
        on = dead[a] | dead[b]
        dead[a[on]] = dead[b[on]] = True
    cut(ob, dead & high)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.layers.int.new("ek")
    rims = lambda: [e for e in bm.edges if e.is_boundary and e.verts[0].co.y > low]
    for _ in range(3):
        while tied := [v for v, much in Counter(v for e in rims() for v in e.verts).items() if much > 2]:  # where two holes touch neither would close
            bmesh.ops.delete(bm, geom=tied, context="VERTS")
        bm.verts.index_update()
        bm.verts.ensure_lookup_table()
        after, holes = {}, []  # round every hole, the way its sheet has to turn
        for e in bm.edges:
            if e.is_boundary:
                after[e.link_loops[0].link_loop_next.vert.index] = e.link_loops[0].vert.index
        while after:
            ring = [next(iter(after))]
            while (on := after.pop(ring[-1], ring[0])) != ring[0]:
                ring.append(on)
            if len(ring) > 2 and all(bm.verts[k].co.y > low for k in ring):
                holes.append([bm.verts[k].co.copy() for k in ring])
        if max(map(len, holes), default=0) < 7:  # slits under a millimetre, where a sheet met itself, may stay
            break
        sheet = bmesh.new()
        for ring in holes:
            sheet.faces.new([sheet.verts.new(k) for k in ring])
        for _ in range(9):
            bmesh.ops.triangulate(sheet, faces=sheet.faces)
            bmesh.ops.beautify_fill(sheet, faces=sheet.faces, edges=[e for e in sheet.edges if not e.is_boundary])
            long = [e for e in sheet.edges if not e.is_boundary and e.calc_length() > fine]
            if not long:
                break
            bmesh.ops.subdivide_edges(sheet, edges=long, cuts=1)
        bmesh.ops.triangulate(sheet, faces=sheet.faces)
        own = sheet.verts.layers.int.new("ek")
        for k in sheet.verts:
            k[own] = not k.is_boundary
        piece = bpy.data.meshes.new("ek")
        sheet.to_mesh(piece)
        sheet.free()
        bm.from_mesh(piece)
        bpy.data.meshes.remove(piece)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    else:
        raise SystemExit("KIYI_YAP: taramanın delikleri kapanmadı")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    a, b, _ = links(me)
    v, new = points(me), np.empty(len(me.vertices), np.int32)
    me.attributes["ek"].data.foreach_get("value", new)
    me.attributes.remove(me.attributes["ek"])
    new = new > 0
    count = np.maximum(np.bincount(a, minlength=len(v)) + np.bincount(b, minlength=len(v)), 1)
    near = new.copy()
    for turns, only in ((600, new), (12, None)):
        if only is None:  # last the seam: five rings round the sheet
            for _ in range(5):
                on = near[a] | near[b]
                near[a[on]] = near[b[on]] = True
            only = near
        i = only[a] | only[b]
        p, q = a[i], b[i]
        for _ in range(turns):
            mean = np.stack([np.bincount(p, v[q, k], len(v)) + np.bincount(q, v[p, k], len(v)) for k in range(3)], -1)[only] / count[only, None]
            v[only] = mean
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.update()
    print("ONARILDI", len(v), "içinde", int(new.sum()), "nokta", flush=True)
    return near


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


def leaning_hand(folder="kol_just8", unit=0.23, wrist=(0.085, 3.11, 0.43), bend=20.0):
    """A scanned hand laid flat against a pane, the wrist in the origin, its back towards +x, its fingers towards -y: what of it touches the
    glass is the print in the breath on the windscreen (palm_print); the hand itself stands nowhere."""
    v = points(brought(folder).data) - wrist
    along, back = np.array((-0.427, -0.239, 0.872)), np.array((0.018, 0.717, 0.697))
    along /= np.linalg.norm(along)
    back /= np.linalg.norm(back)
    fingers = along - (along @ back) * back
    fingers /= np.linalg.norm(fingers)
    turn = np.radians(bend) * np.clip((-(v @ along) + 0.10) / 0.34, 0, 1)
    v = np.stack([v @ back, -(v @ fingers), v @ np.cross(fingers, back)], -1) * unit
    c, s = np.cos(turn), np.sin(turn)
    v[:, 0], v[:, 1] = c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1]
    v[:, 0] -= np.percentile(v[v[:, 1] < -0.04, 0], 1.0)  # its heel and its thumb touch the pane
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
    palm_print(v, folder)


# A real left hand scanned as it grasps (docs/KAYNAKLAR.md): how its own frame lies in the file, in millimetres: +x to the thumb, +y to the
# finger tips, +z out of its back; then knuckle, middle joint, last joint and tip of its forefinger, middle, ring and little finger and thumb,
# found by walking over its skin from the tips
HAND = np.array(((0.9462, 0.28253, 0.15774), (-0.02307, -0.42733, 0.9038), (0.32276, -0.85881, -0.39782))), np.array((-228.78, 5.0, -451.44))
FINGERS = np.array((((17, 60, 24), (37, 95.5, 31), (45.7, 111, 17.6), (51.6, 123.4, 1.2)),
                    ((-4, 64, 25), (-1.1, 107.5, 27.3), (9.4, 122.1, 12), (21.9, 128.7, -2.7)),
                    ((-17, 62, 13), (-19.7, 105.7, 8.7), (-8, 121.2, -3.3), (4.3, 133.9, -11.5)),
                    ((-29, 60, -4), (-30.5, 90, -18), (-25.2, 103.7, -29), (-19.4, 118.3, -35.8)),
                    ((25, 12, 2), (50, 38, -10), (62, 58, -17), (62, 85, -24))), float)
# How it holds the stone of the mouth, found by least squares on that very scan as SILL and LOOKS set it: every pad on the stone, as near to the
# scanned grasp as that goes, by somebody who hangs from it out of the water; for another stone these figures must be found anew (grasping_hand()
# stops if a finger hangs in the air). Degrees each finger closes at its knuckle and its middle joint, and the thumb stands off from the
# forefinger; the turn about the upright, the pitch and the roll of the hand; its place in the mouth's frame (metres: out of the hole, to its
# left, up). The wrist bends back into the hole, and to the side of the little finger, as it does under a weight.
CLOSED = np.radians(((9.33, 2.88, 1.73), (8.67, 1.40, 0.84), (4.06, 1.48, 0.89), (-8.01, -5.26, -3.15), (-12.90, 4.48, 2.24)))
SPREAD, WRIST = np.radians(14.0), np.radians((22.0, 26.0))
HELD = (63.89, 38.29, 2.79), (0.0557, -0.3310, 0.5185)
# Its arm: at y JOIN (millimetres) the scan of the hand, that ends in a sleeve, hands over to a whole forearm (ARM: metres to the unit, its wrist, the way to
# its fingers and the way out of its back), and that ELBOW before the elbow to a man's body, a little
# THIN; the elbow keeps the angle HANGS
JOIN, ELBOW, THIN, HANGS, ARM = -75.0, 27.0, 0.94, np.radians(5.0), (230.0, (0.085, 3.11, 0.43), (-0.427, -0.239, 0.872), (0.018, 0.717, 0.697))


def turned(v, at, axis, angle):
    c, s, r = np.cos(angle)[:, None], np.sin(angle)[:, None], v - at
    return at + r * c + np.cross(axis, r) * s + (r @ axis)[:, None] * axis * (1 - c)


def pressed(v, pads, folder):
    """Flesh gives, stone does not: what has gone into the stone lies flat on it."""
    with bpy.data.libraries.load(str(KAYNAK / "models" / folder / f"{folder}.blend")) as (src, dst):
        dst.meshes = src.meshes[:1]
    stone = dst.meshes[0]
    tree = BVHTree.FromPolygons([p.co for p in stone.vertices], [p.vertices for p in stone.polygons])
    bpy.data.meshes.remove(stone)
    deep = np.full(len(v), 1.0)
    for i in np.nonzero(v[:, 1] < -0.30)[0]:
        at, out, _face, _far = tree.find_nearest(Vector(v[i]), 0.02)
        if at is not None:
            deep[i] = (Vector(v[i]) - at).dot(out)
            if deep[i] < 0:
                v[i] = at + out * 0.0002
    print("BASTI en derin", round(float(-deep.min() * 1000), 1), "mm,", int((deep < 0).sum()), "nokta, parmak uçlarında", int(((deep < 0) & pads).sum()), flush=True)
    if not ((deep < 0) & pads).any() or deep.min() < -0.006:
        raise SystemExit("KIYI_YAP: el taşa oturmuyor, duruşu bu taş için yeniden bulunmalı")


def unit(v):
    return v / np.linalg.norm(v)


def rings(tree, mids, way, front, far, n=360):
    """How far a skin lies from these middles of an arm, n to every ring, looked at from outside: the angle runs from its front the way that way x front points.
    And where that is, and on which of its faces."""
    turn, out, at, face = np.linspace(0, 2 * np.pi, n, endpoint=False), np.full((len(mids), n), np.nan), np.zeros((len(mids), n, 3)), np.zeros((len(mids), n), np.int32)
    for i, (m, t, f) in enumerate(zip(mids, way, front, strict=True)):
        side = np.cross(t, f)
        for k, q in enumerate(turn):
            d = np.cos(q) * f + np.sin(q) * side
            place, _out, on, long = tree.ray_cast(Vector(m + far * d), Vector(-d), far)
            if place is not None:
                out[i, k], at[i, k], face[i, k] = far - long, place, on
    if np.isnan(out).any():
        raise SystemExit(f"KOL: {int(np.isnan(out).sum())} ışın boşa gitti")
    return out, at, face


def tones(at, face, v, f, uv, picture):
    """What its own photograph shows at these places of a scan, against the mean of it all."""
    a, b, c = (v[f[face, k]] for k in range(3))
    ab, ac, ap = b - a, c - a, at - a
    d = [(p * q).sum(-1) for p, q in ((ab, ab), (ab, ac), (ac, ac), (ap, ab), (ap, ac))]
    low = d[0] * d[2] - d[1] ** 2
    s, t = ((d[2] * d[3] - d[1] * d[4]) / low)[..., None], ((d[0] * d[4] - d[1] * d[3]) / low)[..., None]
    k = uv[face]
    spot = np.clip(k[..., 0, :] * (1 - s - t) + k[..., 1, :] * s + k[..., 2, :] * t, 0, 0.9999) * picture.shape[1::-1]
    seen = picture[spot[..., 1].astype(int), spot[..., 0].astype(int)]
    return seen / seen.mean((0, 1))


def middles(v, along, steps):
    """The line through the middle of an arm, that runs along this way: a gently bent one through the middles of its slices."""
    a, b = np.linalg.svd(along[None])[2][1:]
    t, x, y = v @ along, v @ a, v @ b
    got = np.array([[(w[k].min() + w[k].max()) / 2 for w in (x, y)] for q in steps for k in (np.abs(t - q) < 2.5,)])
    line = [np.polynomial.Polynomial.fit(steps, got[:, k], 2) for k in (0, 1)]
    return lambda q: q[:, None] * along + line[0](q)[:, None] * a + line[1](q)[:, None] * b


def onto(a, b, c, d):
    """The turn that takes the way a to c and what of b stands across it to what of d stands across c."""
    frame = lambda p, q: np.stack([p, r := unit(q - (q @ p) * p), np.cross(p, r)], 1)
    return frame(unit(c), d) @ frame(unit(a), b).T


def carried(line, front):
    """The way a line goes at each of its places, and a front that is carried along it without a twist."""
    ways, fronts = np.gradient(line, axis=0), []
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    for t in ways:
        fronts.append(front := unit(front - (front @ t) * t))
    return ways, np.array(fronts)


def arm_behind(ob):
    """Behind the wrist the arm goes on. Every scan is taken as the distance of its skin from the middle of the arm, ring by ring, so one passes into the next."""
    me, n = ob.data, 360
    # the forearm: a right one, so it is mirrored; its wrist is laid to the wrist of the hand, both have their backs up
    per, wrist, along, back = (np.array(k, float) for k in ARM)
    along = unit(along)
    back = unit(back - (back @ along) * along)
    fore = (FOREARM[0] - wrist) @ np.stack([np.cross(back, along), along, back], 1) * per
    hand, down = points(me), np.array((0, -1.0, 0))
    near = hand[hand[:, 1] < -40]
    lines = middles(near, down, np.arange(55, 99, 4.0)), middles(fore, down, np.arange(60, 246, 6.0))
    ways = [unit((c(np.array([q + 10.0])) - c(np.array([q - 10.0])))[0]) for c, q in zip(lines, (-JOIN + 12, -JOIN + 12), strict=True)]
    up = np.array((0, 0, 1.0))
    turn = onto(ways[1], up, ways[0], up)
    here, there = lines[0](np.array([-JOIN + 12]))[0], lines[1](np.array([-JOIN + 12]))[0]
    fore = (fore - there) @ turn.T + here
    middle = np.concatenate([lines[0](np.arange(-JOIN + 1, -JOIN + 12)), (lines[1](np.arange(-JOIN + 12, 236.0)) - there) @ turn.T + here])
    # the elbow and the upper arm: the body of the figures, its elbow bent as it rests
    with np.load(Path(__file__).resolve().parents[1] / "sahne/varlik/insan.npz") as z:
        names, q = [str(k) for k in z["bones"]], z["quads"].astype(np.int64)
        v, heads, tails = (z[f"orman_adam_{k}"].astype(np.float64) for k in ("v", "bas", "uc"))
        far = z["weights"][:, [names.index(k) for k in ("upperarm_l", "lowerarm_l", "clavicle_l", "hand_l")]].sum(1) > 0.5
    shoulder, elbow, hold = heads[names.index("upperarm_l")], heads[names.index("lowerarm_l")], tails[names.index("lowerarm_l")]
    q = q[far[q].all(1)]
    used, q = np.unique(q, return_inverse=True)
    body = bpy.data.meshes.new("govde")
    body.from_pydata(((v[used] - elbow) * 1000 * THIN).tolist(), [], q.reshape(-1, 4).tolist())
    limb = bpy.data.objects.new("govde", body)
    bpy.context.scene.collection.objects.link(limb)
    limb.modifiers.new("yuvarlak", "SUBSURF").levels = 3
    round_ = limb.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    round_.calc_loop_triangles()
    v, q = points(round_), np.empty(len(round_.loop_triangles) * 3, np.int32)
    round_.loop_triangles.foreach_get("vertices", q)
    a, b = unit(elbow - hold), unit(shoulder - elbow)
    bends = unit(b - (b @ a) * a)
    end = middle[-1] - middle[-6]
    turn = onto(a, bends, end, -up)
    at = middle[-1] + unit(end) * ELBOW
    v, a, b = v @ turn.T + at, turn @ a, turn @ b
    # one line through the middle of all of it, round at the elbow; under the water it only goes on
    s = np.arange(0.0, 560.0, 2.0)
    bent = smooth_step(ELBOW - 34, ELBOW + 34, s)[:, None]
    ways = (1 - bent) * a + bent * b
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    rest = middle[-1] + np.cumsum(ways * 2.0, 0)
    rest += np.clip((s - ELBOW + 34) / 68, 0, 1)[:, None] * (at + b * (s[-1] - ELBOW) - rest[-1])
    line, m = np.concatenate([middle, rest]), len(middle)
    ways, front = carried(line, -up)
    # how thick: the hand's own skin, the forearm's, the body's
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    tree = lambda v, f: BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)
    me.calc_loop_triangles()
    f = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", f)
    f = f.reshape(-1, 3)
    f = f[(hand[f, 1] < -40).all(1)]
    first, last = np.nonzero(long < 15)[0], np.nonzero(long[:m] > long[m - 1] - 60)[0]
    deep = np.empty((len(line), n))
    deep[:m], *there = rings(tree(fore, FOREARM[1]), line[:m], ways[:m], front[:m], 90.0)
    own = rings(tree(hand, f), line[first], ways[first], front[first], 60.0)[0]
    w = smooth_step(1, 14, long[first])[:, None]
    deep[first] = (1 - w) * own + w * deep[first]
    solid = tree(v, q.reshape(-1, 3))
    seen = np.nonzero(long < long[m - 1] + ELBOW + 215)[0]
    seen = seen[seen >= last[0]]
    limb_ = rings(solid, line[seen], ways[seen], front[seen], 70.0)[0]
    w = smooth_step(long[last[0]], long[m - 1], long[seen])[:, None]
    grown = np.concatenate([deep[last], np.repeat(deep[m - 1:m], len(seen) - len(last), 0)])
    deep[seen] = (1 - w) * grown + w * limb_
    deep[seen[-1] + 1:] = deep[seen[-1]]
    for _ in range(3):  # the seams between them lie wide
        deep[1:-1] = 0.25 * deep[:-2] + 0.5 * deep[1:-1] + 0.25 * deep[2:]
    # who hangs from it has an arm all but straight: the fold in the elbow opens
    opens = 0.25 * smooth_step(80, 30, np.abs(long - long[m - 1] - ELBOW))[1:-1, None]
    for _ in range(120):
        deep[1:-1] += opens * (deep[:-2] - 2 * deep[1:-1] + deep[2:])
    ways = (1 - bent) * a + bent * (np.cos(HANGS) * a + np.sin(HANGS) * unit(b - (b @ a) * a))
    line[m:] = middle[-1] + np.cumsum(ways / np.linalg.norm(ways, axis=1)[:, None] * 2.0, 0)
    ways, front = carried(line, -up)
    turns = np.linspace(0, 2 * np.pi, n, endpoint=False)
    skin = line[:, None] + deep[..., None] * (np.cos(turns)[None, :, None] * front[:, None] + np.sin(turns)[None, :, None] * np.cross(ways, front)[:, None])
    # what its photograph shows; above the elbow, where there is none, the same once more the other way round
    tone = tones(*there, fore, *FOREARM[1:])
    tone = 1 + (tone[np.abs((np.arange(len(line)) + m - 1) % (2 * m - 2) - m + 1)] - 1) * smooth_step(4, 60, long)[:, None, None]
    # the hand's scan is cut clean, and the first ring sewn to the edge
    bm = bmesh.new()
    bm.from_mesh(me)
    lies = bm.verts.layers.float_vector.new("ton")
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=line[0] - ways[0], plane_no=ways[0], clear_outer=True)
    flat = lambda k: abs((np.array(k.co) - line[0] + ways[0]) @ ways[0]) < 1e-3
    edge = {k for e in bm.edges if e.is_boundary and all(flat(k) for k in e.verts) for k in e.verts}
    angle = lambda k: np.arctan2((np.array(k.co) - line[0]) @ np.cross(ways[0], front[0]), (np.array(k.co) - line[0]) @ front[0]) % (2 * np.pi)
    edge = sorted(edge, key=angle)
    new = [[bm.verts.new(p) for p in ring] for ring in skin]
    for ring, shown in zip(new, tone, strict=True):
        for k, p in zip(ring, shown, strict=True):
            k[lies] = p
    for a, b in pairwise(new):
        for k in range(n):
            bm.faces.new((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]))
    bm.faces.new(new[-1])
    i, j, many = 0, 0, len(edge)
    at, on = [*map(angle, edge), 9.0], [*turns, 2 * np.pi]
    at[many] = at[0] + 2 * np.pi
    while i < many or j < n:
        if j == n or (i < many and at[i + 1] < on[j + 1]):
            bm.faces.new((edge[i % many], new[0][j % n], edge[(i + 1) % many]))
            i += 1
        else:
            bm.faces.new((edge[i % many], new[0][j], new[0][(j + 1) % n]))
            j += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    bpy.data.objects.remove(limb)
    print("KIYI_YAP kol: kenar", len(edge), "halka", len(skin), "bilekten omza mm", round(long[seen[-1]] - JOIN), "önkol", round(long[m - 1] + ELBOW - JOIN), flush=True)


FOREARM = []


def grasping_hand(folder="el_kavrayan_thunk3d"):
    """The hand that holds on to the stone from inside, and its arm: laid round the scanned stone's edge, in the mouth's own frame. Every point keeps
    its place on the unbent hand and which way it looks there (yer, metres, and yon), the tone of the forearm's own photograph (ton), how deep it lies in a
    fold (kiris), how near a finger tip (uc), and whether it is nail (tirnak)."""
    fore = brought("kol_just8").data
    fore.calc_loop_triangles()
    f, on, uv = np.empty(len(fore.loop_triangles) * 3, np.int32), np.empty(len(fore.loop_triangles) * 3, np.int32), np.empty(len(fore.loops) * 2, np.float32)
    fore.loop_triangles.foreach_get("vertices", f)
    fore.loop_triangles.foreach_get("loops", on)
    fore.uv_layers[0].uv.foreach_get("vector", uv)
    skin = next(n for n in fore.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    picture = skin.inputs["Base Color"].links[0].from_node.image
    picture.scale(1024, 1024)
    seen = np.empty(1024 * 1024 * 4, np.float32)
    picture.pixels.foreach_get(seen)
    FOREARM[:] = points(fore), f.reshape(-1, 3), uv.reshape(-1, 2)[on].reshape(-1, 3, 2), seen.reshape(1024, 1024, 4)[..., :3]
    ob = brought(folder)
    me = ob.data
    v = points(me) @ HAND[0].T - HAND[1]
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
    bm.to_mesh(me)
    bm.free()
    cut(ob, points(me)[:, 1] < -101)  # there its sleeve begins
    arm_behind(ob)
    torn = healed(ob, -60)
    v = points(me)
    # folds: where the skin lies under the level of its surroundings, once finely and once broadly
    a, b, _ = links(me)
    count = np.maximum(np.bincount(a, minlength=len(v)) + np.bincount(b, minlength=len(v)), 1)[:, None]
    around = lambda p: np.stack([np.bincount(a, p[b, k], len(v)) + np.bincount(b, p[a, k], len(v)) for k in range(3)], -1) / count
    out = np.empty(len(v) * 3, np.float32)
    me.vertices.foreach_get("normal", out)
    out, level, deep = out.reshape(-1, 3), v, []
    for turns in (12, 60):
        for _ in range(turns):
            level = around(level)
        deep.append(((level - v) * out).sum(1))
    folds = np.maximum(np.clip(deep[0] / 0.05, 0, 1) * 0.6 + np.clip(deep[1] / 0.30, 0, 1) * 0.6, 0.9 * torn)  # mud lies over what was mended
    # which finger a point goes with, and past which of its joints it lies
    near, past, nail, tip = np.empty((5, len(v))), np.empty((5, len(v), 3)), np.zeros(len(v)), np.full(len(v), 99.0)
    axes = np.array([np.cross(c[1] - c[0], c[3] - c[2]) for c in FINGERS])
    axes /= np.linalg.norm(axes, axis=1)[:, None]
    for f, c in enumerate(FINGERS):
        near[f], before = 1e9, None
        for k in range(3):
            long = np.linalg.norm(c[k + 1] - c[k])
            u = (c[k + 1] - c[k]) / long
            t = np.clip((v - c[k]) @ u, 0, long + (30 if k == 2 else 0))
            near[f] = np.minimum(near[f], np.linalg.norm(v - c[k] - t[:, None] * u, axis=1))
            m = u if before is None else (u + before) / np.linalg.norm(u + before)
            past[f, :, k], before = smooth_step(-9, 9, (v - c[k]) @ m) * (past[f, :, k - 1] if k else 1), u
        back = np.cross(before, axes[f])
        r = v - c[3]
        plate = smooth_step(-15, -12, r @ before) * smooth_step(7.0, 5.5, np.abs(r @ axes[f])) * smooth_step(0.35, 0.65, out @ back) * smooth_step(26, 20, np.linalg.norm(r, axis=1))
        nail, tip = np.maximum(nail, plate), np.minimum(tip, np.linalg.norm(r, axis=1))
    for f in range(5):
        soft = 14 if f == 4 else 7
        past[f] *= (smooth_step(-soft, soft, np.delete(near, f, 0).min(0) - near[f]) * (near[f] < 26))[:, None]
    shown = np.empty(len(v) * 3, np.float32)
    me.attributes["ton"].data.foreach_get("vector", shown)
    shown = shown.reshape(-1, 3)
    shown[shown.sum(1) == 0] = 1  # the scan of the hand has no photograph
    me.attributes["ton"].data.foreach_set("vector", shown.ravel())
    for name, kind, value in (("yer", "FLOAT_VECTOR", v * 0.001), ("yon", "FLOAT_VECTOR", out), ("kiris", "FLOAT", folds), ("uc", "FLOAT", smooth_step(38, 6, tip)), ("tirnak", "FLOAT", nail)):
        me.attributes.new(name, kind, "POINT").data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", value.astype(np.float32).ravel())
    behind = 1 - smooth_step(-50, 22, v[:, 1])
    v = turned(v, np.array((0, 0, -4.0)), np.array((1.0, 0, 0)), WRIST[0] * behind)
    v = turned(v, np.array((0, 0, -4.0)), np.array((0, 0, 1.0)), -WRIST[1] * behind)
    web = past[4, :, 0]
    v = turned(v, FINGERS[4, 0], np.array((0, 0, 1.0)), -SPREAD * web)
    away = np.array(Matrix.Rotation(-SPREAD, 3, "Z"))
    joints = [*FINGERS[:4], FINGERS[4, 0] + (FINGERS[4] - FINGERS[4, 0]) @ away.T]
    axes[4] = away @ axes[4]
    for f, c in enumerate(joints):
        for k in (2, 1, 0):
            on = past[f, :, k] > 0
            v[on] = turned(v[on], c[k], axes[f], CLOSED[f, k] * past[f, on, k])
    stretched = (web > 0.02) & (web < 0.98) & (v[:, 1] > 5)
    for _ in range(25):  # the skin between thumb and forefinger gives
        v[stretched] = around(v)[stretched]
    (way, pitch, roll), at = np.radians(HELD[0]), HELD[1]
    lie = np.array(((0, np.cos(way), np.sin(way)), (0, -np.sin(way), np.cos(way)), (1, 0, 0)))  # thumb up, fingers away from the opening
    lie = np.array(Matrix.Rotation(pitch, 3, np.cross(lie[:, 1], (0, 0, 1)))) @ np.array(Matrix.Rotation(roll, 3, lie[:, 1])) @ lie
    v = v * 0.001 @ lie.T + at
    pressed(v, tip < 16, "su_agzi_landofiron")
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.materials.clear()
    me.update()
    keep(ob, folder, 400000)


def palm_print(v, folder, step=0.001, half=0.13, low=-0.14, high=0.26):
    """What of that palm touches a pane, seen through the glass, thumb to the right: 26 x 40 cm, one millimetre a step, the wrist 14 cm over
    the lower edge; under it the water that ran out of it, in the ways of a scanned leak. Written as avuc.png."""
    n, m = round(2 * half / step), round((high - low) / step)
    i, j = np.floor((-v[:, 2] + half) / step).astype(int), np.floor((-v[:, 1] - low) / step).astype(int)
    ok = (i >= 0) & (i < n) & (j >= round((0.012 - low) / step)) & (j < m)
    deep = np.full((n, m), 9.0, np.float32)
    np.minimum.at(deep, (i[ok], j[ok]), v[ok, 0])
    skin = blur((deep < 8).astype(np.float32), 1) > 0.25
    for _ in range(3):
        deep = np.where(deep < 8, deep, np.minimum.reduce([np.roll(deep, by, axis) for axis in (0, 1) for by in (1, -1)]))
    deep = np.where(skin & (deep < 8), deep, 0.0).astype(np.float32)
    # pressed on a pane the flesh gives way until nearly all of it lies on the glass: only the hollow of the palm, the creases and its round edges stay off
    round_it = blur(deep, 26) / np.maximum(blur(skin.astype(np.float32), 26), 1e-3)
    touch = np.clip((round_it - blur(deep, 4) + 0.0088) / 0.0050, 0, 1) * smooth_step(0.55, 0.85, blur(skin.astype(np.float32), 3))
    touch = np.maximum(touch, 0.84 * smooth_step(0.70, 0.95, blur(skin.astype(np.float32), 3)))
    for _ in range(2):  # and spreads: a finger leaves a print two millimetres broader to each side than it is
        touch = np.maximum.reduce([touch, *(np.roll(touch, by, axis) for axis in (0, 1) for by in (1, -1))])
    across, along = np.meshgrid((np.arange(n) + 0.5) * step - half, (np.arange(m) + 0.5) * step + low, indexing="ij")
    heel = (along > 0.02) & (along < 0.05)
    middle = float((across * touch)[heel].sum() / touch[heel].sum())
    touch *= smooth_step(0.0, 0.012, along - 0.018 - 11.0 * (across - middle) ** 2 * (along < 0.07))  # the ball of the hand is round
    torn = np.random.default_rng(5).random((n, m)).astype(np.float32)
    torn = blur(torn, 2) - blur(torn, 7)
    touch = np.clip(touch * (1.0 + 0.14 * torn / max(float(torn.std()), 1e-6)), 0, 1)
    pick = np.random.default_rng(11)
    leak = bpy.data.images.load(str(KAYNAK / "materials/leakage/Tileable_Leakage_tc1fdi2c_4K_Opacity.jpg"))
    wide, tall = leak.size
    seen = np.empty(wide * tall * 4, np.float32)
    leak.pixels.foreach_get(seen)
    bpy.data.images.remove(leak)
    seen = seen.reshape(tall, wide, 4)[:, :, 0]
    # its runs hang from the heel of the hand: eleven centimetres of them, gathered under the palm
    foot = round((0.045 - low) / step)
    a, b = np.meshgrid(np.arange(n), np.arange(foot), indexing="ij")
    drip = np.zeros_like(touch)
    drip[:, :foot] = seen[(b / foot * 0.80 * (tall - 1)).astype(int), (1330 + (a - n / 2) * 7.5 + 420).astype(int) % wide]
    drip *= smooth_step(0.046, 0.036, np.abs(across - middle)) * smooth_step(-0.13, -0.02, along)
    print_ = np.clip(np.maximum(blur(touch, 1), 0.85 * blur(drip, 1)), 0, 1)
    # the same hand slipping: nine centimetres of glass wiped in streaks above the place where it stopped
    streak = blur(np.repeat(pick.random(n).astype(np.float32)[:, None], 3, 1), 1)[:, :1]
    streak = 0.35 + 0.65 * smooth_step(0.38, 0.62, streak)
    trail = np.zeros_like(touch)
    for by in range(4, 92, 4):
        trail = np.maximum(trail, np.pad(touch, ((0, 0), (by, 0)))[:, :m] * (1 - by / 130) * streak)
    for name, a in (("avuc", print_), ("avuc_kayan", np.maximum(print_, blur(trail, 1)))):
        written(a.T, KAYNAK / "models" / folder / f"{name}.png")


def written(a, path):
    """Rows from below, 0 to 1, as a grey picture."""
    im = bpy.data.images.new(path.stem, a.shape[1], a.shape[0])
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.repeat(np.clip(a, 0, 1)[..., None], 4, -1).astype(np.float32).ravel())
    im.file_format = "PNG"

    def write(to):
        im.filepath_raw = str(to)
        im.save()
    dosya.whole(path, write)
    bpy.data.images.remove(im)


def ear(folder="foliage_002", stem="Foliage002_2K-JPG"):
    """How much of a photographed ear of grass stands between the eye and a lamp behind it: its cut-out, softened. Written as kalinlik.png."""
    im = bpy.data.images.load(str(KAYNAK / "materials" / folder / f"{stem}_Opacity.jpg"))
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    written(blur(a.reshape(im.size[1], im.size[0], 4)[:, :, 0], 12), KAYNAK / "materials" / folder / "kalinlik.png")
    print("KIYI_YAP", folder, tuple(im.size), flush=True)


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
    dosya.whole(KAYNAK / "models" / folder / "iz.npy", lambda to: np.save(to, h.astype(np.float32)))
    print("KIYI_YAP", folder, n, "taban", round(float(np.median(h[sole])), 4), "kenar", np.percentile(h[~sole], (50, 90)).round(4), flush=True)


# what water has left in soft ground, scanned from the air: how far it is turned (degrees), metres across the whole scan, the piece kept (metres, the lake towards -y),
# how wide a swell is taken out of it. Ripples and rills keep their shape at every size; here a ripple is a hand's breadth from the next, a rill two fingers deep.
TIDE = {
    "gelgit_dalga_geoscotia": (66.2, 2.45, (-0.62, 0.62, -0.80, 0.80), 0.11),
    "gelgit_agaci_metazeon": (180.0, 3.1, (-1.25, 1.15, -1.42, 1.32), 0.34),
}


def tide(folder, step=0.0045):
    """The ground as heights in metres over its own mean, `step` metres a point, written as iz.npy; nan where the scan has nothing."""
    turn, size, box, swell = TIDE[folder]
    v = points(brought(folder).data)
    plane = np.linalg.lstsq(np.stack([v[:, 0], v[:, 1], np.ones(len(v))], -1), v[:, 2], rcond=None)[0]
    high = v[:, 2] - v[:, :2] @ plane[:2] - plane[2]
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    x, y = v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c
    unit = size / max(np.ptp(v[:, 0]), np.ptp(v[:, 1]))
    x, y, high = (x - (x.min() + x.max()) / 2) * unit, (y - (y.min() + y.max()) / 2) * unit, high * unit
    n = (round((box[1] - box[0]) / step), round((box[3] - box[2]) / step))
    i, j = np.floor((x - box[0]) / step).astype(int), np.floor((y - box[2]) / step).astype(int)
    ok = (i >= 0) & (i < n[0]) & (j >= 0) & (j < n[1])
    at = i[ok] * n[1] + j[ok]
    many = np.bincount(at, minlength=n[0] * n[1]).reshape(n).astype(float)
    total = np.bincount(at, weights=high[ok], minlength=n[0] * n[1]).reshape(n)
    known = blur(many, 6) > 0
    h = total / np.maximum(many, 1e-9)
    for r in (1, 1, 2, 3, 6):  # empty places between the points take their neighbours' height
        gone = many == 0
        some = blur(many, r)
        h[gone], many[gone] = (blur(h * many, r) / np.maximum(some, 1e-9))[gone], np.where(some > 1e-6, 1.0, 0.0)[gone]
    r = round(swell / step)
    h = np.where(known, h, 0.0)
    h -= blur(h, r) / np.maximum(blur(known.astype(float), r), 1e-3)
    h[~known] = np.nan
    dosya.whole(KAYNAK / "models" / folder / "iz.npy", lambda to: np.save(to, h.astype(np.float32)))
    print("KIYI_YAP", folder, n, "bilinen", round(float(known.mean()), 3), "yükseklik mm", (1000 * np.nanpercentile(h, (1, 10, 50, 90, 99))).round(2), flush=True)


if __name__ == "__main__":
    for name in ONLY or [*SCANS, "ayak_izi_hoppenstett", "kol_just8", "el_kavrayan_thunk3d", "foliage_002", *TIDE]:
        {"ayak_izi_hoppenstett": boot_print, "kol_just8": leaning_hand, "el_kavrayan_thunk3d": grasping_hand, "foliage_002": ear, **dict.fromkeys(TIDE, tide)}.get(name, prepare)(name)
