"""uc_kes.py: from the bend at 49 m three bits of the wish tree hang on twigs thinner than a picture point and seem to float: a red-brown twig end, a thin braid, a row of twig tips. Their triangles are folded to nothing on every level. Works from the untouched copies; can be run again."""
import os
import json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
S = os.environ["KARASU_CALISMA"]; Y, O = S + "/canli/public/yol/", S + "/orman/dilek/once0226/"; E = json.load(open(Y + "esya.json")); K = json.load(open(Y + "yerler.json"))
goz = np.array([-2.301, 37.984, 3.517]); f = np.array([-1.126, 2.82, -0.221]); f /= np.linalg.norm(f); sag = np.cross(f, [0, 0, 1]); sag /= np.linalg.norm(sag); u = np.cross(sag, f)
KUTU = ((0.7125, 0.7275, 0.238, 0.365), (0.7445, 0.7515, 0.265, 0.345), (0.906, 0.952, 0.213, 0.263))
for ad in ("dilek_agac", "dilek_bez", "dilek_caput", "dilek_orgu"):
    d = E[ad]; ham = bytearray(open(f"{O}e_{ad}.bin", "rb").read()); M = np.array(K[ad][0][-12:], float).reshape(3, 4); s = []
    for L in d["duzeyler"]:
        q = np.frombuffer(ham, np.uint16, L["nokta"] * 6, L["yer"]).reshape(-1, 6); tip = np.uint16 if L.get("kisa") else np.uint32; bas = L["yer"] + L["nokta"] * 12; t = np.frombuffer(ham, tip, L["ucgen"] * 3, bas).reshape(-1, 3).copy()
        P = (q[:, :3] / 65535 * np.array(d["boy"]) + np.array(d["kose"])) @ M[:, :3].T + M[:, 3]; r = P - goz; D = r @ f; D1 = np.maximum(D, 0.1); x, y = 0.5 + (r @ sag) / D1 / 1.3846, 0.5 - (r @ u) / D1 / 0.577; ic = np.zeros(len(P), bool)
        for x0, x1, y0, y1 in KUTU: ic |= (D > 7) & (D < 16) & (x > x0) & (x < x1) & (y > y0) & (y < y1)
        _, w = np.unique(q[:, :3], axis=0, return_inverse=True); w = w.ravel()
        def parca(t): e = np.r_[t[:, :2], t[:, 1:]]; n = w.max() + 1; return connected_components(coo_matrix((np.ones(len(e)), (w[e[:, 0]], w[e[:, 1]])), (n, n)), directed=False)[1][w]
        k = parca(t)
        if ad == "dilek_agac":  # what hung on the twig that goes must go with it: of every part that breaks only the biggest piece stays
            sil = ic[t].all(1); y = parca(t[~sil]); kac = np.bincount(y[t[~sil][:, 0]], minlength=y.max() + 1)
            for b in np.unique(k[t[sil][:, 0]]):
                u_ = np.unique(y[t[(k[t[:, 0]] == b) & ~sil][:, 0]])
                if len(u_) > 1: sil |= np.isin(y[t[:, 0]], u_[u_ != u_[kac[u_].argmax()]])
            if sil.any():  # the scan's twigs are loose pieces that only lie against each other: of every heap that touched the twig that goes, only the biggest stays
                yakin = cKDTree(P[t[sil]].reshape(-1, 3)).query(P[t].mean(1))[0] < 0.9; T, sT, no = t[yakin], sil[yakin], np.flatnonzero(yakin); y = np.where(sT, 0, parca(t[~sil])[T[:, 0]] + 1); y[sT] = y.max() + 1 + parca(t[sil])[T[sT][:, 0]]; m = y.max() + 1
                h = np.linspace(0, 1, 9)[:, None, None]; N_ = np.concatenate([(P[T[:, a]] * (1 - h) + P[T[:, b]] * h).reshape(-1, 3) for a, b in ((0, 1), (1, 2), (2, 0))]); c = np.tile(np.tile(y, 9), 3)[cKDTree(N_).query_pairs(0.010 + 2 * L["hata"], output_type="ndarray")]; c = np.unique(c[c[:, 0] != c[:, 1]], axis=0)
                def kume(c): return connected_components(coo_matrix((np.ones(len(c)), (c[:, 0], c[:, 1])), (m, m)), directed=False)[1][y]
                gy = set(y[sT]); g0, g1 = kume(c), kume(c[~np.isin(c, list(gy)).any(1)]); bos = np.zeros(len(T), bool)
                for b in np.unique(g0[sT]):
                    o = (g0 == b) & ~sT; kac = np.bincount(g1[o]) if o.any() else np.zeros(1, int); bos |= o & (g1 != kac.argmax())
                sil[no[bos]] = True; print("   dayanagi kalmayan ucgen", int(bos.sum()))
        else:  # a rag or braid goes whole, or not at all
            pay = np.bincount(k, ic) / np.maximum(np.bincount(k), 1); sil = (pay > 0.55)[k][t].all(1)
        t[sil] = 0; ham[bas : bas + t.nbytes] = t.tobytes(); s.append(int(sil.sum()))
    open(f"{Y}e_{ad}.bin", "wb").write(ham); print(ad, "silinen ucgen", s)
