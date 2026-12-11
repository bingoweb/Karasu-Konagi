"""Single D5 entry point; the live timer owns every Blender operation."""
import importlib
import json
import sys
import traceback
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "var/agent/blender-D5-kur.log"


def begin():
    try:
        sys.path.insert(0, str(ROOT / "blender"))
        for name in list(sys.modules):
            if name == "d5" or name.startswith("d5.") or name == "live_view":
                sys.modules.pop(name, None)
        from d5 import ortak

        log = ortak.Log(LOG)
        settings = json.loads((ROOT / "var/agent/blender-is.json").read_text(encoding="utf-8-sig"))
        scene = bpy.context.scene
        ortak.require_visible(scene)
        mode = settings.get("mode", "build")
        if mode == "roof-license":
            steps = ortak.roof_license_steps(scene, log)
        elif mode == "facade-survey":
            from d5 import facade
            steps = facade.survey_steps(scene, log)
        elif mode == "facade-plaster":
            if scene.get("d5_chain_stage")!="cih-sill-debris":
                raise RuntimeError("Saved cihannuma stage required")
            from d5 import facade
            def facade_only():
                yield from facade.facade_steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=facade_only()
        elif mode == "facade-rims":
            if scene.get("d5_chain_stage")!="facade-plaster":
                raise RuntimeError("Saved physical facade required")
            from d5 import facade
            def rim_only():
                yield from facade.rim_steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=rim_only()
        elif mode == "facade-debris-view":
            if scene.get("d5_chain_stage") not in ("facade-rims","facade-debris"):
                raise RuntimeError("Saved facade rims required")
            def debris_view():
                from mathutils import Vector
                plan=ortak.read_plan()
                targets=ortak.plan_targets(plan)
                site=next(e for e in ortak.ledger()["1"] if e["id"]=="K1-6")["patches"][0]
                wall=targets[site["wall_id"]][1]
                a,b=Vector(wall["a"]),Vector(wall["b"])
                u=(b-a).normalized()
                n=Vector((-u.y,u.x))*site["side"]
                c=a+u*site["offset_m"][0]+n*(wall["kalinlik"]/2+.40)
                ortak.bpy.app.driver_namespace[ortak.JOB]["view"].focus_detail(
                    (*c,site["debris_floor_z"]+.14),Vector((*n,.7)),1.8)
                yield "Avlu · Sıvanın düştüğü gerçek zemin, canlı çalışma",None
                for o in scene.objects:
                    if o.type=="MESH" and o.get("d5_source_name","").startswith("Floor_01") and not o.hide_render:
                        lo,hi=ortak.scan_bounds([o])
                        log("COURTYARD "+json.dumps({"name":o.name,"vertices":len(o.data.vertices),"lo":list(lo),"hi":list(hi)}))
                yield "Avlu · Döküntü yerleşimi için zemin açık",None
            steps=debris_view()
        elif mode == "facade-debris":
            if scene.get("d5_chain_stage")!="facade-rims":
                raise RuntimeError("Saved facade rims required")
            from d5 import debris
            def debris_only():
                yield from debris.steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=debris_only()
        elif mode == "ground-contact-survey":
            if scene.get("d5_chain_stage")!="facade-debris":
                raise RuntimeError("Saved facade debris checkpoint required")
            from mathutils import Vector
            def ground_survey():
                view=bpy.app.driver_namespace[ortak.JOB]["view"]
                view.focus_detail((10.,-10.8,-.6),Vector((-.7,-1.,.3)),15.)
                yield "Avlu · Temel ve seki birleşiminin ölçülmesi",None
                plan=ortak.read_plan()
                base_ids={w["id"] for w in plan["duvarlar"] if w["kat"] in ("dis","zemin")}
                ground_ids={t["id"] for t in plan["arazi"] if t["tur"]!="gol"}
                ground_ids.update(f["id"] for f in plan["dolgular"])
                for obj in scene.objects:
                    if obj.type!="MESH" or obj.hide_render:
                        continue
                    source=obj.get("d5_source_name",obj.name)
                    if (source.startswith(tuple(f"Floor_{i:02d}" for i in range(1,12))) or
                            source in ground_ids or any(source.startswith(i+"_") for i in ground_ids) or
                            (obj.get("d5_plan_id") in base_ids and source.endswith("_wall"))):
                        lo,hi=ortak.scan_bounds([obj])
                        log("GROUND "+json.dumps({"name":obj.name,"source":source,"lo":list(lo),"hi":list(hi),"materials":[m.name for m in obj.data.materials if m]}))
                yield "Avlu · Alt seki ve ana yapının mevcut temasları ölçüldü",None
                ortak.capture_viewport(log,"D5-ground-survey.png")
            steps=ground_survey()
        elif mode == "ground-contact":
            if scene.get("d5_chain_stage")!="facade-debris":
                raise RuntimeError("Saved facade debris checkpoint required")
            from d5 import ground
            def ground_only():
                yield from ground.steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=ground_only()
        elif mode == "shore-survey":
            if not scene.get("d5_ground_contact"):
                raise RuntimeError("Saved ground support required")
            from d5 import ground
            steps=ground.shore_survey(scene,log)
        elif mode == "shore-contact":
            from d5 import shore
            def shore_only():
                yield from shore.steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=shore_only()
        elif mode == "shore-refine":
            from d5 import shore
            def shore_refine():
                yield from shore.refine_steps(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=shore_refine()
        elif mode == "waterline":
            from d5 import waterline
            def waterline_only():
                yield from waterline.steps(scene, log)
                ortak.save_checkpoint(scene, log)
            steps=waterline_only()
        elif mode == "hall-silt":
            from d5 import hall_silt
            def hall_silt_only():
                yield from hall_silt.steps(scene, log)
                ortak.save_checkpoint(scene, log)
                yield "Taşlık · Kurumuş silt, kayıtlı canlı görünüm", None
                ortak.capture_viewport(log, "D5-hall-silt-viewport.png")
            steps=hall_silt_only()
        elif mode == "hall-post":
            from d5 import hall_timber
            def hall_post_only():
                yield from hall_timber.post_steps(scene, log)
                ortak.save_checkpoint(scene, log)
                yield "Taşlık · Çürüyen direğin canlı yakın görünümü", None
                ortak.capture_viewport(log, "D5-hall-post-viewport.png")
            steps=hall_post_only()
        elif mode in ("surface-preview", "surface-stone-fix"):
            def surface_only():
                yield from ortak.surface_steps(scene, log, stone_only=mode=="surface-stone-fix")
                ortak.save_checkpoint(scene, log)
            steps = surface_only()
        elif mode == "surface-overview":
            if not scene.get("d5_texture_preview"):
                raise RuntimeError("Saved photographic surface draft required")
            def surface_overview():
                from mathutils import Vector
                plan=ortak.read_plan()
                walls=[w for w in plan["duvarlar"] if w["kat"]=="ust"]
                points=[Vector(p) for w in walls for p in (w["a"],w["b"])]
                lo=[min(p[j] for p in points) for j in range(2)]
                hi=[max(p[j] for p in points) for j in range(2)]
                center=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,4.0))
                distance=max(hi[0]-lo[0],hi[1]-lo[1])*1.75
                bpy.app.driver_namespace[ortak.JOB]["view"].focus_detail(
                    center,Vector((-.78,-1,.34)),distance)
                yield "Avlu · Konağın gerçek dokulu geniş cephe görünümü",None
                ortak.save_checkpoint(scene,log)
            steps=surface_overview()
        elif mode == "surface-grey":
            def surface_grey_only():
                yield from ortak.surface_grey_steps(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = surface_grey_only()
        elif mode == "cih-sill-survey":
            if scene.get("d5_chain_stage") != "cih-sills":
                raise RuntimeError("Saved sill stage required")
            def sill_survey():
                plan = ortak.read_plan()
                targets = ortak.plan_targets(plan)
                entry = next(e for e in ortak.ledger()["6"] if e["id"] == "K6-4")
                wall = targets[entry["yer"]["plan_id"]][1]
                openings = sorted((o for o in plan["acikliklar"] if o["duvar"] == wall["id"] and o["tur"] == "pencere"),key=lambda o:o["merkez"])
                rooms = {i for o in openings for i in o["mekanlar"] if i is not None}
                log("WALL "+json.dumps(wall))
                for ident in rooms:
                    log("ROOM "+json.dumps(targets[ident][1]))
                for obj in scene.objects:
                    ident = obj.get("d5_plan_id")
                    source = obj.get("d5_source_name","")
                    if obj.type=="MESH" and ((ident in [openings[1]["id"],openings[5]["id"]] and ("sill" in source.lower() or "sill" in obj.get("d5_id","").lower())) or (ident in rooms and source.startswith("Floor_"))):
                        lo,hi=ortak.scan_bounds([obj])
                        log("PART "+json.dumps({"id":obj.get("d5_id"),"source":source,"name":obj.name,"hidden":obj.hide_render,"min":list(lo),"max":list(hi),"vertices":len(obj.data.vertices)}))
                yield "Cihannüma · Denizliğin mevcut ölçüleri okundu", None
            steps = sill_survey()
        elif mode == "cih-glazing":
            if scene.get("d5_chain_stage") != "roof-fallen-wood":
                raise RuntimeError("Glazing requires the saved exterior checkpoint")
            from d5 import kare1

            def glazing_only():
                yield from kare1.cih_glazing(scene, log)
                yield "Cihannüma · Çalışma alanının gerçek göz noktası", ortak.FRAMES[5]
                ortak.save_checkpoint(scene, log)
                yield "Cihannüma · Pencerelerin kayıtlı görünümü", None
                ortak.capture_viewport(log, "D5-cih-glazing-viewport.png")
            steps = glazing_only()
        elif mode == "cih-sills":
            if scene.get("d5_chain_stage") != "cih-glazing":
                raise RuntimeError("Sill deformation requires the saved glazing")
            from d5 import kare1

            def sills_only():
                yield from kare1.cih_sills(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = sills_only()
        elif mode == "cih-sill-refine":
            if scene.get("d5_chain_stage") != "cih-sills":
                raise RuntimeError("Sill refinement requires saved K6-4")
            from d5 import kare1
            def refine_only():
                yield from kare1.cih_sill_refine(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = refine_only()
        elif mode == "cih-glass-debris":
            if scene.get("d5_chain_stage") != "cih-sill-refined":
                raise RuntimeError("Glass settlement requires refined sill geometry")
            from d5 import kare1
            def glass_debris_only():
                yield from kare1.cih_glass_debris(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = glass_debris_only()
        elif mode == "cih-sill-debris":
            if scene.get("d5_chain_stage") != "cih-glass-debris":
                raise RuntimeError("Saved glass settlement required before wood")
            from d5 import kare1
            def sill_debris_only():
                yield from kare1.cih_sill_debris(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = sill_debris_only()
        elif mode == "cih-wood-view":
            if scene.get("d5_chain_stage") != "cih-sill-debris":
                raise RuntimeError("Saved sill debris required")
            from d5 import kare1
            def wood_view_only():
                kare1.cih_wood_focus(scene, log)
                yield "Cihannüma · Ahşap kırıklarının engelsiz yakın görünümü", None
                ortak.save_checkpoint(scene, log)
            steps = wood_view_only()
        elif mode == "cih-glass-view":
            if scene.get("d5_chain_stage") != "cih-glass-debris":
                raise RuntimeError("Saved glass settlement required")
            from d5 import kare1
            def glass_view_only():
                kare1.cih_debris_focus(scene, log)
                yield "Cihannüma · Döşemedeki cam kırıkları yakından", None
                ortak.save_checkpoint(scene, log)
            steps = glass_view_only()
        elif mode == "cih-focus":
            if scene.get("d5_chain_stage") != "cih-glazing":
                raise RuntimeError("Glazing is not saved")

            def glazing_focus():
                from mathutils import Vector
                entry = next(e for e in ortak.ledger()["6"] if e["id"] == "K6-4")
                plan = ortak.read_plan()
                targets = ortak.plan_targets(plan)
                wall = targets[entry["yer"]["plan_id"]][1]
                windows = sorted((o for o in plan["acikliklar"]
                                  if o["duvar"] == wall["id"] and o["tur"] == "pencere"),
                                 key=lambda o: o["merkez"])
                a, b = Vector(wall["a"]), Vector(wall["b"])
                u = (b-a).normalized()
                n = Vector((-u.y,u.x))
                room = targets[next(i for i in windows[1]["mekanlar"] if i is not None)][1]
                middle = sum((Vector(p) for p in room["cokgen"]), Vector((0,0)))/len(room["cokgen"])
                if (middle-a).dot(n) < 0:
                    n = -n
                opening = windows[1]
                c = a + u*opening["merkez"]
                view = bpy.app.driver_namespace[ortak.JOB]["view"]
                view.focus_detail((c.x,c.y,opening["esik"]+.35),
                                  (n.x+.25*u.x,n.y+.25*u.y,.10),1.75)
                yield "Cihannüma · Çürümüş pencere denizliğinin yakın görünümü", None
                yield "Cihannüma · Çalışma alanı hazır", None
                log(f"DETAIL_FOCUS opening={opening['id']} center={tuple(c)}")
            steps = glazing_focus()
        elif mode == "cih-view":
            if scene.get("d5_chain_stage") != "cih-glazing":
                raise RuntimeError("Glazing is not saved")

            def glazing_view():
                from live_view import main_window
                window = main_window()
                before = window.workspace.name
                target = next((bpy.data.workspaces.get(name) for name in ("Modeling", "Layout")
                               if bpy.data.workspaces.get(name) is not None
                               and name != before), None)
                if target is None:
                    raise RuntimeError("No alternate modelling workspace")
                log(f"VIEW_RECOVERY workspace={before} -> {target.name}")
                window.workspace = target
                yield "Cihannüma · Modelleme çalışma alanı yenileniyor", None
                yield "Cihannüma · Yeni ekran hazırlanıyor", None
                window = main_window()
                if window.workspace != target or window.scene != scene:
                    raise RuntimeError("Workspace switch did not retain the owned scene")
                yield "Cihannüma · Pencere sırası gerçek göz hizasında", ortak.FRAMES[5]
                yield "Cihannüma · Yeni görünüm çiziliyor", None
                area = max((a for a in window.screen.areas if a.type == "VIEW_3D"),
                           key=lambda a: a.width*a.height)
                space = area.spaces.active
                space.use_local_camera = False
                space.camera = scene.camera
                space.region_3d.view_perspective = "CAMERA"
                area.tag_redraw()
                log(f"VIEW_STATE workspace={window.workspace.name} scene={window.scene.name} "
                    f"camera={scene.camera.name} viewport={space.camera.name} "
                    f"perspective={space.region_3d.view_perspective}")
                yield "Cihannüma · Yeni çalışma alanının görünümü", None
                ortak.capture_viewport(log, "D5-cih-workspace.png")
                ortak.save_checkpoint(scene, log)
            steps = glazing_view()
        elif mode == "roof-fallen-wood":
            if scene.get("d5_chain_stage") != "roof-eave-adjusted":
                raise RuntimeError("Fallen wood requires the adjusted eaves")
            from d5 import kare1

            def fallen_only():
                yield from kare1.fallen_wood(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = fallen_only()
        elif mode == "roof-eave-adjust":
            if scene.get("d5_chain_stage") != "roof-joinery":
                raise RuntimeError("Eave refinement requires completed roof joinery")
            from d5 import kare1

            def eave_only():
                yield from kare1.adjust_eave(scene,log)
                ortak.save_checkpoint(scene,log)
            steps=eave_only()
        elif mode == "roof-joinery":
            if scene.get("d5_chain_stage") != "roof-rafter-scans":
                raise RuntimeError("Roof joinery requires scanned rafter ends")
            from d5 import kare1

            def joinery_only():
                yield from kare1.roof_joinery(scene,log)
                ortak.save_checkpoint(scene,log)
            steps = joinery_only()
        elif mode == "roof-rafter-scans":
            if scene.get("d5_chain_stage") != "roof-geometry":
                raise RuntimeError("Rafter scan placement requires roof geometry")
            from d5 import kare1

            def rafter_only():
                yield from kare1.rafter_scans(scene,log)
                ortak.save_checkpoint(scene,log)
            steps = rafter_only()
        elif mode == "roof-scan-inspect":
            if scene.get("d5_chain_stage") != "roof-geometry":
                raise RuntimeError("Roof scan inspection requires roof geometry")
            from d5 import kare1
            steps = kare1.inspect_scans(scene, log)
        elif mode == "roof-geometry":
            if scene.get("d5_chain_stage") != "clay":
                raise RuntimeError("Roof geometry stage requires the clean clay checkpoint")
            from d5 import kare1

            def roof_only():
                yield from kare1.roof_geometry(scene, log)
                ortak.save_checkpoint(scene, log)
            steps = roof_only()
        elif mode in ("build", "clay-only"):
            # Preflight all frame modules before changing the working scene.
            modules = []
            if mode == "build":
                modules = [importlib.import_module(f"d5.kare{i}") for i in range(1, 7)]
                ledger = ortak.ledger()
                for i, module in enumerate(modules, 1):
                    expected = {entry["id"] for entry in ledger[str(i)]}
                    if set(module.IMPLEMENTED_IDS) != expected:
                        raise RuntimeError(f"Frame {i} implementation incomplete")
            sys.modules.pop("d5_clay", None)
            clay = importlib.import_module("d5_clay")

            def build():
                yield from ortak.source_preflight_steps(log)
                yield "D5 · Ölçülü temiz gövde yeniden kuruluyor", None
                yield from clay.rebuild_steps(log)
                current = bpy.context.scene
                yield from ortak.index_base_steps(current, log)
                ortak.save_checkpoint(current, log)
                for frame, module in zip(ortak.FRAMES, modules):
                    yield f"D5 · {frame} hazırlanıyor", frame
                    yield from module.steps(current, log)
                    ortak.save_checkpoint(current, log)
            steps = build()
        else:
            raise RuntimeError(f"Unsupported D5 job mode {mode}")
        ortak.start(scene, log, steps)
    except Exception:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(traceback.format_exc() + "\nEXIT:1\n")
    return None


bpy.app.timers.register(begin, first_interval=0.2)
print("D5 live chain queued")
