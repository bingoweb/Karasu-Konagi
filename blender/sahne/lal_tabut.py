"""Lâl in the seventh coffin (docs/ODALAR.md, D7): she lies in it, sits up, and holds out a hand to the visitor.

The coffin stands on the floor, its foot towards -y, and she lies on her back in it, her feet the same way. Her movement
is given by `pose`: one number from 0 (lying) to 1 (sitting up, her hand held out).

    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_tabut.py -- durus <sahne.blend> <folder>
    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_tabut.py -- dusur <lal_bindalli.npz> <lal_tabut_kumas.npz> [last frame]
    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_tabut.py -- kil <sahne.blend> <folder> <lal_tabut_kumas.npz>
    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_tabut.py -- gece <sahne.blend> <folder> <lal_tabut_kumas.npz> [moment ...]

    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_tabut.py -- sac <lal_bindalli.npz> <lal_tabut_kumas.npz> <lal_tabut_sac.npz>

`dusur` lets her gown fall in the coffin and carries it through her rising (blender/sahne/varlik/lal_bindalli_yap.py cuts
it): she lays her hands on herself, lies in it while the coffin's sides close to their place round it, and sits up. `sac`
then lets her hair fall on it (lal_tabut_sac.py); `gece` takes that from beside the gown's file.
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parent / "varlik")]
import lal  # beside this file, found by the line above
import lal_bindalli_yap as gown
import lal_tabut_sac as mane

LIE = (0.035, -0.75, 0.155)  # where her soles' middle comes when she is laid down: her back on the coffin's boards, her
# hips in its middle (she stands with them to one side: laid down so, they pressed the skirt through the boards)
RISE = {"pelvis": 60.0, "spine.01": 12.0, "spine.02": 9.0, "chest": 5.0}  # sitting up: how far each part bends forward
TURN = {"spine.02": 3.0, "chest": 7.0, "neck": 9.0, "head": 16.0}  # and turns to her right, where the visitor stands
UP = {"neck": 1.0, "head": -5.0}  # her chin stays low, and she looks up at him from under her brows (lifted to him, her
# face was a calm portrait's)
TILT = 5.0  # and her head leans a little towards the hand she holds out
# Where each wrist is lying down and sitting up, and how the hand is turned there: which way its fingers point and which
# way its thumb. Lying, her hands rest on her belly (on her lap they pressed the skirt into her thighs, and it stayed
# wrapped round one of them as she rose); sitting, the left lies open on her thigh (closed over the coffin's edge it was
# behind her knee, and what showed of it was a stump) and the right is held out to the visitor, palm up, as one asks for a
# dance: a little short of her reach, so that her elbow stays soft (stretched out as far as it went, and more to her side,
# the arm was a signpost's), and low, so that hand and forearm are one line (raised, it hung off a bent wrist like a
# mannequin's), its fingers a little across his view.
HANDS = {"L": (((0.155, 0.18, 0.325), (-0.75, -0.65, -0.08), (-0.60, 0.75, 0.10)), ((0.10, -0.10, 0.400), (-0.50, -0.86, -0.12), (-0.86, 0.50, 0.0))),
         "R": (((-0.140, 0.17, 0.335), (0.75, -0.65, -0.08), (0.60, 0.75, 0.10)), ((-0.45, -0.05, 0.590), (-0.92, -0.36, -0.16), (-0.36, 0.92, 0.30)))}
# Her fingers, how far each joint is bent, in degrees: at rest a little, the little finger most (straight, they were a
# doll's; bent further, held out palm up, they stood round it like the bars of a cage); and closed
EASY, GRIP = {"index": 5, "middle": 6, "ring": 8, "pinky": 11}, (44, 50, 24)
LIFT = {"R": Vector((-0.02, -0.12, 0.13)), "L": Vector((0.0, 0.0, 0.06))}  # her hands come up off her lap by this much as
# she bends over it
# The coffin of the path (blender/kaba/sapel_yolu.py) inside: half its width from its foot over the shoulders to its head,
# measured, a centimetre in from its bowed boards; the cloth is kept another centimetre off them
INSIDE = ((-0.95, 0.108), (-0.40, 0.176), (0.0, 0.239), (0.38, 0.300), (0.93, 0.175))
UNDER = (0.82, 0.012)  # the petticoat, from her thighs to over her toes
FOLD = (0.150, 0.042)  # it lies in a few thick folds down its length, this far apart and, at her shins, this high: the velvet
# lies over them (left to itself on a smooth ground it only rippled)
KNEE = 0.45  # from her knees it runs straight to her toes: along her shins, the gown drew in to her ankles and flared over her
# feet like a mermaid's tail
PAST = ((-0.02, 0.0), (-0.05, 0.02), (-0.08, 0.055), (-0.11, 0.10), (-0.14, 0.16))  # and past her toes it runs on, so far
# below her soles and back from her toes, down to the boards: ending at them, the gown's hem hung round each foot by itself
SAG, SPREAD = 0.038, (0.14, 0.095)  # its hollow between her legs, and how far out beside them and down it slopes, but no
# nearer the boards than this (caught between the two, the cloth had no room):
ROOM = 0.024
WATER = 0.055  # how deep the black water stands in the coffin
CLINGS = (0.85, 0.95)  # how far the wet sleeves hold to her upper arms and forearms (free, they slid up to her elbows).
# Blender takes the fourth power of it: at 0.45 and 0.70 they hardly held, and her arm came out through its sleeve
QUALITY = 8  # steps in a frame: at 15 the whole rising took 17 minutes for 5 and fell no better
HIGH, BOARDS = 0.314, 0.02  # its sides' height, and its bottom's top
REACH = 0.030  # from INSIDE's ends to the middle of the end boards
# Frames: her hands laid down; then the sides come to their place (closed with her arms still beside her, they caught her
# sleeves against the boards and the cloth was pressed through); she sits up; still.
LAY, CLOSE, RAISE, END = (8, 26), (10, 46), (60, 130), 154
# The visitor stands at her right, on the path; his lantern hangs from his hand before him, a little over the coffin's edge
VISITOR, LAMP, WATTS = (-1.35, -1.75, 1.55), (-0.90, -0.70, 0.66), 26.0
FEET = {"L": -0.050, "R": 0.024}  # laid together, as the dead's are: standing width apart, the left went through a board
KNEES = 0.095  # her feet draw in by this much as she sits, and her knees rise under the gown


def rig():
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def smooth(t, a, b):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def bend(pb, turn):
    """Turn a bone about its head by a rotation given in her own standing frame (z up her body, -y before her)."""
    rest = pb.bone.matrix_local
    head = Matrix.Translation(rest.translation)
    here = pb.parent.matrix @ pb.parent.bone.matrix_local.inverted() if pb.parent else Matrix()
    pb.matrix = here @ head @ turn.to_4x4() @ head.inverted() @ rest
    bpy.context.view_layer.update()


def pose(t, laid=1.0):
    """Her body at t: 0 lying in the coffin, 1 sitting up in it, her right hand held out; laid: 0 her hands held over her, 1
    laid on her."""
    ob = rig()
    b = ob.pose.bones
    for pb in b:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    b["ROOT"].matrix = Matrix.Translation(LIE) @ Matrix.Rotation(-math.pi / 2, 4, "X") @ b["ROOT"].bone.matrix_local
    bpy.context.view_layer.update()
    for s in "LR":
        m = b["IK.foot." + s].matrix.copy()
        m.translation.x += FEET[s]
        m.translation.y += KNEES * smooth(t, 0.2, 0.9)
        m.translation.z = 0.115  # both heels on the boards
        b["IK.foot." + s].matrix = m
    bpy.context.view_layer.update()
    for k, (name, far) in enumerate(RISE.items()):
        go = smooth(t, 0.04 * k, 0.75 + 0.04 * k)
        bend(b[name], turned(TURN.get(name, 0.0) * smooth(t, 0.4, 1.0)) @ Matrix.Rotation(math.radians(far) * go, 3, "X"))
    for name, far in UP.items():
        # her head comes up last, after her shoulders
        sag = 14.0 * smooth(t, 0.1, 0.4) * (1 - smooth(t, 0.5, 0.95))
        bend(b[name], turned(TURN[name] * smooth(t, 0.55, 1.0)) @ Matrix.Rotation(math.radians(sag - far * smooth(t, 0.55, 1.0)), 3, "X")
             @ Matrix.Rotation(math.radians(-TILT * smooth(t, 0.6, 1.0)) * (name == "head"), 3, "Y"))
    for s, (lying, sitting) in HANDS.items():
        go = smooth(t, 0.05, 0.55) if s == "L" else smooth(t, 0.45, 1.0)
        first, last = hand(s, *lying[1:]), hand(s, *sitting[1:])
        turn, at = first.slerp(last, go), Vector(lying[0]).lerp(Vector(sitting[0]), go)
        at += LIFT[s] * (smooth(t, 0.0, 0.30) * (1 - smooth(t, 0.45, 1.0)))  # left lying there, the gown's folds closed over it
        at += Vector((0, 0, 0.24 * (1 - laid)))  # from above, onto the gown: from beside her, her fingers began inside the skirt
        m = turn.to_matrix().to_4x4()
        m.translation = at
        b["IK.hand." + s].matrix = m
        bpy.context.view_layer.update()
        fingers(s, 0.12 * smooth(t, 0.35, 0.62) if s == "L" else -0.12 * smooth(t, 0.5, 1.0))  # the hand she offers opens


def fingers(s, grip):
    """Her fingers bent from the hand on, from at rest (0) to closed (1)."""
    b = rig().pose.bones
    rest = rig().data.bones
    across = (rest["index.01." + s].head_local - rest["pinky.01." + s].head_local).normalized()
    # to the side of the hand its thumb lies on
    out = (rest["middle.01." + s].head_local - rest["hand." + s].head_local).normalized()
    if across.cross(out).dot(rest["thumb.03." + s].tail_local - rest["index.01." + s].head_local) < 0:
        across = -across
    for name, easy in EASY.items():
        for k, closed in enumerate(GRIP, 1):
            bend(b[f"{name}.0{k}.{s}"], Matrix.Rotation(math.radians(easy + (closed - easy) * grip), 3, across))


def turned(degrees):
    """A turn to her right."""
    return Matrix.Rotation(-math.radians(degrees), 3, "Z")


def frame(way, thumb):
    """The rotation whose axes are the fingers' way and, square to it, the thumb's."""
    way = Vector(way).normalized()
    thumb = Vector(thumb)
    thumb = (thumb - way * thumb.dot(way)).normalized()
    return Matrix((way, thumb, way.cross(thumb))).transposed()


def hand(s, way, thumb):
    """The hand control's rotation that points the fingers one way and the thumb another."""
    bones = rig().data.bones
    mine = bones["hand." + s]
    first, last = (bones[f"{n}.01.{s}"].head_local for n in ("index", "pinky"))
    rest = frame(mine.tail_local - mine.head_local, first - last)
    return (frame(way, thumb) @ rest.inverted() @ bones["IK.hand." + s].matrix_local.to_3x3()).to_quaternion()


