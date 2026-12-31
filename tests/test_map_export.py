import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from strait.export import build_map_export, write_map_export
from strait.parse import TAIPEI
from strait.store import Store

NOW = datetime(2026, 12, 25, 14, 0, tzinfo=TAIPEI)


class FakeStore:
    """只提供地圖匯出會用到的讀取方法。"""

    def tracks(self):
        base = {"type": "sea", "speed": 1.0, "course": 90.0, "source": "https://example.test/ais",
                "fetched_at": "2026-12-25T13:00:00+08:00"}
        return [
            {**base, "id": "1", "name": "CHINACOASTGUARD1", "category": "中國海警／公務船",
             "lat": 24.4, "lon": 118.4, "seen": "2026-12-25T01:00:00+00:00"},
            {**base, "id": "2", "name": "CARGO", "category": "貨輪",
             "lat": 23.0, "lon": 119.0, "seen": "2026-12-25T01:00:00+00:00"},
        ]

    def latest(self):
        return [{"type": "air", "id": "x", "name": "B-1", "category": "民用航空", "lat": 25, "lon": 121,
                 "seen": "2026-12-25T01:00:00+00:00", "source": "", "fetched_at": ""}]

    def warnings(self):
        return [{"kind": "演訓射擊", "title": "射擊訓練", "url": "https://example.test/w", "text": "公告全文很長",
                 "shapes": [{"type": "polygon", "points": [[30, 125], [31, 125], [31, 126]]}],
                 "start": "2026-12-20T00:00:00+09:00", "end": None, "listed": 1,
                 "last_seen": "2026-12-25T00:00:00+09:00", "fetched_at": "2026-12-25T13:00:00+08:00"}]

    def gps(self):
        return []

    def sar(self):
        return []

    def gaps(self):
        return []


class MapExportTest(unittest.TestCase):
    def test_holds_military_and_official_tracks_with_taipei_time(self):
        data = build_map_export(FakeStore(), now=NOW)
        self.assertEqual(data["version"], 1)
        self.assertEqual([t["name"] for t in data["tracks"]], ["CHINACOASTGUARD1"])
        self.assertEqual(data["tracks"][0]["points"], [[24.4, 118.4, "09:00"]])

    def test_leaves_out_civilians_and_announcement_text(self):
        text = json.dumps(build_map_export(FakeStore(), now=NOW), ensure_ascii=False)
        for word in ("CARGO", "B-1", "公告全文很長"):
            self.assertNotIn(word, text)

    def test_warning_keeps_area_and_dates(self):
        warning = build_map_export(FakeStore(), now=NOW)["warnings"][0]
        self.assertEqual((warning["start"], warning["end"]), ("2026-12-19", None))
        self.assertEqual(warning["shapes"][0]["type"], "polygon")

    def test_writes_from_a_real_empty_store(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "export" / "kunko-map.json"
            write_map_export(Store(":memory:"), target, now=NOW)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["tracks"], [])


if __name__ == "__main__":
    unittest.main()
