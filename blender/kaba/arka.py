"""D6: behind the house, the forty graves (user choice 2026-12-19), run after ev.py in the same namespace.

Every year, on the same night, Hatun has dug one for the visitor. The first lies at the foot of the bridge under
the lohusa room, as long as an arm; they grow with the child, year by year, along the back of the house and down its
east side, and stop growing when he did. The last is by the washing house: fresh, his own length, the spade in the
heap and the lantern still burning. All of them point at the lake. Nobody has ever lain in one.

The old ones have slumped and stand full of black water. A board at each head carries no name, only notches: one on
the first, forty on the last. Round every mouth she has poured salt, so that nobody else lies down in it first; on the
last one the ring is open at the foot. It is no drawn line: coarse salt thrown by the handful, rained on and half gone
into the earth. One red string runs from board to board and goes down into the last grave.
MEZAR_40 carries what the game needs: hareket and tetik, and every grave's middle, length and age.
"""
import json
import math
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(HERE.parent))
from sahne.ortak import cells, fbm

YEARS = 40
ROW = [(-6.9, 14.1), (0.0, 16.0), (10.0, 17.1), (23.5, 17.1), (31.0, 16.0), (34.9, 12.0), (35.3, 4.0), (35.1, -4.0), (32.6, -9.0), (27.4, -11.0)]
# how tall the visitor was at each birthday, metres; from eighteen on he stays as he is
TALL = (0.75, 0.87, 0.96, 1.03, 1.10, 1.16, 1.22, 1.28, 1.33, 1.38, 1.43, 1.49, 1.56, 1.63, 1.69, 1.73, 1.75, 1.76)
MIST = 0.07   # how thick the fog over the graves is
FOG_IN_WATER = 0.34  # how bright the fog is that the old graves mirror
FINE = 0.02  # metres between the points of the ground round the graves


# --- Where they lie ---------------------------------------------------------------------------------------

class Grave:
    def __init__(self, n, at):
        tall = TALL[min(n, len(TALL)) - 1]
        self.n, self.at = n, Vector(at)
        self.age = (YEARS - n) / (YEARS - 1)  # 1 is the oldest
        self.long, self.wide = tall + 0.14, 0.30 + 0.24 * tall
        rnd = random.Random(f"{SEED}-mezar-{n}")
        a = math.atan2(LAKE.y - at[1], LAKE.x - at[0]) + (rnd.gauss(0, 0.035) if n < YEARS else 0)
        self.u, self.v = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))  # u: to the lake, the feet
        dug = 0.50 + 0.58 * tall
        self.deep = dug * (1 - 0.62 * self.age ** 0.8)
        self.lip = 0.05 + 0.24 * self.age
        self.slant = min(0.03 + 0.24 * self.age, self.wide / 2 - 0.10)  # how far the foot of the wall has come in
        self.water = -min(0.07 + 0.32 * (1 - self.age) ** 1.3 + rnd.uniform(-0.02, 0.04), self.deep - 0.07) if n <= 35 else None  # the oldest stand full and mirror the fog
        self.heap = 0.10 + 0.22 * (1 - self.age) ** 1.5 if n < YEARS else 0.62

    def local(self, x, y):
        dx, dy = x - self.at.x, y - self.at.y
        return dx * self.u.x + dy * self.u.y, dx * self.v.x + dy * self.v.y

    def edge(self, x, y):
        """Metres from the mouth of the grave, negative inside; the edge wanders, more where it has slumped."""
        a, b = self.local(x, y)
        r = min(0.05 + 0.16 * self.age, self.wide / 2 - 0.02)
        qa, qb = np.abs(a) - self.long / 2 + r, np.abs(b) - self.wide / 2 + r
        d = np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r
        return d - self.wander(x, y)

    def wander(self, x, y):
        return (0.018 + 0.035 * self.age) * drift(np.asarray(x) * 3.1, np.asarray(y) * 3.1, 70 + self.n, 3) * 2


def row_point(line, s):
    for a, b in zip(line, line[1:]):
        step = (b - a).length
        if s <= step:
            return a.lerp(b, s / step)
        s -= step
    return line[-1].copy()


def graves():
    """Forty along the row, as far apart as their own width asks; the gap is stretched until the last ends the row."""
    line = [Vector(p) for p in ROW]
    for _ in range(2):  # round the corners
        line = [line[0]] + [q for a, b in zip(line, line[1:]) for q in (a.lerp(b, 0.25), a.lerp(b, 0.75))] + [line[-1]]
    total = sum((b - a).length for a, b in zip(line, line[1:]))

    def lay(gap):
        out, s = [Grave(1, row_point(line, 0))], 0.0
        for n in range(2, YEARS + 1):
            want = gap * (0.8 + 0.2 * TALL[min(n, 18) - 1] / 1.76) + (0.9 if n == YEARS else 0)
            while True:
                s += 0.03
                g, p = Grave(n, row_point(line, s)), out[-1]
                a, b = p.local(g.at.x, g.at.y)
                if max(abs(a) - (g.long + p.long) / 2, abs(b) - (g.wide + p.wide) / 2) >= want or s > total + 40:
                    break
            out.append(g)
        return out, s

    lo, hi = 0.2, 1.6
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lay(mid)[1] < total else (lo, mid)
    out = lay(lo)[0]
    print("MEZAR ara", round(lo, 2), "m, son", tuple(round(c, 2) for c in out[-1].at), flush=True)
    return out


def drift(x, y, seed, octaves=4):
    return fbm(x, y, seed, octaves) - 0.5


# --- The ground -------------------------------------------------------------------------------------------

def scan(path, size_m, res=2048):
    """A scan's own height as a function of world metres, -0.5 to 0.5."""
    im = bpy.data.images.load(str(path), check_existing=False)
    w, h = im.size
    px = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, im.channels)[..., 0]
    bpy.data.images.remove(im)
    step = max(1, w // res)
    px = px[: h // step * step, : w // step * step].reshape(h // step, step, w // step, step).mean((1, 3))
    lo, hi = np.percentile(px, (2, 98))
    px = (np.clip((px - lo) / max(hi - lo, 1e-6), 0, 1) - 0.5).astype(np.float32)
    n = px.shape[0]

    def at(x, y):
        a, b = np.asarray(y) / size_m * n, np.asarray(x) / size_m * n
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        s, t = a - i, b - j
        g = lambda p, q: px[p % n, q % n]
        return (g(i, j) * (1 - t) + g(i, j + 1) * t) * (1 - s) + (g(i + 1, j) * (1 - t) + g(i + 1, j + 1) * t) * s
    return at


def yard(x, y):
    """The top of the terrace: trodden, sunk here and there, never above the thresholds."""
    return TOP - 0.05 + 0.09 * drift(np.asarray(x) * 0.22, np.asarray(y) * 0.22, 5, 3)


def yard_at(x, y):
    """The same as the coarse mesh draws it, between its points."""
    s = 0.25
    i, j = np.floor((x - TERRACE[0]) / s), np.floor((y - TERRACE[2]) / s)
    tx, ty = (x - TERRACE[0]) / s - i, (y - TERRACE[2]) / s - j
    z = lambda a, b: yard(TERRACE[0] + a * s, TERRACE[2] + b * s)
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


def np_mesh(name, col, co, quads, mats, smooth=True, point=None, uvs=None, index=None):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old)
    if name in bpy.data.meshes:
        bpy.data.meshes.remove(bpy.data.meshes[name])
    me = bpy.data.meshes.new(name)
    quads = np.asarray(quads, np.int32)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    me.loops.add(quads.size)
    me.loops.foreach_set("vertex_index", quads.ravel())
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, quads.size, quads.shape[1], dtype=np.int32))
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(quads), bool))
    for m in mats:
        me.materials.append(m)
    if index is not None:
        me.polygons.foreach_set("material_index", np.asarray(index, np.int32))
    for key, value in (point or {}).items():
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", np.asarray(value, np.float32).ravel())
    for key, value in (uvs or {}).items():
        me.uv_layers.new(name=key).data.foreach_set("uv", np.asarray(value, np.float32)[quads.ravel()].ravel())
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def grid_quads(rows, cols, wrap=False):
    i, j = np.mgrid[0:rows - 1, 0:cols if wrap else cols - 1]
    k = (j + 1) % cols
    return np.stack([i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j], -1).reshape(-1, 4)


