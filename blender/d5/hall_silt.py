"""K2-1: dried sediment with measured floor contact and clear routes."""
import json
import math

import bpy
from mathutils import Vector

from construction_mesh import link_part
from scan_material import scanned_material
from d5 import ortak


def route_segments(plan):
    segments = []
    for route in plan["rotalar"]:
        previous = None
        for row in route["noktalar"]:
            if row.get("m") != "07" or "p" not in row:
                previous = None
                continue
            point = Vector(row["p"][:2])
            segments.append((point, point))
            if previous is not None:
                segments.append((previous, point))
            previous = point
    # Exclude the entire doorway width as well as the stair approach.
    walls = {w["id"]: w for w in plan["duvarlar"]}
    for opening in plan["acikliklar"]:
        if opening["tur"] != "kapi" or "07" not in opening["mekanlar"]:
            continue
        w = walls[opening["duvar"]]
        a, b = Vector(w["a"]), Vector(w["b"])
        direction = (b-a).normalized()
        c = a + direction*opening["merkez"]
        half = direction*opening["genislik"]/2
        segments.append((c-half, c+half))
    stair = next(s for s in plan["merdivenler"] if s["id"] == "M-ANA")
    a = Vector(stair["baslangic"])
    b = a + Vector((-1., 0.))*stair["basamak"]*(stair["riht_sayisi"]-1)
    segments.append((a, b))
    return segments


def clearance(point, segments):
    return min((point-a-(b-a)*max(0., min(1., (point-a).dot(b-a)/
                max((b-a).length_squared, 1e-12)))).length for a,b in segments)


def floor_at(point, floors):
    hits = []
    for obj in floors:
        inverse = obj.matrix_world.inverted()
        start = inverse @ Vector((*point, .20))
        direction = (inverse.to_3x3() @ Vector((0., 0., -1.))).normalized()
        hit, location, normal, _ = obj.ray_cast(start, direction)
        if hit and (obj.matrix_world.to_3x3() @ normal).z > .5:
            hits.append((obj.matrix_world @ location).z)
    if not hits or abs(max(hits)) > .031:
        raise RuntimeError(f"No measured hall floor beneath sediment: {tuple(point)}")
    return max(hits)


def wedge(corner, signs, lengths, peak, phase, floors, segments):
    # Irregular shoreline, not a rectangular slab. Each ray terminates in
    # a thin feathered edge. At wall ends the deposit is its own solid.
    n, rings = 24, 14
    center = Vector(corner)
    samples = [(center, peak)]
    for j in range(1, rings+1):
        t = j/rings
        for i in range(n+1):
            theta = math.pi/2*i/n
            contour = 1. + .09*math.sin(theta*11+phase) + .05*math.sin(theta*23-phase)
            p = center + Vector((signs[0]*lengths[0]*math.cos(theta),
                                 signs[1]*lengths[1]*math.sin(theta)))*t*contour
            relief = 1. + .10*math.sin(theta*9+phase)*math.sin(math.pi*t)
            height = max(.001, min(peak, peak*(1-t)**1.6*relief))
            samples.append((p, height))
    coords = []
    bases = []
    nearest = min(clearance(p, segments) for p, _ in samples)
    # A conservative 0.65 m reserve protects the walking corridor and stair.
    if nearest < .65:
        raise RuntimeError(f"Sediment would enter reserved route: {nearest:.3f} m")
    for point, h in samples:
        z = floor_at(point, floors)
        coords.append((*point, z+h))
        bases.append((*point, z-.004))
    top = []
    for i in range(n):
        top.append((0, 1+i, 2+i))
    for j in range(1, rings):
        a, b = 1+(j-1)*(n+1), 1+j*(n+1)
        for i in range(n):
            top.append((a+i, b+i, b+i+1, a+i+1))
    if signs[0]*signs[1] < 0:
        top = [tuple(reversed(f)) for f in top]
    count = len(coords)
    edge_counts = {}
    for face in top:
        for a,b in zip(face, face[1:]+face[:1]):
            key = tuple(sorted((a,b)))
            edge_counts.setdefault(key, []).append((a,b))
    sides = [(b,a,a+count,b+count) for edges in edge_counts.values()
             if len(edges) == 1 for a,b in edges]
    faces = top + [tuple(i+count for i in reversed(f)) for f in top] + sides
    return coords+bases, faces, nearest