def walls():
    """The coffin for the cloth: its sides and ends as thick boards, wide open at first, and its bottom, low at first;
    both come to their place round her while she lies still, and bring the wide skirt in with them."""
    ring = [(-w, y) for y, w in INSIDE] + [(w, y) for y, w in reversed(INSIDE)]
    pts, quads = [], []
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        along = Vector((x1 - x0, y1 - y0)).normalized()
        out = Vector((-along.y, along.x)) * 0.20
        if out.dot(Vector((x0 + x1, y0 + y1))) < 0:
            out = -out
        n = len(pts)
        pts += [(x, y, z) for z in (-0.2, HIGH) for x, y in ((x0, y0), (x1, y1), (x1 + out.x, y1 + out.y), (x0 + out.x, y0 + out.y))]
        quads += [(n + a, n + b, n + c, n + d) for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    side = gown.solid(gown.quad_mesh("TABUT_yanlar", np.array(pts), np.array(quads)), outer=0.010)
    bottom = gown.solid(gown.quad_mesh("TABUT_dip", np.array([(x, y, z) for z in (-0.08, 0.0) for x, y in ((-0.8, -1.3), (0.8, -1.3), (0.8, 1.3), (-0.8, 1.3))]),
                                       np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])), friction=20.0)
    for ob in (side, bottom):  # their faces outward, whichever way round each board was laid
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
    for f in range(1, CLOSE[1] + 1):
        go = smooth(f, *CLOSE)
        side.scale.x, bottom.location.z = 2.8 - 1.8 * go, -0.16 + (BOARDS + 0.16) * go
        side.keyframe_insert("scale", frame=f)
        bottom.keyframe_insert("location", frame=f)
    return side, bottom


