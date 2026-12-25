"""Lâl's bindallı, the velvet gown of her henna night: cut loose round her, ready to be let fall onto her.

Run in Blender on the given rig file:
    blender -b Lal_Rig.blend -P lal_bindalli_yap.py -- <lal_ag.npz> <lal_yuz.npz> <human_base_meshes_bundle.blend> <lal_bindalli.npz>

It writes the gown as cut, with the body it goes on; it falls onto her in the coffin, where the game shows her
(blender/sahne/lal_tabut.py).

A bindallı is cut straight and loose (The Met, 86560): a round neck at the base of the neck with a slit down the front,
long straight sleeves ending a hand above the wrist and a little wider there, the body falling straight from the
breasts. Here it is cut that way round her, with some fourteen centimetres of ease, for Blender's cloth simulation to
let fall as soaked velvet falls (soaked): heavy, hardly stretching, soft in its folds, catching on her skin.
Laid on her by hand it read as a fitted blouse. Below her hips the skirt goes on straight to her feet, widening
by its gores; its weight is what pulls the body of the gown straight and folds it.

The sculptor took her skin away under the linen wrap (some 22 thousand faces, round her breasts and hips), so the gown
is cut from her whole body: her own skin where she has it, and under the wrap the free body she was made from (Blender
Human Base Meshes, CC0: her skin is its third subdivision point for point), moved as her skin round about is moved. The
cloth itself is its first subdivision, some eight millimetres a face. Writes the cut cloth's points, its faces, the
bone weights of the skin under each point, and how each part of it is held, let out and stiff.
"""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree

BODY = "01 | Anatomi"
NECK = ("neck", "head", "jaw", "lip.L", "lip.R", "brow.R", "lid.R")
HAND = ("hand", "thumb", "index", "middle", "ring", "pinky")
LEG = ("thigh", "shin", "foot", "toes")
OFF = 0.003  # from the skin to the cut cloth before it falls
SLIT = 0.08  # the slit down the front from the neckline is cut this far: on the real gown it runs down 28 cm, but laced
# shut, and below this its closed edges are the photograph's
LACED = 0.28  # as long as this it runs, laced, under a gold cord
OPEN = (0.005, 0.002)  # and as wide, at the neck and above its end: all but closed (two centimetres wide, it gaped as she sat up)
NECKLINE = (0.076, 0.072)  # the neckline, a ring round the root of her neck: half its width and half its depth from front to
# back, a centimetre less than it comes out (cut by the bones' weights, it ran out along her shoulders to 27 cm)
BAND = 0.040  # the neckline and the slit are faced this wide, and stiff
SLEEVE = 0.97  # the sleeve ends this far down the forearm, at her wrist (a hand above it, it stood round her arm like a cuff)
EASE = 0.014  # the body's ease below the arms, as a radius, as cut: some nine centimetres round
ARM_EASE = (0.022, 0.014)  # the sleeves' ease round her arms, upper arm and forearm: some fourteen and nine centimetres
# round, as straight and wide as the real ones
# The sleeves on the photographs, front and back, by her arm: their outer edge from the shoulder's seam to the cuff, and
# their inner edge, in pixels. Laid by where they hang, the work of the cuffs fell beside her sleeves, and they were bare
ARMS = {
    (0, "R"): (((1095, 700), (1040, 900), (1010, 1100), (960, 1350), (858, 1765)), ((1175, 780), (1185, 900), (1205, 1100), (1222, 1340), (1170, 1480), (1120, 1600), (1058, 1832))),
    (0, "L"): (((2105, 690), (2165, 900), (2205, 1120), (2300, 1450), (2378, 1745)), ((2050, 760), (2040, 900), (2030, 1100), (2020, 1430), (2100, 1555), (2215, 1832))),
    (1, "L"): (((955, 700), (890, 970), (805, 1320), (740, 1600), (708, 1755)), ((1010, 740), (1040, 900), (1070, 1050), (1070, 1330), (1000, 1550), (945, 1680), (890, 1803))),
    (1, "R"): (((2000, 700), (2045, 880), (2085, 1100), (2160, 1380), (2225, 1600), (2272, 1740)), ((1945, 740), (1870, 930), (1810, 1050), (1825, 1350), (1930, 1510), (1965, 1630), (2025, 1787))),
}
SLOPE = 0.06  # the body widens a little all round as it falls: six centimetres as a radius in a metre
ARMPIT = 1.25  # the body falls from below her arms
AXIS = np.array((-0.005, -0.03))  # her body's, seen from above
BODICE = (0.10, 0.35)  # how steeply the bodice under the gown draws in from her breasts, down to her hips and up to her
# neck: down it hardly does, for a bindallı falls from the shoulder and shows no waist (at a third it moulded her)
# The Met's photographs of the gown (86560_0 front, 86560_7 back), 3001 x 4000: some 2300 pixels to the metre (146 cm
# from the back of the neck to the hem); the middle of the neckline in front and behind.
PHOTO, PX = (3001, 4000), 2300.0
GROWN = 1.2  # hers is longer than that one, over her feet: its work is so much larger all over. At its own size on her
# bodice and pulled out down the skirt to reach the hem, the skirt's motifs were 1.4 times as long as wide, and read as
# a print that had been stretched
FRONT, BACK = (1615.0, 632.0), (1453.0, 500.0)
# The rows where the work begins on the photographs, front and back, this many centimetres off the middle: along the
# neckline and out over the shoulders. (Laid by height alone, her shoulders, which slope more than the form's, came above
# the dress in the photographs, and were bare)
SHOULDER = (tuple(range(0, 23, 2)), ((632, 630, 618, 602, 569, 501, 520, 538, 560, 582, 635, 668), (439, 439, 430, 425, 432, 450, 470, 486, 508, 532, 570, 627)))
YOKE = 1.15  # from here up the rows run to those
HEM = (-0.24, -0.05)  # where the skirt ends as cut, in front and behind, over the floor she would stand on: long enough in
# front to lie over her toes and down past them, one wide sheet from board to board (ending at her ankles it drew in round
# them like the legs of trousers)
TOES = 0.15  # and so far it stands out before her at her feet: cut straight, her toes began outside it
# The photographs' rows of the hem, in front and behind, this far from the middle, in metres: its front hangs higher in the
# middle, and under it the photograph shows the red stitching inside the back
BORDER = ((0.08, 0.13, 0.17), ((3425, 3520, 3640), (3725, 3760, 3800)))
# How much each part of the cloth is let out as it falls (1 is as cut). Cut larger, it stood off her as a smooth shell
# and fell as one; let out as it falls, it has more than her body can hold smooth and gathers in folds. The body most,
# for its folds; the skirt less,
# its gores give it its width; the sleeves least, for a few heavy creases (let out as the body, they wrinkled in even
# rings like a hose); not the yoke round the neck, the slit's edges or the front panel, solid with
# work from the neck to the hem, which hangs flat.
LET = {"body": 1.06, "skirt": 1.05, "sleeve": 1.04, "still": 1.0}
WEAK, STIFF = 0.3, 150.0  # the velvet's bending, and that of card: gold work is couched over cut card, and the front
# panel, solid with it, is nearly a board (each part's share of it is in main)
RING = 0.012  # the skirt's rows of cloth, as cut, this far apart
FINER = (0, 0.80)  # the skirt's cloth is woven twice as fine from its first row on, and again from this height down: of
# the sixty-four points of the hem round her hips, it could not fold narrower than ten centimetres at the hem
# The skirt's width is laid in deep folds from her hips to the hem before it falls: how many round her, and how deep at
# her hips and at the hem. Nearly as deep at her hips, so its width is there from the start: widening all the way down,
# from 1.1 m to 3, its threads fanned out and the work on them lay aslant, by forty degrees at the hem. Spread out to
# the sides instead, the coffin's sides, coming in, pushed the skirt up to her knees; and with no more cloth than reaches
# round her it lay on her legs as a tube, like a mermaid's tail
PLEAT = (10, 0.034, 0.036)
NARROW = 0.15  # and so folded it draws in to her feet by this share of its width, as the coffin does
SPILL = (0.35, 0.8)  # but stands out at her knees by this share of its width, its folds at her sides deeper by this share:
# the cloth that spills to both sides of her legs and piles against the boards (without it the skirt, sunk between her
# legs, read as trousers)
# How far from its middle the photographs show the work, front and back, in metres along the cloth, measured: at her waist,
# where the sleeves hang before it, and on the skirt, to its side seams; further round, it goes on mirrored: the half
# suns cut at its sides become whole ones. From the one width to the other in a straight line down her hips: following the
# photographs' edge row by row, the motifs were drawn out aslant
SEAM = (0.205, 0.193)
WAIST = (0.135, 0.150)
HIPS = (0.55, 0.95)


