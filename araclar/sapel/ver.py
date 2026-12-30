"""ver.py -- <out folder>, run in the built scene of the chapel path (yol4.blend): the trodden path, the wood's floor beside it, and where every thing lies, as plain numbers in the shore's frame."""
import bpy, json, math, re, sys, time, collections
import numpy as np
out = sys.argv[sys.argv.index("--") + 1]; t0 = time.time()
a = math.radians(-43.8); W = np.array([[math.cos(a), -math.sin(a), 0, -87.3], [math.sin(a), math.cos(a), 0, -100.0], [0, 0, 1, -5.62], [0, 0, 0, 1]]); I = np.linalg.inv(W); O = bpy.data.objects
def ag(o, *nit):
    me = o.data; me.calc_loop_triangles(); n = len(me.vertices); p = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", p); m = I @ np.array(o.matrix_world); p = p.reshape(-1, 3).astype(np.float64) @ m[:3, :3].T + m[:3, 3]
    q = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", q); q = q.reshape(-1, 3) @ m[:3, :3].T; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); d = {"p": p.astype(np.float32), "n": q.astype(np.float32), "t": t.reshape(-1, 3)}
    for ad in nit: x = np.empty(n, np.float32); me.attributes[ad].data.foreach_get("value", x); d[ad] = x
    return d
for ad, dosya, nit in (("SAPEL_toprak", "toprak", ("camur", "islak", "kesit")), ("ZEMIN_orman", "orman", ()), ("SEKI_ust", "seki", ())):
    o = O.get(ad)
    if o is None: print("YOK", ad); continue
    d = ag(o, *nit); np.savez(f"{out}/{dosya}.npz", **d); print("AG", ad, len(d["p"]), len(d["t"]), d["p"].min(0).round(2), d["p"].max(0).round(2), flush=True)
s = O["SAPEL_YOLU"]; D = {"nesne": [], "kamera": {}, "yolu": {k: s[k].to_list() if hasattr(s[k], "to_list") else s[k] for k in s.keys() if not k.startswith("_")}}
for o in O:
    m = I @ np.array(o.matrix_world)
    if o.type == "CAMERA": D["kamera"][o.name] = {"yer": m[:3, 3].round(4).tolist(), "bak": (-m[:3, 2]).round(5).tolist(), "mercek": o.data.lens}
    elif o.type in ("MESH", "LIGHT"): D["nesne"].append([o.name, o.data.name, m[:3].round(5).ravel().tolist(), len(o.data.polygons) if o.type == "MESH" else 0, [x.name for x in o.data.materials if x] if o.type == "MESH" else []])
json.dump(D, open(f"{out}/yer.json", "w"))
G = collections.OrderedDict()
for n, d, m, k, mt in D["nesne"]: g = G.setdefault(re.sub(r"[\d.]+", "#", n), [0, 0, set(), mt[:2]]); g[0] += 1; g[1] += k; g[2].add(d)
for k, (n, u, d, mt) in G.items():
    if not k.startswith("SAPEL"): print("TUR", k, n, u, "farkli ag", len(d), mt)
print("YOLU", str(D["yolu"])[:700]); print("KAM", json.dumps(D["kamera"])); print("VER", round(time.time() - t0, 1), "s")
