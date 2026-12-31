import gzip
import unittest
from datetime import datetime

from strait.gpsjam import BASE, collect_gpsjam, level
from strait.h3cells import CELLS
from strait.mapview import render_map
from strait.parse import TAIPEI
from strait.store import Store

NOW = datetime(2026, 12, 25, 14, 0, tzinfo=TAIPEI)
INSIDE = sorted(CELLS)[:3]


def fetcher(calls):
    day = (f"hex,count_good_aircraft,count_bad_aircraft\n{INSIDE[0]},5,5\n{INSIDE[1]},96,4\n"
           f"{INSIDE[2]},100,1\n840058dffffffff,0,9\n")

    def fetch(url, data=None):
        calls.append(url)
        if url == BASE + "manifest.csv":
            text = "date,suspect,num_bad_aircraft_hexes,source\n2026-12-24,false,518,merged\n"
        else:
            text = day
        return gzip.compress(text.encode())
    return fetch


class GpsJamTest(unittest.TestCase):
    def test_level_follows_the_published_thresholds(self):
        self.assertEqual(level(5, 5), "高")
        self.assertEqual(level(96, 4), "中")
        self.assertIsNone(level(100, 1))  # 扣掉一架後是 0%
        self.assertIsNone(level(0, 0))

    def test_stores_only_the_strait_and_counts_levels(self):
        store, calls = Store(":memory:"), []
        collect_gpsjam(store, fetcher(calls), now=NOW)
        self.assertEqual(sorted(r["cell"] for r in store.gps()), INSIDE)
        self.assertEqual(store.metric("GPS 干擾高度格數"), {"2026-12-24": 1})
        self.assertEqual(store.metric("GPS 干擾中度格數"), {"2026-12-24": 1})

    def test_does_not_download_again_once_yesterday_is_stored(self):
        store, calls = Store(":memory:"), []
        collect_gpsjam(store, fetcher(calls), now=NOW)
        calls.clear()
        collect_gpsjam(store, fetcher(calls), now=NOW)
        self.assertEqual(calls, [])

    def test_failure_is_recorded_not_raised(self):
        store = Store(":memory:")

        def broken(url, data=None):
            raise OSError("斷線")
        collect_gpsjam(store, broken, now=NOW)
        self.assertIn("OSError", store.health()[0]["error"])

    def test_map_has_the_layer_and_credit(self):
        store = Store(":memory:")
        collect_gpsjam(store, fetcher([]), now=NOW)
        html = render_map(store)
        self.assertIn('id="gps"', html)
        self.assertIn("https://gpsjam.org", html)
        self.assertIn("GPS 干擾", html.split('id="legend"')[1])


if __name__ == "__main__":
    unittest.main()
