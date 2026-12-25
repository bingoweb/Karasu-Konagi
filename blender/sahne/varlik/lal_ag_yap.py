"""Lal's mesh beside the clean CC0 woman she was sculpted from: every point of hers finds its place on that woman, and with
it a place on the photographed skin. Everything else about her (face, hair, gown) starts from these three files.

lal_ag.npz     her points, her faces, and for every point where it lay on the clean woman
lal_puruz.npz  the lumps under a centimetre the sculpting tool left on her, in millimetres
lal_uv.npz     for every corner of her faces its place on MakeHuman's skin photograph

    blender -b <kaynak>/models/lal_rig/Lal_Rig.blend --disable-autoexec -P blender/sahne/varlik/lal_ag_yap.py -- \
        <kaynak>/insan/blender-human-base-meshes/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend <iki_beden.npz>
    uv run --no-project --with numpy --with scipy python blender/sahne/varlik/lal_ag_yap.py <iki_beden.npz> <folder>
"""
import sys
from pathlib import Path

import numpy as np

# The same places on both faces, across and up in metres, on her right; seen from the front, from her side, or on the middle
# line: (view, across and up on the clean woman, across and up on MakeHuman's head).
MARKS = (
    ("front", -0.0453, 1.5339, -0.0410, 0.6789), ("front", -0.0173, 1.5317, -0.0146, 0.6776),  # corners of the eye
    ("front", -0.0336, 1.5403, -0.0299, 0.6831), ("front", -0.0340, 1.5293, -0.0296, 0.6744),  # lids
    ("front", -0.0171, 1.4979, -0.0153, 0.6457), ("front", -0.0079, 1.4983, -0.0086, 0.6463),  # nostril
    ("front", -0.0241, 1.4653, -0.0213, 0.6177), ("front", -0.0061, 1.4779, -0.0057, 0.6274), ("front", -0.0143, 1.4571, -0.0121, 0.6093),  # mouth
    ("side", -0.0403, 1.5339, -0.0404, 0.6846), ("side", -0.0254, 1.5147, -0.0269, 0.6671), ("side", -0.0540, 1.4813, -0.0466, 0.6346),  # ear
    ("side", -0.0514, 1.5221, -0.0519, 0.6750), ("side", -0.0546, 1.4986, -0.0497, 0.6486),
    ("middle", 0, 1.5700, 0, 0.7070), ("middle", 0, 1.5425, 0, 0.6860), ("middle", 0, 1.5250, 0, 0.6680), ("middle", 0, 1.5040, 0, 0.6510),
    ("middle", 0, 1.4850, 0, 0.6325), ("middle", 0, 1.4750, 0, 0.6262), ("middle", 0, 1.4650, 0, 0.6178), ("middle", 0, 1.4595, 0, 0.6137),
    ("middle", 0, 1.4425, 0, 0.6025), ("middle", 0, 1.4320, 0, 0.5945), ("middle", 0, 1.4195, 0, 0.5800))


