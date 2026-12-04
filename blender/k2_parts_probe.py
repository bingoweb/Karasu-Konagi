"""Exercise the K2 geometry and repair helpers in the visible Karasu session.

This is a small technical sample, not a house model or an architectural design.
"""
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
for module in ("geometry_parts","construction_mesh","mesh_repair","scan_material","live_view"):
    sys.modules.pop(module,None)
from geometry_parts import rubble_stone,curved_tile
from construction_mesh import link_part
from mesh_repair import close_small_holes,repair_collapsed_uv,geometry_fingerprint
from scan_material import scanned_material
from live_view import LiveView, main_window, restore_model_view
from asset_catalog import local_source

LOG = ROOT/"var"/"agent"/"blender-K2-parts.log"
STATE = bpy.app.driver_namespace
original = bpy.context.scene
scene = None
view = LiveView()
objects = []
stages = iter(("stone","tile","hole","uv","finish"))


def log(message):
    with LOG.open("a",encoding="utf-8") as out:
        out.write(message+"\n")


def note(message):
    view.update(message)
    log(message)


def look_at_parts():
    window = main_window()
    for area in window.screen.areas:
        if area.type=="VIEW_3D":
            space = area.spaces.active
            space.overlay.show_overlays=False
            space.shading.type="MATERIAL"
            space.region_3d.view_location=Vector((0,0,0))
            space.region_3d.view_distance=1.9
            space.region_3d.view_rotation=Vector((1.3,-1.8,1.65)).to_track_quat("Z","Y")
            space.region_3d.view_perspective="ORTHO"


def set_uv(mesh,coordinates):
    layer = mesh.uv_layers.active
    for face in mesh.polygons:
        for index in face.loop_indices:
            layer.data[index].uv = coordinates[mesh.loops[index].vertex_index]


def prepare():
    global scene
    try:
        if bpy.app.background or original.blendermcp_port != 9877:
            raise RuntimeError("Visible project Blender is required")
        if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
            raise RuntimeError("Another heavy job is running")
        if not restore_model_view():
            return 0.4
        scene = bpy.data.scenes.new("K2_ConstructionParts")
        scene.blendermcp_port = 9877
        scene.blendermcp_auto_start_server = False
        scene["karasu_project_root"] = str(ROOT)
        main_window().scene=scene
        bpy.context.view_layer.update()
        bpy.app.timers.register(step,first_interval=0.25)
    except Exception:
        fail()
    return None


def step():
    try:
        phase=next(stages)
        if phase=="stone":
            note("K2 · 1/4 · Doğal taş parçası ve metreli tarama")
            row=next(row for row in json.loads((ROOT/"kaynak/material-index.json").read_text(encoding="utf-8-sig")) if row["id"]=="stone")
            maps={key:local_source(ROOT,value["path"]) for key,value in row["maps"].items() if key in {"base","roughness","height","bump"}}
            mat=scanned_material("K2_ConstructionStone",maps,bump_distance=0.018,preview_limit=1024,box_meters=row["meters"][0])
            for index in range(3):
                vertices,faces=rubble_stone(0.30+0.04*index,0.22,0.19,seed=8+index)
                objects.append(link_part(scene,f"Stone_{index+1}",vertices,faces,mat,location=(-0.4+0.4*index,0.24,0)))
            look_at_parts()
            log(f"STONE:3 shapes, {sum(len(obj.data.vertices) for obj in objects)} vertices, world-meter box projection")
        elif phase=="tile":
            note("K2 · 2/4 · Kavisli, kalınlıklı alaturka kiremit")
            clay=bpy.data.materials.get("K2_ClaySample") or bpy.data.materials.new("K2_ClaySample")
            clay.use_fake_user=True
            shader=next(node for node in clay.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
            shader.inputs["Base Color"].default_value=(0.27,0.085,0.035,1)
            shader.inputs["Roughness"].default_value=0.86
            for index in range(3):
                vertices,faces=curved_tile(0.40,0.23,0.18,0.012,0.055,concave=(index%2==0))
                objects.append(link_part(scene,f"Tile_{index+1}",vertices,faces,clay,location=(-0.4+0.4*index,-0.55,0),rotation=(0,0,math.radians(index-1))))
            log("TILE:3 tapered 0.40 m closed shells; 12 mm thickness")
        elif phase=="hole":
            note("K2 · 3/4 · Küçük delik onarımı, özgün köşeler korunuyor")
            vertices=[(-0.004,0,0),(0.004,0,0),(0,0.006,0),(0,0.002,-0.005)]
            faces=[(1,0,3),(2,1,3),(0,2,3)]
            obj=link_part(scene,"RepairSample",vertices,faces,location=(0,0.62,0))
            for face in obj.data.polygons:
                for i,index in enumerate(face.loop_indices):
                    obj.data.uv_layers.active.data[index].uv=((0.35,0.35),(0.60,0.35),(0.48,0.62))[i]
            original_vertices=len(obj.data.vertices)
            repairs=close_small_holes(obj)
            if len(obj.data.vertices)!=original_vertices or len(obj.data.polygons)!=4 or not repairs:
                raise RuntimeError("Hole repair did not preserve source geometry")
            log("HOLE:"+json.dumps(repairs))
            bpy.data.objects.remove(obj,do_unlink=True)
        elif phase=="uv":
            note("K2 · 4/4 · Çökmüş UV köşesi, iki piksel sınırı")
            vertices=[(-0.0002,0,0),(0.0002,0,0),(0,0.0001,0),(0,-0.0002,0),(0.00035,0.0003,0),(-0.00035,0.0003,0)]
            faces=[(0,1,2),(1,0,3),(2,1,4),(0,2,5)]
            obj=link_part(scene,"UVSample",vertices,faces)
            set_uv(obj.data,[(0.4998,0.5),(0.5002,0.5),(0.5,0.5),(0.5,0.4998),(0.50035,0.5003),(0.49965,0.5003)])
            before=geometry_fingerprint(obj.data)
            repairs=repair_collapsed_uv(obj.data,4096)
            if not repairs or before!=geometry_fingerprint(obj.data):
                raise RuntimeError("UV proof failed")
            log("UV:"+json.dumps(repairs))
            bpy.data.objects.remove(obj,do_unlink=True)
        else:
            note("K2 · Geometri ve tarama araçları doğrulandı")
            main_window().scene=original
            bpy.data.scenes.remove(scene)
            for obj in objects:
                if obj.name in bpy.data.objects:
                    bpy.data.objects.remove(obj,do_unlink=True)
            STATE.pop("karasu_parts_probe",None)
            log("EXIT:0")
            return None
        return 0.7
    except Exception:
        fail()
        return None


def fail():
    log(traceback.format_exc())
    view.update("K2 · Geometri doğrulaması durdu")
    STATE.pop("karasu_parts_probe",None)
    log("EXIT:1")


if STATE.get("karasu_parts_probe") or STATE.get("karasu_active_catalog"):
    raise RuntimeError("Another project job is active")
STATE["karasu_parts_probe"]=True
LOG.write_text("K2 geometry helpers\n",encoding="utf-8")
bpy.app.timers.register(prepare,first_interval=0.3)
print("K2 construction parts queued")
