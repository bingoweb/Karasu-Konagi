"""Shared D5 live build primitives. No scene changes at import time."""
from contextlib import contextmanager
from collections import Counter, defaultdict
from pathlib import Path
import json
import traceback

import bpy
from mathutils import Vector

from live_view import LiveView, restore_model_view

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "uretim/D5"
JOB = "karasu_d5_chain"
FRAMES = ("01_avlu", "02_taslik", "03_sofa", "04_basoda",
          "05_lohusa", "06_cihannuma")


def ledger():
    data = json.loads((ROOT / "blender/eskime_defteri.json").read_text(encoding="utf-8"))
    return data["kareler"]


def read_plan():
    return json.loads((ROOT / "plan/konak.json").read_text(encoding="utf-8-sig"))


def plan_targets(plan):
    """Resolve measured anchors from the plan rather than hard-coded IDs."""
    targets = {}
    for kind in ("mekanlar", "duvarlar", "acikliklar", "merdivenler",
                 "catilar", "esyalar", "direkler"):
        for item in plan[kind]:
            ident = item["id"]
            if ident in targets:
                raise RuntimeError(f"Duplicate plan target {ident}")
            targets[ident] = kind, item
    return targets


def anchor(entry, plan, targets=None):
    targets = targets if targets is not None else plan_targets(plan)
    ident = entry["yer"]["plan_id"]
    kind, item = targets[ident]
    if kind == "duvarlar":
        x, y = item["a"]
        z = item["alt"]
    elif kind == "acikliklar":
        wall = targets[item["duvar"]][1]
        a, b = Vector(wall["a"]), Vector(wall["b"])
        x, y = a + (b - a).normalized() * item["merkez"]
        z = item["esik"]
    elif kind == "catilar":
        x, y = item["dikdortgen"][:2]
        z = item["oturma"]
    elif kind == "merdivenler":
        x, y = item["baslangic"]
        z = item["alt_kot"]
    elif kind == "direkler":
        x, y = item["merkez"]
        floors = {r["doseme"] for r in plan["mekanlar"] if r["kat"] == item["kat"]}
        if len(floors) != 1:
            raise RuntimeError(f"Ambiguous storey elevation for {ident}")
        z = floors.pop()
    elif kind == "esyalar":
        x, y = item["cokgen"][0]
        z = targets[item["mekan"]][1]["doseme"]
    elif kind == "mekanlar":
        x, y = item["cokgen"][0]
        z = item["doseme"]
    else:
        raise RuntimeError(f"Unsupported anchor type {kind}")
    return Vector((x, y, z)) + Vector(entry["yer"]["offset_m"])


def frame_collection(scene, frame):
    name = "D5_" + frame
    collection = scene.collection.children.get(name)
    if collection is None:
        obsolete = bpy.data.collections.get(name)
        if obsolete is not None:
            if obsolete.users:
                raise RuntimeError(f"Frame collection already belongs elsewhere: {name}")
            bpy.data.collections.remove(obsolete)
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
    return collection


