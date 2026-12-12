"""K6 hard element: hair pouring in at the broken window of the cihannüma (docs/KORKU-KARELER.md,
Kare 6.1).

Somebody hangs head down from the eaves outside the window that has lost its glass. She is not
seen: only her long wet black hair, which fills the opening like a curtain, spills over the
sill, lies in a heap on the sedir, runs over its front edge and creeps across the floor to the
visitor's feet. Where the windows beside it are boarded up, thinner hanks come through the gaps.

Measured 2026-12-12 from D5_06_cihannuma, tilted 12 degrees down (rotation X 78): the open
window is x 16.5-16.9, z 7.97-8.77 in the wall y 1.92-2.08; the sedir under it is 7.6 high and
ends at y 2.70; the floor (7.2) is in frame up to y 3.2, so the longest hair leaves the frame
at the visitor's feet.

The hair is real: its colour, its strands and its frayed edges come from a photograph of human
hair (kaynak/materials/hair_calinou, CC0). Code lays the locks and lets them heap up; every lock
is two flat layers of the photograph, frayed along its own strands, under many loose hairs as thin
as hair, coloured by it. Neighbouring locks run together as matted tresses and part at the ends.
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne.ortak import drop, fbm, surface  # noqa: E402
from sahne.tarama import source  # noqa: E402
from mathutils import Vector  # noqa: E402

TAG = "K6_sac"
PHOTO = "hair_calinou"
WIDE = 0.10  # metres of hair across the photograph
STEP = 0.018


def material():
    """Wet black hair out of the photograph: its own strands, darkened, with a wet sheen along
    them; kenar (0 at a layer's middle, 1 at its edge) lets only single strands reach the edge."""
    name = "Sahne_Gercek_Sac"
    old = bpy.data.materials.get(name)
    if old:
        return old
    path = source() / "materials" / PHOTO / f"{PHOTO}_BaseColor.jpg"
    photo = bpy.data.images.load(str(path), check_existing=True)
    photo.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = "DITHERED"
    mat.diffuse_color = (0.01, 0.01, 0.01, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()

    def node(kind, inputs=None, **props):
        n = nt.nodes.new(kind)
        for key, value in props.items():
            setattr(n, key, value)
        for key, value in (inputs or {}).items():
            if hasattr(value, "links") or isinstance(value, bpy.types.NodeSocket):
                nt.links.new(value, n.inputs[key])
            else:
                n.inputs[key].default_value = value
        return n

    uv = node("ShaderNodeUVMap")
    tex = node("ShaderNodeTexImage", {"Vector": uv.outputs["UV"]}, image=photo)
    grey = node("ShaderNodeRGBToBW", {"Color": tex.outputs["Color"]}).outputs["Val"]
    edge = node("ShaderNodeAttribute", attribute_name="kenar").outputs["Fac"]
    dark = node("ShaderNodeMix", {0: 1.0, 6: tex.outputs["Color"], 7: (0.20, 0.19, 0.20, 1.0)},
                data_type="RGBA", blend_type="MULTIPLY")
    bump = node("ShaderNodeBump", {"Strength": 0.75, "Distance": 0.0012, "Height": grey})
    dull = node("ShaderNodeMapRange", {"Value": grey, "From Min": 0.0, "From Max": 0.12, "To Min": 0.46, "To Max": 0.21})
    bsdf = node("ShaderNodeBsdfPrincipled", {"Base Color": dark.outputs[2], "Roughness": dull.outputs[0],
                                             "Normal": bump.outputs["Normal"], "IOR": 1.55})
    # Towards the edge only the photograph's brighter strands are left standing.
    need = node("ShaderNodeMapRange", {"Value": edge, "From Min": 0.0, "From Max": 1.0, "To Min": 0.004, "To Max": 0.07})
    cut = node("ShaderNodeMath", {0: grey, 1: need.outputs[0]}, operation="GREATER_THAN")
    clear = node("ShaderNodeBsdfTransparent")
    mix = node("ShaderNodeMixShader", {0: cut.outputs[0], 1: clear.outputs[0], 2: bsdf.outputs[0]})
    node("ShaderNodeOutputMaterial", {"Surface": mix.outputs[0]})
    return mat


class Ground:
    """The height of what the hair lies on, and of the hair already lying there."""

    def __init__(self, targets, x, y, top, cell=0.01):
        self.x0, self.y0, self.cell = x[0], y[0], cell
        shape = (round((y[1] - y[0]) / cell) + 1, round((x[1] - x[0]) / cell) + 1)
        tree = surface(targets)
        high = np.zeros(shape, np.float32)
        for j in range(shape[0]):
            for i in range(shape[1]):
                hit = drop(tree, Vector((x[0] + i * cell, y[0] + j * cell, 0.0)), top)
                high[j, i] = hit[0].z if hit else np.nan
        high = np.where(np.isnan(high), np.nanmin(high), high)
        # Hair bends over an edge, it does not cut through it.
        wide = high.copy()
        for dj in (-2, -1, 0, 1, 2):
            for di in (-2, -1, 0, 1, 2):
                wide = np.maximum(wide, np.roll(high, (dj, di), (0, 1)))
        self.high, self.heap = wide, np.zeros(shape, np.float32)

    def _at(self, field, p):
        j = np.clip((p[..., 1] - self.y0) / self.cell, 0, field.shape[0] - 1.001)
        i = np.clip((p[..., 0] - self.x0) / self.cell, 0, field.shape[1] - 1.001)
        a, b = j.astype(int), i.astype(int)
        fj, fi = j - a, i - b
        return ((field[a, b] * (1 - fi) + field[a, b + 1] * fi) * (1 - fj)
                + (field[a + 1, b] * (1 - fi) + field[a + 1, b + 1] * fi) * fj)

    def top(self, p):
        return self._at(self.high, p) + self._at(self.heap, p)

    def lay(self, p, wide, thick):
        """Heaps a hank up along the points p: later hair lies on it."""
        reach = max(1, round(1.5 * wide / self.cell))
        j = np.round((p[:, 1] - self.y0) / self.cell).astype(int)
        i = np.round((p[:, 0] - self.x0) / self.cell).astype(int)
        new = np.zeros_like(self.heap)
        for dj in range(-reach, reach + 1):
            for di in range(-reach, reach + 1):
                fall = math.exp(-2.0 * (dj * dj + di * di) * (self.cell / wide) ** 2)
                a, b = np.clip(j + dj, 0, new.shape[0] - 1), np.clip(i + di, 0, new.shape[1] - 1)
                np.maximum.at(new, (a, b), thick * fall)
        self.heap += new


def _resample(points, step):
    points = np.asarray(points, np.float64)
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.linspace(0.0, far[-1], max(6, round(far[-1] / step)))
    return np.stack([np.interp(at, far, points[:, k]) for k in range(3)], axis=1)


def _ease(points, rounds):
    for _ in range(rounds):
        points[1:-1] += 0.5 * ((points[:-2] + points[2:]) / 2 - points[1:-1])
    return points


class Strips:
    """Collects ribbons: rows of points with their photograph coordinates and edge values."""

    def __init__(self):
        self.co, self.uv, self.edge, self.faces, self.count = [], [], [], [], 0

    def add(self, rows, uv, edge):
        """rows: (along, across, 3)."""
        n, m = rows.shape[:2]
        ids = self.count + np.arange(n * m).reshape(n, m)
        self.faces.append(np.stack([ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]], axis=-1).reshape(-1, 4))
        self.co.append(rows.reshape(-1, 3))
        self.uv.append(uv.reshape(-1, 2))
        self.edge.append(np.broadcast_to(edge, (n, m)).reshape(-1))
        self.count += n * m

    def mesh(self, name):
        co, uv = np.concatenate(self.co).astype(np.float32), np.concatenate(self.uv).astype(np.float32)
        faces = np.concatenate(self.faces).astype(np.int32)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(len(co))
        mesh.vertices.foreach_set("co", co.ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype=np.int32))
        mesh.update(calc_edges=True)
        mesh.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv[faces.ravel()].ravel())
        mesh.attributes.new("kenar", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(self.edge).astype(np.float32))
        mesh.shade_smooth()
        return mesh


