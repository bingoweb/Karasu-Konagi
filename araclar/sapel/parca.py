"""parca.py -- <out.blend>, run in the built scene of the chapel path (yol4.blend): the resting stones, the coffin with its poles and lashings, the lid, the candles, the steps, the roots, each as one object to be baked;
beside it where each of them lies (parca.json), and which of a thing's many stand on which stone."""
import bpy, json, math, os, re, sys
from mathutils import Matrix, Vector
out = sys.argv[sys.argv.index("--") + 1]; a = math.radians(-43.8); O = bpy.data.objects
W = Matrix(((math.cos(a), -math.sin(a), 0, -87.3), (math.sin(a), math.cos(a), 0, -100.0), (0, 0, 1, -5.62), (0, 0, 0, 1))); I = W.inverted(); Y, sec, B = {}, set(), {}
satir = lambda m: [round(v, 5) for r in list(m)[:3] for v in r]
yok = 0
for i in bpy.data.images:
    if i.source == "FILE" and i.filepath and i.packed_file is None:
        p = os.path.normpath(bpy.path.abspath(i.filepath))
        if os.path.exists(p): i.filepath = p
        elif i.users: yok += 1; print("RESIM YOK", i.filepath[-110:], flush=True)
def tek(ad, o, yerler=None, orta=False):
    me = o.data
    if orta:  # its own frame lay at the house's middle: it gets one where it stands
        me = o.data.copy(); m = I @ o.matrix_world; me.transform(m); k = [v.co for v in me.vertices]; c = Vector((sum(v.x for v in k) / len(k), sum(v.y for v in k) / len(k), min(v.z for v in k))); me.transform(Matrix.Translation(-c)); Y[ad] = [satir(Matrix.Translation(c))]
    else: Y[ad] = [satir(I @ q.matrix_world) for q in (yerler or [o])]
    n = bpy.data.objects.new(ad, me); bpy.context.scene.collection.objects.link(n); sec.add(n); b = [v.co for v in me.vertices]; B[ad] = [[round(f(v[k] for v in b), 4) for k in range(3)] for f in (min, max)]; print("PARCA", ad, len(Y[ad]), len(me.polygons), [round(p - q, 3) for p, q in zip(B[ad][1], B[ad][0])], [m.name for m in me.materials if m], flush=True)
for ad, kim, hep in (("dtas_1", "SAPEL_tas_1", (1, 5)), ("dtas_2", "SAPEL_tas_2", (2, 6)), ("dtas_3", "SAPEL_tas_3", (3, 7))): tek(ad, O[kim], [O[f"SAPEL_tas_{k}"] for k in hep])
tek("dtas_4", O["SAPEL_tas_4"]); tek("dtas_5", O["SAPEL_tas_4b"])
for ad, son in (("tabut", ""), ("tabut_sirik", "_siriklar"), ("tabut_bag", "_bag")): tek(ad, O[f"SAPEL_tabut_3{son}"], [O[f"SAPEL_tabut_{k}{son}"] for k in range(1, 8)])
tek("tabut_kapak", O["SAPEL_kapak_1"], [O[f"SAPEL_kapak_{k}"] for k in range(1, 8)])
for k in range(1, 5): L = [o for o in O if o.type == "MESH" and o.data.name == f"mum_kutuk_{k}" and o.name.startswith("SAPEL_mum_")]; tek(f"mum_{k}", L[0], sorted(L, key=lambda o: o.name))
for k in range(1, 8): tek(f"mumlar_{k}", O[f"SAPEL_mumlar_{k}"])
for k in range(1, 5): tek(f"basamak_{k}", O[f"SAPEL_basamak_{k}"])
tek("yolkok", O["SAPEL_kokler"], orta=True)
for ad in ("SAPEL_yosun_1", "SAPEL_yosun_3", "SAPEL_tabut_3_akan", "SAPEL_tabut_3_leke", "SAPEL_iz_3", "SAPEL_dokuntu", "SAPEL_ip_3_1", "SAPEL_ipler_3"):
    o = O[ad]; m = o.data; print("BAK", ad, len(m.vertices), "uv", [u.name for u in m.uv_layers], [x.name for x in m.materials], flush=True)
print("PARCA resim yok", yok); bpy.data.libraries.write(out, sec, compress=True); json.dump({"yerler": Y, "kutu": B}, open(out.replace(".blend", ".json"), "w")); print("PARCA bitti", flush=True)
