"""parca2.py -- <out.blend>, run in the built scene (yol4.blend): the ropes at each stone, all of one stone's as one object in that stone's frame; the bearers' fresh footprints beside each; the coffin that hangs in mid-path with its ropes."""
import bpy, bmesh, json, math, re, sys
from mathutils import Matrix
out = sys.argv[sys.argv.index("--") + 1]; a = math.radians(-43.8); O = bpy.data.objects
W = Matrix(((math.cos(a), -math.sin(a), 0, -87.3), (math.sin(a), math.cos(a), 0, -100.0), (0, 0, 1, -5.62), (0, 0, 0, 1))); I = W.inverted(); Y, sec, B = {}, set(), {}
satir = lambda m: [round(v, 5) for r in list(m)[:3] for v in r]
def birlik(ad, L, orta):
    b = bmesh.new(); mats = []
    for o in L:
        me = o.data.copy(); me.transform(orta.inverted() @ I @ o.matrix_world); kay = len(mats)
        for m in me.materials: mats.append(m)
        for p in me.polygons: p.material_index += kay
        b.from_mesh(me)
    me = bpy.data.meshes.new(ad); b.to_mesh(me); [me.materials.append(m) for m in mats]; n = bpy.data.objects.new(ad, me); bpy.context.scene.collection.objects.link(n); sec.add(n); Y[ad] = [satir(orta)]
    k = [v.co for v in me.vertices]; B[ad] = [[round(f(v[i] for v in k), 4) for i in range(3)] for f in (min, max)]; print("PARCA", ad, len(L), len(me.polygons), [round(p - q, 2) for p, q in zip(B[ad][1], B[ad][0])], flush=True)
for k in range(1, 8):
    T = Matrix.Translation((I @ O[f"SAPEL_tas_{k}"].matrix_world).translation); L = [o for o in O if o.type == "MESH" and (re.match(rf"SAPEL_ip_{k}_\d+$", o.name) or o.name == f"SAPEL_ipler_{k}")]
    if L: birlik(f"ipler_{k}", sorted(L, key=lambda o: o.name), T)
    if f"SAPEL_iz_{k}" in O: birlik(f"izler_{k}", [O[f"SAPEL_iz_{k}"]], T)
h = O["SAPEL_havada_tabut"]; T = Matrix.Translation((I @ h.matrix_world).translation)
for ad, kim in (("havada", r"SAPEL_havada_(tabut|kapak|siriklar|bag)$"), ("havada_ip", r"SAPEL_havada_ip_\d$"), ("havada_iz", r"SAPEL_havada_iz$")): birlik(ad, [o for o in O if o.type == "MESH" and re.match(kim, o.name)], T)
bpy.data.libraries.write(out, sec, compress=True); json.dump({"yerler": Y, "kutu": B}, open(out.replace(".blend", ".json"), "w")); print("PARCA bitti")