def lay_ground(col, row):
    """The terrace as earth instead of a board: coarse where it is only yard, fine round every grave."""
    for name in ("SEKI_ust_ot",):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name])
    body = bpy.data.objects["SEKI_govde"].data
    if len(body.polygons) == 5:  # its lid would close the graves
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(body)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[max(bm.faces, key=lambda f: f.calc_center_median().z)], context="FACES_ONLY")
        bm.to_mesh(body)
        bm.free()
    land = bpy.data.objects["ZEMIN_orman"]
    for a in land.data.vertices:
        q = (land.matrix_world @ a.co).xy
        if TERRACE[0] + 1 < q.x < TERRACE[1] - 0.2 and TERRACE[2] + 1 < q.y < TERRACE[3] - 0.2 and min((q - g.at).length for g in row) < 5:
            a.co.z = -3.4 - land.matrix_world.translation.z
    land.data.update()

    x0, x1, y0, y1 = TERRACE
    nx, ny = round((x1 - x0) / 0.25) + 1, round((y1 - y0) / 0.25) + 1
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    near = np.min([g.edge(X, Y) for g in row], 0)
    Z = np.where(near < 0.62, yard(X, Y) - 3.5, yard(X, Y))
    dirt = ground_material()
    np_mesh("SEKI_ust", col, np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(ny, nx), [dirt],
            point={"camur": trodden_way(X, Y, row), "taze": np.zeros(X.size), "tuz": np.zeros(X.size)})

    leaves = scan(LIB / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", 2.0)
    clods = scan(LIB / "materials/brown_mud_03/brown_mud_03_disp_4k.png", 1.3)
    gx = np.arange(min(g.at.x for g in row) - 2.4, max(g.at.x for g in row) + 2.4, FINE)
    gy = np.arange(min(g.at.y for g in row) - 2.4, max(g.at.y for g in row) + 2.4, FINE)
    X, Y = (a.astype(np.float64) for a in np.meshgrid(gx, gy))
    D = np.full(X.shape, 9.0)
    drop, heap, fresh, salt = (np.zeros(X.shape) for _ in range(4))
    for g in row:
        i0, i1 = np.searchsorted(gx, (g.at.x - 2.3, g.at.x + 2.3))
        j0, j1 = np.searchsorted(gy, (g.at.y - 2.3, g.at.y + 2.3))
        w = np.s_[j0:j1, i0:i1]
        x, y = X[w], Y[w]
        d = g.edge(x, y)
        D[w] = np.minimum(D[w], d)
        drop[w] = np.maximum(drop[w], np.where(d < g.lip, 0.5 * g.lip * (1 - np.clip(d, 0, g.lip) / g.lip) ** 2, 0))
        a, b = g.local(x, y)
        if g.n == YEARS:  # his heap lies on the side of the washing house, thrown up in spadefuls
            h = np.exp(-np.abs((a + 0.1) / 0.95) ** 2.6 - np.abs((b - side_of(g) * (g.wide / 2 + 0.62)) / 0.40) ** 2.2)
            h = h * (0.90 + 0.55 * drift(x * 2.3, y * 2.3, 31, 4))
            for size, tall, few in ((0.17, 0.13, 0.45), (0.085, 0.07, 0.35), (0.045, 0.035, 0.3)):  # clods as the spade turned them out
                f, _, who = cells(x / size, y / size, 37)
                h = h + np.clip(h * 5, 0, 1) * tall * np.clip((who - few) * 2.5, 0, 1) * np.sqrt(np.clip(1 - (f / 0.52) ** 2, 0, 1))
        else:  # the others were carried off; what is left has sunk round the head
            h = np.exp(-((a + g.long / 2 + 0.30) / 0.26) ** 2 - (b / (0.35 + 0.25 * g.wide)) ** 2)
            h = h * (0.8 + 0.5 * drift(x * 2.0, y * 2.0, 31 + g.n, 3))
        h = h * np.clip((d - 0.02) / 0.16, 0, 1)
        heap[w] = np.maximum(heap[w], g.heap * h)
        ring = thrown(g, a, b)
        if g.n == YEARS:
            ring = ring * np.clip(1 - h / 0.12, 0, 1)
        salt[w] = np.maximum(salt[w], ring * np.clip(d / 0.03 + 0.4, 0, 1))
        new = (1 - g.age) ** 1.6
        fresh[w] = np.maximum(fresh[w], np.clip(new * (np.exp(-np.clip(d, 0, 9) / 0.30) + h * 1.6), 0, 1))
    keep = D < 1.1
    way = trodden_way(X, Y, row)
    z = yard_at(X, Y) - drop + heap
    soft = np.clip((1.05 - D) / 0.35, 0, 1)
    mud = np.clip(np.maximum(fresh, way), 0, 1)
    z = z + soft * ((1 - mud) * 0.022 * leaves(X, Y) + mud * (0.018 + 0.055 * fresh) * clods(X, Y) + 0.012 * drift(X * 5, Y * 5, 9, 3))
    salt = salt * np.clip(0.75 - 1.3 * np.where(mud > 0.4, clods(X, Y), leaves(X, Y)), 0.15, 1.3)  # the rain carried it into the hollows
    z = np.where(D > 1.02, z - (D - 1.02) * 0.6, z)
    z = z - 0.012 * np.clip(1 - D / 0.03, 0, 1) ** 2  # the rim is worn round

    def ground(x, y):
        """The drawn ground between its points, so that the cut begins exactly where the ground ends."""
        u, v = (np.asarray(x) - gx[0]) / FINE, (np.asarray(y) - gy[0]) / FINE
        i, j = np.clip(u.astype(int), 0, len(gx) - 2), np.clip(v.astype(int), 0, len(gy) - 2)
        u, v = u - i, v - j
        return (z[j, i] * (1 - u) + z[j, i + 1] * u) * (1 - v) + (z[j + 1, i] * (1 - u) + z[j + 1, i + 1] * u) * v

    # what reaches over a mouth is drawn back onto its edge, or the squares of the grid would stand there like teeth
    over = keep & (D < 0) & (D > -0.031)
    px, py = X[over], Y[over]
    for _ in range(3):
        d = np.min([g.edge(px, py) for g in row], 0)
        sx = np.min([g.edge(px + 0.002, py) for g in row], 0) - d
        sy = np.min([g.edge(px, py + 0.002) for g in row], 0) - d
        long = np.maximum(np.hypot(sx, sy), 1e-9)
        px, py = px - d * sx / long, py - d * sy / long
    GX, GY, GZ = X.copy(), Y.copy(), z.copy()
    GX[over], GY[over], GZ[over] = px, py, ground(px, py)
    idx = np.full(X.shape, -1, np.int64)
    used = keep & (D > -0.031)
    idx[used] = np.arange(used.sum())
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    solid = np.stack([D[:-1, :-1], D[:-1, 1:], D[1:, 1:], D[1:, :-1]], -1).reshape(-1, 4).max(1) >= 0
    q = q[(q >= 0).all(1) & solid]
    strew(X, Y, np.where(D > 0.004, salt, 0), ground, row)
    ob = np_mesh("MEZAR_toprak", col, np.stack([GX[used], GY[used], GZ[used]], -1), q, [dirt],
                 point={"camur": mud[used], "taze": fresh[used], "tuz": salt[used]})
    print("MEZAR toprak", len(ob.data.vertices), "nokta", flush=True)

    def height(x, y):
        """The drawn ground, for what is set on it."""
        i = int(np.clip(round((x - gx[0]) / FINE), 0, len(gx) - 1))
        j = int(np.clip(round((y - gy[0]) / FINE), 0, len(gy) - 1))
        inside = gx[0] < x < gx[-1] and gy[0] < y < gy[-1] and keep[j, i] and D[j, i] > 0
        return float(z[j, i]) if inside else float(yard_at(np.float64(x), np.float64(y)))

    def edge(x, y):
        return np.min([g.edge(x, y) for g in row], 0)
    return height, edge, ground


def thrown(g, a, b):
    """How thick the salt lies round one mouth: handful after handful as she walks round, each flung outward and torn,
    some missed, most of it washed thin. Only the last is of tonight; it is open at the feet."""
    rnd = random.Random(f"{SEED}-tuz-{g.n}")
    last = g.n == YEARS
    ma, mb, na, nb, run, around = mouth(g, 400)
    out, s = np.zeros(np.shape(a)), rnd.uniform(0, 0.2)
    while s < around:
        k = min(int(s / around * 400), 399)
        s += rnd.uniform(0.13, 0.34)
        if rnd.random() < (0.10 if last else 0.28):
            continue
        off = 0.13 + 0.70 * g.lip + rnd.gauss(0, 0.045)  # the old mouths have slumped and stand full
        pa, pb = ma[k] + na[k] * off, mb[k] + nb[k] * off
        if last and pa > g.long / 2 - 0.12 and abs(pb) < 0.36:
            continue
        turn = math.atan2(na[k], -nb[k]) + rnd.gauss(0, 0.5)  # along the edge, never quite
        da, db = a - pa, b - pb
        p, q = da * math.cos(turn) + db * math.sin(turn), -da * math.sin(turn) + db * math.cos(turn)
        reach = rnd.uniform(0.07, 0.17)
        fall = np.exp(-np.abs(p / reach) ** 1.7 - np.abs(q / rnd.uniform(0.025, 0.065)) ** 1.6)
        wide = np.exp(-(p / (reach * 1.7)) ** 2 - (q / 0.13) ** 2)  # what flew further
        out = out + rnd.uniform(0.25, 1.0) * (0.75 * fall + 0.16 * wide)
    x, y = g.at.x + a * g.u.x + b * g.v.x, g.at.y + a * g.u.y + b * g.v.y
    torn = np.clip(0.55 + 2.6 * drift(x * 9, y * 9, 211 + g.n, 4), 0, 1.5)
    return np.clip(out, 0, 1.2) * torn * (1.0 if last else rnd.uniform(0.7, 1.0))


def strew(X, Y, thick, ground, row):
    """The grains that have not melted yet: broken rock salt, two to ten millimetres, sunk a little into the earth.
    Each grave has its own, so that a view draws only the near ones: further off the pale film in the earth is enough."""
    rng = np.random.default_rng(SEED if isinstance(SEED, int) else 1986)
    p = (thick ** 1.3).ravel()
    n = int(p.sum() * FINE ** 2 * 80000)  # grains on a square metre where it lies thickest
    k = rng.choice(p.size, n, p=p / p.sum())
    x, y = X.ravel()[k] + rng.uniform(-0.5, 0.5, n) * FINE, Y.ravel()[k] + rng.uniform(-0.5, 0.5, n) * FINE
    size = np.clip(rng.lognormal(math.log(0.0036), 0.42, n), 0.0018, 0.009)
    box_ = np.array([(i, j, l) for l in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float)
    co = box_[None] * rng.uniform(0.55, 1.0, (n, 8, 3)) * 0.5  # a cube with its corners knocked off
    turn = rng.normal(size=(n, 4))
    turn /= np.linalg.norm(turn, axis=1, keepdims=True)
    w, i, j, l = turn.T
    R = np.stack([1 - 2 * (j * j + l * l), 2 * (i * j - l * w), 2 * (i * l + j * w), 2 * (i * j + l * w), 1 - 2 * (i * i + l * l), 2 * (j * l - i * w),
                  2 * (i * l - j * w), 2 * (j * l + i * w), 1 - 2 * (i * i + j * j)], -1).reshape(n, 3, 3)
    co = np.einsum("nab,nkb->nka", R, co) * size[:, None, None] + np.stack([x, y, ground(x, y) + size * 0.18], -1)[:, None]
    side = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    side_quads = lambda count: (side[None] + 8 * np.arange(count)[:, None, None]).reshape(-1, 4)
    m = new_material("MEZAR_tuz_tanesi")
    nt = m.node_tree
    b, at, mix = (nt.nodes.new(k) for k in ("ShaderNodeBsdfPrincipled", "ShaderNodeAttribute", "ShaderNodeMix"))
    at.attribute_name, mix.data_type = "kir", "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.56, 0.54, 0.50, 1), (0.14, 0.11, 0.08, 1)
    nt.links.new(at.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.38, 0.5
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    heap = bpy.data.collections.get("D6_tuz") or sub(bpy.data.collections["KABA_DIS"], "D6_tuz")
    for o in list(heap.objects):
        bpy.data.objects.remove(o)
    dirty, whose = rng.beta(1.3, 2.2, n), np.argmin([np.hypot(x - g.at.x, y - g.at.y) for g in row], 0)
    for i, g in enumerate(row):
        mine = np.flatnonzero(whose == i)
        if len(mine):
            ob = np_mesh(f"MEZAR_{g.n:02d}_tuz", heap, (co[mine] - (*g.at, 0)).reshape(-1, 3), side_quads(len(mine)), [m], smooth=False, point={"kir": np.repeat(dirty[mine], 8)})
            ob.location = (*g.at, 0)
    print("MEZAR tuz", n, "tane", flush=True)


def side_of(g):
    """Which of its long sides looks to the washing house: whoever comes along the row sees the pit before the heap."""
    return -1 if (g.at - Vector((21.0, -11.0))).dot(g.v) > 0 else 1


def trodden_way(x, y, row):
    """Where Hatun walks every year: between the house and the feet of the graves, or where no house is, beside them."""
    best = np.full(np.shape(x), 9.0)
    pts = [g.at + g.u * (g.long / 2 + 0.55) for g in row]
    for a, b in zip(pts, pts[1:]):
        ab = b - a
        t = np.clip(((x - a.x) * ab.x + (y - a.y) * ab.y) / max(ab.length_squared, 1e-6), 0, 1)
        best = np.minimum(best, np.hypot(x - a.x - t * ab.x, y - a.y - t * ab.y))
    best = best + 0.30 * drift(np.asarray(x) * 1.7, np.asarray(y) * 1.7, 44, 3)
    return np.clip((0.55 - best) / 0.25, 0, 1)


# --- The pits --------------------------------------------------------------------------------------------

def mouth(g, n):
    """n points round the mouth with the way out at each, and how far along it they are."""
    r = min(0.05 + 0.16 * g.age, g.wide / 2 - 0.02)
    la, lb = g.long / 2 - r, g.wide / 2 - r
    pts = []
    for (ca, cb), t0 in (((la, lb), 0.0), ((-la, lb), math.pi / 2), ((-la, -lb), math.pi), ((la, -lb), 1.5 * math.pi)):
        for k in range(9):
            t = t0 + math.pi / 2 * k / 8
            pts.append((ca + r * math.cos(t), cb + r * math.sin(t), math.cos(t), math.sin(t)))
    p = np.array(pts + pts[:1])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))])
    s = np.linspace(0, run[-1], n, endpoint=False)
    a, b, na, nb = (np.interp(s, run, p[:, k]) for k in range(4))
    size = np.hypot(na, nb)
    return a, b, na / size, nb / size, s, run[-1]


