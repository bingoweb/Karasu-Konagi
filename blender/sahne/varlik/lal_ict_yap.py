"""Lal's face on real bones: the ICT Face Model laid under the face lal_guzel_yap.py made.

lal_guzel_yap.py moves the model's face by hand-made fields; what it cannot give is the many small truths of a real face
(how the nose wing meets the cheek, the fold under the lower lid, the planes of the midface). The ICT Face Model (USC
Institute for Creative Technologies, ICT-FaceKit, MIT licence; built from light-stage scans of real people) can: its
hundred identity modes are fitted to her face, then her face is drawn half-way to the fitted one by a smooth field. Her
eyes and lips are left where they are (lal.py paints them from the photograph and turns the eyes), the field fades out
at the edge of the model's face, and no purchase, account or form is needed (the user: "satın alma yok, internetten
ücretsiz bir şey araştır ve hallet"). The ICT files live in kaynak/models/ict_facekit (git clone of the public repo).

    uv run --no-project --with numpy python blender/sahne/varlik/lal_ict_yap.py onbellek <ict_facekit> <ict.npz>
    uv run --no-project --with numpy --with scipy python blender/sahne/varlik/lal_ict_yap.py oturt \
        <ict.npz> <lal_ag.npz> <lal_yuz.npz> <lal_guzel.npz>

oturt rewrites lal_guzel.npz in place, once: run lal_guzel_yap.py again before running it a second time.
"""
import json
import sys
from pathlib import Path

import numpy as np

LAM = 2e-4  # the fit's pull towards the average face: 2e-3 kept her too much herself, 2e-5 copied the scan's flaws
ROUNDS = 40  # smoothing passes over her own edges: no step of the model's quads shows on her skin
NARROW = 6706  # the model's face proper: no ears, neck or back of the head
NOSE_TIP = 4857
EYES = ((21451, 22221), (23021, 23791))  # the model's left and right eyeballs (vertex_indices.json)
M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)  # the model (x, y up, z forward, cm) -> hers (x, -y forward, z up)


def cache(kit, out):
    kit = Path(kit) / "FaceXModel"

    def verts(p):
        with open(p, encoding="utf-8") as f:
            return np.asarray([line.split()[1:4] for line in f if line.startswith("v ")], np.float32)

    names = json.loads((kit / "vertex_indices.json").read_text(encoding="utf-8"))
    base = verts(kit / "generic_neutral_mesh.obj")
    ids = np.stack([verts(kit / f"identity{i:03d}.obj") - base for i in range(100)])
    with open(kit / "generic_neutral_mesh.obj", encoding="utf-8") as f:
        faces = [[int(t.split("/")[0]) - 1 for t in line.split()[1:]] for line in f if line.startswith("f ")]
    np.savez_compressed(out, base=base, ids=ids, quads=np.array([q for q in faces if len(q) == 4], np.int32), ex_names=np.array(names["expressions"]))
    print("ICT onbellek", base.shape, ids.shape)


def umeyama(a, b, w):
    w = w / w.sum()
    ma, mb = w @ a, w @ b
    A, B = a - ma, b - mb
    U, D, Vt = np.linalg.svd((B * w[:, None]).T @ A)
    S = np.eye(3)
    S[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ S @ Vt
    s = np.trace(np.diag(D) @ S) / (w @ (A ** 2).sum(1))
    return s, R, mb - s * R @ ma


def sphere(p):
    x = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0]
    return x[:3]


def fit(base, ids, u, eyes):
    """The model's identity weights and its place on her: alternately a similarity onto her nearest skin, then a ridge
    solve of the weights; started from her two eyes and nose tip."""
    from scipy.spatial import cKDTree

    mid = (np.abs(u[:, 0]) < 0.003) & (u[:, 2] > 1.47) & (u[:, 2] < 1.53) & (u[:, 1] < -0.10)
    nose = u[mid][np.argmin(u[mid][:, 1])]
    src = np.array([sphere(base[slice(*EYES[1])]), sphere(base[slice(*EYES[0])]), base[NOSE_TIP]]) @ M.T / 100
    s, R, t = umeyama(src, np.array([eyes[0], eyes[1], nose]), np.ones(3))
    face = np.flatnonzero((u[:, 1] < -0.06) & (u[:, 2] > 1.38) & (u[:, 2] < 1.62) & (np.abs(u[:, 0]) < 0.075))
    tree = cKDTree(u[face])
    B, Ids = base[:NARROW] @ M.T / 100, ids[:, :NARROW] @ M.T / 100
    c = np.zeros(len(ids))
    for it in range(25):
        P = B + np.tensordot(c, Ids, 1)
        d, j = tree.query(s * P @ R.T + t)
        w, q = (d < 0.004).astype(float), u[face][j]
        if it % 2 == 0:
            s, R, t = umeyama(P, q, w + 1e-9)
        else:
            A = (s * np.einsum("kij,lj->kil", Ids, R)).reshape(len(ids), -1).T
            b = (q - (s * B @ R.T + t)).ravel()
            W = np.repeat(w, 3)
            c = np.linalg.solve(A.T @ (A * W[:, None]) + LAM * np.eye(len(ids)), A.T @ (W * b))
    print("ICT oturdu: sapma mm p50/p90", np.round(np.percentile(d[w > 0], (50, 90)) * 1000, 2), "|c|", round(float(np.linalg.norm(c)), 2))
    return c, s, R, t


