"""A real human skeleton (varlik/iskelet.npz, Blender Studio, CC0) laid inside one of figur.py's bodies, joint on
joint, and the skin drawn over it: what is left of somebody when the flesh is gone.

    bones, tris = lay(figure)                       # posed with the body
    move = draw_in(v, n, figure, bones, tris, 1.0)  # how far each point of the skin moves along its normal
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from sahne.figur import aim
from sahne.ortak import smooth_step

SPINE = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01")
UNDER = 0.0045  # skin over bone


@lru_cache(maxsize=1)
def _asset():
    with np.load(Path(__file__).resolve().parent / "varlik/iskelet.npz") as d:
        return d["co"].astype(np.float64), d["tris"], d["part"], [str(p) for p in d["parts"]]


def _ends(points):
    """The middles of the upper and the lower end of a long bone."""
    z = points[:, 2]
    size = np.ptp(z)
    return points[z > z.max() - 0.10 * size].mean(axis=0), points[z < z.min() + 0.06 * size].mean(axis=0)


def _smooth(values, rounds):
    for _ in range(rounds):
        values = np.concatenate([values[:1], (values[:-2] + 2 * values[1:-1] + values[2:]) / 4, values[-1:]])
    return values


def lay(figure):
    """The skeleton fitted to the figure at rest, then posed as figure.pose() left it: (points, triangles)."""
    co, tris, part, names = _asset()
    at = {b: figure.start[k] for k, b in enumerate(figure.bones)}
    at["lowerarm_end_l"], at["lowerarm_end_r"] = at["hand_l"], at["hand_r"]
    out, weights = co.copy(), np.zeros((len(co), len(figure.bones)))
    of = {n: part == k for k, n in enumerate(names)}
    # The trunk: height by the hip and the shoulder joints, breadth and depth by the body's own outline.
    head_of = {s: _ends(co[of[f"upperarm_{s}"]])[0] for s in "lr"}
    femur = {s: co[of[f"thigh_{s}"]] for s in "lr"}
    hip_of = {s: f[(np.abs(f[:, 0]) < np.abs(f[:, 0]).min() + 0.02)].mean(axis=0) for s, f in femur.items()}
    z = np.array([(hip_of["l"][2] + hip_of["r"][2]) / 2, (head_of["l"][2] + head_of["r"][2]) / 2])
    to = np.array([(at["thigh_l"][2] + at["thigh_r"][2]) / 2, (at["upperarm_l"][2] + at["upperarm_r"][2]) / 2])
    trunk = of["trunk"] | of["clavicle_l"] | of["clavicle_r"]
    t = co[trunk].copy()
    t[:, 2] = to[0] + (t[:, 2] - z[0]) * (to[1] - to[0]) / (z[1] - z[0])
    own = figure.weights[:, [figure.bones.index(b) for b in SPINE]].sum(axis=1) > 0.7
    body = figure.rest[own]
    inner = co[trunk]
    ribs = (part[trunk] == names.index("trunk"))
    levels = np.arange(t[:, 2].min(), t[:, 2].max(), 0.02)
    wide, deep, shift = [], [], []
    for h in levels:
        b, s = t[ribs & (np.abs(t[:, 2] - h) < 0.02)], body[np.abs(body[:, 2] - h) < 0.02]
        if len(b) < 8 or len(s) < 8:
            wide.append(wide[-1] if wide else 1.0), deep.append(deep[-1] if deep else 1.0), shift.append(shift[-1] if shift else 0.0)
            continue
        mid_b, mid_s = b[np.abs(b[:, 0]) < 0.02], s[np.abs(s[:, 0]) < 0.03]
        reach_b, reach_s = np.abs(b[:, 0]).max(), np.abs(s[:, 0]).max() - UNDER - 0.004
        wide.append(np.clip(reach_s / reach_b, 0.82, 1.04) if reach_b > 0.07 else 1.0)
        back = mid_s[:, 1].max() - UNDER - 0.002 if len(mid_s) else 0.0
        back_b = mid_b[:, 1].max() if len(mid_b) else b[:, 1].max()
        size_b, size_s = np.ptp(b[:, 1]), np.ptp(s[:, 1]) - 2 * UNDER - 0.008
        deep.append(np.clip(size_s / size_b, 0.85, 1.08) if size_b > 0.13 else 1.0)
        shift.append(back - back_b * deep[-1])
    wide, deep, shift = (_smooth(np.array(a), 6) for a in (wide, deep, shift))
    t[:, 0] *= np.interp(t[:, 2], levels, wide)
    t[:, 1] = t[:, 1] * np.interp(t[:, 2], levels, deep) + np.interp(t[:, 2], levels, shift)
    out[trunk] = t
    # The limbs: every bone from its joint to the next.
    for limb, end in (("upperarm", "lowerarm"), ("lowerarm", "hand"), ("thigh", "calf"), ("calf", "foot")):
        for s in "lr":
            mine = of[f"{limb}_{s}"]
            top, low = _ends(co[mine])
            if limb == "thigh":
                top = hip_of[s]
            a, b = at[f"{limb}_{s}"], at[f"{end}_{s}"]
            turned = aim(low - top, b - a)
            along = (b - a) / np.linalg.norm(b - a)
            p = (co[mine] - top) @ turned.T
            far = p @ along
            out[mine] = a + p + np.outer(far * (np.linalg.norm(b - a) / np.linalg.norm(low - top) - 1), along)
            weights[mine, figure.bones.index(f"{limb}_{s}")] = 1.0
    # Spine and ribs go with the skin nearest to them, shoulder blades with the collar bones.
    tree = KDTree(len(body))
    for k, p in enumerate(body):
        tree.insert(p, k)
    tree.balance()
    share = figure.weights[own][:, [figure.bones.index(b) for b in SPINE]]
    cells, back = np.unique(np.round(out[of["trunk"]] / 0.02).astype(int), axis=0, return_inverse=True)
    near = np.array([share[[g[1] for g in tree.find_n(c, 16)]].mean(axis=0) for c in cells * 0.02])[back.ravel()]
    rows = np.flatnonzero(of["trunk"])
    weights[rows[:, None], [figure.bones.index(b) for b in SPINE]] = near / near.sum(axis=1, keepdims=True)
    for s in "lr":
        weights[of[f"clavicle_{s}"], figure.bones.index(f"clavicle_{s}")] = 0.75
        weights[of[f"clavicle_{s}"], figure.bones.index("spine_03")] = 0.25
    place = figure.now - np.einsum("kij,kj->ki", figure.rot, figure.start)
    posed = np.einsum("vij,vj->vi", np.einsum("vk,kij->vij", weights, figure.rot), out) + weights @ place
    return posed, tris


def _open(v, n, quads, rounds):
    """1 on open skin, 0 in a fold where skin faces skin (the armpit): there nothing may be drawn in, it would tear."""
    tree = BVHTree.FromPolygons(v.tolist(), quads.tolist())
    shut = np.zeros(len(v))
    for k in range(len(v)):
        hit = tree.ray_cast(Vector(v[k] + n[k] * 0.002), Vector(n[k]), 0.07)
        if hit[0] is not None:
            shut[k] = 1.0 - hit[3] / 0.09
    edges = np.concatenate([quads[:, (a, b)] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
    edges = np.concatenate([edges, edges[:, ::-1]])
    count = np.maximum(np.bincount(edges[:, 0], minlength=len(v)), 1)
    for _ in range(rounds):
        shut = np.maximum(shut * 0.97, np.bincount(edges[:, 0], shut[edges[:, 1]], len(v)) / count)
    return np.clip(1 - 1.8 * shut, 0, 1)


def waste(v, n, quads, figure, bones, tris, lean):
    """The flesh itself gone from the trunk, the hips and the limbs, before anything is laid over them: how far each
    point of the undivided skin sinks towards the nearest bone, eased out so that no joint is left as a knob."""
    tree = BVHTree.FromPolygons(bones.tolist(), tris.tolist())
    w = {b: figure.weights[:, figure.bones.index(b)] for b in figure.bones}
    may = sum(w[b] for b in SPINE[:4]) + 0.4 * w["neck_01"] + sum(w[f"{b}_{s}"] * k for b, k in
              (("clavicle", 0.8), ("upperarm", 1.0), ("lowerarm", 0.75), ("thigh", 1.0), ("calf", 0.7)) for s in "lr")
    flesh = np.array([tree.find_nearest(Vector(p))[3] if m > 0.02 else 0.0 for p, m in zip(v, may, strict=True)])
    seat = np.clip(w["pelvis"] + w["thigh_l"] + w["thigh_r"], 0, 1)  # the seat and the thighs go first
    arm = np.clip(sum(w[f"{b}_{s}"] for b in ("upperarm", "lowerarm") for s in "lr"), 0, 1) * smooth_step(0.6, 1.0, lean)
    move = np.clip((0.62 + 0.24 * seat + 0.26 * arm) * (flesh - 0.010), 0, 0.050 + 0.025 * seat) * np.clip(may, 0, 1)
    edges = np.concatenate([quads[:, (a, b)] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
    edges = np.concatenate([edges, edges[:, ::-1]])
    count = np.maximum(np.bincount(edges[:, 0], minlength=len(v)), 1)
    for _ in range(8):
        move = 0.4 * move + 0.6 * np.bincount(edges[:, 0], move[edges[:, 1]], len(v)) / count
    return -lean * move * (0.25 + 0.75 * _open(v, n, quads, 4))


def _knuckles():
    """The tips of the spine's processes: indices of the skeleton's points, one for each vertebra."""
    co, _, part, names = _asset()
    mid = np.flatnonzero((part == names.index("trunk")) & (np.abs(co[:, 0]) < 0.007))
    z = co[mid, 2]
    low, high = np.percentile(z, 12), z.max()
    tips = []
    for h in np.arange(low, high, 0.004):
        near = mid[np.abs(z - h) < 0.011]
        if len(near):
            k = near[np.argmax(co[near, 1])]
            if abs(co[k, 2] - h) < 0.0025 and (not tips or co[k, 2] - co[tips[-1], 2] > 0.014):
                tips.append(k)
    return np.array(tips)


def draw_in(v, n, quads, figure, bones, tris, lean):
    """Skin drawn over the bones: it lies on them where they come near, and sinks between them. lean: 0 to 1."""
    tree = BVHTree.FromPolygons(bones.tolist(), tris.tolist())
    parts = {b: figure.deep[:, figure.bones.index(b)] for b in figure.bones}
    trunk = sum(parts[b] for b in SPINE[:4]) + parts["clavicle_l"] + parts["clavicle_r"]
    limbs = sum(parts[f"{b}_{s}"] for b in ("upperarm", "lowerarm", "thigh", "calf") for s in "lr")
    may = np.clip(trunk + 0.5 * parts["neck_01"], 0, 1) + 0.40 * limbs
    out, far = 0.025, 0.065
    depth = np.full(len(v), np.nan)
    for k in np.flatnonzero(may > 0.02):
        hit = tree.ray_cast(Vector(v[k] + n[k] * out), Vector(-n[k]), out + far)
        if hit[0] is not None:
            depth[k] = hit[3] - out
    edges = np.concatenate([quads[:, (a, b)] for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))])
    edges = np.concatenate([edges, edges[:, ::-1]])
    count = np.bincount(edges[:, 0], minlength=len(v))
    top = np.where(np.isnan(depth), 9.0, depth)
    for _ in range(7):  # how near the nearest bone round about lies
        low = top.copy()
        np.minimum.at(low, edges[:, 0], top[edges[:, 1]])
        top = low
    move = np.where(np.isnan(depth), top + 0.015, np.minimum(depth, top + 0.015)) - UNDER
    thick = smooth_step(0.050, 0.022, top)  # where flesh is deep the bone does not come through
    move = np.clip(np.where(top > 1, 0.0, move), -0.004, 0.030) * thick
    for rounds, keep in ((4, 0.0), (2, 0.35)):
        fine = move.copy()
        for _ in range(rounds):
            move = 0.4 * move + 0.6 * np.bincount(edges[:, 0], move[edges[:, 1]], len(v)) / np.maximum(count, 1)
        move = (1 - keep) * move + keep * fine
    move = np.where(limbs > trunk, np.clip(move, -0.004, 0.009), move)
    rise = np.zeros(len(v))
    for tip in bones[_knuckles()]:  # the row of knots down the back
        off = v - tip
        rise = np.maximum(rise, np.exp(-(off[:, 0] ** 2 / 0.0095 ** 2 + off[:, 2] ** 2 / 0.0080 ** 2) / 2) * (np.linalg.norm(off, axis=1) < 0.05))
    return -lean * may * move * _open(v, n, quads, 10) + lean * 0.0085 * rise * np.clip(trunk + parts["neck_01"], 0, 1) * (n[:, 1] > 0.2)
