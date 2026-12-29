"""D2: the wishing tree that closes over the old road (user choice 2026-12-19: the dead tree one has to pass under).

Seventy years of wishes on a leafless tree: torn rags that were really let fall (cloth simulation), ribbons,
cut braids, and babies' bonnets. It stands at the origin, leans over +X (the road); the visitor comes from -Y.
What hangs, hangs free: a thing is tied only where it goes through neither wood nor what hangs there already.
Every hung thing turns about its own knot, its object origin, and carries for the game:
  asili    what it is (caput, kurdele, orgu, baslik)
  faz      where in the sway it is; all of them lean towards the visitor, against the wind

blender -b --factory-startup -P blender/sahne/dilek_agaci.py -- <out.blend> [<test render prefix>]
"""
import math
import os
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

LIB = Path(os.environ.get("KARASU_KAYNAK", Path(__file__).resolve().parents[2] / "kaynak"))
SEED = 1986
ROAD_X = 3.6          # the middle of the road, seen from the trunk
SCALE = 2.55          # the scan is a small island tree: at this size its arms reach across the road
HUNG = {"caput": 350, "kurdele": 44, "orgu": 16, "baslik": 6}
OLD = [(.44, .41, .35), (.33, .30, .25), (.27, .28, .28), (.38, .34, .31), (.20, .175, .15), (.30, .33, .34), (.27, .17, .145), (.50, .48, .43), (.36, .34, .29)]


def mesh(name, v, f, mat=None, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f])
    if uv is not None:
        layer = me.uv_layers.new(name="UV")
        for loop in me.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    for p in me.polygons:
        p.use_smooth = True
    if mat:
        me.materials.append(mat)
    return me


def link(ob):
    bpy.data.collections["DILEK"].objects.link(ob)
    return ob


# ---------------------------------------------------------------- materials

