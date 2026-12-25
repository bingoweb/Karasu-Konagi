"""Lâl'in yüzünün göle bakan yarısını sağlam yarısından yeniden kurar, bedenindeki oyukları kapatır.

Verilen yontuda yüzün sol yarısı oyulmuş, dişler yanaktan görünür; hikâyede Lâl
boğulmuş bir gelindir, yarası oyuk değil suyun soldurduğu tendir. Bu betik sağlam
yarıyı temiz bedenin simetri düzleminde aynalayıp oyuğu kapatır; yumuşak geçişli
bir ``su`` ağırlığı da yazar (oyuğun olduğu yer), gereç o yarıyı boğulmuş ten olarak boyar.
Göğüs, omuz, kol ve bacaktaki oyuklar da aynı nedenle kapanır: oradaki yüzey, çevresindeki
tenin temiz bedene göre farkından süreklilikle (Laplace denklemiyle) doldurulur.

    uv run --no-project --with numpy --with scipy python lal_yuz_yap.py lal_ag.npz lal_puruz.npz lal_yuz.npz
"""

import sys
import time

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree


def kabsch(p, q):
    """Rotation and centres with q ~ (p - pc) @ R.T + qc."""
    pc, qc = p.mean(0), q.mean(0)
    u, _, vt = np.linalg.svd((p - pc).T @ (q - qc))
    d = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
    return vt.T @ d @ u.T, pc, qc


def neighbours(quads, n):
    a, b = [], []
    for i in range(4):
        j = (i + 1) % 4
        ok = (quads[:, i] >= 0) & (quads[:, j] >= 0)
        a.append(quads[ok, i])
        b.append(quads[ok, j])
    a, b = np.concatenate(a), np.concatenate(b)
    m = sparse.coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    m.data[:] = 1
    return m


