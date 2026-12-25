"""Lal's open hair (the user: "açık ve uzun düz oldukça çekici"): long, straight, black, wet.

Every lock is walked from its root on the scalp: combed away from a parting, behind the ear on her whole side, down over the
temple on the side the lake took, then it hangs and lies on neck, shoulders and breast. Around each walked line grow
the hairs. Lengths in metres, in the figure's rest pose.

    uv run --no-project --with numpy --with scipy python blender/sahne/varlik/lal_sac_yap.py <lal_ag.npz> <lal_puruz.npz> <lal_sac.npz>
"""
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

PART = 0.011  # the parting, a little towards the eaten side
MIDDLE = -0.045  # the head's axis, y
LINE = ((0, 12, 25, 38, 50, 60, 70, 79, 83, 114, 121, 131, 150, 180), (1.604, 1.604, 1.599, 1.587, 1.571, 1.555, 1.539, 1.522, 1.541, 1.541, 1.520, 1.500, 1.476, 1.462))
SWEEP = 1.5  # from the parting it falls over the corners of her brow first and only then goes back over the ear: how much
# steeper at its start (combed straight back along the hairline it ended on her brow in one level line, a cap's)
FULL = 0.0088  # how far off her head it stands at the crown: long hair has a body, even wet
STEP = 0.007
LOCKS = 150  # wet, the hair hangs in so many locks
CROWN = 120  # and on the head it lies in so many combed bands
HOLD = 0.62  # drawn so far together: at half that, from where the visitor stands, the crown was one smooth cap
ROPE = 0.0022  # and each stands this much over the grooves between them, or a little less
# A few strands came loose in the water and stuck to her face as she was lifted out: down her temples, and one thin one
# over the cheek the kohl ran down, to the corner of her mouth. Where each lies on the upright face (x, z), and how many
# lines wide it is.
STUCK = ((4, ((0.034, 1.594), (0.046, 1.572), (0.055, 1.548), (0.059, 1.525), (0.058, 1.500), (0.055, 1.475), (0.052, 1.452), (0.050, 1.436))),
         (1, ((0.036, 1.594), (0.042, 1.565), (0.049, 1.541), (0.051, 1.520), (0.042, 1.492), (0.032, 1.470), (0.027, 1.452), (0.029, 1.434))),
         (1, ((0.020, 1.600), (0.029, 1.582), (0.040, 1.563), (0.052, 1.545), (0.061, 1.520), (0.060, 1.490), (0.056, 1.462), (0.052, 1.438))),
         (2, ((-0.046, 1.588), (-0.058, 1.562), (-0.065, 1.532), (-0.064, 1.502), (-0.058, 1.472), (-0.053, 1.450), (-0.051, 1.436))))


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def azimuth(q):
    """0 at the brow, 180 at the nape, on an upright head."""
    return np.degrees(np.arctan2(np.abs(q[:, 0]), -(q[:, 1] - MIDDLE)))


def above_line(q):
    """How far over the hairline a point of the upright head lies; the line wanders a few millimetres, as a real one does."""
    az = azimuth(q) * np.sign(q[:, 0] + 1e-9)
    return q[:, 2] - np.interp(azimuth(q), *LINE) - 0.0026 * np.sin(az * 0.21 + 0.7) - 0.0020 * np.sin(az * 0.53 + 2.1)


def spread(points, count, rng):
    """So many of the points, evenly apart."""
    pick = [int(rng.integers(len(points)))]
    far = np.full(len(points), np.inf)
    for _ in range(count - 1):
        far = np.minimum(far, np.sum((points - points[pick[-1]]) ** 2, 1))
        pick.append(int(far.argmax()))
    return np.array(pick)


