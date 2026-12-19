"""D4: the dry-stone wall round the garden, run after arka.py in the same namespace; it takes the place of the rough
boxes DUVAR_*.

Laid without mortar by the Ağa's men and never mended since: it leans, sags and wanders, in places it has come down
and its stones lie in the grass on both sides. Moss has taken the top. The forest side at the back has no wall at all.
DUVAR_tas is the faces, DUVAR_harpusta_* the loose stones along the top, DUVAR_dokuk_* the fallen ones.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

HIGH, THICK = 0.92, 0.52
STONE = 2.26  # metres the scan covers


def wall_lines():
    x0, x1, y0, y1 = TERRACE
    return {"on_bati": [(GATE_X - 1.0, y0 + 0.35), (x0 + 0.45, y0 + 0.35)],
            "bati": [(x0 + 0.45, y0 + 0.35), (x0 + 0.45, y1 - 1.0)],
            "on_dogu": [(GATE_X + 1.0, y0 + 0.35), (x1 - 0.45, y0 + 0.35)],
            "dogu": [(x1 - 0.45, y0 + 0.35), (x1 - 0.45, y1 - 1.0)]}


def wall_material():
    m = new_material("DUVAR_tas")
    nt = m.node_tree
    rock = scan_nodes(m, "rock_wall_05/rock_wall_05", "4k", uv="tas")
    moss = scan_nodes(m, "moss_002/Moss002_2K-JPG", "2k", size=0.9, box=True,
                      files={"diff": "Color.jpg", "rough": "Roughness.jpg", "nor_gl": "NormalGL.jpg", "disp": "Displacement.jpg"})
    stone = surface(nt, rock, tinted(nt, rock["diff"], (0.34, 0.35, 0.36)), 1.0, 0.25, uv="tas")
    green = surface(nt, moss, tinted(nt, moss["diff"], (0.16, 0.18, 0.15)), 1.0, 0.1, bump=0.02)
    nt.links.new(blend(nt, "yosun", stone, green), nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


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


def build_wall():
    col = bpy.data.collections.get("D4_duvar") or sub(bpy.data.collections["KABA_DIS"], "D4_duvar")
    for o in list(col.objects):
        bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o.name.startswith("DUVAR_") and len(o.data.polygons) == 6]:
        bpy.data.objects.remove(o)
    relief_ = scan(LIB / "materials/rock_wall_05/rock_wall_05_disp_4k.png", STONE, 1024)
    stone, caps = wall_material(), cap_stones()
    laid = 0
    for k, (name, (a, b)) in enumerate(wall_lines().items()):
        a, b = Vector(a), Vector(b)
        long, d = (b - a).length, (b - a).normalized()
        side = Vector((-d.y, d.x))
        rnd = random.Random(f"{SEED}-duvar-{name}")
        falls = [(rnd.uniform(0.08, 0.92) * long, rnd.uniform(0.9, 2.2), rnd.uniform(0.35, 0.8)) for _ in range(round(long / 14))]

        def high(s):
            """How tall it still stands: sagging everywhere, down to half where it has fallen."""
            h = HIGH * (1 + 0.34 * drift(s * 0.35, np.full(np.shape(s), 3.0 + k), 61, 3))
            for at, wide, deep in falls:
                h = h * (1 - deep * np.exp(-np.abs((s - at) / wide) ** 2.4))
            return np.maximum(h, 0.16)

        step = 0.028
        S = np.linspace(0, long, round(long / step) + 1)
        H = high(S)
        bend = 0.20 * drift(S * 0.16, np.full(S.shape, 9.0 + k), 62, 3)
        lean = 0.16 * drift(S * 0.22, np.full(S.shape, 5.0 + k), 63, 2)
        rows = round(HIGH * 1.1 / step)
        # up one face, over the top, down the other: w is across the wall, the run along the profile feeds the scan
        t = np.concatenate([np.linspace(0, 1, rows), np.full(round(THICK / step), 1.0), np.linspace(1, 0, rows)])
        over = np.concatenate([np.full(rows, 0.5), np.linspace(0.5, -0.5, round(THICK / step) + 2)[1:-1], np.full(rows, -0.5)])
        T, Sg = np.meshgrid(t, S, indexing="ij")
        O = np.meshgrid(over, S, indexing="ij")[0]
        z = T * H[None] - 0.12 * (1 - T)
        width = THICK * (1.12 - 0.26 * T)
        u = Sg + 5.3 * k + (O < 0) * 1.1
        v = np.where(np.abs(O) >= 0.5, z, z + (0.5 - np.abs(O)) * THICK * np.sign(O)) + (O < 0) * 0.7
        bump = 0.085 * relief_(u, v) + 0.05 * drift(Sg * 1.3, v * 1.6, 64, 3)
        out = O * 2
        flat = np.abs(O) < 0.5  # the top bulges up, the faces out
        w = O * width + np.where(flat, 0, out * bump) + bend[None] + lean[None] * T
        zz = z + np.where(flat, bump, 0)
        x, y = a.x + d.x * Sg + side.x * w, a.y + d.y * Sg + side.y * w
        ground = yard_at(x, y)
        moss = np.clip(0.9 * T ** 3 + 1.3 * drift(Sg * 0.5, v * 0.9, 66, 4) + 0.15 * flat, 0, 1)
        n = len(S)
        np_mesh(f"DUVAR_{name}", col, np.stack([x, y, ground + zz], -1).reshape(-1, 3), grid_quads(len(t), n), [stone],
                point={"yosun": moss}, uvs={"tas": np.stack([u, v], -1).reshape(-1, 2) / STONE})

        def put(kind, s, w_, z_, size, flat_=True):
            nonlocal laid
            p = a + d * s + side * w_
            ob = bpy.data.objects.new(f"DUVAR_{kind}_{laid:04d}", rnd.choice(caps))
            ob.location = (p.x, p.y, z_)
            ob.rotation_euler = (rnd.gauss(0, 0.18), rnd.gauss(0, 0.18), math.atan2(d.y, d.x) + (rnd.gauss(0, 0.5) if flat_ else rnd.uniform(0, 6.283)))
            ob.scale = (size, size * rnd.uniform(0.85, 1.2), size * rnd.uniform(0.8, 1.15))
            col.objects.link(ob)
            laid += 1
            return ob

        at = lambda s, arr: float(np.interp(s, S, arr))
        s = 0.1
        while s < long - 0.1:  # loose stones along the top, here and there one missing
            size = rnd.uniform(0.26, 0.50)
            for w_ in ((-0.13, 0.13) if size < 0.34 else (rnd.uniform(-0.05, 0.05),)):
                p = a + d * s + side * w_
                if rnd.random() < 0.90:
                    put("harpusta", s, w_ + at(s, bend) + at(s, lean), float(yard_at(np.float64(p.x), np.float64(p.y))) + at(s, H) + size * 0.16, size)
            s += size * rnd.uniform(0.72, 0.95)
        for at_, wide, deep in falls:
            for _ in range(round(26 * deep * wide)):
                w_ = rnd.choice((-1, 1)) * (THICK / 2 + abs(rnd.gauss(0, 0.45)))
                s, size = at_ + rnd.gauss(0, wide * 0.7), rnd.uniform(0.16, 0.42)
                p = a + d * s + side * w_
                if not (TERRACE[0] < p.x < TERRACE[1] and TERRACE[2] < p.y < TERRACE[3]):
                    continue
                put("dokuk", s, w_, float(yard_at(np.float64(p.x), np.float64(p.y))) + size * 0.10, size, False)
    print("DUVAR tas", laid, flush=True)
