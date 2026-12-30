"""tahta.py -- <klasor>: the years cut into the boards' edges are a knife's nicks, not a comb: each cut keeps its own share of its depth."""
import bpy, sys, numpy as np, bmesh
k = sys.argv[sys.argv.index("--") + 1]; tut = []
for ad in ("tahta_a", "tahta_b"):
    o = bpy.data.objects[ad]; b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); gor = set(); say = 0
    for v0 in b.verts:
        if v0.index in gor: continue
        yig, L = [v0], []; gor.add(v0.index)
        while yig:
            v = yig.pop(); L.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in gor: gor.add(w.index); yig.append(w)
        p = np.array([v.co for v in L]); m = (p.max(0) + p.min(0)) / 2; q = p - p.mean(0); _, _, V = np.linalg.svd(q, full_matrices=False); z, x = V[0], V[1]
        if z[2] < 0: z = -z
        # the edges themselves tell which way the board stands: its outermost points down either side
        a, c = q @ z, q @ x; orta = (a > np.quantile(a, .05)) & (a < a.max() - 0.12)
        for sag in (1, -1):
            s = c * sag; kenar = orta & (s > np.quantile(s[orta], .5)); d = np.polyfit(a[kenar], s[kenar], 1)
            for _ in range(6): ust = kenar & (s > np.polyval(d, a) - 0.0005); d = np.polyfit(a[ust], s[ust], 1) if ust.sum() > 6 else d
            hat = np.polyval(d, a); ic = hat - s; W = hat.mean(); et = orta & (ic > 0.0055) & (ic < 0.042) & (s > 0.45 * W)
            js = np.flatnonzero(et)
            if len(js):  # no hand cuts forty alike: some went deep, some hardly caught, none sits just where the knife was meant to go
                js = js[np.argsort(a[js])]; dis = np.r_[0, np.cumsum(np.diff(a[js]) > 0.004)]; zar = np.random.default_rng(int(abs(m[0] * 97 + m[1] * 31) * 10) + (sag > 0)); n_ = dis.max() + 1; tut_ = np.clip(zar.lognormal(np.log(0.55), 0.32, n_), 0.28, 1.0); kay = zar.normal(0, 0.0012, n_)
                for j, d_ in zip(js, dis): L[j].co += type(L[j].co)(x * sag * float((ic[j] - 0.0045) * (1 - tut_[d_])) + z * float(kay[d_] * min(ic[j] / 0.02, 1))); say += 1
    b.to_mesh(o.data); b.free(); tut.append(o); print("TAHTA", ad, say)
bpy.data.libraries.write(k + "/tahta_uneven.blend", set(tut), compress=True)
