"""parca.py -- <out.blend>, run in the built scene: the forty boards (in two lots: those far back, the last eight), the spade, the lantern's cord, the clods and roots, the coping stones, each as one object to be baked;
beside it where each of them lies (parca.json)."""
import bpy, json, math, re, sys
import numpy as np
from mathutils import Matrix, Vector
out = sys.argv[sys.argv.index("--") + 1]; out = out if out.endswith(".blend") else out.rsplit("/", 1)[0] + "/parca.blend"; a = math.radians(-43.8)
W = Matrix(((math.cos(a), -math.sin(a), 0, -87.3), (math.sin(a), math.cos(a), 0, -100.0), (0, 0, 1, -5.62), (0, 0, 0, 1))); I = W.inverted(); O = bpy.data.objects; Y, sec = {}, set()
satir = lambda m: [round(v, 5) for r in list(m)[:3] for v in r]
def birlestir(ad, adlar):
    import bmesh
    b = bmesh.new(); orta = (I @ O[adlar[0]].matrix_world).translation.copy(); mats = []
    uv = b.loops.layers.uv.new("tahta")
    for k in adlar:
        o = O[k]; me = o.data.copy(); me.transform(Matrix.Translation(-orta) @ I @ o.matrix_world); b.from_mesh(me)
        for m in me.materials:
            if m not in mats: mats.append(m)
    me = bpy.data.meshes.new(ad); b.to_mesh(me); [me.materials.append(m) for m in mats]; o = bpy.data.objects.new(ad, me); bpy.context.scene.collection.objects.link(o); sec.add(o); Y[ad] = [satir(Matrix.Translation(orta))]
birlestir("tahta_a", [f"MEZAR_{n:02d}_tahta" for n in range(1, 33)]); birlestir("tahta_b", [f"MEZAR_{n:02d}_tahta" for n in range(33, 41)])
def tek(ad, o):
    n = bpy.data.objects.new(ad, o.data); bpy.context.scene.collection.objects.link(n); sec.add(n); Y[ad] = [satir(I @ o.matrix_world)]
tek("kurek", O["MEZAR_kurek"]); tek("fener_ipi", O["MEZAR_fener_ipi"])
# the twist of many: one shape, many places
AG = {}
for o in O:
    if o.type == "MESH" and re.match(r"MEZAR_(kesek|\d+_kirinti|kok)_|DUVAR_(harpusta|dokuk)_", o.name): AG.setdefault(o.data.name, []).append(o)
for ag, L in sorted(AG.items()):
    kume = "kesek" if "kesek" in ag else "tas" if "HARPUSTA" in ag else "kok"; ad = f"{kume}_{sum(1 for k in Y if k.startswith(kume + '_'))}"; tek(ad, L[0]); Y[ad] = [satir(I @ o.matrix_world) for o in L]; print("PARCA", ad, ag, len(L), len(L[0].data.polygons), flush=True)
print("PARCA boyutlar", {o.name: [round(v, 2) for v in o.dimensions] for o in sec}, flush=True)
bpy.data.libraries.write(out, sec, compress=True); json.dump(Y, open(out.replace(".blend", ".json"), "w")); print("PARCA bitti", flush=True)