def moves():
    """Her whole movement as keys on her bones, frame by frame."""
    ob = rig()
    ob.animation_data_clear()
    used = ["ROOT", *RISE, *UP, *(f"IK.{part}.{s}" for part in ("hand", "foot") for s in "LR"), *(f"{n}.0{k}.{s}" for n in EASY for k in (1, 2, 3) for s in "LR")]
    for f in range(1, END + 1):
        pose(min(max((f - RAISE[0]) / (RAISE[1] - RAISE[0]), 0.0), 1.0), smooth(f, *LAY))
        for n in used:
            pb = ob.pose.bones[n]
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_euler" if len(pb.rotation_mode) == 3 and pb.rotation_mode != "QUATERNION" else "rotation_quaternion", frame=f)


def carried(name, co, q, bones, share, names):
    """An object whose points follow her bones as her skin does: with its volume kept (without that, her bent thighs came
    over a centimetre through the body the cloth fell on)."""
    ob = gown.quad_mesh(name, co.astype(np.float64), q)
    level = np.round(share.astype(np.float32) * 64).astype(int)
    for i in np.unique(bones[level > 0]):
        g = ob.vertex_groups.new(name=str(names[i]))
        for k in range(bones.shape[1]):
            for lv in np.unique(level[(bones[:, k] == i) & (level[:, k] > 0), k]):
                g.add(np.flatnonzero((bones[:, k] == i) & (level[:, k] == lv)).tolist(), lv / 64, "ADD")
    bend = ob.modifiers.new("Kemik", "ARMATURE")
    bend.object, bend.use_deform_preserve_volume = rig(), True
    return ob