def pit(col, g, ground, soilwall, clods):
    """The inside of one grave: the lip, the cut wall with its spade marks or its slumped slope, the silted floor."""
    last = g.n == YEARS
    step = 0.010 if last else 0.016 if g.n > 30 else 0.022
    n = round(2 * (g.long + g.wide) / step)
    a, b, na, nb, s, around = mouth(g, n)
    wx = lambda p, q: g.at.x + p * g.u.x + q * g.v.x
    wy = lambda p, q: g.at.y + p * g.u.y + q * g.v.y
    move = g.wander(wx(a, b), wy(a, b))
    a, b = a + na * move, b + nb * move
    top = yard_at(wx(a, b), wy(a, b)) - 0.5 * g.lip
    rows = round(g.deep / step)
    t = np.linspace(0, 1, rows)[:, None]
    down = g.deep - 0.5 * g.lip
    out = 0.002 - g.slant * t ** 0.8 - 0.5 * g.lip * np.clip(t * down / max(g.lip, 0.05), 0, 1) ** 0.7
    depth = t * down
    S, Z = np.broadcast_arrays(s[None], depth)
    seam = np.minimum(s, around - s)[None]  # the scan is laid from both sides to meet behind the head
    bite = soilwall(seam + 3.7 * g.n, Z + 1.3 * g.n)
    strength = 0.035 + 0.02 * g.age
    push = strength * bite + (0.02 + 0.05 * g.age) * drift(S * 2.2 + g.n, Z * 2.2, 3, 4)
    if g.age < 0.6:  # each spadeful left a flat cut, a hand's breadth wide, in tiers as deep as the blade
        tier = np.floor(Z / 0.27 + 0.2 * np.sin(S * 1.3))
        cell = (S / 0.18 + 0.37 * tier) % 1.0
        push = push + 0.020 * (1 - g.age / 0.6) * (1 - (2 * cell - 1) ** 2)
    push = push * np.clip(t * rows / 6, 0, 1)
    A, B = a[None] + na[None] * (out + push), b[None] + nb[None] * (out + push)
    rim = ground(wx(a, b), wy(a, b)) - 0.001  # from the ground itself down to the level of the cut within a hand
    H = top[None] - depth + (rim - top)[None] * np.clip(1 - depth / 0.10, 0, 1)
    foot_a, foot_b, foot_h = A[-1], B[-1], H[-1]
    rings = max(8, round(g.wide / 2 / step))
    k = 1 - (np.arange(1, rings + 1) / rings)[:, None]
    core = np.sign(foot_a) * np.minimum(np.abs(foot_a), max(g.long - g.wide, 0.05) / 2)  # the middle is a line, not a point
    FA, FB = core * (1 - k) + foot_a * k, foot_b * k
    gap = (1 - k) * (g.wide / 2 - g.slant)
    floor = np.mean(foot_h) - 0.05 + (foot_h - np.mean(foot_h) + 0.05) * np.exp(-gap / 0.09)
    FX, FY = wx(FA, FB), wy(FA, FB)
    rough = 0.3 if last else 1.0  # the clay of the last one is still smooth from the spade
    floor = floor + rough * (0.05 * clods(FX, FY) + 0.02 * drift(FX * 4, FY * 4, 21, 3)) * np.clip(gap / 0.05, 0, 1)
    if last:
        floor = floor + lain_in(g, FA, FB) * np.clip(gap / 0.04, 0, 1)
        g.seep = float(np.mean(foot_h)) - 0.05 - 0.045  # the ground water has come up as far as the print
    co = np.concatenate([np.stack([wx(A, B), wy(A, B), H], -1).reshape(-1, 3), np.stack([FX, FY, floor], -1).reshape(-1, 3)])
    uv = np.concatenate([np.stack([np.broadcast_to(seam, Z.shape) + 3.7 * g.n, Z + 1.3 * g.n], -1).reshape(-1, 2) / 2.0,
                         np.stack([FX, FY], -1).reshape(-1, 2) / 1.3])
    quads = grid_quads(rows + rings, n, wrap=True)
    deep = np.concatenate([depth.repeat(n, 1).ravel(), np.full(rings * n, down)])
    ob = np_mesh(f"MEZAR_{g.n:02d}_cukur", col, co, quads, [pit_material(), bed_material()],
                 point={"derin": deep, "taze": np.full(len(co), 1 - g.age)}, uvs={"kazi": uv},
                 index=np.repeat((0, 1), ((rows - 1) * n, rings * n)))
    g.floor = float(np.median(floor))
    return ob


