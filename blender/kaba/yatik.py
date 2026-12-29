"""Reed that a storm has laid flat (user, 2026-12-27: what lies has its place from physics, never from the eye).

A standing bunch turned on its side hangs in the air. Here every plant of it comes down by itself: its stalk is an elastic rod that lies on the ground, on
the water and on the stalks that came down before it, and bridges the hollows between them as far as its own stiffness carries its weight; its leaves lie on
all that, and its head is pressed flat by its own weight.
"""
import math

import numpy as np

CELL = 0.01
STEP = 0.02  # along a stalk
WALL = 0.8  # a dead reed is a tube: how much of its thickness is hollow
STIFF, HEAVY = 8.0e9, 900.0 * 9.81  # of its wall, soaked: newtons per square metre, newtons per cubic metre
SOFT = 3.0e4  # newtons per metre and metre of depth: how the mud gives way


class Pile:
    """How high the ground reaches and all that lies on it, to the centimetre. ground: heights of many points (n x 2)."""
    def __init__(self, x0, x1, y0, y1, ground, cell=CELL):
        self.x0, self.y0, self.ground, self.cell = x0, y0, ground, cell
        self.top = np.full((round((x1 - x0) / cell), round((y1 - y0) / cell)), np.nan, np.float32)
        self.bare = self.top.copy()  # the ground alone

    def cells(self, p):
        i, j = (np.floor((p[..., k] - o) / self.cell).astype(int) for k, o in ((0, self.x0), (1, self.y0)))
        return np.clip(i, 0, self.top.shape[0] - 1), np.clip(j, 0, self.top.shape[1] - 1)

    def at(self, p):
        i, j = self.cells(p)
        new = np.isnan(self.top[i, j])
        if new.any():
            i_, j_ = np.unique(np.stack([i[new], j[new]]), axis=1)
            self.top[i_, j_] = self.bare[i_, j_] = self.ground((np.stack([i_, j_], -1) + 0.5) * self.cell + (self.x0, self.y0))  # the same whoever asks first
        return self.top[i, j]

    def below(self, p):
        self.at(p)
        return self.bare[self.cells(p)]

    def put(self, p, high):
        self.at(p)
        i, j = self.cells(p)
        np.maximum.at(self.top, (i, j), high)


def resting(bears, step, stiff, load):
    """How an elastic rod lies on what bears it: heights every `step` metres; stiff: its stiffness (N m2), load: its weight (N/m), at each of them.
    The least of its bending and of its weight; where it touches, the mud holds it, where it does not, nothing does."""
    n = len(bears)
    i, bow = np.arange(n - 2), np.zeros((n - 2, n))
    bow[i, i], bow[i, i + 1], bow[i, i + 2] = 1, -2, 1
    bend, k, load = bow.T @ (bow * (stiff[1:-1] / step ** 3)[:, None]), SOFT * step, np.broadcast_to(load, n) * step
    z = bears - load / k
    for _ in range(120):
        push = bend @ z + load + k * np.minimum(z - bears, 0)
        if np.abs(push).max() < 1e-4 * load.max():
            break
        go = np.linalg.solve(bend + np.diag(k * (z < bears) + 1e-6), -push)
        rest, more = go @ (bend @ z + load), go @ bend @ go
        lo, hi = 0.0, 1.0
        for _ in range(40):  # as far that way as it still sinks
            far = (lo + hi) / 2
            lo, hi = (far, hi) if rest + far * more + k * (go @ np.minimum(z + far * go - bears, 0)) < 0 else (lo, far)
        z = z + (1.0 if lo > 0.999999 else lo) * go
    return z


def plants(me):
    """A bunch taken apart again: of every plant the points of its stalk, of its leaves and of its head (kamis_yap.py added them one after another)."""
    f = np.empty((len(me.polygons), 3), np.int32)
    me.polygons.foreach_get("vertices", f.ravel())
    kind = np.empty(len(f), np.int32)
    me.polygons.foreach_get("material_index", kind)
    low, high = f.min(1), f.max(1)
    out, first = [], 0
    for k in range(1, len(f) + 1):
        if k < len(f) and kind[k] == kind[k - 1] and (kind[k] > 1 or low[k] <= high[first:k].max()):
            continue
        part = np.arange(low[first:k].min(), high[first:k].max() + 1)
        if kind[first] == 0:
            out.append((part, [], []))
        else:
            out[-1][1 if kind[first] == 1 else 2].append(part)
        first = k
    return out


def headings(p, way, side):
    """The way a line of points runs when it is laid flat: it keeps its lengths and its bends, all to one side."""
    d = np.diff(p, axis=0)
    long = np.linalg.norm(d, axis=1)
    d /= long[:, None]
    return long, way + side * np.concatenate([[0], np.cumsum(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)))])


def run(foot, long, way):
    return foot + np.concatenate([[[0, 0]], np.cumsum(long[:, None] * np.stack([np.cos(way), np.sin(way)], -1), 0)])


