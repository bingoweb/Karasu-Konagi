"""Support the measured courtyard and masonry with a continuous subgrade."""
from collections import defaultdict
import json

import bpy
from mathutils import Vector

from construction_mesh import link_part
from d5 import ortak


BASE = -3.35
FACES = ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def steps(scene, log):
    """Retain the actual floor apertures and all plan heights; add only below grade."""
    state = bpy.app.driver_namespace[ortak.JOB]
    if scene.get("d5_ground_contact"):
        raise RuntimeError("Ground support has already been installed")
    plan = ortak.read_plan()
    materials = {key: bpy.data.materials.get("D5_Surface_" + key)
                 for key in ("earth", "stone")}
    if any(mat is None or not mat.get("d5_source_asset") for mat in materials.values()):
        raise RuntimeError("The indexed photographic earth and stone materials are required")
    floors = defaultdict(list)
    terrain = {}
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        source = obj.get("d5_source_name", obj.name)
        if source.startswith("Floor_") and source[6:8] in {f"{i:02d}" for i in range(1, 12)}:
            floors[source[6:8]].append(obj)
        elif source.startswith(("T-YOL-", "T-YAMAC-")):
            terrain[source] = obj
    expected = {"01", "03", "04", "05", "06", "07", "08", "09", "10", "11"}
    if set(floors) != expected or len(terrain) != 6:
        raise RuntimeError(f"Unexpected support inventory: {sorted(floors)}, {sorted(terrain)}")
    created = []

    def undo():
        for obj in reversed(created):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        scene.pop("d5_ground_contact", None)

    state["undo"].append(undo)

    def solid(name, vertices, faces, role, ident=None):
        mat = materials[role]
        obj = link_part(scene, name, vertices, faces, mat,
                        scan_meters=tuple(mat["d5_meters"]))
        created.append(obj)
        obj["d5_source_name"] = name
        obj["d5_id"] = name
        obj["d5_ground_support"] = True
        if ident:
            obj["d5_plan_id"] = ident
        obj.data.uv_layers.active.name = "D5_SurfaceUV"
        obj.data.uv_layers.active.active_render = True
        return obj

    def box(name, x0, y0, x1, y1, top, role="earth", ident=None):
        if top <= BASE or min(x1-x0, y1-y0) <= 0:
            raise RuntimeError(f"Invalid ground support {name}")
        vertices = [(x, y, z) for z in (BASE, top)
                    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        return solid(name, vertices, FACES, role, ident)

    view = state["view"]
    view.focus_detail((10., -15.9, -1.9), Vector((-.55, -1., .35)), 17.)
    yield "Alt seki · Kıyıya oturan sıkıştırılmış temel dolgusu", None
    # The four lower rooms partition the same rectangle. Their actual slabs
    # are at -1.80 m and 20 cm thick. Keep all walking surfaces unchanged.
    lower = [ortak.scan_bounds([obj]) for ident in ("03", "04", "05", "06")
             for obj in floors[ident]]
    if any(abs(lo.z+2.) > .002 or abs(hi.z+1.8) > .002 for lo, hi in lower):
        raise RuntimeError("Lower terrace floor heights changed")
    x0 = min(lo.x for lo, hi in lower)
    y0 = min(lo.y for lo, hi in lower)
    x1 = max(hi.x for lo, hi in lower)
    y1 = max(hi.y for lo, hi in lower)
    box("D5_Subgrade_lower_terrace", x0, y0, x1, y1, -1.99)
    log(f"LOWER_SUBGRADE footprint={x0:.4f},{y0:.4f},{x1:.4f},{y1:.4f} top=-1.990 base={BASE}")
    # The measured lower courtyard and main building floor slabs already
    # exclude the stair openings. Support each existing upper/ground slab,
    # not the bounding footprint that would fill a doorway or stair cut.
    for ident in ("01", "07", "08", "09", "10", "11"):
        for index, obj in enumerate(sorted(floors[ident], key=lambda o:o.name)):
            lo, hi = ortak.scan_bounds([obj])
            if abs((hi.z-lo.z)-.2) > .002:
                raise RuntimeError(f"Unexpected slab thickness {obj.name}")
            box(f"D5_Subgrade_{ident}_{index:02d}", lo.x, lo.y, hi.x, hi.y,
                lo.z+.01, ident=ident)
        yield f"Temel · {ident} döşemesinin altında taşıyıcı zemin", None
    # Support the actual retaining and masonry wall axes. The footing top
    # is 1 mm inside the wall; measured apertures and wall heights are intact.
    for wall in plan["duvarlar"]:
        if wall["kat"] not in ("zemin", "dis"):
            continue
        a, b = Vector(wall["a"]), Vector(wall["b"])
        u = (b-a).normalized()
        n = Vector((-u.y, u.x))
        half = wall["kalinlik"]/2
        points = (a-n*half, b-n*half, b+n*half, a+n*half)
        top = wall["alt"]+.001
        if top <= BASE:
            raise RuntimeError(f"Invalid footing level {wall['id']}")
        vertices = [(*p, z) for z in (BASE, top) for p in points]
        solid("D5_Footing_"+wall["id"], vertices, FACES, "stone", wall["id"])
        yield f"Taş temel · {wall['id']} duvarı zemine oturuyor", None
    # Under the exact road and hillside meshes, reproduce their bottom
    # outlines and slopes. No new surface changes the surveyed shore line.
    for ident, obj in sorted(terrain.items()):
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        count = len(pts)//2
        if len(pts) != count*2 or count < 3:
            raise RuntimeError(f"Unexpected terrain prism {ident}")
        low = pts[:count]
        high = pts[count:]
        if any((a.xy-b.xy).length > .001 or b.z-a.z < .1 for a,b in zip(low, high)):
            raise RuntimeError(f"Unexpected terrain vertex pairing {ident}")
        if min(p.z for p in low) <= BASE:
            raise RuntimeError(f"Terrain substrate is not deep enough: {ident}")
        vertices = [(p.x,p.y,BASE) for p in low]+[(p.x,p.y,p.z+.01) for p in low]
        faces = [tuple(reversed(range(count))), tuple(range(count,2*count))]
        faces += [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)]
        solid("D5_Subgrade_"+ident, vertices, faces, "earth")
        yield f"Arazi · {ident} yol ve yamaç altı birleşiyor", None
    bpy.context.view_layer.update()
    scene["d5_ground_contact"] = True
    log("GROUND_SUPPORT "+json.dumps({"parts":len(created),"base_m":BASE,
        "surface_assets":{k:m["d5_source_asset"] for k,m in materials.items()},
        "floor_heights_changed":False,"shoreline_changed":False}))
    view.focus_detail((10., -10.8, -.6), Vector((-.7,-1.,.3)), 15.)
    yield "Avlu · Taş temel ve toprak dolgu tamamlandı; kotlar değişmedi", None
    ortak.capture_viewport(log,"D5-ground-supported.png")


