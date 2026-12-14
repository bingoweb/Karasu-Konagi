"""Frame 4: the face under the cloth that covers the three photographs (KORKU-KARELER Kare 4.2).

The tied cloth hangs over the three frames. Over the third, the last one, it is wet and clings to
something that stands between it and the photograph: a face of life size, the mouth open further than
a mouth goes. There is nothing behind the cloth but the photograph: the relief is the cloth's own.

The cloth is a simulation over figur.py's anatomy, laid down on it and then drawn in by the water.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca import dugum

from sahne.figur import Figure, _asset, turn
from sahne.kursu import CLOTH
from sahne.ortak import fbm, smooth_step
from sahne.tarama import Canvas, aged
from sahne.zehra import _fall, _grid, _object, _second, _thicken, cloth_material

TAG = "K4_yuz"


def _blur(a, cells):
    """A two-dimensional average that keeps the edges' values."""
    reach = max(1, round(2.5 * cells))
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / cells) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        pad = [(reach, reach) if k == axis else (0, 0) for k in (0, 1)]
        a = np.apply_along_axis(np.convolve, axis, np.pad(a, pad, mode="edge"), kernel, mode="valid")
    return a


def _face(at, nose, yaw, nod, size):
    """The head in the cloth's plane: u to the visitor's right, v up, w out of the wall. Only its front.
    Returns (its vertices, its quads), and where its eyes and its mouth are (u, v from at)."""
    figure = Figure("kadin_ciglik")
    keep = figure.part(["head", "neck_01"], 0.6)
    used, quads = np.unique(figure.quads[keep[figure.quads].all(axis=1)], return_inverse=True)
    eyes = _asset()["kadin_ciglik_goz"]
    middle = eyes[:, :3].mean(axis=0) - (0.0, 0.0, 0.035)
    v = (figure.rest[used] - middle) @ turn((0, 0, 1), yaw).T @ turn((1, 0, 0), nod).T * size
    down = np.maximum(-v[:, 2] - 0.02, 0.0)
    v[:, 2] -= 0.50 * down  # the jaw hangs lower than a jaw does
    flat = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    flat[:, 2] += nose - flat[:, 2].max()
    mouth = eyes[:, :3].mean(axis=0) + (0.0, -0.022, -0.098)
    e = (np.vstack([eyes[:, :3], mouth]) - middle) @ turn((0, 0, 1), yaw).T @ turn((1, 0, 0), nod).T * size
    e[:, 2] -= 0.50 * np.maximum(-e[:, 2] - 0.02, 0.0)
    return (flat + (at[0], at[1], 0.0), quads.reshape(-1, 4)), np.stack([e[:, 0], e[:, 2]], axis=1)