def lay(base, ids, quads, u, eyes, c, s, R, t, edges):
    """The field from her face to the fitted one: sampled on the model's quads, faded out over 12 mm at its edge and
    round her eyes and lips, smoothed over her own mesh."""
    from scipy.spatial import cKDTree

    X = s * ((base + np.tensordot(c, ids, 1)) @ M.T / 100) @ R.T + t
    fq = quads[(quads < NARROW).all(1)]
    rim = quads[(quads < NARROW).any(1) & ~(quads < NARROW).all(1)]
    bd = cKDTree(X[np.unique(rim[rim < NARROW])]).query(X[:NARROW])[0]
    a, b = np.meshgrid((np.arange(5) + 0.5) / 5, (np.arange(5) + 0.5) / 5)
    a, b = a.ravel(), b.ravel()
    w4 = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], 1)
    samp = np.einsum("sc,qcd->qsd", w4, X[fq]).reshape(-1, 3)
    fade = np.clip(np.einsum("sc,qc->qs", w4, bd[fq]).reshape(-1) / 0.012, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    face = np.flatnonzero((u[:, 1] < -0.05) & (u[:, 2] > 1.36) & (u[:, 2] < 1.64) & (np.abs(u[:, 0]) < 0.08))
    dist, j = cKDTree(samp).query(u[face])
    w = fade[j] * (dist < 0.006)

    def keep(e, soft):
        t_ = np.clip((e - 1.0) / soft, 0, 1)
        return t_ * t_ * (3 - 2 * t_)

    for e in eyes:  # lids and balls stay as lal.py turns them
        w *= keep(np.sqrt(((u[face, 0] - e[0]) / 0.019) ** 2 + ((u[face, 2] - e[2]) / 0.011) ** 2), 0.6)
    w *= keep(np.sqrt((u[face, 0] / 0.030) ** 2 + ((u[face, 2] - 1.462) / 0.015) ** 2), 0.5)  # the lips' red is painted
    field = np.zeros_like(u)
    field[face] = (samp[j] - u[face]) * w[:, None]
    n = len(u)
    count = np.maximum(np.bincount(edges.ravel(), minlength=n), 1)
    for _ in range(ROUNDS):
        field = np.stack([(np.bincount(edges[:, 0], field[edges[:, 1], q], n) + np.bincount(edges[:, 1], field[edges[:, 0], q], n)) / count * 0.5 + field[:, q] * 0.5 for q in range(3)], 1)
    return field


def settle(ict, ag, yuz, guzel):
    ict, d, f, g = np.load(ict), np.load(ag), np.load(yuz), dict(np.load(guzel))
    if "ict" in g:
        sys.exit("lal_guzel.npz already carries the ICT field: run lal_guzel_yap.py first")
    base, ids = ict["base"].astype(np.float64), ict["ids"].astype(np.float64)
    co = d["co"].astype(np.float64)
    co[f["yer"]] = f["co"]
    co[g["yer"]] = g["co"]
    rot, pc, qc = f["don"], f["pc"], f["qc"]
    u = (co - qc) @ rot + pc
    # her right eye as lal_guzel_yap leaves it: moved towards the nose, grown back into the socket about its front
    right = g["goz_u"] + g["goz_kay"] @ rot + (0, (float(g["goz_buyur"]) - 1) * float(np.linalg.norm(g["goz_on"])), 0)
    eyes = (right, right * (-1, 1, 1))
    c, s, R, t = fit(base, ids, u, eyes)
    q = d["dortgen"]
    edges = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]])
    field = lay(base, ids, ict["quads"], u, eyes, c, s, R, t, edges[edges[:, 0] != edges[:, 1]])
    size = np.linalg.norm(field, axis=1)
    moved = np.flatnonzero(size > 2e-5)
    print("ICT alan mm p50/p95/max", np.round(np.percentile(size[moved], (50, 95, 100)) * 1000, 2), "kose", len(moved))
    co[moved] += field[moved] @ rot.T
    yer = np.union1d(g["yer"], moved)
    g.update(yer=yer.astype(np.int32), co=co[yer].astype(np.float32), ict=c.astype(np.float32))
    np.savez(guzel, **g)


if __name__ == "__main__":
    {"onbellek": cache, "oturt": settle}[sys.argv[1]](*sys.argv[2:])
