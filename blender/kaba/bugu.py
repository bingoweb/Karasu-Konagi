"""The steam on the black water before the stone mouth, as the visitor's lantern shows it. The lake is warmer than the night, so it smokes; and the house at the
other end of the channel is warm as well: like every heated house it draws the night in through its lowest opening. So the steam runs together before the mouth
from all sides and is sucked in, faster and faster, with the dead leaves under it.

Worked out on a grid as the fog is (sis.py), in the frame of the mouth: x out of the wall, y along it to the right of who looks in, z up from the water.
As in the fog before the dead, one thing is not nature's: here the lake smokes as thickly as a hot spring does.
"""
import math

import numpy as np
from kaba import esinti, sis
from mathutils import Vector

BOX = (-1.6, 1.9), (-1.3, 1.25), (0.0, 0.76)  # where one looks
HOLE, PULL = ((-0.34, 0.42), 0.72), 0.17  # the mouth from side to side and from the water to its lintel; how much air goes into it, cubic metres a second
THICK, THINS, UNEVEN, LUMPS = 0.85, 0.12, 1.35, 0.75  # the steam on open water, per metre; over how many metres it thins to a third; how uneven it is; how long its block of lumps
LASTS = 2.5  # seconds after which two thirds of it have dried up where no water lies under it
WARM = 0.25, 0.95  # metres from the flame: up to where its heat lets no drop be, and from where on nothing is felt of it
AGAIN = 0.12  # what comes from the lit stones, the water and the other drops, as a share of the flame's own light
TURN, STEP = 15.0, 0.4  # seconds after which a wisp has been drawn out so far that a new one takes its place; how finely its way is followed back


def ways_back(own, wet):
    """Where the air at the points `own` was, STEP by STEP, up to TURN seconds ago, and how much steam it has gathered on the way: it runs from all sides to
    the hole as to a drain, and inside goes straight on. Nothing goes through the water, so its mirror image draws as well."""
    (a, b), high = HOLE
    drains = [(-0.10, a + (b - a) * (i + 0.5) / 5, side * high * (j + 0.5) / 4) for i in range(5) for j in range(4) for side in (1, -1)]
    at, gathered, ways = [v.copy() for v in own], np.zeros(own[0].shape, np.float32), [own]
    for k in range(round(TURN / STEP)):
        gathered += wet(at[0], at[1]) * np.float32(STEP / LASTS * math.exp(-(k + 0.5) * STEP / LASTS))
        blows = [np.zeros(own[0].shape, np.float32) for _ in range(3)]
        for drain in drains:
            to = [np.float32(c) - v for c, v in zip(drain, at, strict=True)]
            pull = np.float32(PULL / (len(drains) / 2) / (2 * math.pi)) / (to[0] ** 2 + to[1] ** 2 + to[2] ** 2 + np.float32(0.004)) ** 1.5
            for blow, v in zip(blows, to, strict=True):
                blow += pull * v
        inside = sis.step(0.02, -0.05, at[0])
        blows = [v * (1 - inside) for v in blows]
        blows[0] -= inside * np.float32(PULL / ((b - a) * high))
        at = [v - np.float32(STEP) * blow for v, blow in zip(at, blows, strict=True)]
        at[2] = np.maximum(at[2], 0)
        ways.append(at)
    return ways, gathered


def open_water(things):
    """Asks from above where the lake lies open and where stones and earth stand out of it. Gives back what is asked of it: wet(x, y), 1 or 0, with soft edges."""
    grid = sis.Grid((*((a - 1.5, b + 1.5) for a, b in BOX[:2]), (0.0, 0.1)), (0.05, 0.05, 0.1))
    down = Vector((0, 0, -1))
    seen = np.ones(grid.shape, np.float32)
    for i, x in enumerate(grid.axes[0].tolist()):
        for j, y in enumerate(grid.axes[1].tolist()):
            under = x < 0.4 and HOLE[0][0] < y < HOLE[0][1]  # the lintel
            hit = things.ray_cast(Vector((x, y, 0.5 if under else 1.3)), down)[0]
            seen[i, j] = hit is None or hit.z < 0
    return lambda x, y: esinti.sample(seen, [(x - np.float32(grid.axes[0][0])) / np.float32(0.05), (y - np.float32(grid.axes[1][0])) / np.float32(0.05), np.float32(0)], (False,) * 3)


