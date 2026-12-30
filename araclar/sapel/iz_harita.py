"""iz_harita.py: where the bearers stood while they set a coffin down: at each of the four ends of the poles two bare feet, both from one real scanned footprint (human_track_hatala), turned, one deeper than the other.
r = how deep (0-4 cm), g = how wet it is round it, b = mud pushed up at its rim."""
import json, math, os, sys, numpy as np
from scipy.ndimage import gaussian_filter as G, label, map_coordinates
from PIL import Image
S = sys.argv[1]; N, B = 1024, 3.6; L = np.zeros((2 * N, 4 * N, 4), np.uint8); L[..., 3] = 255; f = np.load(os.environ["KARASU_KAYNAK"] + "/models/human_track_hatala/iz.npy").astype(float); f -= np.median(f[:12]); R, C = f.shape
ke = np.clip(np.minimum.outer(np.minimum(np.arange(R), R - 1 - np.arange(R)), np.minimum(np.arange(C), C - 1 - np.arange(C))) / 12, 0, 1); f *= ke; T = json.load(open(S + "/canli/public/sapel/sapel.json"))["taslar"]; r = np.random.default_rng(8); PQ0 = np.array(json.load(open(S + '/canli/public/sapel/yol.json'))['yol'])[:, :2]; u0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PQ0, axis=0), axis=1))]; US = np.arange(0, u0[-1], 0.02); PQ = np.c_[np.interp(US, u0, PQ0[:, 0]), np.interp(US, u0, PQ0[:, 1])]; yy, xx = np.mgrid[0:N, 0:N]; X, Y = ((xx + .5) / N - .5) * B, ((yy + .5) / N - .5) * B
for i, k in enumerate([1, 2, 3, 4, 5, 6, 7, "havada"]):
    v = np.load(f"{S}/sapel/v/iz_{k}.npy")[1]; et, n = label(v > 0); q = [np.argwhere(et == e).mean(0) for e in range(1, n + 1) if (et == e).sum() > 900]; a = T[min(i, 6)]["aci"]; H = np.zeros((N, N))
    def bas(ox, oy, w, yan, agir):
        dx, dy = X - ox, Y - oy; fa, fb = (dx * math.cos(w) + dy * math.sin(w)) * 1000 + C / 2, (-dx * math.sin(w) + dy * math.cos(w)) * 1000 * yan + R / 2; return map_coordinates(f, [fb, fa], order=1, cval=0.0) * agir
    # two and two they came up the middle of the path, bare feet under a load; at the stone the steps end
    m = np.array(T[min(i, 6)]['yer'][:2]); g = PQ - m; ic = np.flatnonzero(np.abs(g).max(1) < 1.72)
    for kisi in (-1, 1):
        s, adim = r.uniform(0, 0.3), r.choice((-1, 1))
        while len(ic) and s < US[ic[-1]] - US[ic[0]] - (0.9 if k != 'havada' else 0):
            j = min(ic[0] + int(np.searchsorted(US[ic[0]:ic[-1]] - US[ic[0]], s)), len(PQ) - 2); t = PQ[j + 1] - PQ[j - 1]; t /= np.linalg.norm(t); u = np.array([-t[1], t[0]]); o = g[j] + u * (kisi * 0.21 + adim * 0.075 + r.normal(0, 0.02))
            if np.abs(o).max() < 1.6: H += bas(o[0], o[1], math.atan2(t[1], t[0]) + adim * r.uniform(0.03, 0.2), adim, r.uniform(1.7, 2.7))
            s += r.uniform(0.40, 0.50); adim = -adim
    for cy, cx in q:
        mx, my = (cx / 512 - .5) * B, (cy / 512 - .5) * B; ileri, agir = r.normal(0, 0.05), r.uniform(1.9, 2.8)
        for yan in (-1, 1):
            w = a - yan * 0.0 + yan * r.uniform(0.05, 0.2); ox, oy = mx - math.sin(a) * yan * 0.105 + math.cos(a) * yan * ileri, my + math.cos(a) * yan * 0.105 + math.sin(a) * yan * ileri; H += bas(ox, oy, w, yan, agir)
    d = np.clip(-H, 0, 0.04) / 0.04; ayak = np.clip(d / 0.25, 0, 1); y, x = i // 4 * N, i % 4 * N; L[y:y + N, x:x + N, :3] = np.round(np.stack([d, np.clip(G(ayak, 14) * 2.2 + G(ayak, 5) * 0.6, 0, 1), np.clip(H, 0, 0.02) / 0.02], -1) * 255); print(k, len(q), "ayak derin mm", round(float(d.max() * 40), 1))
L.tofile(S + "/canli/public/sapel/iz.bin"); Image.fromarray(L[150:950, 100:900, :3]).save(S + "/ky/iz_a.png")
