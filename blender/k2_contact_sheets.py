"""Build and render neutral asset catalogues in the single visible Karasu session."""
import json
import math
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
for name in ("asset_catalog", "scan_material", "live_view", "live_render"):
    sys.modules.pop(name, None)
from asset_catalog import inventory, local_source
from scan_material import scanned_material
from live_view import LiveView, main_window, restore_model_view
from live_render import LiveRender

LOG = ROOT / "var" / "agent" / "blender-K2-sheets.log"
OUT = ROOT / "uretim" / "k2"
STATE = bpy.app.driver_namespace
TITLES = {"surfaces": "YÜZEYLER", "furniture": "MOBİLYA VE DOĞRAMA", "objects": "EŞYALAR", "plants": "BİTKİLER"}
COLS = {"surfaces": 8, "furniture": 4, "objects": 5, "plants": 2}
LABELS = {
    "bark":"Ağaç kabuğu", "broken_plaster":"Kırık sıva", "damp_sand":"Nemli kum", "decay_leaves":"Çürük yaprak",
    "decrepit_wallpaper":"Eski duvar kâğıdı", "dirty_carpet":"Kirli halı", "dirty_tiles":"Kirli döşeme", "flaked_paint":"Dökülen boya",
    "floorboards":"Döşeme tahtası", "forest_ground":"Orman zemini", "grey_wood":"Gri ahşap", "leakage":"Akıntı izi",
    "leaves":"Yaprak", "moss_wood":"Yosunlu ahşap", "mossy_cobbles":"Yosunlu parke", "mossy_plaster":"Yosunlu sıva",
    "mossy_stone":"Yosunlu taş", "mud":"Çamur", "oak_wood":"Meşe", "old_wood":"Eski ahşap", "painted_planks":"Boyalı tahta",
    "peeling_timber":"Soyulan ahşap", "plaster":"Sıva", "roof_slates":"Arduvaz", "rough_wood":"Kaba ahşap",
    "rust_decal":"Pas izi", "rust_metal":"Paslı metal", "slate_floor":"Arduvaz zemin", "stone":"Taş", "wallpaper_aged":"Yıpranmış kâğıt",
    "wallpaper_floral":"Çiçekli kâğıt", "worn_leather":"Eskimiş deri",
    "cement_rubble_rinet":"Beton molozu", "damaged_picture_frame_ukpidjpaw":"Kırık çerçeve",
    "dead_branches_qjuwd":"Kuru dallar", "dead_shrubs_vdknafgha":"Kuru çalı (A)", "dead_tree_qletl":"Kuru ağaç I", "dead_tree_rlthg":"Kuru ağaç II",
    "decorative_picture_frame_ukkocfnbw":"Süslü çerçeve", "historic_bazaar_pile_fabric_old_xjghfj0":"Kumaş yığını",
    "historic_mansion_decorative_frame_wood_old_01_wddqejq":"Ahşap çerçeve",
    "historic_mansion_furniture_chair_mixed_damaged_xgthbi3":"Kırık sandalye",
    "historic_mansion_furniture_chair_mixed_old_13_ybmjcaa":"Eski sandalye",
    "historic_mansion_furniture_desk_wood_old_01_ybmifhl":"Yazı masası",
    "historic_mansion_furniture_dresser_wood_old_02_ydlnbiz":"Çekmeceli dolap",
    "historic_mansion_furniture_wardrobe_wood_large_ybmjagg":"Büyük dolap",
    "historic_mansion_furniture_wardrobe_wood_medium_ybmjahd":"Orta dolap",
    "historic_medieval_farm_cauldron_iron_03_xixjefqmw":"Demir kazan",
    "historic_medieval_library_chest_wood_old_07_xcokcfk":"Ahşap sandık",
    "historic_miscellaneous_book_mixed_old_09_xevjab1":"Eski kitap I",
    "historic_miscellaneous_book_mixed_old_12_wlekbia":"Eski kitap II",
    "industrial_abandonedfactory_debris_lamp_metal_rusted_02_xjhoain":"Sanayi lambası",
    "industrial_abandonedfactory_rubble_pile_plaster_corner_02_xettffo":"Sıva molozu",
    "interior_classic_sofa_settee_wood_fabric_ornate_ybmjdb3":"Süslü koltuk",
    "interior_classic_table_writing_oak_antique_ybmjdcp":"Meşe yazı masası",
    "interior_library_book_leather_worn_old_wldobhk":"Deri ciltli kitap",
    "interior_victorian_chair_dining_wood_upholstered_antique_wjglaj3s":"Viktorya sandalyesi",
    "luggage_suitcase_wk2hdie":"Bavul I", "old_damaged_book_vf1fddhiw":"Yıpranmış kitap",
    "old_stove_udmheheqx":"Eski soba", "painted_wooden_door_vmqifgedw":"Boyalı kapı",
    "residential_europeanrural_furniture_bed_wood_single_ybmkfcg":"Avrupa tipi yatak",
    "residential_europeanrural_heater_iron_ybmofbi":"Demir ısıtıcı",
    "urban_asylum_equipment_suitcase_leather_worn_wk2heac":"Deri bavul",
    "urban_shanty_town_blanket_fabric_worn_ycblbew":"Eski örtü",
    "urban_shanty_town_couch_fabric_worn_yihieh2":"Kumaş koltuk",
    "urban_shanty_town_dress_fabric_worn_yb0kagy":"Eski elbise",
    "urban_shanty_town_mattress_fabric_damaged_xmbgfb0":"Eski yatak şiltesi",
    "vintage_flat_iron_wehpcee":"Döküm ütü", "crow":"Karga",
    "antique_l.m._ericsson_phone":"Eski telefon", "dusty_old_piano":"Piyano", "singer_reduced":"Dikiş makinesi",
    "dress_of_a_poor_woman_-_victorian_era":"Viktorya elbisesi", "1830s_frock_coat_unbuttoned":"1830 ceket",
}
WIDTH, HEIGHT = 2048, 1536
BOARD_W, BOARD_H = 24.0, 18.0


