"""Lâl on the chapel path (docs/ODALAR.md, D7): the seventh coffin has fallen, and she sits up in it before the visitor.

The path is drawn by the game's own engine and she by the slower one that knows skin, velvet and wet hair; both by one
camera, one lantern and one fog, and she is laid over the path. Four steps, each in its own Blender but the last:

    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_yolda.py -- kalip <sahne.blend> <lal_tabut_kumas.npz> <kalip.npz>
    blender -b <sahne.blend> -P blender/sahne/lal_yolda.py -- yol <kalip.npz> <yer.npz> <folder> [percent]
    blender -b var/kaba/lal/lal.blend -P blender/sahne/lal_yolda.py -- lal <sahne.blend> <lal_tabut_kumas.npz> <yer.npz> <folder> [percent]
    uv run --no-project --with numpy --with pillow python blender/sahne/lal_yolda.py birlestir <folder> <yer.npz>
"""
import json
import math
import runpy
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
# Where the coffin lies: metres along the path, between the sixth and the seventh stone, and how many degrees its foot
# points past the way to the chapel. The path is a hollow a metre and a half wide between banks as high as the coffin: of
# all places and angles measured, here it lies on the ground (to 6 cm) and still stands across the visitor's way.
AT, ASKEW = 45.6, 24.0
LID = (0.92, -0.80, 17.0)  # its lid flew off on the bank at her feet, whose slope turns it to the lantern: its middle, and
# turned by so much
EYE, AIM, LENS = (-1.62, -2.10, 1.45), (-0.10, -0.02, 0.70), 26  # of the visitor, from the coffin
SUNK = 0.018  # into the mud
VEIL = 0.55  # of that fog, as much as is left when her own dark hair must still be black
# His lantern, low in his hand just under what he sees: it lights the boards before her, then her, from below. (Higher and
# further back it lit her alike from brow to lap, and she looked pasted in.) A lit glass turned to her for her, a point for
# the path.
LAMP, GLASS, WATTS = (-1.00, -0.90, 0.62), 36.0, 145.0


def layers(folder, spot):
    """She over the path: both are in the film's own tones already, so she is laid on by her cover alone."""
    from PIL import Image
    path, her = (np.asarray(Image.open(Path(folder) / f"{n}.png").convert("RGBA"), np.float32) / 255 for n in ("yolda_yol", "yolda_lal"))
    cover = her[..., 3:]
    # the night's fog lies between him and her as well: the coffin is in both pictures, and where it is darkest there the
    # path's shows what the fog adds
    sure = cover[..., 0] > 0.99
    veil = VEIL * np.maximum(np.percentile(path[sure][:, :3], 4, axis=0) - np.percentile(her[sure][:, :3], 4, axis=0), 0)
    print("YOLDA sis", np.round(veil, 3))
    out = (veil + her[..., :3] * (1 - veil)) * cover + path[..., :3] * (1 - cover)
    # and the lantern has its own light in it, warm round where it burns under the picture's edge
    d = np.load(spot)
    m, (h, w) = d["cam"], out.shape[:2]
    x, y, z = (d["lamp"] - m[:3, 3]) @ m[:3, :3]
    u, v = w * (0.5 - x / z * float(d["lens"]) / 36), h * 0.5 + w * y / z * float(d["lens"]) / 36
    V, U = np.mgrid[0:h, 0:w]
    glow = 0.13 * np.exp(-np.hypot(U - u, V - v) / (0.13 * w))[..., None] * np.array((1.0, 0.62, 0.32))
    out = out + glow * (1 - out)
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).save(Path(folder) / "yolda.png")


def cast(scene_file, fallen, out):
    """Her body, the gown and the coffin's water as they are at the end of her rising, for the shadow she throws on the path."""
    import bpy
    import lal_tabut as T
    T.rig().animation_data_clear()
    T.coffin(scene_file)
    T.black_water()
    d = T.worn(fallen)
    T.pose(1.0)
    T.wear(d, 1.0)
    bpy.context.view_layer.update()
    dg, points, faces, n = bpy.context.evaluated_depsgraph_get(), [], [], 0
    for name in ("01 | Anatomi", "LAL_bindalli", "LAL_su"):
        ob = bpy.data.objects[name].evaluated_get(dg)
        me = ob.to_mesh()
        me.calc_loop_triangles()
        co, tri = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
        me.vertices.foreach_get("co", co)
        me.loop_triangles.foreach_get("vertices", tri)
        m = np.array(ob.matrix_world)
        points.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        faces.append(tri.reshape(-1, 3) + n)
        n += len(points[-1])
        ob.to_mesh_clear()
    np.savez_compressed(out, co=np.concatenate(points).astype(np.float32), tri=np.concatenate(faces))
    print("YOLDA kalip", n, flush=True)


