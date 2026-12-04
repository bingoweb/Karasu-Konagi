"""File containment tests for the live script bridge."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mcp_paths import script_path


class ScriptPathTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "blender").mkdir()
        (self.root / "blender" / "build.py").touch()
        (self.root / "outside.py").touch()

    def test_project_blender_script(self):
        self.assertEqual(
            script_path(self.root, "blender/build.py"),
            (self.root / "blender" / "build.py").resolve(),
        )

    def test_rejects_non_blender_script(self):
        with self.assertRaises(ValueError):
            script_path(self.root, "outside.py")

    def test_rejects_traversal(self):
        with self.assertRaises(ValueError):
            script_path(self.root, "blender/../outside.py")

    def test_rejects_missing_script(self):
        with self.assertRaises(ValueError):
            script_path(self.root, "blender/missing.py")

    def test_rejects_absolute_path(self):
        with self.assertRaises(ValueError):
            script_path(self.root, str(self.root / "blender" / "build.py"))


if __name__ == "__main__":
    unittest.main()
