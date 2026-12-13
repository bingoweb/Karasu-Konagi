"""The old plank floors and the plank ceiling of the sofa and the lohusa room: hand-sawn
boards, each its own piece of the wood scan, gaps that wander, worn edges, cupping, a few
nails, and the damage the years left. Every board is a closed quad box whose top follows the
old floor measured by rays, so the furniture, the stair foot and the blood trail still lie on
it. Nothing here is saved.

The floor scans show five planks across; a board takes one plank's strip of the scan through
its UVs (band), so no plank seam runs on from one board to the next.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.kirik_korkuluk import _outline  # noqa: E402  the worn outline timber() uses
from parca.ortak import material as scans_material, new_object, replaces, scan, seeded  # noqa: E402
from sahne.tarama import source  # noqa: E402

WOOD, DUST, LIME = "grey_wood", "brown_mud_dry", "cracked_wall_plaster_ti2ifacfw"
TILE = 1.6                 # metres the wood scan covers
THICK, STEP = 0.028, 0.09  # board thickness, loop spacing along the grain
NX, NY = 7, 5              # loop across the board's width and its depth


def _fill(rect, walk, dust):
    """The wood scan one plank wide per board, grey-brown and dull, dust heavier near the walls
    and thin along the walking line. rect: (x0, x1, y0, y1) of the room; walk: (axis, where)."""

    def build(make):
        def mix(factor, a, b, blend="MIX"):
            return make("Mix", {"Factor": factor, "A": a, "B": b}, data_type="RGBA", blend_type=blend).outputs["Result"]

        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / TILE, 1 / TILE, 1.0)}).outputs["Vector"]
        folder = source() / "materials" / WOOD
        colour = scan(next(folder.glob("*_diff_*.jpg")))
        rough = scan(next(folder.glob("*_rough_*.jpg")), True)
        bend = scan(next(folder.glob("*_nor_gl_*.jpg")), True)
        dirt = scan(next((source() / "materials" / DUST).glob("*_diff_*.jpg")))

        wood = make("TexImage", {"Vector": place}, image=colour).outputs["Color"]
        wood = make("HueSaturation", {"Saturation": 0.62, "Value": 1.35, "Color": wood}).outputs["Color"]
        wood = mix(1.0, wood, (1.14, 0.98, 0.79, 1.0), "MULTIPLY")
        grain = make("TexImage", {"Vector": place}, image=rough).outputs["Color"]
        dull = make("MapRange", {"Value": grain, "To Min": 0.64, "To Max": 0.96},
                    interpolation_type="SMOOTHSTEP").outputs["Result"]
        normal = make("NormalMap", {"Color": make("TexImage", {"Vector": place}, image=bend).outputs["Color"],
                                    "Strength": 1.1}, uv_map="UVMap").outputs["Normal"]

        # Where the boards are dusty: near the walls, thin where feet fell along the walking line.
        xyz = make("SeparateXYZ", {"Vector": make("TexCoord").outputs["Object"]}).outputs
        near = make("Math", {0: xyz["X"], 1: rect[0]}, operation="SUBTRACT").outputs[0]
        span = make("Math", {0: xyz["X"], 1: rect[1]}, operation="SUBTRACT").outputs[0]
        near = make("Math", {0: near, 1: span}, operation="MINIMUM").outputs[0]
        span = make("Math", {0: xyz["Y"], 1: rect[2]}, operation="SUBTRACT").outputs[0]
        near = make("Math", {0: near, 1: span}, operation="MINIMUM").outputs[0]
        span = make("Math", {0: xyz["Y"], 1: rect[3]}, operation="SUBTRACT").outputs[0]
        near = make("Math", {0: near, 1: span}, operation="MINIMUM").outputs[0]
        edge = make("MapRange", {"Value": near, "From Min": 0.12, "From Max": 1.1, "To Min": 1.0, "To Max": 0.0},
                    interpolation_type="SMOOTHSTEP").outputs["Result"]
        walk_off = make("Math", {0: xyz["X" if walk[0] == "x" else "Y"], 1: walk[1]}, operation="SUBTRACT").outputs[0]
        walk_off = make("Math", {0: walk_off}, operation="ABSOLUTE").outputs[0]
        middle = make("MapRange", {"Value": walk_off, "From Min": 0.3, "From Max": 1.2, "To Min": 0.45, "To Max": 1.0},
                      interpolation_type="SMOOTHSTEP").outputs["Result"]
        mask = make("Math", {0: edge, 1: middle}, operation="MULTIPLY").outputs[0]
        mask = make("Math", {0: mask, 1: dust}, operation="MULTIPLY").outputs[0]
        mud = make("TexImage", {"Vector": make("Mapping", {"Vector": uv, "Scale": (1 / 1.1, 1 / 1.1, 1.0)}).outputs["Vector"]},
                   image=dirt).outputs["Color"]
        mud = make("HueSaturation", {"Saturation": 0.32, "Value": 0.78, "Color": mud}).outputs["Color"]
        colour_out = mix(mask, wood, mud)
        dull = make("Mix", {"Factor": mask, "A": dull, "B": 0.95}, data_type="FLOAT").outputs["Result"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour_out, "Roughness": dull,
                                       "Specular IOR Level": 0.22, "Normal": normal})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return build


def _wood(name, rect, walk, dust):
    return scans_material(name, _fill(rect, walk, dust))


def _lime(name="Parca_Tahta_Kirec"):
    """The lime coat of duvar.py, reused: the same scan at its real size, dull and white."""
    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / 1.2, 1 / 1.2, 1.0)}).outputs["Vector"]
        folder = source() / "materials" / LIME
        colour = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_BaseColor.jpg")))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.4, "Value": 1.12, "Color": colour}).outputs["Color"]
        colour = make("Mix", {"Factor": 1.0, "A": colour, "B": (0.62, 0.60, 0.55, 1.0)}, data_type="RGBA",
                      blend_type="MULTIPLY").outputs["Result"]
        rough = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Roughness.jpg")), True)).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Normal.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.2,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.0}, uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(name, build)


def _nail(name="Parca_Tahta_Civi"):
    """A rusted nail head: dull dark brown, no shine."""
    def build(make):
        bsdf = make("BsdfPrincipled", {"Base Color": (0.085, 0.052, 0.036, 1.0), "Roughness": 0.88,
                                       "Specular IOR Level": 0.15})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material(name, build)


def _old(prefix, rect=None):
    """The old boards of that family whose centre lies in rect (x0, x1, y0, y1)."""
    found = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(prefix):
            continue
        if rect:
            pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
            cx = sum(p.x for p in pts) / 8
            cy = sum(p.y for p in pts) / 8
            if not (rect[0] <= cx <= rect[1] and rect[2] <= cy <= rect[3]):
                continue
        found.append(obj)
    return found


def _surface(objects, rect, step=0.1, up=False, with_cover=False):
    """The old boards' face sampled on a step grid by rays and interpolated. up: the ceiling's
    underside, seen from below. Returns z(x, y); with_cover also where the boards are."""
    verts, polys = [], []
    for obj in objects:
        base = len(verts)
        mw = obj.matrix_world
        verts += [mw @ v.co for v in obj.data.vertices]
        polys += [[base + i for i in p.vertices] for p in obj.data.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    x0, x1, y0, y1 = rect
    nx, ny = int(round((x1 - x0) / step)) + 1, int(round((y1 - y0) / step)) + 1
    zs = np.full((ny, nx), np.nan, np.float64)
    start, way = (50.0, Vector((0, 0, -1))) if not up else (4.0, Vector((0, 0, 1)))
    for j in range(ny):
        y = y0 + (y1 - y0) * j / (ny - 1)
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            hit = tree.ray_cast(Vector((x, y, start)), way, 60.0)
            if hit[0]:
                zs[j, i] = hit[0].z
    cover = ~np.isnan(zs)
    for _ in range(80):   # the openings: carry the nearest measured height in
        missing = np.isnan(zs)
        if not missing.any():
            break
        pad = np.pad(zs, 1, mode="edge")
        around = np.stack([pad[1 + dy:ny + 1 + dy, 1 + dx:nx + 1 + dx]
                           for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))])
        with np.errstate(invalid="ignore"):
            mean = np.nanmean(around, axis=0)
        zs = np.where(missing, mean, zs)
    zs = np.where(np.isnan(zs), np.nanmean(zs), zs)

    def z(x, y):
        fx = min(max((x - x0) / (x1 - x0) * (nx - 1), 0.0), nx - 1.0001)
        fy = min(max((y - y0) / (y1 - y0) * (ny - 1), 0.0), ny - 1.0001)
        i, j = int(fx), int(fy)
        tx, ty = fx - i, fy - j
        top = zs[j, i] * (1 - tx) + zs[j, i + 1] * tx
        low = zs[j + 1, i] * (1 - tx) + zs[j + 1, i + 1] * tx
        return float(top * (1 - ty) + low * ty)

    def covered(x, y):
        """Whether the old boards are there at all (an opening is not theirs to fill)."""
        i = min(max(round((x - x0) / (x1 - x0) * (nx - 1)), 0), nx - 1)
        j = min(max(round((y - y0) / (y1 - y0) * (ny - 1)), 0), ny - 1)
        return bool(cover[j, i])
    return (z, covered) if with_cover else z


def _joists(prefix, axis, lo, hi):
    """The centres of the joists that carry the boards: members running along their own axis."""
    found = []
    for obj in _old(prefix):
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        along = max(p[axis] for p in pts) - min(p[axis] for p in pts)
        across = max(p[1 - axis] for p in pts) - min(p[1 - axis] for p in pts)
        if along > 0.4 and across < 0.3:
            middle = (min(p[1 - axis] for p in pts) + max(p[1 - axis] for p in pts)) / 2
            if lo <= middle <= hi:
                found.append(middle)
    return sorted(found)


def _smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _uv(bm):
    """The UV layer the materials read; bmesh's verify() would name it Float2."""
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def _plank(bm, rng, origin, along, across, width, length, surf, sign, cup, tilt, wear, band,
           mirrors, nails, wander, lift=0.0, hinge=0.0, hang=0.0, torn=0.0):
    """One closed board. origin: its start; along: the grain; across: its width's way; sign: +1
    a floor (its top), -1 a ceiling (its underside); nails: the along-positions of the joists it
    is nailed to. lift/hang: how far one end stands up or sags from its last nail at hinge."""
    uvs = {}
    uv = _uv(bm)
    outline = _outline(width, THICK, NX, NY, wear)
    rings = max(3, round(length / STEP))
    ts = [length * k / rings for k in range(rings + 1)]
    pull = [torn * (0.2 + 0.8 * rng.random()) for _ in range(NX)] if torn else [0.0] * NX
    mirror_u, mirror_v = mirrors
    u_off = rng.uniform(0.0, 4 * TILE)
    v0 = 0.2 * band + 0.006

    def ratio_of(x):
        return min(max(0.5 + x / max(width, 1e-6), 0.0), 1.0)

    def shift_at(t, ratio):
        return wander[0](t) * (1 - ratio) + wander[1](t) * ratio

    def face(t, ratio):
        p = origin + along * t + across * (width * (ratio - 0.5) + shift_at(t, ratio))
        z = surf(p.x, p.y)
        u = 2 * ratio - 1
        z += sign * (cup * (u * u - 1 / 3) + tilt * u)
        if lift:
            z += lift * _smooth((t - hinge) / max(length - hinge, 1e-6))
        if hang:
            z -= hang * _smooth((t - hinge) / max(length - hinge, 1e-6)) ** 1.4
        return z

    def vert(x, y, t):
        ratio = ratio_of(x)
        p = origin + along * t + across * (width * (ratio - 0.5) + shift_at(t, ratio))
        v = bm.verts.new((p.x, p.y, face(t, ratio) + y - sign * THICK / 2))
        grain_u = t + u_off
        across_u = TILE * (v0 + 0.19 * (1 - ratio if mirror_v else ratio))
        uvs[v] = (across_u, -grain_u if mirror_u else grain_u)
        return v

    first_face = len(bm.faces)
    ends = []
    for k, t in enumerate(ts):
        ext = pull if k == len(ts) - 1 and torn else [0.0] * NX
        ends.append([(i, vert(x, y, t + ext[i])) for i, _, x, y in outline])
    for a, b in zip(ends, ends[1:]):
        for k in range(len(a)):
            bm.faces.new((a[k][1], a[(k + 1) % len(a)][1], b[(k + 1) % len(a)][1], b[k][1]))
    for ring, t, way in ((ends[-1], ts[-1], 1), (ends[0], ts[0], -1)):
        grid = {}
        for idx, (i, j, _, _) in enumerate(outline):
            grid[(i, j)] = ring[idx][1]
        for i in range(1, NX - 1):
            for j in range(1, NY - 1):
                x = (i / (NX - 1) - 0.5) * width
                y = (j / (NY - 1) - 0.5) * THICK
                ext = pull[i] if torn and way > 0 else 0.0
                grid[(i, j)] = vert(x, y, t + ext)
        for i in range(NX - 1):
            for j in range(NY - 1):
                quad = [grid[(i, j)], grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]]
                bm.faces.new(quad if way > 0 else list(reversed(quad)))
    bm.faces.ensure_lookup_table()
    for f in bm.faces[first_face:]:
        for loop in f.loops:
            loop[uv].uv = uvs.get(loop.vert, (0.0, 0.0))
    for t in nails:
        ratio = 0.5 + rng.uniform(-0.22, 0.22)
        point = origin + along * t + across * (width * (ratio - 0.5) + shift_at(t, ratio))
        for f in _nail_head(bm, Vector((point.x, point.y, face(t, ratio))), sign, uv):
            f.material_index = 1