def mesh(name, co, tri, mat):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata([], [], [])
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", np.asarray(co, np.float32).ravel())
    me.loops.add(tri.size)
    me.loops.foreach_set("vertex_index", tri.astype(np.int32).ravel())
    me.polygons.add(len(tri))
    me.polygons.foreach_set("loop_start", np.arange(0, tri.size, tri.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def inside(p, ring):
    """Whether a place lies in this convex ring of places."""
    turns = [(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) for a, b in zip(ring, ring[1:] + ring[:1])]
    return all(t <= 0 for t in turns) or all(t >= 0 for t in turns)


def path(kalip, out, folder, percent):
    """The path as he sees it, the open coffin and her dark shape in it."""
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene
    line = np.array(json.loads(bpy.data.objects["SAPEL_YOLU"]["yol"]))
    s = np.arange(len(line)) * 0.8
    here, ahead = (np.array([np.interp(q, s, line[:, k]) for k in range(3)]) for q in (AT, AT + 1.2))
    ground = bpy.data.objects["SAPEL_toprak"]
    tree = BVHTree.FromObject(ground, bpy.context.evaluated_depsgraph_get())
    foot = math.atan2(ahead[1] - here[1], ahead[0] - here[0]) + math.radians(ASKEW)
    flat = Matrix.Translation((here[0], here[1], 0)) @ Matrix.Rotation(foot + math.pi / 2, 4, "Z")

    def soil(x, y):
        p = tree.ray_cast(Vector((x, y, here[2] + 3.0)), Vector((0, 0, -1)))[0]
        return p.z if p else float("nan")

    def settle(at, wide, long, sunk):
        """Where a flat thing of this size comes to rest on the ground there: leaning as the ground does, on its high places."""
        X, Y = (k.ravel() for k in np.meshgrid(np.linspace(-wide, wide, 13), np.linspace(-long, long, 41)))
        Z = np.array([soil(*(at @ Vector((x, y, 0))).xy) for x, y in zip(X, Y)])
        a, b, c = np.linalg.lstsq(np.stack([X, Y, np.ones(len(X))], -1), Z, rcond=None)[0]
        left, lean = Z - (a * X + b * Y + c), Vector((-a, -b, 1)).normalized()
        print("YOLDA zemin egim", round(math.degrees(lean.angle(Vector((0, 0, 1)))), 1), "derece, puruz mm", np.round(np.percentile(left, (0, 50, 95, 100)) * 1000), flush=True)
        m = at.copy()
        m.translation.z = c + np.percentile(left, 95) - sunk
        return m @ Vector((0, 0, 1)).rotation_difference(lean).to_matrix().to_4x4()

    place = settle(flat, 0.27, 0.96, SUNK)
    lid = settle(flat @ Matrix.Translation((*LID[:2], 0)) @ Matrix.Rotation(math.radians(LID[2]), 4, "Z"), 0.27, 0.96, -0.012)  # on the grass it pressed down
    g = np.linspace(-1.6, 1.6, 161)
    X, Y = np.meshgrid(g, g, indexing="ij")
    for name, of, m in (("LAL_yol_tabut", "SAPEL_tabut_7", place), ("LAL_yol_kapak", "SAPEL_kapak_7", lid)):
        ob = bpy.data.objects.new(name, bpy.data.objects[of].data)
        sc.collection.objects.link(ob)
        ob.matrix_world = m @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    dark = bpy.data.materials.new("LAL_golge")
    dark.use_nodes = True
    next(n for n in dark.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.05, 0.035, 0.03, 1)
    d = np.load(kalip)
    mesh("LAL_golge", d["co"], d["tri"], dark).matrix_world = place

    eye, aim = flat @ Vector(EYE), place @ Vector(AIM)
    eye.z = place.translation.z + EYE[2]
    # the coffin came down on the grass and swung through it: none stands under it, nor between it and him
    rings = [[(EYE[0], EYE[1]), (-0.75, 1.15), (0.45, 1.15), (0.60, -0.40), (0.50, -1.45)],
             [(LID[0] + x, LID[1] + y) for x, y in ((-0.42, -1.05), (-0.42, 1.05), (0.42, 1.05), (0.42, -1.05))]]
    trodden = [o for c in ("SAPEL_otlar", "D7_sapel_yolu") for o in bpy.data.collections[c].objects
               if (c == "SAPEL_otlar" or "yaprak" in o.name) and any(inside(flat.inverted() @ Vector((*o.location.xy, 0)), ring) for ring in rings)]
    print("YOLDA ezilen ot", len(trodden), flush=True)
    for o in trodden:
        bpy.data.objects.remove(o)
    cam = bpy.data.objects.new("KAM_sapel_lal", bpy.data.cameras.new("KAM_sapel_lal"))
    sc.collection.objects.link(cam)
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = LENS, 0.05, 400.0
    cam.location, cam.rotation_euler = eye, (aim - eye).to_track_quat("-Z", "Y").to_euler()
    son = bpy.data.objects["KAM_sapel_son"]
    cam["sis"], cam["gizle"] = son["sis"], son["gizle"]
    lamp = place @ Vector(LAMP)
    cam["fener"] = [*lamp, WATTS / 30.0, 1.0, 0.74, 0.50, 0.0]
    bpy.context.view_layer.update()
    v = sc.view_settings
    world = np.array([flat @ Vector((x, y, 0)) for x, y in zip(X.ravel(), Y.ravel())])
    world[:, 2] = [soil(x, y) for x, y, _ in world]
    np.savez_compressed(out, place=np.array(place), cam=np.array(cam.matrix_world), lens=LENS, ground=world.reshape(*X.shape, 3), lid=np.array(lid), lamp=np.array(lamp), view=[v.view_transform, v.look], exposure=v.exposure)
    print("YOLDA film", v.view_transform, v.look, v.exposure, "goz", np.round(eye, 2), flush=True)
    sys.argv = [*sys.argv[:sys.argv.index("--")], "--", "cek", folder, "KAM_sapel_lal=yolda_yol", f"--olcek={percent}", "--ornek=24"]
    runpy.run_path(str(HERE.parent / "kaba" / "cek.py"), run_name="__main__")


def her(scene_file, fallen, spot, folder, percent):
    """Lâl alone in her coffin, by the same camera; the ground of the path hides what sank into it."""
    import bpy
    import lal
    import lal_tabut as T
    from mathutils import Matrix
    sc, d = bpy.context.scene, np.load(spot)
    T.rig().animation_data_clear()
    T.LAMP, T.WATTS = LAMP, GLASS
    gown, cut, lines = T.night(folder, T.coffin(scene_file), fallen, [])
    back = Matrix(d["place"].tolist()).inverted()
    cam = bpy.data.objects.new("KAM_sapel_lal", bpy.data.cameras.new("KAM_sapel_lal"))
    sc.collection.objects.link(cam)
    with bpy.data.libraries.load(str(Path(scene_file).resolve())) as (_, into):
        into.objects = ["SAPEL_kapak_7"]
    lid = into.objects[0]  # it lies before her: here it only hides what is behind it, and throws its shadow
    lid.parent = None
    sc.collection.objects.link(lid)
    lid.matrix_world = back @ Matrix(d["lid"].tolist()) @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    lid.is_holdout, lid.hide_render = True, False
    cam.data.lens, cam.data.clip_start, cam.matrix_world = float(d["lens"]), 0.05, back @ Matrix(d["cam"].tolist())
    sc.camera = cam
    bpy.data.objects["LAL_yer"].visible_camera = False
    G = d["ground"]
    n = len(G)
    good = np.where(np.isfinite(G[..., 2:]), G, 0).reshape(-1, 3) @ np.array(back)[:3, :3].T + np.array(back)[:3, 3]
    i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)).ravel()
    mud = mesh("LAL_camur", good, np.stack([i, i + n, i + n + 1, i + 1], -1), bpy.data.materials.new("LAL_camur"))
    mud.is_holdout = True
    mud.visible_shadow = mud.visible_diffuse = mud.visible_glossy = False
    v = sc.view_settings
    v.view_transform, v.look, v.exposure = str(d["view"][0]), str(d["view"][1]), float(d["exposure"])
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 640, percent
    T.pose(1.0)
    lal.mood(cam)
    if not T.wear(gown, 1.0):
        raise SystemExit("the gown was not carried to the end of her rising")
    T.lay_hair(cut, gown, lines, 1.0)
    sc.render.filepath = str(Path(folder) / "yolda_lal.png")
    bpy.ops.render.render(write_still=True)
    print("YOLDA lal cekildi", flush=True)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    sys.path[:0] = [str(HERE), str(HERE / "varlik")]
    if a[0] == "birlestir":
        layers(*a[1:3])
    elif a[0] == "kalip":
        cast(*a[1:4])
    elif a[0] == "yol":
        path(*a[1:4], int(a[4]) if len(a) > 4 else 100)
    else:
        her(*a[1:5], int(a[5]) if len(a) > 5 else 100)