def index_base_steps(scene, log):
    """Index one house; shared frame collections link, not copy, its objects."""
    plan = read_plan()
    targets = plan_targets(plan)
    entries = ledger()
    prefixes = []
    for ident, (kind, _) in targets.items():
        names = ("Floor_" + ident, "Ceiling_" + ident) if kind == "mekanlar" else (
            ("Reserve_" + ident,) if kind == "esyalar" else (ident,))
        prefixes.extend((name, ident) for name in names)
    prefixes.sort(key=lambda p: (-len(p[0]), p[0]))
    counts = Counter()
    families = defaultdict(list)
    cameras = {}
    for obj in sorted(scene.objects, key=lambda o: (o.get("d5_source_name", o.name), o.name)):
        source = obj.get("d5_source_name", obj.name)
        counts[source] += 1
        obj["d5_id"] = source if counts[source] == 1 else f"{source}#{counts[source]:03}"
        if obj.type == "CAMERA":
            if source in cameras:
                raise RuntimeError(f"Duplicate frame camera {source}")
            cameras[source] = obj
            continue
        for prefix, ident in prefixes:
            if source == prefix or source.startswith(prefix + "_"):
                obj["d5_plan_id"] = ident
                families[ident].append(obj)
                break
    if set(cameras) != {"D5_" + frame for frame in FRAMES}:
        raise RuntimeError("Expected the six measured eye points")
    records = []
    for i, frame in enumerate(FRAMES, 1):
        collection = frame_collection(scene, frame)
        selected = {cameras["D5_" + frame]}
        for entry in entries[str(i)]:
            ident = entry["yer"]["plan_id"]
            location = anchor(entry, plan, targets)
            related = {ident}
            kind, _ = targets[ident]
            if kind == "duvarlar":
                related.update(o["id"] for o in plan["acikliklar"] if o["duvar"] == ident)
            elif kind == "mekanlar":
                related.update(o["id"] for o in plan["acikliklar"] if ident in o["mekanlar"])
                related.update(o["id"] for o in plan["esyalar"] if o["mekan"] == ident)
            members = {o for key in related for o in families[key]}
            selected.update(members)
            records.append({
                "id": entry["id"], "plan_id": ident, "anchor_m": list(location),
                "base_objects": sorted(o["d5_id"] for o in members),
                "base_status": "available" if members else "new geometry needed",
            })
        for obj in sorted(selected, key=lambda o: o["d5_id"]):
            if collection.objects.get(obj.name) is None:
                collection.objects.link(obj)
        log(f"FRAME_INDEX:{frame} objects={len(selected)} ledger={len(entries[str(i)])}")
        yield f"D5 · {i}/6 · Hasar hedefleri eşleştiriliyor", frame
    if len({row["id"] for row in records}) != sum(len(v) for v in entries.values()):
        raise RuntimeError("Ledger coverage mismatch")
    path = ROOT / "var/agent/D5-ledger-targets.json"
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    scene["d5_chain_stage"] = "clay"
    log(f"BASE_INDEX objects={len(scene.objects)} cameras={len(cameras)} "
        f"ledger={len(records)} with_base={sum(bool(r['base_objects']) for r in records)}")


def source_preflight_steps(log):
    """Check already-imported scan libraries without copying their geometry again."""
    index = json.loads((OUT / "source-library/index.json").read_text(encoding="utf-8-sig"))
    model_index = json.loads((ROOT / "kaynak/model-index.json").read_text(encoding="utf-8-sig"))
    indexed = {row["id"] for row in model_index}
    for row in index:
        ident = row["id"]
        path = (ROOT / row["library"]).resolve()
        if ident not in indexed or not path.is_relative_to(OUT / "source-library") or not path.is_file():
            raise RuntimeError(f"Unindexed or missing source library {ident}")
        with bpy.data.libraries.load(str(path), link=False) as (source, destination):
            expected = "D5_Scan_" + ident
            if expected not in source.collections:
                raise RuntimeError(f"Missing collection {expected}")
        dimensions = row["source_bounds_units"]
        if len(dimensions) != 3 or min(dimensions) <= 0:
            raise RuntimeError(f"Invalid source bounds {ident}")
        log(f"SOURCE:{ident} faces={row['faces']} source_units={dimensions} "
            f"metric_scale_verified={row['source_scale_verified']}")
        yield "D5 · Gerçek tarama kaynağı doğrulanıyor: " + ident, None


def lookup(scene, frame, target_id, fallback_prefix=None):
    """Resolve one target by ID inside its frame collection, never by an ambiguous suffix."""
    collection = scene.collection.children.get("D5_" + frame)
    if collection is not None:
        matches = [obj for obj in collection.all_objects if obj.get("d5_id") == target_id]
        if len(matches) > 1:
            raise RuntimeError(f"Duplicate D5 target {frame}/{target_id}")
        if matches:
            return matches[0]
    if fallback_prefix is not None:
        matches = [obj for obj in scene.objects if obj.name == fallback_prefix
                   or obj.name.startswith(fallback_prefix + ".")]
        if len(matches) == 1:
            return matches[0]
        raise RuntimeError(f"Expected one fallback for {target_id}, found {len(matches)}")
    raise RuntimeError(f"Missing D5 target {frame}/{target_id}")


