"""A hand-plastered kerpiç wall that has been falling apart for decades (frames 3, 4 and 5),
Claude's part (docs/codex/GEOMETRY.md §5).

One continuous sheet per wall, so no seam of the wall's cells shows: a sound lime coat, the
straw-and-mud plaster under it and the kerpiç courses behind both are one relief, 4 cm deep.
The coat comes off where the scanned plaster itself is weak: a loss is only a place and a size,
its outline is the scan's own relief. The lime's broken rim has lifted off the wall, cracks run
from the openings' corners along the weakest way through the scan, the openings' arrises are
worn round, and what leaked from the roof has run down. Colour, roughness and fine relief are
photographs (Megascans), laid at their real size; code only places, cuts and blends them.

build() makes a wall at the origin: x along it, z up, the room on +Y. walls() makes a room's
walls where this konak has them (ROOMS) and sinks ChatGPT's old wall cells behind them.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import material as scans_material, own, replaces, scan  # noqa: E402
from sahne.ortak import blur, smooth_step  # noqa: E402
from sahne.tarama import _pack, _read, _take, source  # noqa: E402

LIME, MUD, BRICK = "cracked_wall_plaster_ti2ifacfw", "straw_and_mud_surface_sbzlhbp0", "mud_plastered_brick_wall_vcekefjlw"
RELIEF = "old_muddy_plaster_ufvhai2lw"
LEAK = "leakage"
TILE = {MUD: 1.3, BRICK: 2.0}   # metres a scan covers
TEXEL = 0.003                              # the relief's and the masks' resolution, metres
DEEP = 0.085                               # how far behind the lime face the old wall must lie

# Where the konak's walls stand: start of the face line (x, y), turn about Z (degrees; the room
# is on the wall's +Y), length, height, the openings (along0, z0, along1, z1 from the wall's
# start and the floor), the losses (along, z, half width, half height), cracks (from along, z
# towards along, z), leaks (along, width, reach) and the settled part (from, to, drop).
ROOMS = {
    "lohusa": [
        dict(name="guney", at=(13.4, -10.6), turn=0, width=6.2, height=3.2, openings=[(2.7, 0.75, 3.5, 2.1)],
             losses=[(4.75, 1.75, 0.95, 0.75), (2.35, 0.35, 0.55, 0.38), (1.0, 2.55, 0.62, 0.36), (5.9, 0.5, 0.5, 0.5)],
             cracks=[((3.5, 2.1), (4.2, 3.2)), ((2.7, 2.1), (2.0, 3.1)), ((3.5, 0.75), (4.3, 0.05)), ((2.7, 0.75), (2.45, 0.0))],
             leaks=[(4.9, 1.5, 2.3), (1.1, 0.9, 1.6), (3.1, 0.7, 0.9)], settle=(3.5, 6.6, 0.175)),
        dict(name="bati", at=(13.4, -6.0), turn=-90, width=4.6, height=3.2, openings=[(2.0, 0.75, 2.8, 2.1)],
             losses=[(1.2, 1.9, 0.5, 0.62), (3.5, 0.45, 0.75, 0.42), (3.9, 2.35, 0.4, 0.3)],
             cracks=[((2.0, 2.1), (1.3, 3.1)), ((2.8, 0.75), (3.5, 0.1)), ((2.8, 2.1), (3.6, 2.9))],
             leaks=[(1.2, 1.0, 1.9), (3.9, 0.8, 1.3)]),
        dict(name="dogu", at=(19.6, -10.6), turn=90, width=4.6, height=3.2,
             losses=[(0.8, 1.9, 0.8, 0.8), (2.9, 0.4, 0.8, 0.4)], cracks=[((1.6, 2.6), (3.2, 0.3))],
             leaks=[(0.7, 1.2, 2.2)], settle=(4.6, 0.0, 0.17)),
    ],
    "basoda": [
        dict(name="bati", at=(0.4, 5.525), turn=-90, width=5.125, height=3.1,
             openings=[(1.525, 0.75, 2.325, 2.1), (3.525, 0.75, 4.325, 2.1)],
             losses=[(2.95, 2.0, 0.42, 0.5), (4.75, 2.55, 0.4, 0.42), (1.2, 2.6, 0.5, 0.3), (2.9, 0.4, 0.5, 0.3)],
             cracks=[((2.325, 2.1), (2.9, 3.05)), ((3.525, 2.1), (3.2, 3.05)), ((4.325, 0.75), (4.9, 0.1))],
             leaks=[(2.9, 1.0, 2.0), (4.8, 0.7, 1.7)]),
        dict(name="guney", at=(0.4, 0.4), turn=0, width=3.825, height=3.1,
             openings=[(0.5, 0.75, 1.3, 2.1), (2.2, 0.75, 3.0, 2.1)],
             losses=[(1.75, 2.35, 0.5, 0.4), (3.45, 1.5, 0.4, 0.6), (0.2, 2.6, 0.35, 0.3)],
             cracks=[((1.3, 2.1), (1.7, 3.05)), ((2.2, 0.75), (1.8, 0.1)), ((3.0, 2.1), (3.5, 3.05))],
             leaks=[(1.8, 1.1, 1.8), (3.5, 0.7, 2.2)]),
    ],
    "sofa": [
        dict(name="dogu", at=(12.175, 0.1), turn=90, width=5.525, height=3.1, openings=[(5.225, 0.0, 5.525, 3.1)],
             losses=[(3.6, 1.9, 0.95, 0.7), (1.0, 1.0, 0.6, 0.75), (2.1, 2.7, 0.6, 0.32), (4.6, 0.5, 0.5, 0.42)],
             cracks=[((0.4, 2.9), (2.6, 0.3)), ((4.9, 2.7), (3.9, 1.0))], leaks=[(3.3, 1.5, 2.3), (1.1, 0.8, 1.7)]),
        # Its first 0.3 m is an opening with no far side: the corner round into the west wing
        # (the east wall's last 0.3 m is the same, into the passage).
        dict(name="bati", at=(7.825, 5.975), turn=-90, width=5.875, height=3.1, openings=[(0.0, 0.0, 0.3, 3.1)],
             losses=[(2.5, 1.7, 0.7, 0.8), (4.4, 0.6, 0.9, 0.5), (5.2, 2.5, 0.5, 0.4), (0.3, 1.3, 0.22, 0.5)],
             cracks=[((1.3, 2.9), (3.1, 0.5)), ((4.9, 2.2), (3.9, 0.9))], leaks=[(2.5, 1.2, 2.2), (5.2, 1.0, 1.8)]),
        dict(name="kanat", at=(4.4, 5.675), turn=0, width=3.30, height=3.1, reveal=0.14, openings=[(1.735, 0.0, 2.665, 2.1)],
             losses=[(3.0, 2.4, 0.4, 0.45), (0.8, 0.9, 0.7, 0.6)], cracks=[((1.735, 2.1), (1.2, 3.0))], leaks=[(2.9, 0.9, 1.9)]),
        dict(name="guney", at=(7.85, -0.9), turn=0, width=4.3, height=3.1, reveal=0.1,
             openings=[(0.3, 0.45, 1.0, 1.8), (1.3, 0.45, 2.0, 1.8), (2.3, 0.45, 3.0, 1.8), (3.3, 0.45, 4.0, 1.8)],
             losses=[(1.15, 2.35, 0.85, 0.55), (3.9, 2.85, 0.32, 0.2), (2.15, 1.3, 0.2, 0.7)],
             cracks=[((1.3, 1.8), (0.9, 3.0)), ((3.0, 1.8), (3.3, 3.0))], leaks=[(1.6, 1.0, 1.4), (3.6, 1.1, 1.9)]),
    ],
}


@lru_cache(maxsize=12)
def _height(name, size=2048):
    """A scan's displacement, 0..1 about a mean of 0.5."""
    folder = source() / "materials" / name
    px = _read(next(folder.glob("*_Displacement.jpg")), size)[..., 0]
    lo, hi = np.percentile(px, (2, 98))
    return (np.clip((px - lo) / max(hi - lo, 1e-4), -0.2, 1.2) + 0.5 - np.mean(
        np.clip((px - lo) / max(hi - lo, 1e-4), -0.2, 1.2))).astype(np.float32)