def cloth_material(name, folder, stem, size, rough, satin=False, worn=9.0, thin=0.0):
    """A scanned weave in the object's own old colour, with rain dirt that gathers towards the torn end."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, b = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled")
    L(b.outputs[0], out.inputs[0])
    uv, info = N("ShaderNodeUVMap"), N("ShaderNodeObjectInfo")
    scale = N("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs["Scale"].default_value = 1 / size
    L(uv.outputs[0], scale.inputs[0])

    def scan(kind, raw):
        t = N("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(LIB / "materials" / folder / f"{stem}_{kind}.jpg"), check_existing=True)
        if raw:
            t.image.colorspace_settings.name = "Non-Color"
        L(scale.outputs[0], t.inputs[0])
        return t.outputs[0]

    def mix(kind, a, c, fac=1.0):
        n = N("ShaderNodeMixRGB")
        n.blend_type = kind
        for slot, val in ((0, fac), (1, a), (2, c)):
            if hasattr(val, "links"):
                L(val, n.inputs[slot])
            else:
                n.inputs[slot].default_value = val
        return n.outputs[0]

    col = mix("MULTIPLY", info.outputs["Color"], scan("BaseColor", False), 0.65)
    dirt, ramp = N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
    dirt.inputs["Scale"].default_value, dirt.inputs["Detail"].default_value = worn, 8.0
    geo = N("ShaderNodeNewGeometry")
    L(geo.outputs["Position"], dirt.inputs["Vector"])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.40, 0.66
    L(dirt.outputs[0], ramp.inputs[0])
    col = mix("MULTIPLY", col, mix("MIX", (0.60, 0.57, 0.50, 1) if thin else (0.30, 0.25, 0.18, 1), (1, 1, 1, 1), ramp.outputs[0]), 0.85)
    L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.45 if satin else 0.0 if thin else 0.15
    nm = N("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.4 if satin else 2.2 if thin else 1.0
    L(scan("Normal", True), nm.inputs["Color"])
    L(nm.outputs[0], b.inputs["Normal"])
    if thin:  # worn so thin that a lantern shows through it
        through, both = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader")
        both.inputs[0].default_value = thin
        L(col, through.inputs["Color"])
        L(nm.outputs[0], through.inputs["Normal"])
        L(b.outputs[0], both.inputs[1])
        L(through.outputs[0], both.inputs[2])
        L(both.outputs[0], out.inputs[0])
    return m


def plain(name, rgb, rough, spec=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m


BEAD = []


def bead():
    """Pin, white, pupil, blue glass."""
    return [plain("DILEK_igne", (0.16, 0.10, 0.06), 0.6), plain("DILEK_boncuk_ak", (0.62, 0.66, 0.68), 0.12, 0.6),
            plain("DILEK_boncuk_bebek", (0.004, 0.004, 0.008), 0.08, 0.7), plain("DILEK_boncuk_mavi", (0.006, 0.030, 0.24), 0.08, 0.7)]


# ---------------------------------------------------------------- the things that hang

def pleated(width, length, rng, tail, cell=0.009):
    """A strip gathered to its knot: every row keeps its true width, folded like a fan at the top, open below."""
    nu, nv = max(5, round(width / cell)), round(length / cell)
    u = np.linspace(0, width, nu + 1)
    folds = 2 + rng.integers(0, 3)
    v, uv = [], []
    s = np.linspace(0, length, nv + 1)

    def wander(size, step):  # a smooth chance line down the strip
        n = max(3, round(length / step) + 2)
        return np.interp(s, np.linspace(0, length, n), rng.normal(0, size, n))

    left, right = (wander(0.10 * width, 0.11) + wander(0.05 * width, 0.02) for _ in range(2))
    open_, turn = np.clip(0.62 + wander(0.22, 0.16), 0.25, 0.97), wander(0.75, 0.22)
    turn = np.cumsum(turn) * cell / 0.12 + wander(0.12, 0.05)  # rain and years have wrung it
    sway = np.stack([wander(0.010, 0.18), wander(0.010, 0.18)], 1) * np.clip(s / 0.15, 0, 1)[:, None]
    off = rng.random(2)
    for k in range(nv + 1):
        s = k / nv * length
        f = 0.14 + (open_[k] - 0.14) * np.clip(s / 0.16, 0, 1) ** 0.8
        x = (u - width / 2) * f
        saw = np.abs(((u / width * folds + 0.25) % 1) - 0.5) * 2 - 0.5
        y = saw * width / folds / 2 * math.sqrt(1 - f * f)
        edge = np.linspace(-1, 1, nu + 1)
        x = x + np.where(edge < 0, left[k], right[k]) * np.abs(edge) ** 4  # torn, not cut
        x, y = x * math.cos(turn[k]) - y * math.sin(turn[k]) + sway[k][0], x * math.sin(turn[k]) + y * math.cos(turn[k]) + sway[k][1]
        for i in range(nu + 1):
            v.append((x[i], y[i] + tail * (0.010 + 0.05 * s), -s))
            uv.append((u[i] + off[0], s + off[1]))
    f = [(k * (nu + 1) + i, k * (nu + 1) + i + 1, (k + 1) * (nu + 1) + i + 1, (k + 1) * (nu + 1) + i) for k in range(nv) for i in range(nu)]
    if width > 0.04:  # rotten through: a few holes, and the torn end split upwards along the thread
        gone = set()
        for _ in range(rng.integers(1, 5)):
            ck, ci, rk = rng.uniform(0.3, 1.0) * nv, rng.uniform(0, nu), rng.uniform(1.0, 4.5)
            ri = rk * rng.uniform(0.3, 0.7)
            gone |= {(k, i) for k in range(nv - 1) for i in range(nu) if ((k - ck) / rk) ** 2 + ((i - ci) / ri) ** 2 < rng.uniform(0.6, 1.3)}
        split, high = rng.integers(1, nu - 1), rng.uniform(0.04, 0.35) * nv
        gone |= {(k, split) for k in range(int(nv - high), nv)}
        held, edge = set(), [(0, i) for i in range(nu)]  # what no thread holds any more has long since fallen
        while edge:
            k, i = edge.pop()
            if (k, i) not in held and (k, i) not in gone and 0 <= k < nv and 0 <= i < nu:
                held.add((k, i))
                edge += [(k + 1, i), (k - 1, i), (k, i + 1), (k, i - 1)]
        f = [q for n, q in enumerate(f) if divmod(n, nu) in held]
    return np.array(v), f, uv, nu + 1


def fall(name, parts, mat, seed, stiff, frames=70, held=None):
    """Let the strips fall under their own weight in a restless air, then keep the shape."""
    v, f, uv, pinned, ends = [], [], [], [], []
    for pv, pf, puv, row in parts:
        n = len(v)
        if row:  # a strip: tied at its head, torn at its foot
            pinned += range(n, n + 2 * row)
            ends.append((n + len(pv) - row, row))
        v += [tuple(p) for p in pv]
        uv += puv
        f += [tuple(i + n for i in q) for q in pf]
    ob = bpy.data.objects.new("dusen", mesh(name + "_ham", v, f, mat, uv))
    bpy.context.scene.collection.objects.link(ob)
    group = ob.vertex_groups.new(name="bag")
    group.add(pinned, 1.0, "REPLACE")
    for i, hold in (held or {}).items():
        group.add([i], hold, "REPLACE")
    c = ob.modifiers.new("kumas", "CLOTH")
    c.settings.vertex_group_mass = "bag"
    c.settings.quality, c.settings.mass = 6, 0.12
    c.settings.tension_stiffness = c.settings.compression_stiffness = 12
    c.settings.shear_stiffness, c.settings.bending_stiffness = 4, stiff
    c.settings.air_damping = 2.5
    c.point_cache.frame_end = frames
    bpy.ops.object.effector_add(type="TURBULENCE")
    air = bpy.context.object
    air.field.strength, air.field.size, air.field.seed = 1.4, 0.35, seed
    for fr in range(1, frames + 1):
        bpy.context.scene.frame_set(fr)
    used = {i for q in f for i in q}
    done = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    w = np.array([p.co[:] for p in done.vertices])
    ob.to_mesh_clear()
    for o in (ob, air):
        bpy.data.objects.remove(o)
    rng = np.random.default_rng(seed)
    for start, row in ends:  # loose threads where it was torn off
        for _ in range(row * (5 if held else 2)):
            i = start + rng.integers(0, row)
            if i not in used:
                continue
            p, way = w[i].copy(), (w[i] - w[i - row]) / max(np.linalg.norm(w[i] - w[i - row]), 1e-6)
            n, steps, long = len(w), 6, rng.uniform(0.004, 0.022) if held else rng.uniform(0.008, 0.05)
            line = [p]
            for _ in range(steps):
                way = way + rng.normal(0, 0.16 if held else 0.30, 3) + (0, 0, -0.25 if held else -0.12)
                way /= np.linalg.norm(way)
                line.append(line[-1] + way * long / steps)
            line = np.array(line)
            side = np.array((0.00035, 0.0002, 0)) * (0.45 if held else 1)
            w = np.concatenate([w, line - side, line + side])
            uv += [uv[i]] * (2 * (steps + 1))
            f += [(n + k, n + k + 1, n + steps + 2 + k, n + steps + 1 + k) for k in range(steps)]
    return mesh(name, w, f, mat, uv)


def knot(name, mat, seed):
    """Cloth wound twice about a branch of radius 1 along Z, with the hitch it is tied in at the bottom (-Y)."""
    rng = np.random.default_rng(seed)
    nu, nv = 64, 14
    wave = [(rng.integers(2, 9), rng.uniform(0, 6.28), rng.uniform(0.02, 0.06)) for _ in range(5)]
    v, uv = [], []
    for i in range(nu):
        a = i / nu * 2 * math.pi
        for k in range(nv):
            b = k / nv * 2 * math.pi
            low = math.exp(-((a - 1.5 * math.pi) / 0.45) ** 2)
            fold = sum(h * math.sin(n * a + p + 2.0 * math.sin(b)) for n, p, h in wave)
            thick = 0.17 + 0.42 * low + 0.6 * fold * (0.4 + abs(math.sin(b)))
            r = 1.02 + thick * (1 + math.cos(b))
            v.append((r * math.cos(a), r * math.sin(a), (0.75 + 0.35 * low + fold) * math.sin(b) + 0.25 * math.sin(a * 2 + seed)))
            uv.append((a * 0.02, b * 0.006))
    f = [(i * nv + k, ((i + 1) % nu) * nv + k, ((i + 1) % nu) * nv + (k + 1) % nv, i * nv + (k + 1) % nv) for i in range(nu) for k in range(nv)]
    return mesh(name, v, f, mat, uv)


def braid(name, mat, seed, length):
    """A cut plait: three locks of real strands, bound at both ends, its tip let loose."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, 90)
    v, f = [], []
    way, kink = rng.uniform(0, 6.283), rng.uniform(0, 6.283, 2)  # it keeps the set of the head it was cut from
    bend = length * (0.16 * t[:, None] ** 2 * (math.cos(way), math.sin(way))
                     + 0.035 * np.stack([np.sin(7 * t + kink[0]) - math.sin(kink[0]), np.sin(5 * t + kink[1]) - math.sin(kink[1])], 1))
    for lock in range(3):
        ph = t * length / 0.052 * 2 * math.pi / 2 + lock * 2 * math.pi / 3
        body = 1 - 0.45 * t
        cx, cy = 0.0095 * np.sin(ph) * body, 0.0055 * np.sin(2 * ph) * body
        for _ in range(95):
            r, a = 0.0068 * math.sqrt(rng.random()), rng.uniform(0, 6.283)
            stray = rng.random() < 0.10
            fly = np.cumsum(rng.normal(0, 0.0006 if stray else 0.00012, (90, 2)), 0)
            loose = np.clip((t - 0.90) / 0.10, 0, 1)[:, None]
            off = np.stack([np.cos(a + ph * 0.4), np.sin(a + ph * 0.4)], 1) * r * body[:, None]
            p = np.stack([cx, cy], 1) * (1 - 0.7 * loose) + off * (1 + 1.1 * loose) + fly + bend
            p = np.column_stack([p, -t * length * rng.uniform(0.96, 1.03)])
            way = np.gradient(p, axis=0)
            side = np.cross(way, (math.cos(a), math.sin(a), 0.1))
            side *= 0.00022 / np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
            n = len(v)
            v += list(p - side) + list(p + side)
            f += [(n + k, n + k + 1, n + 91 + k, n + 90 + k) for k in range(89)]
    return mesh(name, v, f, mat)


