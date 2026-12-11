"""A cloth knot with two hanging tails for frame 4 (ESKIME K4-6: the cloth tied over the
covered photographs; also a bundle or a headscarf), Claude's part (docs/codex/GEOMETRY.md §5).

A real knot in thin cotton is a short, twisted, pinched roll with the gathered fabric bunching
into it from both sides, and two tails that fall from it as folded, slightly twisted ribbons.
Everything is quads with real thickness (2 mm), so ChatGPT can add a Cloth or a Solidify-free
material without holes. The knot sits at the origin, the gathers leave along ±X, the tails
hang towards -Z. Rotate it so -Z points down along the cloth it ties.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import new_object, seeded  # noqa: E402


def _closed_grid(bm, rows, cols, point):
    """A closed sheet with thickness: rows × cols points on two layers, wrapped along cols
    when the first and last columns meet; point(i, j, side) returns the position."""
    top = [[bm.verts.new(point(i, j, 1)) for j in range(cols)] for i in range(rows)]
    bot = [[bm.verts.new(point(i, j, -1)) for j in range(cols)] for i in range(rows)]
    for i in range(rows - 1):
        for j in range(cols - 1):
            bm.faces.new((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]))
            bm.faces.new((bot[i][j], bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1]))
    for i in range(rows - 1):
        bm.faces.new((top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0]))
        bm.faces.new((top[i][-1], bot[i][-1], bot[i + 1][-1], top[i + 1][-1]))
    for j in range(cols - 1):
        bm.faces.new((top[0][j], bot[0][j], bot[0][j + 1], top[0][j + 1]))
        bm.faces.new((top[-1][j], top[-1][j + 1], bot[-1][j + 1], bot[-1][j]))


def tail(bm, rng, origin, length, width, sway, thickness=0.002, rows=14, cols=7):
    """A hanging ribbon: tapered, folded across its width, swinging and twisting as it falls."""
    folds = rng.uniform(1.5, 2.5)
    twist = rng.uniform(-0.8, 0.8)
    phase = rng.uniform(0, math.tau)

    def point(i, j, side):
        s = i / (rows - 1)
        u = j / (cols - 1) - 0.5
        w = width * (1.0 - 0.35 * s) * (0.75 + 0.25 * (1 - s))
        angle = twist * s
        across = Vector((math.cos(angle), math.sin(angle), 0.0))
        normal = Vector((-math.sin(angle), math.cos(angle), 0.0))
        fold = 0.012 * math.sin(u * math.pi * 2 * folds + phase) * (0.4 + s)
        centre = origin + Vector((sway * s * s, 0.01 * math.sin(s * 3 + phase), -length * s))
        return centre + across * (u * w) + normal * (fold + side * thickness / 2)

    _closed_grid(bm, rows, cols, point)


def knot_core(bm, rng, size, thickness=0.002, rows=10, cols=16):
    """The twisted roll: a squashed, pinched tube whose surface is a thin closed sheet."""
    def point(i, j, side):
        s = i / (rows - 1) - 0.5
        a = math.tau * 0.93 * j / (cols - 1)
        r = size * (0.7 - 0.3 * abs(s) * 2) * (1.0 + 0.12 * math.sin(3 * a + s * 4))
        r += side * thickness / 2
        twist = s * 1.6
        y = math.cos(a + twist) * r
        z = math.sin(a + twist) * r * 0.8
        return Vector((s * size * 1.1, y, z))

    _closed_grid(bm, rows, cols, point)


def gathers(bm, rng, size, reach, thickness=0.002, rows=10, cols=11):
    """Fabric bunching into the knot from both sides: fans of pleats that widen away from it."""
    for direction in (-1, 1):
        phase = rng.uniform(0, math.tau)

        def point(i, j, side, direction=direction, phase=phase):
            s = i / (rows - 1)
            u = j / (cols - 1) - 0.5
            w = size * 0.5 + reach * 0.9 * s
            pleat = (0.01 + 0.02 * (1 - s)) * math.sin(u * math.pi * 7 + phase)
            x = direction * (size * 0.45 + reach * s)
            z = -reach * 0.55 * s ** 1.4 + 0.012 * math.sin(s * math.pi)
            return Vector((x * (1.0 - 0.25 * s), u * w, z + pleat + side * thickness / 2))

        _closed_grid(bm, rows, cols, point)


def build(parent_collection=None, seed=1, size=0.06, reach=0.14, tail_length=(0.16, 0.22),
          tail_width=0.06, name="Dugum"):
    """Builds the knot, its gathers and two tails as one object and returns it in a list."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    bm = bmesh.new()
    knot_core(bm, rng, size)
    gathers(bm, rng, size, reach)
    for k, sx in enumerate((-0.25, 0.3)):
        tail(bm, rng, Vector((sx * size, 0.0, -size * 0.3)), rng.uniform(*tail_length),
             tail_width * rng.uniform(0.85, 1.1), sway=(-1 if k == 0 else 1) * rng.uniform(0.02, 0.05))
    obj = new_object(name, bm, collection, sharp_angle=80.0)
    obj["claude_part"] = "dugum"
    return [obj]


if __name__ == "__main__":
    demo = bpy.data.collections.new("Dugum_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=2)