def export(library, out):
    """Inside Blender, with her file open: her mesh and the clean woman's, divided three times as she was."""
    import bpy

    def raw(me):
        q, v = np.empty(len(me.loops), np.int32), np.empty(len(me.vertices) * 3, np.float32)
        me.loops.foreach_get("vertex_index", q)
        me.vertices.foreach_get("co", v)
        return q.reshape(-1, 4), v.reshape(-1, 3)

    hq, hv = raw(bpy.data.objects["01 | Anatomi"].data)
    with bpy.data.libraries.load(library) as (_, into):
        into.objects = ["GEO-body_female_realistic"]
    clean = into.objects[0]
    bpy.context.scene.collection.objects.link(clean)
    clean.hide_viewport = False
    for m in clean.modifiers:
        m.levels = 3
    bpy.context.view_layer.update()
    bq, bv = raw(clean.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    np.savez(out, hq=hq, hv=hv, bq=bq, bv=bv)
    print("LAL iki beden", len(hv), len(bv), flush=True)


def twin(q, n):
    """For every side of every face the same side of its neighbour, or -1 at an edge."""
    a, b = q.ravel().astype(np.int64), np.roll(q, -1, 1).ravel().astype(np.int64)
    key, back = a * n + b, b * n + a
    o = np.argsort(key)
    t = o[np.clip(np.searchsorted(key[o], back), 0, len(key) - 1)]
    return np.where(key[t] == back, t, -1)


def pair(hq, n_her, bq, n_clean):
    """Which face of the clean woman each of hers is, how far it is turned, and which point each of her points is. Her faces
    are the clean woman's in the same order, less those cut away: from one known face the match grows over its neighbours."""
    th, tb = twin(hq, n_her), twin(bq, n_clean)
    F, R = np.full(len(hq), -1), np.zeros(len(hq), int)

    def grow(f0, at):
        F[f0], R[f0] = at, 0
        front = np.array([f0])
        while len(front):
            f, s = np.repeat(front, 4), np.tile(np.arange(4), len(front))
            g, G = th[f * 4 + s], tb[F[f] * 4 + (s + R[f]) % 4]
            ok = (g >= 0) & (G >= 0)
            g, G = g[ok], G[ok]
            new, first = np.unique(g // 4, return_index=True)
            keep = F[new] < 0
            new, first = new[keep], first[keep]
            F[new], R[new] = G[first] // 4, (G[first] % 4 - g[first] % 4) % 4
            front = new

    def points():
        m, V = F >= 0, np.full(n_her, -1)
        for s in range(4):
            V[hq[m, s]] = bq[F[m], (s + R[m]) % 4]
        fits = all((V[hq[m, s]] == bq[F[m], (s + R[m]) % 4]).all() for s in range(4))
        return V, fits and (np.diff(F[m]) > 0).all()

    grow(0, 0)
    while (F < 0).any():  # an island of its own: it lies between its neighbours in the order of the faces
        left = np.flatnonzero(F < 0)
        f0 = int(left[0])
        after = np.flatnonzero(F[f0:] >= 0)
        lo, hi = F[:f0].max() + 1, F[f0 + after[0]] if len(after) else len(bq)
        whole = left[:np.argmax(np.append(np.diff(left) != 1, True)) + 1]
        for at, run in ((at, whole[:k]) for k in (64, 8, 1) for at in range(lo, hi)):  # fewer at a time where faces were cut away between them
            if at + run[-1] - f0 >= hi:
                continue
            A, B = hq[run], bq[at + run - f0]
            if not ((A[1:, :, None] == A[:-1, None, :]) == (B[1:, :, None] == B[:-1, None, :])).all():
                continue
            kept = F.copy(), R.copy()
            grow(f0, at)
            if points()[1]:
                break
            F[:], R[:] = kept
        else:
            raise SystemExit(f"her face {f0} has no place on the clean woman")
    V, fits = points()
    if not fits or (V < 0).any():
        raise SystemExit("the two bodies do not match")
    return F, R, V


def lumps(hq, hv, lay):
    """What stands off the clean woman in patches finer than a centimetre: the difference, less itself spread wide."""
    from scipy import sparse
    e = np.unique(np.sort(np.concatenate([hq[:, (k, (k + 1) % 4)] for k in range(4)]), 1), axis=0)
    n = len(hv)
    A = sparse.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    M = ((sparse.identity(n) + sparse.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A) * 0.5).tocsr()
    d = (hv - lay).astype(np.float64)
    low = d.copy()
    for _ in range(240):
        low = M @ low
    return ((d - low) * 1000).astype(np.float16)


def normals(v, q):
    n, f = np.zeros_like(v), np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]])
    for k in range(4):
        n += np.stack([np.bincount(q[:, k], f[:, i], len(v)) for i in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def marked(v, n, across, up, view):
    """The point of a surface one sees at that place."""
    if view == "middle":
        near = np.flatnonzero((np.abs(v[:, 0]) < 0.0035) & (np.abs(v[:, 2] - up) < 0.004) & (v[:, 1] < np.median(v[:, 1])))
        p = v[near[np.argmin(v[near, 1] + 1.2 * np.abs(v[near, 2] - up))]]
        return np.array((0.0, p[1], up))
    ax, deep = (0, 1) if view == "front" else (1, 0)
    side = n[:, deep] < -0.05
    r = np.hypot(v[:, ax] - across, v[:, 2] - up)
    near = np.flatnonzero(side & (r < max(0.0025, np.sort(r[side])[3])))
    return v[near[np.argmin(v[near, deep] + 3 * r[near])]]


def dress(bv, bq, here):
    """MakeHuman's woman, whose skin was photographed, drawn over the clean one: first by the marks on the face, then point
    by point onto the nearest surface that looks the same way, in ever smaller patches."""
    from scipy.interpolate import RBFInterpolator
    from scipy.spatial import cKDTree
    a = np.load(here / "insan.npz")
    quads, w = a["quads"].astype(int), a["weights"].astype(np.float64)
    head, body = a["kadin_v"].astype(np.float64), np.load(here / "yontma.npz")["yontma_kadin_v"].astype(np.float64)
    bn, hn, tree = normals(bv, bq), normals(head, quads), cKDTree(bv)
    src, dst = [], []
    for view, x, z, X, Z in MARKS:
        p, q = marked(head, hn, X, Z, view), marked(bv, bn, x, z, view)
        src.append(p)
        dst.append(q)
        if view != "middle" and abs(p[0]) > 0.002:
            src.append(p * (-1, 1, 1))
            dst.append(q * (-1, 1, 1))
    src, dst = np.array(src), np.array(dst)
    edges = np.concatenate([quads[:, (i, (i + 1) % 4)] for i in range(4)])
    edges = np.unique(np.concatenate([edges, edges[:, ::-1]]), axis=0)
    count = np.maximum(np.bincount(edges[:, 0], minlength=len(head)), 1)[:, None]

    def spread(x):
        return np.stack([np.bincount(edges[:, 0], x[edges[:, 1], k], len(x)) for k in range(x.shape[1])], 1) / count

    mix = w[:, [str(b) for b in a["bones"]].index("head")][:, None].copy()
    for _ in range(6):
        mix = 0.5 * mix + 0.5 * spread(mix)
    mix = np.clip((mix - 0.45) / 0.4, 0, 1)
    v = mix * RBFInterpolator(src, dst, kernel="thin_plate_spline", smoothing=1e-6)(head) + (1 - mix) * body
    ours = [int(np.argmin(np.linalg.norm(head - p, axis=1))) for p in src]
    for rounds, reach, steps in ((60, 0.03, 8), (25, 0.02, 10), (10, 0.015, 12), (4, 0.01, 12), (1, 0.008, 8)):
        for _ in range(steps):
            n = normals(v, quads)
            r, i = tree.query(v, k=12, distance_upper_bound=reach)
            ok = np.isfinite(r)
            i = np.where(ok, i, 0)
            c = np.where(ok & (np.einsum("vkj,vj->vk", bn[i], n) > 0.4), r, 1e9)
            j, has = i[np.arange(len(v)), c.argmin(1)], c.min(1) < 1e8
            mass = has.astype(float)[:, None]
            move = bn[j] * np.einsum("ij,ij->i", bv[j] - v, bn[j])[:, None] * mass  # along the plane of the point found it may slide
            move[ours], mass[ours] = (dst - v[ours]) * 6, 6.0  # the marked points stay on their marks
            for _ in range(rounds):
                move, mass = 0.5 * move + 0.5 * spread(move), 0.5 * mass + 0.5 * spread(mass)
            v = v + 0.8 * move / np.maximum(mass, 1e-9) * (mass > 1e-9)
    off = tree.query(v)[0][w[:, [str(b) for b in a["bones"]].index("head")] > 0.8] * 1000
    print("LAL ten oturdu, basta sapma mm", off.mean().round(2), "p95", np.percentile(off, 95).round(2), flush=True)
    return v, quads, a["uv"].astype(np.float64)


def skin(bv, bq, F, R, here):
    """The place of every corner on the photograph, read off the nearest small face of the woman drawn over her."""
    from scipy.spatial import cKDTree
    v, quads, uv = dress(bv, bq, here)
    fv, fuv = v[quads], uv
    for _ in range(3):
        fv, fuv = (np.concatenate([np.stack([x[:, i], (x[:, i] + x[:, (i + 1) % 4]) / 2, x.mean(1), (x[:, i - 1] + x[:, i]) / 2], 1) for i in range(4)]) for x in (fv, fuv))
    mid, muv, tree = fv.mean(1), fuv.mean(1), cKDTree(fv.mean(1))
    fn = np.cross(fv[:, 2] - fv[:, 0], fv[:, 3] - fv[:, 1])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
    (du, dv), (Du, Dv) = (((x[:, 1] + x[:, 2] - x[:, 0] - x[:, 3]) / 2, (x[:, 2] + x[:, 3] - x[:, 0] - x[:, 1]) / 2) for x in (fv, fuv))  # its two directions, in space and on the photograph

    def on_photo(p, n, face=None):
        if face is None:
            r, i = tree.query(p, k=8, workers=4)
            face = i[np.arange(len(p)), np.where(np.einsum("vkj,vj->vk", fn[i], n) > 0.2, r, r + 0.02).argmin(1)]
        g = p - mid[face]
        A, B, C = (du[face] ** 2).sum(1), (du[face] * dv[face]).sum(1), (dv[face] ** 2).sum(1)
        x, y = (g * du[face]).sum(1), (g * dv[face]).sum(1)
        D = np.maximum(A * C - B * B, 1e-24)
        s, t = np.clip((C * x - B * y) / D, -2, 2), np.clip((A * y - B * x) / D, -2, 2)
        return muv[face] + Du[face] * s[:, None] + Dv[face] * t[:, None], face

    bn = normals(bv, bq)
    cor = on_photo(bv, bn)[0][bq]
    jump = np.ptp(cor, axis=1).max(1) > 0.012  # across a seam of the photograph a face takes all its corners from one side
    face = on_photo(bv[bq[jump]].mean(1), bn[bq[jump]].mean(1))[1]
    for k in range(4):
        cor[jump, k] = on_photo(bv[bq[jump, k]], None, face)[0]
    return cor[F[:, None], (np.arange(4)[None] + R[:, None]) % 4].astype(np.float32)


def main(both, folder):
    d = np.load(both)
    hq, hv, bq, bv = (d[k] for k in ("hq", "hv", "bq", "bv"))
    F, R, V = pair(hq, len(hv), bq, len(bv))
    lay, out = bv[V].astype(np.float32), Path(folder)
    print("LAL eslesti", len(F), "yuz", flush=True)
    np.savez_compressed(out / "lal_ag.npz", co=hv, dortgen=hq, temiz=lay)
    np.savez_compressed(out / "lal_puruz.npz", mm=lumps(hq, hv, lay))
    np.savez_compressed(out / "lal_uv.npz", uv=skin(bv.astype(np.float64), bq, F, R, Path(__file__).resolve().parent))
    print("LAL bitti", flush=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        export(*sys.argv[sys.argv.index("--") + 1:])
    else:
        main(*sys.argv[1:])