def shore_survey(scene, log):
    """Identify the dark patch by actual rays from inspection 07."""
    view = bpy.app.driver_namespace[ortak.JOB]["view"]
    eye = Vector((-6.5, -17.5, -.84))
    aim = Vector((11., -11.4, 1.6))
    rotation = (aim-eye).to_track_quat("-Z", "Y")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for x, y in ((.398,.44),(.395,.456),(.402,.47),(.417,.49),(.45,.52),(.82,.70),(.89,.63)):
        local = Vector(((x-.5)*24/20.8*1920/1080, (.5-y)*24/20.8, -1.))
        hit, point, normal, face, obj, matrix = scene.ray_cast(depsgraph, eye, (rotation@local).normalized(), distance=350.)
        log("RAY "+json.dumps({"pixel":[x,y],"hit":hit,"point":list(point),"object":obj.name if obj else None,"source":obj.get("d5_source_name") if obj else None}))
    for obj in scene.objects:
        source = obj.get("d5_source_name",obj.name)
        if obj.type=="MESH" and source.startswith(("T-GOL","Lake_continuation","C-AHIR","C-SAMAN","C-TANDIR","AH-G","EK-G")):
            lo,hi=ortak.scan_bounds([obj])
            log("SHORE "+json.dumps({"name":obj.name,"source":source,"lo":list(lo),"hi":list(hi),"materials":[m.name for m in obj.data.materials if m]}))
    view.focus_detail((1.,-14.,.3),Vector((-.25,-1.,.25)),12.)
    yield "Alt seki · Dam, kapı ve kıyı birleşimlerini inceliyorum",None
    ortak.capture_viewport(log,"D5-shore-survey.png")