def scan_bounds(objects):
    points = [obj.matrix_world @ Vector(p) for obj in objects for p in obj.bound_box]
    if not points:
        raise RuntimeError("Empty scan bounds")
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    return lo, hi


def append_scan(scene, ident, parent, log):
    """Append the verified mesh collection, not its scene or executable code."""
    source_index = json.loads((OUT / "source-library/index.json").read_text(encoding="utf-8-sig"))
    model_index = json.loads((ROOT / "kaynak/model-index.json").read_text(encoding="utf-8-sig"))
    row = next(r for r in source_index if r["id"] == ident)
    model = next(r for r in model_index if r["id"] == ident)
    path = (ROOT / row["library"]).resolve()
    if not path.is_relative_to(OUT / "source-library") or not path.is_file():
        raise RuntimeError(f"Missing indexed scan {ident}")
    expected = "D5_Scan_" + ident
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        if expected not in src.collections:
            raise RuntimeError(f"Missing source collection {expected}")
        dst.collections = [expected]
    collection = dst.collections[0]
    parent.children.link(collection)
    objects = list(collection.all_objects)
    if not objects or any(o.type != "MESH" for o in objects):
        raise RuntimeError(f"Non-mesh or empty scan library {ident}")
    bpy.context.view_layer.update()
    faces = sum(len(o.data.polygons) for o in objects)
    if faces != row["faces"]:
        raise RuntimeError(f"Unexpected source geometry count for {ident}: {faces}")
    known = [ROOT / f["path"] for f in model["files"]]
    for obj in objects:
        obj["d5_scan_source"] = ident
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or mat.node_tree is None:
                continue
            for node in mat.node_tree.nodes:
                img = getattr(node, "image", None)
                if node.type != "TEX_IMAGE" or img is None or img.packed_file:
                    continue
                current = Path(bpy.path.abspath(img.filepath))
                if current.is_file() and current.resolve().is_relative_to(ROOT / "kaynak"):
                    continue
                matches = [f for f in known if f.name.lower() == current.name.lower() and f.is_file()]
                if len(matches) != 1:
                    raise RuntimeError(f"Missing or ambiguous scan map {ident}: {current.name}")
                img.filepath = str(matches[0])
    lo, hi = scan_bounds(objects)
    log(f"SCAN_LOADED {ident} faces={faces} bounds={tuple(hi-lo)}")
    for obj in objects:
        low, high = scan_bounds([obj])
        log(f"SCAN_PART {obj.name} vertices={len(obj.data.vertices)} faces={len(obj.data.polygons)} "
            f"uv={len(obj.data.uv_layers)} extent={tuple(high-low)}")
    return collection, objects, lo, hi


@contextmanager
def preview_settings(changes):
    """Restore exactly the render/world properties changed by a preview."""
    previous = []
    try:
        for owner, key, value in changes:
            original = getattr(owner, key)
            if type(original).__name__ == "bpy_prop_array":
                original = tuple(original)
            previous.append((owner, key, original))
            setattr(owner, key, value)
        yield
    finally:
        for owner, key, value in reversed(previous):
            setattr(owner, key, value)


class Log:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
        self.pending = []

    def __call__(self, line):
        self.pending.append(str(line))
        try:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write("\n".join(self.pending) + "\n")
        except OSError:
            return
        self.pending.clear()


def require_visible(scene):
    if bpy.app.background or scene.blendermcp_port != 9877:
        raise RuntimeError("Only the visible Karasu Blender on 9877 may build D5")
    if scene.name != "D5_MeasuredClay":
        raise RuntimeError(f"Unexpected scene {scene.name}")
    if any(bpy.app.is_job_running(job) for job in ("RENDER", "OBJECT_BAKE")):
        raise RuntimeError("Another heavy Blender job is running")
    if Path(bpy.data.filepath).resolve() != (OUT / "konak-kareler.blend").resolve():
        raise RuntimeError(f"Unexpected working file {bpy.data.filepath}")