def _nail_head(bm, at, sign, uv):
    """An 8 mm head a hair sunken into the board's face, eight sides."""
    ring, under, faces = [], [], []
    for k in range(8):
        a = math.tau * k / 8
        ring.append(bm.verts.new(at + Vector((math.cos(a) * 0.004, math.sin(a) * 0.004, 0))))
        under.append(bm.verts.new(at + Vector((math.cos(a) * 0.004, math.sin(a) * 0.004, -0.0018 * sign))))
    centre = bm.verts.new(at - Vector((0, 0, 0.0005 * sign)))
    back = bm.verts.new(at - Vector((0, 0, 0.0018 * sign)))
    for k in range(8):
        faces.append(bm.faces.new((ring[k], ring[(k + 1) % 8], under[(k + 1) % 8], under[k])))
        tri = (ring[k], centre, ring[(k + 1) % 8]) if sign > 0 else (ring[(k + 1) % 8], centre, ring[k])
        faces.append(bm.faces.new(tri))
        faces.append(bm.faces.new((under[k], under[(k + 1) % 8], back)))
    for f in faces:
        for loop in f.loops:
            loop[uv].uv = (0.0, 0.0)
    return faces


def _rows(rng, lo, hi, wmin=0.14, wmax=0.32, gap=0.0048, wander=0.0013):
    """Board columns across the grain: (left, right, left edge, right edge) with edges that
    wander along the grain, so the gaps run 2 to 9 mm and never in a line."""
    spans, x = [], lo
    while hi - x > wmax * 0.85:
        w = rng.uniform(wmin, min(wmax, hi - x))
        spans.append((x, x + w))
        x += w + gap
    if spans and hi - x < wmin:
        spans[-1] = (spans[-1][0], hi)      # no sliver against the wall
    else:
        spans.append((x, hi))
    edges = []
    for k in range(len(spans) + 1):
        if 0 < k < len(spans):
            phase, speed = rng.uniform(0, math.tau), rng.uniform(0.7, 1.7)
            edges.append(lambda t, phase=phase, speed=speed: wander * math.sin(t * speed + phase))
        else:
            edges.append(lambda t: 0.0)
    return [(spans[k][0], spans[k][1], edges[k], edges[k + 1]) for k in range(len(spans))]


