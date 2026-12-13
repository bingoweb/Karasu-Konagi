"""Fallen lime plaster, clay and timber settled on the sofa floor."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parca.ortak import material as scans_material, new_object, replaces, scan, seeded  # noqa: E402
from parca.tahta import _lime  # noqa: E402
from parca.sofa_sedir import _wood, _project  # noqa: E402
from sahne.tarama import source  # noqa: E402


def _mud():
    """The straw-mud face of a broken slab: brown earth with its straw (duvar.py's own scan)."""
    def build(make):
        uv = make("UVMap", uv_map="UVMap").outputs["UV"]
        place = make("Mapping", {"Vector": uv, "Scale": (1 / 1.3, 1 / 1.3, 1.0)}).outputs["Vector"]
        folder = source() / "materials" / "straw_and_mud_surface_sbzlhbp0"
        colour = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_BaseColor.jpg")))).outputs["Color"]
        colour = make("HueSaturation", {"Saturation": 0.88, "Value": 0.55, "Color": colour}).outputs["Color"]
        rough = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Roughness.jpg")), True)).outputs["Color"]
        bend = make("TexImage", {"Vector": place}, image=scan(next(folder.glob("*_Normal.jpg")), True)).outputs["Color"]
        bsdf = make("BsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Specular IOR Level": 0.16,
                                       "Normal": make("NormalMap", {"Color": bend, "Strength": 1.2}, uv_map="UVMap").outputs["Normal"]})
        make("OutputMaterial", {"Surface": bsdf.outputs["BSDF"]})
    return scans_material("Parca_Dokuntu_Kerpic", build)


def _whitewash():
    """Freshly exposed chalk under the surface dust."""
    mat = _lime("Parca_Dokuntu_Kirec")
    tree = mat.node_tree
    tint = next(n for n in tree.nodes if n.type == "MIX")
    tint.inputs["B"].default_value = (1.65,1.53,1.31,1)
    return mat


def _contact(base):
    """Shade only the bottom two centimetres of each settled piece."""
    name = "Parca_Dokuntu_" + base.name
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = base.copy()
    mat.name = name
    tree = mat.node_tree
    attr = tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "HeightFromBase"
    fade = tree.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Max"].default_value = 0.020
    fade.inputs["To Min"].default_value = 0.46
    tree.links.new(attr.outputs["Fac"], fade.inputs["Value"])
    tint = tree.nodes.new("ShaderNodeVectorMath")
    tint.operation = "SCALE"
    socket = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
    tree.links.new(socket.links[0].from_socket, tint.inputs[0])
    tree.links.new(fade.outputs["Result"], tint.inputs["Scale"])
    tree.links.new(tint.outputs[0], socket)
    return mat


def _hide_old():
    """The old even scatter, hidden; a second call finds nothing left to hide."""
    hidden = []
    for o in bpy.context.scene.objects:
        if not o.name.startswith("D5_K3_1_") or o.type != "MESH":
            continue
        if not any(k in o.name for k in ("Plaster", "FallenStraw", "FineDeposit", "Lath", "Straw")):
            continue
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(p.z for p in pts) < 3.2:
            o.hide_render = o.hide_viewport = True
            hidden.append(o.name)
    return hidden


def _fragment(bm, rng, radius, thick, chip):
    sides = max(5, min(24, round(radius * 170)))
    phase = rng.random() * math.tau
    top, low = [], []
    for i in range(sides):
        a = phase + math.tau * (i + rng.uniform(-0.26, 0.26)) / sides
        r = radius * rng.uniform(0.62, 1)
        x, y = r * math.cos(a), r * math.sin(a) * 0.84
        top.append(bm.verts.new((x, y, thick * rng.uniform(0.42, 0.57))))
        low.append(bm.verts.new((x * 0.93, y * 0.93, -thick * rng.uniform(0.4, 0.5))))
    rings = [top,low]
    if not chip:
        # The thin lime skin breaks short of the thicker, friable backing.
        fracture = seeded(phase)
        face, shoulder, core, back = [], [], [], []
        for i in range(sides):
            for t in (0.0,0.36,0.69):
                a = top[i-1].co.lerp(top[i].co,t)
                b = low[i-1].co.lerp(low[i].co,t)
                chip_depth = fracture.uniform(0.0,0.16)
                a.xy *= 1-chip_depth
                a.z -= chip_depth*thick
                b.xy *= fracture.uniform(0.89,1.06)
                lip = a.copy()
                lip.xy *= 0.974
                face.append(bm.verts.new(lip))
                p = a.lerp(b,fracture.uniform(0.09,0.23))
                p.xy *= fracture.uniform(0.98,1.07)
                shoulder.append(bm.verts.new(p))
                q = a.lerp(b,fracture.uniform(0.65,0.91))
                q.xy *= fracture.uniform(0.96,1.10)
                core.append(bm.verts.new(q))
                b.xy *= 0.93
                back.append(bm.verts.new(b))
        for v in top+low:
            bm.verts.remove(v)
        rings = [face,shoulder,core,back]
    for side,ring in enumerate((rings[0],rings[-1][::-1])):
        centre = bm.verts.new((0,0,thick*(0.51 if not side else -0.46)))
        for i in range(len(ring)):
            bm.faces.new((centre,ring[i-1],ring[i])).material_index = side if not chip else 0
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(a)):
            bm.faces.new((a[i],a[i-1],b[i-1],b[i])).material_index = int(k > 0)


