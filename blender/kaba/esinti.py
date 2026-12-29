"""The air of the shore: how a windless night really moves the fog. Reckoned once, kept, and read by the pictures (sis.py); the game can read the same air.

The lake keeps the day's warmth and the land has lost it. So the cold air of the wood creeps down over the mud to the water, and over the water it rises in
plumes: the land breeze. The equations of moving air (Navier-Stokes, warm and cold air weighed as Boussinesq has it) are solved for a box over the shore,
in waves along its three sides; whirls smaller than two cells lose their strength as they do in nature to still smaller ones. The box goes on over its four
sides, no air passes its floor and its lid. What it runs through again and again is `LOOP` seconds long and closes without a seam.
Everything is in metres in the frame of the Empty KIYI, like sis.py.

uv run --no-project --with numpy --with scipy python -I blender/kaba/esinti.py <out.npz>
"""
import concurrent.futures
import functools
import itertools
import os
import sys
import time
from pathlib import Path

import numpy as np

CELL, SIZE = 0.25, (120, 128, 32)  # metres; cells along x, along y, and up
ORIGIN = (-15.0, -13.5, -0.1)      # the box's corner
LAKE_Y = 0.4                       # the water ends here
WARM, COOL = 0.0024, 0.0003        # what rises from the lake and from the land, m2/s3: some 80 watts per square metre of steaming water, 10 of mud
WIND = (0.10, -0.24)               # metres a second two metres up: down the road to the lake, a little aside
ROUGH = 0.03                       # metres: reed, shoes, grass
LOOP, EVERY, SEAM = 24.0, 0.5, 5.0  # seconds: what is kept, how often, and how long its end grows into its beginning
SETTLE, STEP, SEED = 60.0, 0.1, 11  # seconds the air has to find its way before anything is kept, and from one reckoning to the next; which of all nights it is


