"""Headless smoke test for Claude's critical scenes: blender -b --factory-startup --python dene.py

Builds each scene onto a small stand-in (a stair of boxes and a floor) and checks that it made
real geometry with its attributes and material. It does not judge the look: that is done from
the frame's camera."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sahne import suruklenme  # noqa: E402

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj)
scene = bpy.context.scene
targets = []
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
targets.append(bpy.context.object)
for k in range(8):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.0 + 0.24 * k, 0.2 + 0.19 * k))
    tread = bpy.context.object
    tread.scale = (0.5, 0.12, 0.03)
    targets.append(tread)

made = suruklenme.build(None, seed=2, path=[(0, 3.0, 2.0), (0, 1.0, 0.2), (-0.8, -1.5, 0.0)],
                        targets=targets, marks=[(0.7, 1, "el"), (0.8, -1, "tirnak")])
bad = 0
for obj in made:
    mesh = obj.data
    ok = (len(mesh.polygons) > 100 and "kaplama" in mesh.attributes
          and "incelik" in mesh.attributes and mesh.materials and obj.get("claude_scene"))
    print(obj.name, len(mesh.polygons), "OK" if ok else "BAD")
    bad += 0 if ok else 1
print("suruklenme bad:", bad)
sys.exit(1 if bad else 0)