def felled(me, place, way, size, pile, rnd):
    """A copy of the bunch `me`, its foot at `place`, laid down towards `way` (radians) on the pile, in the pile's own frame."""
    v = np.empty((len(me.vertices), 3))
    me.vertices.foreach_get("co", v.ravel())
    v, new = v * size, np.empty((len(me.vertices), 3))
    new[:] = (*place, float(pile.at(np.array([place], float))[0]))  # a scan's loose points belong to nothing
    for stalk, leaves, heads in plants(me):
        ring = v[stalk].reshape(-1, 6, 3)
        c = ring[:, :5].mean(1)
        r = np.linalg.norm(ring[:, 0] - c, axis=1)
        long, turn = headings(c, way + rnd.gauss(0, 0.11), rnd.choice((-1, 1)))
        plan = run(np.array(place) + 0.9 * c[0, :2], long, turn)
        s = np.concatenate([[0], np.cumsum(long)])
        head = [v[h] for h in heads]
        end = (c[-1] - c[-2]) / long[-1]
        reach = max((float(((h - c[-1]) @ end).max()) for h in head), default=0.0)
        if reach:
            plan = np.concatenate([plan, plan[-1:] + reach * np.array([[math.cos(turn[-1]), math.sin(turn[-1])]])])
            s = np.append(s, s[-1] + reach)
        fine = np.linspace(0, s[-1], max(5, round(s[-1] / STEP)))
        step = fine[1]
        thick = np.interp(fine, s[:len(r)], r)
        over = np.stack([np.interp(fine, s, plan[:, k]) for k in (0, 1)], -1)
        weight = HEAVY * math.pi * thick ** 2 * (1 - WALL ** 2) + np.where(fine > s[len(r) - 1], 0.30, 0.08)  # its leaves, and at the end its soaked head
        rod = resting(pile.at(over) + thick, step, STIFF * math.pi / 4 * thick ** 4 * (1 - WALL ** 4), weight)
        axis = np.concatenate([plan[:len(r)], np.interp(s[:len(r)], fine, rod)[:, None]], 1)
        ahead = np.gradient(axis, axis=0)
        ahead /= np.maximum(np.linalg.norm(ahead, axis=1), 1e-6)[:, None]
        across = np.stack([-ahead[:, 1], ahead[:, 0], np.zeros(len(ahead))], -1)
        across /= np.maximum(np.linalg.norm(across, axis=1), 1e-6)[:, None]
        up = np.cross(ahead, across)
        a = np.linspace(0, 2 * math.pi, 6)
        new[stalk] = (axis[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * across[:, None] + np.sin(a)[None, :, None] * up[:, None])).reshape(-1, 3)
        dense = np.linspace(0, s[len(r) - 1], round(s[len(r) - 1] / 0.005))
        pile.put(np.stack([np.interp(dense, s, plan[:, k]) for k in (0, 1)], -1), np.interp(dense, fine, rod + thick))
        hand = rnd.choice((-1, 1))
        for part in leaves:
            g = v[part].reshape(-1, 3, 3)
            p, wide = (g[:, 0] + g[:, 2]) / 2, np.linalg.norm(g[:, 2] - g[:, 0], axis=1) / 2
            deep = np.linalg.norm(p - g[:, 1], axis=1)
            at = min(s[len(r) - 1], float(s[np.linalg.norm(c - p[0], axis=1).argmin()] + rnd.uniform(-0.08, 0.08)))
            hand = -hand
            lengths = np.linalg.norm(np.diff(p, axis=0), axis=1)
            t = np.linspace(0, 1, len(lengths))
            course = np.interp(at, s[:len(turn)], turn) + hand * rnd.uniform(0.35, 1.05) * (1 - 0.5 * t) + rnd.uniform(-0.5, 0.5) * t
            flat = run(np.array([np.interp(at, s, plan[:, k]) for k in (0, 1)]), lengths, course)
            tilt = rnd.gauss(0, 0.35) + rnd.uniform(-0.5, 0.5) * np.linspace(0, 1, len(p))
            q = np.concatenate([[0], np.cumsum(lengths)])
            fine_ = np.linspace(0, q[-1], max(6, round(q[-1] / CELL)))
            on = np.stack([np.interp(fine_, q, flat[:, k]) for k in (0, 1)], -1)
            square = np.stack([-np.interp(fine_, q, np.append(np.sin(course), math.sin(course[-1]))), np.interp(fine_, q, np.append(np.cos(course), math.cos(course[-1])))], -1)
            w, keel = np.interp(fine_, q, wide), rnd.choice((-1, 1))
            bears = np.max([pile.at(on + e * w[:, None] * square) for e in (-0.8, 0.0, 0.8)], 0)
            lift = np.interp(fine_, q, np.abs(np.sin(tilt)) * wide + (deep if keel < 0 else 0)) + 0.0006
            high = resting(bears + lift, fine_[1], np.full(len(fine_), 6e-4), 0.03)
            z = np.interp(q, fine_, high)
            way_ = np.append(course, course[-1])
            edge = np.stack([-np.sin(way_) * np.cos(tilt), np.cos(way_) * np.cos(tilt), np.sin(tilt)], -1) * wide[:, None]
            middle = np.concatenate([flat, z[:, None]], 1)
            new[part] = np.stack([middle - edge, middle + (0, 0, 1) * (keel * deep)[:, None], middle + edge], 1).reshape(-1, 3)
            pile.put(on, high + 0.0005)
        for part, h in zip(heads, head, strict=True):
            side = np.cross(end, (0.31, 0.95, 0.05))
            side /= np.linalg.norm(side)
            along, out, over_ = (h - c[-1]) @ end, (h - c[-1]) @ side, (h - c[-1]) @ np.cross(end, side)
            on = np.array([math.cos(turn[-1]), math.sin(turn[-1])])
            where = plan[len(r) - 1] + along[:, None] * on + 1.15 * out[:, None] * (-on[1], on[0])
            z = np.maximum(np.interp(s[len(r) - 1] + along, fine, rod) + 0.40 * over_, pile.below(where) + 0.001)  # its twigs hang down between the stalks
            new[part] = np.concatenate([where, z[:, None]], 1)
            pile.put(where, z)
    copy = me.copy()
    copy.vertices.foreach_set("co", new.astype(np.float32).ravel())
    copy.update()
    return copy