def reckon(settle=SETTLE, step=STEP, seed=SEED):
    from scipy import fft
    nx, ny, nz = SIZE
    rnd = np.random.default_rng(seed)
    whole = nx, ny, 2 * nz  # below the floor lies its mirror image, so nothing passes through it; above the lid too
    many = {"workers": 6}
    k = np.meshgrid(*(2 * np.pi * f(n, CELL).astype(np.float32) for f, n in ((np.fft.fftfreq, nx), (np.fft.fftfreq, ny), (np.fft.rfftfreq, 2 * nz))), indexing="ij")
    kk = k[0] ** 2 + k[1] ** 2 + k[2] ** 2
    kk[0, 0, 0] = 1.0
    top = np.pi / CELL
    keeps = np.exp(-6.0 * step * (np.sqrt(kk) / (0.62 * top)) ** 8)
    for a in k:
        keeps = np.where(np.abs(a) > 2 / 3 * top, 0, keeps)
    keeps = keeps.astype(np.float32)
    z = (np.arange(2 * nz) + 0.5) * CELL
    z = np.where(z > nz * CELL, z - 2 * nz * CELL, z).astype(np.float32)
    up, high = np.tanh(z / CELL), np.abs(z)
    y = ORIGIN[1] + (np.arange(ny) + 0.5) * CELL
    lake = np.clip((LAKE_Y - y) / 1.5 + 0.5, 0, 1) * np.clip((y - ORIGIN[1]) / 1.5, 0, 1)
    heat = (COOL + (WARM - COOL) * lake)[:, None] * np.exp(-high / 0.4) / 0.4
    heat = (heat - heat.mean()).astype(np.float32)  # the open sky takes back as much
    blows = np.log((high + ROUGH) / ROUGH) / np.log((2.0 + ROUGH) / ROUGH)
    blows = np.minimum(blows, 1.25)
    held = 0.8 * np.exp(-((high / 0.25) ** 2))

    def there(f):
        return fft.rfftn(f, **many)

    def back(f):
        return fft.irfftn(f, whole, **many)

    def without_springs(f):
        push = (k[0] * f[0] + k[1] * f[1] + k[2] * f[2]) / kk
        return [a - b * push for a, b in zip(f, k, strict=True)]

    turned = np.exp(1j * k[2] * CELL).astype(np.complex64)

    def mirrored(f, sign=1):
        """Only what is its own mirror image in the floor: what goes along it is the same on both sides, what goes up here goes down there (sign -1). The
        whirls would lose it by themselves, and the air would blow through the ground."""
        there_ = np.conj(np.roll(f[::-1, ::-1], 1, (0, 1))) * turned
        return 0.5 * (f + sign * there_)

    # it begins as weak whirls of every size, warm and cold anyhow
    start = [there(rnd.normal(0, 1, whole).astype(np.float32)) * (np.sqrt(kk) + 1.0) ** (-11 / 6) for _ in range(4)]
    start = [f * 0.10 / back(f).std() for f in start]
    air, warmth, old = without_springs([mirrored(f, sign) for f, sign in zip(start[:3], (1, 1, -1), strict=True)]), mirrored(start[3] * 0.05), None
    kept, t0 = [], time.time()
    turns, first = round((settle + LOOP + SEAM) / step), round(settle / step)
    for turn in range(turns):
        u = [back(f) for f in air]
        spin = [back(1j * (k[a] * air[b] - k[b] * air[a])) for a, b in ((1, 2), (2, 0), (0, 1))]
        b = back(warmth)
        push = [u[1] * spin[2] - u[2] * spin[1], u[2] * spin[0] - u[0] * spin[2], u[0] * spin[1] - u[1] * spin[0] + b * up]
        for i in (0, 1):
            push[i] = push[i] - held * u[i] - (u[i].mean((0, 1)) - WIND[i] * blows) / 6.0
        moved = without_springs([there(f.astype(np.float32)) for f in push])
        warmed = there(np.broadcast_to(heat, whole).astype(np.float32)) - 1j * sum(a * there(f * b) for a, f in zip(k, u, strict=True))
        if turn >= first and (turn - first) % round(EVERY / step) == 0:
            kept.append(np.stack([f[:, :, :nz] for f in u]).astype(np.float32))
        now = [*moved, warmed]
        gain = now if old is None else [1.5 * a - 0.5 * c for a, c in zip(now, old, strict=True)]
        air = [mirrored((f + step * g) * keeps, sign) for f, g, sign in zip(air, gain[:3], (1, 1, -1), strict=True)]
        warmth, old = mirrored((warmth + step * gain[3]) * keeps), now
        if turn % 50 == 0:
            speed = [round(float(f[:, :, :nz].std()), 3) for f in u]
            print("ESINTI", round(turn * step, 1), "s: dalgalanma", speed, "en hızlı", round(float(max(np.abs(f).max() for f in u)), 2), "m/s,", round(time.time() - t0), "s hesap", flush=True)
            if not np.isfinite(speed).all():
                raise SystemExit("ESINTI: hesap patladı")
    kept, n, seam = np.stack(kept), round(LOOP / EVERY), round(SEAM / EVERY)
    for i in range(seam):  # the end grows into what came before the beginning: a mean of two airs without springs has none either
        share = (i + 1) / (seam + 1)
        kept[i] = kept[i] * share + kept[n + i] * (1 - share)
    return kept[:n]


@functools.cache
def hands():
    """Whoever helps with the long sums: numpy lets go of Python while it reckons, so that they really work side by side."""
    return concurrent.futures.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2))


def sample(block, at, wrap=(True, True, True)):
    """The block read between its points; `at`: three arrays, counted in points. Over a side it goes on from the other one, or stays as at its edge."""
    shape = np.broadcast_shapes(*(np.shape(v) for v in at))
    if not shape or np.prod(shape) < 200_000:
        return read(block, at, wrap)
    cuts = np.linspace(0, shape[0], min(shape[0], 24) + 1).astype(int)
    slabs = [[v if len(v) == 1 else v[a:b] for v in (np.broadcast_to(v, (1,) * (len(shape) - np.ndim(v)) + np.shape(v)) for v in at)] for a, b in itertools.pairwise(cuts)]
    return np.concatenate(list(hands().map(lambda slab: read(block, slab, wrap), slabs)))