def rollback(state):
    """Undo registered in-memory actions; leave the last on-disk checkpoint intact."""
    for undo in reversed(state["undo"]):
        try:
            undo()
        except Exception:
            state["log"](traceback.format_exc())
    state["undo"].clear()
    state["log"]("Failure: last saved checkpoint retained; do not render incomplete geometry.")


def tick():
    state = bpy.app.driver_namespace.get(JOB)
    if state is None:
        return None
    try:
        label, frame = next(state["steps"])
        if frame and frame != state["frame"]:
            state["view"].focus_camera("D5_" + frame)
            state["frame"] = frame
        state["view"].update(label)
        state["log"](label)
        return 0.25
    except StopIteration:
        state["view"].update("D5 · Bu adım tamamlandı")
        state["log"]("EXIT:0")
    except Exception:
        state["log"](traceback.format_exc())
        rollback(state)
        state["view"].update("D5 · Adım durdu; kayıt korunuyor")
        state["log"]("EXIT:1")
    bpy.app.driver_namespace.pop(JOB, None)
    return None


def start(scene, log, steps):
    require_visible(scene)
    if JOB in bpy.app.driver_namespace:
        raise RuntimeError("D5 build already running")
    restore_model_view()
    bpy.app.driver_namespace[JOB] = {
        "steps": iter(steps), "log": log, "view": LiveView(),
        "frame": None, "undo": [],
    }
    bpy.app.timers.register(tick, first_interval=0.25)


def save_checkpoint(scene, log):
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "konak-kareler.blend"))
    bpy.app.driver_namespace[JOB]["undo"].clear()
    log(f"SAVED:{OUT / 'konak-kareler.blend'}")


def capture_viewport(log, filename):
    """Save only the owned Blender viewport, without capturing the desktop."""
    try:
        import imbuf
        from live_view import main_window
        window=main_window()
        area=max((a for a in window.screen.areas if a.type=="VIEW_3D"),
                 key=lambda a:a.width*a.height)
        region=next(r for r in area.regions if r.type=="WINDOW")
        pixels=window.screenshot(region=((region.x,region.y),
                                        (region.x+region.width,region.y+region.height)))
        height,width=pixels.shape[:2]
        import numpy as np
        rgb=np.asarray(pixels)[...,:3]
        if float(rgb.max())==0 or float(rgb.std())<1e-6:
            raise RuntimeError("Captured viewport has no visible image")
        buffer=imbuf.new((width,height))
        buffer.file_type="PNG"
        with buffer.with_buffer(write=True) as dest:
            dest.cast("B")[:]=pixels.cast("B")
        path=ROOT/"var/agent"/filename
        imbuf.write(buffer,filepath=str(path))
        log(f"VIEWPORT:{path} {width}x{height}")
    except Exception:
        log("VIEWPORT_CAPTURE_FAILED: "+traceback.format_exc())





# Real surface draft requested by the user on 2026-12-09.
# Original clay slots remain available for the later grey diagnostic gate.
SURFACE_SPECS = {
    "stone": ("rocks_025", .018, (.33,.32,.27), 0.),
    "lime": ("white_rough_plaster", .007, (.58,.55,.48), 0.),
    "inside_plaster": ("plaster_007", .006, (.55,.53,.48), 0.),
    "joinery": ("old_planks_02", .003, (.22,.17,.12), 0.),
    "boards": ("old_wood_floor", .004, (.20,.15,.11), 0.),
    "tile": ("clay_roof_tiles_02", .003, (.34,.13,.07), 0.),
    "earth": ("brown_mud_dry", .012, (.27,.19,.12), 0.),
    "road": ("ground_108", .015, (.32,.29,.24), 0.),
    "flags": ("monastery_stone_floor", .016, (.31,.25,.20), 0.),
    "iron": ("rust_coarse_01", .002, (.12,.065,.035), .25),
}


