"""Start the single interactive Blender session for Karasu Konagi."""
import importlib.util
import json
import sys
import traceback
from pathlib import Path

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "blender" / "mcp" / "blender_mcp.py"
LOG = ROOT / "var" / "agent" / "blender-K2-launch.log"
LOG.parent.mkdir(parents=True, exist_ok=True)


def log(line):
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"{line}\n")


def launch():
    try:
        if bpy.app.background:
            raise RuntimeError("Interactive Blender required")
        if not ADDON.is_file():
            raise RuntimeError("Missing project-local Blender MCP addon")
        sys.path.insert(0, str(ADDON.parent))
        spec = importlib.util.spec_from_file_location("blender_mcp", ADDON)
        if spec is None or spec.loader is None:
            raise RuntimeError("Cannot load project-local MCP addon")
        module = importlib.util.module_from_spec(spec)
        sys.modules["blender_mcp"] = module
        spec.loader.exec_module(module)
        module = addon_utils.enable("blender_mcp", default_set=False, persistent=False)
        if module is None or Path(module.__file__).resolve() != ADDON.resolve():
            raise RuntimeError(f"Project-local MCP addon was not loaded: {getattr(module, '__file__', None)}")
        if tuple(module.ADDON_VERSION) != (2, 2):
            raise RuntimeError(f"Unexpected addon version: {module.ADDON_VERSION}")
        entry = bpy.context.preferences.addons.get("blender_mcp")
        if entry is not None:
            preferences = entry.preferences
            preferences.bind_address = "127.0.0.1"
            preferences.allow_remote_connections = False
            preferences.telemetry_consent = False
        if module._blendermcp_bind_address() not in {"localhost", "127.0.0.1"}:
            raise RuntimeError("MCP must bind to loopback only")
        if module._telemetry_consent_enabled():
            raise RuntimeError("MCP telemetry must remain disabled")
        scene = bpy.context.scene
        scene.blendermcp_port = 9877
        scene.blendermcp_auto_start_server = False
        result = bpy.ops.blendermcp.start_server()
        if "FINISHED" not in result:
            raise RuntimeError(f"MCP start failed: {result}")
        bpy.app.driver_namespace["karasu_project_root"] = str(ROOT)
        scene["karasu_project_root"] = str(ROOT)
        log(json.dumps({
            "blender": bpy.app.version_string,
            "addon": list(module.ADDON_VERSION),
            "protocol": module.ADDON_PROTOCOL_VERSION,
            "host": "127.0.0.1",
            "port": 9877,
        }, ensure_ascii=False))
        log("EXIT:0")
    except Exception:
        log(traceback.format_exc())
        log("EXIT:1")
        raise
    return None


LOG.write_text("Starting interactive Blender MCP\n", encoding="utf-8")
bpy.app.timers.register(launch, first_interval=0.5)
