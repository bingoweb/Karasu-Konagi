"""Rough build of the 2026-12-17 reset, the house: a big, sprawling stone pile grown over three
generations of corpse washers (docs/KONAK.md), hollow, with real door and window holes, floors,
stairs, every room, the tunnels under the terrace, the passages inside the walls, and a rough
stand-in for every story element of docs/ODALAR.md.

Rough on purpose (user, 2026-12-17: every story element at low detail first). Runs after dis.py
in the same namespace (kur.py): it uses box, cyl, obj, sub, hip_roof, gable_roof, ground_height,
M, TOP, CHAPEL, WATER_Z.

Each moving or interactive thing carries the custom property "hareket" (what moves, how) and,
when the visitor sets it off, "tetik"; the site reads them later. Human figures are stand-ins
named KISI_*, replaced later by Claude's builders in blender/sahne/ (figures kept, user 2026-12-17).
"""
import math
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(HERE.parent))
from kaba import fener

T = 0.6     # outer wall
P = 0.18    # partition
G = TOP                     # ground floors
F1, F2, EAVE = TOP + 3.4, TOP + 6.6, TOP + 9.6
CELLAR = -2.4               # cellar and tunnel floors start here

MAIN = (-10.0, 12.0, -2.0, 12.0)
WING = (-18.0, -7.0, -13.0, -2.0)
WF, W1, WEAVE = TOP + 0.7, TOP + 3.9, TOP + 7.0
EAST = (12.0, 32.0, 0.0, 8.0)
EEAVE = TOP + 4.0
TOWER = (-14.0, -8.0, 15.0, 21.0)
TEAVE = TOP + 17.5
WASH = (18.0, 24.0, -14.0, -8.0)


def tag(ob, hareket=None, tetik=None):
    if hareket:
        ob["hareket"] = hareket
    if tetik:
        ob["tetik"] = tetik
    return ob


def empty(name, col, loc, hareket=None, tetik=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.4
    e.location = loc
    col.objects.link(e)
    return tag(e, hareket, tetik)


# --- Walls, floors, stairs, tubes -----------------------------------------------------------

def wall(name, col, axis, fixed, a0, a1, z0, z1, t, holes=(), material=None, inward=1):
    """A straight wall along axis ("x" or "y") from a0 to a1, from fixed to fixed + t*inward, with
    rectangular holes (centre along the wall, width, bottom, top)."""
    material = material or M["stone"]
    f0, f1 = sorted((fixed, fixed + t * inward))
    out = []

    def piece(b0, b1, c0, c1):
        if b1 - b0 < 1e-3 or c1 - c0 < 1e-3:
            return
        if axis == "x":
            out.append(box(f"{name}_{len(out)}", col, b0, b1, f0, f1, c0, c1, material))
        else:
            out.append(box(f"{name}_{len(out)}", col, f0, f1, b0, b1, c0, c1, material))

    cur = a0
    for c, w, hb, ht in sorted(holes):
        piece(cur, c - w / 2, z0, z1)
        piece(c - w / 2, c + w / 2, z0, max(z0, hb))
        piece(c - w / 2, c + w / 2, min(z1, ht), z1)
        cur = c + w / 2
    piece(cur, a1, z0, z1)
    return out


def win(centres, w=0.8, sill=0.9, head=2.2, base=0.0):
    return [(c, w, base + sill, base + head) for c in centres]


def door(c, base, w=1.0, h=2.2):
    return (c, w, base, base + h)


def floor(name, col, x0, x1, y0, y1, z, holes=(), thick=0.2, material=None):
    """A slab with rectangular holes, cut into cells along every hole edge."""
    material = material or M["wood"]
    xs = sorted({x0, x1, *[v for h in holes for v in h[:2]]})
    ys = sorted({y0, y1, *[v for h in holes for v in h[2:]]})
    out = []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            out.append(box(f"{name}_{len(out)}", col, xs[i], xs[i + 1], ys[j], ys[j + 1], z - thick, z, material))
    return out


def stair(name, col, x0, x1, y0, y1, z0, z1, along="+y", material=None):
    material = material or M["wood"]
    n = max(2, round((z1 - z0) / 0.19))
    rise = (z1 - z0) / n
    out = []
    for k in range(n):
        if along == "+y":
            a, b = y0 + k * (y1 - y0) / n, y0 + (k + 1) * (y1 - y0) / n
            out.append(box(f"{name}_{k}", col, x0, x1, a, b, z0 + k * rise, z0 + (k + 1) * rise, material))
        elif along == "-y":
            a, b = y1 - (k + 1) * (y1 - y0) / n, y1 - k * (y1 - y0) / n
            out.append(box(f"{name}_{k}", col, x0, x1, a, b, z0 + k * rise, z0 + (k + 1) * rise, material))
        elif along == "+x":
            a, b = x0 + k * (x1 - x0) / n, x0 + (k + 1) * (x1 - x0) / n
            out.append(box(f"{name}_{k}", col, a, b, y0, y1, z0 + k * rise, z0 + (k + 1) * rise, material))
        else:
            a, b = x1 - (k + 1) * (x1 - x0) / n, x1 - k * (x1 - x0) / n
            out.append(box(f"{name}_{k}", col, a, b, y0, y1, z0 + k * rise, z0 + (k + 1) * rise, material))
    return out


def tube(name, col, pts, width=1.6, height=2.1, material=None):
    """A rough stone tunnel along a polyline of (x, y, floor z): floor, vault and two walls,
    faces looking inward."""
    material = material or M["stone_dark"]
    v, f = [], []
    P_ = [Vector(p) for p in pts]
    for i, p in enumerate(P_):
        a = P_[max(i - 1, 0)]
        b = P_[min(i + 1, len(P_) - 1)]
        d = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
        n = Vector((-d.y, d.x, 0)) * (width / 2)
        up = Vector((0, 0, 1))
        spring = height * 0.62
        for q in (p - n, p + n, p + n + up * spring, p + n * 0.55 + up * (height * 0.92), p - n * 0.55 + up * (height * 0.92), p - n + up * spring):
            v.append(tuple(q))
    k = 6
    for i in range(len(P_) - 1):
        a, b = k * i, k * (i + 1)
        for j in range(k):
            f.append((a + j, b + j, b + (j + 1) % k, a + (j + 1) % k))
    return obj(name, col, v, f, material)


def shell(name, col, x0, x1, y0, y1, z0, z1, t=0.3, holes=None, material=None):
    """Four walls of a box room, holes per side: {"S": [...], "N": [...], "W": [...], "E": [...]}."""
    holes = holes or {}
    wall(f"{name}_g", col, "x", y0, x0, x1, z0, z1, t, holes.get("S", ()), material)
    wall(f"{name}_k", col, "x", y1, x0, x1, z0, z1, t, holes.get("N", ()), material, inward=-1)
    wall(f"{name}_b", col, "y", x0, y0 + t, y1 - t, z0, z1, t, holes.get("W", ()), material)
    wall(f"{name}_d", col, "y", x1, y0 + t, y1 - t, z0, z1, t, holes.get("E", ()), material, inward=-1)


def pyramid(name, col, x0, x1, y0, y1, z, h, over=0.5):
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), ((x0 + x1) / 2, (y0 + y1) / 2, z + h)]
    ob = obj(name, col, v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], M["tile"])
    ob.modifiers.new("kalinlik", "SOLIDIFY").thickness = 0.12
    return ob


# --- People stand-ins -----------------------------------------------------------------------

def _head(name, col, loc, material, r=0.12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r, location=loc)
    h = bpy.context.active_object
    for c in h.users_collection:
        c.objects.unlink(h)
    col.objects.link(h)
    h.name = name
    h.data.materials.append(material)
    return h


