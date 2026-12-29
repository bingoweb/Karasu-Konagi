"""A moving shot on the shore, picture by picture: the visitor wades on and breathes, the lake runs, drops fall, the fog drifts, and the lamp goes out and comes
back.

    blender -b <built shore>.blend -P blender/kaba/cekim.py -- <folder> <camera> <first picture> <how many> [--saniyede=10 --olcek=50 --ornek=4 --poz=-1.5
        --sonuk=4.3-5.0,... --yuru=0.045 --bas=egik|kalkik]

Pictures that are there already, whole and of this size, are left alone, so a shot that broke off goes on where it stopped. --sonuk: from when to when the lamp is dark, in seconds;
--yuru: metres he wades in a second; --bas: whether the dead have bowed or raised their heads, else as the camera has them until the lamp has first gone out,
and the other way round from then on. blender/arac/film_yap.py makes a film of the pictures.
"""
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kaba import kiyi


def drawn(path, size):
    """Whether this picture is there, down to its last line. One of another size belongs to another shot and is not written over."""
    import OpenImageIO as oiio
    f = path.exists() and oiio.ImageInput.open(str(path))
    if not f:
        return False
    is_, there = f.spec(), f.read_image(0, 0, 0, 1, "half") is not None
    f.close()
    if (is_.width, is_.height) != size:
        raise SystemExit(f"CEKIM: {path} {is_.width} x {is_.height} boyunda, istenen {size[0]} x {size[1]}; başka bir klasör verin")
    return there


def shot(folder, camera, first, many, rate, percent, samples, exposure=None, dark=(), wades=0.045, heads=None):
    sc, cam = bpy.context.scene, bpy.data.objects[camera]
    folder.mkdir(parents=True, exist_ok=True)
    kiyi.drawing(sc, percent, samples)
    kiyi.let(sc, camera=cam)
    kiyi.look(cam)  # once, before he sets out: from then on the shot says where he stands
    if exposure is not None:
        cam["poz"] = exposure
    start, ahead, raised = cam.location.copy(), cam.rotation_euler.to_matrix() @ Vector((0, 0, -1)), bool(cam["kalkik"])
    aim, level = start + ahead * cam.data.dof.focus_distance, Vector((ahead.x, ahead.y, 0)).normalized()

    def stands(t):
        """Puts him where he is at that time; says whether they have raised their heads by then."""
        cam.location = start + level * wades * t + Vector((0.010 * math.sin(1.4 * t), 0, 0.008 * (math.sin(1.9 * t + 1.0) - math.sin(1.0))))
        cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
        return heads == "kalkik" if heads else raised != any(t >= b - 1e-6 for _, b in dark)

    size = tuple(v * percent // 100 for v in (sc.render.resolution_x, sc.render.resolution_y))
    wanted = [k for k in range(first, first + many) if not drawn(folder / f"f_{k:04d}.exr", size)]
    began = time.time()
    for k in wanted:  # everybody's shadow in every picture comes first: to draw one between two pictures, Blender would read the whole wood again
        kiyi.heads(stands(k / rate))
        kiyi.behind_the_eye(sc)
        kiyi.shadows(percent)
    print("CEKIM gölgeler", round(time.time() - began), "s", flush=True)
    for k in wanted:
        kiyi.shoot(folder, [(camera, f"f_{k:04d}", k / rate, stands(k / rate))], percent, samples, None, dark)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    say = dict(a[2:].split("=", 1) for a in args if a.startswith("--"))
    where, eye, begin, count = (a for a in args if not a.startswith("--"))
    shot(Path(where), eye, int(begin), int(count), float(say.get("saniyede", 10)), int(say.get("olcek", 50)), int(say.get("ornek", 4)), float(say["poz"]) if "poz" in say else None,
         [tuple(float(v) for v in p.split("-")) for p in say.get("sonuk", "").split(",") if p], float(say.get("yuru", 0.045)), say.get("bas"))