def underskirt(d):
    """The skirt of her chemise and the petticoat under the gown, as the gown finds them: soaked and flattened, bridging
    her legs with a shallow hollow between them and sloping off to the boards on both sides. Without them the gown sank
    between her legs to the coffin's bottom and read as trousers. A sheet in front of her legs, moved by the bones of the
    leg beside it."""
    co, names = d["beden"].astype(np.float64), [str(n) for n in d["adlar"]]
    share = d["beden_agirlik"].astype(np.float32)
    leg = {s: (share * np.isin(d["beden_kemik"], [i for i, n in enumerate(names) if n.startswith(("thigh", "shin", "foot", "toes")) and n.endswith("." + s)])).sum(1) > 0.5 for s in "LR"}
    rows, bones, weight = [], [], []
    for z in np.arange(UNDER[0], UNDER[1], -0.02):
        crest = {}
        for s, k in leg.items():
            k = np.flatnonzero(k & (np.abs(co[:, 2] - z) < 0.012))
            half, mid = np.ptp(co[k, 0]) / 2, (co[k, 0].max() + co[k, 0].min()) / 2
            front = k[np.argmin(co[k, 1] + 0.5 * np.abs(co[k, 0] - mid))]  # the point of her skin that lends its bones
            crest[s] = (mid, half, co[k, 1].min(), front)
        (xl, hl, yl, il), (xr, hr, yr, ir) = crest["L"], crest["R"]
        row = [(xl + hl + SPREAD[0], yl + SPREAD[1], 1), (xl + hl + 0.3 * SPREAD[0], yl + 0.45 * SPREAD[1], 1), (xl + 0.6 * hl, yl + 0.008, 1)]
        for t in np.linspace(0, 1, 9):  # from the front of one leg over to the other
            row.append((xl + (xr - xl) * t, yl + (yr - yl) * t + SAG * min(z / 0.45, 1.0) * np.sin(np.pi * t) ** 2, 1 - t))
        row += [(xr - 0.6 * hr, yr + 0.008, 0), (xr - hr - 0.3 * SPREAD[0], yr + 0.45 * SPREAD[1], 0), (xr - hr - SPREAD[0], yr + SPREAD[1], 0)]
        x, y, t = np.array(row).T
        fine = np.linspace(0, len(row) - 1, 57)
        x, y, t = (np.interp(fine, np.arange(len(row)), v) for v in (x, y, t))
        wave = np.sin(2 * np.pi * x / FOLD[0] + 1.3 * np.sin(11 * x + 1) + 0.8 * np.sin(5 * z)) * 0.5 + 0.5
        y -= 0.004 + FOLD[1] * min(max((0.74 - z) / 0.35, 0.0), 1.0) * wave ** 1.4 * (0.75 + 0.25 * np.sin(17 * x + 2))
        rows.append(np.column_stack([x, y, np.full(len(x), z)]))
        bones.append(np.tile(np.concatenate([d["beden_kemik"][il], d["beden_kemik"][ir]]), (len(x), 1)))
        weight.append(np.concatenate([share[il] * t[:, None], share[ir] * (1 - t[:, None])], 1))
    knee = next(row for row in rows if row[0, 2] < KNEE + 0.02)
    for row in rows:
        if row[0, 2] < KNEE:
            t = (KNEE - row[0, 2]) / (KNEE - rows[-1][0, 2])
            row[:, 1] = np.minimum(row[:, 1], (1 - t) * knee[:, 1] + t * rows[-1][:, 1])
    toes = rows[-1]
    for z, back in PAST:
        rows.append(np.column_stack([toes[:, 0], toes[:, 1] + back, np.full(len(toes), z)]))
        bones.append(bones[-1])
        weight.append(weight[-1])
    n, m = len(rows), len(rows[0])
    at = np.arange(n * m).reshape(n, m)
    q = np.stack([at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]], -1).reshape(-1, 4)
    pts = np.array(rows).reshape(-1, 3)
    if np.cross(pts[q[0, 1]] - pts[q[0, 0]], pts[q[0, 3]] - pts[q[0, 0]])[1] > 0:  # facing out, in front of her
        q = q[:, ::-1]
    return carried("LAL_ic_etek", pts, q, np.array(bones).reshape(n * m, -1), np.array(weight).reshape(n * m, -1), d["adlar"])


