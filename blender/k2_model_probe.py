"""Inspect one reusable scanned prop in the live project window; no house geometry."""
import traceback
from pathlib import Path

import blf
import bpy

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "kaynak" / "models" / "vintage_flat_iron_wehpcee"
LOG = ROOT / "var" / "agent" / "blender-K2-model.log"
OUTPUT = ROOT / "uretim" / "k2" / "model-probe.blend"
STATE = bpy.app.driver_namespace
label = {"text": "K2 · Kaynak model hazırlanıyor"}
objects = []


def note(text):
    label["text"] = text
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"{text}\n")
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def draw():
    blf.position(0, 24, 36, 0)
    blf.size(0, 21)
    blf.color(0, 1.0, 0.94, 0.78, 1.0)
    blf.draw(0, label["text"])


def install_label():
    old = STATE.pop("karasu_live_label", None)
    if old is not None:
        bpy.types.SpaceView3D.draw_handler_remove(old, "WINDOW")
    STATE["karasu_live_label"] = bpy.types.SpaceView3D.draw_handler_add(
        draw, (), "WINDOW", "POST_PIXEL"
    )


def choose_file(pattern):
    matches = sorted(MODEL_DIR.glob(pattern))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one source file for {pattern}, found {len(matches)}")
    return matches[0]


def setup():
    note("K2 · 1/3 · Eski ütünün taranmış modeli açılıyor")
    if bpy.data.filepath or bpy.context.scene.get("karasu_project_root") != str(ROOT):
        raise RuntimeError("The probe requires the new unsaved Karasu session")
    if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
        raise RuntimeError("A heavy Blender job is already running")
    for name in ("Cube", "Camera", "Light"):
        obj = bpy.context.scene.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
    previous = set(bpy.data.objects)
    result = bpy.ops.import_scene.fbx(filepath=str(choose_file("*_High.fbx")))
    if "FINISHED" not in result:
        raise RuntimeError(f"FBX import failed: {result}")
    objects.extend(obj for obj in bpy.data.objects if obj not in previous and obj.type == "MESH")
    if not objects:
        raise RuntimeError("No meshes imported")
    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.show_region_ui = False
            space.shading.type = "SOLID"
            region = next(region for region in area.regions if region.type == "WINDOW")
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.view3d.view_selected(use_all_regions=False)
    return 0.7


def material():
    note("K2 · 2/3 · Taranmış renk, pürüzlülük ve kabartı uygulanıyor")
    mat = bpy.data.materials.get("K2_Vintage_Iron_Scan") or bpy.data.materials.new("K2_Vintage_Iron_Scan")
    mat.use_fake_user = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    principled = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")

    def texture(pattern, label_text, color_space):
        image = bpy.data.images.load(str(choose_file(pattern)), check_existing=True)
        image.colorspace_settings.name = color_space
        node = nodes.new("ShaderNodeTexImage")
        node.label = label_text
        node.image = image
        return node

    base = texture("*_BaseColor.jpg", "Base color", "sRGB")
    rough = texture("*_Roughness.jpg", "Roughness", "Non-Color")
    bump_image = texture("*_Bump.jpg", "Bump", "Non-Color")
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.002
    bump.inputs["Strength"].default_value = 0.35
    links.new(base.outputs["Color"], principled.inputs["Base Color"])
    links.new(rough.outputs["Color"], principled.inputs["Roughness"])
    links.new(bump_image.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], principled.inputs["Normal"])
    principled.inputs["Metallic"].default_value = 0.65
    for obj in objects:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.type = "MATERIAL"
    return 1.0


def save():
    note("K2 · 3/3 · Kaynak model hazır; deneme sahnesi kaydediliyor")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
    meshes = len(objects)
    vertices = sum(len(obj.data.vertices) for obj in objects)
    note(f"Model proof: {meshes} meshes, {vertices} vertices, saved to {OUTPUT}")
    note("K2 · Kaynak model hazır — render ve temas sayfaları sırada")
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write("EXIT:0\n")
    return None


steps = iter((setup, material, save))


def tick():
    try:
        return next(steps)()
    except Exception:
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(traceback.format_exc())
            handle.write("EXIT:1\n")
        label["text"] = "K2 · Kaynak model denemesi durdu"
        return None


LOG.parent.mkdir(parents=True, exist_ok=True)
LOG.write_text("K2 live source model\n", encoding="utf-8")
install_label()
bpy.app.timers.register(tick, first_interval=0.4)
print("K2 source model queued")
