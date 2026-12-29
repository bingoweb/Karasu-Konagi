"""D2: the floor of the wood on both sides of the old road, run after dilek.py in the same namespace.

Dead fern to the knee, black leaf and broken wood, trees that fell and were left, their roots torn out of the soil.
Through the fern runs one furrow where something has crawled from the wood to the road: SURUNME_izi carries its
points, and the fern beside it leans away from it.
"""
import itertools
import json
import math
import random

import bmesh
import bpy
import mathutils.noise as mnoise
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

FLOOR_NEAR, FLOOR_FAR, FLOOR_END = 2.5, 42.0, 136.0
CRAWL_AT = 77.0  # where the furrow reaches the road


exec(compile((HERE / "egrelti.py").read_text(encoding="utf-8"), "egrelti", "exec"), globals())


def crawl_line(curve):
    """From deep in the wood on the left to the edge of the road, winding between the trunks."""
    c, d, _ = curve[min(round(CRAWL_AT / STEP), len(curve) - 1)]
    side = Vector((-d.y, d.x)).normalized()
    rnd, out = random.Random(f"{SEED}-surunme"), []
    for k in range(60):
        t = k / 59
        away = 1.9 + 21.0 * t
        sway = 1.5 * math.sin(t * 7.5 + 0.6) * t ** 0.6 + 0.5 * math.sin(t * 19)
        out.append(c + side * away + d.normalized() * (sway + 6.5 * t ** 1.5))
    return out


def lighter(me, want):
    """The same plant with fewer corners, for where the fog has already half taken it."""
    if len(me.polygons) <= want:
        return me
    far = bpy.data.meshes.get(f"{me.name}_taban_{want}")
    if far is None:
        tmp = bpy.data.objects.new("gecici_taban", me)
        bpy.context.scene.collection.objects.link(tmp)
        tmp.modifiers.new("seyrelt", "DECIMATE").ratio = want / len(me.polygons)
        far = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        far.name = f"{me.name}_taban_{want}"
        bpy.data.objects.remove(tmp)
    return far


def sink_under(crawl, curve):
    """The terrain has a point every metre: it steps aside under the furrow, whose own fine ground takes its place.
    soil() keeps reading the untouched copy, so nothing that stands here moves."""
    ob = bpy.data.objects["ZEMIN_orman"]
    mw = ob.matrix_world
    for a in ob.data.vertices:  # yol.py has cut it finer beside the road, so the copy cannot be walked point by point
        q = (mw @ a.co).xy
        if (q - crawl[20]).length > 20:
            continue
        gap, k = min(((q - c).length, k) for k, c in enumerate(crawl))
        if gap < 2.3 and k < 50 and min((c - q).length for c, _, _ in curve[::4]) > 1.9:
            a.co.z = soil(*q) - mw.translation.z - 0.45
    ob.data.update()


LEAF_SIZE, MUD_SIZE = 2.0, 1.3  # metres the scans cover