def _lock(strips, path, wide, flat, strands, rng, seed, spread=1.0):
    """One wet lock along path: two flat, frayed layers of the photograph and the hairs over them.
    wide: its half width; flat: how thick it lies; spread: how far its hairs part at the end."""
    n = len(path)
    s, t = np.arange(n) * STEP, np.linspace(0.0, 1.0, n)
    along = np.gradient(path, axis=0)
    along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-9)
    up = np.array((0.0, 0.55, 0.83))
    up = up - along * (along @ up)[:, None]
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    side = np.cross(along, up)
    zero = np.zeros(n)
    half = wide * (0.55 + 0.9 * fbm(s * 6.0, zero + seed * 0.37, seed, 3))  # gathers and opens along its way
    ends = np.clip((1.0 - t) / 0.75, 0.0, 1.0) ** 0.9
    thick = flat * (1.0 - t) ** 0.3

    across = np.linspace(-1.0, 1.0, 4)
    start = rng.random(2)
    for k in range(2):
        sway = 0.7 * (fbm(s * 5.0, zero + 7.0 * k, seed + k, 2) - 0.5)
        a = across[None, :] * (1.0 - 0.2 * k) + sway[:, None]
        lift = (1.0 - 0.8 * across ** 2)[None, :] * thick[:, None] * (0.9 - 0.4 * k)
        rows = path[:, None] + side[:, None] * (a * (half * ends)[:, None])[..., None] + up[:, None] * lift[..., None]
        u = start[0] + 0.31 * k + across[None, :] * wide / WIDE
        v = np.broadcast_to(start[1] + 0.17 * k + s[:, None] / (2.5 * WIDE), a.shape)
        strips.add(rows, np.stack([np.broadcast_to(u, a.shape), v], axis=-1), np.abs(across)[None, :])

    bundles = rng.uniform(-0.8, 0.8, 4)  # within the lock the hairs stick together in a few bundles that cross
    drift = [(fbm(s * 3.0, zero + 5.0 * b, seed + 40, 2) - 0.5) * 2.2 for b in range(4)]
    for k in range(strands):
        b = int(rng.integers(4))
        fly = rng.random() < 0.12
        end = round(n * (1.0 - 0.45 * rng.random() ** 1.5))
        begin = round(n * rng.uniform(0.0, 0.3)) if rng.random() < 0.25 else 0
        if end - begin < 6:
            continue
        cut = slice(begin, end)
        sk, tk = s[cut], np.linspace(0.0, 1.0, end - begin)
        own = (fbm(sk * 4.0 + 9.0 * k, zero[cut] + 3.1 * k, seed + 11, 3) - 0.5) * 2.0
        a = (bundles[b] + rng.normal(0.0, 0.2)) * (1.0 - 0.5 * tk) + drift[b][cut] * (0.25 + 0.75 * tk)
        a = a + own * tk * spread * (4.0 if fly else 0.9)
        rise = thick[cut] * rng.uniform(0.6, 1.3) + 0.0006 + (0.006 * np.abs(own) if fly else 0.0)
        line = path[cut] + side[cut] * (a * half[cut])[:, None] + up[cut] * rise[:, None]
        turn = rng.uniform(-1.0, 1.0)
        flat_to = side[cut] * math.cos(turn) + up[cut] * math.sin(turn)
        thin = rng.uniform(0.00016, 0.00038) * (1.0 - 0.6 * tk ** 3)
        rows = np.stack([line - flat_to * thin[:, None], line + flat_to * thin[:, None]], axis=1)
        u = rng.random() + np.array((-0.002, 0.002))
        v = rng.random() + sk[:, None] / (2.5 * WIDE)
        strips.add(rows, np.stack(np.broadcast_arrays(u[None, :], v), axis=-1), 0.0)


