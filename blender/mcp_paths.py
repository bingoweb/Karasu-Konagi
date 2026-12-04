"""Contain the file-based Blender bridge inside the project's script tree."""
from pathlib import Path


def script_path(root: Path, requested: str) -> Path:
    relative = Path(requested)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Use a relative path inside blender/")
    scripts = (root / "blender").resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(scripts) or path.suffix != ".py" or not path.is_file():
        raise ValueError("An existing project Blender Python script is required")
    return path
