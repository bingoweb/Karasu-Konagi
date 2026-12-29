"""yakin_yap.py -- : the one who stands close. Her body is the bound one's, so that shoulders, blades and arms show through the cloth, its tent drawn in round the neck; the wrapped head comes up out of the rope: its cloth is let out until it fills it, and drawn two centimetres longer, for that is where it will be wrung."""
import os
import bpy, bmesh, numpy as np
O = os.environ["KARASU_CALISMA"] + "/orman/olu5/"; M = np.array([0.009, -0.074]); KES, DIP, IPI = 1.525, 1.505, 1.51 + 0.012
def al(me):
    co = np.zeros(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co); return co.reshape(-1, 3).astype(float)
def kes(o, z, ustu):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_outer=ustu, clear_inner=not ustu); bm.to_mesh(o.data); bm.free(); o.data.update()
def kutup(p): d = p[:, :2] - M; return np.hypot(*d.T), np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360
def cevre(p, yuzde):  # how far out the cloth stands all round, by three degrees, levelled over its neighbours
    r, a = kutup(p); x = np.array([np.percentile(q, yuzde) if len(q := r[np.abs((a - k + 180) % 360 - 180) < 4]) else np.nan for k in range(0, 360, 3)])
    i = np.arange(120); iyi = ~np.isnan(x); x = np.interp(i, i[iyi], x[iyi], period=120); w = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2); w /= w.sum()
    return sum(g * np.roll(x, k) for g, k in zip(w, range(-6, 7)))
OLCEK, KAY = 0.88, np.array([0.011, -0.010, 0.0]); BOYNU, SIKI, ENSE, IPLER = 0.080, 0.011, (1.368, 1.500), (1.150, 0.972)  # the bound one made as tall as the head wants; neck in its cloth, how deep the rope bites, where the cloth is drawn in
def topla(p):
    """The tent of cloth between head and shoulders is drawn in to the neck. What is too long all round lies in folds of just that length."""
    r, a = kutup(p); z = p[:, 2]; t = np.clip((z - ENSE[0]) / (ENSE[1] - ENSE[0]), 0, 1); t = t * t * (3 - 2 * t); on_ = np.clip((np.abs((a - 90 + 180) % 360 - 180) - 92) / 26, 0, 1); t = t ** (1 - 0.8 * on_); ZL = np.arange(ENSE[0] - 0.01, 1.60, 0.005); H_ = []
    for k in ZL: q = np.abs(z - k) < 0.004; H_.append(cevre(p[q], 70) if q.sum() > 200 else H_[-1])
    H_ = np.array(H_); zi = np.clip((z - ZL[0]) / 0.005, 0, len(ZL) - 1.001); i = zi.astype(int); fz = zi - i; ai = a / 3; j = ai.astype(int) % 120; fa = ai - ai.astype(int); j1 = (j + 1) % 120
    dis = (H_[i, j] * (1 - fa) + H_[i, j1] * fa) * (1 - fz) + (H_[i + 1, j] * (1 - fa) + H_[i + 1, j1] * fa) * fz; hedef = BOYNU - SIKI * np.exp(-(((z - 1.503) / 0.009) ** 2)) - 0.026 * on_ * np.exp(-(((z - 1.450) / 0.036) ** 2))
    yer = dis * (1 - t) + np.minimum(dis, hedef) * t; oran = np.clip(dis / yer, 1, 3); w = np.radians(a); w = w + 0.16 * np.sin(2 * w + 1.1) + 0.09 * np.sin(5 * w + 2.3) + 0.05 * np.sin(9 * w + 0.4) + 1.2 * (z - 1.503); N = 17
    kivrim = np.sin(N * w) * 0.75 + 0.45 * np.sin((N * 2 - 5) * w + 1.7); kivrim = np.where(kivrim > 0, np.abs(kivrim) ** 0.8, -np.abs(kivrim) ** 1.3)
    boy_ = 2 * yer / N * np.sqrt(np.maximum(oran - 1, 0)) * (1 - 0.55 * np.exp(-(((z - 1.503) / 0.010) ** 2)))  # sine folds of N to the round: length ratio 1 + (N a / r)^2 / 4
    ic = np.clip(r / np.maximum(dis, 1e-6), 0, 1.4); p[:, :2] = M + (p[:, :2] - M) * ((yer * ic + boy_ * kivrim) / np.maximum(r, 1e-6))[:, None]; print("TOPLA oran", oran.max().round(2), "kivrim mm", (boy_.max() * 1000).round(1)); return p
def ayikla(o, p):
    """Rags of net inside the body, left over by the maker, would show through where the back is pressed in: whatever lies four centimetres under the outermost cloth of the back, and looks inwards or up and down, goes."""
    r, a = kutup(p); z = p[:, 2]; nz = int(1.62 / 0.004); i, j = np.clip((z / 0.004).astype(int), 0, nz - 1), a.astype(int) % 360; H_ = np.zeros((nz, 360)); np.maximum.at(H_, (i, j), r); H_ = np.max([np.roll(H_, k, 1) for k in range(-3, 4)], 0)
    at = (H_[i, j] - r > 0.040) & (np.abs((a - 90 + 180) % 360 - 180) < 55) & (z > 1.18) & (z < 1.45); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[k] for k in np.flatnonzero(at)], context="VERTS"); bm.to_mesh(o.data); bm.free(); o.data.update(); print("AYIKLA", int(at.sum())); return p[~at]
