"""The thin smoke over a wick that has just gone out (docs/ODALAR.md, D7: the candles on the resting stones smoke as if somebody had blown them out a breath ago).

Nothing of it is drawn. The wick still glows and warms the air by about a watt; that air goes up in a thread, faster than the night's breeze, and takes with it
the droplets of wax that make it seen. As long as the thread is calm it stands straight; then it begins to swing between the still air on both sides, each swing
wider than the last one, rolls up and is torn. So grains leave the rim of the wick a few hundred times a second, each goes where the air carries it, and all
that have left it in the last seconds are, joined up again, the sheet of smoke one sees: what a stream has carried away from one spot (a streak line).
"""
import math

import numpy as np

WARM = 0.31  # m/s: how fast a watt of warmth lifts a thread of air (a calm plume: root of g Q / (rho c T nu), nearly the same at every height)
LASTS = 3.6  # seconds that a grain is followed: by then it is too thin to be seen
OFTEN = 240  # times a second the rim lets go of its grains
RIM, STRANDS, LAGS = 0.0011, 40, 0.20  # the wick: half as thick as this, at so many places round it; how much slower the rim of the thread goes up than its middle
SWINGS = (1.3, 0.7), (2.1, 1.0), (3.4, 0.45)  # times a second, and how strong next to each other
GROWS, WIDEST = (0.060, 0.0016), 0.036  # over so many metres a swing grows by e, from so many m/s at the wick; no wider than that
EACH = (0.72, 1.35), (-2.0, 0.4)  # no two wicks swing alike: how many times as often, and by what power of e stronger or weaker it begins (so one stands straight much longer)
WHIRLS = ((0.095, 0.034, 22), (0.040, 0.013, 26))  # metres from one to the next, m/s, how many waves make them up: the torn end of it
TEARS = 0.18, 0.60  # metres over the wick between which they set in
FINE = 0.0014  # metres: a cell of the grid
WIDE = 0.0006, 0.0050  # how far a grain's droplets have spread from it at the wick, and when it is as old as LASTS
DENSE = 120.0  # per metre: how thick the smoke is just over the wick
LEANS, NEAR = 0.032, 4.5  # m/s: what leans on it, though no wind blows; from how near one sees it


def unit(rng, n):
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


class Air:
    """The air over one wick: its own warm stream, the breeze that leans on it, its swings, and the whirls that tear it."""

    def __init__(self, seed, breeze):
        rng = np.random.default_rng(seed)
        self.breeze, self.off = np.array(breeze, float), rng.uniform(0, 2 * math.pi, 8)
        self.lean, self.begins = rng.uniform(0, 2 * math.pi, (2, len(SWINGS)))
        self.often, self.first = rng.uniform(*EACH[0]), math.exp(rng.uniform(*EACH[1]))
        self.k, self.a, self.p, self.w = [], [], [], []
        for far, fast, many in WHIRLS:
            k = unit(rng, many) * (2 * math.pi / far) * rng.uniform(0.75, 1.35, (many, 1))
            a = np.cross(k, unit(rng, many))  # across its own way: air is not pressed together
            self.k.append(k)
            self.a.append(a / np.linalg.norm(a, axis=1, keepdims=True) * fast * math.sqrt(2 / many) * 1.25)
            self.p.append(rng.uniform(0, 2 * math.pi, many))
            self.w.append(np.linalg.norm(k, axis=1) * fast * 0.5)
        self.k, self.a, self.p, self.w = (np.concatenate(q) for q in (self.k, self.a, self.p, self.w))

    def __call__(self, p, t, fast=1.0):
        """How fast it goes at these places at that moment, metres from the wick's tip."""
        z = np.maximum(p[:, 2], 0)
        up = WARM * np.sqrt((z + 0.0008) / (z + 0.010)) / (1 + (z / 0.55) ** 2) ** 0.25
        v = np.zeros_like(p)
        v[:, 2] = up * fast
        blows = 1 + 0.45 * math.sin(1.1 * t + self.off[0]) + 0.35 * math.sin(2.7 * t + self.off[1])
        veers = 0.5 * math.sin(0.7 * t + self.off[2]) + 0.35 * math.sin(1.9 * t + self.off[3])
        lean = np.minimum(z / 0.25, 1.6)[:, None] ** 0.6
        c, s = math.cos(veers), math.sin(veers)
        v[:, :2] += lean * blows * np.array((c * self.breeze[0] - s * self.breeze[1], s * self.breeze[0] + c * self.breeze[1]))
        much = np.minimum(self.first * GROWS[1] * np.exp(z / GROWS[0]), WIDEST) * np.exp(-np.maximum(z - 0.30, 0) / 0.25)
        for (often, strong), way, begins in zip(SWINGS, self.lean, self.begins, strict=True):
            now = strong * much * np.sin(2 * math.pi * often * self.often * (t - z / (0.58 * WARM)) + begins)
            v[:, 0] += now * math.cos(way)
            v[:, 1] += now * math.sin(way)
        torn = np.clip((z - TEARS[0]) / (TEARS[1] - TEARS[0]), 0, 1)
        torn = torn * torn * (3 - 2 * torn)
        some = torn > 0
        q = p[some] - np.array((0, 0, 0.72 * WARM * t))  # the whirls are carried up with it
        v[some] += torn[some, None] * (np.cos(q @ self.k.T + self.p - self.w * t) @ self.a)
        return v


