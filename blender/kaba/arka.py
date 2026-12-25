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
MIRRORS = {}
ROW = [(-6.9, 14.1), (0.0, 16.0), (10.0, 17.1), (23.5, 17.1), (31.0, 16.0), (34.9, 12.0), (35.3, 4.0), (35.1, -4.0), (32.6, -9.0), (27.4, -11.0)]
# how tall the visitor was at each birthday, metres; from eighteen on he stays as he is
TALL = (0.75, 0.87, 0.96, 1.03, 1.10, 1.16, 1.22, 1.28, 1.33, 1.38, 1.43, 1.49, 1.56, 1.63, 1.69, 1.73, 1.75, 1.76)
MIST = 0.07   # how thick the fog over the graves is
MIRROR = 6.0  # how much of the wood the old graves give back
FINE = 0.02  # metres between the points of the ground round the graves
LOOSE = "brown_mud_dry/brown_mud_dry"  # dug earth as it falls from the spade: crumbs, clods, small stones


# --- Where they lie ---------------------------------------------------------------------------------------

class Grave:
    def __init__(self, n, at):
        tall = TALL[min(n, len(TALL)) - 1]
        self.n, self.at = n, Vector(at)
        self.age = (YEARS - n) / (YEARS - 1)  # 1 is the oldest
        self.long, self.wide = tall + 0.14, 0.20 + 0.2968 * tall  # narrow: the shortest must still be a grave, not a hole
        rnd = random.Random(f"{SEED}-mezar-{n}")
        a = math.atan2(LAKE.y - at[1], LAKE.x - at[0]) + (rnd.gauss(0, 0.035) if n < YEARS else 0)
        self.u, self.v = Vector((math.cos(a), math.sin(a))), Vector((-math.sin(a), math.cos(a)))  # u: to the lake, the feet
        dug = 0.50 + 0.58 * tall
        self.deep = dug * (1 - 0.62 * self.age ** 0.8)
        self.small = 0.25 + 0.75 * (self.long - 0.89) / 1.01  # an arm-long grave keeps its four corners, or it is only a hole
        self.lip = 0.05 + 0.09 * self.age * self.small
        self.slant = min(0.03 + 0.07 * self.age * self.small, self.wide / 2 - 0.10)  # how far the foot of the wall has come in
        self.water = -rnd.uniform(0.16, 0.27) if n <= 35 else None  # depth below the lowest surviving lip, not the yard
        self.heap = 0.10 + 0.22 * (1 - self.age) ** 1.5 if n < YEARS else 0.56

    def local(self, x, y):
        dx, dy = x - self.at.x, y - self.at.y
        return dx * self.u.x + dy * self.u.y, dx * self.v.x + dy * self.v.y

    def edge(self, x, y):
        """Metres from the mouth of the grave, negative inside; the edge wanders, more where it has slumped."""
        a, b = self.local(x, y)
        r = 0.05 - 0.02 * self.age
        qa, qb = np.abs(a) - self.long / 2 + r, np.abs(b) - self.wide / 2 + r
        d = np.hypot(np.maximum(qa, 0), np.maximum(qb, 0)) + np.minimum(np.maximum(qa, qb), 0) - r
        return d - self.wander(x, y)

    def wander(self, x, y):
        x, y = np.asarray(x), np.asarray(y)
        return self.small * ((0.018 + 0.010 * self.age) * drift(x * 3.1, y * 3.1, 70 + self.n, 3) * 2 + 0.026 * drift(x * 13, y * 13, 170 + self.n, 2))  # and crumbled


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
    # gone under a grave, and well under the fine ground round it: at the same height its squares showed through as straight seams
    Z = yard(X, Y) - np.where(near < 0.36, 3.5, np.where(near < 0.78, 0.10, 0.0))
    dirt = ground_material()
    np_mesh("SEKI_ust", col, np.stack([X, Y, Z], -1).reshape(-1, 3), grid_quads(ny, nx), [dirt],
            point={"camur": trodden_way(X, Y, row), "taze": np.zeros(X.size), "tuz": np.zeros(X.size)})

    leaves = scan(LIB / "materials/decay_leaves/dry_decay_leaves_disp_4k.png", 2.0)
    clods, loose = scan(LIB / "materials/brown_mud_03/brown_mud_03_disp_4k.png", 1.3), scan(LIB / f"materials/{LOOSE}_disp_2k.png", 1.3)
    gx = np.arange(min(g.at.x for g in row) - 3.0, max(g.at.x for g in row) + 3.0, FINE)
    gy = np.arange(min(g.at.y for g in row) - 3.0, max(g.at.y for g in row) + 3.0, FINE)
    X, Y = (a.astype(np.float64) for a in np.meshgrid(gx, gy))
    D = np.full(X.shape, 9.0)
    drop, heap, fresh, salt = (np.zeros(X.shape) for _ in range(4))
    for g in row:
        i0, i1 = np.searchsorted(gx, (g.at.x - 2.9, g.at.x + 2.9))
        j0, j1 = np.searchsorted(gy, (g.at.y - 2.9, g.at.y + 2.9))
        w = np.s_[j0:j1, i0:i1]
        x, y = X[w], Y[w]
        d = g.edge(x, y)
        D[w] = np.minimum(D[w], d)
        drop[w] = np.maximum(drop[w], np.where(d < g.lip, (0.5 if g.n == YEARS else 0.16) * g.lip * (1 - np.clip(d, 0, g.lip) / g.lip) ** 2, 0))
        a, b = g.local(x, y)
        if g.n == YEARS:  # his heap lies on the side of the washing house, thrown up in spadefuls
            h = np.exp(-np.abs((a + 0.1) / 0.95) ** 2.6 - np.abs((b - side_of(g) * (g.wide / 2 + 0.62)) / 0.44) ** 1.9)
            h = h * (0.80 + 0.45 * drift(x * 1.6, y * 1.6, 31, 3))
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
    # the fine ground ends in a torn line, not in one drawn with a ruler round each grave
    far = np.where(D < 2.0, D + 0.42 * drift(X * 1.9, Y * 1.9, 12, 3) + 0.10 * drift(X * 9, Y * 9, 14, 2), D)
    keep = far < 1.36
    way = trodden_way(X, Y, row)
    z = yard_at(X, Y) - drop + heap
    soft = np.clip((1.26 - far) / 0.35, 0, 1)
    mud = np.clip(np.maximum(fresh, way), 0, 1)
    z = z + soft * ((1 - mud) * 0.022 * leaves(X, Y) + mud * (1 - fresh) * 0.007 * clods(X, Y) + fresh * 0.062 * loose(X, Y) + 0.012 * drift(X * 5, Y * 5, 9, 3))
    salt = salt * np.clip(0.75 - 1.3 * np.where(mud > 0.4, clods(X, Y), leaves(X, Y)), 0.15, 1.3)  # the rain carried it into the hollows
    z = np.where(far > 1.24, z - (far - 1.24) * 0.35, z)
    z = z - 0.004 * np.clip(1 - D / 0.03, 0, 1) ** 2  # the rim is worn, but a spade cut it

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
    out, s, bare = np.zeros(np.shape(a)), rnd.uniform(0, 0.2), 0.0
    while s < around:
        k = min(int(s / around * 400), 399)
        s += rnd.uniform(0.13, 0.34)
        if s < bare:
            continue
        if rnd.random() < (0.10 if last else 0.16):  # here the hand was empty, or the rain ran over it
            bare = s + rnd.uniform(0.25, 0.60) * (0.7 if last else 1.0)
            continue
        off = 0.13 + 0.70 * g.lip + rnd.gauss(0, 0.075) + (rnd.uniform(0.08, 0.30) if rnd.random() < 0.18 else 0)  # some of it flew wide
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
    # and before the handfuls one line, poured from the sack close round the mouth: it shuts the grave
    off = 0.075 + 0.45 * g.lip + 0.07 * drift(x * 2.3, y * 2.3, 311 + g.n, 2)
    line = np.exp(-np.abs((g.edge(x, y) - off) / (0.020 + 0.012 * g.age)) ** 1.8) * np.clip(0.70 + 3.0 * drift(x * 2.6, y * 2.6, 331 + g.n, 3), 0.0, 1.15)
    if last:  # open at the feet
        line = line * ~((a > g.long / 2 - 0.12) & (np.abs(b) < 0.36))
    out = 0.60 * out + 0.72 * line
    torn = np.clip(0.55 + 2.6 * drift(x * 9, y * 9, 211 + g.n, 4), 0, 1.5)
    return np.clip(out, 0, 1.2) * torn * (1.0 if last else rnd.uniform(0.7, 1.0))


