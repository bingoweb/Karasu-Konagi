"""kur.py -- <in.glb> <out.blend> <preview.png>: the empty swing as it hangs: the generated seat with its knots, its own rope carried on up to the limb of the hollow dead tree, there tied round it with the same knot turned over. Frame: the axis it swings about lies along x through the origin (the limb's middle between the two ropes), z up."""
import os
import bpy, bmesh, json, math, sys
import numpy as np
from mathutils import Matrix
src, out, pre = sys.argv[sys.argv.index("--") + 1:][:3]; S = os.environ["KARASU_CALISMA"] + "/"; N = S + "canli/public/n/"
K, RO = 0.85, 0.0098                                # the model's scale; how thick the rope is (its radius, m)
P1, P2, ZE, YERDEN, OTURAK = np.array([1.38, 0.72]), np.array([1.80, 0.55]), 4.3225, 4.255, 0.50  # the two places on the limb (tree's frame), its middle's height; how high the axis is over the ground under the swing, how high the seat
rng = np.random.default_rng(1986)
# --- the limb, cut where the ropes go round it
e = json.load(open(N + "esya.json", encoding="utf-8"))["olu_agac"]; d = e["duzeyler"][0]; ham = open(N + "e_olu_agac.bin", "rb").read()
p = np.frombuffer(ham, np.uint16, d["nokta"] * 6, d["yer"]).reshape(-1, 6)[:, :3] / 65535 * e["boy"] + e["kose"]; t = np.frombuffer(ham, np.uint16 if d["kisa"] else np.uint32, d["ucgen"] * 3, d["yer"] + d["nokta"] * 12).reshape(-1, 3)
dx = (P2 - P1) / np.linalg.norm(P2 - P1); m = (P1 + P2) / 2; q = np.stack([(p[:, :2] - m) @ dx, (p[:, :2] - m) @ [-dx[1], dx[0]], p[:, 2] - ZE], 1); yari = float(np.linalg.norm(P2 - P1) / 2)
def kesit(x):  # the limb's outline in the plane x = const: the crossings of its triangles' edges near the axis
    o = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        A, B = q[t[:, a]], q[t[:, b]]; k = (A[:, 0] - x) * (B[:, 0] - x) < 0; s = ((x - A[k, 0]) / (B[k, 0] - A[k, 0]))[:, None]; o.append((A[k] + (B[k] - A[k]) * s)[:, 1:])
    o = np.concatenate(o); return o[np.linalg.norm(o, axis=1) < 0.13]
def kabuk(P):  # convex hull, against the clock
    P = sorted(map(tuple, P)); h = []
    for yon in (P, P[::-1]):
        g = []
        for c in yon:
            while len(g) > 1 and (g[-1][0] - g[-2][0]) * (c[1] - g[-2][1]) - (g[-1][1] - g[-2][1]) * (c[0] - g[-2][0]) <= 0: g.pop()
            g.append(c)
        h += g[:-1]
    return np.array(h)
# --- the model: seat with knots and legs; one rope; one knot
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); sc = bpy.context.scene; o = next(o for o in sc.objects if o.type == "MESH"); o.data.transform(o.matrix_world.copy()); o.parent = None; o.matrix_world = Matrix.Identity(4)
for x in list(sc.objects):
    if x is not o: bpy.data.objects.remove(x)
def parca(ad, kos, oran):  # what lies between planes (point, normal pointing to what stays), thinned
    b = o.copy(); b.data = o.data.copy(); b.name = ad; sc.collection.objects.link(b); bm = bmesh.new(); bm.from_mesh(b.data)
    for co, no in kos: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_inner=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); gor = set(); sil = []
    for v in bm.verts:  # crumbs that float beside the rope
        if v in gor: continue
        y, k = [v], [v]; gor.add(v)
        while y:
            for ke in y.pop().link_edges:
                for z in ke.verts:
                    if z not in gor: gor.add(z); y.append(z); k.append(z)
        if len(k) < 900: sil += k
    print("SAL kirinti", ad, len(sil)); bmesh.ops.delete(bm, geom=sil, context="VERTS"); bm.to_mesh(b.data); bm.free()
    if oran < 1:
        g = b.modifiers.new("d", "DECIMATE"); g.ratio = oran; bpy.context.view_layer.update(); y = bpy.data.meshes.new_from_object(b.evaluated_get(bpy.context.evaluated_depsgraph_get())); b.modifiers.clear(); b.data = y
    co = np.zeros(3 * len(b.data.vertices), np.float32); b.data.vertices.foreach_get("co", co); print("SAL", ad, len(b.data.vertices), len(b.data.polygons)); return b, co.reshape(-1, 3).astype(float)