def lain_in(g, a, b):
    """In the wet clay of the last one somebody has already tried the length: the print of a back, heels and a skull,
    and black water stands in it. It is the visitor's own."""
    from mathutils.bvhtree import BVHTree
    from sahne.figur import Figure
    body = Figure("adam")
    pts = body.pose({"upperarm_l": (0.20, 0.10, -1), "lowerarm_l": (0.13, 0.06, -1), "hand_l": (0.02, 0, -1),
                     "upperarm_r": (-0.20, 0.10, -1), "lowerarm_r": (-0.13, 0.06, -1), "hand_r": (-0.02, 0, -1),
                     "thigh_l": (0.13, 0, -1), "thigh_r": (-0.13, 0, -1), "calf_l": (0.09, 0, -1), "calf_r": (-0.09, 0, -1), "neck_01": (0, 0.10, 1), "head": (0, 0.30, 0.95)}, firm=1.0)
    tall = np.ptp(pts[:, 2])
    pts = pts * (1.76 / tall)
    # on his back, the feet to the lake: the body's down is +u, its back (+y) looks into the clay
    lie = np.stack([-(pts[:, 2] - (pts[:, 2].max() + pts[:, 2].min()) / 2), pts[:, 0] - pts[:, 0].mean(), -pts[:, 1]], -1)
    lie[:, 2] -= lie[:, 2].min()
    tree = BVHTree.FromPolygons(lie.tolist(), body.quads.tolist())
    out = np.zeros(a.shape)
    for i in np.ndindex(a.shape):
        hit = tree.ray_cast(Vector((a[i], b[i], -1.0)), Vector((0, 0, 1)))
        if hit[0] is not None:
            out[i] = -max(0.0, 0.155 - hit[0].z)
    return out


# --- What they are made of -------------------------------------------------------------------------------

def scan_nodes(m, stem, res, uv=None, size=1.0, box=False, files=None):
    """A scan's colour, roughness and normal in a material, over a UV map or the world."""
    nt = m.node_tree
    if uv:
        co = nt.nodes.new("ShaderNodeUVMap")
        co.uv_map = uv
        place = co.outputs[0]
    else:
        place = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, sc.inputs["Scale"].default_value = "SCALE", 1 / size
    nt.links.new(place, sc.inputs[0])
    maps = {}
    for k in ("diff", "rough", "nor_gl", "disp"):
        path = LIB / "materials" / (f"{stem}_{files[k]}" if files else f"{stem}_{k}_{res}.{'png' if k == 'disp' else 'jpg'}")
        x = nt.nodes.new("ShaderNodeTexImage")
        x.image = bpy.data.images.load(str(path), check_existing=True)
        if k != "diff":
            x.image.colorspace_settings.name = "Non-Color"
        if box:
            x.projection, x.projection_blend = "BOX", 0.25
        nt.links.new(sc.outputs[0], x.inputs[0])
        maps[k] = x.outputs[0]
    return maps


def new_material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m


def tinted(nt, src, rgb):
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
    nt.links.new(src, mul.inputs[1])
    if isinstance(rgb, tuple):
        mul.inputs[2].default_value = (*rgb, 1)
    else:
        nt.links.new(rgb, mul.inputs[2])
    return mul.outputs[0]