def let_fall(cut, out, last=END):
    """The gown let fall round her in the coffin and carried through her rising; every frame's points are kept."""
    d = np.load(cut)
    t0 = time.time()
    sc = bpy.context.scene
    for ob in sc.objects:
        ob.hide_viewport = ob is not rig()
    moves()
    walls()
    skin = gown.solid(carried("LAL_carpisma", d["beden"], d["beden_dortgen"], d["beden_kemik"], d["beden_agirlik"], d["adlar"]), friction=40.0)  # wet, it holds
    # to her skin: sliding, the folds over her legs ran down to the bottom of the coffin, and what was left lay tight on them
    under = underskirt(d)
    # it fills the coffin from board to board as she lies: narrower, the gown fell off beside her legs and drew in to her
    # ankles like a mermaid's tail
    sc.frame_set(CLOSE[1])
    lain = gown.points(under)
    over = np.abs(lain[:, 0]) - (np.interp(lain[:, 1], *zip(*INSIDE)) - ROOM)
    rest = np.array([v.co for v in under.data.vertices])
    rest[:, 0] -= np.sign(lain[:, 0]) * np.maximum(over, 0)
    under.data.vertices.foreach_set("co", rest.astype(np.float32).ravel())
    under.data.update()
    sc.frame_set(1)
    print("KUMAS ic etek: tahtaya sigdirilan", int((over > 0).sum()), "/", len(over), "en cok mm", round(float(over.max()) * 1000), flush=True)
    gown.solid(under, friction=40.0)
    upper, fore = ((d["agirlik"].astype(np.float32) * np.isin(d["kemik"], [i for i, n in enumerate(d["adlar"]) if str(n).startswith(part)])).sum(1) for part in ("upper_arm", "forearm"))
    held = np.maximum(d["tutulan"], (CLINGS[0] * upper + CLINGS[1] * fore) * np.clip((upper + fore - 0.4) / 0.4, 0, 1) * d["yapisan"])
    # her cuffs hang free: held to her bones as the rest of the sleeve is, each stood round her wrist as a hoop
    for s in "LR":
        fore_arm = rig().data.bones["forearm." + s]
        to_hand = np.array(fore_arm.tail_local - fore_arm.head_local)
        along = (d["co"] - np.array(fore_arm.head_local)) @ to_hand / (to_hand @ to_hand)
        held *= np.where(np.sign(d["co"][:, 0]) == np.sign(to_hand[0]), np.clip((0.86 - along) / 0.22, 0, 1), 1)
    cloth = carried("LAL_kumas", d["co"], d["dortgen"], d["kemik"], d["agirlik"], d["adlar"])
    gown.soaked(cloth, held, d["bolluk"], d["sertlik"], last, QUALITY)
    # it settles on her before it weighs on her: dropped at its full weight it fell a metre a second and sank into her
    weight = cloth.modifiers["Kumas"].settings.effector_weights
    for f in range(1, CLOSE[1] + 1):
        weight.gravity = 0.06 + 0.94 * smooth(f, 18, CLOSE[1])
        weight.keyframe_insert("gravity", frame=f)
    print("KUMAS hazir", round(time.time() - t0), "s", flush=True)
    arm = np.flatnonzero(upper + fore > 0.8)
    follows = carried("LAL_yen", d["co"], d["dortgen"], d["kemik"], d["agirlik"], d["adlar"])  # where her bones alone take it
    kept = []
    for f in range(1, last + 1):
        sc.frame_set(f)
        now = gown.points(cloth)
        if f >= CLOSE[1]:
            now, into = gown.outside(now, gown.points(skin), d["beden_dortgen"])
        kept.append(now.astype(np.float32))
        if f % 10 == 0 or f == last:
            step = np.linalg.norm(kept[-1] - kept[-2], axis=1) * 1000
            print("KUMAS", f, round(time.time() - t0), "s; kare basina mm p50/p99/max", np.round(np.percentile(step, (50, 99, 100)), 1), "en alt", round(float(kept[-1][:, 2].min()), 3), "tene giren", into if f >= CLOSE[1] else "-", "yen kaymasi mm p50/p99", np.round(np.percentile(np.linalg.norm(now[arm] - gown.points(follows)[arm], axis=1) * 1000, (50, 99))), flush=True)
    np.savez_compressed(out, co=np.array(kept[CLOSE[1] - 1:]), ilk=CLOSE[1])