def lay(col, parent, material, things, flame, watts, eye, sky, t):
    """Works the steam out at the second t and hangs it into the scene. things: stones, earth and lantern, as a tree; flame, eye: where the light is and from where
    it is looked at, all in the frame of the mouth (`parent`); sky: how bright the night is over it."""
    grid = sis.Grid(BOX, (0.02, 0.02, 0.015))
    coarse = sis.Grid(tuple((a - 0.1, b + 0.1) for a, b in BOX), (0.06, 0.06, 0.05))
    own = np.meshgrid(*(v.astype(np.float32) for v in coarse.axes), indexing="ij")
    ways, gathered = ways_back(own, open_water(things))
    block, points = sum(sis.turbulence(77, LUMPS)), 160 / LUMPS
    lump, height, both = np.zeros(grid.shape, np.float32), np.zeros(grid.shape, np.float32), 0.0
    for k in (0, 1):  # two ways half a turn apart, each fades out before it begins again
        turns, age = divmod(t + k * TURN / 2, TURN)
        share, i = 1 - abs(2 * age / TURN - 1), min(int(age / STEP), len(ways) - 2)
        part = np.float32(age / STEP - i)
        at = [v + grid.take_from(coarse, a * (1 - part) + b * part - o) for v, a, b, o in zip((grid.x, grid.y, grid.z), ways[i], ways[i + 1], own, strict=True)]
        height += np.float32(share) * np.maximum(at[2], 0)
        at = [v + np.float32(0.35 + 0.05 * age) * esinti.sample(f, [q * np.float32(64) + 11 * k for q in at]) for v, f in zip(at, sis.whirls(), strict=True)]
        lump += share * esinti.sample(block, [q * np.float32(s * points) + np.float32(3.7 * (2 * turns + k) * points) for q, s in zip(at, (1.0, 1.0, 1.6), strict=True)])
        both = math.hypot(both, share)
    off = sis.away_from(grid, flame)
    felt = np.sqrt(off[0] ** 2 + off[1] ** 2 + (np.where(off[2] > 0, 0.5, 1.0) * off[2]) ** 2)  # its heat goes up
    ends = [sis.step(b, b - w, v) * (1 if k == 2 else sis.step(a, a + w, v)) for k, ((a, b), w, v) in enumerate(zip(BOX, (0.6, 0.4, 0.2), (grid.x, grid.y, grid.z), strict=True))]
    dense = THICK * np.exp(-height / THINS + UNEVEN * np.clip(lump / both, -3.0, 2.0) - UNEVEN**2 / 2) * grid.take_from(coarse, gathered) * sis.step(*WARM, felt) * ends[0] * ends[1] * ends[2]
    dense = dense.astype(np.float32)
    shade = sis.Grid(BOX, tuple(2 * c for c in grid.cell))
    lit, lamp = np.zeros(shade.shape, np.float32), Vector(flame)
    for i, x in enumerate(shade.axes[0].tolist()):
        for j, y in enumerate(shade.axes[1].tolist()):
            for k, z in enumerate(shade.axes[2].tolist()):
                way = Vector((x, y, z)) - lamp
                lit[i, j, k] = things.ray_cast(lamp, way.normalized(), way.length)[0] is None
    near = off[0] ** 2 + off[1] ** 2 + off[2] ** 2 + np.float32(0.002)
    warm = np.float32(watts / (4 * math.pi) ** 2) / near * (grid.take_from(shade, lit) * sis.drops_send(grid, off, eye) * np.float32(1 - sis.ONWARD) + np.float32(AGAIN))
    cool = np.float32(0.5 * sky) * sis.step(-0.10, 0.30, grid.x)
    return sis.hang(col, parent, material, "agiz", grid, 0.001, density=dense, isik=(dense * warm).astype(np.float32), gece=(dense * cool).astype(np.float32))