def _laid(name, x, z, tile, shift=(0.0, 0.0)):
    field = _height(name)
    n = field.shape[0]
    return _take(field, ((x + shift[0]) / tile % 1.0) * (n - 1), ((z + shift[1]) / tile % 1.0) * (n - 1))


def _edge_distance(x, z, opening):
    """Metres from the opening's edge, outside and inside alike; an edge below the floor has none."""
    x0, z0, x1, z1 = opening
    z0 = z0 if z0 > 0.02 else -9.0
    out = np.hypot(np.maximum(np.maximum(x0 - x, x - x1), 0), np.maximum(np.maximum(z0 - z, z - z1), 0))
    within = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))
    return np.where(out > 0, out, np.maximum(within, 0))


def _crack(cost, start, end):
    """The cheapest way through the cost field from start to end (row, column), one step of the
    longer axis at a time: a crack takes the weak way, it never runs straight."""
    (j0, i0), (j1, i1) = start, end
    turned = abs(j1 - j0) >= abs(i1 - i0)
    if not turned:
        cost, j0, i0, j1, i1 = cost.T, i0, j0, i1, j1
    rows = np.arange(j0, j1 + (1 if j1 >= j0 else -1), 1 if j1 >= j0 else -1)
    n = cost.shape[1]
    total, back = np.full(n, 1e6, np.float32), []
    total[i0] = 0.0
    columns = np.arange(n)
    for step, j in enumerate(rows[1:], 1):
        options = np.stack([np.r_[total[1:], 1e6] + 0.06, total, np.r_[1e6, total[:-1]] + 0.06])
        choice = np.argmin(options, axis=0)
        back.append(columns + 1 - choice)
        away = np.abs(columns - (i0 + (i1 - i0) * step / len(rows))) / max(len(rows), 1)
        total = np.take_along_axis(options, choice[None], 0)[0] + cost[j] + 0.5 * away
    i = int(np.clip(i1, 0, n - 1))
    path = [(rows[-1], i)]
    for step in range(len(rows) - 1, 0, -1):
        i = int(np.clip(back[step - 1][i], 0, n - 1))
        path.append((rows[step - 1], i))
    path = np.array(path[::-1])
    return path if turned else path[:, ::-1]


