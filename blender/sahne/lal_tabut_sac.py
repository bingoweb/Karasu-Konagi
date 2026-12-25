"""Lâl's wet hair let fall in the coffin: it lies on her gown and on the black water, and comes up with her.

Combed (varlik/lal_sac_yap.py) it hangs as on a standing woman and only rode on her head: lying, it went through her back
and the boards; sitting, it stood off the gown like cords. Here the 1677 lines it was combed along are let fall as
strands that cannot stretch, over her skin and the fallen gown, frame by frame; the 117390 hairs then follow their line.
Used by lal_tabut.py (`sac`, `gece`)."""
from itertools import pairwise

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

STEPS = 4  # in a frame
CALM = 90  # frames it is given to come to rest while she lies still
SWEPT = (45, 9.0, 4.0)  # what hung down her back is drawn out from under her to both sides first, for so many of them, so hard
# sideways and towards her feet: left under her it crumpled into a ball behind her neck, thick as a fur collar
G, FPS = 9.81, 25.0
OFF = (0.0045, 0.0090)  # how far off the cloth its lines lie, the lowest and the highest: it has a thickness, and the velvet
LEAST = (0.0036, 0.0062)  # stands 3.2 mm off the surface that fell; and its single hairs, at the least
HELD = (1.41, 1.47)  # above her jaw it sticks to her head as it was combed; below, it is free (heights as she stands)
STICK = (1.2, 0.0016)  # wet, it stays where it touched: it slides only when pulled along the cloth by more than so many times
# what presses it on, and this much (metres a step): sliding freely, the locks on her breast all ran off behind her
LOCKS, THICK = 90, (0.024, 0.009)  # wet, it hangs together in so many locks, no line further from the middle of its own than
# this, below her jaw and at its end (each line alone, it lay on her like cobweb)
ROUND = 0.0065  # no hair of a line lies further from it than this, once it hangs free: the few combed loose, up to a
# centimetre out, stood round the falling lock like fur
FAST = 0.020  # nor does it ever move further than this in a step, two metres a second
MANY = 70  # hairs to a line (lal_sac_yap.py)


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _locks(path):
    """Which lock each combed line belongs to: those that hang side by side half way down and at their ends."""
    at = np.concatenate([path[:, 22], path[:, 36]], 1)
    mid = at[np.random.default_rng(31).choice(len(at), LOCKS, replace=False)]
    for _ in range(12):
        which = np.argmin(((at[:, None] - mid[None]) ** 2).sum(2), 1)
        many = np.bincount(which, minlength=LOCKS)
        mid = np.where(many[:, None] > 0, np.stack([np.bincount(which, v, LOCKS) for v in at.T], 1) / np.maximum(many, 1)[:, None], mid)
    return which


class Ground:
    """What it falls on at one moment: a surface, and how far each of its faces has moved since the moment before."""

    def __init__(self, co, quads, before=None):
        self.tree = BVHTree.FromPolygons(co.tolist(), quads.tolist())
        self.moved = (co - (co if before is None else before))[quads].mean(1)

    def under(self, p, reach=0.07):
        """For each point the nearest place on it, the way out of it there, its movement, and whether it lies straight
        under the point (past an open edge of the cloth it does not: hair on her neck was pushed off by the neckline)."""
        at, out, face = np.zeros_like(p), np.zeros_like(p), np.zeros(len(p), int)
        near = np.zeros(len(p), bool)
        find = self.tree.find_nearest
        for i, q in enumerate(p.tolist()):
            c, n, f, _ = find(q, reach)
            if c is not None:
                at[i], out[i], face[i], near[i] = c, n, f, True
        gap = p - at
        high = np.einsum("ij,ij->i", gap, out)
        near &= np.abs(high) >= 0.7 * np.linalg.norm(gap, axis=1) - 1e-5
        return at, out, self.moved[face] * near[:, None], near


