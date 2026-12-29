"""The lake's skin: waves measured on real water, rings of falling drops, and what drifts on it (numpy only; docs/KAYNAKLAR.md, "Göl kıyısı").

The waves are the calmest of the 190 runs N. Laxague and C. Zappa took with a polarising camera over open water: in 1.2 m/s of wind, how far each of
32 x 32 spots nine centimetres apart leans, ten times a second for ten minutes. They are no noise: they have no curl and run as fast as gravity and
surface tension let them. One moment covers three metres; for a lake many moments are laid side by side. In the game each of them can run on from its
own moment (`moments`): then it is the real water that moves.
"""
import numpy as np

G, YUZEY, KOYU = 9.81, 7.4e-5, 1.3e-6  # gravity; surface tension over density; how thick cold water flows, m2/s
KARE, YAMA = 0.09109375, 32  # metres between two spots; spots along one side of the measured patch
EN_KISA, EN_UZUN = 0.20, 1.3  # metres: shorter waves the camera could not tell apart; longer ones come from the open sea, a pond in a wood has none


def moments(n=1024, seed=3):
    """From which tenth of a second each patch starts: neighbours far apart in time, so that nobody finds the same wave twice."""
    return np.random.default_rng(seed).permutation(n) * (6000 // n)


def measured(path, side=512, fine=2, later=0):
    """Slopes along x and along y of `side` spots each way, `fine` times finer, that go on seamlessly on every side; `later` in tenths of a second, also
    between two of them."""
    z = np.load(path)
    k, half, many = float(z["k"]), YAMA // 2, side // (YAMA // 2)
    lean = [z[a].astype(np.float32) * k for a in ("e", "n")]
    lean = [a - a.mean(2, keepdims=True) for a in lean]  # what stays for ten minutes is the camera's, not the water's
    fade = np.sin(np.pi * (np.arange(YAMA) + 0.5) / YAMA)  # squares of overlapping patches add up to one: the waves keep their strength everywhere
    fade = fade[:, None] * fade
    whole_, s = int(np.floor(later)), later - np.floor(later)
    start = moments(many * many) + whole_
    share = (-s + 2 * s**2 - s**3) / 2, (2 - 5 * s**2 + 3 * s**3) / 2, (s + 4 * s**2 - 3 * s**3) / 2, (s**3 - s**2) / 2  # Catmull and Rom: the measured moments stay as they are
    east, north = np.zeros((side, side)), np.zeros((side, side))
    for i, t in enumerate(start):
        a, b = np.arange(YAMA) + half * (i // many), np.arange(YAMA) + half * (i % many)
        for whole, part in ((east, lean[0]), (north, lean[1])):
            whole[np.ix_(a % side, b % side)] += fade * sum(w * part[:, :, (t + k - 1) % part.shape[2]] for k, w in enumerate(share) if w)
    # one surface that has these slopes; what is left over is the camera's error
    f = np.fft.fftfreq(side, KARE) * 2 * np.pi
    ky, kx = f[:, None], f[None, :]
    kk = kx * kx + ky * ky
    kk[0, 0] = 1.0
    up = -1j * (kx * np.fft.fft2(east) + ky * np.fft.fft2(north)) / kk
    long = 2 * np.pi / np.sqrt(kk)
    up *= np.clip((EN_UZUN * 1.35 - long) / (EN_UZUN * 0.7), 0, 1) * np.clip((long - EN_KISA) / (0.25 * EN_KISA), 0, 1)
    up[0, 0] = 0
    return [finer(1j * way * up, fine) for way in (kx, ky)]


def finer(F, times):
    """A spectrum back into a picture, with `times` as many points each way and nothing between them invented."""
    n, m = len(F), len(F) * times
    big = np.zeros((m, m), complex)
    a = (m - n) // 2
    big[a:a + n, a:a + n] = np.fft.fftshift(F)
    return np.fft.ifft2(np.fft.ifftshift(big)).real * times * times


def rings(drops, x0, y0, side, step, rim=0.5):
    """Slopes a while after drops have fallen (x, y, seconds since, size of the hole they made): each wavelength runs at its own speed, the short ones
    ahead, and the water's thickness eats them first. A ring that runs out on one side of the square comes in again on the other: over the outermost `rim`
    metres they fade, and the square must be so large that none gets farther (a drop's last ring has run two metres in eight seconds)."""
    f = np.fft.fftfreq(side, step) * 2 * np.pi
    kx, ky = f[None, :], f[:, None]
    k = np.sqrt(kx * kx + ky * ky)
    fast = np.sqrt(G * k + YUZEY * k ** 3)
    up = np.zeros((side, side), complex)
    for x, y, t, r in drops:
        hole = 0.6 * r * np.pi * r * r * (k * r / 2) ** 2 * np.exp(-(k * r / 2) ** 2) / step ** 2  # a hole with its rim: no water is lost
        up -= hole * np.cos(fast * t) * np.exp(-2 * KOYU * k * k * t) * np.exp(-1j * kx * (x - x0)) * np.exp(-1j * ky * (y - y0))
    at = (np.arange(side) + 0.5) * step
    fade = np.clip(np.minimum(at, side * step - at) / rim, 0, 1)
    fade = fade * fade * (3 - 2 * fade)
    return [np.fft.ifft2(1j * way * up).real * fade * fade[:, None] for way in (kx, ky)]


def stream(free, sink, turns=1500):
    """Which way the lake creeps to where it runs out: no water is lost on the way, none goes through a thing. free: a map, true where water is, open to
    the lake at its edges x = first and last and y = first; sink: true where it goes. Gives back the way at each point, and whether it leads there."""
    n, m = free.shape
    rim = np.zeros_like(free)
    rim[[0, -1]] = rim[:, 0] = True
    reached = rim & free
    for _ in range(n + m):  # what the lake does not reach stands still: the inside of the car
        wide = reached.copy()
        for axis in (0, 1):
            for by in (1, -1):
                wide |= np.roll(reached, by, axis)
        wide &= free
        if (wide == reached).all():
            break
        reached = wide
    high = np.where(sink, 0.0, 1.0)
    odd = np.add.outer(np.arange(n), np.arange(m)) % 2 == 1
    links = [np.roll(reached, by, axis) & reached for axis, by in ((0, 1), (0, -1), (1, 1), (1, -1))]
    links[0][0] = links[1][-1] = False
    links[2][:, 0] = links[3][:, -1] = False
    many = np.maximum(sum(k.astype(float) for k in links), 1)
    move = reached & ~rim & ~sink
    for turn in range(2 * turns):  # over and over the mean of its neighbours, a little more than that each time
        mean = sum(np.where(k, np.roll(high, by, axis), 0) for k, (axis, by) in zip(links, ((0, 1), (0, -1), (1, 1), (1, -1)), strict=True)) / many
        now = move & (odd == turn % 2)
        high[now] += 1.97 * (mean[now] - high[now])
    way = np.stack([np.where(links[0], high - np.roll(high, 1, 0), 0) + np.where(links[1], np.roll(high, -1, 0) - high, 0),
                    np.where(links[2], high - np.roll(high, 1, 1), 0) + np.where(links[3], np.roll(high, -1, 1) - high, 0)], -1)
    return -way / np.maximum(np.hypot(way[..., 0], way[..., 1]), 1e-12)[..., None], reached


def adrift(free, way, start, shapes, hours, seed=5):
    """Where floating things have come to. free: a map of one centimetre a point, true where nothing stands in the water; way: stream() of a map ten times
    coarser; start: in centimetres; shapes: for each the points of its outline and inside it, centimetres, round its middle. Each goes with the water,
    slides and turns along what stops it, and stays where nothing lets it on. Gives back (which, x, y, turn, how many lie under it)."""
    rnd = np.random.default_rng(seed)
    free, pile = free.copy(), np.zeros(free.shape, np.int8)
    long, first = rnd.exponential(hours, len(start)), rnd.uniform(0, 2 * np.pi, len(start))
    tries = [(a * s, a * s * 0.25) for a in (0.5, 1.0, 1.5) for s in (1, -1)]
    out = []

    def turned(shape, a):
        c, s = np.cos(a), np.sin(a)
        return shape @ np.array(((c, s), (-s, c)))

    def at(p, points):
        q = (p + points).astype(int)
        return q[:, 0], q[:, 1]

    def fits(p, points):
        a, b = at(p, points)
        return a.min() >= 0 and b.min() >= 0 and a.max() < free.shape[0] and b.max() < free.shape[1] and free[a, b].all()

    for i, (p, shape) in enumerate(zip(np.array(start, float), shapes, strict=True)):
        a, points = first[i], turned(shape, first[i])
        if not fits(p, points):
            continue
        for _ in range(int(long[i])):
            to = way[int(p[0]) // 10, int(p[1]) // 10]
            if not to.any():
                break
            for aside, spin in ((0.0, 0.0), *tries):
                c, s = 2 * np.cos(aside), 2 * np.sin(aside)
                q, moved = p + (c * to[0] - s * to[1], s * to[0] + c * to[1]), turned(shape, a + spin) if spin else points
                if fits(q, moved):
                    p, a, points = q, a + spin, moved
                    break
            else:
                break
        here = at(p, points)
        under = int(pile[here].max())
        pile[here] = under + 1
        free[at(p, 0.72 * points)] = False  # the next one comes to lie over its rim, not over its middle
        out.append((i, p[0] / 100, p[1] / 100, a, under))
    return out
