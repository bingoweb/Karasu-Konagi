"""Stale tandır bread and gnawed crumbs for frame 4 (ESKIME K4-6), Claude's part
(docs/codex/GEOMETRY.md §5).

Tandır bread of the region is a thin round sheet, 35-50 cm across and 2-4 mm thick, with
blisters where it rose against the oven wall. Left on a sini for decades it dries, curls
up at the edge, cracks into torn wedges, and mice gnaw scalloped bites out of its rim.
Each piece is a closed polar-grid sheet (quads, a small fan at the centre) with real
thickness; crumbs are small rigid lumps. Pieces lie flat around the origin, z = 0 at their
underside. No material: the mould and the burnt spots belong to the material stage.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import new_object, seeded  # noqa: E402


def _noise1(rng, count, amount):
    """Smooth periodic noise sampled at count points (sum of a few harmonics)."""
    terms = [(k, rng.uniform(0, math.tau), amount * rng.uniform(0.3, 1.0) / k) for k in (2, 3, 5, 8)]
    return [sum(a * math.sin(k * math.tau * i / count + p) for k, p, a in terms) for i in range(count)]


def bread_piece(bm, rng, radius=0.2, thickness=0.003, span=(0.0, math.tau), rings=12, sectors=48,
                curl=0.025, blisters=7, bites=0, inner=0.0):
    """One sheet: full round when span covers 2π, otherwise a torn piece between two jagged
    tear lines; inner > 0 (fraction of the radius) also tears the piece away from the centre."""
    a0, a1 = span
    full = (a1 - a0) >= math.tau - 1e-6
    count = sectors if full else sectors + 1
    rim = _noise1(rng, count, 0.06)
    inner_rim = _noise1(rng, count, 0.25)
    bite_at = [(rng.uniform(a0 + 0.2, a1 - 0.2), rng.uniform(0.012, 0.03)) for _ in range(bites)]

    def tear_line():
        walk, value = [], 0.0
        for _ in range(rings + 1):
            value = max(-0.35, min(0.35, value + rng.gauss(0.0, 0.07)))
            walk.append(value)
        return walk

    tear, tear2 = tear_line(), tear_line()
    blist = [(Vector((rng.uniform(-0.7, 0.7) * radius, rng.uniform(-0.7, 0.7) * radius, 0)),
              rng.uniform(0.008, 0.02), rng.uniform(0.0015, 0.004)) for _ in range(blisters)]
    curl_dir = rng.uniform(0, math.tau)
    first = 1 if inner <= 0 else 0

    def point(i, j):
        t = i / rings
        if inner > 0:
            t = inner * (1.0 + inner_rim[j % count]) + (1.0 - inner) * i / rings
        angle = a0 + (a1 - a0) * j / sectors
        if not full:
            spread = (a1 - a0) * min(1.0, i / max(rings * 0.25, 1))
            if j == 0:
                angle += tear[i] * spread
            elif j == sectors:
                angle += tear2[i] * spread
            else:
                angle += (tear[i] * (1 - j / sectors) + tear2[i] * j / sectors) * spread
        r = radius * t * (1.0 + rim[j % count])
        for centre, width in bite_at:
            d = math.atan2(math.sin(angle - centre), math.cos(angle - centre)) * radius
            if abs(d) < width:
                r -= math.sqrt(max(width * width - d * d, 0.0)) * (i / rings) ** 4
        x, y = math.cos(angle) * r, math.sin(angle) * r
        lift = curl * (r / radius) ** 2.2 * (1.0 + 0.6 * math.cos(angle - curl_dir))
        bump = 0.0
        for centre, width, height in blist:
            d2 = (x - centre.x) ** 2 + (y - centre.y) ** 2
            bump += height * math.exp(-d2 / (width * width))
        return x, y, lift, bump

    top, bottom = {}, {}
    for i in range(first, rings + 1):
        for j in range(count):
            x, y, lift, bump = point(i, j)
            jitter = rng.uniform(-0.0004, 0.0004)
            top[i, j] = bm.verts.new((x, y, lift + thickness + bump + jitter))
            bottom[i, j] = bm.verts.new((x, y, lift + bump * 0.6))
    if first == 1:
        ctop = bm.verts.new((0, 0, thickness))
        cbot = bm.verts.new((0, 0, 0))
    for j in range(sectors):
        k = (j + 1) % count
        if first == 1:
            bm.faces.new((ctop, top[1, j], top[1, k]))
            bm.faces.new((cbot, bottom[1, k], bottom[1, j]))
        else:
            bm.faces.new((top[0, k], bottom[0, k], bottom[0, j], top[0, j]))
        for i in range(first, rings):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, k], top[i, k]))
            bm.faces.new((bottom[i, k], bottom[i + 1, k], bottom[i + 1, j], bottom[i, j]))
        bm.faces.new((top[rings, j], bottom[rings, j], bottom[rings, k], top[rings, k]))
    if not full:
        for j, flip in ((0, False), (sectors, True)):
            for i in range(first, rings):
                quad = [top[i, j], bottom[i, j], bottom[i + 1, j], top[i + 1, j]]
                bm.faces.new(list(reversed(quad)) if flip else quad)
            if first == 1:
                end = [ctop, cbot, bottom[1, j], top[1, j]]
                bm.faces.new(list(reversed(end)) if flip else end)


def crumb(bm, rng, size, origin):
    """A small dry lump: a distorted, flattened icosphere (rigid, triangles allowed)."""
    result = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size / 2)
    for v in result["verts"]:
        v.co.x *= rng.uniform(0.7, 1.3)
        v.co.y *= rng.uniform(0.7, 1.3)
        v.co.z *= rng.uniform(0.35, 0.6)
        v.co += origin + Vector((0, 0, size * 0.22))


def build(parent_collection=None, seed=1, wedges=3, whole=False, radius=0.21, crumbs=30,
          crumb_spread=0.35, name="Ekmek"):
    """Builds torn bread wedges (and a whole round sheet if whole=True), each a separate object,
    and one object holding the gnawed crumbs scattered on the floor; returns the objects."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    out = []
    if whole:
        bm = bmesh.new()
        bread_piece(bm, rng, radius=radius, bites=2)
        obj = new_object(f"{name}_butun", bm, collection, sharp_angle=60.0)
        out.append(obj)
    start = rng.uniform(0, math.tau)
    for k in range(wedges):
        span = rng.uniform(0.8, 1.9)
        bm = bmesh.new()
        bread_piece(bm, rng, radius=radius * rng.uniform(0.85, 1.05), span=(start, start + span),
                    curl=rng.uniform(0.015, 0.035), bites=rng.randint(0, 2), sectors=24)
        mid = start + span / 2
        start += span + rng.uniform(0.1, 0.4)
        obj = new_object(f"{name}_parca_{k + 1}", bm, collection, sharp_angle=60.0)
        push = rng.uniform(0.03, 0.07)
        obj.location = (math.cos(mid) * push, math.sin(mid) * push, 0.0)
        obj.rotation_euler.z = rng.uniform(-0.15, 0.15)
        out.append(obj)
    if crumbs:
        bm = bmesh.new()
        for _ in range(crumbs):
            r = crumb_spread * math.sqrt(rng.random())
            a = rng.uniform(0, math.tau)
            crumb(bm, rng, rng.uniform(0.003, 0.014), Vector((math.cos(a) * r, math.sin(a) * r, 0)))
        obj = new_object(f"{name}_kirinti", bm, collection, sharp_angle=40.0)
        obj.location.x = 0.5
        out.append(obj)
    for obj in out:
        obj["claude_part"] = "ekmek"
    return out


if __name__ == "__main__":
    demo = bpy.data.collections.new("Ekmek_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=2, whole=True)