def coffin(path):
    """The seventh coffin of the path as it stands there, wet from the lake, its foot towards -y, set on the floor."""
    with bpy.data.libraries.load(str(Path(path).resolve())) as (_, into):
        into.objects = ["SAPEL_tabut_7"]
    ob = into.objects[0]
    ob.parent = None
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = Matrix.Rotation(-math.pi / 2, 4, "Z")
    return ob


def clay(name, colour):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    n.inputs["Base Color"].default_value, n.inputs["Roughness"].default_value = (*colour, 1), 0.7
    return mat


def look(name, at, to, lens):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.data.lens, cam.location = lens, at
    cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    return cam


def worn(fallen):
    """The gown anew, as it is cut now, and the fallen gown's points for every frame; they place it, not her bones."""
    bpy.data.objects.remove(bpy.data.objects["LAL_bindalli"])
    lal.gown()
    dress = bpy.data.objects["LAL_bindalli"]
    dress.modifiers.remove(dress.modifiers["Kemik"])
    return np.load(fallen)


def wear(d, t):
    """The gown as it lies on her at this moment of her rising; False when the fall was not carried so far."""
    f = round(RAISE[0] + t * (RAISE[1] - RAISE[0])) - int(d["ilk"])
    if f >= len(d["co"]):
        return False
    me = bpy.data.objects["LAL_bindalli"].data
    me.vertices.foreach_set("co", d["co"][-1 if t == 1 else f].ravel())
    me.update()
    lal.cord(me)
    return True


def head_at():
    """Where her head has carried what was combed on it as she stood, as a 4 x 4 matrix."""
    b = rig().pose.bones["head"]
    return np.array(rig().matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ rig().matrix_world.inverted())


def in_coffin(p, below):
    """Hair's points kept off the coffin's sides, and up on the black water in it, or, under her back, on the boards."""
    p = p.copy()
    p[..., 2] = np.maximum(p[..., 2], np.where(np.abs(p[..., 0]) < 0.35, BOARDS + np.where(below, 0.002, WATER + 0.001), -1))
    low = p[..., 2] < HIGH
    side = np.interp(p[..., 1], *zip(*INSIDE)) - 0.012
    p[..., 0] = np.where(low, np.clip(p[..., 0], -side, side), p[..., 0])
    p[..., 1] = np.where(low, np.clip(p[..., 1], INSIDE[0][0] + 0.02, INSIDE[-1][0] - 0.02), p[..., 1])
    return p


def let_hair(cut, fallen, out):
    """Her hair let fall over her skin and the fallen gown, through her whole rising."""
    d, f, sc = np.load(cut), np.load(fallen), bpy.context.scene
    path = np.load(lal.source() / "models/lal_rig/lal_sac.npz")["yol"].astype(float)
    cloth, first = f["co"], int(f["ilk"])
    for ob in sc.objects:
        ob.hide_viewport = ob is not rig()
    moves()
    skin = carried("LAL_carpisma", d["beden"], d["beden_dortgen"], d["beden_kemik"], d["beden_agirlik"], d["adlar"])
    # her upper body alone: no hair reaches her legs
    high = d["beden_dortgen"][(d["beden"][d["beden_dortgen"]][..., 2] > 0.75).all(1)]
    frames = list(range(first, first + len(cloth)))
    t0, heads, skins = time.time(), {}, {}

    def at(f):
        if f not in heads:
            sc.frame_set(int(f), subframe=f - int(f))
            heads[f], skins[f] = head_at(), gown.points(skin)
        return heads[f]

    def dress(f):
        i = f - first
        a, b = cloth[int(i)], cloth[min(int(i) + 1, len(cloth) - 1)]
        return a + (b - a) * (i - int(i))

    last = {}

    def grounds(f, before):
        at(f)
        if last.get("f") != f or before is not None:
            was = f if before is None else before
            at(was)
            last["f"], last["g"] = f, [mane.Ground(skins[f], high, skins[was]), mane.Ground(dress(f), d["dortgen"], dress(was))]
            for old in [x for x in skins if x < was]:
                del skins[old]
        return last["g"]

    lines = mane.fall(path, at, grounds, frames, in_coffin)
    np.savez_compressed(out, yol=lines, ilk=first)
    print("SAC bitti", round(time.time() - t0), "s", flush=True)