def normals(co, quads):
    n = np.zeros_like(co)
    f = np.cross(co[quads[:, 2]] - co[quads[:, 0]], co[quads[:, 3]] - co[quads[:, 1]])
    for i in range(4):
        np.add.at(n, quads[:, i], f)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def main(src, lumps, out):
    t0 = time.time()
    a = np.load(src)
    co, clean, quads = a["co"].astype(float), a["temiz"].astype(float), a["dortgen"]
    n = len(co)
    head = co[:, 2] > 1.28
    good = head & (co[:, 0] < -0.006) & (co[:, 2] > 1.40)
    rot, pc, qc = kabsch(clean[good], co[good])
    up = (co - qc) @ rot + pc  # her surface in the clean body's upright frame
    rest = up - clean  # what makes her face hers
    # the sculpting tool's small lumps (lal_puruz.npz) are taken off her whole skin by a shape key; the mirrored half
    # comes without them, so the key has nothing left to take there
    lump = (np.load(lumps)["mm"].astype(float) / 1000) @ rot
    lump *= (np.linalg.norm(lump, axis=1) < 0.0016)[:, None]
    flip = np.array([-1.0, 1.0, 1.0])
    left = np.flatnonzero(head & (clean[:, 0] > -0.004))
    right = np.flatnonzero(head & (clean[:, 0] < 0.004))
    # where several of her vertices share one clean point (the lips and their lining, the lids), the partner is the
    # one whose clean surface faces the same way
    cn = normals(clean, quads)
    dist, idx = cKDTree(clean[right]).query(clean[left] * flip, k=6)
    facing = np.einsum("ikj,ij->ik", cn[right][idx] * flip, cn[left]) - (dist > dist[:, :1] + 0.0004) * 4.0
    pick = idx[np.arange(len(left)), facing.argmax(1)]
    mirrored = (rest - lump)[right][pick] * flip
    print("ayna eşi uzaklığı p50/p99", np.percentile(dist.min(1), [50, 99]).round(5))
    nb = neighbours(quads, n)
    deg = np.asarray(nb.sum(1)).ravel().clip(1)

    def smooth(x, rounds):
        for _ in range(rounds):
            x = 0.5 * x + 0.5 * (nb @ x) / deg[:, None] if x.ndim == 2 else 0.5 * x + 0.5 * (nb @ x) / deg
        return x

    # the whole left half of the head is her right half seen in the mirror; at the middle the two meet over 8 mm
    fill = np.zeros(n)
    fill[left] = np.clip((clean[left, 0] + 0.001) / 0.004, 0, 1) * np.clip((co[left, 2] - 1.385) / 0.03, 0, 1)  # the neck turns apart from the head: below it, no mirror
    new_rest = rest.copy()
    new_rest[left] = rest[left] * (1 - fill[left, None]) + mirrored * fill[left, None]
    # cracks the hollow sent across the middle: there the surface takes the shape round about
    band = head & (np.abs(clean[:, 0]) < np.where(co[:, 2] < 1.42, 0.035, 0.012)) & (np.abs(co[:, 2] - 1.459) > 0.012)
    crack = np.zeros(n)
    # under the chin the two halves met in a ridge: there the middle is always the shape round about
    chin = (head & (np.abs(clean[:, 0]) < 0.008) & (co[:, 2] > 1.37) & (co[:, 2] < 1.445)).astype(float)
    for _ in range(2):  # a deep crack pulls its own surroundings in: a second pass takes what the first left
        soft = smooth(new_rest, 60)
        more = np.clip((np.linalg.norm(new_rest - soft, axis=1) - 0.0006) / 0.0008, 0, 1) * band
        more = np.maximum(more, chin)
        more = np.clip(smooth(np.maximum(more, (nb @ more) / deg), 4) * 2, 0, 1)
        new_rest = new_rest * (1 - more[:, None]) + soft * more[:, None]
        crack = np.maximum(crack, more)
    full = (clean + new_rest - pc) @ rot.T + qc
    # the lake's mark: where the file was hollowed, softened
    differs = np.zeros(n)
    differs[left] = np.linalg.norm(rest[left] - mirrored, axis=1)
    lake = np.clip((differs - 0.0012) / 0.0020, 0, 1) * fill
    for _ in range(10):
        lake = np.maximum(lake, (nb @ lake) / deg)
    lake = smooth(lake, 80) * fill
    # the body's hollows: where the surface is rough over millimetres (as lal.py's eaten() finds flesh), the
    # difference from the clean body is filled in from the skin round about
    nor = normals(full, quads)
    flat = smooth(nor, 14)
    rough = 1 - np.linalg.norm(flat, axis=1)
    here = smooth(np.clip((rough - 0.030) / 0.09, 0, 1), 10)
    much = smooth(here, 260)
    wound = here * np.clip((much - 0.10) / 0.16, 0, 1) * (co[:, 2] < 1.40)
    hole = wound > 0.02
    for _ in range(12):
        hole |= (nb @ hole.astype(float)) > 0
    inner = np.flatnonzero(hole)
    off = full - clean
    sub = nb[inner][:, inner]
    fixed = nb[inner] @ np.where(hole[:, None], 0, off)
    lap = sparse.diags(deg[inner]) - sub
    filled = np.stack([spsolve(lap.tocsc(), fixed[:, k]) for k in range(3)], 1)
    body = np.zeros(n)
    body[inner] = 1
    body = smooth(body, 6) * hole
    full[inner] = (clean[inner] + filled) * body[inner, None] + full[inner] * (1 - body[inner, None])
    lake = np.maximum(lake, smooth(np.clip(wound * 3, 0, 1), 40) * 0.8)
    keep = np.flatnonzero((np.linalg.norm(full - co, axis=1) > 1e-6) | (lake > 0.002))
    print("beden oyuğu köşe", len(inner), "derinlik p95/max", np.percentile(np.linalg.norm(full[inner] - co[inner], axis=1), [95, 100]).round(4))
    moved = np.linalg.norm(full[keep] - co[keep], axis=1)
    print("taşınan köşe", len(keep), "çatlak", int((crack > 0.5).sum()), "taşınma p50/p95/max", np.percentile(moved, [50, 95, 100]).round(4))
    np.savez_compressed(out, yer=keep.astype(np.int32), co=full[keep].astype(np.float32), su=lake[keep].astype(np.float16), dol=np.maximum(np.maximum(fill, crack), body)[keep].astype(np.float16), don=rot, pc=pc, qc=qc)
    print("yazıldı", out, round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main(*sys.argv[1:4])