class Tress:
    """What neighbouring locks share: the way they creep, so that they mat together."""

    def __init__(self, rng, goal, heading, reach):
        self.goal = (goal[0] + rng.normal(0.0, 0.35), goal[1])
        self.heading, self.reach = heading, reach
        self.phase, self.row = rng.uniform(0.0, 50.0), rng.uniform(0.0, 50.0)

    def turn(self, gone, own, seed):
        at = np.array([gone * 2.6 + self.phase, gone * 2.6 + own])
        both = fbm(at, np.array([self.row, own * 0.7]), seed, 2) - 0.5
        return float(both[0] * 0.75 + both[1] * 0.45 * min(gone, 1.2))


def _creep(ground, start, length, tress, seed, rng, wall, gather=None):
    """Where a lock goes once it lies: along its tress, over every edge in an arc of its own.
    gather: the x it draws together to while it falls from the sill."""
    here = np.array(start, np.float64)
    heading = tress.heading + rng.normal(0.0, 0.24)
    own, pull = rng.uniform(0.0, 80.0), rng.uniform(0.35, 1.6)
    points, gone, slope = [], 0.0, 0.0
    z = float(ground.top(here))
    while gone < length:
        aim = math.atan2(tress.goal[1] - here[1], tress.goal[0] - here[0])
        heading += 0.03 * math.remainder(aim - heading, math.tau) + 0.26 * tress.turn(gone, own, seed)
        ahead = np.array((math.cos(heading), math.sin(heading)))
        if here[1] < wall + (0.08 if gather is None else 0.13):  # off the wall first
            aside = 0.35 * ahead[0] if gather is None else np.clip(7.0 * (gather - here[0]), -1.2, 1.2)
            ahead = np.array((aside, 1.0)) / math.hypot(aside, 1.0)
        if slope > 0.0 and ahead[1] < 0.6:  # falling, it swings clear of what it fell from
            ahead = np.array((math.copysign(0.8, ahead[0]), 0.6))
        # Once it falls it goes down more than on.
        pace = 0.01 / math.sqrt(1.0 + 0.6 * slope)
        here = here + ahead * pace
        below = float(ground.top(here))
        slope = slope + pull if below < z - 0.004 else 0.0
        z_new = max(below, z - pace * slope)
        gone += math.hypot(pace, z_new - z)
        z = z_new
        points.append((here[0], here[1], z + 0.0015))
    return points


