"""Makes taslar.npz and tas_<name>.jpg, the gravestones that walk up the courtyard (K1).

Source: photogrammetry of real Muslim gravestones, all CC BY 4.0 (docs/FAB-KONAK.md names the
makers), as Sketchfab's GLB in kaynak/models/tas_*. Every stone is cut off its ground, stood
upright, thinned and scaled to its height in metres; its foot is at z 0 and its front looks to
-y. Run once, in Blender:
    blender -b --factory-startup --python tas_yap.py -- <kaynak/models>
"""
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
# name: (folder, ground's share of the scan's height, the stone's reach from its axis as a share
# of it, the front's direction in the scan (degrees in plan), the height that stands, metres)
STONES = {"direk": ("tas_sarayova_direk_peglamo", 0.06, 0.16, -90, 1.42),
          "nisan": ("tas_sarayova_nisan_moco", 0.07, 0.17, -90, 1.22),
          "sarik": ("tas_sarayova_sarik_peglamo", 0.26, 0.32, -90, 0.74),
          "boyunlu": ("tas_tuzi_boyunlu", 0.13, 0.22, 180, 1.12),
          "gogus": ("tas_tuzi_gogus", 0.03, 0.6, 180, 0.98),
          "hanadi": ("tas_tuzi_hanadi", 0.14, 0.24, -90, 1.26),
          "kollu": ("tas_tuzi_kollu", 0.17, 0.34, 135, 0.92)}
FACES = 26000


def arrays(mesh):
    co = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(np.float64)


def main(models):
    out = {}
    for name, (folder, ground, reach, front, height) in STONES.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(models / folder / (folder + ".glb")))
        bpy.context.view_layer.update()
        parts = [o for o in bpy.data.objects if o.type == "MESH"]
        photos = [n for n in parts[0].data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE"]
        colour = next((n for n in photos if any(link.to_socket.name == "Base Color" for link in n.outputs["Color"].links)),
                      photos[0]).image
        bm = bmesh.new()
        for o in parts:
            o.data.transform(o.matrix_world)
            bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5 * max(o.dimensions.z for o in parts))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        co = arrays(mesh)
        low, tall = co[:, 2].min(), np.ptp(co[:, 2])
        # Its axis: the middles of its slices above the ground.
        levels = np.linspace(low + tall * (ground + 0.08), low + tall * 0.95, 14)
        middles = []
        for z in levels:
            ring = co[np.abs(co[:, 2] - z) < tall * 0.02]
            middles.append([*(ring[:, :2].min(axis=0) + ring[:, :2].max(axis=0)) / 2, z])
        middles = np.array(middles)
        run = np.polyfit(middles[:, 2], middles[:, :2], 1)  # x, y along z
        way = np.array((*run[0], 1.0)) / np.linalg.norm((*run[0], 1.0))
        base = np.array((*(run[0] * low + run[1]), low))
        along = (co - base) @ way
        off = np.linalg.norm(co - base - along[:, None] * way, axis=1)
        keep = (along > tall * ground) & (off < tall * reach)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(~keep)], context="VERTS")
        # The stone is the largest piece left.
        left, pieces = set(bm.verts), []
        while left:
            piece, open_ = set(), [next(iter(left))]
            while open_:
                v = open_.pop()
                if v in piece:
                    continue
                piece.add(v)
                open_ += [e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in piece]
            left -= piece
            pieces.append(piece)
        pieces.sort(key=len)
        bmesh.ops.delete(bm, geom=[v for p in pieces[:-1] for v in p], context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        stone = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(stone)
        if len(mesh.polygons) > FACES:
            thin = stone.modifiers.new("d", "DECIMATE")
            thin.ratio = FACES / len(mesh.polygons)
            mesh = bpy.data.meshes.new_from_object(stone.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.calc_loop_triangles()
        co = arrays(mesh) - base
        # Upright, its front to -y.
        axis = np.cross(way, (0, 0, 1.0))
        k = np.array(((0, -axis[2], axis[1]), (axis[2], 0, -axis[0]), (-axis[1], axis[0], 0)))
        co = co @ (np.eye(3) + k + k @ k / (1.0 + way[2])).T
        a = np.radians(-90.0 - front)
        co = co @ np.array(((np.cos(a), -np.sin(a), 0), (np.sin(a), np.cos(a), 0), (0, 0, 1))).T
        co[:, 2] -= co[:, 2].min()
        co *= height / co[:, 2].max()
        co[:, :2] -= (co[:, :2].min(axis=0) + co[:, :2].max(axis=0)) / 2
        tri = np.array([t.vertices[:] for t in mesh.loop_triangles], np.int32)
        loops = np.array([t.loops[:] for t in mesh.loop_triangles], np.int32)
        uv = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[0].data.foreach_get("uv", uv)
        out[name + "_v"], out[name + "_t"] = co.astype(np.float32), tri
        out[name + "_uv"] = uv.reshape(-1, 2)[loops].astype(np.float32)
        colour.scale(1024, 1024)
        colour.file_format = "JPEG"
        colour.save(filepath=str(HERE / f"tas_{name}.jpg"), quality=90)
        print("STONE", name, len(co), len(tri), np.ptp(co, axis=0).round(2), "pieces", len(pieces))
    np.savez_compressed(HERE / "taslar.npz", **out)


main(Path(sys.argv[sys.argv.index("--") + 1]))