def steps(scene, log):
    if not scene.get("d5_floodtrace") or scene.get("d5_hall_silt"):
        raise RuntimeError("Expected the saved flood trace, without duplicated sediment")
    plan = ortak.read_plan()
    room = next(r for r in plan["mekanlar"] if r["id"] == "07")
    wall = {w["id"]: w for w in plan["duvarlar"]}
    polygon = {tuple(p) for p in room["cokgen"]}
    # These corners are the intersections of the measured stone wall axes.
    # The half thickness offsets land on the room-facing sides, not outside.
    # The north-west corner borders the cellar doorway. Its attempted
    # wedge failed the route reserve; leave that threshold completely clear.
    sites = [((7.75,.35),(1,1),"GZ-I3","GZ-G1",(.67,.45),.15),
             ((15.5,8.),(-1,-1),"GZ-I5","GZ-I4",(.62,.43),.14)]
    floors = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
              and o.get("d5_source_name",o.name).startswith("Floor_07")]
    if not floors:
        raise RuntimeError("Measured hall floor not found")
    segments = route_segments(plan)
    row = next(r for r in json.loads((ortak.ROOT/"kaynak/material-index.json").read_text(
        encoding="utf-8-sig")) if r["id"] == "mud_cracked_dry_03")
    maps = {k: ortak.ROOT/v["path"] for k,v in row["maps"].items()}
    if not all(p.is_file() for p in maps.values()):
        raise RuntimeError("Indexed photographic dry mud maps missing")
    state = bpy.app.driver_namespace[ortak.JOB]
    created = []
    material = None
    def undo():
        for obj in reversed(created):
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
        if material is not None:
            material.use_fake_user = False
            if not material.users:
                bpy.data.materials.remove(material)
        scene.pop("d5_hall_silt", None)
    state["undo"].append(undo)
    material = scanned_material("D5_Hall_DrySilt", maps, bump_distance=.006,
                                box_meters=row["meters"][0])
    material.diffuse_color = (.26,.20,.14,1.)
    material["d5_source_asset"] = row["id"]
    material["d5_meters"] = row["meters"]
    material.node_tree.nodes.active = next(n for n in material.node_tree.nodes
                                            if n.type == "TEX_IMAGE" and n.label == "base")
    records = []
    for i, (axis, signs, wx, wy, lengths, peak) in enumerate(sites):
        if axis not in polygon:
            raise RuntimeError("The hall plan has changed")
        center = (axis[0]+signs[0]*(wall[wx]["kalinlik"]/2-.003),
                  axis[1]+signs[1]*(wall[wy]["kalinlik"]/2-.003))
        state["view"].focus_detail((*center,.12), Vector((*signs,.7)), 1.7)
        yield f"Taşlık · {i+1}/{len(sites)}, taş dibindeki sel tortusu", None
        verts, faces, nearest = wedge(center,signs,lengths,peak,i*1.73,floors,segments)
        obj = link_part(scene, f"D5_HallSilt_{i+1:02}", verts, faces, material,
                        scan_meters=tuple(row["meters"]))
        created.append(obj)
        obj["d5_id"] = obj.name
        obj["d5_plan_id"] = "07"
        obj["d5_real_slots"] = True
        obj["d5_sediment"] = "K2-1"
        record = {"name":obj.name,"peak_m":peak,"route_clearance_m":round(nearest,4),
                  "vertices":len(verts),"floor_overlap_m":.004}
        records.append(record)
        log("HALL_SILT " + json.dumps(record))
        yield f"Taşlık · {i+1}/{len(sites)}, çatlak çamur ve zemin teması", None
    scene["d5_hall_silt"] = json.dumps(records)
    state["view"].focus_camera("D5_02_taslik")
    yield "Taşlık · İki köşe tortusu, yürüyüş çizgisi açık", None