def flat_material(name, color, emission=False):
    mat = bpy.data.materials.new(name)
    mat.use_fake_user = True
    shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.9
    if emission:
        shader.inputs["Emission Color"].default_value = (*color, 1.0)
        shader.inputs["Emission Strength"].default_value = 1.0
    return mat


def quad(scene, name, center, width, height, mat, uv_scale=(1.0, 1.0)):
    x, y, z = center
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-width/2,-height/2,0),(width/2,-height/2,0),(width/2,height/2,0),(-width/2,height/2,0)], [], [(0,1,2,3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    u, v = uv_scale
    uv.data.foreach_set("uv", [0,0,u,0,u,v,0,v])
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = (x,y,z)
    mesh.materials.append(mat)
    return obj


def text_line(scene, text, center, size, mat):
    curve = bpy.data.curves.new("K2_Label", "FONT")
    curve.body = text
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size
    obj = bpy.data.objects.new("K2_Label", curve)
    scene.collection.objects.link(obj)
    obj.location = center
    curve.materials.append(mat)
    return obj


def mesh_maps(row):
    paths = [item["path"] for item in row["files"]]
    result = {}
    for key, suffixes in {
        "base": ("_basecolor.jpg", "_diffuse.jpg", "_albedo.jpg"),
        "roughness": ("_roughness.jpg",), "metalness": ("_metalness.jpg",),
        "bump": ("_bump.jpg",), "height": ("_displacement.jpg",),
        "normal": ("_normal.jpg",), "opacity": ("_opacity.jpg",),
    }.items():
        for suffix in suffixes:
            chosen = next((p for p in paths if p.lower().endswith(suffix) and "billboard" not in p.lower()), None)
            if chosen:
                result[key] = local_source(ROOT, chosen)
                break
    return result


class Catalog:
    def __init__(self):
        self.view = LiveView()
        self.original_scene = next((scene for scene in bpy.data.scenes if not scene.name.startswith("K2_Catalog_")), bpy.context.scene)
        self.window = main_window()
        self.groups = inventory(
            json.loads((ROOT/"kaynak"/"material-index.json").read_text(encoding="utf-8-sig")),
            json.loads((ROOT/"kaynak"/"model-index.json").read_text(encoding="utf-8-sig")),
        )
        self.mapping = {}
        index_path = OUT/"catalog-index.json"
        if index_path.exists():
            saved = json.loads(index_path.read_text(encoding="utf-8"))
            for group, rows in self.groups.items():
                prior = saved.get(group, [])
                if (OUT/f"catalog-{group}.png").is_file() and [row["id"] for row in prior] == [row["id"] for row in rows] and not any("error" in row for row in prior):
                    self.mapping[group] = prior
        self.group_iter = iter((group,rows) for group,rows in self.groups.items() if group not in self.mapping)
        self.scene = None
        self.items = []
        self.item_index = 0
        self.renderer = None
        self.created_before = {}
        self.errors = []
        self.restore_attempts = 0
        self.kind = None

    def log(self, message):
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(f"{message}\n")

    def note(self, message):
        self.view.update(message)
        self.log(message)

    def fail(self):
        self.log(traceback.format_exc())
        self.view.update("K2 · Katalog çalışması durdu")
        STATE.pop("karasu_active_catalog", None)
        self.log("EXIT:1")

    def init_scene(self, group, rows):
        self.kind, self.items, self.item_index = group, rows, 0
        self.cols = COLS[group]
        self.rows = math.ceil(len(rows)/self.cols)
        self.cell_w = (BOARD_W-0.8)/self.cols
        self.cell_h = (BOARD_H-2.1)/self.rows
        self.created_before = {
            key: set(getattr(bpy.data, key))
            for key in ("objects","meshes","materials","images","curves","cameras","lights","worlds","armatures","actions","collections")
        }
        scene = bpy.data.scenes.new(f"K2_Catalog_{group}")
        scene.blendermcp_port = 9877
        scene.blendermcp_auto_start_server = False
        scene["karasu_project_root"] = str(ROOT)
        self.window.scene = scene
        self.scene = scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = True
        scene.cycles.adaptive_threshold = 0.03
        scene.cycles.max_bounces = 6
        scene.view_settings.view_transform = "AgX"
        scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
        scene.render.resolution_percentage = 100
        world = bpy.data.worlds.new("K2_NeutralWorld")
        scene.world = world
        background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
        background.inputs["Color"].default_value = (0.55,0.55,0.55,1)
        background.inputs["Strength"].default_value = 0.42
        self.back = flat_material("K2_Catalog_Back", (0.065,0.065,0.065))
        self.panel = flat_material("K2_Catalog_Panel", (0.40,0.40,0.40))
        self.letters = flat_material("K2_Catalog_Letters", (0.83,0.83,0.83), emission=True)
        self.cell_letters = flat_material("K2_Cell_Letters", (0.013,0.013,0.013), emission=True)
        quad(scene, "K2_Background", (0,0,-0.04), BOARD_W+1, BOARD_H+1, self.back)
        text_line(scene, f"KARASU KONAĞI  /  {TITLES[group]}", (0,BOARD_H/2-0.47,0.1), 0.48, self.letters)
        text_line(scene, f"{len(rows)} kaynak · Nötr ışık · Görsel ön inceleme", (0,BOARD_H/2-1.02,0.1), 0.24, self.letters)
        footer = "Yüzey örneği: 1,6 m genişlik · Şeffaf izler: tam kaynak" if group == "surfaces" else "Nesneler hücreye sığdırıldı · Gerçek boyutlar ayrıca doğrulanır."
        text_line(scene, footer, (0,-BOARD_H/2+0.26,0.1), 0.23, self.letters)
        camera_data = bpy.data.cameras.new("K2_CatalogCamera")
        camera_data.type = "ORTHO"
        camera_data.ortho_scale = BOARD_W
        camera = bpy.data.objects.new("K2_CatalogCamera", camera_data)
        scene.collection.objects.link(camera)
        camera.location = (0,0,60)
        scene.camera = camera
        lights = (
            (("K2_Key", (-21,10,11), 6000, 9), ("K2_Fill", (11,-9,16), 1400, 18))
            if group == "surfaces" else
            (("K2_Key", (-12,9,19), 5000, 14), ("K2_Fill", (11,-9,16), 2600, 16))
        )
        for name, loc, energy, size in lights:
            data = bpy.data.lights.new(name, "AREA")
            data.energy = energy
            data.shape = "DISK"
            data.size = size
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
            obj.location = loc
            obj.rotation_euler = (-Vector(loc)).to_track_quat("-Z","Y").to_euler()
        self.mapping[group] = []
        bpy.context.view_layer.update()
        for area in self.window.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.type = "MATERIAL"
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = -4
        self.note(f"K2 · {TITLES[group]} · {len(rows)} kaynak hazırlanıyor")

    def position(self, index):
        column, row = index % self.cols, index // self.cols
        return (-BOARD_W/2+0.4+(column+0.5)*self.cell_w,
                BOARD_H/2-1.45-(row+0.5)*self.cell_h)

    def surface(self, row, x, y):
        width = self.cell_w*0.87
        height = self.cell_h*0.75
        maps = {key:local_source(ROOT, value["path"]) for key,value in row["maps"].items() if key in {"base","normal","roughness","height","bump","opacity","metalness"}}
        mat = scanned_material(f"K2_S_{row['id']}", maps, preview_limit=1024,
                               bump_distance=min(0.035, max(0.002, row.get("height", 0.008)*0.45)),
                               normal=row.get("normal_convention") == "OpenGL")
        # Surface cards show a consistent physical sample of about 1.6 m; decals show one source tile.
        mx, my = row.get("meters") or (1,1)
        if row.get("type") in {"decal","cutout"}:
            aspect = mx/my
            width, height = min(width,height*aspect), min(height,width/aspect)
            uv_scale = (1,1)
        else:
            uv_scale = (1.6/mx, 1.6*height/width/my)
        quad(self.scene, f"K2_Swatch_{row['id']}", (x,y+0.14,0.03), width, height, mat, uv_scale)

    def model(self, row, x, y):
        before = set(bpy.data.objects)
        files = row.get("geometry") or [item["path"] for item in row["files"] if Path(item["path"]).suffix.lower() in {".gltf",".glb",".fbx"}]
        if not files:
            raise ValueError("No model geometry")
        path = local_source(ROOT, files[0])
        area = next(area for area in self.window.screen.areas if area.type == "VIEW_3D")
        region = next(region for region in area.regions if region.type == "WINDOW")
        with bpy.context.temp_override(window=self.window, area=area, region=region):
            if path.suffix.lower() == ".fbx":
                result = bpy.ops.import_scene.fbx(filepath=str(path))
            elif path.suffix.lower() in {".glb",".gltf"}:
                result = bpy.ops.import_scene.gltf(filepath=str(path))
            else:
                raise ValueError(f"Unsupported model: {path.suffix}")
        if "FINISHED" not in result:
            raise RuntimeError(f"Import: {result}")
        imported = set(bpy.data.objects)-before
        meshes = [obj for obj in imported if obj.type=="MESH"]
        if not meshes:
            raise RuntimeError("No imported meshes")
        if row.get("provider") == "fab":
            mat = scanned_material(f"K2_M_{row['id']}", mesh_maps(row), preview_limit=1024,
                                   bump_distance=0.003, metallic=0.0)
            for obj in meshes:
                if obj.data.uv_layers.active is None and not obj.data.uv_layers:
                    raise RuntimeError(f"No source UV: {obj.name}")
                obj.data.materials.clear()
                obj.data.materials.append(mat)
        else:
            # glTF materials already carry the source PBR channels.
            for obj in meshes:
                for slot in obj.material_slots:
                    if slot.material is not None:
                        slot.material.use_fake_user = True
        bpy.context.view_layer.update()
        azimuth = -152 if row["id"] == "dusty_old_piano" else 28
        rotate = Matrix.Rotation(math.radians(-52),4,"X") @ Matrix.Rotation(math.radians(azimuth),4,"Z")
        depsgraph = bpy.context.evaluated_depsgraph_get()
        snapshots = []
        lows, highs = [], []
        for source in meshes:
            evaluated = source.evaluated_get(depsgraph)
            data = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
            data.transform(rotate @ evaluated.matrix_world)
            data.update()
            coords = np.empty(len(data.vertices)*3,dtype=np.float32)
            data.vertices.foreach_get("co",coords)
            coords = coords.reshape(-1,3)
            if not len(coords) or not np.isfinite(coords).all():
                raise RuntimeError(f"Invalid evaluated geometry: {source.name}")
            lows.append(coords.min(axis=0))
            highs.append(coords.max(axis=0))
            obj = bpy.data.objects.new("K2_Inspect_"+row["id"],data)
            self.scene.collection.objects.link(obj)
            snapshots.append(obj)
        for obj in imported:
            bpy.data.objects.remove(obj,do_unlink=True)
        lo = Vector(np.min(lows,axis=0).tolist())
        hi = Vector(np.max(highs,axis=0).tolist())
        size = hi-lo
        if size.x<=0 or size.y<=0:
            raise RuntimeError("Invalid model bounds")
        scale = min(self.cell_w*0.78/size.x, self.cell_h*0.68/size.y)
        center = (lo+hi)*0.5
        transform = Matrix.Translation(Vector((x,y+0.17,0.10))) @ Matrix.Scale(scale,4) @ Matrix.Translation(Vector((-center.x,-center.y,-lo.z)))
        for obj in snapshots:
            obj.matrix_world = transform
        bpy.context.view_layer.update()
        return {"vertices":sum(len(obj.data.vertices) for obj in snapshots),"geometry":str(path.relative_to(ROOT)).replace("\\","/"),"display":"evaluated mesh; upright orientation"}

    def build_item(self):
        try:
            if self.item_index >= len(self.items):
                self.start_render()
                return None
            index = self.item_index
            row = self.items[index]
            ident = row["id"]
            x,y = self.position(index)
            quad(self.scene, "K2_Cell", (x,y,-0.015), self.cell_w*0.96, self.cell_h*0.96, self.panel)
            self.note(f"K2 · {TITLES[self.kind]} · {index+1}/{len(self.items)} · {LABELS.get(ident,ident)}")
            entry = {"index":index+1, "id":ident, "label":LABELS.get(ident,ident)}
            before = set(bpy.data.objects)
            try:
                if self.kind == "surfaces":
                    self.surface(row,x,y)
                else:
                    entry.update(self.model(row,x,y))
            except Exception as error:
                for obj in set(bpy.data.objects)-before:
                    bpy.data.objects.remove(obj, do_unlink=True)
                entry["error"] = str(error)
                self.errors.append(f"{ident}: {error}")
                self.log(f"ASSET_ERROR:{ident}: {error}")
                text_line(self.scene,"AÇILAMADI",(x,y+0.16,0.25),min(0.25,self.cell_w/15),self.letters)
            label = f"{index+1:02d} · {entry['label']}"
            text_line(self.scene,label,(x,y-self.cell_h*0.40,0.15),min(0.28,self.cell_w/max(len(label)*0.57,1)),self.cell_letters)
            self.mapping[self.kind].append(entry)
            self.item_index += 1
            return 0.25
        except Exception:
            self.fail()
            return None

    def start_render(self):
        self.note(f"K2 · {TITLES[self.kind]} · canlı katalog renderı")
        bpy.context.view_layer.update()
        # The source objects remain in their saved studio scene; this is the current working catalogue.
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"catalog-working.blend"))
        name = f"catalog-{self.kind}.png"
        self.renderer = LiveRender(self.scene, ROOT, f"K2-catalog-{self.kind}", [(name,WIDTH,HEIGHT,16,None)], lambda _: None)
        self.renderer.start()
        bpy.app.timers.register(self.wait_render, first_interval=0.8)

    def release_scene(self):
        previous = self.scene
        if previous is None:
            return
        self.window.scene = self.original_scene
        bpy.data.scenes.remove(previous)
        for obj in list(set(bpy.data.objects)-self.created_before["objects"]):
            bpy.data.objects.remove(obj, do_unlink=True)
        for key in ("meshes","curves","armatures","actions","cameras","lights","materials","images","worlds","collections"):
            collection = getattr(bpy.data,key)
            for datablock in list(set(collection)-self.created_before[key]):
                if hasattr(datablock, "use_fake_user"):
                    datablock.use_fake_user = False
                if datablock.users == 0:
                    collection.remove(datablock)
        self.scene = None

    def wait_render(self):
        try:
            if STATE.get("karasu_active_render") is not None:
                return 0.8
            log = self.renderer.log_path.read_text(encoding="utf-8")
            if not log.rstrip().endswith("EXIT:0"):
                raise RuntimeError(f"Catalogue render failed: {self.kind}")
            self.log(f"RENDERED:{self.kind} {len(self.items)}")
            (OUT/"catalog-index.json").write_text(json.dumps(self.mapping,ensure_ascii=False,indent=2),encoding="utf-8")
            # Keep the last completed image on screen; earlier temporary catalogues may be released.
            bpy.app.timers.register(self.next_group, first_interval=0.8)
            return None
        except Exception:
            self.fail()
            return None

    def next_group(self):
        try:
            if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
                raise RuntimeError("Another heavy job is running")
            if not restore_model_view():
                self.restore_attempts += 1
                if self.restore_attempts > 12:
                    raise RuntimeError("Could not restore model viewport")
                return 0.4
            self.restore_attempts = 0
            item = next(self.group_iter,None)
            if item is None:
                self.view = LiveView()
                self.note(f"K2 · Dört katalog hazır · {sum(len(rows) for rows in self.mapping.values())} kayıt")
                self.log("ASSET_ERRORS:"+str(len(self.errors)))
                STATE.pop("karasu_active_catalog",None)
                self.log("EXIT:"+str(int(bool(self.errors))))
                return None
            if self.scene is not None:
                self.release_scene()
            self.view = LiveView()
            self.init_scene(*item)
            bpy.app.timers.register(self.build_item,first_interval=0.5)
            return None
        except Exception:
            self.fail()
            return None


if bpy.app.background or bpy.context.scene.blendermcp_port != 9877 or STATE.get("karasu_active_catalog") is not None:
    raise RuntimeError("An idle visible Karasu session is required")
if not Path(bpy.data.filepath).resolve().is_relative_to(ROOT):
    raise RuntimeError("Wrong project")
LOG.write_text("K2 live neutral catalogue\n",encoding="utf-8")
catalog = Catalog()
STATE["karasu_active_catalog"] = catalog
bpy.app.timers.register(catalog.next_group,first_interval=0.4)
print("K2 catalogues queued")