def relief(path, size_m):
    """A scan's own height, read at a point of the world: real leaves and real mud, not a pattern of ours."""
    import numpy as np
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, im.channels)[..., 0]
    bpy.data.images.remove(im)
    step = max(1, w // 1024)
    px = px[: h // step * step, : w // step * step].reshape(h // step, step, w // step, step).mean((1, 3))
    lo, hi = np.percentile(px, (2, 98))
    px = np.clip((px - lo) / max(hi - lo, 1e-6), 0, 1) - 0.5
    n = px.shape[0]
    return lambda x, y: float(px[int(y / size_m * n) % n, int(x / size_m * n) % n])


def furrow_material():
    """The forest's own floor, torn open to wet mud where the point attribute camur says so."""
    name = "SURUNME_toprak"
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    m = bpy.data.materials["gercek_orman_zemini"].copy()
    m.name = name
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    floor = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
    geo, size, mud = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeBsdfPrincipled")
    size.operation, size.inputs["Scale"].default_value = "SCALE", 1 / MUD_SIZE
    L(geo.outputs["Position"], size.inputs[0])
    def scan(stem, res, coord):
        maps = {}
        for k in ("diff", "rough", "nor_gl"):
            x = N("ShaderNodeTexImage")
            x.image = bpy.data.images.load(str(LIB / "materials" / f"{stem}_{k}_{res}.jpg"), check_existing=True)
            if k != "diff":
                x.image.colorspace_settings.name = "Non-Color"
            L(coord.outputs[0], x.inputs[0])
            maps[k] = x.outputs[0]
        return maps

    maps = scan("brown_mud_02/brown_mud_02", "2k", size)
    # rotted leaf at its real size: the terrain's own scan is stretched for the distance and combed like fur up close
    lsize, leaf, ltone, lnm = N("ShaderNodeVectorMath"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeMixRGB"), N("ShaderNodeNormalMap")
    lsize.operation, lsize.inputs["Scale"].default_value = "SCALE", 1 / LEAF_SIZE
    L(geo.outputs["Position"], lsize.inputs[0])
    lmaps = scan("decay_leaves/dry_decay_leaves", "4k", lsize)
    damp, dramp = N("ShaderNodeTexNoise"), N("ShaderNodeValToRGB")
    damp.inputs["Scale"].default_value, damp.inputs["Detail"].default_value = 1.7, 7.0
    L(geo.outputs["Position"], damp.inputs["Vector"])
    L(damp.outputs[0], dramp.inputs[0])
    dramp.color_ramp.elements[0].position, dramp.color_ramp.elements[0].color = 0.36, (0.070, 0.085, 0.095, 1)
    dramp.color_ramp.elements[1].position, dramp.color_ramp.elements[1].color = 0.66, (0.26, 0.33, 0.36, 1)
    ltone.blend_type, ltone.inputs[0].default_value = "MULTIPLY", 1.0
    L(lmaps["diff"], ltone.inputs[1])
    L(dramp.outputs[0], ltone.inputs[2])
    L(ltone.outputs[0], leaf.inputs["Base Color"])
    L(lmaps["rough"], leaf.inputs["Roughness"])
    leaf.inputs["Specular IOR Level"].default_value = 0.3
    L(lmaps["nor_gl"], lnm.inputs["Color"])
    L(lnm.outputs[0], leaf.inputs["Normal"])
    lattr, over = N("ShaderNodeAttribute"), N("ShaderNodeMixShader")
    lattr.attribute_name = "yaprak"
    L(lattr.outputs["Fac"], over.inputs[0])
    L(floor.outputs[0], over.inputs[1])
    L(leaf.outputs[0], over.inputs[2])
    tone = N("ShaderNodeMixRGB")
    tone.blend_type, tone.inputs[0].default_value, tone.inputs[2].default_value = "MULTIPLY", 1.0, (0.44, 0.39, 0.34, 1)
    L(maps["diff"], tone.inputs[1])
    L(tone.outputs[0], mud.inputs["Base Color"])
    wet = N("ShaderNodeMath")  # dug soil is wetter than the leaf over it, but it is not a mirror
    wet.operation, wet.inputs[1].default_value = "MULTIPLY", 0.80
    L(maps["rough"], wet.inputs[0])
    L(wet.outputs[0], mud.inputs["Roughness"])
    nm = N("ShaderNodeNormalMap")
    L(maps["nor_gl"], nm.inputs["Color"])
    L(nm.outputs[0], mud.inputs["Normal"])
    attr, noise, add, ramp, both = N("ShaderNodeAttribute"), N("ShaderNodeTexNoise"), N("ShaderNodeMath"), N("ShaderNodeValToRGB"), N("ShaderNodeMixShader")
    attr.attribute_name = "camur"
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 9.0, 8.0
    L(geo.outputs["Position"], noise.inputs["Vector"])
    L(attr.outputs["Fac"], add.inputs[0])
    L(noise.outputs[0], add.inputs[1])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.90, 1.04  # leaf stays in torn patches
    add.use_clamp = False
    half = N("ShaderNodeMath")
    half.operation, half.inputs[1].default_value = "MULTIPLY", 0.8
    L(add.outputs[0], half.inputs[0])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.66, 0.80
    L(half.outputs[0], ramp.inputs[0])
    L(ramp.outputs[0], both.inputs[0])
    L(over.outputs[0], both.inputs[1])
    L(mud.outputs[0], both.inputs[2])
    L(both.outputs[0], out.inputs[0])
    return m


def crawled_mud(crawl):
    """The ground round the furrow in fine mesh, level with the forest floor. A body has pulled itself to the road on
    its hands: a shallow trough, and beside it, left and right in turn, where each hand dug in and raked back."""
    name = "SURUNME_toprak"
    for o in [o for o in bpy.data.objects if o.name.startswith("SURUNME_") and o.type == "MESH"]:
        bpy.data.objects.remove(o)
    pts, along = [Vector(crawl[0])], [0.0]
    for a, b in zip(crawl, crawl[1:]):
        n = max(2, round((b - a).length / 0.016))
        for k in range(1, n + 1):
            pts.append(a.lerp(b, k / n))
            along.append(along[-1] + (b - a).length / n)
    us = [k * 0.0105 for k in range(121)]
    while us[-1] < 4.1:
        us.append(us[-1] + min(0.25, (us[-1] - us[-2]) * 1.17))
    us = [-u for u in reversed(us[1:])] + us
    rnd = random.Random(f"{SEED}-tirnak")
    grabs, s, left = [], 0.3, 1
    while s < along[-1] - 5:
        n = rnd.choice((3, 4, 4, 4, 5))
        fingers = [(c * rnd.uniform(0.024, 0.034) + rnd.gauss(0, 0.004), rnd.uniform(0.6, 1.15), rnd.uniform(0.022, 0.060), rnd.uniform(0.008, 0.0125))
                   for c in (k - (n - 1) / 2 for k in range(n))]  # across, length, depth, width of each
        grabs.append((s, left * rnd.uniform(0.36, 0.60), rnd.uniform(0.16, 0.42), rnd.gauss(0, 0.32), rnd.uniform(-0.5, 0.5), fingers))
        s, left = s + rnd.uniform(0.30, 0.78), -left if rnd.random() < 0.86 else left
    noise = lambda x, y, z: mnoise.noise(Vector((x, y, z)))
    leaves = relief(LIB / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", LEAF_SIZE)
    clods = relief(LIB / "materials/brown_mud_02/brown_mud_02_disp_2k.png", MUD_SIZE)
    v, wet, hands, litter = [], [], [], []
    for i, p in enumerate(pts):
        way = (pts[min(i + 12, len(pts) - 1)] - pts[max(i - 12, 0)]).normalized()
        side = Vector((-way.y, way.x))
        near = [g for g in grabs if -0.15 < along[i] - g[0] < 0.65]
        for g in near:
            if abs(along[i] - g[0] - g[2] * 0.4) < 0.009:
                hands.append((*(p + side * g[1]), g[1]))
        fade = min(1.0, max(0.0, (along[-1] - 4.5 - along[i]) / 4))
        wob, wide = 0.10 * noise(along[i] * 0.9, 0.3, 5), 0.24 + 0.05 * noise(along[i] * 1.3, 0.7, 6)
        for u in us:
            q = p + side * u
            w = abs(u - wob - 0.13 * noise(q.x * 2.6, q.y * 2.6, 11) - 0.05 * noise(q.x * 9, q.y * 9, 12))  # a ragged edge
            h = m = 0.0
            if w < 1.0:
                press = math.exp(-(w / wide) ** 4) * fade
                h -= press * (0.095 + 0.03 * noise(along[i] * 2.1, u * 3, 8))
                h += press * (0.014 * noise(u * 19, along[i] * 1.1, 4) + 0.012 * noise(u * 6, along[i] * 4, 9))
                h += 0.030 * fade * math.exp(-((w - wide - 0.07) / 0.05) ** 2) * max(0.0, 0.35 + 1.3 * noise(q.x * 5, q.y * 5, 1))  # pushed aside in clods
                m = press
                for s0, u0, reach, turn, bow, fingers in near:
                    x = along[i] - s0
                    if not -0.1 < x < reach * 1.35 or abs(u - u0) > 0.32:
                        continue
                    c0 = u0 + turn * x + bow * x * x
                    for off, long, deep, thin in fingers:
                        t = x / (reach * long)
                        if 0 <= t <= 1:  # it goes in at t=0, nearer the road, and is drawn back
                            c = c0 + off * (1.25 - 0.4 * t)
                            g = math.exp(-((u - c) / thin) ** 2)
                            cut = min(1.0, t * 7 + 0.3) * (1 - t) ** 0.55
                            h -= deep * cut * g
                            h += 0.25 * deep * cut * math.exp(-((abs(u - c) - 2.1 * thin) / thin) ** 2)
                            m = max(m, g * min(1, 2 * cut))
                    back = math.exp(-((u - c0) / 0.06) ** 2) * math.exp(-((x - reach * 1.03) / 0.05) ** 2)
                    h += back * 0.045 * (0.6 + noise(q.x * 30, q.y * 30, 2))  # what came back under the nails
                    heel = math.exp(-((u - c0) / 0.045) ** 2 - ((x - reach * 0.55) / 0.06) ** 2) * (0.5 + bow)
                    h -= 0.018 * heel
                    m = max(m, back, heel * 0.8)
            h += 0.020 * noise(q.x * 2.3, q.y * 2.3, 3) * min(1.0, (4.1 - abs(u)) / 1.0 if abs(u) < 4.1 else 0)
            cover = min(1.0, max(0.0, (2.5 + 0.5 * noise(q.x * 1.5, q.y * 1.5, 14) - abs(u)) / 0.7))
            if abs(u) < 2.6:
                k = min(1.0, m * 1.5)
                h += (1 - k) * cover * 0.026 * leaves(q.x, q.y) + k * 0.024 * clods(q.x, q.y) + 0.005 * k * noise(q.x * 40, q.y * 40, 4)
            litter.append(cover)
            v.append((q.x, q.y, soil(q.x, q.y) + 0.012 + h))
            wet.append(m)
    n = len(us)
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(pts) - 1) for j in range(n - 1)]
    old = bpy.data.meshes.get(name)
    if old:
        bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name)
    foot = Vector((*pts[len(pts) // 3], 0))  # an origin of its own: views leave out what stands far away
    me.from_pydata([(a - foot.x, b - foot.y, c) for a, b, c in v], [], f)
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.attributes.new("camur", "FLOAT", "POINT").data.foreach_set("value", wet)
    me.attributes.new("yaprak", "FLOAT", "POINT").data.foreach_set("value", litter)
    me.materials.append(furrow_material())
    ob = bpy.data.objects.new(name, me)
    ob.location = foot
    ob["eller"] = json.dumps([[round(c, 3) for c in h] for h in hands])
    print("TABAN toprak", len(v), "nokta,", len(grabs), "el", flush=True)
    return ob


def muddied(m):
    """The rag's own cloth after the ground has had it."""
    name = f"{m.name}_camurlu"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = m.copy()
    m.name = name
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    into = b.inputs["Base Color"]
    noise, ramp, mix = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeMixRGB")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 9.0, 7.0
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.40, 0.60
    ramp.color_ramp.elements[0].color = (0.52, 0.46, 0.38, 1)
    ramp.color_ramp.elements[1].color = (0.11, 0.078, 0.052, 1)
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", 1.0
    if into.links:
        nt.links.new(into.links[0].from_socket, mix.inputs[1])
    else:
        mix.inputs[1].default_value = into.default_value
    nt.links.new(noise.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], into)
    b.inputs["Roughness"].default_value = 0.6
    return m


def trodden(src, k):
    """A hanging rag as it lies when dragged and dropped: snaking, spread, in low folds, soaked into the leaf."""
    name = f"bez_yerde_{k}"
    old = bpy.data.meshes.get(name)
    if old:
        bpy.data.meshes.remove(old)
    me = src.copy()
    me.name = name
    top = max(v.co.z for v in me.vertices)
    tall = max(top - min(v.co.z for v in me.vertices), 1e-3)
    n, path = 80, [Vector((0, 0))]
    turns, phase = 1.1 + 0.35 * (k % 3), k * 1.9
    for i in range(n):  # the way the cloth snakes over the ground
        a = phase + 1.5 * math.sin(i / n * 6.283 * turns + phase)
        path.append(path[-1] + Vector((math.cos(a), math.sin(a))) * tall / n)
    for v in me.vertices:
        s = min(max((top - v.co.z) / tall, 0), 1) * (n - 1)
        i = int(s)
        way = (path[i + 1] - path[i]).normalized()
        at = path[i].lerp(path[i + 1], s - i) + Vector((-way.y, way.x)) * (v.co.x + 0.6 * v.co.y) * 1.5
        fold = 0.5 + 0.5 * mnoise.noise(Vector((at.x * 8, at.y * 8, k)))
        v.co = (at.x, at.y, 0.035 * fold + abs(v.co.y) * 0.1)
    for i, m in enumerate(me.materials):
        me.materials[i] = muddied(m)
    me.update()
    return me


def leaf_side(size):
    """The rotted leaf of the wood's floor on a mesh that has turned with it; size: metres of the mesh one scan covers."""
    m = bpy.data.materials.new("kok_yaprak")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    skin = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    uv, to, tone, bump = N("ShaderNodeUVMap"), N("ShaderNodeVectorMath"), N("ShaderNodeMixRGB"), N("ShaderNodeNormalMap")
    uv.uv_map = "yaprak"
    to.operation, to.inputs["Scale"].default_value = "SCALE", 1 / size
    L(uv.outputs[0], to.inputs[0])
    tone.blend_type, tone.inputs[0].default_value, tone.inputs[2].default_value = "MULTIPLY", 1.0, (0.20, 0.22, 0.21, 1)
    for k, into in (("diff", tone.inputs[1]), ("rough", skin.inputs["Roughness"]), ("nor_gl", bump.inputs["Color"])):
        x = N("ShaderNodeTexImage")
        x.image = bpy.data.images.load(str(LIB / f"materials/decay_leaves/dry_decay_leaves_{k}_4k.jpg"), check_existing=True)
        if k != "diff":
            x.image.colorspace_settings.name = "Non-Color"
        L(to.outputs[0], x.inputs[0])
        L(x.outputs[0], into)
    L(tone.outputs[0], skin.inputs["Base Color"])
    bump.uv_map = "yaprak"
    L(bump.outputs[0], skin.inputs["Normal"])
    skin.inputs["Specular IOR Level"].default_value = 0.3
    return m


def root_plate():
    """What a tree tears out of the soil when the wind throws it: wet earth and broken roots, a real scan. The scan is one thin skin; behind it comes the body
    of earth that hangs in the roots, thick round the trunk, thin at its broken rim, and on its far side the floor of the wood, turned up with it. Its z
    looks away from the trunk, its roots hang along -y, and the trunk grows out of its origin."""
    if old := bpy.data.meshes.get("KOK_tabagi"):  # of an earlier build
        bpy.data.meshes.remove(old)
    rnd = random.Random(f"{SEED}-kok")
    me = blend_objects("root_cluster_01")[0].data.copy()
    me.name, me.use_fake_user = "KOK_tabagi", True
    out, mid = sum((f.normal * f.area for f in me.polygons), Vector()).normalized(), sum((f.center * f.area for f in me.polygons), Vector()) / sum(f.area for f in me.polygons)
    side = Vector((0, 0, 1)).cross(out).normalized()
    me.transform(Matrix((side, out.cross(side), out)).to_4x4() @ Matrix.Translation(-mid))
    soil_ = me.materials[0].copy()
    me.materials.clear()
    for m in (soil_, leaf_side(3.4), fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd")[0].data.materials[0]):
        me.materials.append(m)
    nt = soil_.node_tree
    skin = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    black = nt.nodes.new("ShaderNodeHueSaturation")  # the scan is of red southern earth; this wood stands on black mould
    black.inputs["Saturation"].default_value, black.inputs["Value"].default_value = 0.55, 0.42
    nt.links.new(skin.inputs["Base Color"].links[0].from_socket, black.inputs["Color"])
    nt.links.new(black.outputs[0], skin.inputs["Base Color"])
    bm = bmesh.new()
    bm.from_mesh(me)
    own = bm.loops.layers.uv.active
    leaf = bm.loops.layers.uv.new("yaprak")
    # earth has broken off all round
    far = np.zeros(360)
    np.maximum.at(far, [int(math.degrees(math.atan2(p.co.y, p.co.x))) % 360 for p in bm.verts], [p.co.xy.length for p in bm.verts])

    def torn(p):
        a = math.atan2(p.y, p.x)
        at = Vector((math.cos(a), math.sin(a), 0.3))
        return p.xy.length > far[int(math.degrees(a)) % 360] * (0.93 + 0.17 * mnoise.noise(at * 1.9) + 0.09 * mnoise.noise(at * 6.0) + 0.05 * mnoise.noise(at * 19.0))

    bmesh.ops.delete(bm, geom=[f for f in bm.faces if torn(f.calc_center_median())], context="FACES")
    while True:
        cross = [p for p in bm.verts if sum(e.is_boundary for e in p.link_edges) > 2 or not p.link_faces]
        if not cross:
            break
        bmesh.ops.delete(bm, geom=cross, context="VERTS")
    todo, body = [min(bm.verts, key=lambda p: p.co.xy.length)], set()
    while todo:
        p = todo.pop()
        if p not in body:
            body.add(p)
            todo += [e.other_vert(p) for e in p.link_edges]
    bmesh.ops.delete(bm, geom=[p for p in bm.verts if p not in body], context="VERTS")
    after = {}
    for e in bm.edges:
        if e.is_boundary:
            after[e.link_loops[0].vert] = e.link_loops[0].link_loop_next.vert
    rim = []
    while after:
        a, ring = next(iter(after)), []
        while a in after:
            ring.append(a)
            a = after.pop(a)
        rim = max(rim, ring, key=len)
    # how high the skin runs, without its roots
    v = np.array([p.co for p in bm.verts])
    cell, lo = 0.15, v[:, :2].min(0) - 0.3
    n = np.zeros([round(q / cell) + 5 for q in np.ptp(v[:, :2], axis=0)])
    high, k = n.copy(), tuple(((v[:, :2] - lo) / cell).astype(int).T)
    np.add.at(n, k, 1)
    np.add.at(high, k, v[:, 2])
    for _ in range(6):
        n, high = (sum(np.roll(q, s, (0, 1)) for s in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) / 5 for q in (n, high))

    def level(x, y):
        i, j = ((np.array((x, y)) - lo) / cell).astype(int)
        return float(high[i, j] / max(n[i, j], 1e-9))

    edge = np.array([a.co[:2] for a in rim])
    calm = np.stack([np.convolve(np.concatenate([edge[-60:, k], edge[:, k], edge[:60, k]]), np.full(121, 1 / 121), "valid") for k in (0, 1)], 1)
    rows = [rim]
    for near, thick in ((0.97, 0.09), (0.90, 0.19), (0.78, 0.30), (0.60, 0.42), (0.36, 0.52), (0.14, 0.56)):
        rows.append([])
        for a, soft in zip(rim, calm, strict=True):  # the broken edge does not go on inwards as folds
            x, y = Vector(soft).lerp(a.co.xy, max(0.0, near * 8 - 7)) * near
            rough = 0.10 * mnoise.noise(Vector((x * 1.6, y * 1.6, 1.7))) + 0.05 * mnoise.noise(Vector((x * 5, y * 5, 2.9)))
            rows[-1].append(bm.verts.new((x, y, near ** 6 * a.co.z + (1 - near ** 6) * level(x, y) - thick + rough * min(1, thick * 5))))
    back = [bm.faces.new((a[i], a[i - 1], b[i - 1], b[i])) for a, b in itertools.pairwise(rows) for i in range(len(rim))]
    last = bm.verts.new((0, 0, level(0, 0) - 0.56))
    back += [bm.faces.new((rows[-1][i], rows[-1][i - 1], last)) for i in range(len(rim))]
    for f in back:
        f.smooth, f.material_index = True, 1
        for q in f.loops:
            q[leaf].uv = q.vert.co.xy
    # torn roots stand out of it
    sticks = [o.data for o in fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd")]
    for _ in range(34):
        c = rnd.choice(sticks).copy()
        c.uv_layers[0].name = own.name
        p = np.array([q.co for q in c.vertices])
        way = np.linalg.svd(p - p.mean(0), full_matrices=False)[2][0]
        long, at = float(np.ptp(p @ way)), rnd.choice(rim).co
        to = at.normalized() + Vector((rnd.gauss(0, 0.45), rnd.gauss(0, 0.45) - 0.2, rnd.uniform(-0.5, 0.45)))
        want = rnd.triangular(0.30, 1.25, 0.5)
        turn = Vector(way).rotation_difference(to.normalized()).to_matrix() @ Matrix.Rotation(rnd.uniform(0, 6.283), 3, Vector(way))
        c.transform(Matrix.LocRotScale(at * 0.93 + Vector((0, 0, -0.06)) + to.normalized() * want * rnd.uniform(0.05, 0.35), turn, Vector([want / long] * 3)) @ Matrix.Translation(-Vector(p.mean(0))))
        first = len(bm.faces)
        bm.from_mesh(c)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[first:]:
            f.material_index = 2
        bpy.data.meshes.remove(c)
    foot = Vector((-0.10, 0.45, level(-0.10, 0.45) - 0.25))  # where the roots come together
    bmesh.ops.translate(bm, verts=bm.verts, vec=-foot)
    bm.to_mesh(me)
    bm.free()
    print("TABAN kok tabagi", len(rim), "kenar", len(me.polygons), "yüz", flush=True)
    return me


def uproot(plate, tree, size, roll=0.0):
    """Stands the plate of roots on edge at the foot of a lying tree. They are one body; otur.py lets both come to rest together."""
    out = -tree.matrix_world.col[2].xyz.normalized()
    side = Vector((0, 0, 1)).cross(out).normalized()
    turn = Matrix((side, out.cross(side), out)).transposed() @ Matrix.Rotation(roll, 3, "Z")
    plate.matrix_world = Matrix.LocRotScale(tree.matrix_world.translation, turn, Vector((size, size, size)))
    plate["agaci"] = tree.name


def build_floor():
    col = bpy.data.collections.get("YOL_taban")
    if col is None:
        col = bpy.data.collections.new("YOL_taban")
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    for me in [m for m in bpy.data.meshes if m.name.startswith("egrelti_") and not m.users]:
        bpy.data.meshes.remove(me)
    curve = road_curve()
    crawl = crawl_line(curve)
    rnd = random.Random(f"{SEED}-taban")
    ferns = [[bracken(f"egrelti_{lod}_{k}", 40 + k, lod) for k in range(8)] for lod in range(3)]  # fern_02 is a broad-leaved house plant
    brush = [o for k in ("shrub_02", "shrub_03", "nettle_plant") for o in gltf_objects(k) if max(o.dimensions) > 0.5]
    sticks = fab_model("dead_branches_qjuwd", "Dead_Branches_qjuwd")
    bark = blend_objects("bark_debris_01")
    logs = blend_objects("dead_tree_trunk") + blend_objects("dead_tree_trunk_02")
    plate = root_plate()
    whole = fab_model("dead_tree_qletl", "Dead_Tree_qlEtl") + fab_model("dead_tree_rlthg", "Dead_Tree_rlthg")
    moss = [o for o in bpy.data.collections["ORMAN_kutuphane"].objects if o.name.startswith("yosun_")] or blend_objects("moss_01")
    for name, group in (("cali", brush), ("dal", sticks), ("govde", logs), ("agac", whole), ("yosun", moss)):
        print("TABAN", name, [(tuple(round(q, 2) for q in o.dimensions), len(o.data.polygons)) for o in group][:4], flush=True)
    made = {}

    def put(kind, me, x, y, size, turn, tilt=(0.0, 0.0), sink=0.03, base=None):
        ob = bpy.data.objects.new(f"taban_{kind}_{made.get(kind, 0):05d}", me)
        turned = Matrix.Rotation(tilt[0], 4, "X") @ Matrix.Rotation(tilt[1], 4, "Y") @ Matrix.Rotation(turn, 4, "Z")
        ob.matrix_world = Matrix.Translation((x, y, soil(x, y) - sink)) @ turned @ (base or Matrix()) @ Matrix.Scale(size, 4)
        ob.display_type = "BOUNDS"
        col.objects.link(ob)
        made[kind] = made.get(kind, 0) + 1
        return ob

    def road_gap(p):
        return min((c - p).length for c, _, _ in curve[::10])

    trunks = [Vector(o.location[:2]) for o in bpy.data.collections["ORMAN"].objects if road_gap(Vector(o.location[:2])) < FLOOR_FAR + 14]
    stand = KDTree(len(trunks))
    for k, t in enumerate(trunks):
        stand.insert((*t, 0), k)
    stand.balance()
    # ---- what has fallen: first, because the fern grows round it
    fallen = []

    def lie(kind, me, p, length, turn, size, axis):
        """Along the ground from p, clear of the road, of the furrow and of what stands; axis is the scan's own long axis. otur.py lets it come to rest."""
        q = p + Vector((math.cos(turn), math.sin(turn))) * length
        m = Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(-math.atan2(soil(*q) - soil(*p), length), 4, "Y") @ Matrix.Rotation(rnd.uniform(0, 6.283), 4, "X")
        if axis == "Z":
            m = m @ Matrix.Rotation(math.pi / 2, 4, "Y")
        ob = put(kind, me, p.x, p.y, 1, 0)
        ob.matrix_world = Matrix.Translation((*p, soil(*p))) @ m @ Matrix.Scale(size, 4)
        xs = [ob.matrix_world @ me.vertices[i].co for i in range(0, len(me.vertices), 97)]  # the scan's own middle is not always its foot
        if min((v.xy - b).length for v in xs for b in crawl) < 0.9 or min(road_gap(v.xy) for v in xs[::6]) < FLOOR_NEAR - 0.4 or min(stand.find((*v.xy, 0))[2] for v in xs) < 0.35:
            bpy.data.objects.remove(ob)
            made[kind] -= 1
            return None
        fallen.append((p, q))
        return ob

    tries = 0
    while len(fallen) < 34 and tries < 4000:
        tries += 1
        c, d, s = curve[rnd.randrange(len(curve))]
        if s > FLOOR_END:
            continue
        side, off = rnd.choice((-1, 1)), FLOOR_NEAR + 2.2 + 26 * rnd.random() ** 1.5
        p = c + Vector((-d.y, d.x)).normalized() * side * off
        turn = rnd.uniform(0, 6.283)
        big = rnd.random() < 0.42
        src = rnd.choice(whole if big else logs)
        size = rnd.uniform(1.15, 1.7) if big else rnd.uniform(1.5, 2.6)
        length = max(np.ptp(np.array([v.co for v in src.data.vertices]), axis=0)) * size
        q = p + Vector((math.cos(turn), math.sin(turn))) * length
        along = [p.lerp(q, k / 6) for k in range(7)]
        if min(road_gap(a) for a in along) < FLOOR_NEAR + 0.6 or any(stand.find((*a, 0))[2] < 0.7 for a in along):
            continue
        if any((a - b).length < 2.5 for f in fallen for b in (f[0], f[0].lerp(f[1], 0.5), f[1]) for a in along) or min((a - b).length for a in along for b in crawl) < 1.0:
            continue
        if (TREE_AT - 9 < s < TREE_AT + 9) and off < 12 or big and stand.find((*p, 0))[2] < 0.9 * size + 0.4:
            continue  # the wishing tree stands alone, and a plate of roots needs room
        ob = lie("agac" if big else "govde", src.data, p, length, turn, size, "Z" if big else "X")
        if not ob:
            continue
        if big:
            uproot(put("kok", plate, p.x, p.y, 1, 0), ob, 0.42 * size, rnd.gauss(0, 0.3))
        for a in along:
            for _ in range(3):
                put("yosun", rnd.choice(moss).data, a.x + rnd.gauss(0, 0.35), a.y + rnd.gauss(0, 0.35), rnd.uniform(0.9, 1.8), rnd.uniform(0, 6.283))

    # ---- the fern, in drifts; bare black leaf between them
    want = int(FLOOR_END * 2 * (FLOOR_FAR - FLOOR_NEAR) * 1.5)
    for _ in range(want):
        c, d, s = curve[rnd.randrange(min(len(curve), round(FLOOR_END / STEP)))]
        side, off = rnd.choice((-1, 1)), rnd.uniform(FLOOR_NEAR, FLOOR_FAR)
        p = c + Vector((-d.y, d.x)).normalized() * side * off
        drift = 0.5 + 0.8 * mnoise.noise(Vector((p.x * 0.13, p.y * 0.13, 8.4)))
        if rnd.random() > drift * (1.0 if off < 16 else 0.55) or road_gap(p) < FLOOR_NEAR:
            continue
        if (p - LAKE).length < LAKE_R + 2 or (TERRACE[0] - 1 < p.x < TERRACE[1] + 1 and TERRACE[2] - 1 < p.y < TERRACE[3] + 1) or on_path(p):
            continue
        gap, near = min(((p - b).length, k) for k, b in enumerate(crawl))
        if gap < 1.2 or (p - crawl[2]).length < 3.6:
            continue  # pressed into the ground by whatever went through here
        tilt = (rnd.gauss(0, 0.14), rnd.gauss(0, 0.14))
        if gap < 2.1:
            away = (p - crawl[near]).normalized() * (2.15 - gap) * 0.95
            tilt = (-away.y, away.x)
        low = 1.0 + 1.0 * max(0.0, drift - 0.35)
        if rnd.random() < 0.9 or gap < 4.5:  # no pale sapling between the visitor and the furrow
            kind, me = "egrelti", rnd.choice(ferns[2 if off < 6 or gap < 2.2 and off < 12 else 1 if off < 17 else 0])
        else:
            kind, me = "cali", rnd.choice(brush).data
            me = me if off < 11 else lighter(me, 1500 if off < 24 else 500)
        put(kind, me, p.x, p.y, low * rnd.uniform(0.6, 1.0) * (1.0 if kind == "egrelti" else 1.1), rnd.uniform(0, 6.283), tilt)
        if rnd.random() < 0.10 and off < 20:
            dead = rnd.choice(sticks + bark)
            put("dal", dead.data, p.x, p.y, rnd.uniform(0.8, 1.5), rnd.uniform(0, 6.283))
    for o in list(bpy.data.collections["YOL_otlar"].objects):  # the long grass at the roadside is broken there too
        if o.type == "MESH" and min((o.location.xy - b).length for b in crawl[:20]) < 0.6:
            bpy.data.objects.remove(o)
    sink_under(crawl, curve)
    furrow = crawled_mud(crawl)
    col.objects.link(furrow)
    laid = [[bracken(f"egrelti_ezik{lod}_{k}", 90 + k, lod, broken=True) for k in range(6)] for lod in (2, 1)]  # whole leaflets where the visitor bends down
    for k in range(240):  # snapped along both edges and thrown over the way it went, some of it under the body
        i = rnd.randrange(len(crawl) - 1)
        way = (crawl[i] - crawl[i + 1]).normalized()
        under = rnd.random() < 0.04
        u = rnd.uniform(-0.3, 0.3) if under else rnd.choice((-1, 1)) * rnd.uniform(0.62, 1.5)
        q = crawl[i].lerp(crawl[i + 1], rnd.random()) + Vector((-way.y, way.x)) * u
        turn = math.atan2(way.y, way.x) + rnd.gauss(0, 0.3) + (0 if under else 0.35 * (1 if u > 0 else -1))
        put("ezik", rnd.choice(laid[0 if i < 16 else 1]), q.x, q.y, rnd.uniform(0.35, 0.95), turn, (rnd.gauss(0, 0.13), rnd.gauss(0, 0.13)), 0.055 if under else -0.004,
            Matrix.Diagonal((1.0, 1.0, 0.22 if under else 0.5 + 0.5 * rnd.random(), 1.0)))
    # rags that were tied on the wishing tree: whatever the knots were to hold has dragged them here
    rags = sorted((o for o in bpy.data.objects if o.type == "MESH" and o.get("asili") == "caput"), key=lambda o: o.name)
    for k, i in enumerate((13, 16, 22, 25, 31, 40)):
        if rags:
            b = crawl[i] + Vector((rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)))
            put("bez", trodden(rags[(k * 37) % len(rags)].data, k), b.x, b.y, 1.15, rnd.uniform(0, 6.283), (0, 0), 0.085)  # half pressed into the mud
    for k in range(150):  # bark and twigs turned up with the soil
        i = rnd.randrange(50)
        u = rnd.gauss(0, 0.55)
        way = (crawl[i + 1] - crawl[i]).normalized()
        q = crawl[i].lerp(crawl[i + 1], rnd.random()) + Vector((-way.y, way.x)) * u
        put("dokuntu", rnd.choice(bark + sticks).data, q.x, q.y, rnd.uniform(0.25, 0.7), rnd.uniform(0, 6.283), (rnd.gauss(0, 0.2), rnd.gauss(0, 0.2)), 0.06 if abs(u) < 0.25 else 0.0)
    mark = bpy.data.objects.new("SURUNME_izi", None)
    mark["yol"] = json.dumps([[round(q.x, 2), round(q.y, 2)] for q in crawl])
    col.objects.link(mark)
    print("TABAN", made, flush=True)

    c, d, _ = curve[round((CRAWL_AT - 4.5) / STEP)]
    d = d.normalized()
    left = Vector((-d.y, d.x))
    eye, to = c - left * 0.4, c + d * 6.0 + left * 7.0
    view("KAM_taban", (*eye, soil(*eye) + 1.62), (*to, soil(*to) + 1.9), 24)
    eye, to = crawl[2], crawl[20]  # standing in the furrow, looking back along it into the wood
    view("KAM_taban_fener", (*eye, soil(*eye) + 1.72), (*to, soil(*to) + 0.75), 24, 4.5, 4.0)
    way = (crawl[12] - crawl[11]).normalized()  # he has put the lantern down beside the furrow, four metres on, so that it rakes the mud towards him
    bpy.data.objects["KAM_taban_fener"]["konan"] = json.dumps([*(crawl[12] - Vector((-way.y, way.x)) * 0.95)])
    hands = [Vector(h) for h in json.loads(furrow["eller"])]  # bent down over it: where one hand dug in
    to = min(hands, key=lambda h: (h.xy - crawl[8]).length)
    i = min(range(len(crawl) - 1), key=lambda k: (crawl[k] - to.xy).length)
    way = (crawl[i + 1] - crawl[i]).normalized()
    inward = Vector((way.y, -way.x)) * (1 if to.z > 0 else -1)
    eye, look, lamp = to.xy - way * 0.85 + inward * 0.22, to.xy + inward * 0.12 + way * 0.10, to.xy + way * 0.74 - inward * 0.30
    view("KAM_iz_fener", (*eye, soil(*eye) + 0.85), (*look, soil(*look)), 26, 1.2, 8.0)
    bpy.data.objects["KAM_iz_fener"]["konan"] = json.dumps([*lamp])
