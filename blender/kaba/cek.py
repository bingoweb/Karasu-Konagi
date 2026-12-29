"""Builds the scene in a Blender of its own, without a window, so a crash never takes the open one. bakis.py and, for the shore, kiyi.py draw it.

blender -b <base>.blend -P blender/kaba/cek.py -- kur <out.blend>
blender -b <base>.blend -P blender/kaba/cek.py -- hafif <out.blend>      the house without the road and the clearing, to work on
blender -b <out.blend> -P blender/kaba/cek.py -- arka <out.blend> [duvar]  one step or more into a built scene
"""
import importlib
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent


def share_textures():
    """Each LOD of a tree is appended with its own copy of the same files; together with 8K maps on twigs they
    filled the graphics memory and took Blender down (2026-12-18). One copy of each file is enough."""
    first, gone = {}, 0
    for im in list(bpy.data.images):
        if im.source != "FILE" or not im.filepath:
            continue
        key = (Path(bpy.path.abspath(im.filepath, library=im.library)).resolve(), im.colorspace_settings.name, im.alpha_mode)
        if key in first:
            im.user_remap(first[key])
            bpy.data.images.remove(im)
            gone += 1
        else:
            first[key] = im
    small = 0
    for im in first.values():
        if max(im.size) > 4096 and "/models/" in Path(bpy.path.abspath(im.filepath)).as_posix():
            im.scale(*(round(s * 4096 / max(im.size)) for s in im.size))  # a branch as thick as a finger
            im.pack()
            small += 1
    print("DOKU ortak:", gone, "kopya silindi,", small, "kucultuldu", flush=True)


STEPS = {"dis": "build", "gece": "build_night", "orman": "build_forest", "yol": "build_road", "oluler": "build_dead", "dilek": "build_wish",
         "taban": "build_floor", "ev": "build_house", "arka": "build_back", "duvar": "build_wall", "sapel_yolu": "build_chapel_path",
         "otur": "seat_wood", "kiyi": "build_shore"}


def build(out, steps=tuple(STEPS), **extra):
    """Every file is read, only the named steps are built: later ones use what earlier ones define."""
    g = {"HERE": HERE, "KABA_KOK": str(HERE), "KABA_TEK": False, "__name__": "kaba", **extra}
    for name, call in STEPS.items():
        t = time.time()
        if name == "otur":  # a module of its own: it shares no names with the builders
            g[call] = importlib.import_module("kaba.otur").seat_wood
        else:
            exec(compile((HERE / f"{name}.py").read_text(encoding="utf-8"), name, "exec"), g)
        if name == "dis" and name not in steps:  # the scene is there already: take its materials, make none
            make, g["mat"] = g["mat"], lambda title, *a, **k: bpy.data.materials.get(title) or make(title, *a, **k)
            g["materials"]()
            g["mat"] = make
        if name in steps:
            g[call]()
            print("KUR", name, round(time.time() - t), "s", flush=True)
    if len(steps) > 1:
        share_textures()
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)


args = sys.argv[sys.argv.index("--") + 1:]
if args[0] == "kur":
    build(args[1])
elif args[0] == "hafif":
    build(args[1], ("dis", "gece", "orman", "ev"), ORMAN_BITEN=())
elif args[0] in STEPS:
    build(args[1], tuple(a for a in args if a in STEPS))
else:
    raise SystemExit(f"KUR: {args[0]} diye bir adım yok")
