"""Hanging shrub roots for frame 2 (ESKIME K2-6), Claude's part (docs/codex/GEOMETRY.md §5).

build() hangs a cluster of tapering, branching roots downward from a small area around the
world origin (z = 0 is where they leave the ceiling gap or the wall joint). Every root is a
tube of quad rings, so it can be bent, pinned or cloth-simulated later; tips close in a small
fan. One mesh object per cluster, no material.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import new_object, seeded, tube  # noqa: E402


def _walk(rng, start, direction, length, step, gravity, wiggle, wall_axis=None):
    """A hanging path: mostly down, with kinks where a dried root once caught on something."""
    points = [start.copy()]
    current = direction.normalized()
    travelled = 0.0
    down = Vector((0.0, 0.0, -1.0))
    while travelled < length:
        kick = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.3))) * wiggle
        if rng.random() < 0.08:
            kick *= 3.0
        current = (current + down * gravity + kick).normalized()
        if wall_axis is not None and (points[-1] + current * step).dot(wall_axis) < 0.0:
            current -= wall_axis * current.dot(wall_axis) * 1.5
            current.normalize()
        points.append(points[-1] + current * step)
        travelled += step
    return points


def _radii(count, base, tip):
    """Root taper: thick near the base, long thin end, never thinner than tip."""
    out = []
    for i in range(count):
        t = i / max(count - 1, 1)
        out.append(tip + (base - tip) * (1.0 - t) ** 1.6)
    return out


def build(parent_collection=None, seed=1, roots=9, length=(0.5, 1.4), spread=0.16,
          base_radius=(0.007, 0.016), branches=2, rootlets=14, wall_axis=None, name="Kokler"):
    """Builds one root cluster and returns [object].

    roots: main roots; length: (min, max) hanging length in metres; spread: radius in metres of
    the area they leave; base_radius: (min, max) radius of a main root where it leaves the gap;
    branches: side roots per main root (0-4); rootlets: fine hair roots for the whole cluster;
    wall_axis: None for roots through a ceiling gap, or the wall's outward normal as (x, y, z)
    for roots that come out of a wall joint and must stay in front of it.
    """
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    axis = Vector(wall_axis).normalized() if wall_axis else None
    bm = bmesh.new()
    for _ in range(roots):
        angle = rng.uniform(0, math.tau)
        radius = spread * math.sqrt(rng.random())
        start = Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.01))
        if axis is not None:
            start -= axis * start.dot(axis)
        first = Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), -1.0))
        if axis is not None:
            first += axis * 0.6
        main_len = rng.uniform(*length)
        step = 0.022
        path = _walk(rng, start, first, main_len, step, gravity=0.35, wiggle=0.22, wall_axis=axis)
        base = rng.uniform(*base_radius)
        radii = _radii(len(path), base, 0.0007)
        tube(bm, path, radii, sides=8, rng=rng)
        for _ in range(max(0, min(branches, 4))):
            k = rng.randint(3, max(4, len(path) // 2))
            parent_r = radii[k]
            tangent = (path[k + 1] - path[k]).normalized()
            side = tangent.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.2))).normalized()
            child_dir = (tangent + side * rng.uniform(0.6, 1.3)).normalized()
            child_len = main_len * rng.uniform(0.25, 0.6)
            child = _walk(rng, path[k], child_dir, child_len, 0.018, gravity=0.3, wiggle=0.26, wall_axis=axis)
            tube(bm, child, _radii(len(child), parent_r * 0.55, 0.0005), sides=6, rng=rng)
    for _ in range(rootlets):
        angle = rng.uniform(0, math.tau)
        radius = spread * 1.2 * math.sqrt(rng.random())
        start = Vector((math.cos(angle) * radius, math.sin(angle) * radius, 0.005))
        if axis is not None:
            start -= axis * start.dot(axis)
        hair = _walk(rng, start, Vector((0, 0, -1)), rng.uniform(0.08, 0.3), 0.015, gravity=0.25,
                     wiggle=0.35, wall_axis=axis)
        tube(bm, hair, _radii(len(hair), rng.uniform(0.0009, 0.0016), 0.0004), sides=4, rng=rng)
    obj = new_object(name, bm, collection, sharp_angle=80.0)
    obj["claude_part"] = "kokler"
    obj["seed"] = seed
    return [obj]


if __name__ == "__main__":
    demo = bpy.data.collections.new("Kokler_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=3)
    side = build(demo, seed=8, roots=5, wall_axis=(0.0, -1.0, 0.0), name="Kokler_duvar")[0]
    side.location.x = 0.6