def bonnet(name, mat, seed, drop):
    """An infant's bonnet hung by its crown, open to the front (-Y): nothing in it.

    Cut and sewn as a real one: one length of muslin as wide as it is, gathered on a thread behind the frill and
    again at the nape, an eyelet frill twice as long as the edge it is sewn to. Every row is laid in folds that
    keep its true length, then the cloth is let fall; one tie is torn off short."""
    rng = np.random.default_rng(seed)
    folds, per = 34, 10
    na = folds * per
    lo, hi = math.radians(-42), math.radians(222)
    wide = 0.46  # metres of muslin from ear to ear
    rows = [("frill", k / 8) for k in range(8)] + [("crown", k / 44) for k in range(45)]
    phase = np.interp(np.linspace(0, folds, na + 1), np.arange(folds + 1), np.arange(folds + 1) + rng.normal(0, 0.22, folds + 1))
    v, uv, pin = [], [], {}
    for k, (part, t) in enumerate(rows):
        if part == "frill":
            y, r, cloth, depth = -0.050 - 0.026 * (1 - t), 0.066 + 0.016 * (1 - t), wide * 1.7, 0.9
        else:
            puff = math.sin(min(1, t / 0.75) * math.pi) ** 0.6 if t < 0.75 else 0
            back = np.clip((t - 0.50) / 0.50, 0, 1)
            y = -0.050 + 0.112 * min(1, t / 0.72) + 0.010 * back
            r, cloth, depth = (0.066 + 0.011 * puff) * math.sqrt(max(0, 1 - back ** 2)) + 0.012 * back, wide, 1.0
        shut = math.radians(46) * (np.clip((t - 0.35) / 0.5, 0, 1) if part == "crown" else 0)  # it closes at the nape
        f = min(0.98, r * (hi - lo + 2 * shut) / cloth)
        tall = cloth / folds / 4 * math.sqrt(1 - f * f) * 2 * depth
        for i in range(na + 1):
            a = lo - shut + (hi - lo + 2 * shut) * i / na
            saw = (abs(((phase[i] + 0.25) % 1) - 0.5) * 2 - 0.5) * tall
            rr = r + saw * (0.5 if part == "crown" and r < 0.05 else 1)
            down = 0.030 * (1 if part == "frill" else 1 - 0.7 * t) * max(0, -math.sin(a))
            v.append((0.92 * rr * math.cos(a), y + (0.35 * saw if part == "frill" else 0),
                      1.12 * rr * math.sin(a) - 0.095 - down - (0.034 * np.clip((t - 0.5) / 0.5, 0, 1) if part == "crown" else 0)))
            uv.append((i / na * cloth, k * 0.0035))
            if part == "crown" and t < 0.01:
                pin[len(v) - 1] = 0.75
            elif part == "crown" and t > 0.97:
                pin[len(v) - 1] = 0.6
            elif part == "crown" and math.sin(a) > 0.93:
                pin[len(v) - 1] = 0.12
    f = []
    worn = [(rng.uniform(16, 40), rng.uniform(0, na), rng.uniform(0.8, 2.2)) for _ in range(5)]
    for k in range(len(rows) - 1):
        for i in range(na):
            eyelet = k == 2 and i % 5 in (1, 2) or k == 3 and i % 5 == 1 or k == 0 and i % 5 == 4
            hole = any(((k - ck) / r) ** 2 + ((i - ci) / (r * 2.2)) ** 2 < rng.uniform(0.7, 1.2) for ck, ci, r in worn)
            if not eyelet and not hole:
                f.append((k * (na + 1) + i, k * (na + 1) + i + 1, (k + 1) * (na + 1) + i + 1, (k + 1) * (na + 1) + i))
    last = (len(rows) - 1) * (na + 1)  # the gathers are drawn shut at the nape
    v.append(tuple(np.mean(v[last:last + na + 1], 0)))
    uv.append((0.1, 0.2))
    pin[len(v) - 1] = 0.6
    f += [(last + i, last + (i + 1) % (na + 1), len(v) - 1) for i in range(na + 1)]
    parts = [(np.array(v), f, uv, None)]
    for end, long in ((0, rng.uniform(0.11, 0.15)), (na, rng.uniform(0.04, 0.07))):
        sv, sf, suv, row = pleated(0.0125, long, rng, 0, 0.0032)
        parts.append((sv + np.array(v[9 * (na + 1) + end]) + (0, 0.002, 0.004), sf, suv, row))
    me = fall(name, parts, mat, seed, 0.9, 45, pin)
    charm = me.vertices[5 * (na + 1) + int(na * 0.70)].co.copy() + Vector((0, -0.004, 0))
    top = max((q.co for q in me.vertices), key=lambda c: c.z - 3 * abs(c.x) - 2 * abs(c.y + 0.02)).copy()
    bm = bmesh.new()  # the thread it hangs by
    bm.from_mesh(me)
    for q in bm.verts:
        q.co.z -= drop
    top.z -= drop
    bm.faces.new([bm.verts.new(c) for c in (top + Vector((-0.0009, 0, -0.001)), top + Vector((0.0009, 0, -0.001)), (0.0009, 0, 0), (-0.0009, 0, 0))])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # the blue bead pinned on every newborn against the evil eye; it did not help
    charm.z -= drop
    at = charm + Vector((0, -0.004, -0.013))
    rings, turns = [(0.0, 3), (0.0017, 3), (0.0032, 2), (0.0049, 4), (0.0072, 4)], 28
    loops = [[bm.verts.new(at + Vector((q * math.cos(a), -0.0030 * math.sqrt(1 - (q / 0.0074) ** 2) * side, q * math.sin(a))))
              for a in (2 * math.pi * k / turns for k in range(turns))] for side in (1, -1) for q, _ in rings[1:]]
    for side in (0, 1):
        own = loops[side * 4:side * 4 + 4]
        bm.faces.new(own[0] if side else own[0][::-1]).material_index = rings[1][1]
        for k in range(3):
            for i in range(turns):
                q = (own[k][i], own[k][(i + 1) % turns], own[k + 1][(i + 1) % turns], own[k + 1][i])
                bm.faces.new(q if side else q[::-1]).material_index = rings[k + 2][1]
    for i in range(turns):
        bm.faces.new((loops[3][i], loops[3][(i + 1) % turns], loops[7][(i + 1) % turns], loops[7][i])).material_index = 4
    for a, b in (((-0.006, 0.002, 0.001), (0.006, 0, 0.003)), ((-0.006, 0, -0.001), (0.006, 0, -0.002)), ((0, 0, -0.001), (0, -0.004, -0.0065))):
        a, b = charm + Vector(a), charm + Vector(b)  # the pin, and the loop of thread
        wide_ = (b - a).normalized().cross(Vector((0, 1, 0))) * 0.00045
        face = bm.faces.new([bm.verts.new(c) for c in (a - wide_, b - wide_, b + wide_, a + wide_)])
        face.material_index = 1
    bm.to_mesh(me)
    for m in BEAD:
        me.materials.append(m)
    bm.free()
    for q in me.polygons:
        q.use_smooth = True
    return me