def _pieces(rng, a, b, joists, taken, blocked=()):
    """Cuts one column into 2.2-4.5 m boards, each joint on its own joist; blocked: open
    intervals the boards cannot cross (the ceiling's holes). Returns the pieces and the joists
    the joints stand on."""
    length = b - a
    n = max(1, min(5, round(length / 3.2)))
    while length / n > 4.5:
        n += 1
    while n > 1 and length / n < 2.2:
        n -= 1
    inner = [j for j in joists if a + 2.0 <= j <= b - 2.0]
    joints = []
    for k in range(1, n):
        want = a + length * k / n
        pool = [j for j in inner if j not in joints and j not in taken] or [j for j in inner if j not in joints]
        if not pool:
            break
        joints.append(min(pool, key=lambda j: abs(j - want)))
    bounds = [a] + sorted(joints) + [b]
    out = []
    for k in range(len(bounds) - 1):
        s, e = bounds[k], bounds[k + 1]
        if k:
            s += 0.0015
        if k < len(bounds) - 2:
            e -= 0.0015
        out.append((s, e))
    pieces = []
    for s, e in out:
        seg = s
        for cs, ce in sorted((max(s, bs), min(e, be)) for bs, be in blocked if be > s and bs < e):
            if cs > seg + 0.01:
                pieces.append((seg, cs))
            seg = max(seg, ce)
        if e > seg + 0.01:
            pieces.append((seg, e))
    return [p for p in pieces if p[1] - p[0] > 0.12], joints


