import bpy, sys, numpy as np
out = sys.argv[sys.argv.index("--") + 1]; D = {}
for k in list(range(1, 8)) + ["havada"]:
    ad = f"izler_{k}" if k != "havada" else "havada_iz"; me = bpy.data.objects[ad].data; me.calc_loop_triangles(); p = np.zeros(3 * len(me.vertices)); me.vertices.foreach_get("co", p); t = np.zeros(3 * len(me.loop_triangles), int); me.loop_triangles.foreach_get("vertices", t); D[f"p_{k}"], D[f"t_{k}"] = p.reshape(-1, 3), t.reshape(-1, 3)
np.savez(out, **D); print("IZ bitti")