def person(name, col, x, y, z, pose="stand", face=0.0, material=None, hareket=None, tetik=None):
    """Rough human: stand, sit (cross-legged on the floor), seat (on a sedir), lie, crawl (joints
    the wrong way), hang (by the feet) or parts (cut apart). face: the way it looks, degrees from +x."""
    material = material or M["figure"]
    a = math.radians(face)
    fx, fy = math.cos(a), math.sin(a)
    parts = []
    if pose == "stand":
        parts.append(cyl(f"{name}_govde", col, x, y, z, 1.45, 0.2, 0.16, material=material))
        hloc = (x, y, z + 1.6)
    elif pose in ("sit", "seat"):
        base = z if pose == "sit" else z + 0.45
        parts.append(cyl(f"{name}_govde", col, x, y, base, 0.85, 0.22, 0.16, material=material))
        if pose == "sit":
            parts.append(cyl(f"{name}_bacak", col, x + fx * 0.15, y + fy * 0.15, z, 0.2, 0.36, 0.3, material=material))
        else:
            k = box(f"{name}_baldir", col, -0.15, 0.15, -0.06, 0.06, 0.0, 0.45, material)
            k.location = (x + fx * 0.45, y + fy * 0.45, z)
            k.rotation_euler.z = a - math.pi / 2
            parts.append(k)
        hloc = (x, y, base + 1.0)
    elif pose == "lie":
        b = cyl(f"{name}_govde", col, 0, 0, 0, 1.5, 0.2, 0.17, material=material)
        b.location = (x, y, z + 0.2)
        b.rotation_euler = (0, math.radians(90), a)
        parts.append(b)
        hloc = (x + fx * 1.62, y + fy * 1.62, z + 0.2)
    elif pose == "hang":
        parts.append(cyl(f"{name}_govde", col, x, y, z - 1.5, 1.5, 0.16, 0.2, material=material))
        cyl(f"{name}_ip", col, x, y, z, 0.6, 0.01, n=4, material=M["wood"])
        hloc = (x, y, z - 1.62)
    elif pose == "parts":
        for k, (dx, dy, h, r) in enumerate(((0, 0, 0.6, 0.2), (0.7, 0.2, 0.7, 0.07), (-0.6, 0.3, 0.75, 0.08),
                                            (0.9, -0.3, 0.8, 0.09), (-0.4, -0.5, 0.65, 0.07))):
            c = cyl(f"{name}_parca{k}", col, 0, 0, 0, h, r, r * 0.8, material=material)
            c.location = (x + dx, y + dy, z + r)
            c.rotation_euler = (0, math.radians(90), a + k * 1.3)
            parts.append(c)
        hloc = (x - 0.9, y + 0.1, z + 0.12)
    else:  # crawl
        b = cyl(f"{name}_govde", col, 0, 0, 0, 1.1, 0.18, 0.15, material=material)
        b.location = (x, y, z + 0.75)
        b.rotation_euler = (0, math.radians(80), a)
        parts.append(b)
        for k, (dx, dy) in enumerate(((0.2, 0.15), (0.2, -0.15), (0.9, 0.15), (0.9, -0.15))):
            px, py = x + fx * dx - fy * dy, y + fy * dx + fx * dy
            parts.append(cyl(f"{name}_uzuv{k}", col, px, py, z, 0.78, 0.05, 0.04, n=6, material=material,
                             tilt=(-fx * 0.25, -fy * 0.25)))
        hloc = (x + fx * 1.2, y + fy * 1.2, z + 0.85)
    parts.append(_head(f"{name}_bas", col, hloc, material))
    for p_ in parts:
        tag(p_, hareket, tetik)
    return parts


def cloth(name, col, pts, material=None, hareket=None, tetik=None):
    ob = obj(name, col, pts, [tuple(range(len(pts)))], material or M["cloth"])
    return tag(ob, hareket, tetik)