def dol(p):
    """Slits between the folds and beside the arms are deeper in the maker's net than wet cloth can be drawn: from the level that spans them, what lies deeper than a finger comes up, the deepest most."""
    r, a = kutup(p); z = p[:, 2]; nz = int(1.62 / 0.004); i, j = np.clip((z / 0.004).astype(int), 0, nz - 1), a.astype(int) % 360; H_ = np.zeros((nz, 360)); np.maximum.at(H_, (i, j), r)
    for _ in range(40): H_ = np.where(H_ > 0, H_, np.maximum.reduce([np.roll(H_, 1, 1), np.roll(H_, -1, 1), np.roll(H_, 1, 0), np.roll(H_, -1, 0)]))
    K_ = np.max([np.roll(H_, k, 1) for k in range(-6, 7)], 0); K_ = np.min([np.roll(K_, k, 1) for k in range(-6, 7)], 0)
    for eks, sg in ((1, 1.5), (0, 1.5)): w = np.exp(-0.5 * (np.arange(-5, 6) / sg) ** 2); w /= w.sum(); K_ = sum(g * np.roll(K_, k, eks) for g, k in zip(w, range(-5, 6)))
    zi, ai = np.clip(z / 0.004 - 0.5, 0, nz - 1.001), a - 0.5; i, j = zi.astype(int), np.floor(ai).astype(int); fz, fa = zi - i, ai - j; e = (K_[i, j % 360] * (1 - fa) + K_[i, (j + 1) % 360] * fa) * (1 - fz) + (K_[i + 1, j % 360] * (1 - fa) + K_[i + 1, (j + 1) % 360] * fa) * fz
    D = 0.011; der = np.maximum(e - r, 0); kac = (der - D * np.log1p(der / D)) * np.clip((z - 0.6) / 0.15, 0, 1) * np.clip((0.075 - der) / 0.03, 0, 1); p[:, :2] += (p[:, :2] - M) * (kac / np.maximum(r, 1e-6))[:, None]; print("DOL en derin mm", (der.max() * 1000).round(1), "kalkan %99 mm", (np.percentile(kac, 99) * 1000).round(1)); return p
def sik(p):
    """The ropes bite: she is narrower under each of the two, and the cloth stands out over and under them."""
    r, a = kutup(p); z = p[:, 2]; k = 0
    for zi in IPLER: h = z - zi; k = k - 0.017 * np.exp(-((h / 0.026) ** 2)) + 0.008 * (np.exp(-(((h - 0.075) / 0.035) ** 2)) + np.exp(-(((h + 0.07) / 0.03) ** 2)))
    p[:, :2] += (p[:, :2] - M) * (k * np.clip((r - 0.05) / 0.06, 0, 1) / np.maximum(r, 1e-6))[:, None]; return p
def sirt(p):
    """What lies under the wet cloth of a back whose arms are bound behind: two shoulder blades pressed out, the furrow of the spine between them, shoulders that fall."""
    x, z = p[:, 0] - M[0], p[:, 2]; y = lambda a, b, q: (lambda t: t * t * (3 - 2 * t))(np.clip((q - a) / (b - a), 0, 1)); arka = y(-0.02, 0.05, p[:, 1] - M[1]); ax = np.abs(x)
    kurek = y(0.028, 0.062, ax - 0.10 * np.clip(1.33 - z, 0, 0.1)) * (1 - y(0.085, 0.165, ax)) * y(1.215, 1.265, z) * (1 - y(1.33, 1.42, z)); oluk = np.exp(-((x / 0.021) ** 2)) * y(1.00, 1.08, z) * (1 - y(1.38, 1.45, z))
    omur = np.exp(-((x / 0.011) ** 2)) * (0.5 + 0.5 * np.cos(2 * np.pi * z / 0.034)) ** 2 * y(1.02, 1.10, z) * (1 - y(1.44, 1.47, z)); p[:, 1] += arka * (0.034 * kurek - 0.021 * oluk + 0.009 * omur); p[:, 2] -= 0.030 * y(0.10, 0.20, ax) * y(1.22, 1.40, z); print("SIRT kurek", (kurek * arka).max().round(2)); return p
bpy.ops.wm.open_mainfile(filepath=O + "bagli.blend"); o = bpy.data.objects["olu_bagli"]; o.name = "olu_yakin"
p = al(o.data) * OLCEK + KAY; o.data.vertices.foreach_set("co", topla(sirt(sik(dol(ayikla(o, p))))).astype(np.float32).ravel()); o.data.update(); kes(o, KES, True)
p = al(o.data); R = cevre(p[p[:, 2] > KES - 0.006], 60) - 0.004; print("YAKIN govde", len(o.data.polygons), "agiz", (R * 1000).round()[::10])
bpy.ops.wm.save_as_mainfile(filepath=O + "yakin.blend")
bpy.ops.wm.open_mainfile(filepath=O + "bas_0005.blend"); o = bpy.data.objects["olu_bas"]; kes(o, IPI, False)
p = al(o.data); r0 = cevre(p[p[:, 2] < IPI + 0.006], 60); print("YAKIN bas", len(o.data.polygons), "dibi", (r0 * 1000).round()[::10])
h = p[:, 2] - IPI; r, a = kutup(p); t = np.clip(h / 0.055, 0, 1); t = t * t * (3 - 2 * t); f = np.interp(a, np.arange(0, 360, 3), R / r0, period=360); p[:, :2] = M + (p[:, :2] - M) * (f * (1 - t) + t)[:, None]
u = np.clip(h / 0.04, 0, 1); p[:, 2] = DIP + h + 0.02 * u * u * (3 - 2 * u)
o.data.vertices.foreach_set("co", p.astype(np.float32).ravel()); o.data.update(); print("YAKIN bas kutu", p.min(0).round(3), p.max(0).round(3)); bpy.ops.wm.save_as_mainfile(filepath=O + "bas.blend")
