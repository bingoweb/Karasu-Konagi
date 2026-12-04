"""Live diffuse lightmap bake on the copied scan, not on a house."""
import math
import sys
import time
import traceback
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
sys.modules.pop("live_view", None)
from live_view import LiveView, restore_model_view

LOG = ROOT / "var" / "agent" / "blender-K2-bake-hdr.log"
OUTPUT = ROOT / "uretim" / "k2" / "iron-lightmap-linear.exr"
PREVIEW = ROOT / "uretim" / "k2" / "iron-lightmap-preview.png"
STATE = bpy.app.driver_namespace


class BakeProbe:
    def __init__(self):
        self.view = LiveView()
        self.scene = bpy.context.scene
        self.mesh = None
        self.source_materials = []
        self.original_uv = None
        self.original_render_uv = None
        self.target = None
        self.editor = None
        self.editor_type = None
        self.handlers = []
        self.terminal = None
        self.started = 0.0
        self.running_seen = False
        self.image_seen = False
        self.restore_attempts = 0

    def log(self, line):
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(f"{line}\n")

    def show(self, line):
        self.view.update(line)
        self.log(line)

    def restore_material(self):
        if self.mesh is None:
            return
        if bpy.context.object == self.mesh and self.mesh.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        if self.source_materials:
            self.mesh.data.materials.clear()
            for material in self.source_materials:
                self.mesh.data.materials.append(material)
        layers = self.mesh.data.uv_layers
        if self.original_uv is not None:
            index = layers.find(self.original_uv)
            if index < 0:
                raise RuntimeError("Source UV layer disappeared")
            layers.active_index = index
        if self.original_render_uv is not None:
            layer = layers.get(self.original_render_uv)
            if layer is None:
                raise RuntimeError("Source render UV layer disappeared")
            layer.active_render = True

    def cleanup(self, status):
        for collection, callback in self.handlers:
            if callback in collection:
                collection.remove(callback)
        self.restore_material()
        STATE.pop("karasu_active_bake", None)
        self.log(f"EXIT:{status}")

    def fail(self):
        self.log(traceback.format_exc())
        self.view.update("K2 · Işık pişirme doğrulaması durdu")
        self.cleanup(1)

    def complete(self, *_):
        self.terminal = "complete"

    def cancel(self, *_):
        self.terminal = "cancelled"

    def return_to_model(self):
        try:
            if bpy.app.background or self.scene.blendermcp_port != 9877:
                raise RuntimeError("Visible Karasu session required")
            if not Path(bpy.data.filepath).resolve().is_relative_to(ROOT.resolve()):
                raise RuntimeError("Wrong project scene")
            if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
                raise RuntimeError("Another heavy job is running")
            if OUTPUT.exists() or PREVIEW.exists():
                raise RuntimeError("Lightmap already exists; preserve the evidence")
            if not restore_model_view():
                self.restore_attempts += 1
                self.log(f"RESTORE_SCREEN:{self.restore_attempts}")
                if self.restore_attempts > 12:
                    raise RuntimeError("Temporary render screen nesting did not unwind")
                return 0.4
            self.show("K2 · 1/3 · İkinci UV haritası hazırlanıyor")
            bpy.app.timers.register(self.prepare_uv, first_interval=0.8)
        except Exception:
            self.fail()
        return None

    def viewport_context(self):
        for window in bpy.context.window_manager.windows:
            area = next((area for area in window.screen.areas if area.type == "VIEW_3D"), None)
            if area is not None:
                region = next(region for region in area.regions if region.type == "WINDOW")
                return window, area, region
        raise RuntimeError("No visible model viewport")

    def prepare_uv(self):
        try:
            window, area, region = self.viewport_context()
            self.mesh = next(obj for obj in self.scene.objects if obj.type == "MESH" and obj.name != "K2_StudioFloor")
            self.source_materials = list(self.mesh.data.materials)
            uv_layers = self.mesh.data.uv_layers
            source_names = [layer.name for layer in uv_layers if layer.name != "K2_Lightmap"]
            active = uv_layers.active
            render_name = next((layer.name for layer in uv_layers if layer.active_render and layer.name != "K2_Lightmap"), None)
            if active is not None and active.name in source_names:
                self.original_uv = active.name
            elif len(source_names) == 1:
                self.original_uv = source_names[0]
                self.log(f"RECOVER_SOURCE_UV:{self.original_uv}")
            else:
                raise RuntimeError("Original scan UV mapping is ambiguous")
            self.original_render_uv = render_name or self.original_uv
            if uv_layers.get("K2_Lightmap") is None:
                uv_layers.new(name="K2_Lightmap", do_init=False)
            self.mesh.data.uv_layers.active_index = self.mesh.data.uv_layers.find("K2_Lightmap")
            for obj in bpy.context.selected_objects:
                obj.select_set(False)
            self.mesh.select_set(True)
            bpy.context.view_layer.objects.active = self.mesh
            with bpy.context.temp_override(window=window, area=area, region=region):
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_all(action="SELECT")
                bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.025)
                bpy.ops.object.mode_set(mode="OBJECT")
            layers = self.mesh.data.uv_layers
            if layers.get("K2_Lightmap") is None or layers.get(self.original_uv) is None:
                raise RuntimeError("UV layer missing after unwrap")
            self.log(f"UV:{len(layers)} layers; bake=K2_Lightmap; source={self.original_uv}")
            self.show("K2 · 2/3 · Işık haritası ve görüntü alanı hazırlanıyor")
            bpy.app.timers.register(self.prepare_target, first_interval=0.7)
        except Exception:
            self.fail()
        return None

    def prepare_target(self):
        try:
            window, area, region = self.viewport_context()
            self.target = bpy.data.images.new("K2_IronLightmapLinear", width=512, height=512, alpha=False, float_buffer=True)
            self.target.colorspace_settings.name = "Non-Color"
            material = bpy.data.materials.new("K2_LightmapTarget")
            material.use_fake_user = True
            nodes = material.node_tree.nodes
            bsdf = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Base Color"].default_value = (0.7, 0.7, 0.7, 1)
            bsdf.inputs["Metallic"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 1.0
            target_node = nodes.new("ShaderNodeTexImage")
            target_node.image = self.target
            nodes.active = target_node
            target_node.select = True
            self.mesh.data.materials.clear()
            self.mesh.data.materials.append(material)
            self.scene.render.engine = "CYCLES"
            self.scene.cycles.device = "CPU"
            self.scene.cycles.samples = 96
            self.scene.render.bake.use_selected_to_active = False
            self.scene.render.bake.margin = 8
            self.editor = next((item for item in window.screen.areas if item.type == "IMAGE_EDITOR"), None)
            if self.editor is None:
                self.editor = next((item for item in window.screen.areas if item.type == "PROPERTIES"), None)
            if self.editor is None:
                self.editor = next((item for item in window.screen.areas if item != area and item.type == "OUTLINER"), None)
            if self.editor is None:
                raise RuntimeError("No adjacent area available for the bake image")
            self.editor_type = self.editor.type
            self.editor.type = "IMAGE_EDITOR"
            self.editor.spaces.active.image = self.target
            self.scene.render.bake.target = "IMAGE_TEXTURES"
            self.scene.render.bake.save_mode = "INTERNAL"
            self.show("K2 · 3/3 · 512 × 512 ışık haritası canlı pişirilecek")
            bpy.app.timers.register(self.launch, first_interval=3.0)
        except Exception:
            self.fail()
        return None

    def launch(self):
        try:
            window, area, region = self.viewport_context()
            for name, handler in (("object_bake_complete", self.complete), ("object_bake_cancel", self.cancel)):
                collection = getattr(bpy.app.handlers, name, None)
                if collection is None:
                    raise RuntimeError(f"Missing bake lifecycle handler: {name}")
                collection.append(handler)
                self.handlers.append((collection, handler))
            self.started = time.monotonic()
            with bpy.context.temp_override(window=window, area=area, region=region):
                result = bpy.ops.object.bake(
                    "INVOKE_DEFAULT", type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"},
                    uv_layer="K2_Lightmap", margin=8, use_clear=True, target="IMAGE_TEXTURES", save_mode="INTERNAL"
                )
            self.log(f"INVOKE:{sorted(result)}")
            if "RUNNING_MODAL" not in result:
                raise RuntimeError("Bake did not start as an interactive job")
            self.running_seen = bpy.app.is_job_running("OBJECT_BAKE")
            self.image_seen = self.running_seen and self.editor.spaces.active.image == self.target
            bpy.app.timers.register(self.poll, first_interval=0.1)
        except Exception:
            self.fail()
        return None

    def poll(self):
        try:
            running = bpy.app.is_job_running("OBJECT_BAKE")
            if running:
                self.running_seen = True
                if self.editor.spaces.active.image == self.target:
                    self.image_seen = True
                    self.editor.tag_redraw()
                return 0.1
            if self.terminal == "cancelled":
                raise RuntimeError("Bake cancelled")
            if self.terminal != "complete":
                if time.monotonic() - self.started > 180:
                    raise RuntimeError("No bake completion event")
                return 0.15
            if not self.running_seen or not self.image_seen:
                raise RuntimeError("Visible bake job was not observed")
            pixels = np.empty(512 * 512 * 4, dtype=np.float32)
            self.target.pixels.foreach_get(pixels)
            rgb = pixels.reshape(512, 512, 4)[:, :, :3]
            if not np.isfinite(rgb).all() or float(rgb.std()) < 0.005 or float(rgb.max()) < 0.05:
                raise RuntimeError("Bake has no useful light information")
            self.target.filepath_raw = str(OUTPUT)
            self.target.file_format = "OPEN_EXR"
            self.target.save()
            if not OUTPUT.is_file() or OUTPUT.stat().st_size < 100:
                raise RuntimeError("Bake output missing")
            if OUTPUT.open("rb").read(4) != bytes((0x76, 0x2f, 0x31, 0x01)):
                raise RuntimeError("Invalid OpenEXR output")
            # The EXR is the linear source; this bounded display image is only a preview.
            exposure = max(1.0, float(np.percentile(rgb[rgb > 0.001], 99.5)))
            mapped = np.maximum(rgb, 0) / (np.maximum(rgb, 0) + exposure)
            preview_pixels = np.ones((512, 512, 4), dtype=np.float32)
            preview_pixels[:, :, :3] = np.sqrt(mapped)
            preview = bpy.data.images.new("K2_IronLightmapPreview", width=512, height=512, alpha=False)
            preview.colorspace_settings.name = "Non-Color"
            preview.pixels.foreach_set(preview_pixels.ravel())
            preview.filepath_raw = str(PREVIEW)
            preview.file_format = "PNG"
            preview.save()
            self.editor.spaces.active.image = preview
            self.log(f"BAKE:{OUTPUT.name} 512x512, {OUTPUT.stat().st_size} bytes, mean={rgb.mean():.4f}, std={rgb.std():.4f}, max={rgb.max():.4f}, preview_exposure={exposure:.4f}, elapsed={time.monotonic()-self.started:.2f}s, running_seen={self.running_seen}, visible_target={self.image_seen}")
            self.restore_material()
            layers = self.mesh.data.uv_layers
            if layers.active is None or layers.active.name != self.original_uv or not layers.get(self.original_render_uv).active_render:
                raise RuntimeError("Source UV restoration failed")
            self.log(f"RESTORED_UV:{layers.active.name}; render={self.original_render_uv}")
            bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "uretim" / "k2" / "studio-baked-hdr.blend"))
            self.view.update("K2 · Işık haritası tamamlandı")
            self.cleanup(0)
            return None
        except Exception:
            self.fail()
            return None


if STATE.get("karasu_active_bake") is not None:
    raise RuntimeError("Bake controller already active")
LOG.write_text("K2 visible bake\n", encoding="utf-8")
probe = BakeProbe()
STATE["karasu_active_bake"] = probe
bpy.app.timers.register(probe.return_to_model, first_interval=0.3)
print("K2 live bake queued")
