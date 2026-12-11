"""Asynchronous still/sequence renderer, strictly inside a visible project session."""
import struct
import time
import traceback
from pathlib import Path

import bpy
import numpy as np

from live_view import LiveView, main_window, render_visible, restore_model_view


def check_png(path: Path, width: int, height: int):
    with path.open("rb") as handle:
        head = handle.read(24)
    if len(head) != 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Invalid PNG: {path}")
    if struct.unpack(">II", head[16:24]) != (width, height):
        raise RuntimeError(f"Wrong image dimensions: {path}")
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        rgba = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(rgba)
        rgb = rgba.reshape(height, width, 4)[:, :, :3]
        if not np.isfinite(rgb).all():
            raise RuntimeError(f"Nonfinite image pixels: {path}")
        values = rgb.mean(axis=2)
        if values.std() < 0.008:
            raise RuntimeError(f"Image lacks variation: {path}")
        for y in range(0, height - 255, 256):
            for x in range(0, width - 255, 256):
                block = values[y:y+256, x:x+256]
                if block.max() < 0.002:
                    raise RuntimeError(f"Black 256-pixel block: {path}, {x}, {y}")
        return f"{width}x{height}, {path.stat().st_size} bytes, luma mean={values.mean():.4f}, std={values.std():.4f}"
    finally:
        bpy.data.images.remove(image)


class LiveRender:
    def __init__(self, scene, root, job, frames, prepare, display="SCREEN", *, output_dir=None, label_prefix="K2"):
        self.scene = scene
        self.root = root
        self.output_dir = output_dir if output_dir is not None else root / "uretim" / "k2"
        self.label_prefix = label_prefix
        self.frames = iter(frames)
        self.prepare = prepare
        self.display = display
        self.log_path = root / "var" / "agent" / f"blender-{job}.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.write_text("", encoding="utf-8")
        self.label = LiveView()
        self.current = None
        self.started_at = 0
        self.finished = None
        self.was_visible = False
        self.restore_attempts = 0
        self.window = main_window()
        self.handlers = (
            (bpy.app.handlers.render_complete, self.on_complete),
            (bpy.app.handlers.render_cancel, self.on_cancel),
        )

    def log(self, text):
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{text}\n")

    def on_complete(self, scene, *_):
        if scene == self.scene:
            self.finished = "complete"

    def on_cancel(self, scene, *_):
        if scene == self.scene:
            self.finished = "cancelled"

    def cleanup(self, code):
        for collection, handler in self.handlers:
            if handler in collection:
                collection.remove(handler)
        bpy.app.driver_namespace.pop("karasu_active_render", None)
        self.log(f"EXIT:{code}")

    def fail(self):
        self.log(traceback.format_exc())
        self.label.update(f"{self.label_prefix} · Render doğrulaması durdu")
        self.cleanup(1)

    def next_frame(self):
        try:
            if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
                raise RuntimeError("Another heavy job is running")
            if not restore_model_view():
                self.restore_attempts += 1
                if self.restore_attempts > 12:
                    raise RuntimeError("Temporary render screen could not be restored")
                return 0.4
            self.restore_attempts = 0
            self.current = next(self.frames, None)
            if self.current is None:
                self.label.update(f"{self.label_prefix} · Render dizisi tamamlandı")
                self.cleanup(0)
                return None
            name, width, height, samples, angle = self.current
            path = self.output_dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                self.log(f"Existing output will not be overwritten: {name}")
                check_png(path, width, height)
                self.log(f"Verified existing: {name}")
                return 0.15
            self.prepare(angle)
            self.scene.render.resolution_x = width
            self.scene.render.resolution_y = height
            self.scene.render.resolution_percentage = 100
            self.scene.cycles.samples = samples
            self.scene.render.filepath = str(path)
            self.scene.render.image_settings.file_format = "PNG"
            self.scene.render.image_settings.color_mode = "RGB"
            self.scene.render.use_file_extension = True
            self.scene.render.engine = "CYCLES"
            self.scene.cycles.device = "CPU"
            self.label.update(f"{self.label_prefix} · {name} — canlı render hazırlanıyor")
            self.log(f"PREPARE:{name} {width}x{height} {samples} samples")
            self.finished = None
            self.was_visible = False
            bpy.app.timers.register(self.launch, first_interval=3.0)
            return None
        except Exception:
            self.fail()
            return None

    def launch(self):
        try:
            if bpy.app.is_job_running("RENDER") or bpy.app.is_job_running("OBJECT_BAKE"):
                raise RuntimeError("Another heavy job is running")
            self.started_at = time.monotonic()
            bpy.context.preferences.view.render_display_type = self.display
            with bpy.context.temp_override(window=self.window):
                result = bpy.ops.render.render("INVOKE_DEFAULT", write_still=True)
            self.log(f"INVOKE:{self.current[0]} {sorted(result)} display={self.display}")
            if not result.intersection({"RUNNING_MODAL", "FINISHED"}):
                raise RuntimeError(f"Render not invoked: {result}")
            bpy.app.timers.register(self.poll, first_interval=0.05)
        except Exception:
            self.fail()
        return None

    def poll(self):
        try:
            running = bpy.app.is_job_running("RENDER")
            if running and render_visible():
                self.was_visible = True
            if self.finished == "cancelled" and not running:
                raise RuntimeError("Render cancelled")
            if self.finished == "complete" and not running:
                name, width, height, _, _ = self.current
                path = self.output_dir / name
                if not path.exists() and time.monotonic() - self.started_at < 180:
                    return 0.2
                details = check_png(path, width, height)
                self.log(f"FRAME:{name} {details}, elapsed={time.monotonic()-self.started_at:.2f}s, visible_during={self.was_visible}")
                if not self.was_visible:
                    raise RuntimeError("Render result was not observed while the render was running")
                bpy.app.timers.register(self.next_frame, first_interval=1.0)
                return None
            if not running and time.monotonic() - self.started_at > 180:
                raise RuntimeError("No render completion event")
            return 0.1
        except Exception:
            self.fail()
            return None

    def start(self):
        if bpy.app.background or self.scene.blendermcp_port != 9877:
            raise RuntimeError("Visible Karasu Blender required")
        if bpy.app.driver_namespace.get("karasu_active_render") is not None:
            raise RuntimeError("Render controller already active")
        bpy.app.driver_namespace["karasu_active_render"] = self
        for collection, handler in self.handlers:
            collection.append(handler)
        bpy.app.timers.register(self.next_frame, first_interval=0.2)
