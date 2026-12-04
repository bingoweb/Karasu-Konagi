"""Catalogue file and classification tests, independent of Blender."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from asset_catalog import group_for, local_source, inventory


class CatalogueTests(unittest.TestCase):
    def test_classifies_furniture_plants_and_objects(self):
        self.assertEqual(group_for("historic_mansion_furniture_chair_mixed_old_13_ybmjcaa"), "furniture")
        self.assertEqual(group_for("dead_tree_qletl"), "plants")
        self.assertEqual(group_for("vintage_flat_iron_wehpcee"), "objects")

    def test_duplicate_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            inventory([{"id": "stone"}], [{"id": "stone"}])

    def test_all_records_are_partitioned_once(self):
        groups = inventory([{"id": "stone"}], [
            {"id": "dead_tree_qletl"}, {"id": "vintage_flat_iron_wehpcee"},
            {"id": "historic_mansion_furniture_chair_mixed_old_13_ybmjcaa"},
        ])
        self.assertEqual({key: len(value) for key, value in groups.items()},
                         {"surfaces": 1, "furniture": 1, "objects": 1, "plants": 1})
        self.assertEqual({row["id"] for group in groups.values() for row in group},
                         {"stone", "dead_tree_qletl", "vintage_flat_iron_wehpcee",
                          "historic_mansion_furniture_chair_mixed_old_13_ybmjcaa"})

    def test_paths_are_confined_to_local_asset_tree(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "kaynak").mkdir()
            (root / "kaynak" / "model.fbx").touch()
            (root / "outside.fbx").touch()
            self.assertEqual(local_source(root, "kaynak/model.fbx"),
                             (root / "kaynak" / "model.fbx").resolve())
            for path in ("outside.fbx", "kaynak/../outside.fbx", "kaynak/missing.fbx"):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    local_source(root, path)


if __name__ == "__main__":
    unittest.main()