Y, X = Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0))


def _extend(joists, lo, hi):
    """The joist lines run on past the last one measured, at their own spacing."""
    if len(joists) < 2:
        return list(joists)
    step = sorted(b - a for a, b in zip(joists, joists[1:]))[len(joists) // 2 - 1]
    out = list(joists)
    while out and out[0] - step > lo:
        out.insert(0, out[0] - step)
    while out and out[-1] + step < hi:
        out.append(out[-1] + step)
    return out


def _dress(rng, pieces, joists):
    """Each board's own cup, tilt, worn edge, place in the scan and two nails."""
    for p in pieces:
        p.update(width=p["right"] - p["left"], cup=rng.uniform(0.001, 0.004),
                 tilt=rng.uniform(-0.0018, 0.0018), wear=rng.uniform(0.004, 0.007),
                 band=rng.randrange(5), mirrors=(rng.random() < 0.5, rng.random() < 0.5),
                 lift=0.0, hang=0.0, torn=0.0, hinge=p["s"], shrink=0.0, hurt=False)
        inside = [j for j in joists if p["s"] + 0.12 < j < p["e"] - 0.12]
        rng.shuffle(inside)
        p["nails"] = sorted(inside[:2])
        p["joints"] = [j for j in joists if abs(j - p["s"]) < 0.01 or abs(j - p["e"]) < 0.01]


def _sheet(rng, prefix, rect, axis, joist_prefix, joist_axis, up=False, fill_all=False, out=None):
    """The old surface, the joists and the boards of a room. axis: 0 rows across X, the grain
    along Y; 1 rows across Y, the grain along X. out: where the new boards run, wider than the
    old boards so they go under the wall plaster. Holes the old boards had stay open."""
    out = out or rect
    objs = _old(prefix, rect)
    if not objs:
        raise RuntimeError(f"no old boards under {prefix} in {rect}")
    surf, covered = _surface(objs, rect, up=up, with_cover=True)
    across_joists = (rect[0], rect[1]) if joist_axis else (rect[2], rect[3])
    joists = _extend(_joists(joist_prefix, joist_axis, *across_joists), *across_joists)
    lo, hi = (out[0], out[1]) if axis == 0 else (out[2], out[3])
    start, end = (out[2], out[3]) if axis == 0 else (out[0], out[1])
    rows = _rows(rng, lo, hi)
    pieces, taken = [], set()
    for k, (left, right, wl, wr) in enumerate(rows):
        spans, open_from = [], None

        def here(at):
            """Whether the old boards are anywhere across this row at that point."""
            return any(covered(*((at, lo_) if axis == 1 else (lo_, at)))
                       for lo_ in (left + 0.02 + (right - left - 0.04) * i / 4 for i in range(5)))
        at = start
        while not fill_all and at <= end:
            if not here(at):
                if open_from is None:
                    open_from = at
            elif open_from is not None:
                spans.append((open_from, at))
                open_from = None
            at += 0.05
        if open_from is not None:
            spans.append((open_from, end))
        found, joints = _pieces(rng, start, end, joists, taken, spans)
        taken = set(joints)
        for s, e in found:
            pieces.append(dict(row=k, left=left, right=right, wl=wl, wr=wr, s=s, e=e))
    _dress(rng, pieces, joists)
    return surf, joists, pieces, objs


def _hide(objects):
    for obj in objects:
        obj.hide_render = True
        obj.hide_viewport = True
    return len(objects)


def _sink(under=2.94):
    """Lowers the ground-floor walls' tops that reach through the boards. A second call
    finds nothing to move."""
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith("GZ-"):
            continue
        into = obj.matrix_world.inverted()
        for v in obj.data.vertices:
            p = obj.matrix_world @ v.co
            if under < p.z < 3.02:
                p.z = under
                v.co = into @ p
        obj.data.update()


def _assemble(collection, name, rng, pieces, surf, sign, along, across, origin_at, materials, extra=None):
    """Builds every board into one closed object; returns it with its faces and open edges."""
    bm = bmesh.new()
    for p in pieces:
        origin = origin_at(p) + along * p["s"]
        _plank(bm, rng, origin, along, across, p["width"] - p["shrink"], p["e"] - p["s"], surf, sign,
               p["cup"], p["tilt"], p["wear"], p["band"], p["mirrors"],
               [j - p["s"] for j in p["nails"]], (p["wl"], p["wr"]),
               lift=p["lift"], hinge=p["hinge"] - p["s"], hang=p["hang"], torn=p["torn"])
    if extra:
        extra(bm)
    ears = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    faces = len(bm.faces)
    obj = new_object(name, bm, collection)
    assert list(obj.data.uv_layers.keys()) == ["UVMap"], obj.data.uv_layers.keys()
    for mat in materials:
        obj.data.materials.append(mat)
    return obj, faces, ears


def _worst(pieces):
    """The largest sway off the old surface a sound board has: cup and tilt."""
    worst = 0.0
    for p in pieces:
        if p["hurt"] or p["lift"] or p["hang"]:
            continue
        u = [k / 8 for k in range(-8, 9)]
        worst = max(worst, max(abs(p["cup"] * (t * t - 1 / 3) + p["tilt"] * t) for t in u))
    return worst


def _report(name, pieces, span, faces, ears, worst):
    widths = [p["width"] - p["shrink"] for p in pieces]
    rows = {}
    for p in pieces:
        rows.setdefault(p["row"], []).append(p)
    joints = cuts = shared = 0
    for k in sorted(rows):
        inner = sorted({round(at, 2) for p in rows[k] for at in (p["s"], p["e"])
                        if span[0] + 0.03 < at < span[1] - 0.03})
        for at in inner:
            on = any(abs(j - at) < 0.03 for p in rows[k] for j in p["joints"])
            joints += on
            cuts += not on
        if k + 1 in rows:
            here = {round(j, 2) for p in rows[k] for j in p["joints"] if j is not None}
            there = {round(j, 2) for p in rows[k + 1] for j in p["joints"] if j is not None}
            shared += len(here & there)
    print(f"{name}: boards {len(pieces)}, width {min(widths) * 100:.0f}-{max(widths) * 100:.0f} cm, "
          f"end joints {joints} (+{cuts} cut at an opening), neighbours sharing a joist {shared}, "
          f"worst height off the old surface {worst * 1000:.1f} mm, open edges {ears}, faces {faces}")


@replaces("tahta")
def sofa_floor(collection, seed=1, name="Sofa_Zemin"):
    """The sofa's floor boards, x 7.75..12.25, y -1.0..8.0; the rest of the house is left alone."""
    rng = seeded(seed)
    rect = (7.75, 12.25, -1.0, 8.0)
    surf, joists, pieces, old = _sheet(rng, "D5_K3_3_Plank", rect, 0, "D5_K3_3_Joist", 0, fill_all=True)
    far = [p for p in pieces if abs((p["left"] + p["right"]) / 2 - 10.0) > 1.0 + p["width"] / 2]
    rng.shuffle(far)
    for k, p in enumerate(far[:4]):                 # four boards standing up or cupped deep
        p["hurt"] = True
        if k % 2:
            p["cup"] = rng.choice((-1, 1)) * rng.uniform(0.008, 0.014)
        else:
            p["lift"] = rng.uniform(0.010, 0.030)
            p["hinge"] = p["s"] + rng.uniform(0.55, 0.8) * (p["e"] - p["s"])
    west = min(pieces, key=lambda p: p["left"])
    west["hurt"], west["torn"] = True, 0.075       # its far end torn short by 0.9 m
    west["e"] = max(west["s"] + 1.6, west["e"] - 0.9)
    west["nails"] = [j for j in west["nails"] if j < west["e"] - 0.2]
    mat = _wood(f"Parca_{name}", rect, ("x", 10.0), 0.55)
    obj, faces, ears = _assemble(collection, name, rng, pieces, surf, +1, Y, X,
                                 lambda p: Vector(((p["left"] + p["right"]) / 2, 0.0, 0.0)), [mat, _nail()])
    _report(name, pieces, (-1.0, 8.0), faces, ears, _worst(pieces))
    print(f"{name}: {_hide(old)} old boards hidden")
    _sink()
    return [obj]


@replaces("tahta")
def lohusa_floor(collection, seed=1, name="Lohusa_Zemin"):
    """The lohusa room's floor, x 13.2..19.8, y -10.8..-6.0, the blood trail and the bed kept
    whole."""
    rng = seeded(seed)
    rect = (13.2, 19.8, -10.8, -6.0)
    surf, joists, pieces, old = _sheet(rng, "Floor_17_D5_K5_4_Board", rect, 1,
                                       "D5_K5_4_Joist", 1, fill_all=True)

    def clear(p):
        middle = (p["left"] + p["right"]) / 2
        bed = 15.9 <= (p["s"] + p["e"]) / 2 <= 17.7 and -9.2 <= middle <= -6.9
        return not bed and not (-8.8 <= middle <= -7.8)

    open_boards = [p for p in pieces if clear(p)]
    rng.shuffle(open_boards)
    for k, p in enumerate(open_boards[:5]):         # five boards cupped or standing apart
        p["hurt"] = True
        if k % 2:
            p["cup"] = rng.choice((-1, 1)) * rng.uniform(0.008, 0.015)
        else:
            p["shrink"] = rng.uniform(0.003, 0.009)
    mat = _wood(f"Parca_{name}", rect, ("y", -8.3), 0.5)
    obj, faces, ears = _assemble(collection, name, rng, pieces, surf, +1, X, Y,
                                 lambda p: Vector((0.0, (p["left"] + p["right"]) / 2, 0.0)), [mat, _nail()])
    _report(name, pieces, (13.2, 19.8), faces, ears, _worst(pieces))
    print(f"{name}: {_hide(old)} old boards hidden")
    _sink()
    return [obj]


def _island(bm, rng, cx, cy, radius, thick, surf, uv, drop=0.0):
    """A torn island of lime plaster: short straight breaks of 2-9 cm with sharp and blunt
    corners, the broken edge showing its thickness. drop: hangs that much lower."""
    top_z = surf(cx, cy) + 0.004 - drop
    angle = rng.uniform(0, math.tau)
    count = rng.randrange(44, 58)
    points = []
    for _ in range(count):
        r = radius * rng.uniform(0.58, 1.0)
        chord = math.tau * radius / count * rng.uniform(0.45, 1.6)   # 2 to 9 cm
        angle += chord / max(r, 0.05)
        points.append((math.cos(angle) * r, math.sin(angle) * r))
    # no straight side: every point sits off the circle, the chords between them break unevenly
    n = len(points)
    first = len(bm.faces)
    top = [bm.verts.new((cx + x, cy + y, top_z + rng.uniform(-0.003, 0.003))) for x, y in points]
    inner = [bm.verts.new((cx + x * 0.965, cy + y * 0.965, top_z - thick * rng.uniform(0.85, 1.0)))
             for x, y in points]
    faces = [bm.faces.new(top)]
    for k in range(n):
        m = (k + 1) % n
        faces.append(bm.faces.new((top[k], top[m], inner[m], inner[k])))
    faces.append(bm.faces.new(list(reversed(inner))))
    flat = faces[:1] + faces[-1:]
    bmesh.ops.triangulate(bm, faces=flat, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.faces.ensure_lookup_table()
    out = []
    for f in bm.faces[first:]:
        f.material_index = 2
        f.smooth = False
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x / 1.2, loop.vert.co.y / 1.2)
        out.append(f)
    return out


def _lath(bm, rng, a, b, wide, thick, surf, drop=0.0, uv=None):
    """One thin sawn lath under the ceiling; drop: how far its b end hangs below."""
    across = (b - a).normalized()
    side = Vector((-across.y, across.x, 0.0)) * (wide / 2)
    frames = []
    count = max(3, int((b - a).length / 0.12))
    for k in range(count + 1):
        t = k / count
        mid = a.lerp(b, t)
        z = surf(mid.x, mid.y) + 0.010 - drop * _smooth((t - 0.55) / 0.45) ** 1.5
        quad = [bm.verts.new(mid + side + Vector((0, 0, z))),
                bm.verts.new(mid - side + Vector((0, 0, z))),
                bm.verts.new(mid - side + Vector((0, 0, z - thick))),
                bm.verts.new(mid + side + Vector((0, 0, z - thick)))]
        frames.append(quad)
    faces = []
    for p, q in zip(frames, frames[1:]):
        for i in range(4):
            faces.append(bm.faces.new((p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i])))
    faces.append(bm.faces.new(list(reversed(frames[0]))))
    faces.append(bm.faces.new(frames[-1]))
    for f in faces:
        f.material_index = 3
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x / TILE, loop.vert.co.y / TILE)
    return faces