def thread(air, now):
    """Where the grains are at that moment that have left the wick since: one row for every time it let go of some, the youngest first."""
    many, dt = round(LASTS * OFTEN), 1 / OFTEN
    turn = np.linspace(0, 2 * math.pi, STRANDS, endpoint=False)
    wide = 0.62 + 0.38 * np.cos(2 * turn + 0.6)  # not a true round: so a swing pulls the thread out into a veil
    rim = np.stack([RIM * wide * np.cos(turn), RIM * wide * np.sin(turn), np.zeros(STRANDS)], 1)
    fast = np.tile(1 - LAGS * wide ** 2, many)
    p = np.empty((many, STRANDS, 3))
    for k in range(many):  # from the oldest to the youngest
        t = now - (many - k) * dt
        p[many - 1 - k] = rim
        old = p[many - 1 - k:].reshape(-1, 3)
        go = fast[:len(old)]
        half = old + 0.5 * dt * air(old, t, go)
        p[many - 1 - k:] = (old + dt * air(half, t + 0.5 * dt, go)).reshape(-1, STRANDS, 3)
    return p


def blurred(f, wide):
    """Spread by so many cells to every side."""
    n = max(1, math.ceil(2.6 * wide))
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / max(wide, 1e-3)) ** 2)
    w = (w / w.sum()).astype(np.float32)
    for axis in range(3):
        out = np.zeros_like(f)
        for k, much in zip(range(-n, n + 1), w, strict=True):
            a, b = [slice(None)] * 3, [slice(None)] * 3
            a[axis], b[axis] = slice(max(k, 0), f.shape[axis] + min(k, 0)), slice(max(-k, 0), f.shape[axis] - max(k, 0))
            out[tuple(a)] += much * f[tuple(b)]
        f = out
    return f


def smoke(seed, breeze, now, high=0.78):
    """The smoke over one wick at that moment: how thick it is, per metre, in cells of FINE, and where the first cell's middle is, from the wick's tip."""
    p = thread(Air(seed, breeze), now)
    ages = 5
    rows = np.array_split(np.arange(len(p) - 1), ages)
    keep = p[..., 2] < high
    lo = np.floor(p[keep].min(0) / FINE - 6) * FINE
    shape = tuple(int(n) for n in np.ceil((p[keep].max(0) - lo) / FINE + 7))
    whole = np.zeros(shape, np.float32)
    # what leaves the wick in one step between two strands: as much as makes a thread of that thickness DENSE at the speed it has there
    grain = DENSE * math.pi * (RIM + 2 * WIDE[0]) ** 2 * 0.35 * WARM / OFTEN / STRANDS / FINE ** 3
    for k, row in enumerate(rows):
        a, b = p[row], p[row + 1]
        c, d = np.roll(a, -1, 1), np.roll(b, -1, 1)
        far = max(1, math.ceil(np.percentile(np.linalg.norm(a - b, axis=2), 98) / FINE)), max(1, math.ceil(np.percentile(np.linalg.norm(a - c, axis=2), 98) / FINE))
        far = min(far[0], 6), min(far[1], 12)
        us, vs = np.meshgrid((np.arange(far[0]) + 0.5) / far[0], (np.arange(far[1]) + 0.5) / far[1], indexing="ij")
        us, vs = us.reshape(-1, 1, 1, 1), vs.reshape(-1, 1, 1, 1)
        q = ((1 - us) * ((1 - vs) * a + vs * c) + us * ((1 - vs) * b + vs * d)).reshape(-1, 3)
        q = (q[q[:, 2] < high] - lo) / FINE
        if not len(q):  # all of these have gone up out of what is reckoned
            continue
        i = np.floor(q).astype(np.int64)
        w, first = q - i, i.min(0)
        i -= first
        box = i.max(0) + 2
        f = np.zeros(math.prod(box))
        for x, y, z in np.ndindex(2, 2, 2):
            much = (w[:, 0] if x else 1 - w[:, 0]) * (w[:, 1] if y else 1 - w[:, 1]) * (w[:, 2] if z else 1 - w[:, 2])
            f += np.bincount(((i[:, 0] + x) * box[1] + i[:, 1] + y) * box[2] + i[:, 2] + z, much, len(f))
        age = (k + 0.5) / ages
        wide = (WIDE[0] + (WIDE[1] - WIDE[0]) * age) / FINE
        rim = math.ceil(2.6 * wide)
        f = blurred(np.pad(f.reshape(box).astype(np.float32) * np.float32(grain / far[0] / far[1]), rim), wide)
        at = first - rim
        cut = [(max(0, -m), min(n, s - m)) for m, n, s in zip(at, f.shape, shape, strict=True)]
        whole[tuple(slice(m + p, m + q) for m, (p, q) in zip(at, cut, strict=True))] += f[tuple(slice(p, q) for p, q in cut)]
    top = (lo[2] + FINE * np.arange(shape[2])) / high
    return whole * np.clip((1 - top) / 0.60, 0, 1).astype(np.float32) ** 1.8, lo
