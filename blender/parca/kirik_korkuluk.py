"""Broken square balusters, a split tread and a hanging tread fragment for frame 2
(ESKIME K2-3, K2-4), Claude's part (docs/codex/GEOMETRY.md §5).

Every member is a hand-dressed timber: a rectangular section whose outline is the edge of an
nx × ny grid, rings every 2-5 cm along the grain, worn corners, a slight bow and twist. A
broken end is a grid cap whose cells are pulled out along the grain as splinters, so the
break reads as torn fibres, not a saw cut. Quads everywhere except the splinter tips.
Members run along +Z from z = 0; place and rotate them yourself. No material.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import new_object, seeded  # noqa: E402


def _outline(width, depth, nx, ny, wear):
    """Counter-clockwise points around an nx × ny grid edge; corners pulled in by wear."""
    pts = []
    for i in range(nx):
        pts.append((i, 0))
    for j in range(1, ny):
        pts.append((nx - 1, j))
    for i in range(nx - 2, -1, -1):
        pts.append((i, ny - 1))
    for j in range(ny - 2, 0, -1):
        pts.append((0, j))
    out = []
    for i, j in pts:
        x = (i / (nx - 1) - 0.5) * width
        y = (j / (ny - 1) - 0.5) * depth
        if i in (0, nx - 1) and j in (0, ny - 1):
            x -= math.copysign(wear, x)
            y -= math.copysign(wear, y)
        out.append((i, j, x, y))
    return out


def _splinters(rng, nx, ny, depth_max, fibre_axis):
    """How far each cap cell reaches past the break, in metres.

    A snapped timber tears on a slant: one side of the section reaches furthest, the other
    breaks short. The growth layers run across the section in lines (fibre_axis), so cells
    in one line tear together; neighbouring lines differ a little, one or two lines tear out
    as long slivers that taper toward the short side."""
    lines = nx if fibre_axis == 0 else ny
    along = ny if fibre_axis == 0 else nx
    grid = [[0.0] * ny for _ in range(nx)]
    offset = 0.0
    sliver = {rng.randrange(lines): rng.uniform(0.35, 0.6)}
    for _ in range(max(1, lines // 8)):
        if rng.random() < 0.6:
            sliver[rng.randrange(lines)] = rng.uniform(0.15, 0.45)
    high_side = rng.random() < 0.5
    for line in range(lines):
        offset += rng.gauss(0.0, depth_max * 0.09)
        offset *= 0.85
        u = line / max(lines - 1, 1)
        slant = (u if high_side else 1.0 - u) * depth_max * 0.5
        for k in range(along):
            value = slant + offset + rng.uniform(0.0, depth_max * 0.04)
            if line in sliver:
                value += sliver[line] * depth_max
            value = min(max(value, 0.002), depth_max)
            if fibre_axis == 0:
                grid[line][k] = value
            else:
                grid[k][line] = value
    return grid


def timber(bm, rng, width, depth, length, nx=9, ny=9, step=0.04, wear=0.004, bow=0.006,
           twist_deg=1.5, top_break=0.0, bottom_break=0.0):
    """One dressed timber member into bm. top_break / bottom_break: splinter depth in metres
    (0 for a sound, slightly rounded end)."""
    outline = _outline(width, depth, nx, ny, wear)
    rings_z = []
    z = 0.0
    while z < length - 1e-6:
        rings_z.append(z)
        z += step * rng.uniform(0.8, 1.2)
    rings_z.append(length)
    bow_dir = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized()
    twist = math.radians(rng.uniform(-twist_deg, twist_deg))

    def place(x, y, zz):
        t = zz / max(length, 1e-6)
        a = twist * t
        xr = x * math.cos(a) - y * math.sin(a)
        yr = x * math.sin(a) + y * math.cos(a)
        off = bow_dir * (bow * math.sin(math.pi * t))
        return Vector((xr + off.x, yr + off.y, zz))

    rings = []
    for zz in rings_z:
        ring = []
        for _, _, x, y in outline:
            jitter = 0.0006
            ring.append(bm.verts.new(place(x + rng.uniform(-jitter, jitter),
                                           y + rng.uniform(-jitter, jitter), zz)))
        rings.append(ring)
    count = len(outline)
    for a, b in zip(rings, rings[1:]):
        for k in range(count):
            bm.faces.new((a[k], a[(k + 1) % count], b[(k + 1) % count], b[k]))

    def cap(ring, zz, sign, splinter):
        fibre = 0 if width >= depth else 1
        pull = _splinters(rng, nx, ny, splinter, fibre) if splinter > 0 else None
        grid = {}
        for idx, (i, j, _, _) in enumerate(outline):
            grid[(i, j)] = ring[idx]
            if pull is not None:
                grid[(i, j)].co.z = zz + sign * pull[i][j]
        for i in range(1, nx - 1):
            for j in range(1, ny - 1):
                x = (i / (nx - 1) - 0.5) * width
                y = (j / (ny - 1) - 0.5) * depth
                lift = pull[i][j] if pull is not None else rng.uniform(-0.0008, 0.0008)
                grid[(i, j)] = bm.verts.new(place(x, y, zz + sign * lift))
        for i in range(nx - 1):
            for j in range(ny - 1):
                quad = [grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]]
                bm.faces.new(quad if sign > 0 else list(reversed(quad)))

    cap(rings[-1], length, 1.0, top_break)
    cap(rings[0], 0.0, -1.0, bottom_break)


def split_tread(bm, rng, length=0.95, width=0.28, thickness=0.04, split_from=0.0,
                split_length=0.62, gap=0.006, nose_drop=0.03, step=0.03, rows=9):
    """A tread split along its length from one end, its nose dropped at the far end.
    The board runs along +X from x = 0, width along +Y, top at z = 0."""
    seam = rows // 2
    cols = []
    x = 0.0
    while x < length - 1e-6:
        cols.append(x)
        x += step
    cols.append(length)
    wander = [rng.uniform(-0.004, 0.004) for _ in cols]
    top, bottom = [], []
    for c, xx in enumerate(cols):
        t = xx / length
        drop = -nose_drop * t * t
        in_split = split_from <= xx <= split_from + split_length
        s = (xx - split_from) / split_length if in_split else 1.0
        open_w = gap * max(0.0, 1.0 - s) ** 0.7 if in_split else 0.0
        open_d = thickness * 0.92 * max(0.0, 1.0 - s) ** 0.5 if in_split else 0.0
        open_w = max(open_w, 0.0004)
        open_d = max(open_d, 0.0004)
        row_top, row_bottom = [], []
        for r in range(rows + 2):
            if r <= seam:
                y = (r / seam) * (width / 2 - open_w / 2)
            else:
                y = width / 2 + open_w / 2 + ((r - seam - 1) / (rows - seam)) * (width / 2 - open_w / 2)
            y = min(max(y, 0.0), width)
            y += wander[c] if 0 < r < rows + 1 else 0.0
            z = drop + rng.uniform(-0.0005, 0.0005)
            row_top.append(bm.verts.new((xx, y, z)))
            row_bottom.append(bm.verts.new((xx, y, drop - thickness)))
        crack = bm.verts.new((xx, width / 2 + wander[c], drop - open_d))
        top.append((row_top, crack))
        bottom.append(row_bottom)
    n = rows + 2
    for (ta, ca), (tb, cb), ba, bb in zip(top, top[1:], bottom, bottom[1:]):
        for r in range(n - 1):
            if r == seam:
                bm.faces.new((ta[r], ca, cb, tb[r]))
                bm.faces.new((ca, ta[r + 1], tb[r + 1], cb))
            else:
                bm.faces.new((ta[r], ta[r + 1], tb[r + 1], tb[r]))
            bm.faces.new((ba[r + 1], ba[r], bb[r], bb[r + 1]))
        bm.faces.new((ta[0], tb[0], bb[0], ba[0]))
        bm.faces.new((tb[-1], ta[-1], ba[-1], bb[-1]))
    for (ring, crack), base, sign in ((top[0], bottom[0], 1), (top[-1], bottom[-1], -1)):
        for r in range(n - 1):
            if r == seam:
                face = [ring[r], crack, ring[r + 1], base[r + 1], base[r]]
            else:
                face = [ring[r], ring[r + 1], base[r + 1], base[r]]
            bm.faces.new(face if sign < 0 else list(reversed(face)))


def build(parent_collection=None, seed=1, balusters=4, baluster_size=0.045, baluster_length=0.82,
          tread=True, fragment=True, name="KirikKorkuluk"):
    """Builds the fallen balusters (snapped, splintered), a split tread and a hanging tread
    fragment as separate objects laid out side by side; returns the objects."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    out = []
    for k in range(balusters):
        bm = bmesh.new()
        kind = k % 3
        if kind == 0:
            length = baluster_length * rng.uniform(0.45, 0.7)
            timber(bm, rng, baluster_size, baluster_size * rng.uniform(0.92, 1.05), length,
                   top_break=rng.uniform(0.03, 0.07), wear=0.005)
        elif kind == 1:
            length = baluster_length * rng.uniform(0.3, 0.55)
            timber(bm, rng, baluster_size, baluster_size, length,
                   top_break=rng.uniform(0.02, 0.05), bottom_break=rng.uniform(0.02, 0.06), wear=0.005)
        else:
            timber(bm, rng, baluster_size, baluster_size, baluster_length * rng.uniform(0.95, 1.0),
                   bottom_break=rng.uniform(0.04, 0.08), wear=0.006)
        obj = new_object(f"{name}_cubuk_{k + 1}", bm, collection)
        obj.location.x = k * 0.12
        obj["claude_part"] = "kirik_korkuluk"
        out.append(obj)
    if tread:
        bm = bmesh.new()
        split_tread(bm, rng)
        obj = new_object(f"{name}_basamak_yarik", bm, collection)
        obj.location = (0.0, 0.25, 0.0)
        obj["claude_part"] = "kirik_korkuluk"
        out.append(obj)
    if fragment:
        bm = bmesh.new()
        timber(bm, rng, 0.27, 0.038, 0.46, nx=25, ny=4, step=0.03, wear=0.003, bow=0.004,
               top_break=0.09)
        obj = new_object(f"{name}_basamak_parca", bm, collection)
        obj.location = (-0.4, 0.0, 0.0)
        obj["claude_part"] = "kirik_korkuluk"
        out.append(obj)
    return out


if __name__ == "__main__":
    demo = bpy.data.collections.new("KirikKorkuluk_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=4)
