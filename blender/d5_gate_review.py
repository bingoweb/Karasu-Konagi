"""Observe D5 sight lines and exact geometry behind diagnostic black seams.

This is a read-only clay observation, not a render acceptance test.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
scene = bpy.context.scene
if bpy.app.background or scene.name != "D5_MeasuredClay" or scene.blendermcp_port != 9877:
    raise RuntimeError("The visible measured D5 scene is required")
plan = json.loads((ROOT / "plan/konak.json").read_text(encoding="utf-8-sig"))
sight = next(g for g in plan["gorusler"] if g["id"] == "G1")
deps = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()


def camera(name):
    prefix = "D5_" + name
    matches = [o for o in scene.objects if o.type == "CAMERA"
               and (o.name == prefix or o.name.startswith(prefix + "."))]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one active-scene camera: {name}")
    return matches[0]


def vector_string(v):
    return "(" + ", ".join(f"{x:.4f}" for x in v) + ")"


def cast(origin, direction, distance=350):
    hit, loc, normal, _, obj, _ = scene.ray_cast(deps, origin, direction, distance=distance)
    return (obj.name, vector_string(loc), vector_string(normal)) if hit else None


cam = camera("01_avlu")
origin = cam.location.copy()
rot = cam.rotation_euler.to_matrix()
tan_y = cam.data.sensor_height / (2 * cam.data.lens)
tan_x = tan_y * sight["en_boy"][0] / sight["en_boy"][1]
lines = [f"D5 K5b threshold {vector_string(origin)} heading {sight['yon']} degrees.",
         "Plan target sight rays (actual mesh; no continuous proof)."]
for group in sight["hedefler"]:
    clear = 0
    for target in group["noktalar"]:
        delta = Vector(target) - origin
        local = rot.transposed() @ delta
        in_view = local.z < 0 and abs(local.x / local.z) <= tan_x and abs(local.y / local.z) <= tan_y
        obstruction = cast(origin, delta.normalized(), max(0.001, delta.length - 0.004))
        clear += int(in_view and obstruction is None)
        lines.append(f"{group['id']} {target}: in_frame={in_view} first_blocker={obstruction}")
    lines.append(f"{group['id']}: {clear}/{len(group['noktalar'])} unobstructed target rays.")

# Read geometry behind known dark pixels in the 960x540 neutral previews.
# The samples are named observations, not a threshold or image test.
samples = {
    "01_avlu": [(470, 250), (458, 250), (780, 405), (780, 390)],
    "03_sofa": [(800, 420), (780, 420), (600, 397), (600, 380), (500, 377)],
    "04_basoda": [(300, 223), (305, 230)],
    "05_lohusa": [(480, 60), (480, 170), (480, 444), (480, 455), (800, 480)],
    "06_cihannuma": [(151, 271), (163, 271), (178, 309), (180, 315)],
}
lines.append("Diagnostic pixel first hits (camera at the original preview resolution).")
for name, points in samples.items():
    cam = camera(name)
    rot = cam.rotation_euler.to_matrix()
    for x, y in points:
        ray = rot @ Vector(((2*(x+0.5)/960-1)*tan_x,
                            (1-2*(y+0.5)/540)*tan_y, -1))
        lines.append(f"{name} pixel {x},{y}: {cast(cam.location, ray.normalized())}")
path = ROOT / "var/agent/D5-gate-k5b-observation.txt"
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