# ---------------------------------------------------------------- the tree

def tree():
    bpy.ops.import_scene.gltf(filepath=str(LIB / "models/island_tree_02/island_tree_02_2k.gltf"))
    ob = next(o for o in bpy.data.objects if o.type == "MESH" and "LOD0" in o.name)
    for o in [o for o in bpy.data.objects if o is not ob]:
        bpy.data.objects.remove(o)
    ob.parent = None
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    link(ob)
    me = ob.data
    me.transform(ob.matrix_world)
    ob.matrix_world = Matrix()
    leaf = next(k for k, m in enumerate(me.materials) if "leaves" in m.name)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == leaf], context="FACES")
    bm.to_mesh(me)
    bm.free()
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    foot = v[v[:, 2] < np.quantile(v[:, 2], 0.02)]
    crown = v[v[:, 2] > 0.6 * v[:, 2].max()].mean(0) - foot.mean(0)
    v -= (*foot.mean(0)[:2], foot[:, 2].min())
    a = -math.atan2(crown[1], crown[0])  # its lean points over the road
    v = v @ np.array(Matrix.Rotation(a, 3, "Z")).T * SCALE
    high = np.clip(v[:, 2] / v[:, 2].max(), 0, 1)
    v[:, 0] += 2.1 * high ** 1.7           # seventy years of weight have pulled it further over
    v[:, 2] -= 0.092 * np.clip(v[:, 0], 0, None) ** 2 * high
    me.vertices.foreach_set("co", v.ravel())
    me.update()
    ob.name = "DILEK_agac"
    for m in me.materials:  # dead, wet bark
        b = m and m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b and b.inputs["Base Color"].links:
            src = b.inputs["Base Color"].links[0].from_socket
            mul = m.node_tree.nodes.new("ShaderNodeMixRGB")
            mul.blend_type, mul.inputs[0].default_value, mul.inputs[2].default_value = "MULTIPLY", 1.0, (0.42, 0.42, 0.43, 1)
            m.node_tree.links.new(src, mul.inputs[1])
            m.node_tree.links.new(mul.outputs[0], b.inputs["Base Color"])
            b.inputs["Specular IOR Level"].default_value = 0.25
    print("DILEK agac", v.min(0).round(2), v.max(0).round(2), len(me.polygons), "yuz", flush=True)
    return ob, v


