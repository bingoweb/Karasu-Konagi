"""Machine-checkable damage-ledger coverage and physical placement constraints."""
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "plan/konak.json").read_text(encoding="utf-8"))
LEDGER = json.loads((ROOT / "blender/eskime_defteri.json").read_text(encoding="utf-8"))
RECORDS = [r for rows in LEDGER["kareler"].values() for r in rows]
BY_ID = {r["id"]: r for r in RECORDS}
PLAN_IDS = {r["id"] for rows in PLAN.values() if isinstance(rows, list)
            for r in rows if isinstance(r, dict) and "id" in r}
WALLS = {w["id"]: w for w in PLAN["duvarlar"]}


class DecayLedgerTests(unittest.TestCase):
    def test_each_design_record_is_present_once(self):
        expected = {f"K{k}-{n}" for k, count in enumerate((14, 8, 8, 8, 8, 8), 1)
                    for n in range(1, count + 1)}
        self.assertEqual(len(RECORDS), len(expected))
        self.assertEqual(set(BY_ID), expected)

    def test_links_and_placement_ids_exist(self):
        for record in RECORDS:
            with self.subTest(record=record["id"]):
                self.assertIn(record["yer"]["plan_id"], PLAN_IDS)
                self.assertEqual(len(record["yer"]["offset_m"]), 3)
                self.assertTrue(all(math.isfinite(v) for v in record["yer"]["offset_m"]))
                for target in record["yol_acar"] + record.get("shared_with", []):
                    self.assertIn(target, BY_ID)

    def test_lime_loss_sites_match_counts_and_keep_openings_clear(self):
        for key in ("K1-6", "K5-7"):
            record = BY_ID[key]
            sites = record["patches"]
            self.assertEqual(len(sites), record["olcu_cm"]["patch_count"])
            for site in sites:
                with self.subTest(site=site["label"]):
                    wall = WALLS[site["wall_id"]]
                    self.assertEqual(wall["tur"], "kerpic")
                    self.assertIn(site["side"], (-1, 1))
                    s, z = site["offset_m"]
                    width, height = (v / 100 for v in site["size_cm"])
                    self.assertLessEqual(width, record["olcu_cm"].get("max_width", 60) / 100)
                    self.assertLessEqual(height, record["olcu_cm"].get("max_height", 60) / 100)
                    self.assertGreater(s - width / 2, 0)
                    self.assertLess(s + width / 2, math.dist(wall["a"], wall["b"]))
                    self.assertGreater(z - height / 2, wall["alt"])
                    self.assertLess(z + height / 2, wall["ust"])
                    for opening in PLAN["acikliklar"]:
                        if opening["duvar"] != wall["id"]:
                            continue
                        clear = (
                            s + width / 2 <= opening["merkez"] - opening["genislik"] / 2
                            or s - width / 2 >= opening["merkez"] + opening["genislik"] / 2
                            or z + height / 2 <= opening["esik"]
                            or z - height / 2 >= opening["esik"] + opening["yukseklik"]
                        )
                        self.assertTrue(clear, f"Loss intersects {opening['id']}")


if __name__ == "__main__":
    unittest.main()