def yaz(b, co): b.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); b.data.update()
def orta(co, zler, yan):  # the rope's middle, height by height
    c = np.array([np.median(co[np.abs(co[:, 2] - z) < 0.012], 0)[:2] for z in zler]); c = np.array([c[max(i - 3, 0) : i + 4].mean(0) for i in range(len(c))]); return c
AY = -0.29
alt, altc = parca("alt", [((0, 0, AY), (0, 0, -1))], 0.6); H = {}
for yan in (-1, 1):
    ip, c = parca(f"ip{yan}", [((0, 0, AY - 0.004), (0, 0, 1)), ((0, 0, 0.42), (0, 0, -1)), ((0.12 * yan, 0, 0), (yan, 0, 0))], 0.22); zs = np.arange(AY, 0.421, 0.01); a = orta(c, zs, yan)
    h = np.stack([c[:, 0] - np.interp(c[:, 2], zs, a[:, 0]), c[:, 1] - np.interp(c[:, 2], zs, a[:, 1]), c[:, 2] - AY], 1) * K; r = np.linalg.norm(h[:, :2], axis=1); r2 = np.minimum(r, 0.0112 + np.maximum(r - 0.0112, 0) * 0.42); h[:, :2] *= (r2 / np.maximum(r, 1e-6))[:, None]  # the frayed fibres of the generated rope stand off like thorns: they are drawn in
    H[yan] = (ip, h, a[0])
dug, dc = parca("dugum", [((0, 0, -0.378), (0, 0, 1)), ((0, 0, AY), (0, 0, -1)), ((0.12, 0, 0), (1, 0, 0))], 0.35)
UZ = (0.42 - AY) * K; TEPE = -YERDEN + OTURAK; kay = np.array([0, 0, TEPE + 0.42 * K])  # the seat's top lies at -0.42 in the model
hep = []; yler = []
for yan in (-1, 1):
    x = yan * yari; L = kabuk(kesit(x)); r = L - L.mean(0); L = L.mean(0) + r * (1 + RO / np.linalg.norm(r, axis=1))[:, None]; ort = L.mean(0); R = float(np.linalg.norm(L - ort, axis=1).mean()); print("SAL dal", yan, "orta", ort.round(4), "yaricap ipin ortasina", round(R, 4), len(L))
    # the taut loop: from the knot straight to the limb, over it, and back
    D = R / math.sin(math.radians(46)); ky = float(ort[0]); kz = float(ort[1]) - D - 0.022; Q = kabuk(np.concatenate([L, [[ky - 0.022, kz + 0.022], [ky + 0.022, kz + 0.022]]])); i0 = int(np.argmin(np.linalg.norm(Q - [ky + 0.022, kz + 0.022], axis=1))); Q = np.roll(Q, -i0, 0)
    yler.append((x, ky, kz, Q))
# the seat hangs straight below its knots
ky = float(np.mean([y[1] for y in yler])); sl = K * np.mean([abs(H[1][2][0]), abs(H[-1][2][0])]); print("SAL dugumler", [(round(y[0], 3), round(y[1], 3), round(y[2], 3)) for y in yler], "alt dugum x", round(sl, 3))
altc2 = altc * K + kay; altc2[:, 1] += ky; yaz(alt, altc2); hep.append(alt)
def serit(yol, bas, ad0):  # the rope laid along a line (points n x 3), piece after piece of the photographed one, each turned about itself, every other one upside down
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(yol, axis=0), axis=1))]; T = np.gradient(yol, s, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; b = bas; n = 0; X0 = np.array([1.0, 0, 0])
    while b < s[-1]:
        ip, c, _ = H[int(rng.choice([-1, 1]))]; c = c.copy(); u = rng.uniform(0, 2 * math.pi)
        if n % 2: c = c * [1, -1, -1] + [0, 0, UZ]
        c[:, :2] = c[:, :2] @ [[math.cos(u), -math.sin(u)], [math.sin(u), math.cos(u)]]; z = c[:, 2] + b; tut = z <= s[-1] + 0.004
        g = ip.copy(); g.data = ip.data.copy(); g.name = f"{ad0}_{n}"; sc.collection.objects.link(g); w = np.clip(z, 0, s[-1]); C = np.stack([np.interp(w, s, yol[:, k]) for k in range(3)], 1); t_ = np.stack([np.interp(w, s, T[:, k]) for k in range(3)], 1); t_ /= np.linalg.norm(t_, axis=1)[:, None]
        e1 = X0 - (t_ @ X0)[:, None] * t_; e1 /= np.linalg.norm(e1, axis=1)[:, None]; e2 = np.cross(t_, e1); yaz(g, C + e1 * c[:, :1] + e2 * c[:, 1:2] + t_ * (z - w)[:, None])
        if not tut.all(): bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v, k in zip(bm.verts, tut) if not k], context="VERTS"); bm.to_mesh(g.data); bm.free()
        hep.append(g); b += UZ - 0.004; n += 1
