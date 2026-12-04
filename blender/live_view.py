"""Reusable Turkish progress overlay for the interactive Blender session."""
import blf
import bpy


class LiveView:
    def __init__(self):
        self.text = ""
        state = bpy.app.driver_namespace
        for key, space in (
            ("karasu_live_label", bpy.types.SpaceView3D),
            ("karasu_image_label", bpy.types.SpaceImageEditor),
        ):
            old = state.pop(key, None)
            if old is not None:
                space.draw_handler_remove(old, "WINDOW")
            state[key] = space.draw_handler_add(self.draw, (), "WINDOW", "POST_PIXEL")

    def draw(self):
        if not self.text:
            return
        blf.position(0, 24, 34, 0)
        blf.size(0, 20)
        blf.color(0, 1.0, 0.94, 0.79, 1.0)
        blf.draw(0, self.text)

    def update(self, text):
        self.text = text
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type in {"VIEW_3D", "IMAGE_EDITOR"}:
                    area.tag_redraw()


def main_window():
    for window in bpy.context.window_manager.windows:
        if any(area.type == "VIEW_3D" for area in window.screen.areas):
            return window
    return bpy.context.window_manager.windows[0]


def image_editor(window):
    return next((area for area in window.screen.areas if area.type == "IMAGE_EDITOR"), None)


def render_visible():
    return any(
        area.type == "IMAGE_EDITOR"
        and area.spaces.active.image is not None
        and area.spaces.active.image.type == "RENDER_RESULT"
        for window in bpy.context.window_manager.windows
        for area in window.screen.areas
    )


def restore_model_view():
    """Unwind one temporary render screen; wait for the next UI redraw."""
    windows = list(bpy.context.window_manager.windows)
    if any(area.type == "VIEW_3D" for window in windows for area in window.screen.areas):
        return True
    for window in windows:
        area = image_editor(window)
        if area is None:
            continue
        region = next((item for item in area.regions if item.type == "WINDOW"), None)
        if region is None:
            continue
        with bpy.context.temp_override(window=window, area=area, region=region):
            if bpy.ops.render.view_cancel.poll():
                result = bpy.ops.render.view_cancel()
                if "FINISHED" in result:
                    return False
        # A nested temporary screen may have lost its previous-space flags.
        # Recover through a normal model workspace without reloading the scene.
        workspace = bpy.data.workspaces.get("Modeling")
        if workspace is not None and workspace != window.workspace:
            window.workspace = workspace
            return False
    raise RuntimeError("No temporary render screen can be restored")
