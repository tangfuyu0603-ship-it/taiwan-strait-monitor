import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from strait.export import build_export, write_export
from strait.parse import TAIPEI
from strait.store import Store

NOW = datetime(2026, 12, 25, 13, 0, tzinfo=TAIPEI)


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.store.correct(date(2026, 12, 24), aircraft=10)
        self.store.correct(date(2026, 12, 25), aircraft=7, navy=8, official=5)

    def test_has_latest_day_history_and_generation_time(self):
        data = build_export(self.store, now=NOW)
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["generated_at"], "2026-12-25T13:00:00+08:00")
        self.assertEqual([d["day"] for d in data["daily"]], ["2026-12-24", "2026-12-25"])
        self.assertEqual(data["daily"][-1]["aircraft"], 7)
        self.assertEqual(data["daily"][-1]["official"], 5)
        self.assertIsNone(data["daily"][-1]["crossed"])
        self.assertIs(data["daily"][-1]["official_source"], False)

    def test_never_exports_positions_or_vessel_names(self):
        text = json.dumps(build_export(self.store, now=NOW), ensure_ascii=False)
        for key in ('"lat"', '"lon"', '"points"', '"shapes"', '"ident"'):
            self.assertNotIn(key, text)

    def test_write_replaces_the_file_whole(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "export" / "kunko.json"
            write_export(self.store, target, now=NOW)
            write_export(self.store, target, now=NOW)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["version"], 1)
            self.assertEqual([p.name for p in target.parent.iterdir()], ["kunko.json"])


if __name__ == "__main__":
    unittest.main()