def limbs(ob, v, rnd, want):
    """Places on the branches where a hand could tie something: (point, axis, radius)."""
    me = ob.data
    part = next(k for k, m in enumerate(me.materials) if "branches" in m.name)
    ids = sorted({i for p in me.polygons if p.material_index == part for i in p.vertices})
    pts = v[ids]
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    out, tries = [], 0
    while len(out) < want and tries < 400000:
        tries += 1
        p = pts[rnd.randrange(len(pts))]
        # a hand reaches the low ones; over the road they hang thickest
        if not 2.1 < p[2] < 7.0 or rnd.random() > math.exp(-max(0.0, p[2] - 2.9) / 1.15) * (1.0 if p[0] > 0.4 else 0.35):
            continue
        near = np.array([pts[i] for _, i, _ in kd.find_range(p, 0.07)])
        if len(near) < 10:
            continue
        mid = near.mean(0)
        _, s, ax = np.linalg.svd(near - mid, full_matrices=False)
        if s[0] < 1.8 * s[1]:
            continue  # a fork
        off = (near - mid) - np.outer((near - mid) @ ax[0], ax[0])
        r = float(np.median(np.linalg.norm(off, axis=1)))
        if 0.004 < r < 0.045 and abs(ax[0][2]) < 0.8:
            out.append((Vector(mid), Vector(ax[0]), r))
    print("DILEK dal", len(out), "yer", tries, "deneme", flush=True)
    return out


