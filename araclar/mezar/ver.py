"""ver.py -- <mezar_yeni.blend acik> <out folder>: the forty graves as they stand in Blender, taken out as plain numbers in the shore's frame: the ground round them, the coarse yard, every pit,
the clay with the print, the water, and where every small thing lies."""
import bpy, json, math, sys, time
import numpy as np
out = sys.argv[sys.argv.index("--") + 1]; t0 = time.time()
a = math.radians(-43.8); W = np.array([[math.cos(a), -math.sin(a), 0, -87.3], [math.sin(a), math.cos(a), 0, -100.0], [0, 0, 1, -5.62], [0, 0, 0, 1]]); I = np.linalg.inv(W)

def ag(o, uv=None, *nit):
    me = o.data; me.calc_loop_triangles(); n = len(me.vertices)
    p = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", p); p = p.reshape(-1, 3).astype(np.float64)
    m = I @ np.array(o.matrix_world); p = p @ m[:3, :3].T + m[:3, 3]
    q = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", q); q = q.reshape(-1, 3) @ m[:3, :3].T; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); k = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", k)
    d = {"p": p.astype(np.float32), "n": q.astype(np.float32), "t": t.reshape(-1, 3), "k": k.astype(np.uint8)}
    if uv:
        l = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[uv].data.foreach_get("uv", l); v = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", v)
        u = np.zeros((n, 2), np.float32); u[v] = l.reshape(-1, 2); d["uv"] = u; d["uvfark"] = np.abs(u[v] - l.reshape(-1, 2)).max()
    for ad in nit:
        x = np.empty(n, np.float32); me.attributes[ad].data.foreach_get("value", x); d[ad] = x
    return d

O = bpy.data.objects
if "yalniz_yer" not in sys.argv:
    np.savez(f"{out}/toprak.npz", **ag(O["MEZAR_toprak"], None, "camur", "taze", "tuz")); np.savez(f"{out}/seki.npz", **ag(O["SEKI_ust"], None, "camur", "taze", "tuz"))
    np.savez(f"{out}/orman.npz", **ag(O["ZEMIN_orman"]))
    for n in range(1, 41):
        d = ag(O[f"MEZAR_{n:02d}_cukur"], "kazi", "derin", "taze", "su_kenari"); np.savez(f"{out}/cukur_{n:02d}.npz", **d); r = O.get(f"MEZAR_{n:02d}_kilkok")
        if r: np.savez(f"{out}/kilkok_{n:02d}.npz", **ag(r))
        if n in (1, 20, 39, 40): print("CUKUR", n, len(d["p"]), "uv farki", round(float(d["uvfark"]), 4), d["p"].min(0).round(2), d["p"].max(0).round(2), flush=True)
    np.savez(f"{out}/taban.npz", **ag(O["MEZAR_40_taban"], "kazi", "iz", "su", "nemli")); np.savez(f"{out}/beden_suyu.npz", **ag(O["MEZAR_40_beden_suyu"]))
    np.savez(f"{out}/ip.npz", **ag(O["MEZAR_kirmizi_ip"], None, "islak"))
D = {"nesne": [], "kamera": {}, "su": []}; KOL = {}
for kol in bpy.data.collections:
    for o in kol.objects: KOL.setdefault(o.name, []).append(kol.name)
for o in O:
    if o.type == "CAMERA" and o.name.startswith("KAM_mezar"):
        m = I @ np.array(o.matrix_world); D["kamera"][o.name] = {"yer": m[:3, 3].round(4).tolist(), "bak": (-m[:3, 2]).round(5).tolist(), "mercek": o.data.lens}
    if o.type in ("MESH", "LIGHT", "EMPTY"):
        c = KOL.get(o.name, [])
        if any(x.startswith(("D6", "D4", "AGAC", "ORMAN")) and x != "ORMAN_kutuphane" for x in c) or o.name.startswith(("EV_kesme", "arka_", "agac_arka")):
            D["nesne"].append([o.name, o.data.name if o.data else "", (I @ np.array(o.matrix_world))[:3].round(5).ravel().tolist(), len(o.data.polygons) if o.type == "MESH" else 0, c])
for n in range(1, 41):
    o = O.get(f"MEZAR_{n:02d}_su")
    if o: m = I @ np.array(o.matrix_world); b = [v.co for v in o.data.vertices]; D["su"].append([n, *m[:3, 3].round(4).tolist(), math.atan2(m[1, 0], m[0, 0]), max(v.x for v in b), max(v.y for v in b)])
D["mezarlar"] = json.loads(O["MEZAR_40"]["mezarlar"])
json.dump(D, open(f"{out}/yer.json", "w")); print("VER", len(D["nesne"]), "nesne", round(time.time() - t0, 1), "s", D["kamera"], flush=True)