def walk(root, rootn, clean, R, tree, co, nor, upright, rng):
    """The middle lines of the locks."""
    n = len(root)
    side = np.where(clean[:, 0] < PART, -1.0, 1.0)
    side = np.where(clean[:, 1] > 0.0, np.where(clean[:, 0] < 0, -1.0, 1.0), side)
    good = side < 0
    brow = np.clip(1 - above_line(clean) / 0.045, 0, 1) * (clean[:, 1] < -0.05)  # 1 for what grows at the hairline over her brow
    brow *= np.random.default_rng(7).normal(1.0, 0.32, n).clip(0.3, 1.9)  # each its own way, or their edge is one drawn line
    front = np.clip((-0.02 - clean[:, 1]) / 0.11, 0, 1)  # 1 at the brow, 0 past the ears
    goal = np.where(good, 128 - 16 * front, 92 - 30 * front) + rng.normal(0, 3, n)
    level = np.where(good, 1.547, 1.548) + 0.10 * np.clip(clean[:, 2] - 1.56, 0, 0.1)
    let_go = azimuth(clean) >= goal
    ahead = np.where(good, (azimuth(clean) < 110), (azimuth(clean) < 102))  # these come over the shoulder to the front
    rank = np.clip((clean[:, 2] - 1.47) / 0.17, 0, 1)
    # wet, it lies on her head layer on layer (with much more than these millimetres between them its bands stood up like
    # carving)
    off = 0.0014 + FULL * rank ** 0.8 + rng.uniform(0, 0.0016, n)
    end = np.where(ahead, 1.04, 1.00) + rng.normal(0, 0.030, n)
    p, w, q = root.copy(), rootn * 0.25, clean.copy()
    out, normal, live = [p.copy()], [rootn.copy()], np.full(n, 0)
    for k in range(125):
        az = np.radians(azimuth(q))
        r = np.hypot(q[:, 0], q[:, 1] - MIDDLE)
        left = (np.radians(goal) - az) * r
        let_go |= left <= 0
        let_go |= q[:, 2] < 1.50
        slope = np.clip((q[:, 2] - level) / np.maximum(left, 0.012), -0.25, 2.2)
        slope *= 1 + SWEEP * brow * np.clip(1 - azimuth(q) / 62, 0, 1)
        comb = unit(np.stack([side * np.cos(az), np.sin(az), -slope], 1)) @ R.T
        hang = np.zeros((n, 3))
        hang[:, 2] = -1
        shoulder = np.clip((p[:, 2] - 1.28) / 0.04, 0, 1) * np.clip((1.49 - p[:, 2]) / 0.04, 0, 1)
        hang[:, 1] = np.where(ahead, -0.80, 0.60) * shoulder
        hang[:, 0] = -np.sign(p[:, 0]) * np.clip((np.abs(p[:, 0]) - 0.090) / 0.035, 0, 1) * 1.1 * shoulder
        want = np.where(let_go[:, None], unit(hang), comb)
        # off the shoulder it does not slide down the arm
        outward = want[:, 0] * np.sign(p[:, 0])
        want[:, 0] -= np.where((outward > 0) & (np.abs(p[:, 0]) > 0.10) & (shoulder > 0), outward * np.sign(p[:, 0]) * 1.4, 0)
        keep = np.where(let_go, 0.74, 0.62)[:, None]
        w = unit(w * keep + want * (1 - keep))
        new = p + w * STEP
        d, i = tree.query(new, workers=-1)
        gap = np.einsum("ij,ij->i", new - co[i], nor[i])
        h = off * np.clip((k + 1) / 4, 0.25, 1)
        close = (gap < h) & (d < 0.02)
        # combed wet hair lies on the head; below it, it clings where it comes near
        cling = np.where(close | (~let_go & (d < 0.03)), 1.0, np.where((d < 0.012) & (gap > 0), 0.07, 0.0))
        new = new + nor[i] * ((h - gap) * cling)[:, None]
        q = np.where((d < 0.03)[:, None], upright[i], q - (0, 0, STEP))
        w = unit(new - p)
        p = np.where((p[:, 2] > end)[:, None], new, p)
        live += p[:, 2] > end
        out.append(p.copy())
        normal.append(np.where((d < 0.03)[:, None], nor[i], normal[-1]))
    return np.stack(out, 1), np.stack(normal, 1), live + 2, good, ahead


def resample(path, live, count):
    """Each line anew with so many points, closer together near the root."""
    f = np.linspace(0, 1, count) ** 1.25
    out = np.empty((len(path), count, 3))
    for k, (q, m) in enumerate(zip(path, live)):
        q = q[:m]
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        for c in range(3):
            out[k, :, c] = np.interp(f * s[-1], s, q[:, c])
    return out


