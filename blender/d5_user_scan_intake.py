"""Import the five user-acquired scans in the owned visible Blender session.

No house geometry is edited. Preserve original scan dimensions and UVs in
separate library files; scale and orientation must be calibrated for placement.
An appended source .blend supplies mesh data only, never scenes or scripts.
"""
import json
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
for module in ("live_view", "scan_material", "asset_catalog"):
    sys.modules.pop(module, None)
from live_view import LiveView, main_window, restore_model_view
from scan_material import scanned_material
from asset_catalog import local_source

LOG = ROOT / "var/agent/blender-D5-user-scans.log"
OUT = ROOT / "uretim/D5/source-library"
STATE = bpy.app.driver_namespace
SOURCES = (
    ("pared_interior_adobe", "Samanlı kerpiç", {"base": "textures/model.jpeg"}),
    ("rotted_wood", "Çürümüş ahşap", {"base": "source/Model-low/Model.png"}),
    ("broken_spruce_beam", "Kırık kiriş", {}),
    ("rotting_wooden_post", "Sudan çürümüş direk",
     {"base": "textures/tex_u1_v1_diffuse.jpeg", "normal": "textures/tex_u1_v1_normal.jpeg"}),
    ("roof_rubble_pile_debris", "Kırık kiremit yığını",
     {"base": "textures/albedo.jpeg", "roughness": "textures/roughnes@channels=G.png",
      "normal": "textures/normal.jpeg"}),
)


def log(message):
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(str(message) + "\n")