def _dress(bm, uv, rng, wood, chip):
    bm.normal_update()
    if wood or chip:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle() > 0.6],
                        offset=0.0015 if wood else 0.0008, segments=2, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    du, dv = rng.random(), rng.random()
    x, y, z = Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))
    for f in bm.faces:
        p = f.calc_center_median()
        axis = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = ((y,z), (x,z), (x,y))[axis]
        _project(f, uv, p, a, b, (du+p.dot(a), dv+p.dot(b)))


def _lath(bm, rng, length, wide, thick):
    """One split lath out of the ceiling, its ends torn, lying along +X from the origin."""
    rings = max(3, int(length / 0.09))
    frames = []
    for k in range(rings + 1):
        t = k / rings
        x = t * length
        taper = 1.0 - 0.5 * max(0.0, (t - 0.75) / 0.25)
        frames.append([bm.verts.new((x, -wide / 2 * taper, z)) for z in (0.0, -thick)])
    frames[-1][0].co.y += rng.uniform(-0.004, 0.004)
    side = []
    for k in range(rings + 1):
        side.append([bm.verts.new((frames[k][0].co.x, wide / 2 * (1.0 - 0.5 * max(0.0, (k / rings - 0.75) / 0.25)) * (
            1.0 + rng.uniform(-0.08, 0.08)), z)) for z in (0.0, -thick)])
    for k in range(rings):
        bm.faces.new((frames[k][0], side[k][0], side[k + 1][0], frames[k + 1][0]))
        bm.faces.new((frames[k][1], frames[k + 1][1], side[k + 1][1], side[k][1]))
        bm.faces.new((frames[k][0], frames[k + 1][0], frames[k + 1][1], frames[k][1]))
        bm.faces.new((side[k][0], side[k][1], side[k + 1][1], side[k + 1][0]))
    bm.faces.new((frames[0][0], frames[0][1], side[0][1], side[0][0]))
    bm.faces.new(list(reversed((frames[-1][0], frames[-1][1], side[-1][1], side[-1][0]))))


def _body(scene, obj, passive):
    """Gives an object a rigid body in that scene."""
    view = scene.view_layers[0]
    with bpy.context.temp_override(scene=scene, view_layer=view, active_object=obj, object=obj,
                                   selected_objects=[obj], selected_editable_objects=[obj]):
        bpy.ops.rigidbody.object_add()
    body = obj.rigid_body
    body.type = "PASSIVE" if passive else "ACTIVE"
    body.collision_shape = "MESH" if passive else "CONVEX_HULL"
    body.use_margin = True
    body.collision_margin = 0.0004
    body.friction = 0.9
    body.restitution = 0.0
    body.use_deactivation = False
    return body


def _settle(pieces, floor_mesh, frames):
    """Drops the pieces onto the boards in a scene of their own, then bakes what
    each one came to rest at into its mesh."""
    scene = bpy.data.scenes.new("Dokuntu_gecici")
    view = scene.view_layers[0]
    try:
        scene.gravity = (0.0, 0.0, -9.81)
        with bpy.context.temp_override(scene=scene, view_layer=view):
            bpy.ops.rigidbody.world_add()
        world = scene.rigidbody_world
        world.substeps_per_frame = 20
        world.solver_iterations = 24
        world.use_split_impulse = True
        ground = bpy.data.objects.new("Dokuntu_zemin", floor_mesh)
        scene.collection.objects.link(ground)
        _body(scene, ground, True)
        for o in pieces:
            scene.collection.objects.link(o)
            _body(scene, o, False)
        scene.frame_start, scene.frame_end = 1, frames
        for f in range(1, frames + 1):
            scene.frame_set(f)
        view.update()
        for o in pieces:
            o.data.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
        for o in [ground, *pieces]:
            with bpy.context.temp_override(scene=scene, view_layer=view, active_object=o, object=o,
                                           selected_objects=[o], selected_editable_objects=[o]):
                bpy.ops.rigidbody.object_remove()
    finally:
        for o in list(scene.collection.objects):
            if o.name == "Dokuntu_zemin":
                mesh = o.data
                bpy.data.objects.remove(o)
                if mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            else:
                scene.collection.objects.unlink(o)
        bpy.data.scenes.remove(scene)