def weights(ob):
    """Every point's bone weights, as a dense table (points x groups)."""
    names = [g.name for g in ob.vertex_groups]
    w = np.zeros((len(ob.data.vertices), len(names)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            w[v.index, g.group] = g.weight
    return names, w


def summed(names, w, starts):
    return w[:, [i for i, n in enumerate(names) if n.startswith(starts)]].sum(1)


def spread(x, e, rounds, keep=None):
    """x eased over the mesh's edges; keep: points held where they are."""
    n = len(x)
    count = np.maximum(np.bincount(e.ravel(), minlength=n), 1)
    x = x.reshape(n, -1).astype(np.float64)
    for _ in range(rounds):
        y = np.stack([(np.bincount(e[:, 0], x[e[:, 1], k], n) + np.bincount(e[:, 1], x[e[:, 0], k], n)) / count for k in range(x.shape[1])], 1)
        if keep is not None:
            y[keep] = x[keep]
        x = 0.5 * x + 0.5 * y
    return x


def normals(co, quads):
    a, b, c, d = (co[quads[:, i]] for i in range(4))
    fn = np.cross(c - a, d - b)
    n = np.zeros_like(co)
    for i in range(4):
        np.add.at(n, quads[:, i], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def edges_of(quads):
    e = np.sort(np.stack([quads, np.roll(quads, -1, 1)], 2).reshape(-1, 2), 1)
    return np.unique(e, axis=0)


def tree_of(points):
    tree = KDTree(len(points))
    for i, p in enumerate(points):
        tree.insert(p, i)
    tree.balance()
    return tree


def level(base, n):
    """The base body's points and quads at subdivision level n."""
    multi = base.modifiers[0]
    multi.levels = multi.render_levels = multi.sculpt_levels = n
    bpy.context.view_layer.update()
    me = base.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    quads = np.empty(len(me.polygons) * 4, np.int32)
    me.polygons.foreach_get("vertices", quads)
    base.to_mesh_clear()
    return co.reshape(-1, 3).astype(np.float64), quads.reshape(-1, 4)


def whole_body(base_blend, clean, co, w):
    """Her body with nothing taken away, at the third level (her skin's own) and the first (the cloth's): where the
    sculptor took her skin away, the base body moved and weighted as her nearest skin is, then eased in."""
    with bpy.data.libraries.load(base_blend) as (_, into):
        into.objects = ["GEO-body_female_realistic"]
    base = into.objects[0]
    bpy.context.scene.collection.objects.link(base)
    whole, quads = level(base, 3)
    e = edges_of(quads)
    tree = tree_of(clean)
    mine = np.array([i if far < 1e-5 else -1 for _, i, far in (tree.find(p) for p in whole)])
    have = mine >= 0
    move = np.zeros_like(whole)
    move[have] = co[mine[have]] - clean[mine[have]]
    weight = np.zeros((len(whole), w.shape[1]), np.float32)
    weight[have] = w[mine[have]]
    held = np.flatnonzero(have)
    near = tree_of(whole[held])
    for i in np.flatnonzero(~have):
        j = held[near.find(whole[i])[1]]
        move[i], weight[i] = move[j], weight[j]
    move = spread(move, e, 200, keep=have)
    weight[~have] = spread(weight, e, 60, keep=have)[~have]
    first, quads1 = level(base, 1)
    near3 = tree_of(whole)
    up = np.array([near3.find(p)[1] for p in first])
    bpy.data.objects.remove(base)
    print("BINDALLI govde", len(whole), "nokta,", int((~have).sum()), "noktasi temel bedenden; kumas agi", len(first), "nokta", flush=True)
    return whole + move, quads, e, weight, first + move[up], quads1, up, first


def chemise(names, w, co, quads):
    """Her body as the gown finds it, under the cotton chemise worn beneath: its small forms bridged, two millimetres
    thicker and never inside her (only eased, it sank into her belly and thighs, and they came through the gown). Her
    arms, hands, neck and feet stay as they are."""
    bare = summed(names, w, (*NECK, *HAND, "upper_arm", "forearm", "foot", "toes"))
    e = edges_of(quads)
    part = spread(np.clip(1 - 2 * bare, 0, 1), e, 4)
    n = normals(co, quads)
    over = co
    for _ in range(8):
        over = spread(over, e, 6)
        over = co + n * np.maximum(np.einsum("ij,ij->i", over - co, n), 0.002)[:, None]
    over = co + (over - co) * part
    # and her bodice, laced over the chemise: straight across from breast to breast, and from their height sloping gently
    # in to her waist and up to her collarbones, as a lined and padded velvet front stands (on her skin alone the wet
    # cloth moulded each breast)
    arm = summed(names, w, ("upper_arm", "forearm")) > 0.35
    rel = over[:, :2] - AXIS
    turn = np.arctan2(rel[:, 1], rel[:, 0])
    rad = np.linalg.norm(rel, axis=1)
    on = np.flatnonzero(~arm & (over[:, 2] > 0.90) & (over[:, 2] < 1.31))
    out = np.zeros(len(co))
    out[on] = across(rel[on], turn[on], rad[on], over[on, 2])
    for up, slope in zip((1, -1), BODICE):
        out[on] = np.maximum(out[on], straight_on(turn[on], (rad + out)[on], up * over[on, 2], slope) - rad[on])
    out *= np.clip((0.2 - np.sin(turn)) / 0.5, 0, 1) * np.clip((over[:, 2] - 0.90) / 0.16, 0, 1) * np.clip((1.31 - over[:, 2]) / 0.05, 0, 1)
    out = spread(out * ~arm, e, 6)[:, 0]
    print("BINDALLI ustluk: tenden en cok mm", round(float(out.max()) * 1000), flush=True)
    return over + np.column_stack([rel * (out / np.maximum(rad, 1e-9))[:, None], np.zeros(len(co))])


def across(rel, turn, rad, z):
    """How much further out a cord drawn round each centimetre's slice of these points lies than the points."""
    out = np.zeros(len(rad))
    band = np.round(z / 0.01).astype(int)
    for b in np.unique(band):
        k = np.flatnonzero(band == b)
        out[k] = np.maximum(hull_radius(rel[k], turn[k]) - rad[k], 0)
    return out


def straight_on(turn, rad, z, slope):
    """The radius of a cloth that falls from these points: at each angle, never closer in than from the points above it
    by more than this slope."""
    out = np.zeros(len(rad))
    sector = ((turn + np.pi) / (2 * np.pi) * 120).astype(int) % 120
    for b in range(120):
        k = np.flatnonzero(sector == b)
        k = k[np.argsort(-z[k])]
        out[k] = np.maximum.accumulate(rad[k] - slope * z[k]) + slope * z[k]
    return out


def region(rig, names, w, co, quads, e):
    """Where the gown is on her skin: not her neck, hands or legs; a round neck where her neck meets her body; the sleeves ending square to the forearm. Returns it and the neckline's height in front."""
    neck = ((co[:, 0] + 0.006) / NECKLINE[0]) ** 2 + ((co[:, 1] + 0.008) / NECKLINE[1]) ** 2 < 1
    neck &= co[:, 2] > 1.28  # the small of her back lies within the ring too
    hand = summed(names, w, HAND)
    leg = summed(names, w, LEG)
    keep = ~neck & (co[:, 2] < 1.39) & (hand < 0.5) & (co[:, 2] > 0.90) & ~((leg > 0.5) & (co[:, 2] < 1.0))
    for side in ("L", "R"):
        bone = rig.data.bones["forearm." + side]
        head, tail = (np.array(rig.matrix_world @ p) for p in (bone.head_local, bone.tail_local))
        t = (co - head) @ (tail - head) / np.dot(tail - head, tail - head)
        arm = summed(names, w, ("forearm." + side, "hand." + side))
        keep &= ~((arm > 0.3) & (t > SLEEVE))
    front = keep & (co[:, 1] < -0.03) & (np.abs(co[:, 0] + 0.006) < 0.06)
    return keep, co[front, 2].max()


def slit(q, clean, z, top):
    """The slit is cut, not left out: the cloth is parted along the middle of her front from the neckline down (her
    base body's middle line), the points there doubled for the faces on her right. Left out face by face it was
    stepped and holed. Returns the faces and, for each new point, the point it was doubled from."""
    mid = (np.abs(clean[:, 0]) < 3e-4) & (clean[:, 1] < 0) & (z > top - SLIT) & (z < top + 0.02)
    mid &= z > z[mid].min() + 1e-6  # the lowest stays whole: the slit ends there
    twin = -np.ones(len(z), np.int64)
    twin[mid] = len(z) + np.arange(mid.sum())
    right = clean[q].mean(1)[:, 0] < 0
    q = q.copy()
    q[right] = np.where(twin[q[right]] >= 0, twin[q[right]], q[right])
    return q, np.flatnonzero(mid)


def straight_edges(p, q, rounds=15):
    """The cloth's edges eased along themselves: cut on the faces of the body they stood in steps."""
    e = np.sort(np.stack([q, np.roll(q, -1, 1)], 2).reshape(-1, 2), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    b = u[c == 1]
    on = np.zeros(len(p), bool)
    on[b.ravel()] = True
    count = np.maximum(np.bincount(b.ravel(), minlength=len(p)), 1)[:, None]
    p = p.copy()
    for _ in range(rounds):
        avg = np.stack([np.bincount(b[:, 0], p[b[:, 1], k], len(p)) + np.bincount(b[:, 1], p[b[:, 0], k], len(p)) for k in range(3)], 1) / count
        p[on] = 0.5 * p[on] + 0.5 * avg[on]
    return p


def piece(keep, quads):
    """The faces wholly in the gown, and only their largest piece: its points (indices into the body), faces, edges."""
    q = quads[keep[quads].all(1)]
    used = np.unique(q)
    index = -np.ones(len(keep), np.int64)
    index[used] = np.arange(len(used))
    q = index[q]
    e = edges_of(q)
    label = np.arange(len(used))
    for _ in range(4000):  # pieces by flooding the smallest label over the edges
        low = np.minimum(label[e[:, 0]], label[e[:, 1]])
        new = label.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        if (new == label).all():
            break
        label = new
    whole = label == np.bincount(label).argmax()
    q = q[whole[q].all(1)]
    kept = np.unique(q)
    index2 = -np.ones(len(used), np.int64)
    index2[kept] = np.arange(len(kept))
    q = index2[q]
    return used[kept], q, edges_of(q)


def round_arm(rig, names, w, p, side):
    """The cloth's points round this arm, the nearest point of the arm's axis to each, the axis's direction there, how
    far along the arm it lies (0 shoulder, 1 elbow, 2 wrist) and the lengths of the upper arm and forearm."""
    on = np.flatnonzero(summed(names, w, ("upper_arm." + side, "forearm." + side)) > 0.2)
    best, along = np.full(len(on), np.inf), np.zeros(len(on))
    foot, axis = np.zeros((len(on), 3)), np.zeros((len(on), 3))
    long = []
    for k, name in enumerate(("upper_arm.", "forearm.")):
        bone = rig.data.bones[name + side]
        h, t = (np.array(rig.matrix_world @ v) for v in (bone.head_local, bone.tail_local))
        long.append(np.linalg.norm(t - h))
        u = (t - h) / long[k]
        s = np.clip((p[on] - h) @ u, 0, long[k])
        near = h + s[:, None] * u
        far = np.linalg.norm(p[on] - near, axis=1)
        better = far < best
        best[better], foot[better], axis[better] = far[better], near[better], u
        along[better] = k + s[better] / long[k]
    return on, foot, axis, along, long


def sleeves(rig, names, w, p):
    """The sleeves cut as straight tubes round her arms, wider than them (round her shoulder, where the bone ends, every
    point stood out to one girth: a padded shoulder). Returns how far each point moves."""
    move = np.zeros_like(p)
    for side in ("L", "R"):
        on, foot, _, along, _ = round_arm(rig, names, w, p, side)
        armw = summed(names, w, ("upper_arm." + side, "forearm." + side))
        off = p[on] - foot
        rad = np.linalg.norm(off, axis=1)
        slice_ = np.round(along * 20).astype(int)
        at = np.unique(slice_)
        arm_r = np.interp(along * 20, at, [np.median(rad[slice_ == sl]) for sl in at])
        want = arm_r + ARM_EASE[0] + (ARM_EASE[1] - ARM_EASE[0]) * np.clip(along - 0.5, 0, 1)
        fade = np.clip((armw[on] - 0.2) / 0.4, 0, 1) * np.clip((along - 0.10) / 0.25, 0, 1)
        move[on] += off / np.maximum(rad, 1e-9)[:, None] * (np.maximum(want - rad, 0) * fade)[:, None]
    return move


def on_sleeves(rig, names, w, p):
    """For each arm, the cloth's points round it, how far each lies from her shoulder to the cuff (0 to 1) and round the
    arm from its outer side to its inner one (0 to 1), and how much it is the sleeve's and no longer the shoulder's."""
    out = []
    for side in ("L", "R"):
        on, foot, axis, along, long = round_arm(rig, names, w, p, side)
        down = np.where(along < 1, along * long[0], long[0] + (along - 1) * long[1])
        outer = np.array([1.0 if side == "L" else -1.0, 0, 0]) - axis * (axis[:, :1] * (1 if side == "L" else -1))
        outer /= np.linalg.norm(outer, axis=1, keepdims=True)
        off = p[on] - foot
        up = np.einsum("ij,ij->i", off, outer)
        aside = np.linalg.norm(off - outer * up[:, None] - axis * np.einsum("ij,ij->i", off, axis)[:, None], axis=1)
        go = np.clip((along - 0.15) / 0.35, 0, 1)
        out.append((side, on, down / down.max(), np.arctan2(aside, up) / np.pi, go * go * (3 - 2 * go)))
    return out


def on_edge(edge, far):
    """The point this far (0 to 1) along a drawn edge."""
    edge = np.array(edge, float)
    at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))])
    return np.column_stack([np.interp(far * at[-1], at, edge[:, k]) for k in (0, 1)])