def strew(X, Y, thick, ground, row):
    """The grains that have not melted yet: broken rock salt, most of them one to three millimetres, none over eight, sunk a little into the earth.
    Each grave has its own, so that a view draws only the near ones: further off the pale film in the earth is enough."""
    rng = np.random.default_rng(SEED if isinstance(SEED, int) else 1986)
    p = (thick ** 1.3).ravel()
    n = int(p.sum() * FINE ** 2 * 26000)  # grains on a square metre where it lies thickest
    k = rng.choice(p.size, n, p=p / p.sum())
    x, y = X.ravel()[k] + rng.uniform(-0.5, 0.5, n) * FINE, Y.ravel()[k] + rng.uniform(-0.5, 0.5, n) * FINE
    size = np.clip(rng.lognormal(math.log(0.0016), 0.80, n), 0.0008, 0.008)
    box_ = np.array([(i, j, l) for l in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float)
    co = box_[None] * rng.uniform(0.45, 1.0, (n, 8, 3)) * 0.5 * rng.uniform(0.45, 1.0, (n, 1, 3))  # a cube with its corners knocked off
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
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.25, 0.24, 0.225, 1), (0.10, 0.082, 0.064, 1)
    nt.links.new(at.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 0.92, 0.12  # damp and dull: with a glint each grain was a spark
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    heap = bpy.data.collections.get("D6_tuz") or sub(bpy.data.collections["KABA_DIS"], "D6_tuz")
    for o in list(heap.objects):
        bpy.data.objects.remove(o)
    dirty, whose = rng.beta(1.9, 1.8, n), np.argmin([np.hypot(x - g.at.x, y - g.at.y) for g in row], 0)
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
    return np.clip((0.46 - best) / 0.22, 0, 1)


# --- The pits --------------------------------------------------------------------------------------------

def mouth(g, n):
    """n points round the mouth with the way out at each, and how far along it they are."""
    r = 0.05 - 0.02 * g.age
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


def rootlets(col, g, X, Y, H, ox, oy, depth):
    """The grass and the trees were cut through with the earth: hair roots hang out of the upper wall, and here and there
    the stump of a thicker one, as long as the spade left it."""
    rnd = random.Random(f"{SEED}-kilkok-{g.n}")
    rows = [k for k, d in enumerate(depth) if 0.035 < d < 0.36]
    n, co, quads = X.shape[1], [], []
    for _ in range(round(2 * (g.long + g.wide) * 26)):
        k, i = rnd.choice(rows), rnd.randrange(n)
        if rnd.random() < depth[k] / 0.42:  # fewer the deeper
            continue
        thick = rnd.random() < 0.13
        long = rnd.uniform(0.015, 0.05) if thick else min(0.20, rnd.lognormvariate(math.log(0.055), 0.6))
        wide = rnd.uniform(0.0022, 0.0052) if thick else rnd.uniform(0.0004, 0.0012)
        p = Vector((X[k, i] + 0.012 * ox[i], Y[k, i] + 0.012 * oy[i], H[k, i]))
        d = Vector((-ox[i] + rnd.gauss(0, 0.5), -oy[i] + rnd.gauss(0, 0.5), rnd.gauss(-0.1, 0.4))).normalized()
        steps = 4 if thick else 8
        for j in range(steps + 1):
            a = d.orthogonal().normalized()
            b, w = d.cross(a), wide * (1 - (0.15 if thick else 0.75) * j / steps)
            co += [p + (a * math.cos(q) + b * math.sin(q)) * w for q in (0.0, 1.2566, 2.5133, 3.7699, 5.0265)]
            if j:
                m = len(co) - 10
                quads += [(m + q, m + (q + 1) % 5, m + 5 + (q + 1) % 5, m + 5 + q) for q in range(5)]
            p = p + d * ((long + 0.012) / steps)
            d = (d + Vector((rnd.gauss(0, 0.22), rnd.gauss(0, 0.22), rnd.gauss(0, 0.16) - (0.02 if thick else 0.24)))).normalized()
    m = bpy.data.materials.get("MEZAR_kilkok")
    if not m:
        m = new_material("MEZAR_kilkok")
        maps = scan_nodes(m, "pine_bark/pine_bark", "2k", size=0.25, box=True)
        m.node_tree.links.new(surface(m.node_tree, maps, tinted(m.node_tree, maps["diff"], (0.427, 0.36, 0.279)), 1.0, 0.25, bump=0.001), m.node_tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    np_mesh(f"MEZAR_{g.n:02d}_kilkok", col, [tuple(c) for c in co], quads, [m])


def pit(col, g, ground, soilwall, clods):
    """The inside of one grave: the lip, the cut wall with its spade marks or its slumped slope, the silted floor."""
    last = g.n == YEARS
    step = 0.005 if last else 0.016 if g.n > 30 else 0.022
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
    strength = 0.014 if last else 0.035 + 0.02 * g.age
    push = strength * bite + (0.012 if last else 0.02 + 0.05 * g.age) * drift(S * 2.2 + g.n, Z * 2.2, 3, 4)
    push = push + (0.045 if not last else 0.012 * np.clip(1.25 - Z / 0.26, 0.3, 1)) * clods(seam + 3.7 * g.n, Z + 1.3 * g.n)  # where the photograph on it shows the same clods
    if g.age < 1.1:  # each spadeful left a flat cut, a hand's breadth wide, in tiers as deep as the blade
        tier = np.floor(Z / 0.27 + 0.2 * np.sin(S * 1.3))
        strip = S / 0.19 + 0.37 * tier + 1.7 * drift(S * 2.3 + 11 * tier, tier * 3.3 + g.n, 8, 2)
        cell, deep_cut = strip % 1.0, np.clip(0.9 + 3.4 * drift(np.floor(strip) * 5.7, tier * 4.1 + g.n, 9, 2), 0.05, 2.0)
        if last:  # near the floor he stood in his own way and only scraped: from above, deep cuts there rose like dunes
            deep_cut = deep_cut * np.clip((down - Z) / 0.55, 0.12, 1)
        push = push + (0.012 if last else 0.040) * (1 - g.age / 1.6) * deep_cut * (1 - (2 * cell - 1) ** 2)
        push = push + (0.012 if last else 0.010) * soilwall(S * 2.6 + g.n, Z * 2.6)
    push = push * np.clip(t * rows / 6, 0, 1)
    if last:
        g.print = clay_print(g.long + 0.06, g.wide + 0.06, lambda p, q: clods(wx(p, q), wy(p, q)))
        push = push + clawed(g, a, b, down - depth)
        A, B = a[None] + na[None] * (out + push), b[None] + nb[None] * (out + push)
    else:
        # Weathered cuts have asymmetric banks, but the opposing walls must not fold through one another.
        # Scale each cross-section about its centre rather than offsetting tight rounded corners past their radius.
        half_width, half_length = g.wide / 2, g.long / 2
        limit = 0.52 * half_width
        phase = g.n * 2.399963229728653
        angle = 2 * math.pi * S / around
        slump = 1.0 + (0.18 - 0.08 * g.age) * np.cos(angle + phase) + 0.09 * np.sin(2 * angle - phase) + 0.6 * drift(2.4 * np.cos(angle) + 3.1 * g.n, 2.4 * np.sin(angle), 45, 3)
        inset = np.clip(np.minimum(np.maximum(-out, 0), 0.82 * limit) * slump, 0, limit)
        relief = np.maximum(out, 0) + np.clip(push, -0.034, 0.034) * (0.4 + 0.6 * g.small)
        settle = (0.012 + 0.018 * g.age) * t ** 1.5
        A = a[None] * (1 - inset / half_length) + na[None] * relief + 0.45 * settle * math.cos(phase)
        B = b[None] * (1 - inset / half_width) + nb[None] * relief + settle * math.sin(phase)
    rim = ground(wx(a, b), wy(a, b)) - 0.001  # from the ground itself down to the level of the cut within a hand
    H = top[None] - depth + (rim - top)[None] * np.clip(1 - depth / 0.10, 0, 1)
    rootlets(col, g, wx(A, B), wy(A, B), H, na * g.u.x + nb * g.v.x, na * g.u.y + nb * g.v.y, depth[:, 0])
    foot_a, foot_b, foot_h = A[-1], B[-1], H[-1]
    rings = 0 if last else max(8, round(g.wide / 2 / step))
    k = 1 - (np.arange(1, rings + 1) / max(rings, 1))[:, None]
    core = np.sign(foot_a) * np.minimum(np.abs(foot_a), max(g.long - g.wide, 0.05) / 2)  # the middle is a line, not a point
    FA, FB = core * (1 - k) + foot_a * k, foot_b * k
    gap = (1 - k) * np.hypot(foot_a - core, foot_b)
    floor = np.mean(foot_h) - 0.05 + (foot_h - np.mean(foot_h) + 0.05) * np.exp(-gap / 0.09)
    FX, FY = wx(FA, FB), wy(FA, FB)
    floor = floor + (0.05 * clods(FX, FY) + 0.02 * drift(FX * 4, FY * 4, 21, 3)) * np.clip(gap / 0.05, 0, 1)
    co = np.concatenate([np.stack([wx(A, B), wy(A, B), H], -1).reshape(-1, 3), np.stack([FX, FY, floor], -1).reshape(-1, 3)])
    wet = np.zeros(len(co))
    if g.water is not None:
        # A level pool inside the collapsed cut; the lowest broken lip keeps it from overflowing.
        # The first pool must expose some of its horizontal surface to a standing visitor.
        # Retain a broken wall of at least a hand's depth, ten to twenty-seven centimetres.
        clearance = max(g.water, -0.13) if g.n <= 4 else g.water
        g.water_z = max(float(np.min(rim)) + clearance, float(np.median(floor)) + 0.04)
        g.clear = float(np.mean(rim)) - g.water_z
        wet = np.clip((g.water_z + 0.055 - co[:, 2]) / 0.055, 0, 1)
    run = np.hypot(np.hypot(np.diff(A, axis=0), np.diff(B, axis=0)), np.diff(H, axis=0)).mean(1)
    run = np.broadcast_to(np.concatenate([[0], np.cumsum(run)])[:, None], Z.shape)
    uv = np.concatenate([np.stack([np.broadcast_to(seam, Z.shape) + 3.7 * g.n, run + 1.3 * g.n], -1).reshape(-1, 2) / 2.0,
                         np.stack([FX, FY], -1).reshape(-1, 2) / 1.3])
    quads = grid_quads(rows + rings, n, wrap=True)
    deep = np.concatenate([depth.repeat(n, 1).ravel(), np.full(rings * n, down)])
    ob = np_mesh(f"MEZAR_{g.n:02d}_cukur", col, co, quads, [cut_material(down) if last else pit_material(), bed_material()],
                 point={"derin": deep, "taze": np.full(len(co), 1 - g.age), "su_kenari": wet}, uvs={"kazi": uv},
                 index=np.repeat((0, 1), ((rows - 1) * n, rings * n)))
    if last:
        g.wall = ob.data
        last_floor(col, g, float(np.mean(foot_h)) + 0.07, wx, wy)
    else:
        g.floor = float(np.median(floor))
    return ob


def clawed(g, a, b, up):
    """Over the hand by his head four nails went down the wall: how deep, for every point of the wall."""
    out = np.zeros(np.broadcast_shapes(a[None].shape, up.shape))
    for k, (ta, tb) in enumerate(g.print[3]["tips"]["r"]):
        start = (0.52, 0.60, 0.57, 0.47)[k]
        line = ta + 0.030 * (k - 1.5) * up + 0.018 * np.sin(7 * up + 0.5 * k)
        r = np.abs(a[None] - line) / 0.0085
        there = np.clip((start - up) / 0.05, 0, 1) * np.clip(1.25 - up / start * 0.6, 0, 1) * (b[None] * tb > 0)
        out = out + 0.017 * there * (np.exp(-r ** 2.4) - 0.40 * np.exp(-((r - 1.75) / 0.55) ** 2))
    return out


def last_floor(col, g, z0, wx, wy):
    """The clay he lay in, the earth that has run down the walls since, and the water in the print."""
    A, B, z, held = g.print
    foot = np.maximum(np.abs(A) - (g.long / 2 - g.slant), np.abs(B) - (g.wide / 2 - g.slant))  # metres to the wall, negative inside
    run = np.exp(-np.clip(-foot - 0.02, 0, 9) / 0.060) * np.clip(0.62 + 2.4 * drift(A * 4, B * 4, 99, 4), 0.16, 1.6)
    z = z + (0.105 * run + 0.03 * np.clip(run * 3, 0, 1) * drift(A * 26, B * 26, 90, 3)) * (1 - held["press"])
    below = np.where(held["wet"], np.clip(held["level"] - z, 0, 1), 0)
    X, Y = wx(A, B), wy(A, B)
    np_mesh("MEZAR_40_taban", col, np.stack([X, Y, z0 + z], -1).reshape(-1, 3), grid_quads(*A.shape), [print_material()],
            point={"iz": held["press"], "su": below, "nemli": np.maximum(np.clip(1 - (z - held["level"]) / 0.012, 0, 1) * (soften(held["wet"].astype(float), 8) > 0.02),
                                        np.exp(-np.clip(-foot - 0.05, 0, 9) / 0.13) * np.clip(1.0 + 1.5 * drift(A * 5, B * 5, 89, 3), 0, 1))},
            uvs={"kazi": np.stack([X, Y], -1).reshape(-1, 2) / 1.3})
    pool = soften(held["wet"].astype(float), 3).ravel()
    q = grid_quads(*A.shape)
    q = q[(pool[q] > 0.01).any(1)]
    used, at = np.unique(q, return_inverse=True)
    g.seep, g.floor = z0 + held["level"], z0 + float(np.median(z))
    tag(np_mesh("MEZAR_40_beden_suyu", col, np.stack([X.ravel()[used], Y.ravel()[used], np.full(len(used), g.seep)], -1), at.reshape(-1, 4), [seep_material()]),
        "ziyaretçi eğilince içinde kendi yüzü değil, yatan birinin yüzü görünür")

    def clay(p, q):
        j, i = (int(np.clip(round((c - lo) / CLAY), 0, n - 1)) for c, lo, n in ((q, B[0, 0], A.shape[0]), (p, A[0, 0], A.shape[1])))
        return z0 + float(z[j, i])
    g.clay = clay


# --- The print in the last grave -------------------------------------------------------------------------

CLAY = 0.004  # metres between the points of the last floor: a finger is four of them wide
# how deep each part of a man on his back goes into wet clay, metres: the bone presses, the hollows hardly touch
SINK = {"head": 0.078, "neck_01": 0.070, "clavicle": 0.074, "spine_03": 0.078, "spine_02": 0.070, "spine_01": 0.068, "pelvis": 0.088,
        "thigh": 0.066, "calf": 0.060, "foot": 0.072, "ball": 0.022, "upperarm": 0.060, "lowerarm": 0.052, "hand": 0.036}
CLOTHED = ("spine", "pelvis", "clavicle", "thigh", "upperarm", "lowerarm", "calf")  # the coat and the trousers lay in the clay with him


def lying():
    """He lay on his back and did not lie still: the head turned away, one hand by it at the wall, the other dug in beside
    the hip, one knee fallen out. Returns the skin in the grave's own axes (feet, side, up), how deep each point of it
    wants to go, its faces, and the finger tips and wrist of both hands. The body itself is never drawn."""
    from sahne.figur import Figure
    body = Figure("adam")
    pts = body.pose({"upperarm_r": (-0.46, 0.04, -0.86), "lowerarm_r": (0.02, 0.04, 1), "hand_r": (-0.10, 0.02, 1),
                     "upperarm_l": (0.32, 0.04, -1), "lowerarm_l": (-0.10, 0.04, -1), "hand_l": (0.16, 0.02, -1),
                     "thigh_l": (0.10, 0.02, -1), "calf_l": (0.04, 0.02, -1), "thigh_r": (-0.44, 0.03, -0.90), "calf_r": (0.34, 0.03, -0.94),
                     "spine_03": (0.05, 0, 1), "neck_01": (0.10, 0.03, 1), "head": (0.16, 0.10, 0.97)},
                    turns={"head": ((0, 0, 1), 0.55), "foot_l": ((0, 0, 1), 0.45), "foot_r": ((0, 0, 1), -0.9)}, firm=1.0)
    size = TALL[-1] / np.ptp(body.rest[:, 2])
    mid = np.array([(pts[:, 0].max() + pts[:, 0].min()) / 2, 0, (pts[:, 2].max() + pts[:, 2].min()) / 2])
    lay = lambda q: np.stack([mid[2] - q[..., 2], q[..., 0] - mid[0], -q[..., 1]], -1) * size
    skin, w = lay(pts), body.weights
    low = np.zeros(len(body.bones))
    for k in range(len(low)):  # the clay takes each bone by itself: none of them hangs over it
        mine = w[:, k] > 0.45
        low[k] = skin[mine, 2].min() if mine.any() else np.nan
    for k, parent in enumerate(body.parents):
        if np.isnan(low[k]):
            low[k] = low[parent] if parent >= 0 else 0.0
    sink = np.array([SINK.get(b.removesuffix("_l").removesuffix("_r"), 0.021) for b in body.bones])
    skin[:, 2] -= w @ low
    cloth = w @ np.array([b.startswith(CLOTHED) for b in body.bones], float)
    tips, wrist = {}, {side: lay(body.at(f"hand_{side}"))[:2] for side in "lr"}
    for side in "lr":
        ks = [body.bones.index(f"{f}_03_{side}") for f in ("index", "middle", "ring", "pinky")]
        tips[side] = lay(np.array([body.now[k] + body.rot[k] @ (body.end[k] - body.start[k]) for k in ks]))[:, :2]
        tips["heel_" + side] = lay(np.asarray(body.at(f"foot_{side}")))[:2] + np.array([0.05, 0.0])
    return skin, w @ sink, body.quads, tips, wrist, cloth


def soften(field, passes):
    for _ in range(passes):
        q = np.pad(field, 1, mode="edge")
        field = (4 * q[1:-1, 1:-1] + 2 * (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) + q[:-2, :-2] + q[:-2, 2:] + q[2:, :-2] + q[2:, 2:]) / 16
    return field


def furrow(z, A, B, path, wide, deep):
    """One finger drawn through the clay: a groove that starts shallow, ends deep, its earth pushed up on both sides."""
    best, along = np.full(z.shape, 9.0), np.zeros(z.shape)
    for i, (p, q) in enumerate(zip(path, path[1:])):
        d = q - p
        t = np.clip(((A - p[0]) * d[0] + (B - p[1]) * d[1]) / (d @ d), 0, 1)
        r = np.hypot(A - p[0] - t * d[0], B - p[1] - t * d[1])
        near = r < best
        best, along = np.where(near, r, best), np.where(near, (i + t) / (len(path) - 1), along)
    r = best / wide
    return z + deep * (0.35 + 0.65 * along) * (-np.exp(-r ** 2.4) + 0.42 * np.exp(-((r - 1.75) / 0.55) ** 2))


def clay_print(long, wide, clods=None):
    """The floor of the last grave on an even grid, zero where it was cut: flat spade cuts trodden half smooth, the print
    of the man who lay there, the furrows of his fingers where something drew him away by the feet, and where black
    water has gathered in it."""
    from mathutils.bvhtree import BVHTree
    xs, ys = np.arange(-long / 2, long / 2 + CLAY, CLAY), np.arange(-wide / 2, wide / 2 + CLAY, CLAY)
    A, B = np.meshgrid(xs, ys)
    f1, f2, who = cells(A / 0.27 + 1.1 * drift(A * 3, B * 3, 91), B / 0.22 + 0.9 * drift(A * 3, B * 3, 95), 53)  # one spadeful beside the other
    rough = soften((who - 0.5) * 0.010, 9) + 0.018 * drift(A * 3.2, B * 3.2, 92, 3) + 0.005 * drift(A * 13, B * 13, 96, 3)
    grain = clods(A, B) if clods else drift(A * 30, B * 30, 93, 4)
    skin, sink, quads, tips, wrist, cloth = lying()
    tree = BVHTree.FromPolygons(skin.tolist(), quads.tolist())
    press, worn = np.full(A.shape, -1.0), np.zeros(A.shape)
    for i in np.ndindex(A.shape):
        hit = tree.ray_cast(Vector((A[i], B[i], -1.0)), Vector((0, 0, 1)))
        if hit[0] is not None:
            press[i], worn[i] = sink[quads[hit[2]]].mean() - hit[0].z, cloth[quads[hit[2]]].mean()
    press = press - 0.030 * np.clip(drift(A * 9, B * 9, 97, 4) + 0.06, 0, 1) * (press < 0.016)  # where he hardly lay the edge is torn
    coat = soften(((press > 0) & (worn > 0.5)).astype(float), 90)  # loose wet cloth is wider than the man in it
    coat = np.clip((coat - 0.34 + 0.55 * drift(A * 7, B * 7, 87, 3)) / 0.16, 0, 1)
    folds = np.abs(drift(A * 5 + 3 * drift(A * 3, B * 3, 85, 2), B * 34 + 9 * drift(A * 4, B * 4, 86, 2), 88, 3)) ** 0.8  # ridges of clay that came up between its creases
    under = coat * (0.015 - 0.012 * np.clip(0.16 - folds, 0, 1))
    inside = soften(np.maximum(press > 0, coat > 0.5).astype(float), 1)
    deep = np.maximum(0.92 * soften(np.maximum(press, 0), 3) * (0.94 + 0.35 * drift(A * 5, B * 5, 98, 3)) + 0.6 * under * (press > 0), under)
    deep = soften(deep, 4)  # wet clay closes over every small thing: what is left is the man, not the weave of his coat
    ring = np.clip(soften(inside, 26) * 2 - soften(inside, 3), 0, 1) * (1 - inside)  # what he pushed away stands round him
    torn = 0.55 + 1.5 * np.clip(drift(A * 14, B * 14, 94, 3) + 0.25, 0, 1)
    smooth = np.clip(soften(inside, 3), 0, 1)
    z = rough * (1 - 0.85 * smooth) + 0.026 * ring * torn - deep + 0.005 * grain * (1 - 0.85 * smooth)
    rnd = random.Random("iz")
    for side, reach in (("l", -0.19), ("r", 0.25)):  # one hand held on while something drew him to the feet, the other tried to lift him
        bend = rnd.uniform(0.02, 0.045)
        for k, tip in enumerate(tips[side]):
            far = reach * (1 - 0.13 * abs(k - 1.2)) * rnd.uniform(0.88, 1.08)
            path = [tip + np.array([-far * (1 - t), bend * math.sin(3.1 * t) + 0.006 * math.sin(9 * t + k)]) for t in np.linspace(0, 1, 9)]
            z = furrow(z, A, B, path, 0.0072 - 0.0008 * (k == 3), 0.017)
    for side in "lr":  # he pushed with his heels
        for k in range(3 if side == "r" else 1):
            at = tips["heel_" + side] + np.array([-0.05 * k, (0.035 * k - 0.02) * (1 if tips["heel_" + side][1] < 0 else -1)])
            z = furrow(z, A, B, [at - (0.0, 0.0), at + (0.07, 0.006), at + (0.17 - 0.03 * k, 0.02)], 0.021, 0.022)
    level = float(np.percentile(z[deep > 0.012], 32))
    # a puddle needs a rim: only what lies inside the print stands full
    wet = (z < level) & (soften(inside, 6) > 0.35)
    return A, B, z, {"press": smooth, "level": level, "wet": wet, "tips": tips, "wrist": wrist}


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


def damp_earth(m, **how):
    """The scan of dug earth, its dry sand colour taken down to the dark damp ground of this wood."""
    maps, dull = scan_nodes(m, LOOSE, "2k", **how), m.node_tree.nodes.new("ShaderNodeHueSaturation")
    dull.inputs["Saturation"].default_value, dull.inputs["Value"].default_value = 0.62, 0.62
    m.node_tree.links.new(maps["diff"], dull.inputs["Color"])
    maps["diff"] = dull.outputs[0]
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


def leaves_on(m, under, fewer=0.0):
    """Whole leaves lying on the earth one by one, in drifts: of a photographed litter only those that stand highest."""
    nt = m.node_tree
    lone = scan_nodes(m, "leaves_forest_ground/leaves_forest_ground", "2k", size=2.0, box=True)
    dull = nt.nodes.new("ShaderNodeHueSaturation")
    dull.inputs["Saturation"].default_value = 0.62
    nt.links.new(lone["diff"], dull.inputs["Color"])
    fallen = surface(nt, lone, tinted(nt, dull.outputs[0], (0.30, 0.27, 0.24)), 0.85, 0.3, bump=0.010)
    high, drifted, most, mix = (nt.nodes.new(k) for k in ("ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMixShader"))
    high.interpolation_type = most.interpolation_type = "SMOOTHSTEP"
    high.inputs["From Min"].default_value, high.inputs["From Max"].default_value = 0.565, 0.605
    nt.links.new(lone["disp"], high.inputs["Value"])
    drifted.inputs["Scale"].default_value, drifted.inputs["Detail"].default_value = 2.6, 4.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], drifted.inputs["Vector"])
    most.inputs["From Min"].default_value, most.inputs["From Max"].default_value = 0.40 + fewer, 0.56 + fewer  # the wind left them
    nt.links.new(drifted.outputs[0], most.inputs["Value"])
    nt.links.new(calc(nt, "MULTIPLY", high.outputs[0], most.outputs[0]), mix.inputs[0])
    nt.links.new(under, mix.inputs[1])
    nt.links.new(fallen, mix.inputs[2])
    return mix.outputs[0]


