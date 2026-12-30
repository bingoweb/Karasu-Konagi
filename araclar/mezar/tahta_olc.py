"""tahta_olc.py -- <out.npz>: the forty boards one by one, as points in the shore's frame."""
import bpy, sys, json, numpy as np, bmesh
out = sys.argv[sys.argv.index("--") + 1]; Y = json.load(open(sys.argv[sys.argv.index("--") + 2])); L = []
for ad in ("tahta_a", "tahta_b"):
    o = bpy.data.objects[ad]; m = np.array(Y[ad][0]).reshape(3, 4); b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); gor = set()
    for v0 in b.verts:
        if v0.index in gor: continue
        yig, I = [v0], []; gor.add(v0.index)
        while yig:
            v = yig.pop(); I.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in gor: gor.add(w.index); yig.append(w)
        p = np.array([v.co for v in I]); L.append(p @ m[:, :3].T + m[:, 3])
np.savez(out, **{f"t{i:02d}": p for i, p in enumerate(L)}); print("OLC", len(L), [len(p) for p in L][:8], flush=True)