def hull_radius(xy, turn):
    """The radius, at each angle in turn, of the convex hull of the points xy (about the origin): where a cloth drawn
    round them would lie."""
    pts = sorted(map(tuple, xy))
    if len(pts) < 3:
        return np.zeros(len(turn))

    def half(points):
        out = []
        for q in points:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(q)
        return out

    h = np.array(half(pts)[:-1] + half(pts[::-1])[:-1])
    a = np.arctan2(h[:, 1], h[:, 0])
    o = np.argsort(a)
    a, rr = a[o], np.linalg.norm(h[o], axis=1)
    return np.interp(turn, np.concatenate([a - 2 * np.pi, a, a + 2 * np.pi]), np.tile(rr, 3))


def in_front(turn):
    """1 across the front panel, 0 at her sides and behind; turn: the angle round her body's axis."""
    return np.clip((1.0 - np.abs((turn + 1.5 * np.pi) % (2 * np.pi) - np.pi)) / 0.4, 0, 1)


def loose(rig, names, w, base, nn, e):
    """The gown as cut, before it falls: off her skin across the hollows, never into them (each point straight out
    from her skin), the body straight from her breasts, shoulder blades and ribs with its ease, the sleeves round."""
    p = base + nn * OFF
    for _ in range(10):
        p = spread(p, e, 5)
        p = base + nn * np.maximum(np.einsum("ij,ij->i", p - base, nn), OFF)[:, None]
    arm = summed(names, w, ("upper_arm", "forearm")) > 0.35
    rel = p[:, :2] - AXIS
    rad = np.linalg.norm(rel, axis=1)
    turn = np.arctan2(rel[:, 1], rel[:, 0])
    falls = ~arm & (p[:, 2] < ARMPIT)
    # across her: the cloth lies straight from breast to breast and over the groove of her spine, not into them (each
    # slice of her drawn round as a cord would be; cut into the hollow between her breasts, the hollow ran down her
    # front to the floor as a trough)
    on = np.flatnonzero(falls)
    round_ = np.zeros(len(p))
    round_[on] = across(rel[on], turn[on], rad[on], p[on, 2])
    rad = rad + round_
    need = np.zeros(len(p))
    need[on] = straight_on(turn[on], rad[on], p[on, 2], 0.05) - rad[on]
    # the ease below her arms, less at her sides, where her arms hang, and little across the front, whose panel falls
    # straight (with a sixth more width there than it hung from, it folded in down its middle)
    ease = (EASE + SLOPE * np.maximum(ARMPIT - 0.03 - p[:, 2], 0)) * (0.35 + 0.65 * np.abs(np.sin(turn))) * (1 - 0.8 * in_front(turn)) * np.clip((ARMPIT - p[:, 2]) / 0.06, 0, 1)
    need = spread((need + round_ + ease) * falls, e, 6)[:, 0]
    p[:, :2] += rel / np.maximum(rad, 1e-9)[:, None] * need[:, None]
    return p + sleeves(rig, names, w, p)