def fall(path, head, grounds, frames, box):
    """path: the combed lines (k, n, 3) as she stands; head(f): her head's place then, 4 x 4; grounds(f, before): her skin
    and her gown at frame f (half frames too); box(p): p kept in the coffin and on its water, but for the points told to lie under her. The lines at every frame."""
    k, n, _ = path.shape
    rng = np.random.default_rng(23)
    off = rng.uniform(*OFF, k)[:, None]
    long = np.linalg.norm(np.diff(path, axis=1), axis=2)
    hold = np.minimum.accumulate(np.clip((path[..., 2] - HELD[0]) / (HELD[1] - HELD[0]), 0, 1), axis=1)
    hold[:, :3] = 1.0
    hold = (hold * hold * (3 - 2 * hold))[..., None]
    free = np.flatnonzero(hold.ravel() < 0.999)
    which = _locks(path)
    many = np.maximum(np.bincount(which, minlength=LOCKS), 1)[:, None, None]
    back, side = path[:, 30, 1] >= -0.07, np.where(path[:, 0, 0] < 0.011, -1.0, 1.0)
    wide = np.interp(np.arange(n), (10, n - 1), THICK)

    def carried(f):
        m = head(f)
        return path @ m[:3, :3].T + m[:3, 3]

    p = carried(frames[0])
    old, touch = p.copy(), np.zeros((k, n), bool)
    dt2 = (1 / FPS / STEPS) ** 2
    kept = []

    loose = 1 - hold[..., 0]
    ends = [(slice(a, n - 1, 2), slice(a + 1, n, 2)) for a in (0, 1)]
    shares = [(loose[:, a] / np.maximum(loose[:, a] + loose[:, b], 1e-9), loose[:, b] / np.maximum(loose[:, a] + loose[:, b], 1e-9)) for a, b in ends]

    def fixed(p):
        """Its length kept: first both ends of every piece give way alike, then what little is left is made up from the root
        down. (Only from the root down, each piece threw the next one on: rising at half a metre a second, the ends of her
        hair flew at six and stood out level behind her.)"""
        for _ in range(8):
            for (a, b), (wa, wb) in zip(ends, shares):
                way = p[:, b] - p[:, a]
                far = np.linalg.norm(way, axis=2)
                way *= ((far - long[:, a]) / np.maximum(far, 1e-9))[..., None]
                p[:, a] += way * wa[..., None]
                p[:, b] -= way * wb[..., None]
        for i in range(1, n):
            p[:, i] = p[:, i - 1] + _unit(p[:, i] - p[:, i - 1]) * long[:, i - 1, None]
        return p

    def together(p):
        mid = np.zeros((LOCKS, n, 3))
        np.add.at(mid, which, p)
        away = p - (mid / many)[which]
        far = np.linalg.norm(away, axis=2)
        # but where a shoulder has parted the lock it stays parted: drawn towards a middle that hung in the air between,
        # its hairs stood out level behind her
        near = np.clip((0.09 - far) / 0.04, 0, 1)
        return p - away * (0.3 * near * np.maximum(1 - wide / np.maximum(far, 1e-9), 0) * (1 - hold[..., 0]))[..., None]

    def below_jaw(p, m):
        """No free point of it rises past her jaw, up over her face or her head."""
        q = (p - m[:3, 3]) @ m[:3, :3]
        over = np.maximum(q[..., 2] - HELD[1], 0) * (hold[..., 0] < 0.999)
        return p - over[..., None] * m[:3, 2]

    def step(f, before, pull, p, old, touch, half, slides=0.0):
        planes = []
        for g in grounds(f, before):
            at, out, moved, near = (np.zeros((k * n, *v.shape[1:]), v.dtype) for v in (np.zeros((1, 3)), np.zeros((1, 3)), np.zeros((1, 3)), np.zeros(1, bool)))
            at[free], out[free], moved[free], near[free] = g.under(p.reshape(-1, 3)[free])
            planes.append([v.reshape(k, n, *v.shape[1:]) for v in (at, out, moved, near)])
        # what lies on her goes with her
        carry = np.zeros_like(p)
        for at, _, moved, near in planes:
            close = near & touch & (np.linalg.norm(p - at, axis=2) < 0.02)
            carry[close] = moved[close]
        p, old = p + carry, old + carry
        goal = carried(f)
        below = np.any([near & (out[..., 2] < -0.2) for _, out, _, near in planes], 0)  # under her back
        for _ in range(half):
            now = p + (p - old) * 0.97 + pull * dt2
            old = p
            p = now + (goal - now) * hold
            p[:, 1:-1] += 0.12 * (1 - hold[:, 1:-1]) * (0.5 * (p[:, 2:] + p[:, :-2]) - p[:, 1:-1])
            p = together(p)
            p = below_jaw(fixed(p), head(f))
            p = box(p, below)
            touch = np.zeros((k, n), bool)
            for at, out, _, near in planes:
                high = np.einsum("...j,...j", p - at, out)
                push = np.where(near & (high < off), off - high, 0) * (1 - hold[..., 0])
                p = p + out * push[..., None]
                on = near & (high < off + 0.003)
                touch |= on
                went = p - old
                along = went - out * np.einsum("...j,...j", went, out)[..., None]
                far = np.linalg.norm(along, axis=2)
                kept_back = np.minimum(1, (STICK[0] * push + STICK[1]) / np.maximum(far, 1e-9)) * on * (1 - hold[..., 0]) * (1 - slides)
                p = p - along * kept_back[..., None]
            p = fixed(p)  # what held it back stretched it; its length comes first, and then that it is not in her
            for at, out, _, near in planes:
                high = np.einsum("...j,...j", p - at, out)
                p = p + out * (np.where(near & (high < off), off - high, 0) * (1 - hold[..., 0]))[..., None]
            old = np.where(touch[..., None], p - (p - old) * 0.25, old)
            went = p - old
            old = p - went * np.minimum(1, FAST / np.maximum(np.linalg.norm(went, axis=2), 1e-9))[..., None]
        return p, old, touch

    down, feet = np.array([0, 0, -G]), np.array([0, -G, 0])
    for i in range(CALM):  # as if she had been laid down just now: the pull turns from her feet to her back
        go = min(i / 35, 1.0)
        pull, swept = np.broadcast_to(feet * (1 - go) + down * go, p.shape), i < SWEPT[0]
        if swept:
            pull = np.where(back[:, None, None], np.stack([side * SWEPT[1], 0 * side - SWEPT[2], 0 * side - 1.0], 1)[:, None], pull)
        p, old, touch = step(frames[0], None, pull, p, old, touch, STEPS, back[:, None] * 1.0 * swept)
        if i % 10 == 9:
            print("SAC durulma", i + 1, "adim basina mm p50/p99", np.round(np.percentile(np.linalg.norm(p - old, axis=2) * 1000, (50, 99)), 2), "yatan", round(float(touch.mean()), 2), flush=True)
    kept.append(p.astype(np.float32))
    for a, b in pairwise(frames):
        p, old, touch = step((a + b) / 2, a, down, p, old, touch, STEPS // 2)
        p, old, touch = step(b, (a + b) / 2, down, p, old, touch, STEPS // 2)
        kept.append(p.astype(np.float32))
        if b % 10 == 0 or b == frames[-1]:
            stretch = np.linalg.norm(np.diff(p, axis=1), axis=2) / long
            print("SAC", b, "adim basina mm p50/p99", np.round(np.percentile(np.linalg.norm(p - old, axis=2) * 1000, (50, 99)), 2), "yatan", round(float(touch.mean()), 2), "uzama p99", round(float(np.percentile(stretch, 99)), 3), flush=True)
    return np.array(kept)


def follow(hairs, path, now, turn, grounds):
    """Every hair (k * MANY, n, 3) round its line: the line's own way round is kept, turned with it, and none goes into the
    cloth under it."""
    k, n, _ = path.shape
    now = now.astype(float)
    free = 0.5 * np.clip((HELD[1] - path[:, 6:-1, 2]) / 0.03, 0, 1)[..., None]  # on her head and face it lies as it was laid
    for _ in range(4):  # its small kinks, where it caught on the cloth, threw the hairs round it about
        now[:, 6:-1] += free * (0.5 * (now[:, 7:] + now[:, 5:-2]) - now[:, 6:-1])
    a, b = _unit(np.gradient(path, axis=1)) @ turn.T, _unit(np.gradient(now, axis=1))
    axis, c = np.cross(a, b), np.einsum("...j,...j", a, b)[..., None]
    out = np.empty(hairs.shape, np.float32)
    planes = []
    for g in grounds:
        at, up, _, near = g.under(now.reshape(-1, 3))
        planes.append((at.reshape(k, 1, n, 3), up.reshape(k, 1, n, 3), near.reshape(k, 1, n)))
    lie = np.random.default_rng(29).uniform(*LEAST, (k, MANY, 1))
    for s in range(0, k, 100):
        e = min(s + 100, k)
        v = (hairs[s * MANY:e * MANY].reshape(e - s, MANY, n, 3) - path[s:e, None]) @ turn.T
        x, d = axis[s:e, None], c[s:e, None]
        x = np.broadcast_to(x, v.shape)
        v = v * d + np.cross(x, v) + x * (np.einsum("...j,...j", x, v)[..., None] / (1 + np.maximum(d, -0.95)))
        far = np.linalg.norm(v, axis=3)
        most = np.where(np.arange(n) < 8, 1.0, ROUND)
        q = now[s:e, None] + v * np.minimum(1, most / np.maximum(far, 1e-9))[..., None]
        for at, up, near in planes:
            high = np.einsum("...j,...j", q - at[s:e], up[s:e])
            q = q + up[s:e] * np.where(near[s:e] & (high < lie[s:e]) & (high > -0.03), lie[s:e] - high, 0)[..., None]
        out[s * MANY:e * MANY] = q.reshape(-1, n, 3)
    return out


def put(name, points):
    """The hairs of an object set where they lie in the scene, no longer carried by her head."""
    ob = bpy.data.objects[name]
    ob.parent = None
    ob.matrix_world.identity()
    ob.data.points.foreach_set("position", points.astype(np.float32).ravel())
    ob.data.update_tag()