def calc(nt, op, *values):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for k, v in enumerate(values):
        if isinstance(v, (int, float)):
            n.inputs[k].default_value = v
        else:
            nt.links.new(v, n.inputs[k])
    return n.outputs[0]


def surface(nt, maps, colour, rough=1.0, spec=0.3, uv=None, bump=None):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(colour, b.inputs["Base Color"])
    r = nt.nodes.new("ShaderNodeMath")
    r.operation, r.inputs[1].default_value = "MULTIPLY", rough
    nt.links.new(maps["rough"], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = spec
    if bump:  # over a box projection only a height keeps its direction
        n = nt.nodes.new("ShaderNodeBump")
        n.inputs["Distance"].default_value = bump
        nt.links.new(maps["disp"], n.inputs["Height"])
    else:
        n = nt.nodes.new("ShaderNodeNormalMap")
        if uv:
            n.uv_map = uv
        nt.links.new(maps["nor_gl"], n.inputs["Color"])
    nt.links.new(n.outputs[0], b.inputs["Normal"])
    return b.outputs[0]


def blend(nt, attribute, a, b, lo=0.35, hi=0.65, scale=7.0):
    """From a to b where the point attribute says so, its edge torn by a noise."""
    at, noise, add, ramp, mix = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMixShader"))
    at.attribute_name = attribute
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = scale, 8.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], noise.inputs["Vector"])
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.7
    nt.links.new(noise.outputs[0], add.inputs[0])
    nt.links.new(at.outputs["Fac"], add.inputs[2])
    ramp.interpolation_type = "SMOOTHSTEP"
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = lo + 0.35, hi + 0.35
    nt.links.new(add.outputs[0], ramp.inputs["Value"])
    nt.links.new(ramp.outputs[0], mix.inputs[0])
    nt.links.new(a, mix.inputs[1])
    nt.links.new(b, mix.inputs[2])
    return mix.outputs[0]


def ground_material():
    """Rotted leaf over earth; trodden mud where she walks; raw clay where she dug."""
    m = new_material("MEZAR_toprak")
    nt = m.node_tree
    leaf, mud = scan_nodes(m, "decay_leaves/dry_decay_leaves", "4k", size=2.0), scan_nodes(m, "brown_mud_03/brown_mud_03", "4k", size=1.3)
    clay = scan_nodes(m, "brown_mud_03/brown_mud_03", "4k", size=1.3, box=True)  # the heap is too steep to be painted from above
    old = surface(nt, leaf, tinted(nt, leaf["diff"], (0.30, 0.33, 0.34)), 1.0, 0.25)
    wet = surface(nt, mud, tinted(nt, mud["diff"], (0.50, 0.44, 0.38)), 0.85, 0.3)
    raw = surface(nt, clay, tinted(nt, clay["diff"], (0.95, 0.70, 0.50)), 1.0, 0.25, bump=0.03)
    earth = blend(nt, "taze", blend(nt, "camur", old, wet), raw)
    white, at, dust, film, few, mix = (nt.nodes.new(k) for k in (
        "ShaderNodeBsdfPrincipled", "ShaderNodeAttribute", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeSeparateColor", "ShaderNodeMixShader"))
    place = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    white.inputs["Base Color"].default_value, white.inputs["Roughness"].default_value = (0.40, 0.39, 0.36, 1), 0.8
    at.attribute_name = "tuz"
    dust.inputs["Scale"].default_value = 330.0  # grains of a millimetre or two, each there or not
    film.inputs["Scale"].default_value, film.inputs["Detail"].default_value = 45.0, 8.0
    for n in (dust, film):
        nt.links.new(place, n.inputs["Vector"])
    nt.links.new(dust.outputs["Color"], few.inputs[0])
    thick = at.outputs["Fac"]
    grains = calc(nt, "MULTIPLY", calc(nt, "LESS_THAN", few.outputs[0], calc(nt, "MULTIPLY", thick, 0.75)), 0.85)
    veil = calc(nt, "MULTIPLY_ADD", calc(nt, "MULTIPLY", thick, 1.5), film.outputs[0], -0.22)  # what went into the earth and dried pale
    nt.links.new(calc(nt, "MINIMUM", calc(nt, "MAXIMUM", grains, veil), 1.0), mix.inputs[0])
    nt.links.new(earth, mix.inputs[1])
    nt.links.new(white.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def pit_material():
    m = bpy.data.materials.get("MEZAR_duvar")
    if m and m.get("hazir"):
        return m
    m = new_material("MEZAR_duvar")
    m["hazir"] = True
    nt = m.node_tree
    maps = scan_nodes(m, "excavated_soil_wall/excavated_soil_wall", "4k", uv="kazi")
    at, ramp = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeValToRGB")
    at.attribute_name = "derin"
    e = ramp.color_ramp.elements  # black topsoil a spade deep, then clay, then clay that never dries
    e[0].position, e[0].color = 0.05, (0.10, 0.10, 0.11, 1)
    e[1].position, e[1].color = 1.0, (0.16, 0.14, 0.13, 1)
    mid = e.new(0.34)
    mid.color = (0.44, 0.37, 0.32, 1)
    nt.links.new(at.outputs["Fac"], ramp.inputs[0])
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], ramp.outputs[0]), 0.62, 0.4, uv="kazi"), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def bed_material():
    m = bpy.data.materials.get("MEZAR_taban")
    if m and m.get("hazir"):
        return m
    m = new_material("MEZAR_taban")
    m["hazir"] = True
    nt = m.node_tree
    maps = scan_nodes(m, "brown_mud_03/brown_mud_03", "4k", uv="kazi")
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.80, 0.62, 0.48)), 0.75, 0.3, uv="kazi"), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def water(name, rafts):
    """Black ground water. What lies flat under the fog mirrors it, and the renderer leaves the fog out of every
    mirror, so it is given here: pale where the mirrored look goes low into the wood, dark where it goes up into the
    crowns, broken by the ripples. On the old ones last year's leaves drift together."""
    m = new_material(name)
    nt = m.node_tree
    b, noise, bump, geo = (nt.nodes.new(k) for k in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeNewGeometry"))
    b.inputs["Base Color"].default_value = (0.004, 0.005, 0.005, 1)
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.04, 0.5
    noise.inputs["Scale"].default_value = 8.0
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.45, 0.02
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    mirror, fog, both = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    mirror.inputs["IOR"].default_value = 1.33
    nt.links.new(bump.outputs[0], mirror.inputs["Normal"])
    back, sep = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeSeparateXYZ")
    back.operation = "REFLECT"
    nt.links.new(geo.outputs["Incoming"], back.inputs[0])
    nt.links.new(bump.outputs[0], back.inputs[1])
    nt.links.new(back.outputs[0], sep.inputs[0])
    up = calc(nt, "ABSOLUTE", sep.outputs["Z"])
    low = calc(nt, "POWER", calc(nt, "SUBTRACT", 1.0, up), 3.0)
    nt.links.new(calc(nt, "MULTIPLY", calc(nt, "MULTIPLY", mirror.outputs[0], low), FOG_IN_WATER), fog.inputs["Strength"])
    fog.inputs["Color"].default_value = (0.50, 0.66, 0.86, 1)
    nt.links.new(b.outputs[0], both.inputs[0])
    nt.links.new(fog.outputs[0], both.inputs[1])
    out = both.outputs[0]
    if rafts:
        leaf = scan_nodes(m, "decay_leaves/dry_decay_leaves", "4k", size=1.4)
        dead = surface(nt, leaf, tinted(nt, leaf["diff"], (0.22, 0.20, 0.17)), 0.7, 0.4)
        where, ramp, mix = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMixShader")
        where.inputs["Scale"].default_value = 2.4
        nt.links.new(geo.outputs["Position"], where.inputs["Vector"])
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.95, 0.98  # the scan's own height cuts the leaves out
        nt.links.new(calc(nt, "ADD", leaf["disp"], where.outputs[0]), ramp.inputs["Value"])
        nt.links.new(ramp.outputs[0], mix.inputs[0])
        nt.links.new(out, mix.inputs[1])
        nt.links.new(dead, mix.inputs[2])
        out = mix.outputs[0]
    nt.links.new(out, nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def rubble():
    """The rough build's stone becomes the scan of a real rubble wall, until the house gets its own turn."""
    m = M["stone"]
    nt = m.node_tree
    nt.nodes.clear()
    maps = scan_nodes(m, "broken_wall/broken_wall", "4k", size=3.0, box=True)
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.34, 0.33, 0.32)), 1.0, 0.2, bump=0.05), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])