def surface_steps(scene, log, *, stone_only=False):
    """Indexed photographic materials and metric UVs; no fabricated decay."""
    from scan_material import scanned_material
    from live_view import main_window
    import hashlib

    state=bpy.app.driver_namespace[JOB]
    catalog={r["id"]:r for r in json.loads(
        (ROOT/"kaynak/material-index.json").read_text(encoding="utf-8-sig"))}
    plan=read_plan()
    rooms={r["id"]:r for r in plan["mekanlar"]}
    courtyard_walls={w["id"] for w in plan["duvarlar"] if w["tur"]=="avlu"}
    prior_flag=bool(scene.get("d5_texture_preview",False))
    changed=[]
    created_uv=[]
    old_uv=[]
    original_properties={}
    source_nodes=[]
    def rollback_surface():
        for mesh,i,mat in reversed(changed):
            mesh.materials[i]=mat
        for mesh,layer in reversed(created_uv):
            mesh.uv_layers.remove(layer)
        for mesh,previous in reversed(old_uv):
            if previous and mesh.uv_layers.get(previous):
                mesh.uv_layers.active=mesh.uv_layers[previous]
        for mesh,value in original_properties.items():
            if value is None:
                mesh.pop("d5_clay_slots",None)
            else:
                mesh["d5_clay_slots"]=value
        for tree,node in reversed(source_nodes):
            tree.nodes.active=node
        scene["d5_texture_preview"]=prior_flag
    state["undo"].append(rollback_surface)

    def role(obj,mat):
        if mat is None:
            return None
        name=mat.name
        if (obj.get("d5_plan_id") in courtyard_walls and
                name.startswith(("D5_Clay_avlu","D5_Surface_flags"))):
            return "stone"
        if name.startswith("D5_Surface_"):
            return mat.get("d5_surface_role")
        if not name.startswith("D5_Clay_"):
            return None
        key=name[len("D5_Clay_"):].split(".")[0]
        source=obj.get("d5_source_name",obj.name)
        if key=="ahsap":
            return "boards" if source.startswith(("Floor_","Ceiling_")) else "joinery"
        if key=="earth" and source.startswith("Floor_"):
            room=rooms.get(obj.get("d5_plan_id"))
            if room and (room["id"]=="01" or room["kat"]=="zemin"):
                return "flags"
        return {"tas":"stone","istinat":"stone","avlu":"flags",
                "kerpic":"lime","bolme":"inside_plaster","earth":"earth",
                "road":"road","roof":"tile","iron":"iron"}.get(key)

    def view_texture():
        scene["d5_texture_preview"]=True
        for area in main_window().screen.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.shading.type="SOLID"
                space.shading.color_type="TEXTURE"
                space.overlay.show_overlays=False
                area.tag_redraw()

    def material_for(key):
        ident,bump,tint,metallic=SURFACE_SPECS[key]
        row=catalog[ident]
        meters=row.get("meters")
        if not meters or len(meters)!=2 or min(meters)<=0:
            raise RuntimeError(f"No real scale for {ident}")
        paths={k:ROOT/v["path"] for k,v in row["maps"].items()
               if k in {"base","roughness","normal","height","bump"}}
        if not {"base","roughness"}<=set(paths) or not ({"height","bump","normal"}&set(paths)):
            raise RuntimeError(f"Incomplete physical maps: {ident}")
        if any(not p.is_file() for p in paths.values()):
            raise RuntimeError(f"Missing indexed source files: {ident}")
        name="D5_Surface_"+key
        mat=bpy.data.materials.get(name)
        if mat is None or mat.get("d5_source_asset")!=ident:
            # The stone render exposed a world-position / rotated-box normal
            # mismatch. Use the already measured face UVs for planar walls.
            use_normal="height" not in paths and "bump" not in paths
            mat=scanned_material(name,paths,bump_distance=bump,preview_limit=2048,
                                 metallic=metallic,normal=use_normal)
            mat["d5_source_asset"]=ident
            mat["d5_surface_role"]=key
            mat["d5_meters"]=list(meters)
        if key=="stone":
            tree=mat.node_tree
            uv=next((n for n in tree.nodes if n.type=="UVMAP" and
                     n.uv_map=="D5_SurfaceUV"),None)
            new_node=uv is None
            if new_node:
                uv=tree.nodes.new("ShaderNodeUVMap")
                uv.uv_map="D5_SurfaceUV"
                uv.label="Measured face UV, metres"
            old_links=[]
            for node in tree.nodes:
                if node.type!="TEX_IMAGE":
                    continue
                socket=node.inputs["Vector"]
                old_links.append((node,node.projection,tuple(link.from_socket for link in socket.links)))
                node.projection="FLAT"
                tree.links.new(uv.outputs["UV"],socket)
            def restore_stone_mapping():
                for node,projection,links in old_links:
                    for link in list(node.inputs["Vector"].links):
                        tree.links.remove(link)
                    node.projection=projection
                    for source in links:
                        tree.links.new(source,node.inputs["Vector"])
                if new_node:
                    tree.nodes.remove(uv)
            state["undo"].append(restore_stone_mapping)
            log("STONE_MAPPING explicit D5_SurfaceUV for all photographic maps")
        mat.diffuse_color=(*tint,1)
        base=next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.label=="base")
        mat.node_tree.nodes.active=base
        return mat,meters

    def coat_uv(obj,key,meters):
        mesh=obj.data
        if not mesh.polygons:
            return
        layer=mesh.uv_layers.get("D5_SurfaceUV")
        if layer is None:
            previous=mesh.uv_layers.active.name if mesh.uv_layers.active else ""
            old_uv.append((mesh,previous))
            layer=mesh.uv_layers.new(name="D5_SurfaceUV",do_init=False)
            created_uv.append((mesh,layer))
        mesh.uv_layers.active=layer
        layer.active_render=True
        coords=[v.co.copy() for v in mesh.vertices]
        local_lo=[min(p[j] for p in coords) for j in range(3)]
        ext=[max(p[j] for p in coords)-local_lo[j] for j in range(3)]
        longest=max(range(3),key=lambda j:ext[j])
        seed=int.from_bytes(hashlib.sha256(str(obj.get("d5_id",obj.name)).encode()).digest()[:4],"little")
        offset=((seed%997)/997.,((seed//997)%997)/997.)
        prototype=key=="tile" and obj.name.startswith("D5_TilePrototype")
        if prototype:
            # Keep the geometry of each shell, sample one small photographed
            # ceramic area rather than printing a second roof on every tile.
            centers=((.207,.33),(.397,.57),(.589,.43),(.771,.70),(.337,.25),(.841,.52))
            center=centers[seed%len(centers)]
        for poly in mesh.polygons:
            normal=poly.normal
            axis=max(range(3),key=lambda j:abs(normal[j]))
            aa,bb=((1,2),(0,2),(0,1))[axis]
            for li in poly.loop_indices:
                p=coords[mesh.loops[li].vertex_index]
                if prototype:
                    uv=(center[0]+((p.x-local_lo[0])/max(ext[0],1e-6)-.5)*.025,
                        center[1]+((p.y-local_lo[1])/max(ext[1],1e-6)-.5)*.060)
                elif key=="joinery":
                    grain=longest if longest in (aa,bb) else bb
                    cross=aa if aa!=grain else bb
                    uv=((p[cross]-local_lo[cross])/meters[0]+offset[0],
                        (p[grain]-local_lo[grain])/meters[1]+offset[1])
                else:
                    p=obj.matrix_world@p
                    world_normal=obj.matrix_world.to_3x3()@normal
                    world_axis=max(range(3),key=lambda j:abs(world_normal[j]))
                    x,y=((1,2),(0,2),(0,1))[world_axis]
                    uv=(p[x]/meters[0],p[y]/meters[1])
                layer.data[li].uv=uv
        mesh.update()

    batches=defaultdict(list)
    visited=set()
    dedicated=defaultdict(int)
    for obj in sorted(scene.objects,key=lambda o:o.name):
        if obj.type!="MESH":
            continue
        mesh=obj.data
        ptr=mesh.as_pointer()
        if ptr in visited:
            continue
        visited.add(ptr)
        explicit=json.loads(mesh.get("d5_real_slots","{}"))
        for i,mat in enumerate(mesh.materials):
            if str(i) in explicit:
                real=bpy.data.materials.get(explicit[str(i)])
                if real is None:
                    raise RuntimeError(f"Missing preserved material: {explicit[str(i)]}")
                if real!=mat:
                    changed.append((mesh,i,mat))
                    mesh.materials[i]=real
                dedicated[real.name]+=1
                continue
            key=role(obj,mat)
            if key:
                batches[key].append((obj,i,mat))
            elif mat and obj.get("d5_scan_source") and mat.node_tree:
                nodes=mat.node_tree.nodes
                node=next((n for n in nodes if n.type=="TEX_IMAGE" and n.image and
                           n.image.colorspace_settings.name=="sRGB"),None)
                if node and nodes.active!=node:
                    source_nodes.append((mat.node_tree,nodes.active))
                    nodes.active=node
    state["view"].focus_camera("D5_"+FRAMES[0])
    view_texture()
    yield "Avlu · Gerçek taş ve sıva dokuları hazırlanıyor",None
    total=0
    summary=[]
    labels={"stone":"Moloz taş","lime":"Yıpranmış kireç sıva",
            "inside_plaster":"İç sıva","joinery":"Eskimiş doğramalar ve kirişler",
            "boards":"Ahşap döşeme ve tavan","tile":"Gerçek kil kiremit",
            "earth":"Kuru toprak","road":"Eski köy yolu","flags":"Taş döşeme","iron":"Paslı demir"}
    for key in SURFACE_SPECS:
        items=batches.get(key,[])
        if not items:
            continue
        if stone_only and key!="stone":
            ident,_,_,_=SURFACE_SPECS[key]
            mat=bpy.data.materials.get("D5_Surface_"+key)
            if mat is None or any(old!=mat for _,_,old in items):
                raise RuntimeError("Full surface pass required before stone-only correction")
            summary.append({"role":key,"asset":ident,"meters":list(catalog[ident]["meters"]),
                            "material":mat.name,"mesh_slots":len(items)})
            continue
        mat,meters=material_for(key)
        for j,(obj,i,old) in enumerate(items):
            mesh=obj.data
            if old!=mat:
                changed.append((mesh,i,old))
                if mesh not in original_properties:
                    original_properties[mesh]=mesh.get("d5_clay_slots")
                oldnames=json.loads(mesh.get("d5_clay_slots","{}"))
                oldnames.setdefault(str(i),old.name)
                mesh["d5_clay_slots"]=json.dumps(oldnames)
                mesh.materials[i]=mat
            coat_uv(obj,key,meters)
            total+=1
            if (j+1)%18==0 or j+1==len(items):
                yield f"{labels[key]} · {j+1}/{len(items)} gerçek kaplama",None
        summary.append({"role":key,"asset":mat["d5_source_asset"],"meters":list(meters),
                        "material":mat.name,"mesh_slots":len(items)})
        log("SURFACE "+json.dumps(summary[-1]))
        view_texture()
    report={"source_sets":summary,"slots":sum(row["mesh_slots"] for row in summary)+sum(dedicated.values()),
            "dedicated_scan_slots":dict(dedicated),"preview":"SOLID_TEXTURE",
            "geometry_stage":scene.get("d5_chain_stage"),"untextured_reserves_and_water":True}
    scene["d5_surface_draft"]=json.dumps(report)
    (ROOT/"var/agent/D5-surface-pass.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    log(f"SURFACE_DRAFT updated_slots={total} total_slots={report['slots']} sets={len(summary)}; geometry unchanged; not a final render")
    view_texture()
    yield "Avlu · Gerçek tarama kaplamaları, modelleme sürüyor",None


def surface_grey_steps(scene,log):
    """Restore original clay slots for the neutral diagnostic gate."""
    count=0
    for mesh in {o.data for o in scene.objects if o.type=="MESH"}:
        for index,name in json.loads(mesh.get("d5_clay_slots","{}")).items():
            old=bpy.data.materials.get(name)
            if old is None:
                raise RuntimeError(f"Original diagnostic material missing: {name}")
            mesh.materials[int(index)]=old
            count+=1
    scene["d5_texture_preview"]=False
    bpy.app.driver_namespace[JOB]["view"].focus_camera("D5_"+FRAMES[0])
    log(f"GREY_SURFACES restored_slots={count}")
    yield "D5 · Nötr geometri denetimi için özgün malzemeler",None


def shader_trees():
    seen = set()
    for owner in (*bpy.data.materials, *bpy.data.worlds, *bpy.data.lights, *bpy.data.node_groups):
        tree = owner if isinstance(owner, bpy.types.NodeTree) else getattr(owner, "node_tree", None)
        if tree is not None and tree.as_pointer() not in seen:
            seen.add(tree.as_pointer())
            yield tree


def roof_license_steps(scene, log):
    """Third audit: replace the restricted roof scan in the owned working scene."""
    folder = ROOT / "kaynak/materials/clay_roof_tiles_02"
    maps = {
        "basecolor": ("diff_2k.jpg", False),
        "normal": ("nor_gl_2k.jpg", True),
        "roughness": ("rough_2k.jpg", True),
        "height": ("disp_2k.png", True),
    }
    paths = {key: folder / ("clay_roof_tiles_02_" + suffix)
             for key, (suffix, _) in maps.items()}
    if not all(path.is_file() for path in paths.values()):
        raise RuntimeError("Missing indexed Poly Haven roof maps")
    bad = [image for image in bpy.data.images if "roof_26" in image.filepath.lower()]
    kinds = {}
    for image in bad:
        name = Path(image.filepath.replace("\\", "/")).stem.lower()
        matching = [key for key in (*maps, "ambientocclusion", "metallic")
                    if name.endswith("_" + key)]
        if len(matching) != 1:
            raise RuntimeError(f"Unclassified roof image {image.name}")
        kinds[image] = matching[0]
    operations = [(tree, node, kinds[node.image]) for tree in shader_trees()
                  for node in tree.nodes if getattr(node, "image", None) in kinds]
    if any(tree.library is not None for tree, _, _ in operations):
        raise RuntimeError("Restricted image in a linked node tree")
    log(f"ROOF old_images={len(bad)} image_nodes={len(operations)}")
    yield "Avlu · Lisanslı gerçek kil kiremit dokuları hazırlanıyor", FRAMES[0]

    replacement = {}
    for key, path in paths.items():
        if any(kind == key for _, _, kind in operations):
            image = bpy.data.images.load(str(path), check_existing=True)
            image.colorspace_settings.is_data = maps[key][1]
            replacement[key] = image
    affected_trees = {}
    metallic_trees = {}
    for tree, node, kind in operations:
        affected_trees[tree.as_pointer()] = tree
        if kind in replacement:
            node.image = replacement[kind]
            log(f"REPLACED:{tree.name}/{node.name} -> {replacement[kind].name}")
        else:
            if kind == "metallic":
                metallic_trees[tree.as_pointer()] = tree
            log(f"REMOVED:{tree.name}/{node.name} ({kind})")
            tree.nodes.remove(node)
    for tree in metallic_trees.values():
        for node in tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                socket = node.inputs["Metallic"]
                for link in list(socket.links):
                    tree.links.remove(link)
                socket.default_value = 0.0
    yield "Avlu · Eski çatı haritaları temizleniyor", None

    for image in bad:
        image.use_fake_user = False
        if image.users != 0:
            raise RuntimeError(f"Unresolved restricted image reference {image.name}: {image.users}")
        bpy.data.images.remove(image)
    purged = bpy.data.orphans_purge(do_recursive=True)
    remaining = [image.name for image in bpy.data.images
                 if "roof_26" in image.filepath.lower()]
    if remaining:
        raise RuntimeError(f"Restricted images remain: {remaining}")
    log(f"ROOF replaced_nodes={len(operations)} trees={len(affected_trees)} "
        f"purged={purged} remaining={len(remaining)}")
    save_checkpoint(scene, log)
    yield "Avlu · CC0 kiremit dokusu doğrulandı ve kaydedildi", None