def _relief(width, height, openings, losses, cracks, leaks, shift):
    """The wall as maps: height (metres, 0 at the sound lime face), how far the openings' arrises
    are worn back (metres), lime, mud, damp (0..1)."""
    w, h = round(width / TEXEL), round(height / TEXEL)
    x, z = np.meshgrid((np.arange(w) + 0.5) * TEXEL, (np.arange(h) + 0.5) * TEXEL)
    x, z = x.astype(np.float32), z.astype(np.float32)
    sx = shift
    broad = _laid(RELIEF, x, z, 2.6, (sx, sx * 0.7))
    middle = _laid(RELIEF, x, z, 0.83, (sx * 1.9, sx))
    fine = _laid(LIME, x, z, 0.41, (sx, sx * 2.3))
    brick = _laid(BRICK, x, z, TILE[BRICK], (sx, 0.0))
    straw = _laid(MUD, x, z, TILE[MUD], (sx, sx))

    weak = np.full(x.shape, -1.0, np.float32)
    for cx, cz, rx, rz in losses:
        weak = np.maximum(weak, 1.0 - np.hypot((x - cx) / rx, (z - cz) / rz))
    near, corner = np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32)
    for opening in openings:
        edge = _edge_distance(x, z, opening)
        near = np.minimum(near, edge)
        if opening[0] <= 0.0 or opening[2] >= width:   # a true corner keeps a blunt, whole edge
            corner = np.maximum(corner, 1.0 - smooth_step(0.05, 0.30, edge))
    within = np.zeros(x.shape, np.float32)
    for x0, z0, x1, z1 in openings:
        within = np.where((x > x0) & (x < x1) & (z > z0) & (z < z1), near, within)
    weak = np.maximum(weak, 0.10 - near / 0.16 + 0.9 * (broad - 0.5) - 0.30)  # knocked arrises
    rag = 0.95 * (broad - 0.5) + 0.50 * (middle - 0.5) + 0.16 * (fine - 0.5)
    weak = np.maximum(weak, -0.75) - np.maximum(within - 0.05, 0) / 0.05   # a cheek keeps its coat past the broken arris
    weak -= 2.0 * corner
    off = weak + rag
    lime = 1.0 - smooth_step(-0.018, 0.018, off - 0.05)
    deeper = weak + 0.9 * (middle - 0.5) + 0.55 * (0.5 - brick) + 0.12 * (straw - 0.5)
    mud = np.maximum(1.0 - smooth_step(-0.09, 0.09, deeper - 0.27), lime)

    crack = np.zeros(x.shape, np.float32)
    pores = _laid(LIME, x, z, 0.13, (sx, sx * 1.3)) + _laid(MUD, x, z, 0.21, (sx, sx))
    cost = 0.05 + 0.9 * np.clip(0.25 + middle, 0, 1.4) + 1.3 * np.clip(fine, 0, 1.2) + 1.6 * np.clip(pores - 0.5, 0, 1.2)
    for (ax, az), (bx, bz) in cracks:
        ends = [(int(np.clip(b / TEXEL, 2, h - 3)), int(np.clip(a / TEXEL, 2, w - 3))) for a, b in ((ax, az), (bx, bz))]
        path = _crack(cost, *ends)
        for k, (j, i) in enumerate(path):
            t = k / len(path)
            open_w = (1.0 - t) * 1.6 + 0.25 + 0.5 * float(fine[j, i])
            r = int(math.ceil(open_w))
            patch = crack[max(j - r, 0):j + r + 1, max(i - r, 0):i + r + 1]
            jj, ii = np.mgrid[max(j - r, 0):max(j - r, 0) + patch.shape[0], max(i - r, 0):max(i - r, 0) + patch.shape[1]]
            np.maximum(patch, np.clip(open_w - np.hypot(jj - j, ii - i) + 0.3, 0, 1), out=patch)

    # The coat beside a loss or a crack has come loose: its rim stands off the wall.
    rim = np.clip(1.0 - blur(lime, 0.022 / TEXEL), 0.0, 1.0) * lime
    loose = rim * (0.004 + 0.016 * np.clip(broad + middle - 0.75, 0, 1)) + 0.004 * blur(crack, 0.018 / TEXEL) * 4.0
    swell = blur(broad, 0.05 / TEXEL) - 0.5   # the mason's hand: long, shallow waves
    skin = 0.024 * swell + 0.0045 * (broad - 0.5) + 0.0015 * (middle - 0.5) + 0.0012 * (fine - 0.5) + loose
    earth = -0.011 + 0.024 * swell + 0.005 * (broad - 0.5) + 0.005 * (middle - 0.5) + 0.0035 * (straw - 0.5)
    # The courses of kerpiç: the mud between the blocks has washed out deeper than the blocks.
    row = (z + 0.022 * (broad - 0.5) + 0.008 * (middle - 0.5)) / 0.125
    block = (x + 0.02 * (middle - 0.5) + 0.145 * (np.floor(row) % 2)) / 0.29
    bed, head = np.abs(row % 1.0 - 0.5) * 0.125, np.abs(block % 1.0 - 0.5) * 0.29
    joint = np.maximum(smooth_step(0.050, 0.058, bed), smooth_step(0.132, 0.141, head))
    sunk = np.sin(np.floor(block) * 12.9898 + np.floor(row) * 78.233) * 0.004
    core = -0.034 + 0.010 * (brick - 0.5) + 0.010 * swell + sunk - joint * (0.013 + 0.008 * np.clip(middle, 0, 1))
    under = core * (1 - mud) + earth * mud
    level = under * (1 - lime) + skin * lime
    level -= crack * (0.012 + 0.010 * lime)
    knocked = smooth_step(0.55, 0.75, _laid(RELIEF, x, z, 0.47, (sx * 2.7, sx * 1.3)))
    arris = 0.004 + 0.008 * np.clip(broad, 0, 1) + 0.016 * knocked + 0.006 * (fine - 0.5)  # worn round by hands and cloths
    arris = arris - np.sqrt(np.maximum(arris ** 2 - np.maximum(arris - near, 0.0) ** 2, 0.0))

    damp = np.zeros(x.shape, np.float32)
    runs = _read(next((source() / "materials" / LEAK).glob("*_Opacity.jpg")), 2048)[..., 0]
    wander = 0.12 * (blur(broad, 0.13 / TEXEL) - 0.5)   # water finds its way round the bumps
    for cx, wide, reach in leaks:
        side = smooth_step(0.0, 0.75, 1.0 - np.abs(x - cx + 0.45 * (broad - 0.5) + 0.15 * (middle - 0.5)) / (0.72 * wide))
        down = (height - z) / reach
        mark = _take(runs, ((x + cx * 1.7 + wander) / 1.5 % 1.0) * 2046, np.clip(1.0 - down, 0, 1) * 2046)
        soft = 0.5 * np.clip(1.15 - down + 0.6 * (broad - 0.5), 0, 1)
        damp = np.maximum(damp, side * np.clip(mark * (1.05 - 0.6 * down) + soft, 0, 1) * (down < 1.0 + 0.4 * broad))
    foot = np.clip(1.0 - z / (0.22 + 0.55 * np.clip(broad + 0.4 * (middle - 0.5), 0, 1)), 0, 1) ** 0.6
    damp = np.clip(np.maximum(damp, 0.75 * foot), 0, 1)
    return level.astype(np.float32), arris.astype(np.float32), lime, mud, damp