for (x, y, kz, Q), yan in zip(yler, (-1, 1)):
    a = np.array([H[yan][2][0] * K, H[yan][2][1] * K + ky, AY * K + kay[2]]); u = np.array([x, y, kz - 0.036]); yol = a + (u - a) * np.linspace(0, 1, 60)[:, None]; serit(yol, 0, f"duz{yan}"); print("SAL ip", yan, "boy", round(float(np.linalg.norm(u - a)), 3), "egim derece", round(math.degrees(math.atan2(np.linalg.norm((u - a)[:2]), (u - a)[2])), 2))
    g = dug.copy(); g.data = dug.data.copy(); sc.collection.objects.link(g); c = (dc - [H[1][2][0], H[1][2][1], -0.338]) * K * [1, -1, -1] + [x, y, kz]; yaz(g, c); hep.append(g)
    y2 = np.concatenate([Q, Q[:0]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(y2, axis=0), axis=1))]; w = np.linspace(0, s[-1], 90); Y = np.stack([np.interp(w, s, y2[:, 0]), np.interp(w, s, y2[:, 1])], 1)
    for _ in range(3): Y[1:-1] = (Y[:-2] + 2 * Y[1:-1] + Y[2:]) / 4
    serit(np.c_[np.full(len(Y), x) + np.linspace(-0.006, 0.006, len(Y)), Y], 0, f"ilmek{yan}")
for x in [o, dug, H[1][0], H[-1][0]]: bpy.data.objects.remove(x)
for x in sc.objects: x.select_set(x in hep)
bpy.context.view_layer.objects.active = hep[0]; bpy.ops.object.join(); b = bpy.context.view_layer.objects.active; b.name = b.data.name = "salincak"; me = b.data
if "custom_normal" in me.attributes: me.attributes.remove(me.attributes["custom_normal"])
co = np.zeros(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); print("SAL hepsi", len(co), len(me.polygons), co.min(0).round(3), co.max(0).round(3), "malzeme", [x.name for x in me.materials])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out)
# a look: the whole, the seat, the knots at the limb with the limb itself
dal = bpy.data.meshes.new("dal"); kk = np.linalg.norm(q[:, 1:], axis=1) < 0.35; kk &= np.abs(q[:, 0]) < 0.8; T_ = t[kk[t].all(1)]; dal.from_pydata(q.tolist(), [], T_.tolist()); od = bpy.data.objects.new("dal", dal); sc.collection.objects.link(od)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.7
s = bpy.data.lights.new("g", "SUN"); s.energy = 2.5; so = bpy.data.objects.new("g", s); so.rotation_euler = (math.radians(55), 0, math.radians(40)); sc.collection.objects.link(so)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; c = bpy.data.objects.new("c", cam); sc.collection.objects.link(c); sc.camera = c; r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "Standard"
for i, (gen, z, a, w_, h_) in enumerate(((4.3, -2.05, 25, 420, 900), (0.75, -0.02, 20, 900, 900), (0.42, -0.02, 90, 900, 900), (0.8, TEPE + 0.12, 25, 900, 900))):
    cam.ortho_scale = gen; r.resolution_x, r.resolution_y = w_, h_; a = math.radians(a); c.location = (5 * math.sin(a), -5 * math.cos(a), z); c.rotation_euler = (math.pi / 2, 0, a); r.filepath = pre.replace(".png", f"_{i}.png"); bpy.ops.render.render(write_still=True)
print("SAL bitti")