def read(block, at, wrap):
    low, share = [], []
    for v, n, w in zip(at, block.shape, wrap, strict=True):
        f = np.floor(v)
        i = f.astype(np.int32)
        share.append((v - f).astype(np.float32))
        low.append((i % n, (i + 1) % n) if w else (np.clip(i, 0, n - 1), np.clip(i + 1, 0, n - 1)))
    flat, (_, n1, n2) = block.reshape(-1), block.shape
    x = []
    for i in low[0]:
        ys = []
        for j in low[1]:
            row = (i * n1 + j) * n2
            a, b = flat[row + low[2][0]], flat[row + low[2][1]]
            ys.append(a + share[2] * (b - a))
        x.append(ys[0] + share[1] * (ys[1] - ys[0]))
    return x[0] + share[0] * (x[1] - x[0])


def made_with():
    """What the air was reckoned with: a file of other numbers must not be read as if it were this one."""
    return np.array([CELL, *SIZE, *ORIGIN, LAKE_Y, WARM, COOL, *WIND, ROUGH, LOOP, EVERY, SEAM, SETTLE, STEP, SEED])


@functools.cache
def air(path):
    z = np.load(path)
    if "olculer" not in z or not np.array_equal(z["olculer"], made_with()):
        raise SystemExit(f"ESINTI: {path} başka ölçülerle hesaplanmış; yeniden: uv run --no-project --with numpy --with scipy python -I blender/kaba/esinti.py {path}")
    return z["hava"].astype(np.float32) * float(z["olcu"])


def blows(path, p, t):
    """How fast the air moves at the points p (three arrays, metres) at the time t."""
    kept = air(path)
    at = t / EVERY
    i, share = int(np.floor(at)), at - np.floor(at)
    now = kept[i % len(kept)] * (1 - share) + kept[(i + 1) % len(kept)] * share
    cells = [(v - o) / CELL - 0.5 for v, o in zip(p, ORIGIN, strict=True)]
    return [sample(f, cells, (True, True, False)) for f in now]


def came_from(path, p, t, age, step=0.5):
    """Where the air that is at the points p at the time t was `age` seconds before: followed back along its way."""
    p, turns = [np.array(v, np.float32) for v in p], max(1, int(np.ceil(age / step)))
    h = age / turns
    for i in range(turns if age > 0 else 0):
        v = blows(path, p, t - i * h)
        half = blows(path, [a - 0.5 * h * b for a, b in zip(p, v, strict=True)], t - (i + 0.5) * h)
        p = [a - h * b for a, b in zip(p, half, strict=True)]
        p[2] = np.maximum(p[2], ORIGIN[2])
    return p


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from kaba import dosya
    kept = reckon()
    scale = float(np.abs(kept).max()) / 32000
    dosya.whole(Path(sys.argv[1]), lambda to: np.savez(to, hava=np.round(kept / scale).astype(np.int16), olcu=scale, olculer=made_with()))
    print("ESINTI yukarı aşağı dalgalanma, kat kat:", [round(float(kept[:, 2, :, :, j].std()), 3) for j in (0, 1, 2, 4, 8, 16, SIZE[2] - 2, SIZE[2] - 1)], "m/s")
    low = kept[:, :, :, :, 4:8]  # one to two metres up
    print("ESINTI yazıldı:", kept.shape, "bir iki metrede ortalama", [round(float(v), 2) for v in low.mean((0, 2, 3, 4))], "dalgalanma", [round(float(v), 2) for v in low.std((0, 2, 3, 4))], "m/s")