def plank():
    m = new_material("MEZAR_tahta")
    nt = m.node_tree
    maps = scan_nodes(m, "weathered_brown_planks/weathered_brown_planks", "4k", uv="tahta")
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.42, 0.40, 0.38)), 1.0, 0.2, uv="tahta"), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# --- What stands on them ---------------------------------------------------------------------------------

def board(col, g, height, wood):
    """No name on it, only the years cut into its edges: down the right side first, then the left."""
    rnd = random.Random(f"{SEED}-tahta-{g.n}")
    tall, w, thick = 0.42 + 0.30 * TALL[min(g.n, 18) - 1], 0.085 + 0.012 * rnd.random(), 0.026
    pitch = min(0.0235, (tall - 0.16) / 20)

    def side(sign, count):
        pts = [(sign * w, -0.30)]
        for k in range(count):
            z = tall - 0.10 - k * pitch
            pts += [(sign * w, z - pitch * 0.36), (sign * (w - 0.013), z), (sign * w, z + pitch * 0.36)][::1]
        pts = [pts[0]] + sorted(pts[1:], key=lambda p: p[1])
        return pts + [(sign * w, tall - 0.05), (sign * (w - 0.03), tall + 0.01)]

    right, left = side(1, min(g.n, 20)), side(-1, max(0, g.n - 20))
    ring = right + [(0.0, tall + 0.05)] + left[::-1]
    n = len(ring)
    co = [(x, -thick / 2, z) for x, z in ring] + [(x, thick / 2, z) for x, z in ring]
    me = bpy.data.meshes.new(f"MEZAR_{g.n:02d}_tahta")
    me.from_pydata(co, [], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n + 0, (i + 1) % n + n, i + n)[::-1] for i in range(n)])
    uv = me.uv_layers.new(name="tahta")
    off = rnd.uniform(0, 5)
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((c.x + off) / 1.2, (c.z + (c.y if abs(p.normal.y) < 0.5 else 0)) / 1.2)
    me.materials.append(wood)
    ob = bpy.data.objects.new(me.name, me)
    at = g.at - g.u * (g.long / 2 + 0.20 + g.lip * 0.5)
    lean = 0.04 + 0.22 * g.age
    turn = math.atan2(g.u.y, g.u.x) + math.pi / 2 + rnd.gauss(0, 0.05 + 0.10 * g.age)
    ob.matrix_world = Matrix.Translation((*at, height(*at) - 0.10 * g.age)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(rnd.gauss(0, lean), 4, "Y") @ Matrix.Rotation(rnd.gauss(0, lean), 4, "X")
    ob["centik"] = g.n
    col.objects.link(ob)
    g.knot = ob.matrix_world @ Vector((0, 0, tall - 0.035))
    return ob


def tube_along(name, col, pts, radius, material, sides=6):
    pts = [Vector(p) for p in pts]
    co, quads = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if abs(d.z) > 0.95 else Vector((-d.y, d.x, 0)).normalized()
        b = d.cross(a)
        for k in range(sides):
            t = 6.2832 * k / sides + i * 0.35
            co.append(p + (a * math.cos(t) + b * math.sin(t)) * radius * (0.9 + 0.2 * ((i + k) % 2)))
    for i in range(len(pts) - 1):
        quads += [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for k in range(sides)]
    return np_mesh(name, col, [tuple(c) for c in co], quads, [material])


def string(col, row, height):
    """Red wool from board to board; past the last board it goes over the edge and ends on the clay in a loop the
    size of a wrist."""
    m = new_material("MEZAR_ip")
    nt = m.node_tree
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.30, 0.012, 0.010, 1), 0.95
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    pts = []
    for p, q in zip(row, row[1:]):
        a, b_ = p.knot, q.knot
        n = max(8, round((b_ - a).length / 0.05))
        sag = 0.05 + 0.05 * (b_ - a).length * (0.6 + 0.8 * random.Random(f"{SEED}-ip-{p.n}").random())
        for k in range(n):
            t = k / n
            c = a.lerp(b_, t)
            c.z = max(c.z - sag * 4 * t * (1 - t), height(c.x, c.y) + 0.012)
            pts.append(c)
    g = row[-1]
    lip = g.at - g.u * (g.long / 2 - 0.03)
    pts += [g.knot.lerp(Vector((*lip, height(*(lip - g.u * 0.1)) + 0.005)), k / 8) for k in range(9)]
    top, hand = pts[-1], g.at + g.v * 0.25 - g.u * 0.12
    wall = lip + g.u * 0.07
    pts += [Vector((*lip.lerp(wall, min(1, k / 4)), top.z + (g.floor + 0.02 - top.z) * k / 24)) for k in range(1, 25)]
    for k in range(1, 31):
        c = wall.lerp(hand, k / 30) + g.v * 0.05 * math.sin(k * 0.55) * (1 - k / 30)
        pts.append(Vector((*c, g.floor + 0.012)))
    for k in range(1, 34):
        t = 6.2832 * k / 26
        c = hand + g.u * 0.046 * math.sin(t) * (1 + 0.1 * math.sin(t * 2.3)) - g.v * 0.046 * (1 - math.cos(t))
        pts.append(Vector((*c, g.floor + 0.014 + 0.007 * (k > 24))))
    ob = tube_along("MEZAR_kirmizi_ip", col, pts, 0.0042, m)
    return tag(ob, "kendi kendine gerilir, sanki öbür ucundan biri çekiyor", "çekince bir kez geri çekilir ve bütün tahtalar titrer")