def tv_film():
    """The TV screen plays a real public-domain film clip (docs/KAYNAKLAR.md); falls back to plain glow."""
    clip = HERE.parents[1] / "public" / "varlik" / "tv" / "olulerin-gecesi-1968.mp4"
    if not clip.exists():
        return M["glow"]
    mat = bpy.data.materials.get("tv_film") or bpy.data.materials.new("tv_film")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    co = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    com = nt.nodes.new("ShaderNodeCombineXYZ")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(clip), check_existing=True)
    img.source = "MOVIE"
    tex.image = img
    tex.image_user.frame_duration = 3000
    tex.image_user.frame_offset = 1200
    tex.image_user.use_auto_refresh = True
    tex.image_user.use_cyclic = True
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.2
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[0], com.inputs[0])
    nt.links.new(sep.outputs[2], com.inputs[1])
    nt.links.new(com.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


def candle(name, col, x, y, z, energy=4.0, hareket="alev titrer; bazıları kendiliğinden yanar ya da söner"):
    cyl(f"{name}_mum", col, x, y, z, 0.18, 0.025, n=6, material=M["cloth"])
    L = bpy.data.lights.new(name, "POINT")
    L.energy = energy
    L.color = (1.0, 0.55, 0.22)
    L.shadow_soft_size = 0.02
    lo = bpy.data.objects.new(name, L)
    lo.location = (x, y, z + 0.24)
    col.objects.link(lo)
    return tag(lo, hareket)


# --- Shells ---------------------------------------------------------------------------------

def main_house(col):
    w = sub(col, "EV_ana_govde")
    x0, x1, y0, y1 = MAIN
    # ground: kitchen (west), taşlık (middle), ahır over the cellar (east)
    wall("ANA_G_g", w, "x", y0, x0, x1, G, F1, T, holes=[door(-8.5, WF, 1.0, 2.0), *win((-5.0, -3.4), 0.6, 1.1, 2.0, G), door(1.0, G, 1.2, 2.5), *win((7.0, 10.0), 0.6, 1.1, 2.0, G)])
    wall("ANA_G_k", w, "x", y1, x0, x1, G, F1, T, inward=-1, holes=[*win((-7.0, -4.0), 0.6, 1.1, 2.0, G), door(1.0, G), *win((7.0, 10.0), 0.6, 1.1, 2.0, G)])
    wall("ANA_G_b", w, "y", x0, y0 + T, y1 - T, G, F1, T, holes=win((2.0, 6.0, 9.5), 0.6, 1.1, 2.0, G))
    wall("ANA_G_d", w, "y", x1, y0 + T, y1 - T, G, F1, T, inward=-1, holes=[door(6.7, G, 1.0, 2.1), *win((10.0,), 0.6, 1.1, 2.0, G)])
    # first floor: Hatun and lohusa (west), sofa, guest and cradle rooms (east); the bridge door north
    wall("ANA_1_g", w, "x", y0, x0, x1, F1, F2, T, holes=win((-8.0, -4.5, 1.0, 6.0, 9.5), 0.8, 0.8, 2.2, F1))
    wall("ANA_1_k", w, "x", y1, x0, x1, F1, F2, T, inward=-1, holes=[door(-9.0, F1, 1.0, 2.1), *win((-5.0, 1.0, 6.0, 9.5), 0.8, 0.8, 2.2, F1)])
    wall("ANA_1_b", w, "y", x0, y0 + T, y1 - T, F1, F2, T, holes=win((1.5, 9.0), 0.8, 0.8, 2.2, F1))
    wall("ANA_1_d", w, "y", x1, y0 + T, y1 - T, F1, F2, T, inward=-1, holes=win((1.5, 9.0), 0.8, 0.8, 2.2, F1))
    # second floor: mirrors room, sofa, photograph room, house chapel; three doors to the front balcony
    wall("ANA_2_g", w, "x", y0, x0, x1, F2, EAVE, T, holes=[door(-6.0, F2), *win((-3.4, 4.6, 10.6), 0.7, 0.8, 2.1, F2), door(1.0, F2), door(8.0, F2)])
    wall("ANA_2_k", w, "x", y1, x0, x1, F2, EAVE, T, inward=-1, holes=win((-6.0, 1.0, 8.0), 0.7, 0.8, 2.1, F2))
    wall("ANA_2_b", w, "y", x0, y0 + T, y1 - T, F2, EAVE, T, holes=win((5.0,), 0.7, 0.8, 2.1, F2))
    wall("ANA_2_d", w, "y", x1, y0 + T, y1 - T, F2, EAVE, T, inward=-1, holes=win((1.5, 9.0), 0.7, 0.8, 2.1, F2))
    # partitions: x = -2 and x = 4 on every floor; y = 5 (and its hidden twin at 5.6) on the first,
    # y = 5 east on the second
    for lvl, z0, z1 in (("G", G, F1), ("1", F1, F2), ("2", F2, EAVE)):
        dys = (4.0,) if lvl == "G" else (1.5, 8.5)
        wall(f"ARA_{lvl}_bati", w, "y", -2.0, y0 + T, y1 - T, z0, z1, P, holes=[door(d, z0, 1.0, 2.1) for d in dys])
        wall(f"ARA_{lvl}_dogu", w, "y", 4.0, y0 + T, y1 - T, z0, z1, P, holes=[door(d, z0, 1.0, 2.1) for d in dys])
    wall("ARA_1_hatun", w, "x", 5.0, x0 + T, -2.0, F1, F2, P, holes=[door(-8.6, F1, 0.8, 1.9)])  # behind the wardrobe
    wall("ARA_1_lohusa", w, "x", 5.6, x0 + T, -2.0, F1, F2, P, holes=[door(-3.2, F1, 0.7, 1.9)])  # behind the panel
    wall("ARA_1_dogu", w, "x", 5.0, 4.18, x1 - T, F1, F2, P)
    wall("ARA_G_yikanma", w, "x", 8.0, x0 + T, -2.0, G, F1, P, holes=[door(-4.0, G, 0.9, 2.1)])  # kitchen | bathing place
    wall("ARA_2_dogu", w, "x", 5.0, 4.18, x1 - T, F2, EAVE, P)
    # floors and stairs: taşlık to first, first to second, second to the attic, ahır to the cellar
    floor("ANA_G_zemin", w, x0 + T, x1 - T, y0 + T, y1 - T, G + 0.02, holes=[(10.6, 11.6, 7.4, 11.4)], material=M["stone_dark"])
    floor("ANA_1_doseme", w, x0 + T, x1 - T, y0 + T, y1 - T, F1, holes=[(2.6, 3.8, 1.0, 7.6), (-2.9, -2.2, 10.7, 11.4)])
    floor("ANA_2_doseme", w, x0 + T, x1 - T, y0 + T, y1 - T, F2, holes=[(-1.6, -0.4, 1.0, 7.6), (-2.9, -2.2, 10.7, 11.4)])
    floor("ANA_tavan", w, x0 + T, x1 - T, y0 + T, y1 - T, EAVE, holes=[(1.0, 1.8, 8.6, 11.4), (-2.9, -2.2, 10.7, 11.4)])
    stair("MERDIVEN_G1", w, 2.6, 3.8, 1.0, 7.6, G, F1)
    stair("MERDIVEN_12", w, -1.6, -0.4, 1.0, 7.6, F1, F2)
    stair("MERDIVEN_2C", w, 1.0, 1.8, 8.6, 11.4, F2, EAVE)
    stair("MERDIVEN_mahzen", w, 10.6, 11.6, 7.4, 11.4, CELLAR, G, material=M["stone"])
    # the dumbwaiter shaft from the kitchen to the attic: a hidden way up
    for k, (a, b, c, d) in enumerate(((-2.95, -2.9, 10.7, 11.4), (-2.2, -2.15, 10.7, 11.4), (-2.95, -2.15, 10.65, 10.7))):
        tag(box(f"YUK_KUYUSU_{k}", w, a, b, c, d, G + 0.9, EAVE, M["wood"]),
            "ipi kendi kendine kayar; kova bir kattan ötekine iner", "içine sığılır: mutfaktan tavan arasına gizli yol")
    # roof, chimneys, front balcony on the second floor with its own lean-to
    hip_roof("ANA_cati", col, x0, x1, y0, y1, EAVE, pitch=30, over=0.7)
    for k, (cx, cy, h) in enumerate(((-8.0, 9.0, 4.2), (-3.5, 1.0, 3.9), (6.5, 10.5, 4.0), (10.5, 1.0, 3.6))):
        box(f"ANA_baca_{k}", w, cx - 0.45, cx + 0.45, cy - 0.45, cy + 0.45, EAVE - 0.5, EAVE + h, M["stone"])
    by0 = y0 - 2.2
    box("BALKON_doseme", w, x0, x1, by0, y0, F2 - 0.2, F2, M["wood"])
    for k in range(9):
        x = x0 + 0.1 + k * (x1 - x0 - 0.3) / 8
        box(f"BALKON_direk_{k}", w, x, x + 0.18, by0, by0 + 0.18, F2, EAVE - 0.2, M["wood"])
        box(f"BALKON_payanda_{k}", w, x, x + 0.16, y0 - 0.4, y0, F2 - 1.4, F2 - 0.2, M["wood"])
    box("BALKON_korkuluk", w, x0, x1, by0, by0 + 0.08, F2 + 0.95, F2 + 1.05, M["wood"])
    for k in range(44):
        if k in (6, 7, 19, 31, 32, 33):  # missing balusters
            continue
        x = x0 + 0.25 + k * 0.5
        box(f"BALKON_cubuk_{k}", w, x, x + 0.05, by0, by0 + 0.05, F2, F2 + 0.95, M["wood"])
    shed = obj("BALKON_cati", col, [(x0 - 0.3, by0 - 0.4, EAVE - 0.35), (x1 + 0.3, by0 - 0.4, EAVE - 0.35),
                                     (x1 + 0.3, y0, EAVE + 0.35), (x0 - 0.3, y0, EAVE + 0.35)], [(0, 1, 2, 3)], M["tile"])
    shed.modifiers.new("kalinlik", "SOLIDIFY").thickness = 0.1
    sh = box("ANA_kepenk_sarkik", w, 6.4, 6.8, y0 - 0.12, y0 - 0.08, F1 + 0.5, F1 + 1.9, M["wood"])
    sh.rotation_euler.y = math.radians(14)
    tag(sh, "tek menteşeden sarkan kepenk rüzgârla vurur")
    # stone walk from the garden walk to the front door
    obj("YOL_kapiya_son", w, [(0.2, -5.2, G + 0.02), (1.8, -5.2, G + 0.02), (1.8, y0, G + 0.02), (0.2, y0, G + 0.02)], [(0, 1, 2, 3)], M["road"])


def wing(col):
    w = sub(col, "EV_bati_kanat")
    x0, x1, y0, y1 = WING
    wall("KANAT_g", w, "x", y0, x0, x1, G, WEAVE, T, holes=[*win((-15.5, -12.5, -9.5), 0.9, WF - G + 0.9, WF - G + 2.3, G),
                                                          *win((-15.5, -12.5, -9.5), 0.8, 0.9, 2.1, W1)])
    wall("KANAT_k", w, "x", y1, x0, -10.0, G, WEAVE, T, inward=-1, holes=win((-15.0,), 0.8, 0.9, 2.1, W1))
    wall("KANAT_b", w, "y", x0, y0 + T, y1 - T, G, WEAVE, T, holes=[*win((-10.0, -5.0), 0.8, 1.6, 2.9, G), *win((-8.0,), 0.8, 0.9, 2.1, W1)])
    wall("KANAT_d", w, "y", x1, y0 + T, -2.0 - T, G, WEAVE, T, inward=-1, holes=[door(-8.5, WF, 1.1, 2.2), *win((-11.5, -5.0), 0.8, 0.9, 2.1, W1)])
    floor("KANAT_doseme", w, x0 + T, x1 - T, y0 + T, y1 - T, WF)
    floor("KANAT_1_doseme", w, x0 + T, x1 - T, y0 + T, y1 - T, W1, holes=[(-17.4, -16.4, -12.2, -5.0)])
    floor("KANAT_tavan", w, x0 + T, x1 - T, y0 + T, y1 - T, WEAVE)
    stair("MERDIVEN_kanat", w, -17.4, -16.4, -12.2, -5.0, WF, W1)
    gable_roof("KANAT_cati", col, x0, x1, y0, y1, WEAVE, axis="y", pitch=38, over=0.6, wall=w)
    # the long porch on the wing's east side, its steps, posts, railing and lean-to roof
    px0, px1, py0, py1 = -7.0, -1.0, -13.0, -4.0
    box("SUNDURMA_doseme", w, px0, px1, py0, py1, G + 0.55, WF, M["wood"])
    for s in range(3):
        box(f"SUNDURMA_basamak_{s}", w, -4.0, -1.0, py0 - 1.2 + s * 0.4, py0, G + s * 0.23, G + 0.23 + s * 0.23, M["stone"])
    for k, (x, y) in enumerate(((px1 - 0.15, py0 + 0.15), (px1 - 0.15, -8.5), (px1 - 0.15, py1 - 0.2), (px0 + 0.15, py0 + 0.15))):
        box(f"SUNDURMA_direk_{k}", w, x - 0.09, x + 0.09, y - 0.09, y + 0.09, WF, G + 3.3, M["wood"])
    box("SUNDURMA_korkuluk", w, px1 - 0.2, px1 - 0.1, py0 + 0.1, py1, WF + 0.85, WF + 0.95, M["wood"])
    box("SUNDURMA_korkuluk_on", w, px0, -4.0, py0 + 0.02, py0 + 0.12, WF + 0.85, WF + 0.95, M["wood"])
    shed = obj("SUNDURMA_cati", col, [(px0, py0 - 0.6, G + 3.2), (px1 + 0.6, py0 - 0.6, G + 3.2),
                                      (px1 + 0.6, py1, G + 3.6), (px0, py1, G + 3.6)], [(0, 1, 2, 3)], M["tile"])
    shed.modifiers.new("kalinlik", "SOLIDIFY").thickness = 0.1


def east_wing(col):
    """The dead rooms: eight cells off a corridor where the winter dead waited for the thaw."""
    w = sub(col, "EV_olu_odalari")
    x0, x1, y0, y1 = EAST
    cells = [x0 + 0.5 + k * (x1 - x0 - 1.0) / 8 for k in range(9)]
    mids = [(a + b) / 2 for a, b in zip(cells, cells[1:])]
    wall("OLU_g", w, "x", y0, x0, x1, G, EEAVE, 0.5, holes=win(mids, 0.4, 1.9, 2.4, G))
    wall("OLU_k", w, "x", y1, x0, x1, G, EEAVE, 0.5, inward=-1, holes=win((16.0, 24.0, 30.0), 0.5, 1.6, 2.3, G))
    wall("OLU_d", w, "y", x1, y0 + 0.5, y1 - 0.5, G, EEAVE, 0.5, inward=-1, holes=[door(6.7, G, 1.0, 2.0)])
    wall("OLU_koridor", w, "x", 6.0, x0, x1 - 0.5, G, G + 3.0, P, holes=[door(m, G, 0.8, 1.9) for m in mids])
    for k, x in enumerate(cells[1:-1]):
        wall(f"OLU_hucre_{k}", w, "y", x, y0 + 0.5, 6.0, G, G + 3.0, P)
    floor("OLU_zemin", w, x0, x1 - 0.5, y0 + 0.5, y1 - 0.5, G + 0.02, material=M["stone_dark"])
    floor("OLU_tavan", w, x0, x1 - 0.5, y0 + 0.5, y1 - 0.5, G + 3.2, holes=[(mids[-1] - 0.4, mids[-1] + 0.4, 2.0, 2.8)])
    tag(empty("OLU_cati_boslugu", w, (22.0, 4.0, G + 3.6)), "tavanla çatı arasındaki sürünme boşluğu; hücrelerin üstünden geçer, aralıklardan aşağısı görülür",
        "son hücrenin tavanındaki kapaktan girilir")
    gable_roof("OLU_cati", col, x0, x1, y0, y1, EEAVE, axis="x", pitch=32, over=0.5, wall=w)
    return mids


def tower(col):
    """The old dovecote tower, entered only by the covered bridge from the lohusa room."""
    w = sub(col, "EV_kule")
    x0, x1, y0, y1 = TOWER
    levels = [G, F1, F1 + 3.4, F1 + 6.8, F1 + 10.2]
    shell("KULE_G", w, x0, x1, y0, y1, G, F1, 0.6, {"N": [door(-11.0, G, 1.0, 2.0)]})
    shell("KULE_1", w, x0, x1, y0, y1, F1, levels[2], 0.6, {"S": [door(-9.0, F1, 1.0, 2.1)], "W": win((18.0,), 0.3, 0.9, 2.2, F1)})
    shell("KULE_2", w, x0, x1, y0, y1, levels[2], levels[3], 0.6, {"W": win((18.0,), 0.3, 0.9, 2.4, levels[2]), "S": win((-11.0,), 0.3, 0.9, 2.4, levels[2])})
    shell("KULE_3", w, x0, x1, y0, y1, levels[3], levels[4], 0.6, {"E": win((18.0,), 0.3, 0.9, 2.4, levels[3])})
    shell("KULE_4", w, x0, x1, y0, y1, levels[4], TEAVE, 0.6, {k: win(((x0 + x1) / 2 if k in "SN" else (y0 + y1) / 2,), 1.2, 0.6, 2.4, levels[4]) for k in "SNWE"})
    for i, z in enumerate(levels[1:]):
        hole = (x0 + 0.6, x0 + 1.6, y0 + 0.8, y1 - 0.8) if i % 2 == 0 else (x1 - 1.6, x1 - 0.6, y0 + 0.8, y1 - 0.8)
        floor(f"KULE_kat_{i + 1}", w, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, z, holes=[hole])
        stair(f"MERDIVEN_kule_{i + 1}", w, hole[0], hole[1], hole[2], hole[3], levels[i], z, along="+y" if i % 2 == 0 else "-y")
    floor("KULE_zemin", w, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, G + 0.02, material=M["stone_dark"])
    pyramid("KULE_cati", col, x0, x1, y0, y1, TEAVE, 5.0, over=0.7)
    # the covered bridge from the main house's first floor
    bx0, bx1, by0, by1 = -10.0, -8.0, MAIN[3], y0
    box("KOPRU_doseme", w, bx0, bx1, by0, by1, F1 - 0.2, F1, M["wood"])
    for s, x in (("b", bx0), ("d", bx1 - 0.1)):
        wall(f"KOPRU_{s}", w, "y", x, by0, by1, F1, F1 + 2.3, 0.1, holes=win(((by0 + by1) / 2,), 0.9, 0.9, 1.6, F1), material=M["wood"])
    shed = obj("KOPRU_cati", col, [(bx0 - 0.3, by0, F1 + 2.5), (bx1 + 0.3, by0, F1 + 2.5), (bx1 + 0.3, by1, F1 + 2.5), (bx0 - 0.3, by1, F1 + 2.5)],
               [(0, 1, 2, 3)], M["tile"])
    shed.modifiers.new("kalinlik", "SOLIDIFY").thickness = 0.1
    for k in range(3):
        box(f"KOPRU_payanda_{k}", w, bx0 + 0.8, bx0 + 1.1, by0 + 0.5 + k * 1.0, by0 + 0.8 + k * 1.0, G, F1 - 0.2, M["wood"])
    return levels


def washing_house(col):
    w = sub(col, "EV_yikama")
    x0, x1, y0, y1 = WASH
    top = TOP + 3.2
    shell("YIKAMA", w, x0, x1, y0, y1, G, top, 0.5, {"W": [door(-11.0, G, 1.0, 2.0)], "S": win((21.0,), 0.5, 1.4, 1.9, G)})
    floor("YIKAMA_zemin", w, x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, G + 0.02, holes=[(20.6, 21.4, -11.4, -10.6)], material=M["stone_dark"])
    floor("YIKAMA_tavan", w, x0 + 0.5, x1 - 0.5, y0 + 0.5, y1 - 0.5, top)
    gable_roof("YIKAMA_cati", col, x0, x1, y0, y1, top, axis="x", pitch=30, wall=w)
    box("YIKAMA_baca", w, x1 - 1.2, x1 - 0.6, y1 - 1.4, y1 - 0.8, top + 0.4, top + 2.6, M["stone"])
    wax = max(blend_objects("candle_scan"), key=lambda o: o.data["boy"]).data  # the longest of the real ones, burnt down on the sill
    fener.candle(w, "YIKAMA_pencere", (20.93, y0 + 0.16, G + 1.4), wax, "yoldan görünen tek ışık; kırk yıldır söndürülmedi, eğilir, sönecek gibi olur, doğrulur; yalnız cenazeye sahip çıkılınca söner")
    tag(box("YIKAMA_izgara", w, 20.6, 21.4, -11.4, -10.6, G - 0.02, G, M["iron"]), "altından su sesi, kimi zaman bir nefes", "kaldırılır: su yoluna iner")
    shell("YIKAMA_kuyu", w, 20.5, 21.5, -11.5, -10.5, -3.0, G - 0.2, 0.1, {"S": [door(21.0, -3.0, 0.8, 2.0)]})


# --- Underground ----------------------------------------------------------------------------

def underground(col):
    u = sub(col, "YERALTI")
    x0, x1, y0, y1 = 4.0, MAIN[1], MAIN[2], MAIN[3]
    shell("MAHZEN", u, x0, x1, y0, y1, CELLAR - 0.2, G - 0.2, 0.6,
          {"E": [door(3.0, CELLAR, 1.6, CELLAR + 2.1 - CELLAR)], "N": [door(8.0, CELLAR, 1.6, 2.1)], "W": [door(5.0, CELLAR, 1.0, 1.1)]})
    floor("MAHZEN_zemin", u, x0 + 0.6, x1 - 0.6, y0 + 0.6, y1 - 0.6, CELLAR, material=M["stone_dark"])
    # T1: from the cellar east under the dead rooms, then south to the washing house's drain
    tube("DEHLIZ_yikamaya", u, [(x1 - 0.3, 3.0, CELLAR), (21.0, 3.0, -2.6), (21.0, -10.3, -3.0)])
    # T2: the water road, where seventy years of washing water ran down to the lake
    pts = [(21.0, -11.6, -3.0)]
    for x, y in ((21.0, -26.0), (8.0, -42.0), (-20.0, -60.0), (-48.0, -78.0), (-70.0, -104.0), (-82.0, -118.5), (-87.0, -125.0)):  # its own way to the shore, clear of the old road
        z = min(ground_height(x, y) - 3.2, pts[-1][2] - 0.05)
        pts.append((x, y, z))
    pts[-1] = (pts[-1][0], pts[-1][1], WATER_Z + 0.2)
    tube("DEHLIZ_su_yolu", u, pts)
    ex, ey, ez = pts[-1]
    box("SU_YOLU_agzi", u, ex - 1.6, ex + 1.6, ey - 0.6, ey + 0.6, ez - 0.3, ez + 3.0, M["stone"])
    tag(empty("SU_YOLU_ucu", u, (ex, ey, ez + 1.0)), "kara su ağzından ince ince akar; içeriden lamba ışığı gibi bir parıltı", "kıyıdan girilebilir")
    # T3: to the ossuary under the chapel
    cx, cy = CHAPEL
    cz = ground_height(cx, cy)
    crypt_z = cz - 3.8
    under = lambda x, y, z: (x, y, min(z, ground_height(x, y) - 3.0))  # its vault stood out of the bank behind the terrace
    t3 = [(8.0, y1 - 0.3, CELLAR), (8.0, 16.0, -3.0), under(8.0, 30.0, -3.0), under(40.0, 44.0, crypt_z + 0.3), (cx - 6.0, cy - 2.0, crypt_z)]
    tube("DEHLIZ_kemiklige", u, t3)
    shell("KEMIKLIK", u, cx - 6.0, cx + 6.0, cy - 5.0, cy + 4.0, crypt_z, cz - 0.4, 0.5, {"W": [door(cy - 2.0, crypt_z, 1.6, 2.1)]})
    floor("KEMIKLIK_zemin", u, cx - 5.5, cx + 5.5, cy - 4.5, cy + 3.5, crypt_z, material=M["stone_dark"])
    floor("KEMIKLIK_tavan", u, cx - 5.5, cx + 5.5, cy - 4.5, cy + 3.5, cz - 0.4, holes=[(cx + 3.5, cx + 5.0, cy + 1.0, cy + 3.0)], material=M["stone"])
    stair("MERDIVEN_kemiklik", u, cx + 3.5, cx + 5.0, cy + 1.0, cy + 3.0, crypt_z, cz - 0.2, along="+y", material=M["stone"])
    # T4: the crawl from under the başoda kürsü, below the kitchen, to the cellar's west wall
    tube("DEHLIZ_surunme", u, [(-12.5, -7.5, -1.0), (-12.5, 5.0, -1.4), (x0 + 0.3, 5.0, CELLAR + 0.4)], width=0.9, height=1.0)
    return crypt_z


# --- Rooms and their story ------------------------------------------------------------------

def rooms(col, mids, levels, crypt_z):
    r = sub(col, "ODALAR")
    S = M["stone"]

    # Z1 taşlık (x -2..4)
    z1 = sub(r, "Z1_taslik")
    box("Z1_askilik", z1, -1.8, -1.7, 0.2, 1.6, G + 1.6, G + 1.7, M["wood"])
    cloth("Z1_islak_mont", z1, [(-1.75, 0.5, G + 1.65), (-1.75, 1.1, G + 1.65), (-1.7, 1.15, G + 0.75), (-1.7, 0.45, G + 0.75)], M["figure"],
          "damlar; altındaki su birikintisi büyür", "cebinde 1986 yetimhane teslim belgesi")
    tag(box("Z1_ayna_ortu", z1, -1.82, -1.78, 2.6, 3.4, G + 1.2, G + 2.3, M["hole"]), "örtü yavaşça kayıp düşer; aynada oda var, ziyaretçi yok", "yaklaşınca")
    tag(box("Z1_saat", z1, 0.0, 0.5, 11.2, 11.4, G + 1.4, G + 2.7, M["wood"]), "tıklar; ziyaretçi girince durur")
    tag(box("CRIT_Z1_beden_izi", z1, 2.0, 3.6, -1.4, -1.35, G + 0.3, G + 2.0, M["road"]), "fener gelince göğsü bir kez kalkar", "blender/sahne/beden_izi.py")

    # Z2 kitchen (x -10..-2): hearth and kazan, helva, the table laid for forty, the soul's bowl
    z2 = sub(r, "Z2_mutfak")
    box("Z2_ocak", z2, -9.4, -8.2, 4.0, 6.6, G, G + 0.9, S)
    box("Z2_ocak_davlumbaz", z2, -9.4, -8.5, 3.8, 6.8, G + 2.0, F1 - 0.2, S)
    tag(cyl("Z2_kazan", z2, -8.8, 5.6, G + 0.9, 0.5, 0.35, 0.4, n=12, material=M["iron"]), "hafifçe kaynar, buharı tüter")
    tag(cyl("Z2_helva_tava", z2, -8.8, 4.6, G + 0.9, 0.08, 0.22, n=12, material=M["iron"]), "tahta kaşık kendi kendine karıştırır")
    box("Z2_sofra", z2, -6.6, -4.8, -0.9, 7.2, G + 0.72, G + 0.78, M["wood"])
    for s, x in (("b", -7.2), ("d", -4.5)):
        box(f"Z2_peyke_{s}", z2, x, x + 0.3, -0.9, 7.2, G + 0.42, G + 0.48, M["wood"])
    for k in range(40):
        y = -0.7 + (k // 2) * 0.39
        tag(cyl(f"Z2_tabak_{k}", z2, -6.35 if k % 2 == 0 else -5.05, y, G + 0.78, 0.02, 0.12, n=10, material=M["cloth"]),
            "az önce yenmiş, artıkları ılık; dokununca bütün tabaklar aynı anda ziyaretçiye döner")
    for k in range(6):
        tag(cyl(f"Z2_cay_bardagi_{k}", z2, -5.7 + (k % 2) * 0.25, 1.0 + k * 0.9, G + 0.78, 0.1, 0.03, 0.035, n=8, material=M["glow"]),
            "buğusu tüter; yarısı içilmiş")
    tag(cyl("Z2_kulluk", z2, -5.4, 3.5, G + 0.78, 0.03, 0.07, n=10, material=M["iron"]), "kenarındaki sigara hâlâ yanar, dumanı yükselir")
    tag(box("Z2_radyo", z2, -9.35, -9.1, 1.0, 1.5, G + 1.1, G + 1.4, M["wood"]), "kısık sesle bir türkü çalar; ziyaretçi yaklaşınca istasyon kendi kendine kayar")

    # the bathing place north of the kitchen: someone has just washed here
    yb = sub(r, "Z2_yikanma_yeri")
    tag(box("YB_kurna", yb, -9.3, -8.5, 10.4, 11.2, G, G + 0.6, S), "kurnaya su damlar", "suyu sıcak; içinde saçlar yüzer")
    obj("YB_islak_tas", yb, [(-9.3, 8.3, G + 0.03), (-2.4, 8.3, G + 0.03), (-2.4, 11.3, G + 0.03), (-9.3, 11.3, G + 0.03)], [(0, 1, 2, 3)], M["water"])
    cloth("YB_havlu", yb, [(-3.0, 11.33, G + 1.7), (-2.4, 11.33, G + 1.7), (-2.4, 11.35, G + 1.0), (-3.0, 11.35, G + 1.0)], hareket="ıslak; askıda sallanır")
    tag(box("YB_bugulu_ayna", yb, -6.0, -5.2, 11.33, 11.37, G + 1.3, G + 2.1, M["cloth"]), "buğulu; içeriden bir parmak ziyaretçinin adını yazar")
    tag(empty("YB_bugu", yb, (-6.0, 9.8, G + 1.5)), "havada buğu asılı; kapı açılınca dışarı süzülür")
    tag(cyl("Z2_ruhun_tasi", z2, -5.0, -1.3, G + 1.1, 0.07, 0.12, 0.15, n=12, material=M["iron"]), "görünmez biri içiyormuş gibi halkalar düşer, su azalır")
    for k in range(5):
        tag(cyl(f"Z2_et_cengeli_{k}", z2, -7.8 + k * 0.5, 6.4, F1 - 0.8, 0.6, 0.01, n=4, material=M["iron"]), "birbirine sürtünerek sallanır")

    # Z3 ahır (x 4..12) and the cellar under it: salt vats where the winter dead were kept
    z3 = sub(r, "Z3_ahir_mahzen")
    for k in range(5):
        tag(cyl(f"Z3_cuval_{k}", z3, 5.0 + k * 0.7, 11.0, F1 - 1.5, 1.1, 0.25, 0.2, n=8, material=M["cloth"]),
            "nefes alır gibi şişip iner", "ipi çözülünce kara toprak ve tırnak dökülür")
    box("Z3_tuz_cizgisi", z3, 4.2, 11.4, 4.0, 4.1, G + 0.02, G + 0.03, M["cloth"])
    box("Z3_yemlik", z3, 6.0, 11.4, -1.4, -0.7, G, G + 0.6, M["wood"])
    tag(box("Z3_zincir", z3, 11.3, 11.36, 2.0, 2.05, G + 0.6, G + 1.4, M["iron"]), "kendi kendine gerilir")
    person("CANLI_sami_ahir", z3, 8.0, 1.5, G, pose="crawl", face=200,
           hareket="diri: Sami; lamba gelince doğrulur, ziyaretçinin yanından geçip mahzene dalar; sesini taklit eder")
    for k in range(6):
        tag(cyl(f"MAHZEN_tuz_kupu_{k}", z3, 5.2 + (k % 3) * 2.2, 0.0 + (k // 3) * 3.0, CELLAR, 1.3, 0.55, 0.45, n=12, material=M["stone"]),
            "tuzun yüzeyi içeriden kabarır", "kapağı açılınca tuzun içinde parçalanmış bir beden")
    person("KISI_MAHZEN_parcalar", z3, 7.5, 7.0, CELLAR, pose="parts", face=30, hareket="parçalardan biri ara ara kıpırdar")

    # Başoda in the wing: the kürsü of three shrouded sitters, the photographs, the hatch under it
    b = sub(r, "BASODA")
    kx, ky = -12.5, -7.5
    box("BAS_kursu", b, kx - 0.7, kx + 0.7, ky - 0.7, ky + 0.7, WF, WF + 0.4, M["wood"])
    tag(box("BAS_kursu_yorgan", b, kx - 0.95, kx + 0.95, ky - 0.95, ky + 0.95, WF + 0.4, WF + 0.48, M["red"]), "kenarı kıpırdar",
        "yorgan kaldırılınca kürsünün altında bir kapak: sürünme dehlizi")
    for k, (x, y, f) in enumerate(((kx - 1.4, ky, 0), (kx, ky - 1.4, 90), (kx + 1.4, ky, 180))):
        person(f"KISI_BAS_ortulu_{k}", b, x, y, WF, pose="sit", face=f, material=M["cloth"],
               hareket="örtü altında sallanır, dua mırıldar; lamba kısılınca başlar ziyaretçiye döner")
    empty("CRIT_BAS_kursu", b, (kx, ky, WF), "blender/sahne/kursu.py ile değişir")
    for k in range(3):
        box(f"BAS_fotograf_{k}", b, WING[0] + 0.6, WING[0] + 0.63, -11.0 + k * 1.3, -10.2 + k * 1.3, WF + 1.4, WF + 2.4, M["wood"])
    cloth("CRIT_BAS_fotograf_ortusu", b, [(WING[0] + 0.7, -11.2, WF + 2.55), (WING[0] + 0.7, -7.0, WF + 2.55), (WING[0] + 0.72, -7.0, WF + 1.3), (WING[0] + 0.72, -11.2, WF + 1.3)],
          hareket="ıslandıkça altındaki yüz belirir; ziyaretçi geçerken içeriden nefesle şişer", tetik="blender/sahne/yuz.py")
    for k, (x, y, z) in enumerate(((kx - 0.5, ky + 0.5, WF + 0.48), (kx + 0.5, ky - 0.5, WF + 0.48), (-16.8, -3.0, WF))):
        candle(f"BAS_mum_{k}", b, x, y, z)
    tag(cyl("BAS_tespih", b, -7.8, -11.5, WF + 1.6, 0.35, 0.03, n=6, material=M["wood"]), "taneler kendi kendine çekilir, tıkırdar")
    box("BAS_sedir", b, WING[0] + 0.6, WING[1] - 0.6, -3.2, -2.6, WF, WF + 0.45, M["wood"])
    # wing first floor: the mourners' dormitory
    for k in range(6):
        x = -15.8 + (k % 3) * 3.0
        y = -11.6 + (k // 3) * 5.0
        box(f"YATAKHANE_yatak_{k}", b, x, x + 0.9, y, y + 1.9, W1, W1 + 0.45, M["wood"])
        cloth(f"YATAKHANE_carsaf_{k}", b, [(x - 0.05, y, W1 + 0.5), (x + 0.95, y, W1 + 0.5), (x + 0.95, y + 1.9, W1 + 0.5), (x - 0.05, y + 1.9, W1 + 0.5)],
              hareket="çarşafların altında biri döner" if k == 4 else "çarşaf hafifçe kalkıp iner")
    person("KISI_YATAKHANE_ucuncu", b, -12.4, -6.6, W1 + 0.5, pose="lie", face=90, material=M["cloth"],
           hareket="ziyaretçi her döndüğünde yatağında biraz daha doğrulmuştur")

    # Ü1 sofa (x -2..4, first floor)
    u1 = sub(r, "U1_sofa")
    cloth("U1_perde", u1, [(0.4, -1.35, F1 + 2.3), (1.6, -1.35, F1 + 2.3), (1.65, -1.1, F1 + 0.2), (0.35, -1.1, F1 + 0.2)],
          hareket="rüzgârla uzun uzun dalgalanır")
    tag(cyl("U1_lamba", u1, 1.0, 4.0, F2 - 1.0, 0.9, 0.01, n=4, material=M["iron"]), "zincirle sallanır, gölgeler döner")
    # the television corner: somebody was watching a moment ago
    box("U1_tv_sehpa", u1, -1.6, -0.6, 9.4, 10.0, F1, F1 + 0.6, M["wood"])
    box("U1_tv", u1, -1.5, -0.7, 9.5, 10.0, F1 + 0.6, F1 + 1.25, M["hole"])
    tag(box("U1_tv_ekran", u1, -1.42, -0.78, 9.46, 9.5, F1 + 0.68, F1 + 1.18, tv_film()),
        "açık: gece yarısı sinemasında 'Ölülerin Gecesi' (1968) oynar, mezarlıkta kardeşini kaybeden kız arabaya kaçar; "
        "film cızırtıyla kesilir, gece haberleri göle gömülmüş arabayı ve ziyaretçinin plakasını gösterir, tarih yarındır")
    L = bpy.data.lights.new("U1_tv_isigi", "AREA")
    L.energy = 18
    L.color = (0.55, 0.7, 1.0)
    L.size = 0.6
    lo = bpy.data.objects.new("U1_tv_isigi", L)
    lo.location = (-1.1, 9.3, F1 + 0.95)
    lo.rotation_euler = (math.radians(90), 0, math.radians(180))
    u1.objects.link(lo)
    tag(lo, "televizyonun mavi titreşimi; dışarıdan pencerede görünür")
    box("U1_minder", u1, -1.7, -0.3, 6.6, 7.3, F1, F1 + 0.15, M["red"])
    tag(cyl("U1_soba", u1, 0.3, 10.6, F1, 0.8, 0.3, n=12, material=M["iron"]), "içinde ateş yanar, kapağı tıkırdar")
    candle("U1_soba_ates", u1, 0.3, 10.6, F1 + 0.3, energy=15.0, hareket="soba ateşi titrer")
    for k, x in enumerate((-1.2, -0.9)):
        tag(box(f"U1_terlik_{k}", u1, x, x + 0.12, 6.3, 6.58, F1, F1 + 0.05, M["wood"]), "ılık; biri az önce ayağından çıkarmış")
    tag(box("CRIT_U1_suruklenme", u1, 0.2, 0.7, 0.0, 11.0, F1 + 0.005, F1 + 0.01, M["red"]),
        "basınca ıslanır; döşemenin altından sürüklenme sesi", "blender/sahne/suruklenme.py")

    # Ü2 lohusa (x -10..-2, y 5.6..12) and the passage inside the wall from Hatun's wardrobe
    u2 = sub(r, "U2_lohusa")
    box("U2_dosek", u2, -9.3, -7.5, 9.2, 11.2, F1, F1 + 0.25, M["cloth"])
    person("KISI_U2_lohusa", u2, -9.0, 10.2, F1 + 0.25, pose="lie", face=0, material=M["cloth"],
           hareket="yorgan nefes alır gibi kalkıp iner; makas düşünce başı döner; karanlıkta yatak boştur")
    cloth("U2_yorgan", u2, [(-9.3, 9.5, F1 + 0.6), (-7.5, 9.5, F1 + 0.6), (-7.5, 11.0, F1 + 0.55), (-9.3, 11.0, F1 + 0.55)], M["red"],
          "nefes alır gibi kalkıp iner; yaklaşınca kayar", "blender/sahne/zehra.py")
    tag(box("CRIT_U2_cigerin_yolu", u2, -9.4, -9.0, 9.0, 9.2, F1 + 0.005, F1 + 0.01, M["red"]), "yataktan pencereye", "blender/sahne/cigerin_yolu.py")
    for k in range(3):
        tag(box(f"U2_civili_tahta_{k}", u2, -9.42, -9.36, 8.4, 9.6, F1 + 0.9 + k * 0.45, F1 + 1.1 + k * 0.45, M["wood"]),
            "çiviler tek tek gıcırdayarak dışarı çıkar")
    tag(box("U2_kirmizi_kurdele", u2, -2.15, -2.1, 8.0, 8.05, F1 + 1.6, F1 + 2.0, M["red"]), "kapıda titrer")
    tag(box("U2_gizli_pano", u2, -3.6, -2.8, 5.62, 5.66, F1, F1 + 1.9, M["wood"]), "arkasından tırnak sesi", "itilince duvarın içindeki geçide açılır")
    tag(empty("GECIT_duvar_ici", u2, (-6.0, 5.3, F1 + 1.0)), "iki duvar arasında dar geçit: Hatun'un dolabından lohusa odasına; delikten yatak görünür",
        "geçitte ilerlerken arkadan biri aynı geçide girer")
    # Ü3 Hatun's room (x -10..-2, y -2..5)
    u3 = sub(r, "U3_hatun")
    box("U3_dikis_masasi", u3, -9.2, -8.2, -1.2, -0.2, F1, F1 + 0.75, M["wood"])
    cloth("U3_kefen_kumas", u3, [(-8.2, -1.0, F1 + 0.75), (-8.2, -0.4, F1 + 0.75), (-7.2, -0.3, F1), (-7.2, -1.1, F1)],
          hareket="dikiş makinesi kendi kendine diker, kumaş yere doğru uzar")
    box("U3_rahle", u3, -5.5, -4.8, 2.0, 2.5, F1, F1 + 0.35, M["wood"])
    tag(box("U3_yasin", u3, -5.45, -5.2, 2.05, 2.45, F1 + 0.35, F1 + 0.38, M["cloth"]), "sayfaları düz döner")
    tag(box("U3_latince_kitap", u3, -5.05, -4.85, 2.05, 2.45, F1 + 0.35, F1 + 0.4, M["hole"]), "sayfaları tersten döner")
    box("U3_ters_hac", u3, -9.38, -9.36, 1.9, 1.98, F1 + 1.0, F1 + 1.8, M["iron"])
    box("U3_ters_hac_kol", u3, -9.38, -9.36, 1.65, 2.23, F1 + 1.15, F1 + 1.23, M["iron"])
    tag(box("U3_muska", u3, -9.38, -9.35, 1.88, 2.0, F1 + 1.85, F1 + 2.0, M["cloth"]), "haçla aynı çivide sallanır")
    tag(box("U3_dolap", u3, -9.2, -8.0, 4.3, 4.95, F1, F1 + 2.1, M["wood"]), "kapağı içeriden kapanır",
        "içinde beş parçalı bir kadın kefeni; arka tahtası duvar içindeki geçide açılır")
    tag(box("U3_ayna", u3, -2.25, -2.2, 0.0, 0.8, F1 + 0.9, F1 + 2.0, M["hole"]), "aynadaki kadın her bakışta yaklaşır")

    # Ü4 guest room (x 4..12, y -2..5) and Ü5 cradle room (x 4..12, y 5..12)
    u4 = sub(r, "U4_misafir")
    box("U4_sedir", u4, 5.0, 11.3, -1.35, -0.8, F1, F1 + 0.45, M["wood"])
    for k, x in enumerate((7.0, 8.0)):
        person(f"KISI_U4_komsu_{k}", u4, x, -1.05, F1, pose="seat", face=90, hareket="giysilerinden su damlar; ziyaretçi geçerken ikisinin başı aynı anda döner")
    empty("CRIT_U4_koyluler", u4, (7.5, -1.05, F1), "blender/sahne/koyluler.py ile değişir")
    person("KISI_U4_kapi_arkasi", u4, 4.35, 2.4, F1, pose="stand", face=180, hareket="duvara yapışık durur; kapı kapanınca ses verir")
    u5 = sub(r, "U5_besik")
    tag(box("U5_besik", u5, 7.5, 8.4, 8.5, 9.1, F1 + 0.2, F1 + 0.6, M["wood"]), "kendi kendine sallanır; aşınmış ayağı her gidişte yere üç kez vurur",
        "durdurulunca evin her yerinden ağlama başlar, kesilir")
    tag(box("U5_kucuk_kefen", u5, 7.8, 8.1, 8.7, 8.9, F1 + 0.6, F1 + 0.63, M["cloth"]), None, "açılınca içinden bir ocak odunu çıkar")
    for k in range(3):
        cloth(f"U5_kucuk_gomlek_{k}", u5, [(11.3, 6.6 + k * 0.6, F1 + 1.9), (11.3, 6.9 + k * 0.6, F1 + 1.9), (11.32, 6.9 + k * 0.6, F1 + 1.5), (11.32, 6.6 + k * 0.6, F1 + 1.5)],
              hareket="askısında sallanır")

    # second floor: the mirrors room, the photograph room, the house chapel, the balcony watcher
    u7 = sub(r, "U7_aynalar")
    for k in range(12):
        x = -9.0 + (k % 4) * 1.8
        y = -0.5 + (k // 4) * 3.8
        box(f"AYNA_ayak_{k}", u7, x, x + 0.08, y, y + 0.08, F2, F2 + 1.0, M["wood"])
        tag(box(f"AYNA_{k}", u7, x - 0.3, x + 0.38, y, y + 0.05, F2 + 1.0, F2 + 2.2, M["hole" if k != 5 else "iron"]),
            "örtüsü tek tek kayar" if k != 5 else "açık tek ayna: ziyaretçi yok, odanın ortasında bir kadın var")
    u8 = sub(r, "U8_fotograf")
    box("FOTO_sehpa", u8, 6.0, 6.3, 1.0, 1.3, F2, F2 + 1.4, M["wood"])
    tag(box("FOTO_makine", u8, 5.9, 6.4, 0.9, 1.4, F2 + 1.4, F2 + 1.8, M["hole"]), "örtüsü kendi kendine kalkar; flaş patlar", "flaşta odada biri daha görünür")
    box("FOTO_sandalye", u8, 9.5, 10.1, 1.0, 1.6, F2, F2 + 0.5, M["wood"])
    box("FOTO_poz_demiri", u8, 9.75, 9.85, 1.5, 1.6, F2, F2 + 1.5, M["iron"])
    person("KISI_FOTO_poz_verilen_olu", u8, 9.8, 1.3, F2, pose="seat", face=180, material=M["cloth"], hareket="demire bağlı ölü; gözleri boyanmış, başı flaşla döner")
    for k in range(6):
        tag(cloth(f"FOTO_kuruyan_{k}", u8, [(5.0 + k * 0.9, 3.8, F2 + 2.2), (5.6 + k * 0.9, 3.8, F2 + 2.2), (5.6 + k * 0.9, 3.82, F2 + 1.5), (5.0 + k * 0.9, 3.82, F2 + 1.5)]),
            "ipte kuruyan kırk fotoğraf, yüzleri pencereye, göle dönük: hepsinde uzaktan çekilmiş ziyaretçi")
    u9 = sub(r, "U9_ev_mescidi")
    box("MESCIT_mihrap", u9, 7.4, 8.6, 11.3, 11.4, F2, F2 + 2.4, M["stone_dark"])
    box("MESCIT_sunak", u9, 7.0, 9.0, 10.4, 11.0, F2, F2 + 0.9, M["stone"])
    box("MESCIT_ters_hac", u9, 7.95, 8.05, 11.25, 11.3, F2 + 1.0, F2 + 2.2, M["iron"])
    box("MESCIT_ters_hac_kol", u9, 7.55, 8.45, 11.25, 11.3, F2 + 1.25, F2 + 1.37, M["iron"])
    for k in range(5):
        tag(box(f"MESCIT_seccade_{k}", u9, 5.0 + k * 1.2, 5.8 + k * 1.2, 6.0, 7.2, F2, F2 + 0.01, M["red"]), "hepsi kıbleye değil göle dönüktür; biri kendi kendine döner")
    for k in range(4):
        candle(f"MESCIT_mum_{k}", u9, 7.1 + k * 0.6, 10.7, F2 + 0.9)
    u10 = sub(r, "BALKON")
    person("CANLI_hatun_balkon", u10, 1.0, -3.0, F2, pose="stand", face=270, material=M["cloth"],
           hareket="diri: Hatun; ilk bakışta balkonda kapıya dönük, kımıldamadan durur; ziyaretçi yaklaşınca yoktur")

    # Ü6 attic: the coffin with the visitor's name, hanging bundles, the hair at the roof window
    u6 = sub(r, "U6_tavan_arasi")
    tag(box("U6_tabut", u6, -1.0, 1.0, 4.0, 4.6, EAVE, EAVE + 0.5, M["wood"]), "kapağı aralık", "içinde göl suyu; dipte ziyaretçinin kendi parkası")
    for k in range(8):
        tag(cyl(f"U6_bohca_{k}", u6, -7.0 + k * 1.8, 6.0, EAVE + 0.7, 0.9, 0.22, 0.25, n=8, material=M["cloth"]), "beden ağırlığıyla sallanır")
    empty("CRIT_U6_sac", u6, (-6.0, 10.5, EAVE + 1.2), "kırık çatı penceresinden içeri akan saç, yaklaştıkça hızlanır; blender/sahne/sac.py")
    person("KISI_U6_salih", u6, 1.4, 8.0, EAVE, pose="sit", face=270, hareket="merdiven başında oturur; kendini sofaya doğru çeker")

    # the dead rooms: shrouded winter dead, one cut apart, one hung by the feet, one bier empty
    o = sub(r, "OLU_ODALARI")
    for k, m in enumerate(mids):
        box(f"OLU_teskere_{k}", o, m - 0.4, m + 0.4, 1.2, 3.2, G, G + 0.7, M["wood"])
        if k == 2:
            person(f"KISI_OLU_{k}", o, m, 2.2, G + 0.7, pose="parts", face=90, hareket="kesik el teskerenin kenarından sarkar ve parmakları kıvrılır")
        elif k == 5:
            person(f"KISI_OLU_{k}", o, m, 4.5, G + 3.0, pose="hang", hareket="ayaklarından asılı, kendi ekseninde yavaşça döner")
        elif k == 3:
            person("CANLI_yasli_adam", o, m, 1.4, G + 0.7, pose="lie", face=90, material=M["cloth"],
                   hareket="diri: kefene sarılı, ağzı dikili; gözleriyle yalvarır, sağ elinin yüzük parmağı eksik", tetik="dikişi kesilebilir: tek söz söyler, ölür; sesi fenerleri çağırır")
        elif k == 7:
            tag(box("OLU_bos_teskere_ad", o, m - 0.2, m + 0.2, 1.4, 1.6, G + 0.7, G + 0.72, M["cloth"]), None, "yırtık bezde bir satırın sonu: 'hibi: Yaşar'")
        else:
            person(f"KISI_OLU_{k}", o, m, 1.4, G + 0.7, pose="lie", face=90, material=M["cloth"],
                   hareket="kefenin altında oturur gibi doğrulur" if k == 1 else "kefenin altında göğüs bir kez kalkar")
    tag(empty("OLU_koridor", o, (22.0, 6.7, G + 1.5)), "hücre kapıları sırayla, ziyaretçinin adım temposunda tıklar")

    # the tower: the nooses room, the watch over the lake, the dovecote of dead birds
    k_ = sub(r, "KULE")
    for k in range(4):
        tag(cyl(f"KULE_ip_{k}", k_, -12.5 + k * 1.0, 17.0, levels[2] - 1.4, 1.4, 0.015, n=4, material=M["wood"]), "boş ilmikler aynı anda sallanır")
    box("KULE_gozetleme_pencere_sedir", k_, -13.3, -12.6, 17.0, 19.0, levels[2], levels[2] + 0.45, M["wood"])
    person("KISI_KULE_hatun_golge", k_, -12.0, 18.0, levels[2], pose="stand", face=180, hareket="pencereden göle bakar; ziyaretçi merdivenden çıkınca yalnız gölgesi kalır")
    for k in range(30):
        tag(box(f"KULE_olu_guvercin_{k}", k_, -13.2 + (k * 0.37) % 4.4, -13.0 + (k * 0.37) % 4.4, 15.8 + (k * 0.61) % 4.4, 15.95 + (k * 0.61) % 4.4,
                levels[4] + 0.0, levels[4] + 0.08, M["cloth"]), "ölü kuşlar aynı anda bir kez kanat çırpar" if k == 0 else None)

    # the washing house: the teneşir, the body under the sheet, Hatun, the kazan on its fire
    y = sub(r, "YIKAMA_son")
    box("Y_tenesir", y, 20.0, 22.2, -12.6, -11.8, G, G + 0.8, S)
    box("Y_oluk", y, 22.2, 23.3, -12.3, -12.1, G, G + 0.05, M["water"])
    person("KISI_Y_ziyaretcinin_bedeni", y, 20.1, -12.2, G + 0.8, pose="lie", face=0, material=M["cloth"])
    cloth("Y_carsaf", y, [(19.9, -12.7, G + 1.12), (22.3, -12.7, G + 1.12), (22.3, -11.7, G + 1.1), (19.9, -11.7, G + 1.1)],
          hareket="ıslak; kenarından montun kolu ve araba anahtarı görünür", tetik="kaldırılır")
    person("CANLI_Y_hatun", y, 21.2, -10.0, G, pose="stand", face=270, hareket="diri: dudakları kıpırdar; gözlerindeki iki bozuk para aynı anda düşer")
    tag(cyl("Y_kazan", y, 23.0, -9.0, G, 0.9, 0.45, 0.5, n=12, material=M["iron"]), "fokurdar, buhar tavana çarpar")
    cyl("Y_ibrik", y, 18.9, -13.3, G, 0.35, 0.1, 0.06, n=8, material=M["iron"])
    candle("Y_mum", y, 22.7, -13.3, G + 0.9, energy=10.0)

    # tunnels: the water channel, burnt-down candles in niches, something that follows
    d = sub(r, "DEHLIZLER")
    tag(empty("DEHLIZ_takipci", d, (8.0, -42.0, ground_height(8, -42) - 2.0)), "lamba arkaya dönünce, ışığın bittiği yerde bir baş geri çekilir")
    for k, (x, yy) in enumerate(((21.0, 0.0), (21.0, -20.0), (-20.0, -60.0), (8.0, 20.0), (30.0, 40.0))):
        candle(f"DEHLIZ_mum_{k}", d, x + 0.7, yy, (ground_height(x, yy) - 3.0) if k in (1, 2) else CELLAR, energy=2.0,
               hareket="yanmış mum; ziyaretçi geçince arkasında biri yeniden yakar")
    cx, cy = CHAPEL
    for k in range(40):
        side = 1 if k % 2 else -1
        _head(f"KEMIKLIK_kafatasi_{k}", d, (cx - 5.2 + (k // 2) * 0.52, cy + side * 3.3 * 0 + (3.2 if side > 0 else -4.2), crypt_z + 1.0 + (k % 4) * 0.35), M["cloth"], r=0.1)
    tag(box("KEMIKLIK_lahit", d, cx - 1.0, cx + 1.0, cy - 1.6, cy + 0.4, crypt_z, crypt_z + 0.8, M["stone"]),
        "kapağı içeriden itilir, bir parmak kadar kayar", "Latince yazının altına bir çocuk eli üç kısa çizgi kazımış")


def villagers(col):
    """The living elders of seven villages, carrying a dead man up from the forest by lantern light."""
    path = [(-30.0, -40.0), (-24.0, -36.0), (-18.0, -33.0), (-12.0, -31.0), (-6.0, -30.0)]
    for k, (x, y) in enumerate(path):
        z = ground_height(x, y)
        person(f"CANLI_koylu_{k}", col, x, y, z, pose="stand", face=20, hareket="diri: fenerle yürür, sela ile Latince karışık mırıldar; ziyaretçiyi görür, susar, biri 'Salih' diye fısıldar")
        L = bpy.data.lights.new(f"CANLI_fener_{k}", "POINT")
        L.energy = 25
        L.color = (1.0, 0.6, 0.3)
        lo = bpy.data.objects.new(f"CANLI_fener_{k}", L)
        lo.location = (x + 0.3, y + 0.2, z + 1.0)
        col.objects.link(lo)
    tag(box("CANLI_tabut_tasinan", col, -21.0, -19.0, -34.8, -34.2, ground_height(-20, -34.5) + 1.2, ground_height(-20, -34.5) + 1.5, M["wood"]),
        "omuzlarda taşınan tabut; içinden bir kez vurulur")


def cameras_inside(col, crypt_z):
    def cam(name, loc, target, lens=18):
        c = bpy.data.cameras.new(name)
        c.lens = lens
        c.clip_start = 0.05
        ob = bpy.data.objects.new(name, c)
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col.objects.link(ob)

    cam("KAM_ic_taslik", (0.0, -0.8, G + 1.62), (3.2, 8.0, G + 2.4))
    cam("KAM_ic_mutfak", (-3.0, -0.8, G + 1.62), (-8.5, 9.0, G + 0.9))
    cam("KAM_ic_basoda", (-8.3, -3.4, WF + 1.62), (-13.5, -9.0, WF + 0.6))
    cam("KAM_ic_lohusa", (-3.2, 6.4, F1 + 1.62), (-8.5, 10.5, F1 + 0.4))
    cam("KAM_ic_sofa", (1.0, 11.0, F1 + 1.62), (1.0, -2.0, F1 + 1.4))
    cam("KAM_ic_aynalar", (-3.2, 10.0, F2 + 1.62), (-8.0, 0.0, F2 + 1.4))
    cam("KAM_ic_fotograf", (5.0, -1.2, F2 + 1.62), (10.0, 3.0, F2 + 1.0))
    cam("KAM_ic_olu_odalari", (13.0, 6.75, G + 1.62), (31.0, 6.75, G + 1.2))
    cam("KAM_ic_yikama", (18.9, -8.9, G + 1.62), (21.5, -12.4, G + 0.8))
    cam("KAM_dehliz", (21.0, -13.0, -3.0 + 1.5), (21.0, -26.0, ground_height(21, -26) - 2.0))
    cx, cy = CHAPEL
    cam("KAM_kemiklik", (cx - 5.0, cy - 2.0, crypt_z + 1.62), (cx + 2.0, cy - 0.5, crypt_z + 0.8))


def build_house():
    col = bpy.data.collections.get("KABA_DIS")
    ev = sub(col, "EV")
    main_house(ev)
    wing(ev)
    mids = east_wing(ev)
    levels = tower(ev)
    washing_house(ev)
    crypt_z = underground(ev)
    rooms(ev, mids, levels, crypt_z)
    villagers(sub(ev, "CANLI_KOYLULER"))
    cameras_inside(sub(ev, "KAMERA_IC"), crypt_z)
    print("EV kuruldu:", len(ev.all_objects), "nesne")
