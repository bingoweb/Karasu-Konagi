"""The whole rough build of the 2026-12-17 reset: the outside (dis.py), then the house group with
its rooms and story stand-ins (ev.py); orman.py dresses the forest with real scans
and yol.py lays the old car road, into the scene "Kaba" of the open Blender.

    exec(open(r"<repo>/blender/kaba/kur.py", encoding="utf-8").read())

The open file must be <repo>/var/kaba/kaba.blend (or set KABA_KOK to this folder first).
"""
from pathlib import Path

HERE = Path(globals().get("KABA_KOK") or Path(__import__("bpy").data.filepath).parents[2] / "blender" / "kaba")
for c in list(__import__("bpy").data.collections):
    if not c.users:
        __import__("bpy").data.collections.remove(c)
KABA_TEK = False
exec((HERE / "dis.py").read_text(encoding="utf-8"))
build()
exec((HERE / "gece.py").read_text(encoding="utf-8"))
build_night()
exec((HERE / "orman.py").read_text(encoding="utf-8"))
build_forest()
exec((HERE / "yol.py").read_text(encoding="utf-8"))
build_road()
exec((HERE / "ev.py").read_text(encoding="utf-8"))
build_house()
__import__("bpy").data.orphans_purge(do_recursive=True)
