"""Project-local, file-based bridge to the pinned Blender MCP server."""
import asyncio
import json
import shutil
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from mcp_paths import script_path

ROOT = Path(__file__).resolve().parents[1]
PORT = 9877


def project_code(path: Path) -> str:
    return (
        "import bpy\n"
        "from pathlib import Path\n"
        f"root = Path({str(ROOT)!r}).resolve()\n"
        "if bpy.app.background or getattr(bpy.context.scene, 'blendermcp_port', 0) != 9877:\n"
        "    raise RuntimeError('Wrong or hidden Blender session')\n"
        "owner = bpy.app.driver_namespace.get('karasu_project_root') or bpy.context.scene.get('karasu_project_root')\n"
        "if owner is None or Path(owner).resolve() != root:\n"
        "    raise RuntimeError('Blender session is not owned by Karasu Konagi')\n"
        f"script = Path({str(path)!r})\n"
        "exec(compile(script.read_text(encoding='utf-8'), str(script), 'exec'), "
        "{'__file__': str(script), '__name__': '__main__'})"
    )


async def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in {"list", "run-project-script"}:
        raise ValueError("Use list or run-project-script with a JSON file argument")
    mode = sys.argv[1]
    parameters = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    path = script_path(ROOT, parameters["file"]) if mode == "run-project-script" else None
    uvx = shutil.which("uvx")
    if not uvx:
        raise RuntimeError("uvx not found on PATH")
    environment = {
        "BLENDER_HOST": "127.0.0.1",
        "BLENDER_PORT": str(PORT),
        "DISABLE_TELEMETRY": "true",
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    server = StdioServerParameters(
        command=uvx,
        args=[
            "--from", "mcp-for-blender==2.5.0", "--with", "mcp==1.30.0",
            "mcp-for-blender", "--host", "127.0.0.1", "--port", str(PORT),
        ],
        env=environment,
        cwd=str(ROOT),
    )
    async with (
        stdio_client(server) as (reader, writer),
        ClientSession(reader, writer) as session,
    ):
        await session.initialize()
        if mode == "list":
            tools = await session.list_tools()
            print(json.dumps([tool.name for tool in tools.tools], ensure_ascii=False))
            return 0
        result = await session.call_tool(
            "execute_blender_code",
            {"code": project_code(path), "user_prompt": parameters.get("user_prompt", "")},
        )
        content = [part.model_dump(mode="json") for part in result.content]
        failed = result.isError or any(
            part.type == "text" and part.text.startswith(
                ("Error executing code:", "Error communicating with Blender:")
            )
            for part in result.content
        )
        print(json.dumps({"error": failed, "content": content}, ensure_ascii=False))
        return int(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(asyncio.run(main()))
