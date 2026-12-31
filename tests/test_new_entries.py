"""Regression contract for the three new Downloader-backed entries."""
import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "pinedra_collection": ("extras", "pinedra_gpu", None, False),
    "mrext": ("scripts", "mrext/all", None, False),
    "mister_sam": ("scripts", "MiSTer_SAM_files", None, False),
}


class NewEntriesTests(unittest.TestCase):
    def test_isolated_database_recipes(self):
        catalog = json.loads((ROOT / "generated/catalog_full.json").read_text())
        items = {entry["id"]: entry for entry in catalog["items"]}
        for entry_id, (category, db_id, default_filter, gated) in EXPECTED.items():
            with self.subTest(entry=entry_id):
                entry = items[entry_id]
                backend = entry["backend"]
                database = backend["database"]
                self.assertEqual(entry["category"], category)
                self.assertEqual(entry["handler"], "declarative")
                self.assertEqual(backend["execution"], "declarative")
                self.assertEqual(backend["kind"], "downloader")
                self.assertEqual(database["id"], db_id)
                self.assertEqual(database["scope"], "named_only")
                self.assertEqual(database["filter"], default_filter)
                self.assertEqual(database["registration"], "existing_or_main")
                self.assertEqual(backend["update"]["method"], "named_database")
                self.assertEqual(backend["uninstall"]["method"], "named_database")
                self.assertEqual(backend["ini"], [])
                self.assertEqual(backend["modes"], ["online", "sd_card"])
                self.assertEqual(backend["detection"]["marker_selection"], "explicit")
                self.assertEqual(backend["detection"]["match"], "all")
                self.assertEqual(
                    "downloader.preserve-filter.v1" in backend["requires"], gated
                )
                thumbnail = ROOT / entry["thumbnail"]
                with thumbnail.open("rb") as f:
                    header = f.read(24)
                self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(struct.unpack(">II", header[16:24]), (640, 480))


if __name__ == "__main__":
    unittest.main()