def build(parent_collection=None, seed=1, window=(16.5, 16.9, 7.97, 8.77), wall=(1.92, 2.08),
          targets=(), gaps=((17.17, 17.40, 8.347, 8.347), (17.38, 17.62, 8.347, 8.347),
                       (13.122, 13.128, 8.1, 8.75), (13.287, 13.293, 8.1, 8.75)),
          goal=(15.3, 4.2), hanks=230, through=18, reach=3.2, name="Sac"):
    """window: (x0, x1, sill top, head) of the open window; wall: its outer and inner face (y).
    targets: the sill, the sediri under the windows and the floor. gaps: (x0, x1, z0, z1) where
    thin hanks come through a boarded window; through: how many in each. goal: the place on the floor
    the hair creeps to (the visitor's feet). hanks: how many locks hang in the open window; reach:
    the longest way one goes past the sill (m). Returns [hair]."""
    rng = np.random.default_rng(seed)
    x0, x1, sill, head = window
    ground = Ground(targets, (min(x0, goal[0]) - 3.0, x1 + 1.1), (wall[0], goal[1] + 0.8), sill + 0.2)
    strips = Strips()
    middle, spread = (x0 + x1) / 2, (x1 - x0) / 2
    tresses = [Tress(rng, goal, math.pi / 2 + way, far) for way, far in
               zip(np.linspace(-0.95, 1.15, 9) + rng.normal(0.0, 0.12, 9), reach * rng.uniform(0.35, 1.0, 9))]
    tresses[4].reach = tresses[6].reach = reach  # two of them go all the way
    for k in range(hanks):
        order = k / max(hanks - 1, 1)  # the longest lie deepest, the last ones to fall are short
        x = rng.uniform(-1.0, 1.0)
        wide = rng.uniform(0.008, 0.022)
        depth = wall[0] + rng.uniform(-0.09, 0.06)
        free = 1.0 if depth > wall[0] - 0.02 else 1.4  # outside the wall it is wider than the window
        # It all hangs from one head above the window and opens out on its way down.
        root = (middle + spread * (0.36 * x + rng.normal(0.0, 0.06)), wall[0] - 0.05 + 0.04 * rng.random(), head + 0.17)
        lintel = (middle + spread * (0.90 * free * x + rng.normal(0.0, 0.05)), depth, head - 0.02)
        waist = (middle + spread * np.clip(free * x + rng.normal(0.0, 0.10), -0.98 * free, 0.98 * free),
                 depth + rng.normal(0.0, 0.015), sill + rng.uniform(0.35, 0.6) * (head - sill))
        if rng.random() < 0.10 + 0.22 * order:  # does not reach the sill
            low = (waist[0] + rng.normal(0.0, 0.03), depth + 0.02, sill + rng.uniform(0.04, 0.3) * (head - sill))
            path = _ease(_resample([root, lintel, waist, low], STEP), 8)
            _lock(strips, path, wide, 0.004, 34, rng, seed + 31 * k, spread=1.6)
            continue
        mouth = (middle + spread * np.clip(0.9 * x + rng.normal(0.0, 0.14), -0.95, 0.95),
                 np.clip(depth + rng.uniform(0.02, 0.10), wall[0] + 0.01, wall[1] - 0.02))
        low = (*mouth, float(ground.top(np.array(mouth))) + rng.uniform(0.015, 0.12))
        # Those at a side of the window join the tresses of that side; a few cross over.
        which = int(np.clip(round(4.0 - 4.0 * x + rng.normal(0.0, 1.0)), 0, 8))
        for part in range(2):  # what hangs as one lock parts where it lies
            tress = tresses[int(np.clip(which + part * rng.integers(-1, 2), 0, 8))]
            length = 0.15 + tress.reach * rng.uniform(0.25, 1.0) * (1.0 - 0.35 * order)
            lying = _creep(ground, mouth, length, tress, seed, rng, wall[1], middle + rng.normal(0.0, 0.05))
            path = _ease(_resample([root, lintel, waist, low] + lying, STEP), 3)
            flat = rng.uniform(0.0015, 0.004)
            _lock(strips, path, wide, flat, 32, rng, seed + 31 * k + 7 * part)
            # They heap up, on the sill only in its middle.
            rise = flat * np.where(np.array(lying)[:, 1] > wall[1] + 0.06, 0.9, 1.1 * max(1.0 - (mouth[0] - middle) ** 2
                                                                                        / (0.8 * spread) ** 2, 0.0) ** 2)
            ground.lay(np.array(lying), wide, rise)
    for g, (a, b, low, high) in enumerate(gaps):
        tufts = [(rng.uniform(a, b), rng.uniform(low, high), rng.uniform(0.2, 1.0), Tress(
            rng, goal, math.pi / 2 + rng.normal(0.0, 0.5), rng.uniform(0.3, 1.3))) for _ in range(4)]
        for k in range(through):
            x, z, size, tress = tufts[int(rng.integers(4))]
            x, z = np.clip(x + rng.normal(0.0, 0.016), a, b), np.clip(z + rng.normal(0.0, 0.05), low, high)
            out = wall[1] + 0.003
            hang = [(x, wall[1] - 0.035, z + 0.003), (x, out - 0.004, z + 0.001),
                    (x + rng.normal(0.0, 0.008), out + 0.002, z - 0.03)]
            wide = rng.uniform(0.003, 0.008)
            if rng.random() < 0.45:  # only a tuft, pushed through
                far = rng.uniform(0.05, 0.28) * (0.4 + size)
                hang += [(x + rng.normal(0.0, 0.03), out + 0.004, z - 0.03 - far)]
                path = _ease(_resample(hang, STEP * 0.5), 2)
            else:
                x += rng.normal(0.0, 0.03)
                lying = _creep(ground, (x, out + 0.006), tress.reach * rng.uniform(0.3, 1.0), tress, seed + g, rng, wall[1])
                path = _ease(_resample(hang + lying, STEP), 2)
                ground.lay(np.array(lying), wide, 0.001)
            _lock(strips, path, wide, 0.0012, 16, rng, seed + 7000 + 100 * g + k, spread=1.8)
    mesh = strips.mesh(name)
    mesh.materials.append(material())
    hair = bpy.data.objects.new(name, mesh)
    (parent_collection or bpy.context.scene.collection).objects.link(hair)
    hair["claude_scene"] = TAG
    return [hair]
