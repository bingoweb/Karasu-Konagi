"""Read the interactive session's window/scene state without changing it."""
import json

import bpy

windows = []
for window in bpy.context.window_manager.windows:
    areas = []
    for area in window.screen.areas:
        region = next((region for region in area.regions if region.type == "WINDOW"), None)
        result = {
            "type": area.type,
            "width": area.width,
            "height": area.height,
        }
        if area.type == "IMAGE_EDITOR":
            result["image"] = area.spaces.active.image.name if area.spaces.active.image else None
        if region is not None:
            with bpy.context.temp_override(window=window, area=area, region=region):
                result["render_view_cancel"] = bpy.ops.render.view_cancel.poll()
                result["back_to_previous"] = bpy.ops.screen.back_to_previous.poll()
                result["screen_full_area"] = bpy.ops.screen.screen_full_area.poll()
        areas.append(result)
    windows.append({"screen": window.screen.name, "workspace": window.workspace.name, "areas": areas})
meshes = [
    {
        "name": obj.name,
        "materials": [material.name if material else None for material in obj.data.materials],
        "uv_layers": [{"name": layer.name, "active_render": layer.active_render} for layer in obj.data.uv_layers],
        "active_uv": obj.data.uv_layers.active.name if obj.data.uv_layers.active else None,
    }
    for obj in bpy.context.scene.objects
    if obj.type == "MESH"
]
print(json.dumps({"filepath": bpy.data.filepath, "windows": windows, "meshes": meshes, "render": bpy.app.is_job_running("RENDER"), "bake": bpy.app.is_job_running("OBJECT_BAKE")}, ensure_ascii=False))