def stuck(co, nor, clean, rng):
    """The strands on her face, each lying on her skin down to the jaw, where it ends or goes in under the hanging hair."""
    front = np.flatnonzero((clean[:, 1] < -0.045) & (nor[:, 1] < 0.1) & (clean[:, 2] > 1.41) & (clean[:, 2] < 1.62))
    tree, made = cKDTree(clean[front][:, (0, 2)]), []
    for lines, way in STUCK:
        way = np.array(way)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
        t = np.linspace(0, run[-1], 60)
        line = np.stack([np.interp(t, run, way[:, c]) for c in (0, 1)], 1)
        for _ in range(60):  # no corners
            line[1:-1] = 0.5 * line[1:-1] + 0.25 * (line[2:] + line[:-2])
        ph = rng.uniform(0, 6.28, 2)
        for k in range(lines):
            aside = (k - (lines - 1) / 2) * 0.0021 * (1 - 0.35 * t / run[-1]) + 0.0011 * np.sin(t * 95 + ph[0] + 0.5 * k) + 0.0006 * np.sin(t * 210 + ph[1] + k)
            d, i = tree.query(line + np.stack([aside, 0 * aside], 1), k=6)
            w = 1 / np.maximum(d, 2e-4) ** 2
            w = (w / w.sum(1, keepdims=True))[..., None]
            on = (co[front[i]] * w).sum(1) + unit((nor[front[i]] * w).sum(1)) * 0.0019
            made.append(on)
    return np.stack([resample(q[None], [len(q)], 44)[0] for q in made])