def hang():
    col = bpy.data.collections.new("DILEK")
    bpy.context.scene.collection.children.link(col)
    ob, v = tree()
    rnd, rng = random.Random(SEED), np.random.default_rng(SEED)
    cotton = cloth_material("DILEK_bez", "fabric_clothes_cotton_plain_weave_white_xfeced0qx", "Fabric_Clothes_Cotton_Plain_Weave_White_xfeced0qx_4K", 0.35, 0.95)
    print_ = cloth_material("DILEK_basma", "patterned_fabric_uculeewfw", "Patterned_Fabric_uculeewfw_4K", 0.5, 0.92)
    satin = cloth_material("DILEK_kurdele", "fabric_clothes_cotton_plain_weave_white_xfeced0qx", "Fabric_Clothes_Cotton_Plain_Weave_White_xfeced0qx_4K", 0.12, 0.42, True)
    linen = cloth_material("DILEK_tulbent", "fabric_clothes_cotton_plain_weave_white_xfeced0qx", "Fabric_Clothes_Cotton_Plain_Weave_White_xfeced0qx_4K", 0.55, 1.0, worn=55.0, thin=0.5)
    hair = plain("DILEK_sac", (0.022, 0.015, 0.011), 0.45, 0.5)
    BEAD.extend(bead())
    kinds = {"caput": [], "kurdele": [], "orgu": [], "baslik": []}
    for k in range(18):
        w, long = rng.uniform(0.035, 0.24), rng.uniform(0.22, 0.55) if k % 3 else rng.uniform(0.8, 1.5)
        parts = [pleated(w, long, rng, -1), pleated(w * rng.uniform(0.8, 1), long * rng.uniform(0.3, 0.85), rng, 1)]
        kinds["caput"].append(fall(f"DILEK_caput_{k}", parts, print_ if k % 4 == 3 else cotton, SEED + k, rng.uniform(0.005, 0.06), 45))
    for k in range(4):
        long = rng.uniform(0.6, 1.25)
        parts = [pleated(0.022, long, rng, -1, 0.0055), pleated(0.022, long * rng.uniform(0.5, 0.95), rng, 1, 0.0055)]
        kinds["kurdele"].append(fall(f"DILEK_kurdele_{k}", parts, satin, SEED + 50 + k, 0.3))
    kinds["orgu"] = [braid(f"DILEK_orgu_{k}", hair, SEED + k, rng.uniform(0.38, 0.75)) for k in range(6)]
    kinds["baslik"] = [bonnet(f"DILEK_baslik_{k}", linen, SEED + k, rng.uniform(0.05, 0.45) if k else 1.35) for k in range(HUNG["baslik"])]
    knots = [knot(f"DILEK_dugum_{k}", cotton, SEED + k) for k in range(4)]
    for m in list(bpy.data.meshes):
        if m.users == 0 and m.name.endswith("_ham"):
            bpy.data.meshes.remove(m)

    spots = limbs(ob, v, rnd, 3 * sum(HUNG.values()))
    order = [k for k, n in HUNG.items() if k != "baslik" for _ in range(n)]
    rnd.shuffle(order)
    # the bonnets go where the visitor's eyes are: over the road, low, and apart
    low = sorted((s for s in spots if 1.4 < s[0].x < 5.5), key=lambda s: s[0].z)
    # the first hangs from a long thread in the middle of the road, level with a grown man's face
    chosen = [min(low, key=lambda s: (s[0] - Vector((ROAD_X, -1.0, 2.95))).length)]
    for s in low:
        if len(chosen) < HUNG["baslik"] and all((s[0] - q[0]).length > 0.9 for q in chosen):
            chosen.append(s)
    hero = chosen[0][0]
    rest = [s for s in spots if not any(s is q for q in chosen) and (s[0].xy - hero.xy).length > 0.42]  # it hangs alone
    # the plaits at the rim of the crown, where the pale fog stands behind them
    plaits = []
    for s in sorted(rest, key=lambda s: s[0].z + 0.35 * s[0].y):
        if len(plaits) < HUNG["orgu"] and all((s[0] - q[0]).length > 0.55 for q in plaits):
            plaits.append(s)
    rest = [s for s in rest if not any((s[0].xy - q[0].xy).length < 0.13 for q in plaits)]
    # people tie theirs beside someone else's: thick bunches, and bare branch between them
    rest = [s for s in rest if noise.noise(s[0] * 1.15) > -0.16]
    wood, air, shapes = BVHTree.FromPolygons(v.tolist(), [f.vertices[:] for f in ob.data.polygons]), [], {}

    def tied(kind, n, spot, tries):
        """A shape, a turn and a lean with which it falls free from this place; nothing when there is none."""
        at, _, r = spot
        for _ in range(tries):
            me = kinds[kind][n] if kind == "baslik" else rnd.choice(kinds[kind])
            turn = Matrix.Rotation(rnd.uniform(0, 6.283) if kind != "baslik" else rnd.gauss(0, 0.6) if n else 0.62 + rnd.gauss(0, 0.05), 4, "Z")  # the first looks at whoever comes
            # against the wind: every one of them is drawn towards whoever comes
            lean = Matrix.Rotation(-rnd.gauss(0.17, 0.10), 4, "X") @ Matrix.Rotation(rnd.gauss(0, 0.11), 4, "Y")
            size = rnd.uniform(0.8, 1.25) if kind != "baslik" else rnd.uniform(0.95, 1.1)
            place = Matrix.LocRotScale(at + Vector((0, 0, -r * 1.2)), (lean @ turn).to_euler(), Vector((size,) * 3))
            if me.name not in shapes:
                q = np.array([p.co[:] for p in me.vertices])
                shapes[me.name] = q, [f.vertices[:] for f in me.polygons], np.array([q[list(f.vertices)].mean(0) for f in me.polygons])
            q, faces, mid = shapes[me.name]
            m = np.array(place)
            q, mid = q @ m[:3, :3].T + m[:3, 3], mid @ m[:3, :3].T + m[:3, 3]
            free = np.linalg.norm(mid - np.array(at), axis=1) > 2.5 * r + 0.03  # at its knot it lies on the branch
            low, high, skin = q.min(0), q.max(0), BVHTree.FromPolygons(q.tolist(), faces)
            if any(free[i] for i, _ in skin.overlap(wood)):
                continue
            if not any(free[i] for lo, hi, other in air if (lo < high).all() and (hi > low).all() for i, _ in skin.overlap(other)):
                air.append((low, high, skin))
                return me, place
        return None

    plan, spare = [], iter(rest)
    for kind, spots, tries in (("baslik", chosen, 400), ("orgu", plaits, 120)):
        plan += [(kind, spot, got) for n, spot in enumerate(spots) if (got := tied(kind, n, spot, tries))]
    for kind in (k for k in order if k != "orgu"):
        for spot in spare:
            if got := tied(kind, 0, spot, 25):
                plan.append((kind, spot, got))
                break
    for n, (kind, (at, axis, r), (me, place)) in enumerate(plan):
        o = link(bpy.data.objects.new(f"DILEK_{kind}_{n:03d}", me))
        o.location, o.rotation_euler, o.scale = place.to_translation(), place.to_euler(), place.to_scale()
        if kind == "baslik":
            o.modifiers.new("kalinlik", "SOLIDIFY").thickness = 0.0004
        o["asili"], o["faz"] = kind, round(rnd.uniform(0, 6.283), 3)
        c = rnd.choice(OLD) if kind == "caput" else (0.115, 0.014, 0.012) if kind == "kurdele" else (0.82, 0.82, 0.79)
        o.color = (*(q * rnd.uniform(0.75, 1.1) for q in c), 1)
        k = link(bpy.data.objects.new(f"DILEK_dugum_{n:03d}", rnd.choice(knots)))
        z = axis if axis.z >= 0 else -axis
        x = z.cross(Vector((0, 0, -1))).normalized()
        y = z.cross(x)
        if y.z < 0:
            x, y = -x, -y
        k.matrix_world = Matrix.Translation(at) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Diagonal((r, r, max(r, 0.009), 1))
        k.color = o.color if kind != "orgu" else (0.115, 0.014, 0.012, 1)
    print("DILEK asili", {k: sum(p == k for p, *_ in plan) for k in HUNG}, flush=True)
    print("DILEK baslik", [tuple(round(c, 2) for c in s[0]) for s in chosen], flush=True)