def ground_material():
    """Rotted leaf over earth; trodden mud where she walks; raw clay where she dug."""
    m = new_material("MEZAR_toprak")
    nt = m.node_tree
    leaf, mud = scan_nodes(m, "decay_leaves/dry_decay_leaves", "4k", size=2.0), scan_nodes(m, "brown_mud_03/brown_mud_03", "4k", size=1.3)
    clay = damp_earth(m, size=1.3, box=True)  # the heap is too steep to be painted from above
    old = surface(nt, leaf, tinted(nt, leaf["diff"], (0.19, 0.27, 0.33)), 1.0, 0.25)
    wet = surface(nt, mud, tinted(nt, mud["diff"], (0.30, 0.27, 0.24)), 1.0, 0.03)
    wet.node.inputs["Normal"].links[0].from_node.inputs["Strength"].default_value = 0.25  # seen along the way its clods ran together into ripples
    raw = surface(nt, clay, tinted(nt, clay["diff"], (0.33, 0.30, 0.28)), 1.0, 0.10, bump=0.012)  # the heap's own shape carries the clods: more is drawn out into fur
    earth = blend(nt, "taze", leaves_on(m, blend(nt, "camur", old, wet), 0.02), raw)
    white, at, dust, film, few, mix = (nt.nodes.new(k) for k in (
        "ShaderNodeBsdfPrincipled", "ShaderNodeAttribute", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeSeparateColor", "ShaderNodeMixShader"))
    place = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    white.inputs["Base Color"].default_value, white.inputs["Roughness"].default_value = (0.22, 0.21, 0.195, 1), 0.95
    at.attribute_name = "tuz"
    dust.inputs["Scale"].default_value = 330.0  # grains of a millimetre or two, each there or not
    film.inputs["Scale"].default_value, film.inputs["Detail"].default_value = 26.0, 12.0
    for n in (dust, film):
        nt.links.new(place, n.inputs["Vector"])
    nt.links.new(dust.outputs["Color"], few.inputs[0])
    thick = at.outputs["Fac"]
    grains = calc(nt, "MULTIPLY", calc(nt, "LESS_THAN", few.outputs[0], calc(nt, "MULTIPLY", thick, 0.75)), 0.85)
    veil = calc(nt, "MULTIPLY_ADD", calc(nt, "MULTIPLY", thick, 3.0), film.outputs[0], -0.42)  # what went into the earth and dried pale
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
    # the same loose earth as above: the scan of a dug wall is smooth and the pits looked moulded by hand
    maps = damp_earth(m, uv="kazi", size=1.0)
    at, ramp = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeValToRGB")
    at.attribute_name = "derin"
    e = ramp.color_ramp.elements  # black topsoil a spade deep, then clay, then clay that never dries
    e[0].position, e[0].color = 0.05, (0.22, 0.20, 0.18, 1)
    e[1].position, e[1].color = 1.0, (0.33, 0.29, 0.26, 1)
    mid = e.new(0.30)
    mid.color = (0.48, 0.42, 0.37, 1)
    nt.links.new(at.outputs["Fac"], ramp.inputs[0])
    colour = tinted(nt, maps["diff"], ramp.outputs[0])
    # real wet clay at the waterline
    wet_maps = scan_nodes(m, "ground_025/Ground025", "2k", uv="kazi", size=0.5,
                          files={"diff": "2K-JPG_Color.jpg", "rough": "2K-JPG_Roughness.jpg",
                                 "nor_gl": "2K-JPG_NormalGL.jpg", "disp": "2K-JPG_Displacement.jpg"})
    wet = nt.nodes.new("ShaderNodeAttribute")
    wet.attribute_name = "su_kenari"
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wet.outputs["Fac"], mix.inputs[0])
    nt.links.new(surface(nt, maps, colour, 1.0, 0.08, uv="kazi"), mix.inputs[1])
    nt.links.new(surface(nt, wet_maps, tinted(nt, wet_maps["diff"], (0.17, 0.165, 0.155)), 0.80, 0.25, uv="kazi"), mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def cut_material(deep):
    """The last one was dug tonight: a spade deep of black crumbling topsoil, and under it damp clay sliced clean, with
    the photograph of a dug wall on it; loose earth only where a slice has broken away."""
    m = new_material("MEZAR_40_duvar")
    nt = m.node_tree
    crumbs_, slice_ = damp_earth(m, size=1.3, box=True), scan_nodes(m, "excavated_soil_wall/excavated_soil_wall", "4k", size=1.0, box=True)  # from three sides: along the wall it was drawn out over every step like the grain of wood
    dull, torn, top, mix = (nt.nodes.new(k) for k in ("ShaderNodeHueSaturation", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMixShader"))
    dull.inputs["Saturation"].default_value = 0.72
    nt.links.new(tinted(nt, slice_["diff"], (0.22, 0.20, 0.185)), dull.inputs["Color"])
    foot = calc(nt, "MINIMUM", 1.0, calc(nt, "MAXIMUM", 0.0, calc(nt, "MULTIPLY", 2.2, calc(nt, "SUBTRACT", attribute(nt, "derin"), deep - 0.55))))
    nt.links.new(calc(nt, "SUBTRACT", 1.0, calc(nt, "MULTIPLY", foot, 0.20)), dull.inputs["Value"])  # the ground water stands in the lowest hand's breadths
    loose = surface(nt, crumbs_, tinted(nt, crumbs_["diff"], (0.24, 0.215, 0.19)), 1.0, 0.08, bump=0.012)
    clean = surface(nt, slice_, dull.outputs[0], 0.66, 0.36, bump=0.030)
    torn.inputs["Scale"].default_value, torn.inputs["Detail"].default_value = 5.5, 6.0
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], torn.inputs["Vector"])
    top.interpolation_type = "SMOOTHSTEP"  # where the topsoil ends is no ruled line either
    top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = 0.46, 0.60
    nt.links.new(calc(nt, "MULTIPLY_ADD", attribute(nt, "derin"), 0.62, calc(nt, "ADD", 0.70, calc(nt, "MULTIPLY", torn.outputs[0], -0.72))), top.inputs["Value"])
    nt.links.new(top.outputs[0], mix.inputs[0])
    nt.links.new(loose, mix.inputs[1])
    nt.links.new(clean, mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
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


def attribute(nt, name):
    n = nt.nodes.new("ShaderNodeAttribute")
    n.attribute_name = name
    return n.outputs["Fac"]


def print_material():
    """One clay all over: the same scan where he lay and where he did not, only pressed smoother and wetter there;
    under the water it goes dark with the depth."""
    m = new_material("MEZAR_40_kil")
    nt = m.node_tree
    maps = scan_nodes(m, "brown_mud_03/brown_mud_03", "4k", uv="kazi")
    b, n, grey = (nt.nodes.new(k) for k in ("ShaderNodeBsdfPrincipled", "ShaderNodeNormalMap", "ShaderNodeHueSaturation"))
    press, damp, depth = (attribute(nt, k) for k in ("iz", "nemli", "su"))
    grey.inputs["Saturation"].default_value = 0.62
    nt.links.new(tinted(nt, maps["diff"], (0.50, 0.44, 0.38)), grey.inputs["Color"])
    dim = calc(nt, "MULTIPLY", calc(nt, "SUBTRACT", 1.15, calc(nt, "MULTIPLY", press, 0.16)), calc(nt, "SUBTRACT", 1.0, calc(nt, "MULTIPLY", damp, 0.45)))
    dim = calc(nt, "MULTIPLY", dim, calc(nt, "POWER", 2.718, calc(nt, "MULTIPLY", depth, -170.0)))
    nt.links.new(dim, grey.inputs["Value"])
    nt.links.new(grey.outputs[0], b.inputs["Base Color"])
    nt.links.new(calc(nt, "MAXIMUM", calc(nt, "SUBTRACT", calc(nt, "MULTIPLY_ADD", maps["rough"], 0.80, 0.16), calc(nt, "ADD", calc(nt, "MULTIPLY", press, 0.08), calc(nt, "MULTIPLY", damp, 0.16))), 0.56), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.32
    n.uv_map = "kazi"
    nt.links.new(maps["nor_gl"], n.inputs["Color"])
    nt.links.new(calc(nt, "SUBTRACT", 0.42, calc(nt, "MULTIPLY", press, 0.34)), n.inputs["Strength"])
    nt.links.new(n.outputs[0], b.inputs["Normal"])
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def seep_material():
    """A finger of ground water: one looks through it at the clay, and it gives back the lantern."""
    m = new_material("MEZAR_40_su")
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    through, gloss, mix, edge, noise, bump = (nt.nodes.new(k) for k in (
        "ShaderNodeBsdfTransparent", "ShaderNodeBsdfAnisotropic", "ShaderNodeMixShader", "ShaderNodeFresnel", "ShaderNodeTexNoise", "ShaderNodeBump"))
    edge.inputs["IOR"].default_value = 1.33
    gloss.inputs["Roughness"].default_value = 0.012
    through.inputs["Color"].default_value = (0.68, 0.65, 0.60, 1)  # dark water: at 0.42 it lay in the print like a cut-out of black paper
    noise.inputs["Scale"].default_value = 14.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.25, 0.002
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"], noise.inputs["Vector"])
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    for k in (gloss, edge):
        nt.links.new(bump.outputs[0], k.inputs["Normal"])
    nt.links.new(calc(nt, "MINIMUM", calc(nt, "MULTIPLY", edge.outputs[0], 3.0), 1.0), mix.inputs[0])
    nt.links.new(through.outputs[0], mix.inputs[1])
    nt.links.new(gloss.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def water():
    """Black ground water. The renderer's own mirrors leave the fog out, and the fog is the only light there is; so each
    view first photographs the wood from the surface of its pools (cek.py, mirror()) and the water gives that picture
    back by the true angle, broken by a ring or two. MEZAR_ayna is that picture, ayna_yeri where it was taken."""
    m = new_material("MEZAR_su")
    nt = m.node_tree
    geo, own = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeTexCoord")
    noise, wave, bump = (nt.nodes.new(k) for k in ("ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeBump"))
    noise.inputs["Scale"].default_value = 5.0
    wave.wave_type, wave.rings_direction = "RINGS", "SPHERICAL"
    wave.inputs["Scale"].default_value, wave.inputs["Distortion"].default_value = 3.2, 2.2
    nt.links.new(own.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    far = nt.nodes.new("ShaderNodeVectorMath")
    far.operation = "LENGTH"
    nt.links.new(own.outputs["Object"], far.inputs[0])
    rings = calc(nt, "MULTIPLY", wave.outputs["Fac"], calc(nt, "MULTIPLY", calc(nt, "MAXIMUM", calc(nt, "SUBTRACT", 1.0, calc(nt, "MULTIPLY", far.outputs["Value"], 1.8)), 0.0), calc(nt, "MULTIPLY", calc(nt, "GREATER_THAN", nt.nodes.new("ShaderNodeObjectInfo").outputs["Random"], 0.6), 0.22)))
    nt.links.new(calc(nt, "ADD", calc(nt, "MULTIPLY", noise.outputs[0], 0.35), rings), bump.inputs["Height"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.35, 0.006
    back, shift, at, env, light = (nt.nodes.new(k) for k in ("ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexEnvironment", "ShaderNodeEmission"))
    eye = nt.nodes.new("ShaderNodeVectorMath")
    eye.operation, eye.inputs["Scale"].default_value = "SCALE", -1.0
    nt.links.new(geo.outputs["Incoming"], eye.inputs[0])
    back.operation = "REFLECT"
    nt.links.new(eye.outputs[0], back.inputs[0])
    nt.links.new(bump.outputs[0], back.inputs[1])
    shift.operation, shift.name = "SUBTRACT", "ayna_yeri"
    nt.links.new(geo.outputs["Position"], shift.inputs[0])
    at.operation = "MULTIPLY_ADD"  # the trees stand some nine metres off: each pool sees them from its own place
    at.inputs[1].default_value = (1 / 9, 1 / 9, 1 / 9)
    nt.links.new(shift.outputs[0], at.inputs[0])
    low = nt.nodes.new("ShaderNodeVectorMath")  # the crowns hang over the yard: they are nearer than where the picture was taken
    low.operation, low.inputs[1].default_value = "MULTIPLY", (1.0, 1.0, 0.42)
    nt.links.new(back.outputs[0], low.inputs[0])
    nt.links.new(low.outputs[0], at.inputs[2])
    nt.links.new(at.outputs[0], env.inputs[0])
    env.image = bpy.data.images.get("MEZAR_ayna") or bpy.data.images.new("MEZAR_ayna", 16, 8, float_buffer=True)
    still = nt.nodes.new("ShaderNodeGamma")
    still.inputs[1].default_value = 1.45
    pale = nt.nodes.new("ShaderNodeHueSaturation")  # black water takes the colour out of what it gives back
    pale.inputs["Saturation"].default_value = 0.55
    nt.links.new(env.outputs[0], pale.inputs["Color"])
    nt.links.new(pale.outputs[0], still.inputs[0])
    nt.links.new(still.outputs[0], light.inputs["Color"])
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Incoming"], dot.inputs[0])
    nt.links.new(bump.outputs[0], dot.inputs[1])
    graze = calc(nt, "SUBTRACT", 1.0, calc(nt, "ABSOLUTE", dot.outputs["Value"]))
    # the bank over the pool stands in the mirror too: where the look, thrown back, meets it before it clears its top
    turn, p_, r_ = nt.nodes.new("ShaderNodeVectorTransform"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeSeparateXYZ")
    turn.vector_type, turn.convert_from, turn.convert_to = "VECTOR", "WORLD", "OBJECT"
    nt.links.new(back.outputs[0], turn.inputs[0])
    nt.links.new(own.outputs["Object"], p_.inputs[0])
    nt.links.new(turn.outputs[0], r_.inputs[0])
    reach = []
    for axis, half in (("X", "yari_boy"), ("Y", "yari_en")):
        run = calc(nt, "MAXIMUM", calc(nt, "ABSOLUTE", r_.outputs[axis]), 0.001)
        reach.append(calc(nt, "DIVIDE", calc(nt, "SUBTRACT", attribute(nt, half), calc(nt, "MULTIPLY", p_.outputs[axis], calc(nt, "SIGN", r_.outputs[axis]))), run))
    climbs = calc(nt, "MULTIPLY", calc(nt, "MAXIMUM", calc(nt, "MINIMUM", *reach), 0.0), r_.outputs["Z"])
    ragged = calc(nt, "MULTIPLY", attribute(nt, "kiyi"), calc(nt, "ADD", 0.45, calc(nt, "MULTIPLY", noise.outputs[0], 1.2)))
    bank = nt.nodes.new("ShaderNodeMapRange")
    bank.inputs["From Min"].default_value, bank.inputs["From Max"].default_value = -0.02, 0.03
    bank.inputs["To Min"].default_value = 0.10
    nt.links.new(calc(nt, "SUBTRACT", climbs, ragged), bank.inputs["Value"])
    strength = calc(nt, "MULTIPLY", calc(nt, "ADD", 0.014, calc(nt, "POWER", graze, 3.0)), MIRROR)
    nt.links.new(calc(nt, "MULTIPLY", strength, bank.outputs[0]), light.inputs["Strength"])
    deep, both = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeAddShader")
    deep.inputs["Base Color"].default_value = (0.006, 0.006, 0.005, 1)
    deep.inputs["Roughness"].default_value, deep.inputs["Specular IOR Level"].default_value = 0.08, 0.3
    nt.links.new(bump.outputs[0], deep.inputs["Normal"])
    near, lit = nt.nodes.new("ShaderNodeBsdfAnisotropic"), nt.nodes.new("ShaderNodeAddShader")  # the bank itself, lit by the lantern, is in the frame: the renderer can mirror that
    near.inputs["Roughness"].default_value = 0.05
    nt.links.new(bump.outputs[0], near.inputs["Normal"])
    nt.links.new(calc(nt, "MULTIPLY", calc(nt, "SUBTRACT", 1.0, bank.outputs[0]), calc(nt, "MINIMUM", calc(nt, "ADD", 0.16, calc(nt, "MULTIPLY", graze, 0.5)), 0.6)), near.inputs["Color"])
    nt.links.new(deep.outputs[0], lit.inputs[0])
    nt.links.new(near.outputs[0], lit.inputs[1])
    nt.links.new(lit.outputs[0], both.inputs[0])
    nt.links.new(light.outputs[0], both.inputs[1])
    leaf = scan_nodes(m, "decay_leaves/dry_decay_leaves", "4k", size=1.4)
    dead = surface(nt, leaf, tinted(nt, leaf["diff"], (0.22, 0.20, 0.17)), 0.7, 0.4)
    where, ramp, mix = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMixShader")
    where.inputs["Scale"].default_value = 2.4
    nt.links.new(geo.outputs["Position"], where.inputs["Vector"])
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 1.07, 1.10  # the scan's own height cuts the leaves out
    nt.links.new(calc(nt, "ADD", leaf["disp"], where.outputs[0]), ramp.inputs["Value"])
    nt.links.new(ramp.outputs[0], mix.inputs[0])
    nt.links.new(both.outputs[0], mix.inputs[1])
    nt.links.new(dead, mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def bank_light(col, first, centre):
    """The moon through a gap over the first graves: it shows their banks; it has no mirror image of its own."""
    light = bpy.data.lights.new("MEZAR_su_kenar_ay", "AREA")
    light.shape = "DISK"
    light.energy, light.size, light.color = 30.0, 5.2, (0.65, 0.78, 1.0)
    light.specular_factor, light.volume_factor = 0.0, 0.0
    lamp = bpy.data.objects.new(light.name, light)
    col.objects.link(lamp)
    xy = first.at + 4.5 * (first.at - Vector((-9.0, 13.1))).normalized()
    sky = bpy.data.objects.new("MEZAR_tahta_gok", light.copy())
    sky.data.energy, sky.data.size = 14.0, 4.0  # what the mist gives back on the side of the boards that looks to the house
    sky.location = (first.at.x + 3.4, 12.6, TOP + 4.0)
    sky.rotation_euler = (Vector((centre.x, centre.y, TOP + 0.3)) - sky.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sky)
    lamp.location = (xy.x, xy.y, first.water_z + 3.7)
    lamp.rotation_euler = (Vector((centre.x, centre.y, first.water_z)) - lamp.location).to_track_quat("-Z", "Y").to_euler()


def rubble():
    """The rough build's stone becomes the scan of a real rubble wall, until the house gets its own turn."""
    m = M["stone"]
    nt = m.node_tree
    nt.nodes.clear()
    maps = scan_nodes(m, "broken_wall/broken_wall", "4k", size=3.0, box=True)
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.34, 0.33, 0.32)), 1.0, 0.2, bump=0.05), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])


def plank():
    """A board greyed by its winters: the last one still has some of its own brown, the first is grey through."""
    m = new_material("MEZAR_tahta")
    nt = m.node_tree
    maps = scan_nodes(m, "grey_wood/wood_planks_grey", "4k", uv="tahta")
    year, hue, part = (nt.nodes.new(k) for k in ("ShaderNodeAttribute", "ShaderNodeMixRGB", "ShaderNodeMath"))
    year.attribute_type, year.attribute_name = "OBJECT", "centik"
    part.operation, part.inputs[1].default_value = "POWER", 9.0  # three or four winters take most of the brown
    nt.links.new(calc(nt, "DIVIDE", year.outputs["Fac"], 40.0), part.inputs[0])
    nt.links.new(part.outputs[0], hue.inputs[0])
    hue.inputs[1].default_value, hue.inputs[2].default_value = (0.60, 0.61, 0.60, 1), (1.45, 1.18, 0.92, 1)
    here, up, damp, stain = (nt.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMapRange"))
    damp.inputs["Scale"].default_value, damp.inputs["Detail"].default_value = 14.0, 5.0
    nt.links.new(here.outputs["Object"], up.inputs[0])
    nt.links.new(here.outputs["Object"], damp.inputs["Vector"])
    nt.links.new(calc(nt, "MULTIPLY_ADD", damp.outputs[0], -0.40, calc(nt, "ADD", up.outputs["Z"], 0.20)), stain.inputs["Value"])
    stain.interpolation_type = "SMOOTHSTEP"  # its foot has drunk from the ground every winter
    stain.inputs["From Min"].default_value, stain.inputs["From Max"].default_value = 0.02, 0.26
    stain.inputs["To Min"].default_value, stain.inputs["To Max"].default_value = 0.30, 1.0
    colour = tinted(nt, tinted(nt, maps["diff"], hue.outputs[0]), stain.outputs[0])
    nt.links.new(surface(nt, maps, colour, 1.0, 0.25, uv="tahta"), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


PLANKS, PLANK = 5, 0.176  # the scan shows five upright boards side by side; so much of its width is one of them without its gaps


# --- What stands on them ---------------------------------------------------------------------------------

def board(col, g, height, wood):
    """No name on it, only the years cut into its edges: down the right side first, then the left. No two alike: what
    was at hand, wide or narrow, the old ones rotted through at the top and fallen out of true."""
    rnd = random.Random(f"{SEED}-tahta-{g.n}")
    tall, w, thick = (0.42 + 0.30 * TALL[min(g.n, 18) - 1]) * rnd.uniform(0.86, 1.12), rnd.uniform(0.070, 0.125), rnd.uniform(0.026, 0.042)
    pitch = min(0.027, (tall - 0.14) / 20)
    notch = min(0.024, 0.30 * w)

    def side(sign, count):
        pts = [(sign * w * rnd.uniform(0.93, 1.0), -0.30), (sign * w, tall * 0.2)]
        for k in range(count):
            z = tall - 0.10 - k * pitch
            z += rnd.gauss(0, 0.20) * pitch
            cut = notch * min(1.35, rnd.lognormvariate(-0.35, 0.45))  # another knife, another hand's strength each year
            pts += [(sign * w, z - pitch * 0.38), (sign * (w - cut), z + rnd.uniform(-0.15, 0.15) * pitch), (sign * w, z + pitch * 0.34)]
        return sorted(pts, key=lambda q: q[1]) + [(sign * w, tall - 0.05)]

    right, left = side(1, min(g.n, 20)), side(-1, max(0, g.n - 20))
    if rnd.random() < 0.25 + 0.45 * g.age:  # rotted: the top has broken away along the grain
        k = rnd.randint(5, 8)
        slope = rnd.choice((-1, 1)) * rnd.uniform(0.02, 0.07)
        top = [(x, tall - 0.035 + slope * x / w + rnd.uniform(-0.022, 0.045)) for x in np.linspace(w * 0.92, -w * 0.92, k)]
    else:
        top = [(w - 0.03, tall + 0.01), (0.0, tall + 0.05), (-w + 0.03, tall + 0.01)]
    ring = np.array(right + top + left[::-1])
    n = len(ring)
    d = np.roll(ring, -1, 0) - np.roll(ring, 1, 0)
    out = np.stack([d[:, 1], -d[:, 0]], -1) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
    inner = ring - out * 0.0045  # a worn edge, which takes the moon
    layers = [(inner, -thick / 2), (ring, -thick / 2 + 0.005), (ring, thick / 2 - 0.005), (inner, thick / 2)]
    bow = lambda x, z: 0.010 * math.sin(2.4 * z + g.n) + 0.05 * x * z * math.sin(g.n * 1.7)  # warped by forty winters
    co = [(x, y + bow(x, z), z) for pts, y in layers for x, z in pts]
    faces = [tuple(range(n)), tuple(range(4 * n - 1, 3 * n - 1, -1))]
    faces += [((i + 1) % n + r * n, i + r * n, i + (r + 1) * n, (i + 1) % n + (r + 1) * n) for r in range(3) for i in range(n)]
    me = bpy.data.meshes.new(f"MEZAR_{g.n:02d}_tahta")
    me.from_pydata(co, [], faces)
    uv = me.uv_layers.new(name="tahta")
    off, one = rnd.uniform(0, 5), (rnd.randrange(PLANKS) + 0.5) / PLANKS  # one board of the scan for one board here, its
    # grain upright (laid across several, each marker was a little fence of fourteen slats)
    size = 2 * w / PLANK
    for p in me.polygons:
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (one + (c.x if abs(p.normal.y) > 0.5 else c.y) / size, off + c.z / size)
    me.materials.append(wood)
    ob = bpy.data.objects.new(me.name, me)
    at = g.at - g.u * (g.long / 2 + 0.20 + g.lip * 0.5)
    lean = 0.05 + 0.15 * g.age
    turn = math.atan2(g.u.y, g.u.x) + math.pi / 2 + rnd.gauss(0, 0.05 + 0.14 * g.age)
    tilt = [max(-0.42, min(0.42, rnd.gauss(0, lean))) for _ in range(2)]
    ob.matrix_world = Matrix.Translation((*at, height(*at) - 0.10 * g.age)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Rotation(tilt[0], 4, "Y") @ Matrix.Rotation(tilt[1], 4, "X")
    ob["centik"] = g.n
    col.objects.link(ob)
    g.knot = ob.matrix_world @ Vector((0, 0, tall - 0.10))
    g.stands = (ob.matrix_world.copy(), w, thick / 2, tall - 0.10, bow)
    return ob


def wound(g, before, after, r=0.0035):
    """The thread round the board: in at the edge that looks to the one before, once about it, out to the next."""
    place, w, half, z, bow = g.stands
    home = place.inverted()
    side = [0.0 if (home @ p).x > 0 else math.pi for p in (before or after, after)]
    out = []
    for t in np.linspace(side[0], side[1] + 2 * math.pi, 46):
        c, s_ = math.cos(t), math.sin(t)
        x, y = (w + r) * math.copysign(abs(c) ** 0.22, c), (half + r) * math.copysign(abs(s_) ** 0.22, s_)
        up = z + 0.016 * (t - side[0]) / (2 * math.pi) - 0.008 + 0.003 * math.sin(3 * t + g.n)
        out.append(place @ Vector((x, y + bow(x, up), up)))
    return out


def tube_along(name, col, pts, radius, material, sides=6, point=None):
    """radius: one, or one for every point."""
    pts = [Vector(p) for p in pts]
    thick = np.broadcast_to(radius, len(pts))
    co, quads = [], []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if abs(d.z) > 0.95 else Vector((-d.y, d.x, 0)).normalized()
        b = d.cross(a)
        for k in range(sides):
            t = 6.2832 * k / sides + i * 0.35
            co.append(p + (a * math.cos(t) + b * math.sin(t)) * thick[i] * (0.82 + 0.36 * ((i + k) % 2)))
    for i in range(len(pts) - 1):
        quads += [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for k in range(sides)]
    return np_mesh(name, col, [tuple(c) for c in co], quads, [material], point={k: np.repeat(v, sides) for k, v in (point or {}).items()})


def through(pts, every):
    """A smooth curve through the points, sampled every so many metres."""
    pts = [Vector(p) for p in pts]
    ends = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        n = max(2, round((c - b).length / every))
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (k / n for k in range(n))]
    return out + [pts[-1]]


def string(col, row, height):
    """Red wool from board to board, hand-spun, thick and thin; where it hangs to the ground it is wet and dark. Past the
    last board it goes over the edge, down the clay, across the place where the throat lay, and ends in a slip loop
    round the wrist of the print."""
    m = new_material("MEZAR_ip")
    nt = m.node_tree
    b, mix = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value, mix.inputs[7].default_value = (0.115, 0.010, 0.009, 1), (0.055, 0.005, 0.005, 1)
    nt.links.new(attribute(nt, "islak"), mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    nt.links.new(b.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    ends = [None] + [g.knot for g in row] + [row[-1].at.to_3d() - row[-1].u.to_3d() * row[-1].long * 0.4 + Vector((0, 0, TOP))]
    rings = [wound(g, ends[i], ends[i + 2]) for i, g in enumerate(row)]
    pts, wet = [], []
    for p, ring, after in zip(row, rings, rings[1:]):
        a, b_ = ring[-1], after[0]
        pts += ring[:-1]
        wet += [0.25] * (len(ring) - 1)
        across = Vector((a.y - b_.y, b_.x - a.x, 0)).normalized()
        rnd = random.Random(f"{SEED}-ip-{p.n}")
        n = max(8, round((b_ - a).length / 0.04))
        sag = 0.05 + 0.07 * (b_ - a).length * rnd.uniform(0.4, 1.8)
        blown = (b_ - a).length * rnd.uniform(-0.07, 0.07)
        for k in range(n):
            t = k / n
            c = a.lerp(b_, t) + across * (blown * math.sin(math.pi * t) + 0.012 * math.sin(7 * t + p.n))
            low = height(c.x, c.y) + 0.004
            c.z += -sag * 4 * t * (1 - t) + 0.010 * float(drift(np.float64(k * 0.23), np.float64(p.n), 61, 2))
            wet.append(float(np.clip(1 - (c.z - low) / 0.05, 0, 1)))
            c.z = max(c.z, low)
            pts.append(c)
    g = row[-1]
    put = lambda a, b, up=0.003: Vector((*(g.at + g.u * a + g.v * b), g.clay(a, b) + up))
    lip = g.at - g.u * (g.long / 2 - 0.02) + g.v * 0.03
    edge = Vector((*lip, height(*(lip - g.u * 0.10)) + 0.004))
    wall = np.empty((len(g.wall.vertices), 3), np.float32)
    g.wall.vertices.foreach_get("co", wall.ravel())
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(wall.tolist(), [tuple(q.vertices) for q in g.wall.polygons])
    down = []  # it lies on the clay of the wall, wherever the spade left it
    for t in np.linspace(0.04, 0.97, 22):
        c = edge + Vector((0, 0, (g.floor - edge.z) * t))
        hit = tree.ray_cast(Vector((*(g.at + g.v * (0.03 + 0.012 * math.sin(5 * t))), c.z)), Vector((-g.u.x, -g.u.y, 0)))[0]
        if hit:
            down.append(hit + Vector((g.u.x, g.u.y, 0)) * 0.005)
    wa, wb = (float(c) for c in g.print[3]["wrist"]["l"])
    way = [(-g.long / 2 + 0.09, 0.05), (-0.73, 0.15), (-0.585, 0.03), (-0.42, 0.00), (-0.22, 0.05), (wa - 0.17, wb - 0.14), (wa - 0.055, wb - 0.055)]
    pts += rings[-1]
    wet += [0.25] * len(rings[-1])
    from_ = rings[-1][-1]
    tail = through([from_, from_.lerp(edge, 0.5) - Vector((0, 0, 0.05)), edge, *down, *(put(*c) for c in way)], 0.012)
    tail = [Vector((c.x, c.y, max(c.z, g.clay(*g.local(c.x, c.y)) + 0.0025))) if c.z < g.floor + 0.22 else c for c in tail]
    loop = []  # drawn together round the wrist, then the knot, then the end left over
    for k in range(40):
        t = 2.35 + 6.2832 * k / 39  # it starts and ends at the knot, on the side of the string
        r = 0.050 * (1 + 0.16 * math.sin(2 * t + 0.6) + 0.06 * math.sin(5 * t))
        loop.append(put(wa + 0.015 - r * 1.15 * math.sin(t), wb + r * 0.95 * math.cos(t), 0.004))
    knot = tail[-1]
    turns = [knot + Vector((0.006 * math.cos(2.1 * k), 0.006 * math.sin(2.1 * k), 0.003 + 0.0012 * k)) for k in range(9)]
    end = through([turns[-1], put(wa - 0.085, wb - 0.02), put(wa - 0.115, wb - 0.005)], 0.008)
    pts += tail + through([knot, *loop, knot], 0.008) + turns + end
    wet += [float(np.clip(1.15 - (c.z - g.floor) / 0.45, 0, 1)) if c.z < g.floor + 0.5 else 0.0 for c in pts[len(wet):]]
    s_ = np.arange(len(pts)) * 0.31
    thick = 0.0040 * (1 + 0.9 * drift(s_, s_ * 0, 62, 3) * 2 * 0.5)
    ob = tube_along("MEZAR_kirmizi_ip", col, pts, np.clip(thick, 0.0026, 0.0062), m, point={"islak": np.array(wet)})
    return tag(ob, "kendi kendine gerilir, sanki öbür ucundan biri çekiyor", "çekince bir kez geri çekilir ve bütün tahtalar titrer")


# --- The last one's earth --------------------------------------------------------------------------------

def stone_corner(name, col, x1, y0, y1, z1):
    """A corner of the house or its tower that a visitor passes close by, looking along it. A photograph on a box ends in a
    line drawn with a ruler, and seen aslant it is drawn out like bark; here the stones of that same photograph stand out
    as far as its own height says, course by course. x1, y0: the corner, facing east and south; y1: how far it runs."""
    z0 = TOP
    high, step, r = scan(LIB / "materials/broken_wall/broken_wall_disp_4k.png", 3.0), 0.016, 0.05
    front, turn, side = np.arange(-1.9, -r, step), np.linspace(0, math.pi / 2, 6), np.arange(r, y1 - y0, step)
    px = np.concatenate([x1 + front, x1 - r + r * np.sin(turn), np.full(side.size, x1)])
    py = np.concatenate([np.full(front.size, y0), y0 + r - r * np.cos(turn), y0 + side])
    nx = np.concatenate([np.zeros(front.size), np.sin(turn), np.ones(side.size)])
    ny = np.concatenate([-np.ones(front.size), -np.cos(turn), np.zeros(side.size)])
    z = np.arange(z0 - 0.05, z1, step)
    Z, PX = np.meshgrid(z, px, indexing="ij")
    PY, NX, NY = (np.broadcast_to(a, Z.shape) for a in (py, nx, ny))
    h = high(PX, Z) * NY ** 2 + high(PY, Z) * NX ** 2  # as the photograph itself is laid on
    course = Z / 0.21 + 0.5 * drift(Z * 0.9, PX * 0.6, 401, 2)
    own = np.random.default_rng(1986).uniform(-1, 1, 64)
    k, f = np.floor(course).astype(int) % 64, course % 1
    round_ = np.clip(np.minimum(f, 1 - f) / 0.14, 0, 1) ** 0.5  # a joint between one stone and the next
    near = np.exp(-(np.hypot(PX - x1, PY - y0) / 0.30) ** 2)
    out = 0.045 + 0.075 * h + near * ((0.030 * own[k] + 0.012) * round_ - 0.030 * (1 - round_))
    out = np.maximum(out, 0.004)
    out[:, 0] = 0.0  # it runs into the wall there
    co = np.stack([PX + NX * out, PY + NY * out, Z], -1).reshape(-1, 3)
    return np_mesh(name, col, co, grid_quads(len(z), len(px)), [M["stone"]])


def quoins(name, col, x1, y0, z1):
    """Cut stones up the corner of the house (docs/DESIGN.md: rubble walls, dressed corners), laid long and short by turns,
    each with its worn arris, its chipped edges and the lichen of a hundred and thirty years."""
    m = bpy.data.materials.get("EV_kesme_tas") or new_material("EV_kesme_tas")
    if not m.get("hazir"):
        m["hazir"], nt = True, m.node_tree
        maps, dull = scan_nodes(m, "mossy_rock/mossy_rock", "2k", size=1.1, box=True), nt.nodes.new("ShaderNodeHueSaturation")
        dull.inputs["Saturation"].default_value = 0.42
        nt.links.new(tinted(nt, maps["diff"], (0.43, 0.375, 0.32)), dull.inputs["Color"])
        nt.links.new(surface(nt, maps, dull.outputs[0], 1.0, 0.25, bump=0.006), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    skin, rnd = scan(LIB / "materials/mossy_rock/mossy_rock_disp_2k.png", 1.1), random.Random(f"{SEED}-{name}")
    step, r_, stand, z, k = 0.011, 0.035, 0.115, TOP - 0.12, 0
    co, faces, base = [], [], 0
    while z < z1:
        high = rnd.uniform(0.25, 0.34)
        south, east = (rnd.uniform(0.58, 0.72), rnd.uniform(0.30, 0.38))[:: 1 if k % 2 else -1]
        front, turn, side = np.arange(-south, -r_, step), np.linspace(0, math.pi / 2, 7), np.arange(r_, east, step)
        px = np.concatenate([x1 + front, x1 - r_ + r_ * np.sin(turn), np.full(side.size, x1)])
        py = np.concatenate([np.full(front.size, y0), y0 + r_ - r_ * np.cos(turn), y0 + side])
        nx = np.concatenate([np.zeros(front.size), np.sin(turn), np.ones(side.size)])
        ny = np.concatenate([-np.ones(front.size), -np.cos(turn), np.zeros(side.size)])
        along = np.concatenate([front + south, south - r_ + turn * r_, south + side - 2 * r_ + math.pi / 2 * r_])
        up = np.arange(0, high - 0.020, step)
        U, A = np.meshgrid(up, along, indexing="ij")
        PX, PY, NX, NY = (np.broadcast_to(q, U.shape) for q in (px, py, nx, ny))
        Z = z + U
        gone = 0.5 * drift(A * 9 + 7 * k, U * 9, 611, 3)  # where the edge has been knocked off
        rim = np.minimum(np.minimum(U, up[-1] - U), np.minimum(A, along[-1] - A)) - 0.022 * np.clip(gone, 0, 1)
        soft = 0.022
        fall = np.where(rim < soft, soft - np.sqrt(np.maximum(soft ** 2 - (soft - np.maximum(rim, 0)) ** 2, 0)), 0) + np.where(rim <= 0, 0.09, 0)
        face = skin(PX, Z) * NY ** 2 + skin(PY, Z) * NX ** 2
        out = stand + rnd.uniform(-0.008, 0.008) + 0.010 * (face - 0.5) + 0.008 * drift(A * 3 + 5 * k, U * 3, 612, 2) - fall
        co.append(np.stack([PX + NX * out, PY + NY * out, Z], -1).reshape(-1, 3))
        faces.append(np.asarray(grid_quads(len(up), len(px))) + base)
        base += co[-1].shape[0]
        z, k = z + high, k + 1
    return np_mesh(name, col, np.concatenate(co), np.concatenate(faces), [m])


def cap_stones():
    """Real scanned stones, thinned to what a fist-sized thing needs, darkened to the colour of the wall."""
    lib = bpy.data.collections["ORMAN_kutuphane"]
    have = [o for o in lib.objects if o.get("harpusta")]
    if have:
        return [o.data for o in have]
    out = []
    for src in gltf_objects("rock_07") + gltf_objects("boulder_01") + [o for k in ("stone_01", "namaqualand_boulder_05") for o in blend_objects(k)]:
        me = lighter(src.data, 2400).copy()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co -= (co.max(0) + co.min(0)) / 2
        size = np.ptp(co, 0)
        co = co[:, np.argsort(-size)] / size.max()  # longest along x, flattest side down
        me.vertices.foreach_set("co", co.ravel())
        me.name = f"HARPUSTA_{src.name}"
        for i, m in enumerate(list(me.materials)):
            if not m:
                continue
            dark = bpy.data.materials.get(f"{m.name}_duvar") or m.copy()
            if not dark.get("koyu"):
                dark.name, dark["koyu"] = f"{m.name}_duvar", True
                nt = dark.node_tree
                b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
                link = next((l for l in nt.links if l.to_socket == b.inputs["Base Color"]), None)
                if link:
                    s = link.from_socket
                    nt.links.remove(link)
                    nt.links.new(tinted(nt, s, (0.20, 0.24, 0.28)), b.inputs["Base Color"])
                b.inputs["Specular IOR Level"].default_value = 0.2
            me.materials[i] = dark
        me.update()
        o = bpy.data.objects.new(me.name, me)
        o["harpusta"] = True
        lib.objects.link(o)
        out.append(me)
    return out


def clod_material(name="MEZAR_kesek", rough=0.95, bump=0.008):
    m = new_material(name)
    nt = m.node_tree
    maps = damp_earth(m, size=0.9, box=True)
    nt.links.new(surface(nt, maps, tinted(nt, maps["diff"], (0.38, 0.35, 0.325)), rough, 0.12, bump=bump), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def spoil(col, g, ground):
    """What came out of the last grave, as loose as it fell: blocks with the flat cut of the spade still on them, clods,
    crumbs, and what has rolled off, down to the rim and over it."""
    side = side_of(g)
    c = side * (g.wide / 2 + 0.62)

    def top(x, y):
        return float(ground(np.float64(x), np.float64(y)))

    rnd, clay, sliced = random.Random(f"{SEED}-kesek"), clod_material(), clod_material("MEZAR_kesek_kesik", 0.52, 0.006)
    stones = []
    for name, src in [(m.name, m) for m in cap_stones() if len(m.polygons) < 5000]:  # real stones give their shape, under this clay
        co = np.empty(len(src.vertices) * 3, np.float32)
        src.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        for cut in (False, True):  # the same lump, whole and cut flat by the spade
            me = src.copy()
            me.name = f"MEZAR_kesek_{name}_{int(cut)}"
            far = np.linalg.norm(co, axis=1, keepdims=True)
            q = 0.45 * co + 0.55 * co / np.maximum(far, 1e-6) * (np.ptp(co, axis=0) / 2 * 0.75 + 0.25 * far.mean())  # clay, not stone: its corners have gone
            if cut:
                q[:, 2] = np.minimum(q[:, 2], 0.10 + 0.06 * q[:, 0])
                q[:, 1] = np.maximum(q[:, 1], -0.17)
            me.vertices.foreach_set("co", q.ravel())
            me.materials.clear()
            me.materials.append(sliced if cut else clay)
            me.update()
            stones.append(me)
    lumps = []
    for k in range(22):  # spadefuls that held together
        lumps.append((rnd.gauss(-0.05, 0.50), c + rnd.gauss(-0.06 * side, 0.21), rnd.uniform(0.07, 0.15), True))
    for k in range(3200):  # what fell and what rolled: the big ones to the foot
        out = abs(rnd.gauss(0, 0.34))
        lumps.append((rnd.gauss(0, 0.66), c + rnd.choice((-side, side)) * out, min(0.10, rnd.lognormvariate(math.log(0.015 + 0.012 * out), 0.66)), rnd.random() < 0.12))
    made = 0
    for a, b, size, cut in lumps:
        q = g.at + g.u * a + g.v * b
        if float(g.edge(np.float64(q.x), np.float64(q.y))) < 0.03 + size * 0.4:
            continue
        ob = bpy.data.objects.new(f"MEZAR_kesek_{made:03d}", rnd.choice(stones[1::2] if cut else stones[::2]))
        ob.location = (q.x, q.y, top(q.x, q.y) + size * (0.10 if cut else 0.14))
        ob.rotation_euler = (rnd.gauss(0, 0.5), rnd.gauss(0, 0.5), rnd.uniform(0, 6.283)) if cut else [rnd.uniform(0, 6.283) for _ in range(3)]
        ob.scale = [size * rnd.uniform(0.8, 1.25) for _ in range(3)]
        col.objects.link(ob)
        made += 1
    for k in range(70):  # and fell in, along the foot of the wall
        a, b = rnd.uniform(-g.long / 2, g.long / 2), rnd.choice((-1, 1, side)) * (g.wide / 2 - g.slant - abs(rnd.gauss(0, 0.05)))
        size = min(0.06, rnd.lognormvariate(math.log(0.017), 0.55))
        ob = bpy.data.objects.new(f"MEZAR_kesek_dip_{k:02d}", rnd.choice(stones[::2]))
        ob.location = (*(g.at + g.u * a + g.v * b), g.clay(a, b) + size * 0.16)
        ob.rotation_euler, ob.scale = [rnd.uniform(0, 6.283) for _ in range(3)], (size, size, size)
        col.objects.link(ob)
    STONES[:] = stones[::2]
    roots = blend_objects("root_cluster_02") + blend_objects("single_root")
    for k, (a, b, size) in enumerate(((-0.62, c - 0.18 * side, 0.34), (0.30, c - 0.30 * side, 0.26), (0.72, c + 0.05 * side, 0.30), (-0.10, c + 0.10 * side, 0.22))):
        src, q = rnd.choice(roots), g.at + g.u * a + g.v * b
        ob = bpy.data.objects.new(f"MEZAR_kok_{k}", src.data)
        ob.scale = [size / max(src.dimensions)] * 3 if max(src.dimensions) > 0 else (0.2, 0.2, 0.2)
        ob.location, ob.rotation_euler = (q.x, q.y, top(q.x, q.y) - size * 0.10), (rnd.gauss(0, 0.6), rnd.gauss(0, 0.6), rnd.uniform(0, 6.283))
        col.objects.link(ob)
    print("MEZAR yigin", made, "kesek", flush=True)
    return top


STONES = []


def crumbs(col, row, height):
    """What the spade left round every mouth and nobody took away: crumbs and small clods, thickest at the edge."""
    for g in row[:-1]:
        rnd = random.Random(f"{SEED}-kirinti-{g.n}")
        ma, mb, na, nb, _, _ = mouth(g, 400)
        for k in range(150 if g.n > 30 else 46 if g.n < 7 else 18):
            i, off = rnd.randrange(400), 0.012 + abs(rnd.gauss(0, 0.13))
            q = g.at + g.u * (ma[i] + na[i] * off) + g.v * (mb[i] + nb[i] * off)
            size = min(0.075, rnd.lognormvariate(math.log(0.015), 0.70))
            if min(float(o.edge(np.float64(q.x), np.float64(q.y))) for o in row if (o.at - q).length < 2.5) < size * 0.35:
                continue
            ob = bpy.data.objects.new(f"MEZAR_{g.n:02d}_kirinti_{k:02d}", rnd.choice(STONES))
            ob.location, ob.scale = (q.x, q.y, height(q.x, q.y) + size * 0.10), [size * rnd.uniform(0.75, 1.25) for _ in range(3)]
            ob.rotation_euler = [rnd.uniform(0, 6.283) for _ in range(3)]
            col.objects.link(ob)


def burning(col, name, where, size=1.0):
    """A flame: blue at the wick, white in the belly, orange where it ends."""
    m = new_material("MEZAR_alev")
    nt = m.node_tree
    e, ramp = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(attribute(nt, "boy"), ramp.inputs[0])
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.10, 0.12, 0.30, 1)
    el[1].position, el[1].color = 1.0, (1.0, 0.22, 0.03, 1)
    for at, rgb in ((0.18, (1.0, 0.45, 0.12, 1)), (0.45, (1.0, 0.62, 0.26, 1))):
        el.new(at).color = rgb
    nt.links.new(ramp.outputs[0], e.inputs["Color"])
    e.inputs["Strength"].default_value = 16.0
    nt.links.new(e.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    up = np.linspace(0, 1, 18)  # broad over the flat wick, thin from the side, and drawn out to a point
    wide = np.interp(up, (0, 0.06, 0.15, 0.28, 0.45, 0.62, 0.80, 0.93, 1), (0.0, 0.0048, 0.0066, 0.0072, 0.0062, 0.0044, 0.0022, 0.0008, 0.0))
    wide = np.convolve(np.pad(wide, 1, "edge"), (0.25, 0.5, 0.25), "valid")
    co = [(1.15 * w * math.cos(a) + 0.0022 * t ** 2, 0.65 * w * math.sin(a), 0.035 * t) for w, t in zip(wide, up) for a in np.linspace(0, 6.2832, 16, endpoint=False)]
    ob = np_mesh(name, col, co, grid_quads(len(up), 16, wrap=True), [m], point={"boy": np.repeat(up, 16)})
    ob.matrix_world = where @ Matrix.Scale(size, 4)
    ob.visible_shadow = False
    return ob


def sooty_glass():
    """The scanned glass came with a solid skin, and the flame was never seen behind it. Clear, black with soot towards the
    chimney, shining only where it turns away, and glowing a little of what burns inside."""
    m = new_material("fener_cami")
    nt = m.node_tree
    N = lambda kind, **v: [n := nt.nodes.new(kind), [setattr(n, k, x) for k, x in v.items()]][0]
    at, sep, soot = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMapRange")
    noise = N("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 60.0
    nt.links.new(at.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(at.outputs["Object"], sep.inputs[0])
    high = N("ShaderNodeMath", operation="MULTIPLY_ADD")  # the smoke reaches down unevenly
    high.inputs[1].default_value = 0.030
    nt.links.new(noise.outputs[0], high.inputs[0])
    nt.links.new(sep.outputs["Z"], high.inputs[2])
    for k, v in zip((1, 2, 3, 4), (0.112, 0.146, 0.90, 0.12)):
        soot.inputs[k].default_value = v
    nt.links.new(high.outputs[0], soot.inputs[0])
    tint = N("ShaderNodeCombineColor")
    for k, x in enumerate((1.0, 0.93, 0.80)):
        t = N("ShaderNodeMath", operation="MULTIPLY")
        t.inputs[1].default_value = x
        nt.links.new(soot.outputs[0], t.inputs[0])
        nt.links.new(t.outputs[0], tint.inputs[k])
    clear, shine, glow = N("ShaderNodeBsdfTransparent"), N("ShaderNodeBsdfGlossy"), N("ShaderNodeEmission")
    nt.links.new(tint.outputs[0], clear.inputs[0])
    shine.inputs["Roughness"].default_value = 0.12
    glow.inputs["Color"].default_value, glow.inputs["Strength"].default_value = (1.0, 0.42, 0.10, 1), 0.10
    edge, mix, add = N("ShaderNodeFresnel"), N("ShaderNodeMixShader"), N("ShaderNodeAddShader")
    edge.inputs["IOR"].default_value = 1.35
    nt.links.new(edge.outputs[0], mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(shine.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], add.inputs[0])
    nt.links.new(glow.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def sweep(prefixes):
    """What the removed objects of an earlier build leave behind would lend the new ones its old look, and take their names."""
    for data in (bpy.data.meshes, bpy.data.materials, bpy.data.lights):
        for d in [d for d in data if d.name.startswith(prefixes) and not d.users]:
            data.remove(d)


def light_only(lamp, objects, state):
    """What a lamp falls on: INCLUDE, these alone; EXCLUDE, all but these."""
    of = bpy.data.collections.get(lamp.name) or bpy.data.collections.new(lamp.name)
    for o in list(of.objects):
        of.objects.unlink(o)
    for k, o in enumerate(objects):
        of.objects.link(o)
        of.collection_objects[k].light_linking.link_state = state
    lamp.light_linking.receiver_collection = of


def lantern(col, name, place, does):
    """The scanned oil lantern of those who carry the dead, burning. The light it throws comes from the caller and spares the
    lantern, which it would burn out white from a hand's breadth; a faint one of its own shows the sooty glass and the brass."""
    itself = []
    for src in gltf_objects("Lantern_01"):
        glass = "glass" in src.name
        ob = bpy.data.objects.new(f"{name}_fener_" + ("cam" if glass else "govde"), src.data.copy() if glass else src.data)
        if glass:
            ob.data.materials.clear()
            ob.data.materials.append(sooty_glass())
        ob.matrix_world, ob.visible_shadow = place, False  # the lamp sits inside it
        col.objects.link(ob)
        itself.append(tag(ob, does))
    itself.append(burning(col, f"{name}_alev", place @ Matrix.Translation((0, 0, 0.074)), 1.35))
    L = bpy.data.lights.new(f"{name}_fener_cami", "POINT")
    L.energy, L.color, L.shadow_soft_size, L.volume_factor = 0.8, (1.0, 0.58, 0.25), 0.01, 0.0
    ob = bpy.data.objects.new(L.name, L)
    ob.location = place @ Vector((0, 0, 0.10))
    col.objects.link(ob)
    light_only(ob, itself, "INCLUDE")
    return itself


def own_lantern(col, row, top):
    """Seen from the window above only: among the little graves stands the visitor's own lantern, burning,
    while he holds it in his hand. Down there again, nothing stands there (docs/ODALAR.md, D6)."""
    a, b = row[3], row[4]
    at = (a.at + b.at) / 2 + a.u * (a.long / 2 + 0.10)
    stand = Matrix.Translation((at.x, at.y, float(top(at.x, at.y)) + 0.005)) @ Matrix.Rotation(0.5, 4, "Z")
    itself = lantern(col, "PENCERE", stand, "ziyaretçinin elindeki fenerle aynı anda titrer; aşağı inildiğinde yerinde yoktur")
    for name, up, watts, soft, fog in (("PENCERE_isik", 0.125, 14.0, 0.015, 0.0), ("PENCERE_yayilim", 0.62, 420.0, 0.10, 0.0), ("PENCERE_hale", 0.35, 60.0, 0.45, 1.0)):
        L = bpy.data.lights.new(name, "POINT")  # one flame, three lamps, as on the chapel path (left_burning)
        L.energy, L.color, L.shadow_soft_size, L.volume_factor, L.specular_factor = watts, (1.0, 0.62, 0.30), soft, fog, 0.35
        if fog:
            L.diffuse_factor = L.specular_factor = 0.0
        ob = bpy.data.objects.new(name, L)
        ob.location = stand @ Vector((0, 0, up))
        col.objects.link(ob)
        light_only(ob, itself, "EXCLUDE")


def spade_and_lantern(col, g, top):
    """Left in the heap as if she had only gone in for the water; the lantern hangs from its handle."""
    side = side_of(g)
    at = g.at + g.v * side * (g.wide / 2 + 0.38) - g.u * 0.30
    z = top(*at)
    lean = (g.v * -side * 0.33 + g.u * 0.13)  # let go, it has sunk towards the pit
    up = Vector((lean.x, lean.y, 1)).normalized()
    across = (g.u * 0.50 + g.v * -side * 0.87).to_3d()  # turned so that whoever stands at the feet sees its blade and its grip
    across = (across - up * across.dot(up)).normalized()
    rot = Matrix((across, up.cross(across), up)).transposed().to_4x4()
    base = Vector((*at, z)) + up * (0.503 - 0.07)  # the blade is 28 cm: most of it is seen
    for src in gltf_objects("rusted_spade_01"):
        me = src.data.copy()
        for i, m in enumerate(me.materials):
            m = m.copy()
            nt = m.node_tree
            b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            if b.inputs["Base Color"].links:
                nt.links.new(tinted(nt, b.inputs["Base Color"].links[0].from_socket, (0.30, 0.31, 0.32)), b.inputs["Base Color"])
            me.materials[i] = m
        ob = bpy.data.objects.new("MEZAR_kurek", me)
        ob.matrix_world = Matrix.Translation(base) @ rot
        col.objects.link(ob)
        tag(ob, None, "ziyaretçi dönüp tekrar baktığında kürek yerinde değildir")
    hook = base + rot @ Vector((0.060, 0.006, 0.590))  # over one arm of the grip
    turn = [hook + Vector((0, 0, -0.006)) + 0.017 * (math.cos(t) * g.v.to_3d() + math.sin(t) * Vector((0, 0, 1))) for t in np.linspace(-4.4, 1.2, 14)]
    tube_along("MEZAR_fener_teli", col, [hook - Vector((0, 0, 0.075)), hook - Vector((0, 0, 0.045)), *turn], 0.0032, M["iron"])
    hang = Matrix.Translation(hook - Vector((0, 0, 0.352))) @ Matrix.Rotation(math.atan2(g.v.y, g.v.x), 4, "Z")
    itself = lantern(col, "MEZAR", hang, "ağır ağır sallanır; alevi gelene doğru eğilir")
    lamp = bpy.data.objects.get("MEZAR_isik")
    if lamp is None:
        lamp = bpy.data.objects.new("MEZAR_isik", bpy.data.lights.new("MEZAR_isik", "POINT"))
    if lamp.name not in col.objects:
        col.objects.link(lamp)
    L = lamp.data
    L.energy, L.color, L.shadow_soft_size, L.volume_factor = 160.0, (1.0, 0.62, 0.30), 0.02, 0.80
    lamp.location = hang @ Vector((0, 0, 0.10))
    light_only(lamp, itself, "EXCLUDE")
    back = bpy.data.lights.new("MEZAR_40_yansima", "AREA")
    back.shape, back.size, back.size_y, back.energy, back.color = "RECTANGLE", g.long * 0.75, 0.10, 2.4, (1.0, 0.60, 0.32)
    back.volume_factor, back.specular_factor = 0.0, 0.5
    glow = bpy.data.objects.new(back.name, back)
    p = g.at - g.v * side * 0.10  # what the near lip throws back: it dies down the wall, the bottom stays black
    glow.location = (p.x, p.y, g.floor + g.deep - 0.07)
    glow.rotation_euler = ((g.v * side).to_3d() + Vector((0, 0, -0.45))).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(glow)
    bpy.data.objects["MEZAR_fener_teli"].visible_shadow = False
    return lamp


# --- The yard and the wood round it ----------------------------------------------------------------------

def wetter(src):
    """The straw of the wood, forty winters wet: near the graves and the path it must not outshine them."""
    me = bpy.data.meshes.get("arka_" + src.name) or src.copy()
    me.name = "arka_" + src.name
    for k, (name, folder, stem) in enumerate((("arka_ot_basak", "foliage_002", "Foliage002"), ("arka_ot_yaprak", "foliage_006", "Foliage006"))):
        m = bpy.data.materials.get(name)
        if m is None:
            m = card_material(name, folder, stem, (0.30, 0.25, 0.18, 1))
            ramp = next(n for n in m.node_tree.nodes if n.type == "VALTORGB").color_ramp.elements
            ramp[0].color, ramp[-1].color = (0.17, 0.13, 0.09, 1), (0.38, 0.35, 0.29, 1)
        me.materials[k] = m
    return me


def rough_grass(col, row, edge, height):
    """What grows where nobody has cut for forty years, but not where she walks, and not yet on the new earth."""
    lib = bpy.data.collections["ORMAN_kutuphane"]
    if not any(o.get("ince") for o in lib.objects):
        dry_grass_protos()
    mats, straw = ([wetter(o.data) for o in lib.objects if o.get("kuru_ot") == k] for k in ("hasir", "obek"))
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
            bald = max(way * (0.55 if kind == "hasir" else 1), (1 - row[n].age) ** 1.3 * max(0.0, 1.2 - max(e, 0)))  # trampled flat where she walks, buried round the new ones
            salted = 0.62 + 0.55 * float(drift(np.float64(x * 1.3), np.float64(y * 1.3), 19, 2)) + (0.12 if kind == "obek" else 0)  # where forty years of salt went into the earth nothing comes up
            if e < (1.15 if row[n].n == YEARS else max(0.50, salted)) or rnd.random() < bald * 1.1 or rnd.random() > (e - 0.42) / 0.9 or kind == "obek" and rnd.random() > f:
                continue
            me = rnd.choice(mats if kind == "hasir" else straw)
            s = rnd.uniform(0.7, 1.2) * min(1.0, 0.45 + 0.5 * e) if kind == "hasir" else rnd.uniform(0.45, 1.0) * min(1.0, 0.35 + 0.5 * e)
            if kind == "obek" and rnd.random() < 0.05 and e > 0.5:
                me, s = rnd.choice(weeds), rnd.uniform(0.8, 1.5)
            ob = bpy.data.objects.new(f"arka_{kind}_{made:05d}", me)
            ob.location = (x, y, height(x, y) - 0.01)
            ob.rotation_euler = (rnd.gauss(0, 0.06), rnd.gauss(0, 0.06), rnd.uniform(0, 6.283))
            ob.scale = (s, s, s * ((0.75 - 0.50 * way) if kind == "hasir" else 1))
            ob.visible_shadow = kind != "hasir"
            ob.display_type = "BOUNDS"
            col.objects.link(ob)
            made += 1
    return made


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
    count = wood_along([(-30, 24), (36, 24), (36, -20)], "3_ev_cevresi", 75.0)
    print("ORMAN evin arkasi:", count, flush=True)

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
    sweep(("MEZAR_", "PENCERE_", "EV_kesme", "arka_"))
    grass.hide_viewport = True
    row = graves()
    height, edge, ground = lay_ground(col, row)
    soilwall = scan(LIB / "materials/excavated_soil_wall/excavated_soil_wall_disp_4k.png", 2.0)
    clods = scan(LIB / f"materials/{LOOSE}_disp_2k.png", 1.0)
    wood, pool = plank(), water()
    for g in row:
        pit(col, g, ground, soilwall, clods)
        board(col, g, height, wood)
        if g.water is not None:
            a, b = g.long / 2 + g.lip, g.wide / 2 + g.lip
            ob = np_mesh(f"MEZAR_{g.n:02d}_su", col, [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0)], [(0, 1, 2, 3)], [pool],
                         point={"yari_boy": [g.long / 2] * 4, "yari_en": [g.wide / 2] * 4, "kiyi": [g.clear] * 4})
            ob.location, ob.rotation_euler = (*g.at, g.water_z), (0, 0, math.atan2(g.u.y, g.u.x))
            tag(ob, "kara su halka halka titrer; halkalar ziyaretçinin adımlarından bir adım önce başlar")
    bank_light(col, row[0], sum((g.at for g in row[:3]), Vector((0, 0))) / 3)
    for k, power, wide in ((0, 1300.0, 34), (3, 1300.0, 36), (7, 1100.0, 34), (31, 900.0, 34), (34, 800.0, 30)):  # the crowns close and open again over the row
        moon_break(col, f"MEZAR_ay_{k + 1}", (*row[k].at, TOP + 0.2), power, wide, 9.5)
    last = row[-1]
    string(col, row, height)
    spade_and_lantern(col, row[-1], spoil(col, row[-1], ground))
    crumbs(col, row, height)
    own_lantern(col, row, height)
    rubble()
    print("MEZAR ot", rough_grass(grass, row, edge, height), "egrelti", wood_behind(grass, row), flush=True)
    yard_mist(col)
    tag(candle("MEZAR_hucre_mumu", col, 20.86, 0.30, TOP + 1.90, 5.0), "dördüncü hücrenin penceresinde yanar; ziyaretçi son mezarın başına gelince söner")
    seen = last.at - last.v * side_of(last) * 3.1 + last.u * 1.5
    behind = Vector((20.75, 0.15)) + (Vector((20.75, 0.15)) - seen).normalized() * 0.12
    burning(col, "MEZAR_hucre_alevi", Matrix.Translation((behind.x, behind.y, TOP + 2.08)), 1.9)
    for k, (x0, x1, z0, z1) in enumerate(((-0.215, -0.165, -0.26, 0.26), (0.165, 0.215, -0.26, 0.26), (-0.2, 0.2, 0.205, 0.26), (-0.2, 0.2, -0.26, -0.205), (-0.013, 0.013, -0.24, 0.24), (-0.18, 0.18, 0.028, 0.054))):
        box(f"MEZAR_hucre_cercevesi_{k}", col, 20.812 + x0, 20.812 + x1, 0.13, 0.17, TOP + 2.15 + z0, TOP + 2.15 + z1, M["wood"])
    spill = bpy.data.objects.new("MEZAR_hucre_isigi", bpy.data.lights.new("MEZAR_hucre_isigi", "POINT"))  # what comes out on the stones round it
    spill.data.energy, spill.data.color, spill.data.shadow_soft_size, spill.data.volume_factor = 2.2, (1.0, 0.55, 0.24), 0.12, 0.6
    spill.location = (20.812, -0.34, TOP + 2.1)
    col.objects.link(spill)
    stone_corner("KULE_kose_taslari", col, -8.0, 15.0, 15.6, TOP + 3.4)
    stone_corner("EV_kose_taslari", col, 32.0, 0.0, 6.16, TOP + 2.9)
    quoins("EV_kesme_taslar", col, 32.0, 0.0, TOP + 3.3)
    mark = bpy.data.objects.new("MEZAR_40", None)
    mark.location = (*last.at, TOP)
    mark["mezarlar"] = json.dumps([[g.n, round(g.at.x, 2), round(g.at.y, 2), round(g.long, 2), round(g.deep, 2)] for g in row])
    col.objects.link(tag(mark, "kenarından toprak dökülür", "ziyaretçi sonuncunun başına gelip arkasına dönünce geçtiği otuz dokuz mezarın hepsi kapanmıştır"))

    def see(name, eye, to, lens, focus=None, stop=2.0, mist=None, lamp=None):
        view(name, eye, to, lens, lamp and hand_lamp(eye, to, *lamp), focus, stop)
        if mist:
            bpy.data.objects[name]["sis"] = mist
    # from under the bridge between house and tower, out through its posts: the first and smallest lies open at his feet,
    # the row goes off behind it into the fog
    see("KAM_mezar_bas", (-8.40, 13.05, TOP + 1.62), (-6.05, 14.72, TOP + 0.13), 15, mist=[26.0, 38.0, 4.5, 1.0], lamp=(330.0, 1.15, 0.42, 0.42))
    see("KAM_mezar_kose", (32.9, -2.6, TOP + 1.62), (35.8, 3.5, TOP - 0.55), 20, mist=[47.0, 33.0, 4.0, 0.25], lamp=(700.0, 0.9, 0.45, 0.45))
    for name, k in (("KAM_mezar_bas", 2), ("KAM_mezar_kose", 33), ("KAM_mezar_ust", 3)):  # where each view's water takes its mirror picture
        MIRRORS[name] = (*row[k].at, TOP + 0.10)
    side = last.v * side_of(last)
    # at the feet of his own: down its length to the board without a name, and past it back along the thirty-nine
    eye = last.at + last.u * 2.15 - side * 0.16
    see("KAM_mezar_son", (*eye, TOP + 1.62), (*(last.at - last.u * 1.08), TOP - 0.02), 15, 2.6, 5.6, mist=[34.0, 0.0, 4.5, 0.20], lamp=(200.0, 1.30, 0.05, 0.62))
    see("KAM_mezar_dip_fener", (*(last.at - side * 0.05 + last.u * 0.04), TOP + 1.60), (*(last.at + side * 0.0 + last.u * 0.04), last.floor), 49, 3.0, 5.6, mist=[24.0, 24.0, 5.0, 0.5])
    hand = last.at - last.u * 0.24 + side * 0.05  # the lantern let down as far as the edge: lower, it burnt out the walls; the water on the chest holds its flame
    bpy.data.objects["KAM_mezar_dip_fener"]["fener"] = [hand.x, hand.y, last.floor + 1.25, 2.0, 1.0, 0.76, 0.52, 0.0, 0.02]
    if "FENER_ziyaretci" not in bpy.data.objects:  # the road brings the visitor's lantern; without it the light scene needs its own
        lamp = bpy.data.objects.new("FENER_ziyaretci", bpy.data.lights.new("FENER_ziyaretci", "POINT"))
        lamp.data.energy, lamp.data.shadow_soft_size = 30.0, 0.03
        bpy.data.collections["ISIK_KAMERA"].objects.link(lamp)
    see("KAM_mezar_ust", (-7.6, 13.5, F1 + 1.62), (-0.4, 17.3, TOP + 0.1), 22, mist=[17.0, 27.0, 3.5, 1.0])
    bpy.data.objects["KAM_mezar_ust"]["pencere"] = True
    for name, place in MIRRORS.items():
        bpy.data.objects[name]["ayna"] = place