def spade_and_lantern(col, g, height):
    """Left in the heap as if she had only gone in for the water; the lantern hangs from its handle."""
    side = side_of(g)
    at = g.at + g.v * side * (g.wide / 2 + 0.60) - g.u * 0.42
    z = height(*at)
    lean = (g.v * -side * 0.20 + g.u * 0.10)
    up = Vector((lean.x, lean.y, 1)).normalized()
    across = g.u.to_3d()
    across = (across - up * across.dot(up)).normalized()
    rot = Matrix((across, up.cross(across), up)).transposed().to_4x4()
    base = Vector((*at, z + 0.503 - 0.24))
    for src in gltf_objects("rusted_spade_01"):
        ob = bpy.data.objects.new("MEZAR_kurek", src.data)
        ob.matrix_world = Matrix.Translation(base) @ rot
        col.objects.link(ob)
        tag(ob, None, "ziyaretçi dönüp tekrar baktığında kürek yerinde değildir")
    hook = base + rot @ Vector((0.070, 0, 0.575))
    hang = Matrix.Translation(hook - Vector((0, 0, 0.292))) @ Matrix.Rotation(math.atan2(g.v.y, g.v.x), 4, "Z")
    for src in gltf_objects("Lantern_01"):
        ob = bpy.data.objects.new("MEZAR_fener_" + ("cam" if "glass" in src.name else "govde"), src.data)
        ob.matrix_world = hang
        col.objects.link(ob)
        tag(ob, "ağır ağır sallanır; alevi gelene doğru eğilir")
    flame = new_material("MEZAR_alev")
    e = flame.node_tree.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value, e.inputs["Strength"].default_value = (1.0, 0.42, 0.10, 1), 60.0
    flame.node_tree.links.new(e.outputs[0], flame.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    prof = ((0, 0.0), (0.0045, 0.004), (0.0060, 0.011), (0.0040, 0.022), (0.0012, 0.032))
    co = [(r * math.cos(a), r * math.sin(a) * 0.5, z_) for r, z_ in prof for a in np.linspace(0, 6.2832, 10, endpoint=False)]
    ob = np_mesh("MEZAR_alev", col, co, grid_quads(len(prof), 10, wrap=True), [flame])
    ob.matrix_world = hang @ Matrix.Translation((0, 0, 0.078))
    lamp = bpy.data.objects.get("MEZAR_isik")
    if lamp is None:
        lamp = bpy.data.objects.new("MEZAR_isik", bpy.data.lights.new("MEZAR_isik", "POINT"))
    if lamp.name not in col.objects:
        col.objects.link(lamp)
    L = lamp.data
    L.energy, L.color, L.shadow_soft_size, L.volume_factor = 42.0, (1.0, 0.62, 0.30), 0.02, 0.35
    lamp.location = hang @ Vector((0, 0, 0.10))
    for o in col.objects:
        if o.name.startswith(("MEZAR_fener", "MEZAR_alev")):
            o.visible_shadow = False  # the lamp sits inside them
    return lamp


# --- The yard and the wood round it ----------------------------------------------------------------------

def rough_grass(col, row, edge, height):
    """What grows where nobody has cut for forty years, but not where she walks, and not yet on the new earth."""
    lib = bpy.data.collections["ORMAN_kutuphane"]
    if not any(o.get("kuru_ot") for o in lib.objects):
        dry_grass_protos()
    mats, straw = ([o.data for o in lib.objects if o.get("kuru_ot") == k] for k in ("hasir", "obek"))
    weeds = [o.data for k in ("nettle_plant",) for o in gltf_objects(k)]
    rnd = random.Random(f"{SEED}-arka-ot")
    house = ((-18, 12, -13, 12), (12, 32, 0, 8), (-14, -8, 15, 21), (18, 24, -14, -8), (-7, -1, -14.4, -4))
    made = 0
    x0, x1, y0, y1 = TERRACE
    for step, kind in ((0.55, "hasir"), (0.62, "obek")):
        spots = [(x0 + (i + rnd.random()) * step, y0 + (j + rnd.random()) * step)
                 for i in range(int((x1 - x0) / step)) for j in range(int((y1 - y0) / step))]
        spots = [(x, y) for x, y in spots if (y > 11 or x > 25 and y > -15)
                 and not any(a - 0.12 < x < b + 0.12 and c - 0.12 < y < d + 0.12 for a, b, c, d in house)]
        X, Y = np.array(spots).T
        E, W = edge(X, Y), trodden_way(X, Y, row)
        N = np.argmin([np.hypot(X - g.at.x, Y - g.at.y) for g in row], 0)
        F = 0.5 + drift(X * 0.5, Y * 0.5, 12, 3)
        for x, y, e, way, n, f in zip(X, Y, E, W, N, F):
            bald = max(way, (1 - row[n].age) ** 1.3 * max(0.0, 1.2 - max(e, 0)))  # trampled and buried round the new ones
            if e < 0.30 or rnd.random() < bald * 1.1 or rnd.random() > (e - 0.2) / 0.9 or kind == "obek" and rnd.random() > f:
                continue
            me = rnd.choice(mats if kind == "hasir" else straw)
            s = rnd.uniform(0.7, 1.2) * min(1.0, 0.45 + 0.5 * e) if kind == "hasir" else rnd.uniform(0.45, 1.0) * min(1.0, 0.35 + 0.5 * e)
            if kind == "obek" and rnd.random() < 0.05 and e > 0.5:
                me, s = rnd.choice(weeds), rnd.uniform(0.8, 1.5)
            ob = bpy.data.objects.new(f"arka_{kind}_{made:05d}", me)
            ob.location = (x, y, height(x, y) - 0.01)
            ob.rotation_euler = (rnd.gauss(0, 0.06), rnd.gauss(0, 0.06), rnd.uniform(0, 6.283))
            ob.scale = (s, s, s * (0.75 if kind == "hasir" else 1))
            ob.visible_shadow = kind != "hasir"
            ob.display_type = "BOUNDS"
            col.objects.link(ob)
            made += 1
    return made


MOONLIT = (1, 2, 3, 4, 6, 8, 10, 12, 13, 16, 20, 26, 33)  # the graves on which the moon falls through a gap in the crowns


def moon_gaps(row):
    """The low moon would never come through the wood: the trees in its way stay, but where it has to reach the
    ground they throw no shadow, as a lamp on a film set is hung in front of them."""
    way = Vector((math.cos(math.radians(MOON_AZ)), math.sin(math.radians(MOON_AZ))))
    clear = 0
    for o in bpy.data.collections["ORMAN"].objects:
        if not o.name.startswith("agac"):
            continue
        o.visible_shadow = True
        for g in (row[k - 1] for k in MOONLIT):
            to = Vector(o.location[:2]) - g.at
            if 0 < to.dot(way) < 48 and abs(to.x * way.y - to.y * way.x) < 2.6:
                o.visible_shadow = False
                clear += 1
                break
    return clear


def yard_mist(col):
    """The fog of the wood comes over the bank where there is no wall and lies on the graves to a man's chest."""
    x0, x1, y0, y1 = TERRACE
    ob = box("MEZAR_sis", col, x0 - 8, x1 + 10, 10.5, y1 + 14, TOP - 2.5, TOP + 3.2, None)
    east = box("MEZAR_sis_dogu", col, 32.4, x1 + 10, -22.0, 10.5, TOP - 2.5, TOP + 3.2, None)
    m = new_material("MEZAR_sis")
    nt = m.node_tree
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    sep, noise, fall, tear, mul, vol = (nt.nodes.new(k) for k in ("ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeVolumePrincipled"))
    nt.links.new(pos, sep.inputs[0])
    nt.links.new(pos, noise.inputs["Vector"])
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 0.28, 4.0
    fall.interpolation_type = tear.interpolation_type = "SMOOTHSTEP"
    for n, v in ((fall, (TOP + 0.2, TOP + 3.1, 1.0, 0.0)), (tear, (0.34, 0.68, 0.12, 1.0))):
        for k, x in zip(("From Min", "From Max", "To Min", "To Max"), v):
            n.inputs[k].default_value = x
    nt.links.new(sep.outputs["Z"], fall.inputs["Value"])
    nt.links.new(noise.outputs["Fac"], tear.inputs["Value"])
    half = nt.nodes.new("ShaderNodeMath")
    half.operation, half.inputs[1].default_value = "MULTIPLY", MIST
    mul.operation = "MULTIPLY"
    nt.links.new(fall.outputs[0], mul.inputs[0])
    nt.links.new(tear.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], half.inputs[0])
    nt.links.new(half.outputs[0], vol.inputs["Density"])
    vol.inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    nt.links.new(vol.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    for o in (ob, east):
        o.data.materials.clear()
        o.data.materials.append(m)
        o.display_type = "WIRE"


def wood_behind(col, row):
    """The forest that stands at the foot of the terrace and looks over it: no wall on this side, only trunks."""
    rnd = random.Random(f"{SEED}-arka-agac")
    x0, x1, y0, y1 = TERRACE
    extra = []
    for _ in range(400):  # a rank right under the bank
        side = rnd.random() < 0.68
        p = Vector((rnd.uniform(-24, x1 + 8), y1 + rnd.uniform(2.9, 9))) if side else Vector((x1 + rnd.uniform(3.0, 8), rnd.uniform(-20, y1 + 4)))
        if all((p - q).length > 3.1 for q in extra) and len(extra) < 26:
            extra.append(p)
    forest = bpy.data.collections["ORMAN"]
    for o in [o for o in forest.objects if o.name.startswith("agac_arka")]:
        bpy.data.objects.remove(o)
    for k, p in enumerate(extra):
        ob = bpy.data.objects.new(f"agac_arka_{k:02d}", bpy.data.meshes["PROTO_cam"])
        ob.location = (p.x, p.y, soil(p.x, p.y) - 0.15)
        lean = Vector((0, -1)) if p.y > y1 else Vector((-1, 0))
        ob.rotation_euler = (-lean.y * rnd.uniform(0.0, 0.07), lean.x * rnd.uniform(0.0, 0.07), rnd.uniform(0, 6.283))
        forest.objects.link(ob)
    felled = moon_gaps(row)
    count = wood_along([(-30, 24), (36, 24), (36, -20)], "3_ev_cevresi", 75.0)
    print("ORMAN evin arkasi:", count, "ay icin acilan", felled, flush=True)

    ferns = [[bracken(f"egrelti_{lod}_{k}", 40 + k, lod) for k in range(8)] for lod in range(3)]
    n = 0
    for _ in range(5200):
        back = rnd.random() < 0.7
        off = 22 * rnd.random() ** 1.6
        p = Vector((rnd.uniform(x0 - 4, x1 + 16), y1 + 0.3 + off)) if back else Vector((x1 + 0.3 + off, rnd.uniform(-22, y1 + 8)))
        if rnd.random() > 0.5 + 1.3 * float(drift(np.array([p.x * 0.2]), np.array([p.y * 0.2]), 8, 3)[0]):
            continue
        out = max(p.x - x1, p.y - y1)
        z = max(soil(p.x, p.y), TOP - 0.05 - out * (TOP + 1.8) / 2.6)  # up the bank of the terrace
        ob = bpy.data.objects.new(f"arka_egrelti_{n:05d}", rnd.choice(ferns[1 if out < 7 else 0]))
        ob.location = (p.x, p.y, z - 0.03)
        ob.rotation_euler = (rnd.gauss(0, 0.16), rnd.gauss(0, 0.16), rnd.uniform(0, 6.283))
        s = rnd.uniform(0.7, 1.35)
        ob.scale = (s, s, s)
        ob.display_type = "BOUNDS"
        col.objects.link(ob)
        n += 1
    return n


def build_back():
    parent = bpy.data.collections["KABA_DIS"]
    col = bpy.data.collections.get("D6_kirk_mezar") or sub(parent, "D6_kirk_mezar")
    grass = bpy.data.collections.get("D6_otlar") or sub(parent, "D6_otlar")
    for c in (col, grass):
        for o in list(c.objects):
            bpy.data.objects.remove(o)
    grass.hide_viewport = True
    row = graves()
    height, edge, ground = lay_ground(col, row)
    soilwall = scan(LIB / "materials/excavated_soil_wall/excavated_soil_wall_disp_4k.png", 2.0)
    clods = scan(LIB / "materials/brown_mud_03/brown_mud_03_disp_4k.png", 1.3)
    wood, pool = plank(), water("MEZAR_su", rafts=True)
    for g in row:
        pit(col, g, ground, soilwall, clods)
        board(col, g, height, wood)
        if g.water is not None:
            a, b, z = g.long / 2 + g.lip, g.wide / 2 + g.lip, float(yard_at(np.float64(g.at.x), np.float64(g.at.y))) + g.water
            co = [(*(g.at + g.u * p + g.v * q), z) for p, q in ((-a, -b), (a, -b), (a, b), (-a, b))]
            tag(np_mesh(f"MEZAR_{g.n:02d}_su", col, co, [(0, 1, 2, 3)], [pool]), "kara su halka halka titrer; halkalar ziyaretçinin adımlarından bir adım önce başlar")
    last = row[-1]
    a, b = last.long / 2 - 0.04, last.wide / 2 - 0.04
    tag(np_mesh("MEZAR_40_beden_suyu", col, [(*(last.at + last.u * p + last.v * q), last.seep) for p, q in ((-a, -b), (a, -b), (a, b), (-a, b))], [(0, 1, 2, 3)], [water("MEZAR_40_su", rafts=False)]),
        "ziyaretçi eğilince içinde kendi yüzü değil, yatan birinin yüzü görünür")
    string(col, row, height)
    spade_and_lantern(col, row[-1], height)
    rubble()
    print("MEZAR ot", rough_grass(grass, row, edge, height), "egrelti", wood_behind(grass, row), flush=True)
    yard_mist(col)
    tag(candle("MEZAR_hucre_mumu", col, 20.8, 1.3, TOP + 1.7, 40.0), "dördüncü hücrenin penceresinde yanar; ziyaretçi son mezarın başına gelince söner")
    mark = bpy.data.objects.new("MEZAR_40", None)
    mark.location = (*last.at, TOP)
    mark["mezarlar"] = json.dumps([[g.n, round(g.at.x, 2), round(g.at.y, 2), round(g.long, 2), round(g.deep, 2)] for g in row])
    col.objects.link(tag(mark, "kenarından toprak dökülür", "ziyaretçi sonuncunun başına gelip arkasına dönünce geçtiği otuz dokuz mezarın hepsi kapanmıştır"))

    def see(name, eye, to, lens, focus=None, stop=2.0, mist=None):
        view(name, eye, to, lens, None, focus, stop)
        if mist:
            bpy.data.objects[name]["sis"] = mist
    see("KAM_mezar_bas", (-9.0, 13.1, TOP + 1.62), (1.6, 16.3, TOP - 0.2), 22, mist=[26.0, 38.0, 4.5, 0.9])
    see("KAM_mezar_kose", (33.7, 12.6, TOP + 1.62), (36.0, -2.0, TOP + 0.1), 24, mist=[46.0, -26.0, 4.0, 0.45])
    side = last.v * side_of(last)
    eye = last.at - side * 3.1 + last.u * 1.5
    see("KAM_mezar_son", (*eye, TOP + 1.62), (*(last.at + side * 0.9 - last.u * 0.1), TOP + 0.80), 18, 3.6, 5.6, mist=[24.0, 24.0, 5.0, 0.6])
    see("KAM_mezar_dip_fener", (*(last.at - side * 0.30 + last.u * 0.04), TOP + 1.55), (*(last.at - side * 0.01 + last.u * 0.04), last.floor), 31, 3.0, 5.6, mist=[24.0, 24.0, 5.0, 0.5])
    hand = last.at + last.u * 0.42 + side * 0.085  # the lantern let down into the grave, not shown; its mirror falls on clay, and no fog glows round it
    bpy.data.objects["KAM_mezar_dip_fener"]["fener"] = [hand.x, hand.y, last.floor + 0.80, 0.40, 1.0, 0.76, 0.54, 0.0]
    if "FENER_ziyaretci" not in bpy.data.objects:  # the road brings the visitor's lantern; without it the light scene needs its own
        lamp = bpy.data.objects.new("FENER_ziyaretci", bpy.data.lights.new("FENER_ziyaretci", "POINT"))
        lamp.data.energy, lamp.data.shadow_soft_size = 30.0, 0.03
        bpy.data.collections["ISIK_KAMERA"].objects.link(lamp)
    see("KAM_mezar_ust", (-7.6, 13.5, F1 + 1.62), (6.0, 17.0, TOP), 20, mist=[34.0, 40.0, 4.0, 0.7])
