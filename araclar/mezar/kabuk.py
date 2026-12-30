"""kabuk.py -- <out.npz>, run in the built scene: of the house, the tower and the garden's wall only what can be seen from between the graves: the faces, what they are made of (world frame)."""
import bpy, json, re, sys, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
out = sys.argv[sys.argv.index("--") + 1]; t0 = time.time(); KOL = {}
for k in bpy.data.collections:
    for o in k.objects: KOL.setdefault(o.name, []).append(k.name)
ALMA = re.compile(r"^(D4|D5|D6|D7|ORMAN|AGAC|Z0|KIYI|GOL|SIS|YERALTI)|kutuphane|OLCU|KESIT"); dg = bpy.context.evaluated_depsgraph_get(); P, F, MT, AD, mats, adlar, n0 = [], [], [], [], [], [], 0
for o in bpy.data.objects:
    if o.type != "MESH" or not o.data.polygons or len(o.data.polygons) > 60000: continue
    c = KOL.get(o.name, [])
    if not c or any(ALMA.search(x) for x in c) or o.name.startswith(("CANLI", "CRIT", "KAM", "ISIK")): continue
    b = np.array([o.matrix_world @ Vector(v) for v in o.bound_box]); lo, hi = b.min(0), b.max(0)
    if hi[0] < -30 or lo[0] > 48 or hi[1] < -22 or lo[1] > 34 or lo[2] > 40 or hi[2] < 0.6 or hi[0] - lo[0] > 60: continue
    me = o.data; v = np.empty((len(me.vertices), 3)); me.vertices.foreach_get("co", v.ravel()); m = np.array(o.matrix_world); v = v @ m[:3, :3].T + m[:3, 3]; ad = me.materials[0].name if me.materials and me.materials[0] else "?"
    if not ad.startswith("kaba_") or ad in ("kaba_bosluk", "kaba_kefen", "kaba_kurdele", "kaba_olu"): continue
    if ad not in mats: mats.append(ad)
    adlar.append(o.name)
    for p in me.polygons: F.append([n0 + i for i in p.vertices]); MT.append(mats.index(ad)); AD.append(len(adlar) - 1)
    P.append(v); n0 += len(v)
P = np.concatenate(P); print("KABUK", len(adlar), "nesne", len(F), "yuz", mats, round(time.time() - t0), flush=True)
agac = BVHTree.FromPolygons(P.tolist(), F); G = json.loads(bpy.data.objects["MEZAR_40"]["mezarlar"]); goz = [Vector((x + dx, y + dy, 2.65)) for _, x, y, *_ in G[::3] + [G[-1]] for dx, dy in ((1.2, 1.2), (-1.2, -1.2), (2.5, -1.5))] + [Vector((x, 19.5, 2.65)) for x in range(-12, 36, 4)] + [Vector((36, y, 2.65)) for y in range(-12, 18, 4)] + [Vector((-8.4, 13.0, 2.6)), Vector((32.9, -2.6, 2.6))]
goz = [g for g in goz if agac.ray_cast(g, Vector((0, 0, 1)), 30)[0] is None or g.y > 12]; print("goz", len(goz)); tut = np.zeros(len(F), bool)
for g in goz:  # every direction half a degree apart; then each face's own corners and middle
    for a in np.arange(0, 360, 0.5):
        for e in np.arange(-15, 62, 0.75):
            d = Vector((np.cos(np.radians(e)) * np.cos(np.radians(a)), np.cos(np.radians(e)) * np.sin(np.radians(a)), np.sin(np.radians(e)))); r = agac.ray_cast(g, d, 60)
            if r[2] is not None: tut[r[2]] = True
sec = np.flatnonzero(tut); ut, ud = [], []
for i in sec: f = F[i]; ut += [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]; ud += [i] * (len(f) - 2)
ut = np.array(ut); un, inv = np.unique(ut, return_inverse=True); ud = np.array(ud)
np.savez(out, p=P[un].astype(np.float32), t=inv.reshape(-1, 3).astype(np.int32), yuz=ud.astype(np.int32), m=np.array(MT)[ud].astype(np.int16), ad=np.array(AD)[ud].astype(np.int32), mats=np.array(mats), adlar=np.array(adlar)); print("KABUK bitti", len(sec), "yuz", len(ut), "ucgen", round(time.time() - t0), flush=True)
import collections; C = collections.Counter(mats[MT[i]] for i in sec); print(C, flush=True); D = collections.Counter(re.sub(r"\d+", "#", adlar[AD[i]])[:22] for i in sec); print(D.most_common(90), flush=True)