def lay_hair(cut, d, lines, t):
    """Every hair of hers where it lies at this moment."""
    f = round(RAISE[0] + t * (RAISE[1] - RAISE[0])) - int(d["ilk"])
    f = -1 if t == 1 else f
    sac = np.load(lal.source() / "models/lal_rig/lal_sac.npz")
    dress = mane.Ground(d["co"][f].astype(float), cut["dortgen"])
    # nor in her: a lock that ran under the skin of her throat came out of it again further down, as out of a wound. Up to
    # her cheeks only, above them the hair grows
    skin = carried("LAL_ten_altlik", cut["beden"], cut["beden_dortgen"], cut["beden_kemik"], cut["beden_agirlik"], cut["adlar"])
    bpy.context.view_layer.update()
    high = cut["beden"][cut["beden_dortgen"]][..., 2]
    skin_at = mane.Ground(gown.points(skin), cut["beden_dortgen"][(high > 0.75).all(1) & (high < 1.50).all(1)])
    bpy.data.objects.remove(skin)
    mane.put("LAL_sac", mane.follow(sac["sac"], sac["yol"].astype(float), lines["yol"][f], head_at()[:3, :3], [skin_at, dress]))


def bottom():
    """The outline of the coffin's inside, drawn out under its boards: at the head a strip of nothing showed between."""
    wide = [(y + REACH * ((k == len(INSIDE) - 1) - (k == 0)), w + 0.010) for k, (y, w) in enumerate(INSIDE)]
    return [(-w, y) for y, w in wide] + [(w, y) for y, w in reversed(wide)]