def build(parent_collection=None, seed=1, cover=(1.56, 2.58, 5.14, 5.78), wall=0.45, face=(2.38, 5.50), knot=(1.91, 5.50),
          frames=((1.63, 1.89), (1.94, 2.20), (2.25, 2.51)), frame_z=(5.34, 5.68), name="Yuz_ortu"):
    """The cover hangs on a wall that looks to +y. cover: its edges (x, x, z, z); wall: the front of the
    frames (y); face and knot: their middles (x, z); frames: each one's edges (x), under it.
    Returns [the cloth, the knot]."""
    collection = parent_collection or bpy.context.scene.collection
    for old in list(collection.objects):
        if old.get("claude_scene") == TAG and old.name in (name, name + "_dugum"):
            mesh = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
    # The cloth's plane: u = -x, v = z, w = y - wall, so that it may fall on the face from above.
    u, v, quads = _grid((-cover[1], cover[2]), (-cover[0], cover[3]), 0.0055)
    (head, head_quads), eyes = _face((-face[0], face[1]), 0.153, -0.32, 0.16, 1.12)
    lips = eyes[2] + (0.020, 0.030)  # dragged up and aside: no jaw opens there
    sockets = ((eyes[0], 0.030, 0.040), (eyes[1], 0.031, 0.020))  # one lid is still there
    tree = BVHTree.FromPolygons(head.tolist(), [tuple(q) for q in head_quads])

    def relief(p, q):
        """What stands under the cloth there: the wall, the frames, the face; the open mouth is a hollow."""
        out = np.full(p.shape, -0.045)
        for a, b in frames:
            out[(p > -b) & (p < -a) & (q > frame_z[0]) & (q < frame_z[1])] = 0.0
        for k in np.ndindex(p.shape):
            hit = tree.ray_cast(Vector((p[k], q[k], 0.4)), Vector((0, 0, -1)), 0.5)[0]
            if hit is not None:
                out[k] = max(out[k], hit.z)
        return out

    wide, high, under = _grid((u.min() - 0.1, v.min() - 0.1), (u.max() + 0.1, v.max() + 0.1), 0.005)
    ground = relief(wide, high)
    # Taut cloth bridges the hollows, and runs from the brow and the chin out to the frames.
    closed = np.maximum.reduce([ground, _blur(ground, 4.0) - 0.006, 1.25 * _blur(ground, 11.0) - 0.012])
    solid = [(np.stack([wide, high, closed], axis=-1).reshape(-1, 3), under)]
    rim = np.minimum(np.minimum(u - u.min(), u.max() - u), v.max() - v)  # how far from a held hem
    start = 0.004 + (0.165 + 0.006 * fbm(u / 0.12, v / 0.12, seed, 3)) * smooth_step(0.0, 0.085, rim)
    co = np.stack([u, v, start], axis=-1).reshape(-1, 3)
    edge = np.zeros(u.shape, bool)
    edge[-1] = edge[:, 0] = edge[:, -1] = True  # its hems are drawn round the frames
    co = _fall(co, quads, solid, 30, mass=0.5, stiff=5.0, bend=0.004, shrink=-0.02, pins=edge.ravel())

    # The water draws it in: into the sockets, round the nose, over the lips and into the mouth.
    grid = co.reshape(*u.shape, 3)
    depth = relief(grid[..., 0], grid[..., 1])
    near_lips = np.hypot(grid[..., 0] + face[0] - lips[0], (grid[..., 1] - face[1] - lips[1]) * 0.6)
    no_lips = _blur(np.maximum(depth, _blur(depth, 7.0)), 3.0)  # the mouth is made below
    under_nose = smooth_step(0.062, 0.040, near_lips) * smooth_step(0.062, 0.030, grid[..., 1] - face[1] - lips[1])
    depth = depth + under_nose * (no_lips - depth)
    r = np.hypot((grid[..., 0] + face[0]) / 0.100, (grid[..., 1] - face[1] + 0.035) / 0.185)
    near = smooth_step(1.25, 0.60, r)
    soft = _blur(np.maximum(depth, grid[..., 2] - 0.050), 0.8)
    soft = soft + 1.45 * (soft - _blur(soft, 4.0)) + 0.0022
    w = grid[..., 2] * (1 - near) + near * (0.12 * grid[..., 2] + 0.88 * soft)
    # The mouth: one long hollow the cloth is sucked into, its edge drawn tight round it, askew.
    p, q = grid[..., 0] + face[0] - lips[0], grid[..., 1] - face[1] - lips[1]
    p = p - 0.12 * q
    gape = np.hypot(p / (0.030 + 0.10 * np.clip(-q, 0, 0.05)), q / 0.064)
    w = w + 0.007 * np.exp(-((gape - 1.12) / 0.20) ** 2)
    folds = 0.004 * np.cos(np.arctan2(q, p) * 9 + 4 * fbm(p / 0.05, q / 0.05, seed + 6, 2)) * np.exp(-((gape - 1.0) / 0.45) ** 2)
    w = w + folds - 0.118 * smooth_step(1.0, 0.34, gape)
    inward = np.abs(np.sin(np.arctan2(q, p) * 7 + 3 * fbm(p / 0.04, q / 0.04, seed + 8, 2)))  # folds run into it
    w = w + 0.006 * (1 - inward) ** 2 * np.exp(-((gape - 0.75) / 0.30) ** 2)
    for (a, b), wide_, deep in sockets:  # and the sockets, with nothing in them, no two alike
        hole = np.hypot((grid[..., 0] + face[0] - a) / wide_, (grid[..., 1] - face[1] - b) / (0.72 * wide_))
        w = w - deep * smooth_step(1.25, 0.25, hole) + 0.0015 * np.exp(-((hole - 1.35) / 0.25) ** 2)
    w = np.where((gape < 1.3) & (grid[..., 1] > frame_z[0]), np.maximum(w, 0.010), w)  # the photograph's glass stops it
    # It hangs from its upper edge and is drawn together at the knot.
    du, dv = grid[..., 0] + knot[0], grid[..., 1] - knot[1]
    far, angle = np.hypot(du, dv), np.arctan2(dv, du)
    spread = (1 - near) * np.exp(-((far / 0.19) ** 2))
    ray = 1.0 - np.abs(2.0 * fbm(np.cos(angle) * 4 + 3, np.sin(angle) * 4 + far * 2, seed + 1, 2) - 1.0)
    w = w + spread * (0.030 * (np.clip(ray - 0.45, 0, 1) / 0.55) + 0.016)
    sway = fbm(grid[..., 0] / 0.055, grid[..., 1] / 0.60, seed + 2, 3) - 0.5
    below = smooth_step(frame_z[0] + 0.06, cover[2], grid[..., 1])
    w = w + (1 - near) * (0.010 + 0.040 * below) * sway
    # Drawn creases run from the face to the upper corners and to the knot.
    to = np.arctan2(grid[..., 1] - face[1], grid[..., 0] + face[0])
    pull = 1.0 - np.abs(2.0 * fbm(np.cos(to) * 6 + 9, np.sin(to) * 6, seed + 3, 2) - 1.0)
    w = w + 0.027 * np.clip((pull - 0.55) / 0.45, 0, 1) * np.exp(-((r - 1.30) / 0.42) ** 2)
    # The cheek pulls the cloth away from the flat glass. Loose folds hang below the jaw.
    along = grid[..., 0] + face[0] + 0.015 * sway
    hanging = np.exp(-((along / 0.17) ** 2)) * smooth_step(face[1] - 0.08, face[1] - 0.23, grid[..., 1])
    w += hanging * (0.017 + 0.015 * np.cos(82 * along + 1.6 * sway))
    # The free hem droops between the knot and the two held sides.
    tuck = np.sin(np.pi * (u - u.min()) / np.ptp(u)) * below
    hem = v - (0.065 + 0.023 * sway) * tuck + 0.034 * spread - 0.022 * hanging
    grid = np.stack([grid[..., 0], grid[..., 1] + hem - v, np.maximum(w + 0.041 * tuck, -0.04)], axis=-1)

    size = np.array((np.ptp(u), np.ptp(v)))
    flat = np.stack([u - u.min(), v - v.min()], axis=-1).reshape(-1, 2)
    wet = np.maximum(near, np.exp(-((grid[..., 0] + face[0]) / 0.11) ** 2) * (grid[..., 1] < face[1]))  # it runs down from it
    wet = np.clip(0.15 + 0.95 * wet + 0.5 * (fbm(u / 0.1, v / 0.1, seed + 4, 3) - 0.5), 0, 1)
    canvas = Canvas(tuple(size), 0.001)
    # What came out of it soaked into the cloth long ago, one stain from the hollow down.

    def lies(at):
        """Where on the cloth, in its own metres, the thing is that stands at (u, v) from the face's middle."""
        return flat[np.argmin(np.hypot(grid[..., 0] + face[0] - at[0], grid[..., 1] - face[1] - at[1]))]

    mouth = lies(lips)
    a, b = np.meshgrid(*((np.arange(n) + 0.5) * canvas.texel - m for n, m in zip((canvas.w, canvas.h), mouth, strict=True)))
    ran = fbm(a / 0.022, b / 0.30, seed + 7, 4)
    down = np.clip(-b / 0.30, 0, 1)
    soak = smooth_step(1.0, 0.25, np.hypot(a / (0.040 + 0.02 * down), np.where(b > 0, b / 0.06, b / 0.36)) + 1.1 * (ran - 0.45))
    hollow = np.hypot((a - 0.12 * b - 0.006) / (0.037 + 0.10 * np.clip(-b, 0, 0.05)), b / 0.064)
    throat = smooth_step(1.0, 0.55, hollow + 0.3 * (ran - 0.5))
    for eye, wide_, deep in sockets:  # the sockets wept the same water
        c, d = lies(eye) - mouth
        e, f = a - c, b - d
        pit = np.hypot(e / wide_, np.where(f > 0, f / (0.95 * wide_), f / (1.5 * wide_)))
        throat = np.maximum(throat, min(0.80, 28 * deep) * smooth_step(1.15, 0.30, pit + 0.5 * (ran - 0.5)))
    # The blood soaked brown-red into the weave round the mouth and nostrils, spread along the
    # threads and ran down in uneven dried runs; the hollows stay rusty, never black.
    runs = 0.55 + 0.45 * np.clip(ran, 0, 1)
    for shift, wide_, length in ((-0.018, 0.006, 0.22), (0.011, 0.005, 0.31), (0.027, 0.004, 0.17)):
        path = (a - shift - 0.10 * b + 0.006 * np.sin(70 * b + 40 * shift)) / wide_
        stri = smooth_step(1.6, 0.35, np.abs(path)) * smooth_step(-length, -length + 0.05, b)
        soak = np.maximum(soak, stri * smooth_step(0.02, -0.03, b) * runs)
    canvas.opacity[:] = np.maximum(0.64 * soak * (1 - 0.30 * down), 0.32 * throat)
    canvas.colour[:] = aged(np.full((*a.shape, 3), (0.145, 0.036, 0.020), np.float32), 1.15) * (1 - 0.45 * throat[..., None])
    look = cloth_material("Sahne_Foto_Ortusu", CLOTH, 0.62, (0.30, 0.26, 0.22), canvas.images("Yuz_ortu_iz"), soaked=True)
    world = np.stack([-grid[..., 0], grid[..., 2] + wall, grid[..., 1]], axis=-1).reshape(-1, 3)
    cloth = _object(name, collection, world, quads, flat + 1.0, {"islak": wet.ravel()}, look)
    _second(cloth, "kan", flat / size, quads)
    _thicken(cloth, 0.0012)

    (tie,) = dugum.build(collection, seed=seed + 1, size=0.055, reach=0.11, tail_length=(0.15, 0.21), name=name + "_dugum")
    tie.location = (knot[0], wall + 0.052, knot[1])
    tie.rotation_euler = (0.0, 0.0, math.pi)
    tie.data.materials.clear()
    tie.data.materials.append(look)
    co = np.array([p.co[:] for p in tie.data.vertices])
    if not tie.data.uv_layers:
        tie.data.uv_layers.new(name="UVMap")
    corner = np.empty(len(tie.data.loops), np.int32)
    tie.data.loops.foreach_get("vertex_index", corner)
    run = np.stack([co[corner, 0], co[corner, 2] + co[corner, 1]], axis=1) + 1.0
    tie.data.uv_layers[0].name = "UVMap"
    tie.data.uv_layers["UVMap"].data.foreach_set("uv", run.astype(np.float32).ravel())
    tie.data.uv_layers.new(name="kan").data.foreach_set("uv", np.full(len(corner) * 2, -0.5, np.float32))
    tie.data.attributes.new("islak", "FLOAT", "POINT").data.foreach_set("value", np.full(len(co), 0.3, np.float32))
    tie.data.shade_smooth()
    _thicken(tie, 0.0008)
    made = [cloth, tie]
    for o in made:
        o["claude_scene"] = TAG
    return made