def _fill(make, name, width, height, lime, mud, damp, level, coat, shift):
    """The three scans over each other by the wall's own masks."""

    def mix(factor, a, b, blend="MIX"):
        return make("Mix", {"Factor": factor, "A": a, "B": b}, data_type="RGBA", blend_type=blend).outputs["Result"]

    # What the mesh's 12 mm grid cannot carry goes into a normal map of the same relief.
    rest = level - blur(level, 0.0108 / TEXEL)
    dz, dx = np.gradient(rest, TEXEL)
    steep = np.hypot(dx, dz)   # a photographed edge never turns past the light: no black teeth
    gentle = np.tanh(steep / 1.1) * 1.1 / np.maximum(steep, 1e-6)
    dx, dz = dx * gentle, dz * gentle
    size = np.sqrt(dx * dx + dz * dz + 1.0)
    bend = np.stack([-dx / size, -dz / size, 1.0 / size], axis=-1)
    uv = make("UVMap", uv_map="UVMap").outputs["UV"]
    sheet = make("Mapping", {"Vector": uv, "Scale": (1.0 / width, 1.0 / height, 1.0)}).outputs["Vector"]
    veri = make("TexImage", {"Vector": sheet}, extension="EXTEND",
                image=own(_pack(f"Parca_{name}_veri", np.stack([lime, mud, damp], axis=-1), "Non-Color"), name))
    macro = make("TexImage", {"Vector": sheet}, extension="EXTEND",
                 image=own(_pack(f"Parca_{name}_normal", bend * 0.5 + 0.5, "Non-Color"), name)).outputs["Color"]
    split = make("SeparateColor", {"Color": veri.outputs["Color"]}).outputs

    def scans(folder_name, tile, offset):
        folder = source() / "materials" / folder_name
        place = make("Mapping", {"Vector": uv, "Location": (*offset, 0.0), "Scale": (1 / tile, 1 / tile, 1.0)}).outputs["Vector"]
        out = []
        for kind in ("BaseColor", "Roughness", "Normal"):
            image = scan(next(folder.glob(f"*_{kind}.jpg")), kind != "BaseColor")
            out.append(make("TexImage", {"Vector": place}, image=image).outputs["Color"])
        return out

    tiles = {name_: (shift / TILE[name_]) for name_ in (MUD, BRICK)}
    skin, again = scans(coat, 2.0, (shift, 0.0)), scans(coat, 1.45, (0.37, 0.61))
    earth = scans(MUD, TILE[MUD], (tiles[MUD], tiles[MUD]))
    core = scans(BRICK, TILE[BRICK], (tiles[BRICK], 0.0))
    # Two layings of the same coat, so a two-metre scan never repeats along a six-metre wall.
    patch = make("TexImage", {"Vector": make("Mapping", {"Vector": uv, "Scale": (0.19, 0.23, 1.0)}).outputs["Vector"]},
                 image=scan(next((source() / "materials" / RELIEF).glob("*_Displacement.jpg")), True))
    which = make("MapRange", {"Value": patch.outputs["Color"], "From Min": 0.42, "From Max": 0.58},
                 interpolation_type="SMOOTHSTEP").outputs["Result"]
    skin = [mix(which, a, b) for a, b in zip(skin, again)]
    earth[0] = mix(1.0, make("HueSaturation", {"Saturation": 0.62, "Value": 0.62, "Color": earth[0]}).outputs["Color"],
                   (0.95, 0.90, 0.84, 1), "MULTIPLY")
    core[0] = make("HueSaturation", {"Saturation": 0.66, "Value": 0.62, "Color": core[0]}).outputs["Color"]
    layers = [mix(split["Red"], mix(split["Green"], c, e), s) for c, e, s in zip(core, earth, skin)]
    wet = mix(1.0, layers[0], (0.34, 0.27, 0.19, 1), "MULTIPLY")
    colour = mix(make("Math", {0: split["Blue"], 1: 0.88}, operation="MULTIPLY").outputs[0], layers[0], wet)
    bend = make("VectorMath", {0: make("VectorMath", {0: layers[2], 1: macro}, operation="ADD").outputs[0],
                               1: (0.5, 0.5, 1.0)}, operation="SUBTRACT").outputs[0]
    bend = make("VectorMath", {0: bend, 1: (0.0, 0.0, 0.5)}, operation="ADD").outputs[0]
    bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": layers[1], "Specular IOR Level": 0.2,
                                   "Normal": make("NormalMap", {"Color": bend, "Strength": 1.0}, uv_map="UVMap").outputs["Normal"]})
    make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})


