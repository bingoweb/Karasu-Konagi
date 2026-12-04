"""Neutral studio proof of the copied scan. No architecture is built."""
import math
import sys
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
for module in ("live_view", "live_render"):
    sys.modules.pop(module, None)
from live_render import LiveRender

LOG = ROOT / "var" / "agent" / "blender-K2-render.log"


def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()


def build():
    try:
        scene = bpy.context.scene
        if bpy.app.background or scene.blendermcp_port != 9877 or not Path(bpy.data.filepath).resolve().is_relative_to(ROOT):
            raise RuntimeError("Wrong Blender session")
        if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
            raise RuntimeError("Another heavy job is running")
        mesh = next(obj for obj in scene.objects if obj.type == "MESH" and obj.name != "K2_StudioFloor")
        bpy.context.view_layer.update()
        points = [mesh.matrix_world @ Vector(point) for point in mesh.bound_box]
        lo = Vector(tuple(min(point[i] for point in points) for i in range(3)))
        hi = Vector(tuple(max(point[i] for point in points) for i in range(3)))
        center = (lo + hi) * 0.5
        span = max(hi - lo)
        if span <= 0:
            raise RuntimeError("Invalid scan bounds")

        for name in ("K2_StudioFloor", "K2_StudioCamera", "K2_Key", "K2_Fill"):
            obj = bpy.data.objects.get(name)
            if obj:
                bpy.data.objects.remove(obj, do_unlink=True)

        bpy.ops.mesh.primitive_plane_add(size=span*200, location=(center.x, center.y, lo.z-span*0.006))
        floor = bpy.context.object
        floor.name = "K2_StudioFloor"
        material = bpy.data.materials.get("K2_NeutralFloor") or bpy.data.materials.new("K2_NeutralFloor")
        material.use_fake_user = True
        bsdf = next(node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (0.16, 0.16, 0.16, 1)
        bsdf.inputs["Roughness"].default_value = 0.85
        floor.data.materials.append(material)
        if scene.world is None:
            scene.world = bpy.data.worlds.new("K2_NeutralWorld")
        background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
        background.inputs["Color"].default_value = (0.45, 0.45, 0.45, 1)
        background.inputs["Strength"].default_value = 0.3

        def area_light(name, offset, power, size):
            data = bpy.data.lights.new(name, "AREA")
            data.energy = power * span**2
            data.shape = "DISK"
            data.size = size * span
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
            obj.location = center + span * Vector(offset)
            aim(obj, center)

        area_light("K2_Key", (-1.8, -1.5, 3), 380, 2.5)
        area_light("K2_Fill", (2, 0.6, 1.8), 120, 2)
        camera_data = bpy.data.cameras.new("K2_StudioCamera")
        camera_data.lens = 52
        camera_data.clip_start = max(span*0.001, 0.0001)
        camera_data.clip_end = max(span*300, 100)
        camera = bpy.data.objects.new("K2_StudioCamera", camera_data)
        scene.collection.objects.link(camera)
        scene.camera = camera

        def pose(degrees):
            radians = math.radians(degrees)
            camera.location = center + span * Vector((2.25*math.cos(radians), 2.25*math.sin(radians), 1.30))
            aim(camera, center)
            bpy.context.view_layer.update()

        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 3
        scene.view_settings.view_transform = "AgX"
        pose(-60)
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        mesh.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "uretim" / "k2" / "studio-probe.blend"))
        frames = [("iron-still.png", 1920, 1080, 16, -60)]
        frames.extend((f"iron-frame-{index:02}.png", 640, 480, 12, -60+index*12) for index in range(1, 6))
        renderer = LiveRender(scene, ROOT, "K2-render", frames, pose, display="SCREEN")
        renderer.log(f"SCAN:{mesh.name} dimensions={tuple(hi-lo)}")
        renderer.start()
    except Exception:
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(traceback.format_exc())
            handle.write("EXIT:1\n")
    return None


LOG.write_text("Preparing neutral live studio\n", encoding="utf-8")
bpy.app.timers.register(build, first_interval=0.4)
print("K2 live studio queued")