def black_water():
    """The lake's black water standing in the bottom of the coffin: her gown's edges lie in it."""
    half = bottom()
    n = len(half)
    ob = gown.quad_mesh("LAL_su", np.array([(x, y, BOARDS + WATER) for x, y in half]), np.array([(i, n - 1 - i, n - 2 - i, i + 1) for i in range(n // 2 - 1)]))
    mat = bpy.data.materials.new("LAL_kara_su")
    nt, make = lal._nodes(mat)
    ripple = make("TexNoise", {"Vector": make("TexCoord").outputs["Object"], "Scale": 9.0, "Detail": 3.0}).outputs["Fac"]
    water = make("BsdfPrincipled", {"Base Color": (0.0022, 0.0024, 0.0020, 1), "Roughness": 0.04, "IOR": 1.33,
                                    "Normal": make("Bump", {"Strength": 0.25, "Distance": 0.004, "Height": ripple}).outputs["Normal"]})
    nt.links.new(water.outputs["BSDF"], make("OutputMaterial").inputs["Surface"])
    ob.data.materials.append(mat)


def night(folder, box, fallen, moments):
    """As the visitor sees her: by his lantern, the fog behind her. A moment with a y after it: her face, from as near as
    he comes; with a k, at half the size, for a trial."""
    sc = bpy.context.scene
    lal.light()
    # the backdrop her file came with is hidden in the window alone: it lay through the coffin, a brown sheet beside her head
    for name in ("LAL_fener", "LAL_gece", "Fon"):
        bpy.data.objects.remove(bpy.data.objects[name])
    # as wide as the lantern's lit glass: as small as its flame, it cut her face in two with the shadow of her nose
    lal.lamp("LAL_fener", LAMP, (0.0, 0.0, 0.70), WATTS, 0.13, (1.0, 0.74, 0.50)).visible_camera = False
    lal.lamp("LAL_gece", (-1.60, -1.60, 2.40), (0.0, 0.0, 0.50), 5.0, 2.5, (0.62, 0.75, 1.0))
    lal.spark(LAMP, (0.0, 0.0, 0.90))
    # the coffin came without its bottom; the ground under it dark, as wet earth is
    for name, size, z, mat in (("LAL_dip", 1, BOARDS - 0.004, box.data.materials[0]), ("LAL_yer", 12, -0.002, clay("LAL_toprak", (0.012, 0.010, 0.008)))):
        half = [(x * size, y * size) for x, y in bottom()]
        n = len(half)
        ob = gown.quad_mesh(name, np.array([(x, y, z) for x, y in half], float), np.array([(i, n - 1 - i, n - 2 - i, i + 1) for i in range(n // 2 - 1)]))
        ob.data.materials.append(mat)
    black_water()
    d = worn(fallen)
    cut, lines = np.load(Path(fallen).with_name("lal_bindalli.npz")), np.load(Path(fallen).with_name("lal_tabut_sac.npz"))
    cam = look("KAM_ziyaretci", VISITOR, (0.0, -0.02, 0.50), 50)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device, cy.samples, cy.use_adaptive_sampling, cy.adaptive_threshold = "CPU", 48, True, 0.02
    cy.use_denoising, cy.denoiser = True, "OPENIMAGEDENOISE"
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "None", 0.0
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGB"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1400, 1400, 100
    for m in moments:
        t = float(m.rstrip("yk"))
        pose(t)
        sc.render.resolution_percentage = 50 if "k" in m else 100
        if "y" in m:
            face = rig().matrix_world @ rig().pose.bones["head"].matrix @ Vector((0, 0.075, 0))
            sc.camera = look("KAM_yuz", face + (Vector(VISITOR) - face).normalized() * 0.95, face, 85)
        else:
            sc.camera = cam
        lal.mood(sc.camera)
        if not wear(d, t):
            raise SystemExit(f"the gown was not carried as far as {t}")
        lay_hair(cut, d, lines, t)
        t0 = time.time()
        sc.render.filepath = str(Path(folder) / f"gece_{int(t * 100):03d}{'_yuz' if 'y' in m else ''}.png")
        bpy.ops.render.render(write_still=True)
        print("GECE", t, round(time.time() - t0), "s", flush=True)
    return d, cut, lines


def study(folder, box, fallen=None):
    """In clay: the pose alone, the gown on her as her bones carry it, or with the fallen gown (dusur) at each moment."""
    sc = bpy.context.scene
    skin, wood, cloth = clay("ETUT_ten", (0.30, 0.24, 0.20)), clay("ETUT_tahta", (0.10, 0.08, 0.06)), clay("ETUT_keten", (0.42, 0.41, 0.38))
    d = worn(fallen) if fallen else None
    for ob in sc.objects:
        dress = ob.name == "LAL_bindalli"
        ob.hide_render = not (dress or ob is box or "Anatomi" in ob.name)
        if dress or "Anatomi" in ob.name:
            ob.data.materials.clear()
            ob.data.materials.append(cloth if dress else skin)
    box.data.materials.clear()
    box.data.materials.append(wood)
    for name, turn, power in (("ETUT_gun", (1.25, 0.0, -1.9), 2.2), ("ETUT_dolgu", (0.6, 0.0, 0.9), 0.25)):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        sun.data.energy, sun.rotation_euler = power, turn
        sc.collection.objects.link(sun)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1000, 1000, 100
    sc.view_settings.exposure = 0.0
    cams = {"ziyaretci": look("ETUT_z", VISITOR, (0.0, -0.05, 0.42), 45), "yan": look("ETUT_y", (-0.75, -0.75, 1.55), (0.0, 0.12, 0.38), 38)}
    for t in (0.0, 0.5, 1.0):
        pose(t)
        if fallen and not wear(d, t):
            break
        b = rig().pose.bones
        print("ETUT", t, {n: [round(v, 3) for v in b[n].head] for n in ("pelvis", "chest", "head", "hand.L", "hand.R", "shin.L", "foot.L")}, flush=True)
        for view, cam in cams.items():
            sc.camera = cam
            sc.render.filepath = str(Path(folder) / f"durus_{view}_{int(t * 100):03d}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    rig().animation_data_clear()
    if a[0] == "dusur":
        let_fall(a[1], a[2], int(a[3]) if len(a) > 3 else END)
    elif a[0] == "sac":
        let_hair(*a[1:4])
    elif a[0] == "gece":
        night(a[2], coffin(a[1]), a[3], a[4:] or ["0", "0.5", "1"])
    else:
        study(a[2], coffin(a[1]), a[3] if a[0] == "kil" else None)