@replaces("duvar")
def build(parent_collection=None, seed=1, width=4.0, height=3.1, openings=((1.6, 0.75, 2.4, 2.1),),
          losses=((0.8, 1.9, 0.6, 0.55), (3.1, 0.5, 0.7, 0.45)), cracks=(((2.4, 2.1), (3.2, 3.0)),),
          leaks=((0.8, 1.0, 1.8),), settle=None, reveal=0.2, coat=LIME, grid=0.012, material=True, name="Duvar"):
    """One wall at the origin: x along it, z up, the room on +Y, the sound lime face at y = 0.
    reveal: how deep the openings' plastered cheeks run. An earlier wall of the same name is
    replaced. Returns [wall]."""
    collection = parent_collection or bpy.context.scene.collection
    shift = (seed * 0.737) % 2.0
    level, arris, lime, mud, damp = _relief(width, height, openings, losses, cracks, leaks, shift)

    def lines(length, marks):
        stops = sorted({0.0, length, *[m for m in marks if 0.0 < m < length]})
        parts = [np.linspace(a, b, max(2, round((b - a) / grid) + 1))[:-1] for a, b in zip(stops, stops[1:])]
        return np.concatenate([*parts, [length]])

    xs = lines(width, [e for o in openings for e in (o[0], o[2])])
    zs = lines(height, [e for o in openings for e in (o[1], o[3])])
    X, Z = np.meshgrid(xs, zs)
    soft = blur(level, 0.9 * grid / TEXEL) - arris
    calm = blur(level, 0.03 / TEXEL)   # what the cheeks read: no tooth is drawn out along them

    def depth(x, z, field=None):
        return _take(soft if field is None else field, np.clip(x / TEXEL - 0.5, 0, soft.shape[1] - 1.01), np.clip(z / TEXEL - 0.5, 0, soft.shape[0] - 1.01))

    # The sheet runs on past its ends, into the next wall, the floor and the ceiling.
    far_x, far_z = X + 0.07 * ((X == width) * 1.0 - (X == 0.0)), Z + 0.07 * ((Z == height) * 1.0 - (Z == 0.0))
    verts = [np.stack([far_x, depth(X, Z), far_z], axis=-1).reshape(-1, 3)]
    flat = [np.stack([X, Z], axis=-1).reshape(-1, 2)]
    index = np.arange(X.size).reshape(X.shape)
    mx, mz = np.meshgrid((xs[1:] + xs[:-1]) / 2, (zs[1:] + zs[:-1]) / 2)
    keep = np.ones(mx.shape, bool)
    for x0, z0, x1, z1 in openings:
        keep &= ~((mx > x0) & (mx < x1) & (mz > z0) & (mz < z1))
    faces = [np.stack([index[:-1, 1:], index[:-1, :-1], index[1:, :-1], index[1:, 1:]], axis=-1)[keep]]
    count = X.size
    inward = np.linspace(0.0, reveal, max(3, round(reveal / grid) + 1))[1:]
    for x0, z0, x1, z1 in openings:
        ix = np.flatnonzero((xs >= x0 - 1e-6) & (xs <= x1 + 1e-6))
        iz = np.flatnonzero((zs >= max(z0, 0.0) - 1e-6) & (zs <= z1 + 1e-6))
        sides = [side for side, real in (((iz, ix[0], 1, 0, True), x0 > 0.0), ((iz, ix[-1], -1, 0, True), x1 < width),
                                         ((ix, iz[-1], 0, -1, False), z1 < height), ((ix, iz[0], 0, 1, False), z0 > 0.02)) if real]
        for run, fixed, sx, sz, upright in sides:
            edge = index[run, fixed] if upright else index[fixed, run]
            ex, ez = X.reshape(-1)[edge], Z.reshape(-1)[edge]
            rows, rings = [edge], []
            for d in inward:
                px, pz = ex + sx * d, ez + sz * d   # the cheek reads the sheet inside the opening
                push = np.maximum(0.014 + 0.35 * depth(np.clip(px, 0, width), np.clip(pz, 0, height), calm), 0.004) * min(d / 0.024, 1.0)  # a blunt corner, then a flat cheek; never behind the old wall's own cheek
                front = verts[0][edge, 1]
                rings.append(np.stack([ex + sx * push, front - (reveal + front) * d / reveal, ez + sz * push], -1))
                flat.append(np.stack([px, pz], -1))
                rows.append(np.arange(count, count + len(edge)))
                count += len(edge)
            verts.extend(rings)
            faces.extend(np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=-1) for a, b in zip(rows, rows[1:]))

    verts, flat, faces = np.concatenate(verts).astype(np.float64), np.concatenate(flat), np.concatenate(faces)
    if settle:
        a, b, fall = settle
        t = np.clip((verts[:, 0] - a) / (b - a), 0, 1)
        verts[:, 2] -= fall * t * t * (3 - 2 * t)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    used = np.zeros(len(faces) * 4, np.int32)
    mesh.loops.foreach_get("vertex_index", used)
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", flat[used].astype(np.float32).ravel())
    unused = np.ones(len(verts), bool)
    unused[used] = False
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(unused)], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y * f.calc_area() for f in bm.faces) < 0.0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.shade_smooth()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material:
        mesh.materials.append(own(scans_material(f"Parca_{name}", lambda make: _fill(make, name, width, height, lime, mud, damp, level, coat, shift)), name))
    return [obj]


