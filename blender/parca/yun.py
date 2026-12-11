"""Old matted wool spilling out of a torn cushion seam for frame 4 (ESKIME K4-1), Claude's part
(docs/codex/GEOMETRY.md §5).

Cushion wool that has sat fifty years is no longer fluffy: it is matted into flattened, lumpy
clots that hang out of the tear in a chain, sag over the cushion edge and slump on the seat, with
a few loose locks and single fibres curling off the clots. Clots are quad spheres (subdivided
cubes) pushed by low-frequency noise and flattened by gravity; locks are thin quad tubes.

Origin = the tear opening. The spill leaves along +X and drops by `drop` metres over its length
(set the drop to the height of the cushion edge above the seat or floor). Align the object's +X
with the outward normal of the torn seam; ChatGPT only places, rotates and scales it.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import new_object, seeded, tube  # noqa: E402


def clot(bm, rng, centre, size, flatten=0.55):
    """One matted clot: a quad sphere with lumpy noise, flattened downwards."""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=5, use_grid_fill=True)
    offset = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))
    for v in tmp.verts:
        d = v.co.normalized()
        lump = 1.0 + 0.28 * noise.noise(d * 1.6 + offset) + 0.12 * noise.noise(d * 4.5 + offset)
        p = d * (size / 2) * lump
        p.z *= flatten
        if p.z < 0:
            p.z *= 0.6
        v.co = centre + p
    mesh = bpy.data.meshes.new("_yun_tmp")
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def build(parent_collection=None, seed=1, length=0.2, drop=0.09, clots=14, locks=0, name="Yun"):
    """Builds the spill as one object (clots and locks together) and returns it in a list."""
    collection = parent_collection or bpy.context.scene.collection
    rng = seeded(seed)
    bm = bmesh.new()
    path = []
    for k in range(clots):
        t = (k / max(clots - 1, 1)) ** 1.3
        x = length * t
        z = -drop * (t ** 1.8)
        y = rng.uniform(-0.06, 0.06) * (1.0 - 0.4 * t) + 0.02 * math.sin(t * 3.0)
        size = 0.09 * (1.0 - 0.5 * t) * rng.uniform(0.75, 1.2)
        centre = Vector((x, y, z + size * 0.15 + rng.uniform(-0.01, 0.015)))
        path.append((centre, size))
        clot(bm, rng, centre, size)
    for _ in range(locks):
        centre, size = path[rng.randrange(len(path))]
        start = centre + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.4, 0.4), rng.uniform(0, 0.15))) * size
        direction = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.3))).normalized()
        lock_len = rng.uniform(0.02, 0.05)
        points = []
        curl = rng.uniform(4, 9)
        side = direction.orthogonal().normalized()
        up = direction.cross(side)
        for i in range(7):
            s = i / 6
            p = start + direction * lock_len * s
            p += (side * math.cos(curl * s) + up * math.sin(curl * s)) * 0.012 * s
            p.z -= 0.01 * s * s
            points.append(p)
        radii = [0.007 * (1.0 - 0.5 * i / 6) for i in range(7)]
        tube(bm, points, radii, 5, rng, wobble=0.25)
    obj = new_object(name, bm, collection, sharp_angle=70.0)
    obj["claude_part"] = "yun"
    return [obj]


if __name__ == "__main__":
    demo = bpy.data.collections.new("Yun_ornek")
    bpy.context.scene.collection.children.link(demo)
    build(demo, seed=2)