@replaces("tahta")
def sofa_ceiling(collection, seed=1, name="Sofa_Tavan"):
    """The sofa's plank ceiling: boards hanging loose, one gone, and the lime coat come down to
    a few torn islands with the laths behind them."""
    rng = seeded(seed)
    rect = (7.75, 12.25, -1.0, 5.4)
    surf, joists, pieces, old = _sheet(rng, "D5_K3_2_Board", rect, 0, "D5_K3_3_Joist", 0, up=True)

    # One board gone over 1.1 m: the piece nearest the opening is cut and its middle dropped.
    longest = max(pieces, key=lambda p: p["e"] - p["s"])
    if longest["e"] - longest["s"] > 2.4:
        middle = (longest["s"] + longest["e"]) / 2
        end = dict(longest, s=middle + 0.55)
        longest["e"] = middle - 0.55
        longest["nails"] = [j for j in longest["nails"] if j < longest["e"] - 0.1]
        end["nails"] = [j for j in end["nails"] if j > end["s"] + 0.1]
        pieces.append(end)
    hanging = [p for p in pieces if p["e"] - p["s"] > 1.2]
    rng.shuffle(hanging)
    for p, drop in zip(hanging[:3], (0.06, 0.12, 0.20)):
        p["hurt"], p["hang"] = True, drop
        p["nails"] = p["nails"][:1]
        p["hinge"] = p["nails"][0] if p["nails"] else p["s"] + 0.4 * (p["e"] - p["s"])
    mat = _wood(f"Parca_{name}", rect, ("x", 10.0), 0.0)   # no dust lies on an underside
    lime = _lime()

    def extra(bm):
        uv = _uv(bm)
        spots = [(9.72, 2.06, 0.34), (10.28, 2.44, 0.27), (10.14, 1.83, 0.22)]
        for cx, cy, r in spots:
            _island(bm, rng, cx, cy, r, rng.uniform(0.012, 0.018), surf, uv)
        # a piece of the second island hangs 1-3 cm lower, a long crack between the two
        _island(bm, rng, 10.28 + 0.27 * 0.95, 2.44 - 0.06, 0.17, 0.016, surf, uv,
                drop=rng.uniform(0.012, 0.030))
        for k in range(8):
            x = 9.42 + 0.035 + k * 0.155
            y0, y1 = (1.62, 2.88) if k % 2 else (1.72, 2.80)
            drop = rng.uniform(0.03, 0.06) if k in (2, 6) else 0.0
            _lath(bm, rng, Vector((x, y0, 0)), Vector((x, y1, 0)), 0.032, 0.018, surf, drop, uv)

    obj, faces, ears = _assemble(collection, name, rng, pieces, surf, -1, Y, X,
                                 lambda p: Vector(((p["left"] + p["right"]) / 2, 0.0, 0.0)), [mat, _nail(), lime, mat], extra)
    _report(name, pieces, (-1.0, 5.4), faces, ears, _worst(pieces))
    coat = _old("D5_K3_1_FracturedCoat")
    laths = [o for o in _old("D5_K3_1_Lath")
             if max((o.matrix_world @ v.co).z for v in o.data.vertices) > 5.0]
    print(f"{name}: {_hide(old + coat + laths)} old boards, the coat and {len(laths)} laths hidden")
    return [obj]