class Intake:
    def __init__(self):
        self.window = main_window()
        self.original = self.window.scene
        self.scene = bpy.data.scenes.new("D5_SourceIntake")
        self.scene.blendermcp_port = 9877
        self.scene.blendermcp_auto_start_server = False
        self.scene["karasu_project_root"] = str(ROOT)
        self.window.scene = self.scene
        self.view = LiveView()
        self.records = {r["id"]: r for r in json.loads((ROOT / "kaynak/model-index.json").read_text(encoding="utf-8-sig"))}
        self.items = iter(SOURCES)
        self.results = []
        self.current = None
        self.before = None
        self.count = 0

    def discard(self):
        if self.before is not None:
            for obj in list(set(bpy.data.objects) - self.before["objects"]):
                bpy.data.objects.remove(obj, do_unlink=True)
            for name in ("collections", "meshes", "curves", "armatures", "actions", "materials", "images"):
                items = getattr(bpy.data, name)
                for item in list(set(items) - self.before[name]):
                    if item.users == 0 or (item.users == 1 and item.use_fake_user):
                        item.use_fake_user = False
                        if item.users == 0:
                            items.remove(item)
            self.before = None

    def import_scan(self, ident, maps):
        row = self.records[ident]
        path = local_source(ROOT, row["geometry"][0])
        extension = path.suffix.lower()
        previous = set(bpy.data.objects)
        if extension == ".blend":
            # Only mesh data, not startup scenes, text blocks, object drivers,
            # rig scripts or arbitrary source transforms. Calibrate placement
            # explicitly from the scan when reused.
            with bpy.data.libraries.load(str(path), link=False) as (source, dest):
                dest.meshes = list(source.meshes)
            for i, mesh in enumerate(dest.meshes):
                if mesh is None:
                    continue
                obj = bpy.data.objects.new(f"ScanMesh_{ident}_{i:02}", mesh)
                self.scene.collection.objects.link(obj)
        else:
            area = next(a for a in self.window.screen.areas if a.type == "VIEW_3D")
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(window=self.window, area=area, region=region):
                if extension == ".fbx":
                    result = bpy.ops.import_scene.fbx(filepath=str(path))
                elif extension == ".obj":
                    result = bpy.ops.wm.obj_import(filepath=str(path), validate_meshes=True)
                elif extension in (".gltf", ".glb"):
                    result = bpy.ops.import_scene.gltf(filepath=str(path))
                else:
                    raise RuntimeError(f"Unsupported source: {extension}")
            if "FINISHED" not in result:
                raise RuntimeError(f"Import failed: {result}")
        imported = [o for o in set(bpy.data.objects) - previous if o.type == "MESH"]
        if not imported:
            raise RuntimeError("No mesh objects imported")
        if maps:
            base = ROOT / "kaynak/models" / ident
            textures = {k: local_source(ROOT, (base / p).relative_to(ROOT).as_posix())
                        for k, p in maps.items()}
            mat = scanned_material("D5_Scan_" + ident, textures, normal="normal" in textures)
            for obj in imported:
                if not obj.data.uv_layers:
                    raise RuntimeError(f"Scan mesh lacks UVs: {obj.name}")
                obj.data.materials.clear()
                obj.data.materials.append(mat)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        collection = bpy.data.collections.new("D5_Scan_" + ident)
        self.scene.collection.children.link(collection)
        snapshots = []
        for i, obj in enumerate(imported):
            evaluated = obj.evaluated_get(dg)
            mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=dg)
            mesh.transform(evaluated.matrix_world)
            mesh.update()
            snapshot = bpy.data.objects.new(f"{ident}_{i:02}", mesh)
            collection.objects.link(snapshot)
            snapshots.append(snapshot)
        for obj in set(bpy.data.objects) - previous - set(snapshots):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.view_layer.update()
        corners = [obj.matrix_world @ Vector(p) for obj in snapshots for p in obj.bound_box]
        lo = [min(p[i] for p in corners) for i in range(3)]
        hi = [max(p[i] for p in corners) for i in range(3)]
        dims = [hi[i] - lo[i] for i in range(3)]
        if not all(d > 0 for d in dims):
            raise RuntimeError(f"Invalid scan bounds: {dims}")
        images = {}
        for obj in snapshots:
            for slot in obj.material_slots:
                mat = slot.material
                if mat and mat.node_tree:
                    for node in mat.node_tree.nodes:
                        if node.type == "TEX_IMAGE" and node.image:
                            img = node.image
                            images[img.name] = {"size": list(img.size), "packed": img.packed_file is not None}
        dest = OUT / (ident + ".blend")
        # Write only this collection and its dependencies; do not save the
        # working house file or change its current path.
        bpy.data.libraries.write(str(dest), {collection}, path_remap="RELATIVE_ALL", fake_user=True, compress=True)
        with bpy.data.libraries.load(str(dest), link=False) as (src, dst):
            if collection.name not in src.collections:
                raise RuntimeError("Written collection not found in library")
        row_out = {"id": ident, "source": row["geometry"][0], "library": str(dest.relative_to(ROOT)).replace("\\", "/"),
                   "objects": len(snapshots), "vertices": sum(len(o.data.vertices) for o in snapshots),
                   "faces": sum(len(o.data.polygons) for o in snapshots), "uv_meshes": sum(bool(o.data.uv_layers) for o in snapshots),
                   "source_bounds_units": dims, "source_scale_verified": False,
                   "source_object_transform_preserved": extension != ".blend",
                   "images": images, "visual_status": "imported; production scale and shot acceptance pending"}
        self.results.append(row_out)
        log(json.dumps(row_out, ensure_ascii=False))
        for obj in self.scene.objects:
            obj.select_set(False)
        for obj in snapshots:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = snapshots[0]
        for area in self.window.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.type = "SOLID"
                space.shading.color_type = "TEXTURE"
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(window=self.window, area=area, region=region):
                    bpy.ops.view3d.view_selected(use_all_regions=False)
        return collection

    def tick(self):
        try:
            self.discard()
            item = next(self.items, None)
            if item is None:
                (OUT / "index.json").write_text(json.dumps(self.results, ensure_ascii=False, indent=2), encoding="utf-8")
                self.window.scene = self.original
                bpy.data.scenes.remove(self.scene)
                self.view.update("D5 · Beş kaynak tarama arşivlendi")
                STATE.pop("karasu_d5_source_intake", None)
                log("EXIT:0")
                return None
            ident, title, maps = item
            self.count += 1
            self.view.update(f"D5 · Kaynak {self.count}/5 · {title}")
            self.before = {k: set(getattr(bpy.data, k)) for k in
                           ("objects", "collections", "meshes", "curves", "armatures", "actions", "materials", "images")}
            self.current = self.import_scan(ident, maps)
            return 1.5
        except Exception:
            log(traceback.format_exc())
            self.window.scene = self.original
            self.view.update("D5 · Kaynak aktarımı durdu")
            STATE.pop("karasu_d5_source_intake", None)
            log("EXIT:1")
            return None


def start():
    try:
        if bpy.app.background or bpy.context.scene.blendermcp_port != 9877:
            raise RuntimeError("Visible owned Blender session required")
        if any(bpy.app.is_job_running(j) for j in ("RENDER", "OBJECT_BAKE")):
            raise RuntimeError("Another heavy job is running")
        if not restore_model_view():
            return .4
        if STATE.get("karasu_d5_source_intake") is not None:
            raise RuntimeError("Source intake already running")
        OUT.mkdir(parents=True, exist_ok=True)
        LOG.write_text("D5 user-acquired source library intake\n", encoding="utf-8")
        intake = Intake()
        STATE["karasu_d5_source_intake"] = intake
        bpy.app.timers.register(intake.tick, first_interval=.35)
    except Exception:
        log(traceback.format_exc())
        log("EXIT:1")
    return None


if __name__ == "__main__":
    bpy.app.timers.register(start, first_interval=.2)
    print("D5 visible source library intake queued")