def open_edges(q):
    """The cloth's open edges, each as its points in order round it."""
    e = np.sort(np.stack([q, np.roll(q, -1, 1)], 2).reshape(-1, 2), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    rim = u[c == 1]
    nxt = {}
    for a, b in rim:
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    loops, seen = [], set()
    for start in nxt:
        if start in seen:
            continue
        loop, prev, at = [start], -1, start
        seen.add(start)
        while True:
            step = [n for n in nxt[at] if n != prev]
            if not step or step[0] == start:
                break
            prev, at = at, step[0]
            if at in seen:
                break
            loop.append(at)
            seen.add(at)
        loops.append(np.array(loop))
    return loops


def corded(p, q, top):
    """The points the gold cord runs along: round the neckline and the slit, and on down the middle of her front, where the
    real gown's slit is laced shut."""
    ring = max(open_edges(q), key=lambda k: p[k, 2].max())
    line, z = [], p[ring, 2].min()
    front = np.flatnonzero((p[:, 1] < AXIS[1]) & (np.abs(p[:, 0] + 0.006) < 0.02))
    while z > top - LACED:
        at = front[np.argmin(np.abs(p[front, 0] + 0.006) + np.abs(p[front, 2] - z))]
        if not line or at != line[-1]:
            line.append(at)
        z -= 0.008
    return ring, np.array(line)


def skirt(p, q, w):
    """The skirt: the gown's hem round her hips carried down to her feet, row on row, laid in its folds and woven
    finer on the way (FINER). Returns the points, faces and bone weights with the skirt's added, how many points the skirt
    has, and for each of them how far round her it lies from the middle of her front and how long its row is."""
    loops = open_edges(q)
    # the hem is the edge that goes round her: its middle on her body's axis
    hem = min(loops, key=lambda k: np.linalg.norm(p[k, :2].mean(0) - AXIS) + (p[k, 2].mean() > ARMPIT - 0.2) * 9)
    forward = {(int(a), int(b)) for quad in q for a, b in zip(quad, np.roll(quad, -1))}
    if (int(hem[0]), int(hem[1])) in forward:  # the new faces go round the edge the other way
        hem = hem[::-1]
    n, top = len(hem), p[hem]
    assert n % 2 == 0, f"the hem has {n} points, and the finer rows are set on two of its edges at a time"
    axis = AXIS
    rng = np.random.default_rng(86560)  # the waves uneven, as cloth lies: each a little off its place and depth
    size, start = [rng.uniform(0.2, 0.5) / m for m in (1, 2, 3)], rng.uniform(0, 2 * np.pi, 4)

    def row(at, f):
        """The skirt's row at f of its way down, its points at these places along the hem."""
        i = np.floor(at + 1e-9).astype(int)
        t = (at - i)[:, None]
        pts = top[i % n] * (1 - t) + top[(i + 1) % n] * t
        rel = pts[:, :2] - axis
        out = rel / np.maximum(np.linalg.norm(rel, axis=1), 1e-9)[:, None]
        turn = np.arctan2(rel[:, 1], rel[:, 0])
        drop = (pts[:, 2] - (HEM[1] + (HEM[0] - HEM[1]) * in_front(turn))) * f
        wobble = sum(a * np.sin(m * turn + b) for m, a, b in zip((1, 2, 3), size, start))
        depth = 1 + 0.35 * np.sin(5 * turn + start[3])
        # not across her front down to her thighs, where the work is solid and the cloth falls flat: a wave there fell
        # into a trough from her breasts to the floor, as if the gown were open
        # (from there down it is folded all round: flat to the hem, it was drawn tight over both her legs as a tube)
        plain = np.where(rel[:, 1] < 0, np.clip((np.abs(pts[:, 0] + 0.006) - 0.07) / 0.08, 0, 1), 1.0)
        plain = np.maximum(plain, np.clip((drop - 0.08) / 0.18, 0, 1))
        pts[:, 2] -= drop
        wave = (PLEAT[1] + (PLEAT[2] - PLEAT[1]) * f) * depth * np.clip(drop / 0.22, 0, 1) * np.sin(PLEAT[0] * turn + 2 * wobble) * plain
        pts[:, 0] = axis[0] + rel[:, 0] * (1 - NARROW * f + SPILL[0] * np.sin(np.pi * f))
        pts[:, 1] -= TOES * np.clip((f - 0.35) / 0.55, 0, 1) ** 2 * in_front(turn)
        pts[:, :2] += out * (wave * (1 + SPILL[1] * np.cos(turn) ** 2))[:, None]
        return pts, i % n

    def round_her(pts):
        """How far each point of a row lies from the middle of her front along the cloth, to her left positive, and the
        row's whole length."""
        step = np.linalg.norm(np.roll(pts, -1, 0) - pts, axis=1)
        far = np.concatenate([[0], np.cumsum(step)[:-1]])
        first = np.argmin(np.abs(pts[:, 0] + 0.006) + (pts[:, 1] > axis[1]) * 9)
        far = (far - far[first] + step.sum() / 2) % step.sum() - step.sum() / 2
        return far * (1 if pts[np.argmin(np.abs(far - step.sum() / 4)), 0] > axis[0] else -1), np.full(len(pts), step.sum())

    high = float((top[:, 2] - HEM[1]).mean())
    rows = round(high / RING)
    finer = sorted({max(round((top[:, 2].mean() - z) / RING), 0) if z else 0 for z in FINER})
    new, faces, place, girth, bones = [], [], [], [], []
    last, count, k = hem, n, 0
    at = np.arange(n, dtype=float)

    def add(where, f):
        pts, i = row(where, f)
        s, c = round_her(pts)
        index = len(p) + sum(map(len, new)) + np.arange(len(pts))
        new.append(pts)
        place.append(s)
        girth.append(c)
        bones.append(w[hem][i])
        return index

    while k < rows:
        if finer and k >= finer[0]:
            # two edges above to four below, over two rows, all in quads
            finer.pop(0)
            pair = at[::2]
            wide = n / count
            order = np.stack([pair + 0.6 * wide, pair + wide, pair + 1.4 * wide], 1).ravel()
            mid = add(order, (k + 1) / rows).reshape(-1, 3)
            at = np.arange(2 * count) * (wide / 2)
            low = add(at, (k + 2) / rows)
            a0, a1, a2 = last[::2], last[1::2], np.roll(last[::2], -1)
            b0, b1, b2, b3, b4 = low[::4], low[1::4], low[2::4], low[3::4], np.roll(low[::4], -1)
            m1, m2, m3 = mid.T
            faces += [np.stack(f, 1)[:, ::-1] for f in ((a0, b0, b1, m1), (a0, m1, m2, a1), (a1, m2, m3, a2), (a2, m3, b3, b4), (m1, b1, b2, m2), (m2, b2, b3, m3))]
            last, count, k = low, 2 * count, k + 2
        else:
            low = add(at, (k + 1) / rows)
            faces.append(np.stack([last, np.roll(last, -1), np.roll(low, -1), low], 1))
            last, k = low, k + 1
    more = np.concatenate(new)
    return (np.concatenate([p, more]), np.concatenate([q, np.concatenate(faces)]), np.concatenate([w, np.concatenate(bones)]), len(more),
            np.concatenate(place), np.concatenate(girth))


def printed(p, q, top, rim, arm, arms, place, girth):
    """Where each point of the cloth, as cut, lies on the photographs: before it falls, so that the work is on the cloth
    as it was on the real one and folds with it. Front points on the front photograph, back on the back (seen from
    behind, her left is on the left); between them, at her sides and along her sleeves, how much each one faces
    forward, to blend the two. The middle of her neckline sits on the photographs' middle of the neckline.

    The photographs show the gown on a figure, narrower than the cloth is round her: the work goes round her along the
    cloth, mirrored at the seams they show (WAIST, SEAM; past them there was no work, and her sides were bare). The sleeves' work goes round her arms from edge to edge (ARMS)."""
    more, z, px = len(place), p[:, 2], PX / GROWN
    x = np.abs(p[:, 0] + 0.006)
    above = np.arange(len(p) - more)  # the skirt
    down, columns = [], np.array(SHOULDER[0]) / 100 * GROWN
    for k, middle in enumerate((top, p[rim & (p[:, 1] > AXIS[1]) & (x < 0.01) & (z > ARMPIT), 2].mean())):
        row = (FRONT, BACK)[k][1] + (middle - z) * px
        half = above[(p[above, 1] < -0.01) == (k == 0)]
        crest = np.interp(x, columns, [p[half[np.abs(x[half] - c) < 0.012], 2].max() for c in columns])
        far = np.clip((crest - z) / np.maximum(crest - YOKE, 0.01), 0, 1)
        first = np.interp(x, columns, SHOULDER[1][k])
        level = (FRONT, BACK)[k][1] + (middle - YOKE) * px
        row = np.where(z > YOKE, first + far * (level - first), row)
        high, low, start = z[-more:].max(), z[-more:].min(), row[-more:].min()
        far = np.abs(place) if k == 0 else girth / 2 - np.abs(place)
        border = np.interp((SEAM[k] - np.abs(far / GROWN % (2 * SEAM[k]) - SEAM[k])), BORDER[0], BORDER[1][k])
        row[-more:] = start + (border - start) * np.clip((high - z[-more:]) / (high - low), 0, 1)
        down.append(row)
    # round her body along the cloth, as on the skirt (seen straight from in front, her sides were drawn out in streaks)
    place, girth = (np.concatenate([a, b]) for a, b in zip(round_torso(p[:-more], arm[:-more]), (place, girth)))
    go = np.clip((1.30 - z) / 0.06, 0, 1) * ~arm
    off = np.abs(place)
    across = []
    for k, far in enumerate((off, girth / 2 - off)):
        seam = np.interp(z, HIPS, (SEAM[k], WAIST[k])) * GROWN
        far = seam - np.abs(far % (2 * seam) - seam)
        across.append((p[:, 0] + 0.006 + go * (far * np.sign(place) - p[:, 0] - 0.006)) * (1 - 2 * k))
    facing = np.clip(0.5 - 2.5 * normals(p, q)[:, 1], 0, 1)
    facing += go * (np.clip((girth / 4 - off) / 0.02 + 0.5, 0, 1) - facing)
    both = [np.column_stack([mid + a * px, d]) for mid, a, d in zip((FRONT[0], BACK[0]), across, down)]
    for side, on, far, turned, go in arms:
        for k, uv in enumerate(both):
            outer, inner = (on_edge(edge, 0.985 * far) for edge in ARMS[k, side])
            turned_in = (0.03 + 0.94 * turned)[:, None]
            uv[on] += go[:, None] * (outer * (1 - turned_in) + inner * turned_in - uv[on])
    front, back = both
    uv = [np.column_stack([a[:, 0] / PHOTO[0], 1 - a[:, 1] / PHOTO[1]]) for a in (front, back)]
    return uv[0], uv[1], facing


def round_torso(p, arm):
    """How far each point lies from the middle of her front along the cloth, to her left positive, and how long the
    cloth is round her there: from the outline of each centimetre's slice, without her arms (with them the outline ran
    out along them, and the work on her sides was drawn out in streaks)."""
    rel = p[:, :2] - AXIS
    turn, rad = np.arctan2(rel[:, 1], rel[:, 0]), np.linalg.norm(rel, axis=1)
    band = np.round(p[:, 2] / 0.01).astype(int)
    grid = np.linspace(-np.pi, np.pi, 181)
    place, girth = np.zeros(len(p)), np.ones(len(p))
    for b in np.unique(band):
        k = np.flatnonzero((np.abs(band - b) <= 1) & ~arm)
        if len(k) < 20:
            continue
        o = k[np.argsort(turn[k])]
        line = np.interp(grid, np.concatenate([turn[o] - 2 * np.pi, turn[o], turn[o] + 2 * np.pi]), np.tile(rad[o], 3))
        line = np.convolve(np.concatenate([line[-4:-1], line, line[1:4]]), np.ones(7) / 7, "valid")
        xy = line[:, None] * np.column_stack([np.cos(grid), np.sin(grid)])
        far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
        m = band == b
        at = np.interp(turn[m], grid, far) - np.interp(-np.pi / 2, grid, far)
        place[m], girth[m] = np.where(at > far[-1] / 2, at - far[-1], at), far[-1]
    return place, girth


def gold_work(folder, uv_front, uv_back, facing):
    """How much gold work there is round each point of the cloth, from the photographs (lal_bindalli_doku.py): dense
    work on its padding is stiff, and the velvet folds only between it, at the sides and gores, as on the real one."""
    out = np.zeros(len(facing))
    for side, uv, weight in (("0", uv_front, facing), ("7", uv_back, 1 - facing)):
        img = bpy.data.images.load(f"{folder}/86560_{side}_sirma.png")
        img.colorspace_settings.name = "Non-Color"
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        red = px.reshape(h, w, 4)[: h // 16 * 16, : w // 16 * 16, 0]
        small = red.reshape(h // 16, 16, w // 16, 16).mean((1, 3))  # some seven millimetres a cell
        r_ = np.clip((uv[:, 1] * small.shape[0]).astype(int), 0, small.shape[0] - 1)
        c_ = np.clip((uv[:, 0] * small.shape[1]).astype(int), 0, small.shape[1] - 1)
        out += weight * small[r_, c_]
        bpy.data.images.remove(img)
    return out


def quad_mesh(name, co, q):
    """A new object in the scene from points and quads."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.astype(np.int32).ravel())
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def solid(ob, outer=0.002, friction=15.0):
    """What the cloth falls on."""
    ob.modifiers.new("Carpisma", "COLLISION")
    ob.collision.thickness_outer, ob.collision.cloth_friction, ob.collision.damping = outer, friction, 0.5
    return ob


def soaked(cloth, pin, grow, stiff, frames, quality):
    """The cloth as soaked velvet: heavy, hardly stretching, soft in its folds, catching on her skin as wet cloth does;
    its neckline held, each part let out and stiff as it was cut."""
    held = cloth.vertex_groups.new(name="tutulan")
    # each point's own letting out, as a weight between the most (body) and none
    let = cloth.vertex_groups.new(name="bolluk")
    stiffer = cloth.vertex_groups.new(name="sertlik")
    for group, value in ((held, pin), (let, (LET["body"] - grow) / (LET["body"] - LET["still"])), (stiffer, stiff)):
        level = np.round(np.clip(value, 0, 1) * 32).astype(int)
        for lv in np.unique(level[level > 0]):
            group.add(np.flatnonzero(level == lv).tolist(), lv / 32, "REPLACE")
    sim = cloth.modifiers.new("Kumas", "CLOTH")
    s = sim.settings
    s.quality, s.mass, s.air_damping = quality, 1.8, 0.0  # soaked: more than twice its weight
    s.tension_stiffness = s.compression_stiffness = 70.0  # woven: it hardly stretches, soaked and heavy as it is
    s.shear_stiffness, s.bending_stiffness = 10.0, WEAK  # soft in its folds: narrow and deep where it hangs free
    s.vertex_group_bending, s.bending_stiffness_max = "sertlik", STIFF
    # and the card under the work does not stretch: as elastic as the velvet, the straight bars on her breast ran like wax
    s.vertex_group_structural_stiffness, s.tension_stiffness_max, s.compression_stiffness_max = "sertlik", 300.0, 300.0
    s.shrink_min, s.shrink_max, s.vertex_group_shrink = 1 - LET["body"], 1 - LET["still"], "bolluk"
    s.vertex_group_mass, s.pin_stiffness = "tutulan", 1.0
    c = sim.collision_settings
    c.use_collision, c.distance_min, c.collision_quality, c.use_self_collision = True, 0.0025, 5, True
    c.self_distance_min = 0.002
    sim.point_cache.frame_start, sim.point_cache.frame_end = 1, frames
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    return cloth


def points(ob):
    """An object's points as its modifiers leave them, in the scene."""
    ob = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ob.to_mesh()
    out = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", out)
    ob.to_mesh_clear()
    return out.reshape(-1, 3).astype(np.float64)


def strongest(w):
    """Each point's four strongest bones and their weights, summing to one."""
    top4 = np.argsort(-w, axis=1)[:, :4]
    tw = np.take_along_axis(w, top4, 1)
    return top4.astype(np.int16), (tw / np.maximum(tw.sum(1, keepdims=True), 1e-9)).astype(np.float16)


def outside(rest, body, body_quads, tree=None):
    """The cloth's points brought back out of her where a fast fold was pressed into her: three millimetres off her."""
    tree = tree or tree_of(body)
    bn = normals(body, body_quads)
    found = [tree.find(x) for x in rest]
    j = np.array([f[1] for f in found])
    off = np.einsum("ij,ij->i", rest - body[j], bn[j])
    into = (np.array([f[2] for f in found]) < 0.06) & (off < 0.003)
    return rest + bn[j] * ((0.003 - off) * into)[:, None], int((off[into] < 0).sum())


def main(mesh_npz, face_npz, base_blend, out):
    ob = bpy.data.objects[BODY]
    me = ob.data
    rig = ob.parent
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype(np.float64)
    face = np.load(face_npz)
    co[face["yer"]] = face["co"]  # the hollows of her neck and body filled (lal_yuz_yap.py)
    names, w = weights(ob)
    # her whole body takes minutes to put together and seldom changes: kept beside the gown while its sources are older
    kept = Path(out).with_name("lal_beden_ara.npz")
    if kept.exists() and all(kept.stat().st_mtime > Path(f).stat().st_mtime for f in (mesh_npz, face_npz, base_blend, bpy.data.filepath)):
        d = np.load(kept)
        co3, q3, e3, w3, co1, q1, up, clean1 = (d[f"a{i}"] for i in range(8))
        w3 = w3.astype(np.float32)
    else:
        made = whole_body(base_blend, np.load(mesh_npz)["temiz"].astype(np.float64), co, w)
        np.savez(kept, **{f"a{i}": a.astype(np.float16) if i == 3 else a for i, a in enumerate(made)})
        co3, q3, e3, w3, co1, q1, up, clean1 = made
    co1 = chemise(names, w3[up], co1, q1)
    keep, top = region(rig, names, w3, co3, q3, e3)
    # the neckline a ring of the cloth lower and wider: at the root of her neck it creased up into it
    keep1 = keep[up]
    inside = q1[keep1[q1].all(1)]
    ee = np.sort(np.stack([inside, np.roll(inside, -1, 1)], 2).reshape(-1, 2), 1)
    u, c = np.unique(ee, axis=0, return_counts=True)
    edge_pts = np.unique(u[c == 1])
    keep1[edge_pts[co1[edge_pts, 2] > top - 0.03]] = False
    src, q, e = piece(keep1, q1)
    centre = (np.abs(co1[src, 0] + 0.006) < 0.02) & (co1[src, 1] < -0.03)
    on_rim = np.bincount(q.ravel(), minlength=len(src)) < 4
    top = co1[src][centre & on_rim & (co1[src, 2] > top - 0.05), 2].max()
    w1 = w3[up[src]]
    base, nn = co1[src], normals(co1, q1)[src]
    p = loose(rig, names, w1, base, nn, e)
    # the slit: parted, and opened a finger wide
    q, doubled = slit(q, clean1[src], co1[src, 2], top)
    src, w1, base, nn, p = (np.concatenate([a, a[doubled]]) for a in (src, w1, base, nn, p))
    h = np.clip((p[:, 2] - (top - SLIT)) / SLIT, 0, 1)
    side = np.where(np.arange(len(p)) >= len(p) - len(doubled), -1.0, np.sign(clean1[src, 0]))
    side[side == 0] = 1.0
    wide = (OPEN[1] + (OPEN[0] - OPEN[1]) * h) * np.clip(h * SLIT / 0.03, 0, 1)
    # the cloth beside it cut narrower over five centimetres (with only the edges moved, they ran up against the points
    # beside them, and the edge came out as a rolled lip)
    near = np.clip(1 - np.abs(clean1[src, 0]) / 0.05, 0, 1) * (clean1[src, 1] < 0)
    p[:, 0] += 0.5 * wide * near * side
    p = straight_edges(p, q)
    e = edges_of(q)
    faces_of = np.bincount(q.ravel(), minlength=len(src))
    rim = faces_of < 4  # a point with fewer than four faces round it is on an edge of the cloth
    # held: the whole neckline, round the base of her neck (held only at her shoulders and behind, its front was pulled
    # down by the skirt's weight into a deep V no bindallı has)
    pin = spread((rim & (p[:, 2] > top - 0.025)).astype(float), e, 2)[:, 0] > 0.3
    # the yoke round the neckline is not let out at all: let out against the held neckline
    # it gathered like a peasant blouse's, and a bindallı's neck lies flat
    held = tree_of(p[pin])
    rim_slit = rim & (p[:, 1] < -0.03) & (np.abs(p[:, 0] + 0.006) < 0.05) & (p[:, 2] < top - 0.01)
    slit_edge = tree_of(p[rim_slit])
    from_neck, from_slit = (np.array([t.find(x)[2] for x in p]) for t in (held, slit_edge))
    free = np.minimum.reduce([
        np.clip((from_neck - 0.03) / 0.08, 0, 1),  # the yoke
        np.clip((from_slit - 0.01) / 0.03, 0, 1)])  # the slit's edges
    sleeve = np.clip((summed(names, w1, ("upper_arm", "forearm")) - 0.2) / 0.4, 0, 1)
    grow = LET["still"] + (LET["body"] - LET["still"] + (LET["sleeve"] - LET["body"]) * sleeve) * free
    band = np.clip((BAND + 0.005 - np.minimum(from_neck, from_slit)) / 0.01, 0, 1)
    p, q, w1, more, place, girth = skirt(p, q, w1)
    rel = p[-more:, :2] - AXIS
    base = np.concatenate([base, p[-more:]])
    nn = np.concatenate([nn, np.column_stack([rel / np.linalg.norm(rel, axis=1, keepdims=True), np.zeros(more)])])
    pin, band, rim = (np.concatenate([a, np.zeros(more, a.dtype)]) for a in (pin, band, rim))
    grow = np.concatenate([grow, np.full(more, LET["skirt"])])
    rim[np.bincount(q.ravel(), minlength=len(p)) < 4] = True
    print("BINDALLI kesim", len(p), "nokta (eteği", more, ")", len(q), "yuz; yaka", round(float(top), 4), "; tutulan", int(pin.sum()), flush=True)
    print("BINDALLI etek cevresi: kalcada", round(float(girth[np.argmin(np.abs(p[-more:, 2] - 0.85))]), 2), "m, ucta", round(float(girth[-1]), 2), "m", flush=True)
    arms = on_sleeves(rig, names, w1, p)
    # soaked, the sleeves stick to the outer side of her arms, a hand's breadth of them, and sag and wrinkle from there
    # (held all round, they stood round her arms as padded tubes); their cuffs hold her wrists all round, or they slid up
    # to her elbows as she sat up
    stuck = np.zeros(len(p))
    for _, on, far, turned, _ in arms:
        stuck[on] = np.maximum.reduce([stuck[on], np.clip((0.55 - turned) / 0.2, 0, 1), np.clip((far - 0.88) / 0.05, 0, 1)])
    uv_front, uv_back, facing = printed(p, q, top, rim, summed(names, w1, ("upper_arm", "forearm", "hand")) > 0.35, arms, place, girth)
    # stiff: the faced edges (a centimetre along every edge of the cloth) and the dense gold work
    edges = edges_of(q)
    facing_strip = spread(rim.astype(float), edges, 2)[:, 0] > 0.15
    work = spread(gold_work(str(Path(out).parent / "bindalli"), uv_front, uv_back, facing), edges, 4)[:, 0]
    # and the front panel, solid with work on the real one, stiffer still and as wide as it was cut: let out, it fell
    # into a channel down the middle of her front, where the work lies flattest
    panel = spread((facing > 0.6) * np.clip((0.12 - np.abs(p[:, 0] + 0.006)) / 0.03, 0, 1), edges, 3)[:, 0]
    panel *= np.clip((p[:, 2] - 0.80) / 0.20, 0, 1)  # not on the skirt: soaked, that sinks between her legs
    grow += (LET["still"] - grow) * panel
    hem = facing_strip & (p[:, 2] < 0.40)  # soaked, it falls in folds: as stiff as the cuffs it stood round her ankles
    stiff = np.maximum.reduce([np.where(hem, 0.15, 0.2) * facing_strip, 0.3 * band, 0.10 * np.clip(work * 1.4, 0, 1), 0.7 * panel])
    # the bodice is worked all over and lined: it stands off her, the skirt's work only stiffens its folds a little
    # (at a quarter there too, the skirt lay over her legs as one smooth shell, without a fold; at a twentieth, it slid up off her feet as she sat up)
    stiff = np.maximum(stiff, 0.30 * np.clip(work * 1.4, 0, 1) * np.clip((p[:, 2] - 0.85) / 0.25, 0, 1) * (stuck == 0))
    stiff[:len(sleeve)] = np.maximum(stiff[:len(sleeve)], 0.08 * sleeve)  # velvet on its lining, as heavy there as elsewhere
    print("BINDALLI sertlik: kenar", int(facing_strip.sum()), "; isleme p50/p90", np.round(np.percentile(work, (50, 90)), 2), flush=True)
    # the neckline is held by her chest: with her neck's and shoulders' share of it, it was drawn into a wide scoop as she
    # leaned and reached
    for k in np.flatnonzero([n.startswith(("neck", "head", "clavicle")) for n in names]):
        w1[pin, names.index("chest")] += 0.75 * w1[pin, k]
        w1[pin, k] *= 0.25
    ring, line = corded(p, q, top)
    bone, share = strongest(w1)
    skin_bone, skin_share = strongest(w3[up])
    np.savez_compressed(out, co=p.astype(np.float32), dortgen=q.astype(np.int32), kemik=bone, agirlik=share, adlar=np.array(names), tutulan=pin, yapisan=stuck.astype(np.float32), bolluk=grow.astype(np.float32), sertlik=stiff.astype(np.float32),
                        beden=co1.astype(np.float32), beden_dortgen=q1.astype(np.int32), beden_kemik=skin_bone, beden_agirlik=skin_share,
                        uv_on=uv_front.astype(np.float32), uv_arka=uv_back.astype(np.float32), kordon=ring, kordon_alt=line, on_yuz=facing.astype(np.float32))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    main(*a[:4])
