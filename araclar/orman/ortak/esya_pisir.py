"""Things for the browser: few triangles, their own unfolded skin, and on it what Blender's material makes of them (colour, dullness, relief, how much of the sky each spot sees).
blender -b --factory-startup -P esya_pisir.py -- <scene.blend> <out folder> <recipes.json> [name …]
A recipe: ad, nesne (the object to take), ucgen (triangles near by), doku (pixels), kok (metres of relief that the bake may reach over)"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

scene, out, recipes, *only = sys.argv[sys.argv.index("--") + 1:]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)


def take(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(scene) as (there, here):
        if name not in there.objects:
            raise SystemExit("ESYA yok: " + name)
        here.objects = [name]
    o = here.objects[0]
    sc = bpy.context.scene
    sc.collection.objects.link(o)
    o.hide_render = o.hide_viewport = False
    bpy.context.view_layer.update()
    if o.matrix_world.determinant() < 0:  # the other foot, a mirror picture of the scan: baked as the scan is
        o.matrix_world = o.matrix_world @ Matrix.Diagonal((-1, 1, 1, 1))
    sc.world = bpy.data.worlds.new("gok")
    return sc, o


def thin(sc, high, faces, weld=1e-5):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(high.evaluated_get(dg), depsgraph=dg)
    low = bpy.data.objects.new("ince", me)
    low.matrix_world = high.matrix_world.copy()
    sc.collection.objects.link(low)
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.materials.clear()
    if me.attributes.get("custom_normal"):
        me.attributes.remove(me.attributes["custom_normal"])
    bpy.context.view_layer.objects.active = low
    for x in sc.objects:
        x.select_set(x == low)
    w = low.modifiers.new("kaynak", "WELD")
    w.merge_threshold = weld
    bpy.ops.object.modifier_apply(modifier="kaynak")
    count = sum(len(p.vertices) - 2 for p in me.polygons)
    if count > faces:
        d = low.modifiers.new("ince", "DECIMATE")
        d.ratio, d.use_collapse_triangulate = faces / count, True
        bpy.ops.object.modifier_apply(modifier="ince")
    me = low.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    print("ESYA ince", count, "->", len(me.polygons), flush=True)
    return low


def thinned_before(sc, high, file):
    """The thin mesh lies in a file (ag_ince.py): it is only hung beside the whole one."""
    d = np.load(file)
    me = bpy.data.meshes.new("ince")
    me.from_pydata(d["co"].tolist(), [], d["t"].tolist())
    low = bpy.data.objects.new("ince", me)
    low.matrix_world = high.matrix_world.copy()
    sc.collection.objects.link(low)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    for x in sc.objects:
        x.select_set(x == low)
    bpy.context.view_layer.objects.active = low
    print("ESYA hazir ince", len(me.polygons), flush=True)
    return low


def tyres(sc, high, around=88, across=18):
    """Scanned tyres that hang together only in shreds: a clean ring is laid round each, its points where a ray to the middle of the rubber first meets it."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(high.evaluated_get(dg), depsgraph=dg)
    me.calc_loop_triangles()
    co, tri = np.zeros(3 * len(me.vertices), np.float64), np.zeros(3 * len(me.loop_triangles), np.int64)
    me.vertices.foreach_get("co", co)
    me.loop_triangles.foreach_get("vertices", tri)
    co, tri = co.reshape(-1, 3), tri.reshape(-1, 3)
    mid = (co.min(axis=0) + co.max(axis=0)) / 2
    V, F = [], []
    for sx in (-1, 1):
        for sy in (-1, 1):
            of = tri[((co[tri].mean(axis=1) - mid)[:, 0] * sx > 0) & ((co[tri].mean(axis=1) - mid)[:, 1] * sy > 0)]
            if len(of) < 500:
                continue
            tree = BVHTree.FromPolygons([Vector(q) for q in co], of.tolist())
            q = co[np.unique(of)]
            axis = np.linalg.svd(q - q.mean(axis=0), full_matrices=False)[2][2]
            axis *= np.sign(axis[0]) or 1.0
            e1 = np.cross(axis, (0.0, 0.0, 1.0))
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(axis, e1)
            a, b, c = q @ e1, q @ e2, q @ axis
            at = e1 * (a.min() + a.max()) / 2 + e2 * (b.min() + b.max()) / 2 + axis * (np.percentile(c, 1) + np.percentile(c, 99)) / 2
            r = np.hypot((q - at) @ e1, (q - at) @ e2)
            inner, outer, wide = np.percentile(r, 1), np.percentile(r, 99), np.ptp(np.percentile(c, (1, 99)))
            R, far = (inner + outer) / 2, np.full((around, across), np.nan)
            for i in range(around):
                out = np.cos(2 * np.pi * i / around) * e1 + np.sin(2 * np.pi * i / around) * e2
                for j in range(across):
                    w = 2 * np.pi * j / across
                    d = np.cos(w) * out + np.sin(w) * axis
                    way = min(0.5 * R, 0.16)
                    hit = tree.ray_cast(Vector(at + R * out + way * d), Vector(-d), way)
                    if hit[0] is not None:
                        far[i, j] = way - hit[3]
            lost = np.isnan(far)
            for _ in range(200):  # what no ray met takes the mean of its neighbours
                if not np.isnan(far).any():
                    break
                near = np.stack([np.roll(far, k, ax) for k, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))])
                far = np.where(np.isnan(far), np.nanmean(near, axis=0), far)
            print("ESYA lastik", [round(float(x), 3) for x in (*at, R, inner, outer, wide)], "bos", int(lost.sum()), "/", lost.size, flush=True)
            n = len(V)
            for i in range(around):
                out = np.cos(2 * np.pi * i / around) * e1 + np.sin(2 * np.pi * i / around) * e2
                for j in range(across):
                    w = 2 * np.pi * j / across
                    V.append(tuple(at + R * out + far[i, j] * (np.cos(w) * out + np.sin(w) * axis)))
            for i in range(around):
                for j in range(across):
                    p, u, k, m = n + i * across + j, n + i * across + (j + 1) % across, n + ((i + 1) % around) * across + (j + 1) % across, n + ((i + 1) % around) * across + j
                    F += [(p, u, k), (p, k, m)]
    low = bpy.data.objects.new("ince", bpy.data.meshes.new("ince"))
    low.data.from_pydata(V, [], F)
    low.matrix_world = high.matrix_world.copy()
    sc.collection.objects.link(low)
    bpy.context.view_layer.objects.active = low
    for x in sc.objects:
        x.select_set(x == low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    low.data.polygons.foreach_set("use_smooth", np.ones(len(low.data.polygons), bool))
    return low


def unfold(low, px, turns=0, larger=None, close=False):
    """turns: so often its form is smoothed while it is cut into pieces, so that wrinkles do not make a thousand crumbs of it; it lies unfolded as it was."""
    bpy.context.view_layer.objects.active = low
    low.data.uv_layers.new(name="pis")
    me = low.data
    was = np.zeros(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", was)
    if turns:
        e = np.zeros(2 * len(me.edges), np.int64)
        me.edges.foreach_get("vertices", e)
        a, b = e.reshape(-1, 2).T
        q, many = was.reshape(-1, 3).astype(np.float64), np.maximum(np.bincount(a, minlength=len(me.vertices)) + np.bincount(b, minlength=len(me.vertices)), 1)[:, None]
        for _ in range(turns):
            q = 0.5 * q + 0.5 * np.stack([np.bincount(a, q[b, k], len(q)) + np.bincount(b, q[a, k], len(q)) for k in range(3)], -1) / many
        if larger:  # by height: what is looked at from near gets more room on the skin, what lies under water less
            z, f = np.array(larger, float).T
            fine = np.linspace(q[:, 2].min(), q[:, 2].max(), 400)
            much = np.interp(fine, z, f)
            up = np.concatenate([[0], np.cumsum((much[1:] + much[:-1]) / 2 * np.diff(fine))])
            cell = np.clip(np.searchsorted(fine, q[:, 2]), 0, 399)  # it swells round its own middle at every height, it does not lean
            many_ = np.bincount(cell, minlength=400)
            mid = np.stack([np.interp(fine, fine[many_ > 0], (np.bincount(cell, q[:, k], 400)[many_ > 0] / many_[many_ > 0])) for k in (0, 1)], -1)
            mid = np.stack([np.convolve(np.pad(m, 12, "edge"), np.ones(25) / 25, "valid") for m in mid.T], -1)
            at = np.stack([np.interp(q[:, 2], fine, m) for m in mid.T], -1)
            q = np.column_stack([at + (q[:, :2] - at) * np.interp(q[:, 2], fine, much)[:, None], np.interp(q[:, 2], fine, up)])
        me.vertices.foreach_set("co", q.astype(np.float32).ravel())
        me.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.4, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=3.0 / px, shape_method="CONCAVE" if turns or close else "AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    if turns:
        low.data.vertices.foreach_set("co", was)
        low.data.update()


def bare_metal(high):
    """A metal has no colour of its own for a bake of colours: it is baked as if it were none, and which parts are metal goes into a picture of its own. Gives back what turns the materials to show that."""
    turns = []
    for m in {s.material for s in high.material_slots if s.material}:
        nt = m.node_tree
        for k in [k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"]:
            way = k.inputs["Metallic"]
            was = way.links[0].from_socket if way.links else float(way.default_value)
            for w in list(way.links):
                nt.links.remove(w)
            way.default_value = 0.0
            turns.append((nt, k, was))

    def show():
        for nt, k, was in turns:
            glow = nt.nodes.new("ShaderNodeEmission")
            if isinstance(was, float):
                glow.inputs[0].default_value = (was, was, was, 1)
            else:
                nt.links.new(was, glow.inputs[0])
            for w in list(k.outputs[0].links):
                nt.links.new(glow.outputs[0], w.to_socket)
    return show


def bake(sc, high, low, px, reach, folder, metal=False, bare=False):
    """bare: only its form (relief and sky); its colours come from elsewhere."""
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.use_denoising = "CPU", False
    m = bpy.data.materials.new("pis")
    m.use_nodes = True
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    m.node_tree.nodes.active = node
    low.data.materials.append(m)
    for x in sc.objects:
        x.select_set(x in (high, low))
    bpy.context.view_layer.objects.active = low
    b = sc.render.bake
    b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin, b.margin_type = True, reach, 3 * reach, 6, "EXTEND"
    b.use_pass_direct = b.use_pass_indirect = False
    b.use_pass_color, b.normal_space = True, "OBJECT"
    sc.world.light_settings.distance = 0.25
    show = bare_metal(high) if metal else None
    if bare:
        clay = bpy.data.materials.new("kil")
        clay.use_nodes = True
        for q in high.material_slots:
            q.material = clay
    for kind, name, samples, plain in (*(() if bare else (("DIFFUSE", "renk", 3, False), ("ROUGHNESS", "puruz", 1, True))), ("NORMAL", "bicim", 3, True), ("AO", "gok", 12 if bare else 8, True), *([("EMIT", "metal", 3, True)] if metal else [])):
        if kind == "EMIT":
            show()
        im = bpy.data.images.new(name, px, px, alpha=False, float_buffer=False)
        im.colorspace_settings.name = "Non-Color" if plain else "sRGB"
        node.image, sc.cycles.samples = im, samples
        t = time.time()
        bpy.ops.object.bake(type=kind)
        im.filepath_raw, im.file_format = str(folder / f"{name}.png"), "PNG"
        im.save()
        print("ESYA pişti", kind, f"{time.time() - t:.0f} s", flush=True)


def mesh_out(low, high, folder):
    me = low.data
    me.calc_loop_triangles()
    n = len(me.loops)
    co, uv, no = np.zeros(3 * len(me.vertices), np.float32), np.zeros(2 * n, np.float32), np.zeros(3 * len(me.vertices), np.float32)
    lv, tri = np.zeros(n, np.int32), np.zeros(3 * len(me.loop_triangles), np.int32)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", no)
    me.uv_layers["pis"].uv.foreach_get("vector", uv)
    me.loops.foreach_get("vertex_index", lv)
    me.loop_triangles.foreach_get("loops", tri)
    key = np.column_stack([lv, np.round(uv.reshape(-1, 2) * 65535).astype(np.int64)])
    one, back = np.unique(key, axis=0, return_inverse=True)
    v = one[:, 0].astype(int)
    out_ = {"nokta": co.reshape(-1, 3)[v].astype(np.float32), "dik": no.reshape(-1, 3)[v].astype(np.float32), "uv": (one[:, 1:] / 65535).astype(np.float32), "ucgen": back.ravel()[tri].astype(np.uint32)}
    for k, a in out_.items():
        a.tofile(folder / f"{k}.ham")
    (folder / "ham.json").write_text(json.dumps({"nokta": len(v), "ucgen": len(tri) // 3}), encoding="utf-8")


for r in json.loads(Path(recipes).read_text(encoding="utf-8")):
    if only and r["ad"] not in only:
        continue
    t = time.time()
    folder = out / r["ad"]
    folder.mkdir(exist_ok=True)
    sc, high = take(r["nesne"])
    bpy.context.view_layer.update()
    if r.get("once"):
        exec(compile((Path(recipes).parent / r["once"]).read_text(encoding="utf-8"), r["once"], "exec"), {"bpy": bpy, "o": high, "sc": sc})
    low = tyres(sc, high, *r.get("halka", (88, 18))) if r.get("tekerlek") else thinned_before(sc, high, Path(recipes).parent / r["ince"]) if r.get("ince") else thin(sc, high, r["ucgen"], r.get("kaynak", 1e-5))
    unfold(low, r["doku"], r.get("yumusat", 0), r.get("olcek"), r.get("sik", False))
    bake(sc, high, low, r["doku"], r.get("kok", 0.003), folder, r.get("metal", False), r.get("sade", False))
    mesh_out(low, high, folder)
    print("ESYA", r["ad"], f"{time.time() - t:.0f} s", flush=True)