def _join(objects, name):
    """Joins the pieces into one object; returns it."""
    keep = objects[0]
    with bpy.context.temp_override(active_object=keep, object=keep, selected_objects=objects,
                                   selected_editable_objects=objects):
        bpy.ops.object.join()
    keep.name = name
    return keep


@replaces("dokuntu")
def sofa(collection, seed=1, name="Sofa_Dokuntu", frames=60):
    """Drop 134 separate solids, including a small drift at the wall."""
    bpy.context.view_layer.update()
    floor = bpy.data.objects.get("Doseme_sofa") or bpy.data.objects["Sofa_Zemin"]
    rng = seeded(seed)
    old = _hide_old()
    lime, mud, wood = map(_contact, (_whitewash(), _mud(), _wood()))
    slabs, chips, laths = [], [], []
    for i in range(134):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        stick = 26 <= i < 31
        chip = i >= 70
        if stick:
            _lath(bm, rng, rng.uniform(0.26, 0.49), 0.032, 0.016)
        else:
            size = rng.uniform(0.073, 0.134) if i < 26 else rng.uniform(0.031, 0.068)
            _fragment(bm, rng, rng.uniform(0.009, 0.031) if chip else size,
                      rng.uniform(0.005, 0.011) if chip else rng.uniform(0.015, 0.027), chip)
        if stick:
            center = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
            for v in bm.verts:
                v.co -= center
        _dress(bm, uv, rng, stick, chip)
        obj = new_object(f"{name}_{i:03d}", bm, collection)
        obj.data.materials.append(wood if stick else lime)
        if not chip and not stick:
            obj.data.materials.append(mud)
        (laths if stick else chips if chip else slabs).append(obj)
        # Stagger releases vertically so overlapping footprints can stack.
        if i < 31:
            x = 10.02 + (i % 3 - 1) * 0.208 + rng.uniform(-0.045, 0.045)
            y = 2.20 + ((i // 3) % 3 - 1) * 0.154 + rng.uniform(-0.035, 0.035)
            h = 0.095 + i * 0.016
        else:
            a = rng.random() * math.tau
            r = rng.uniform(0.12, 0.64)
            x, y = 10.05 + r * math.cos(a), 2.2 + 0.74 * r * math.sin(a)
            if i % 8 == 0:
                x, y = 12.04 + rng.uniform(-0.07, 0.07), rng.uniform(1.1, 2.9)
            h = 0.63 + (i-31) * 0.005
        obj.matrix_world = (Matrix.Translation((x, y, 3.0+h))
                            @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z")
                            @ Matrix.Rotation(rng.uniform(-0.48, 0.48), 4, "Y"))
    pieces = slabs + chips + laths
    ground = floor.data.copy()
    ground.transform(floor.matrix_world)
    _settle(pieces, ground, frames)
    for obj in pieces:
        zs = [v.co.z for v in obj.data.vertices]
        # Small flakes can slip through a floor joint. Rest those on an adjacent board.
        if min(zs) < 2.87:
            mid = sum((v.co for v in obj.data.vertices), Vector()) / len(zs)
            for _ in range(30):
                x, y = rng.uniform(10.55,10.82), rng.uniform(1.6,2.8)
                hit, point, *_ = floor.ray_cast((x,y,3.3),(0,0,-1))
                if hit:
                    obj.data.transform(Matrix.Translation((x-mid.x,y-mid.y,point.z-min(zs))))
                    break
            zs = [v.co.z for v in obj.data.vertices]
        low = min(zs)
        height = obj.data.attributes.new("HeightFromBase", "FLOAT", "POINT")
        height.data.foreach_set("value", [z-low for z in zs])
    print(f"{name}: {len(pieces)} pieces, {len(old)} old objects hidden")
    return [_join(group, f"{name}_{suffix}") for group, suffix in
            ((slabs, "dokulen"), (chips, "kirintilar"), (laths, "citak"))]