def test(prefix):
    """Two plain looks at it by itself: under a moon, and close with a lantern."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.world = bpy.data.worlds.new("gece")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.035, 0.045, 0.06, 1)
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(plain("zemin", (0.02, 0.018, 0.015), 0.9))
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-58), 0, math.radians(25)))
    bpy.context.object.data.energy, bpy.context.object.data.color = 1.6, (0.6, 0.75, 1.0)
    bpy.ops.object.light_add(type="POINT", location=(2.2, -4.2, 1.7))
    bpy.context.object.data.energy, bpy.context.object.data.color = 330, (1.0, 0.76, 0.54)
    cam = bpy.data.objects.new("bak", bpy.data.cameras.new("bak"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    bon = min((o for o in bpy.data.objects if o.get("asili") == "baslik"), key=lambda o: o.name)
    for name, eye, to, lens in (("tam", (3.2, -11.0, 1.62), (2.6, 0, 3.7), 24), ("yakin", (3.0, -3.4, 1.62), tuple(bon.location + Vector((0, 0, -0.9))), 40)):
        cam.location = eye
        cam.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        sc.render.resolution_x, sc.render.resolution_y = 1536, 864
        sc.render.filepath = f"{prefix}_{name}.png"
        bpy.ops.render.render(write_still=True)


args = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
hang()
bpy.ops.wm.save_as_mainfile(filepath=args[0], copy=True)
if len(args) > 1:
    test(args[1])