def sink(cells, point, normal, length, by=DEEP):
    """Moves the room face of the old wall cells back by that much, so the new wall's losses do
    not run into them. A cell that runs on past the new wall, into the next room, is cut at the
    wall's ends and keeps its face there. point: where the new wall starts. Each cell gets its
    own copy of the mesh; a second call finds the face already moved and does nothing."""
    moved, along = [], Vector((normal.y, -normal.x, 0.0))

    def faced(corner, slack=0.0005):
        return -0.004 < corner.dot(normal) < 0.07 and -slack < corner.dot(along) < length + slack
    for cell in cells:
        world = cell.matrix_world
        corners = [world @ v.co - point for v in cell.data.vertices]
        close = [c.dot(along) for c in corners if -0.004 < c.dot(normal) < 0.07]
        if not close or len(close) == len(corners) or max(close) < 0.01 or min(close) > length - 0.01:
            continue
        if cell.data.users > 1:
            cell.data = cell.data.copy()
        bm = bmesh.new()
        bm.from_mesh(cell.data)
        bm.transform(world)
        for at, out in ((0.0, -1.0), (length, 1.0)):
            if not min(close) + 0.002 < at < max(close) - 0.002:
                continue
            for step in (0.0, 0.001):   # two cuts 1 mm apart: the step between the faces
                bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=point + along * (at + out * step), plane_no=along)
        for v in bm.verts:
            if faced(v.co - point):
                v.co -= normal * ((v.co - point).dot(normal) + by)
        bm.transform(world.inverted())
        bm.to_mesh(cell.data)
        bm.free()
        moved.append(cell)
    return moved


def walls(room, collection, floor=3.0, seed=1, cells=None, only=None, **options):
    """Builds a room's walls (ROOMS) in place and sinks the old cells behind them (by default
    every GU- mesh of the scene whose face lies on the wall's line)."""
    bpy.context.view_layer.update()
    if cells is None:
        cells = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("GU-")]
    out = []
    for k, plan in enumerate(ROOMS[room]):
        if only and plan["name"] not in only:
            continue
        given = {key: value for key, value in plan.items() if key not in ("name", "at", "turn")}
        obj, = build(collection, seed=seed + 3 * k, name=f"Duvar_{room}_{plan['name']}", **{"openings": (), **given, **options})
        turn = math.radians(plan["turn"])
        obj.matrix_world = Matrix.Translation((*plan["at"], floor)) @ Matrix.Rotation(turn, 4, "Z")
        sink(cells, Vector((*plan["at"], floor)), Vector((-math.sin(turn), math.cos(turn), 0.0)), plan["width"])
        out.append(obj)
    return out


if __name__ == "__main__":
    demo = bpy.data.collections.new("Duvar_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=2)