def main(ag, puruz, to):
    began = time.time()
    rng = np.random.default_rng(41)
    d = np.load(ag)
    co, quad, clean = d["co"].astype(np.float64), d["dortgen"], d["temiz"].astype(np.float64)
    lump = np.load(puruz)["mm"].astype(np.float64) / 1000
    face = Path(ag).with_name("lal_yuz.npz")  # the face's lake side, rebuilt from its whole side (lal_yuz_yap.py)
    if face.exists():
        f = np.load(face)
        co[f["yer"]] = f["co"]
        lump[f["yer"]] *= 1 - f["dol"].astype(np.float64)[:, None]
    fair = Path(ag).with_name("lal_guzel.npz")  # and her more beautiful face (lal_guzel_yap.py)
    if fair.exists():
        f = np.load(fair)
        co[f["yer"]] = f["co"]
    co = co - lump * (np.linalg.norm(lump, axis=1) < 0.0016)[:, None]
    f = co[quad]
    fn = np.cross(f[:, 2] - f[:, 0], f[:, 3] - f[:, 1])
    nor = np.zeros_like(co)
    for k in range(4):
        np.add.at(nor, quad[:, k], fn)
    nor = unit(nor)
    # how the upright head became hers
    h = (clean[:, 2] > 1.56)
    a, b = clean[h], co[h]
    U, _, Vt = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
    R = Vt.T @ np.diag((1, 1, np.sign(np.linalg.det(Vt.T @ U.T)))) @ U.T
    upper = np.flatnonzero((co[:, 2] > 0.95) & (np.abs(co[:, 0]) < 0.24))
    # inside the mouth there is skin too: hair does not see it
    upper = upper[~((np.abs(clean[upper, 0]) < 0.04) & (clean[upper, 1] > -0.128) & (clean[upper, 1] < -0.05) & (clean[upper, 2] > 1.43) & (clean[upper, 2] < 1.51))]
    tree, tc, tn = cKDTree(co[upper]), co[upper], nor[upper]
    over = above_line(clean)
    scalp = np.flatnonzero((clean[:, 2] > 1.45) & (over > 0) & ((np.abs(clean[:, 0] - PART) > 0.0012) | (clean[:, 1] > 0.004)) & (np.abs(clean[:, 0]) < 0.0785))
    # before her bare ear nothing hangs
    scalp = scalp[~((clean[scalp, 0] < 0) & (clean[scalp, 2] < 1.538) & (azimuth(clean[scalp]) < 112))]
    line = scalp[spread(co[scalp], 1700, rng)]
    path, _normal, live, good, ahead = walk(co[line], nor[line], clean[line], R, tree, tc, tn, clean[upper], rng)
    # nor over her face
    _, i = tree.query(path.reshape(-1, 3), workers=-1)
    q = clean[upper][i]
    face = ((azimuth(q) < np.where(q[:, 0] > 0, 26, 45)) & (q[:, 2] < 1.55) & (q[:, 2] > 1.42) & (q[:, 1] < -0.07)).reshape(path.shape[:2]).any(1)
    face |= path[..., 2].max(1) > co[:, 2].max() + FULL + 0.0022  # nor standing up off the crown
    path, live, good, ahead, face_hit = path[~face], live[~face], good[~face], ahead[~face], face
    print("yuze dusen", int(face.sum()))
    path = resample(path, live, 44)
    # wet and combed, it does not lie on the head as one shell: just off the roots it gathers into combed bands with a
    # fine dark groove of scalp between them, and the bands go on into the locks below
    s = np.linspace(0, 1, 44) ** 1.25
    at = path[:, 6]
    band = cKDTree(at[spread(at, CROWN, rng)]).query(at)[1]
    mean = np.stack([np.bincount(band, path[:, i, c], CROWN) / np.maximum(np.bincount(band, minlength=CROWN), 1) for i in range(44) for c in range(3)], 1).reshape(CROWN, 44, 3)
    hold = np.clip((s - 0.004) / 0.04, 0, 1) * np.clip((0.34 - s) / 0.16, 0, 1)
    aside = np.linalg.norm(path - mean[band], axis=2)
    round_ = np.clip(1 - (aside / np.maximum(np.stack([np.bincount(band, aside[:, i], CROWN) / np.maximum(np.bincount(band, minlength=CROWN), 1) for i in range(44)], 1)[band] * 1.8, 1e-4)) ** 2, 0, 1)
    path = path + (mean[band] - path) * (HOLD * hold[None] * rng.uniform(0.8, 1.1, (len(path), 1)))[..., None]
    _, i = tree.query(path.reshape(-1, 3), workers=-1)
    path += tn[i].reshape(path.shape) * (ROPE * hold[None] * round_ * rng.uniform(0.3, 1.0, CROWN)[band][:, None])[..., None]
    # wet locks: neighbours draw together on the way down, and end in points
    mid = path[:, 24]
    lock = mid[spread(mid, LOCKS, rng)]
    which = cKDTree(lock).query(mid)[1]
    wet = rng.uniform(0.50, 0.97, LOCKS)[which]
    mean = np.stack([np.bincount(which, path[:, i, c], LOCKS) / np.maximum(np.bincount(which, minlength=LOCKS), 1) for i in range(44) for c in range(3)], 1).reshape(LOCKS, 44, 3)
    pull = (np.clip((s - 0.14) / 0.60, 0, 1) ** 0.8)[None] * wet[:, None]
    # wet hair does not hang in the air beside her: within three centimetres of her shoulders, back and breast it
    # lies down on the skin (it hovered 1-8 cm off it and drew cords of shadow)
    for _ in range(3):
        g, i = tree.query(path.reshape(-1, 3), workers=-1)
        gap = np.einsum("ij,ij->i", path.reshape(-1, 3) - tc[i], tn[i]).reshape(path.shape[:2])
        lie = np.clip((0.035 - gap) / 0.020, 0, 1) * (gap > 0.0015) * np.clip((1.46 - path[..., 2]) / 0.04, 0, 1)
        lie *= np.clip((path[..., 2] - 1.27) / 0.04, 0, 1)  # below the linen band it would slip under the cloth
        lie[:, :3] = 0
        for _ in range(3):
            lie[:, 1:-1] = 0.5 * lie[:, 1:-1] + 0.25 * (lie[:, 2:] + lie[:, :-2])
        path -= (tn[i].reshape(path.shape) * ((gap - 0.0015) * lie * 0.8)[..., None])
    # where it lies on her shoulders and breast, wet hair is a sheet, not cords
    g, i = tree.query(path.reshape(-1, 3), workers=-1)
    gap = np.einsum("ij,ij->i", path.reshape(-1, 3) - tc[i], tn[i]).reshape(path.shape[:2])
    contact = np.clip((0.007 - gap) / 0.005, 0, 1) * (g < 0.02).reshape(gap.shape) * (path[..., 2] < 1.46)
    for _ in range(4):
        contact[:, 1:-1] = 0.5 * contact[:, 1:-1] + 0.25 * (contact[:, 2:] + contact[:, :-2])
    pull *= 1 - 0.85 * contact
    sh = (np.abs(path[..., 0]) > 0.08) & (np.abs(path[..., 0]) < 0.18) & (path[..., 2] > 1.28) & (path[..., 2] < 1.45)
    print("omuz ustu aralik p10/50/90", np.round(np.percentile(gap[sh], (10, 50, 90)), 4), "tenine yatan", round(float((contact > 0.5).mean()), 3))
    path = path + (mean[which] - path) * pull[..., None]
    # what falls over her shoulders to the front is not one sheet: wet, it parts into a few locks of unequal width that
    # fan a little apart, skin showing between them, each drawn to a point
    for n_side, side in enumerate((good, ~good)):
        sheet = np.flatnonzero(ahead & side & (path[:, 30, 2] < 1.40))
        if len(sheet) < 12:
            continue
        many_locks = 5 + int(len(sheet) > 260)
        at = path[sheet, 30] - path[sheet, 30].mean(0)
        across = np.linalg.svd(at, full_matrices=False)[2][0]  # the way the sheet is wide
        t = at @ across
        share = np.cumsum(rng.dirichlet(np.full(many_locks, 2.5)))[:-1]
        own = np.searchsorted(np.quantile(t, share), t)
        size = np.bincount(own, minlength=many_locks)
        heart = np.stack([np.bincount(own, path[sheet, i, c], many_locks) / np.maximum(size, 1) for i in range(44) for c in range(3)], 1).reshape(many_locks, 44, 3)
        middle = path[sheet].mean(0)
        go = np.clip((s - 0.28) / 0.30, 0, 1)
        heart = middle + (heart - middle) * (1 + 0.3 * go)[None, :, None]
        draw = (0.88 * np.clip((s - 0.26) / 0.42, 0, 1) ** 0.75)[None] * rng.uniform(0.85, 1.0, (many_locks, 1))[own]
        path[sheet] += (heart[own] - path[sheet]) * draw[..., None]
        print("one dusen tutam", n_side, len(sheet), "cizgi", np.sort(size)[::-1].tolist())
    for k in range(3, 44):  # and they still lie on her, not in her
        g, i = tree.query(path[:, k], workers=-1)
        gap = np.einsum("ij,ij->i", path[:, k] - tc[i], tn[i])
        low = (gap < 0.0016) & (g < 0.02)
        path[low, k] += (tn[i] * (0.0016 - gap)[:, None])[low]
    own_face = stuck(co, nor, clean, rng)
    path, ahead, wet = np.concatenate([path, own_face]), np.concatenate([ahead, np.ones(len(own_face), bool)]), np.concatenate([wet, np.full(len(own_face), 0.97)])
    contact = np.concatenate([contact, np.zeros((len(own_face), 44))])
    # hairs round each line
    many = 70
    g, i = tree.query(path.reshape(-1, 3), workers=-1)
    face = tn[i].reshape(path.shape)
    way = unit(np.gradient(path, axis=1))
    across = unit(np.cross(face, way))
    up = np.cross(way, across)
    near_root = cKDTree(co[scalp])
    # towards the hairline the hair thins out: as dense to its edge as on her crown it ended in one hard line, a wig's
    edge = np.concatenate([above_line(clean[line])[~face_hit], np.full(len(own_face), 0.02)])
    hairs, tone = [], []
    e = np.clip(s / 0.13, 0, 1)
    e = e * e * (3 - 2 * e)
    for k in range(len(path)):
        loose_one = k >= len(path) - len(own_face)
        around = scalp[near_root.query(path[k, 0], k=12 if loose_one else 90)[1]]
        root = co[rng.choice(around, many)] + rng.normal(0, 0.0004, (many, 3))
        u, v = np.clip(rng.normal(0, 0.5, many), -1.3, 1.3), np.clip(rng.normal(0, 0.5, many), -1, 1)
        wide = np.interp(s, (0, 0.2, 0.6, 1), (0.0034, 0.0030, 0.0027, 0.0022)) * (1.15 - 0.3 * wet[k]) * (1 + 1.8 * contact[k]) * (0.42 if loose_one else 1.0)
        # wet, the hairs of a lock gather in three to six small points, each its own way and length
        nc = int(rng.integers(3, 7))
        own = rng.integers(0, nc, many)
        at = np.sort(rng.uniform(-1.1, 1.1, nc))[own]
        drift = (rng.normal(0, 0.0024, (nc, 1)) * np.sin(rng.uniform(0, 6.28, (nc, 1)) + rng.uniform(3, 9, (nc, 1)) * s))[own]
        gather = (np.clip((s - 0.08) / 0.55, 0, 1) ** 0.7 * 0.92 * (1 - 0.7 * contact[k]))[None] * rng.uniform(0.75, 1.0, (nc, 1))[own]
        stray = rng.normal(0, 0.0006, (many, 1)) + np.where(rng.random((many, 1)) < 0.025, rng.normal(0, 0.004, (many, 1)), 0)
        loose = np.abs(stray) > 0.002  # a few dry ones keep out of the points
        gather = np.where(loose, gather * 0.15, gather)
        a = (u[:, None] * (1 - gather) + at[:, None] * gather * 0.8) * wide + drift + stray * np.sin(rng.uniform(0, 6.28, (many, 1)) + rng.uniform(2, 7, (many, 1)) * s)
        b = v[:, None] * np.minimum(wide * 0.30, 0.0009) * (1 - 0.7 * gather) + np.abs(stray) * 0.3 * s
        ribbon = path[k] + a[..., None] * across[k] + b[..., None] * up[k]
        q = root[:, None] + (path[k] - path[k, 0])[None]
        hair = q * (1 - e)[None, :, None] + ribbon * e[None, :, None]
        point = (1 - rng.beta(1.2, 6, nc) * (0.22 if ahead[k] else 0.10))[own]
        cut = point * (1 - rng.beta(1.0, 3.5, many) * 0.09)  # a point: its middle hairs the longest
        cut = np.where(rng.random(many) < np.interp(edge[k], (0.0, 0.004, 0.012), (0.75, 0.45, 0.0)), 0.0004, cut)
        for j in range(many):  # not all end at one place
            for c in range(3):
                hair[j, :, c] = np.interp(s * cut[j], s, hair[j, :, c])
        hairs.append(hair)
        tone.append(np.clip(rng.normal(0.35, 0.2, many), 0, 1))
    hairs = np.concatenate(hairs)
    # the short ones at the hairline
    rim = np.flatnonzero((clean[:, 2] > 1.50) & (over > -0.0075) & (over < 0.010) & (azimuth(clean) < np.where(clean[:, 0] < PART, 118, 80)) & (np.abs(clean[:, 0]) < 0.0785))
    rim = rng.choice(rim, 5200, p=(x := np.clip((over[rim] + 0.0085) / 0.010, 0.02, 1) ** 1.6) / x.sum())
    fine, p, q = [co[rim] - nor[rim] * 0.0002], co[rim], clean[rim]
    long = rng.uniform(0.008, 0.030, len(rim)) * np.interp(over[rim], (-0.006, 0.003), (0.45, 1))
    lean, curl = rng.normal(0, 0.16, (len(rim), 3)), rng.normal(0, 0.5, (len(rim), 3))
    for k in range(10):
        az, side = np.radians(azimuth(q)), np.where(q[:, 0] < PART, -1.0, 1.0)
        comb = unit(np.stack([side * np.cos(az) * 0.9, np.sin(az) + 0.25, 0.55 - 0.9 * np.sin(az)], 1)) @ R.T
        new = p + unit(comb + lean + curl * (k / 10)) * (long / 10)[:, None]
        _, i = tree.query(new, workers=-1)
        p = new + tn[i] * (0.00015 + 0.0010 * (k / 10) ** 2 - np.einsum("ij,ij->i", new - tc[i], tn[i]))[:, None]
        q = clean[upper][i]
        fine.append(p)
    fine = np.stack(fine, 1)
    # the skin under the hair: dark with roots, open along the parting
    shade = np.clip((over - 0.001) / 0.018, 0, 1) * (clean[:, 2] > 1.45) * (np.abs(clean[:, 0]) < 0.0790)
    shade *= 1 - 0.85 * np.exp(-((clean[:, 0] - PART) / 0.0011) ** 2) * (clean[:, 1] < 0.004)
    np.savez(to, sac=hairs.astype(np.float32), ton=np.concatenate(tone).astype(np.float32), ince=fine.astype(np.float32), ince_kalin=np.interp(over[rim], (-0.006, 0.003), (0.35, 1)).astype(np.float32), golge=shade.astype(np.float32), yol=path.astype(np.float32))
    print(hairs.shape, fine.shape, "boy", np.round(np.percentile(np.sum(np.linalg.norm(np.diff(path, axis=1), axis=2), 1), (5, 50, 95)), 3), round(time.time() - began, 1), "s")


if __name__ == "__main__":
    main(*sys.argv[1:4])
